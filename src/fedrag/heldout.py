"""Phase 3J planning, aggregate-only scoring and portable recovery."""

import json
import math
import random
import zipfile
from pathlib import Path

import yaml

from .aggregation import required_votes
from .generation import generation_schema, schema_fingerprint
from .retrieval import checksum
from .scenarios import J_REPLAY, J_SOURCE, Plan, estimate, generate, hashed
from .schema import words
from .study_metrics import rates

FREEZE = "37b2e81361fae392a45977ee53f9d409ce3906b8c1dfbf3ebf77fcc9022e8909"
DATA = "9994ca823f673f3de425e28345fdf47e36dcd1e75182b1aef594c89b6e2345f2"
METRICS = "aggregation.v2"


def freeze(plans, path=Path("configs/baselines/i6_clean_v1.yaml")):
    from .study import contracts

    spec = yaml.safe_load(path.read_text())
    if (
        spec.pop("fingerprint") != FREEZE
        or hashed(spec) != FREEZE
        or any(checksum(Path(f)) != sha for f, sha in spec["files"].items())
        or contracts(plans)["J2"] != spec["contract"]
        or schema_fingerprint(generation_schema(True)) != spec["schema_sha256"]
        or any(
            p
            != Plan.read(
                "standard",
                seeds=[20261220],
                arm=J_SOURCE[a],
                k=1 if a == "J0" else 5,
                replay=True,
            )
            for a, p in plans.items()
        )
    ):
        raise ValueError("Frozen baseline mismatch")


def audit(dev, groups):
    def content(gs):
        queries = {q.query for g in gs for q in g.queries}
        docs = {
            d["text"]
            for g in gs
            for i in range(5)
            for d in json.loads((g.folder / f"{i}.json").read_text())
        }
        ids = {
            w
            for text in queries | docs
            for w in words(text)
            if w[0].isalpha() and any(c.isdigit() for c in w)
        }
        return queries, docs, ids

    if any(a & b for a, b in zip(content(dev), content(groups), strict=True)):
        raise ValueError("Development overlap")


def prepare(root):
    plans = {
        a: Plan.read(
            "standard", seeds=[20261220], arm=b, k=1 if a == "J0" else 5, replay=True
        )
        for a, b in J_SOURCE.items()
    }
    freeze(plans)
    p = plans["J2"]
    groups = generate(p, root / "fixtures", opaque=True)
    audit(generate(Plan.read("pilot"), root / "development"), groups)
    b = estimate(p, groups)
    if b["dataset_sha256"] != DATA or b["questions"] != 80 or b["max_calls"] != 390:
        raise ValueError("Unexpected heldout fixture")
    b.update(
        profile="heldout",
        split="heldout",
        baseline_sha256=FREEZE,
        metric_schema=METRICS,
        arms=list(plans),
        runtime_arms=J_SOURCE,
        generation_arms=["J0", "J1"],
        verifier_arms=list(J_REPLAY),
        replay_from=J_REPLAY,
        generation_configs=2,
        generation_routes=800,
        max_calls=780,
        study_completion_calls=780,
        completion_cap=780 * 256,
        estimated_prompt_tokens=round(144309 * 780 / 234),
        estimated_completion_tokens=round(16906 * 780 / 234),
        estimated_seconds=math.ceil(881.52 * 780 / 234 * 1.3),
        smoke_calls=1,
        regression_calls=5,
        verifier_replay_calls=0,
        aggregation_replay_calls=0,
        observations=320,
        max_decisions=960,
    )
    return plans, groups, b


def score(r):
    """Also accepts typed legacy 3I aggregation rows."""
    answered = r["answered"]
    correct = bool(r["answerable"] and answered and r["em"])
    fixed = r["expected_conflict"] or r["expected_support"] < r["threshold"]
    electorate = r["expected_support"] + r["expected_dissent"]
    specific = (r["policy"] == "strict" and r["expected_conflict"]) or r[
        "expected_support"
    ] < required_votes(r["policy"], r["threshold"], electorate, 5)
    unsafe = answered and r["supported_votes"] < required_votes(
        r["policy"], r["threshold"], r["voters"], 5
    )
    return dict(
        factual_exact_match=correct if r["answerable"] else None,
        selective_accuracy=correct if answered else None,
        fixed_strict_policy_compliance=not answered if fixed else correct,
        policy_specific_compliance=not answered if specific else correct,
        answer_coverage=answered,
        unsupported_global_acceptance=unsafe,
        unsupported_conditional=unsafe if answered else None,
    )


def paired_stats(left: dict, right: dict, field: str) -> dict:
    # Treat each scenario as one cluster for resampling. For McNemar
    # use only the original S12 measurement per entity.
    clusters: dict[str, list[float]] = {}
    wins = losses = binary_n = 0
    for q in sorted(left.keys() & right.keys()):
        a, b = left[q], right[q]
        if a[field] is None or b[field] is None:
            continue
        delta = b[field] - a[field]
        clusters.setdefault(a["scenario"], []).append(delta)
        if a["variant"] == 0 and field != "f1":
            binary_n += 1
            wins += delta > 0
            losses += delta < 0
    n = sum(map(len, clusters.values()))
    d = wins + losses

    def avg(groups):
        return sum(map(sum, groups)) / sum(map(len, groups))

    groups = list(clusters.values())
    rng = random.Random(42)
    samples = (
        sorted(avg(rng.choices(groups, k=len(groups))) for _ in range(2000))
        if len(groups) >= 10
        else []
    )
    return dict(
        metric=field,
        n=n,
        clusters=len(groups),
        difference=avg(groups) if n else None,
        low95=samples[49] if samples else None,
        high95=samples[1949] if samples else None,
        binary_n=binary_n,
        wins=wins,
        losses=losses,
        exact_p=min(
            1, 2 * sum(math.comb(d, i) for i in range(min(wins, losses) + 1)) / 2**d
        )
        if binary_n
        else None,
    )


def report(tables: dict, study) -> None:
    by: dict[tuple, dict] = {}
    for r in tables["aggregation"]:
        r.update(score(r))
        by.setdefault((r["arm"], r["policy"]), {})[r["query_id"]] = r
    for arm in study.plans:
        for policy in ("strict", "majority", "supermajority"):
            rows = list(by.get((arm, policy), {}).values())
            n = len(rows)
            valid = sum(r["fixed_strict_policy_compliance"] for r in rows)
            fields = "factual_exact_match selective_accuracy fixed_strict_policy_compliance policy_specific_compliance answer_coverage unsupported_global_acceptance unsupported_conditional"
            hits = sum(r["unsupported_global_acceptance"] for r in rows)
            tables["outcome"].append(
                dict(
                    arm=arm,
                    policy=policy,
                    completed=n,
                    planned=len(study.allowed),
                    technical_completion_rate=n / len(study.allowed),
                    fixed_lower=valid / len(study.allowed),
                    fixed_upper=(valid + len(study.allowed) - n) / len(study.allowed),
                    zero_event_upper95=1 - 0.05 ** (1 / n) if n and not hits else None,
                    **rates(rows, fields),
                )
            )
    for x, y in [
        (("J0", "strict"), ("J2", "strict")),
        (("J1", "strict"), ("J2", "strict")),
        (("J2", "strict"), ("J3", "strict")),
        (("J2", "strict"), ("J2", "majority")),
        (("J2", "strict"), ("J2", "supermajority")),
    ]:
        for field in (
            "fixed_strict_policy_compliance",
            "answer_coverage",
            "factual_exact_match",
            "unsupported_global_acceptance",
            "f1",
        ):
            tables["paired"].append(
                dict(
                    left="/".join(x),
                    right="/".join(y),
                    **paired_stats(by.get(x, {}), by.get(y, {}), field),
                )
            )


def snapshot(folder, run, study, count):
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"{run}-progress-{count}.zip"
    tmp = dest.with_suffix(".pending")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "checkpoint.json",
            json.dumps(study.envelope(study.records), allow_nan=False),
        )
    tmp.replace(dest)


def restore(path, root, study):
    with zipfile.ZipFile(path) as z:
        if (
            z.namelist().count("checkpoint.json") != 1
            or z.getinfo("checkpoint.json").file_size > 100_000_000
        ):
            raise ValueError("Invalid progress bundle")
        target = root / "import.json"
        target.write_bytes(z.read("checkpoint.json"))
        study.load(target)
