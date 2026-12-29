"""V5 single-claim adapter. No transport, labels, scorer or alternate search."""

import hashlib
import json
import unicodedata
from pathlib import Path

from fedrag.track_a import arch_b

VERSION = "track-a.arch-b.v5"
TREATMENT = "source-bound-literal.v1"
COMPARATOR = "295a94007865b68520f2a13a7c574d69e23e435f8eb3564d060100536adf004c"
ORDERED = "e964bcaada5642b63d0b229a7e3ba6166b38e9c8dd188a4cba07bdbca79b8c7d"
GRAMMAR = "fc7f23971585e7a4671d96a9dfcbc2a0aafe62c8937c7a2d125e4c707557a35c"
PROTOCOL = "99353c66a21806e77a1e14e4f44c62c334dc82b312850cdd8ad09e1abfee451f"
PINS = dict(
    contract=TREATMENT,
    treatment=TREATMENT,
    comparator=COMPARATOR,
    ordered_schema=ORDERED,
    native_grammar=GRAMMAR,
    development_protocol=PROTOCOL,
)


def schema(n: int) -> dict:
    result = arch_b.model_schema(n)
    claim = result["$defs"]["DirectAnswerV4Claim"]
    original = claim["properties"]
    claim["properties"] = dict(
        key=original["key"],
        passage=original["sources"]["items"],
        literal_span=original["value"] | {"title": "Literal Span"},
    )
    claim["required"] = list(claim["properties"])
    return result


def specification(v4: dict) -> dict:
    schemas = [schema(n) for n in range(1, 6)]
    ordered = json.dumps(schemas, separators=(",", ":")).encode()
    protocol = Path("docs/research/TRACK_A_FINAL_DEVELOPMENT_PROTOCOL.md")
    if (
        hashlib.sha256(ordered).hexdigest() != ORDERED
        or hashlib.sha256(protocol.read_bytes()).hexdigest() != PROTOCOL
        or not arch_b.matches_treatment(v4)
    ):
        raise ValueError("V5 identity mismatch")
    return v4 | dict(version=VERSION, schema=ORDERED, amendment=v4["amendment"] | PINS)


def matches(spec: dict) -> bool:
    amendment = spec.get("amendment", {})
    return (
        spec.get("version") == VERSION
        and spec.get("schema") == ORDERED
        and spec.get("prompt") == arch_b.seal(arch_b.PROMPT)
        and all(amendment.get(k) == v for k, v in PINS.items())
        and amendment.get("citations") == arch_b.CITATIONS
        and amendment.get("diagnostic_schema") == arch_b.TRACE_SCHEMA
    )


class Rejection(ValueError):
    """Private reason only. The external category remains schema_invalid."""


def _boundary(text: str, i: int) -> bool:
    if i == 0 or i == len(text):
        return True
    left, right = text[i - 1], text[i]
    if any(
        c in "\u200c\u200d" or unicodedata.category(c).startswith("M")
        for c in (left, right)
    ):
        return False
    if (left.isalnum() or left == "_") and (right.isalnum() or right == "_"):
        return False
    if right.isdecimal() and left in "+-−.,":
        return False
    if (
        (left.isdecimal() or left in "+-−")
        and right in ".,"
        and text[i + 1 : i + 2].isdecimal()
    ):
        return False
    return True


def witness(text: str, value: str) -> None:
    if not value or value != value.strip():
        raise Rejection("invalid_literal")
    found = False
    i = text.find(value)
    while i >= 0:
        if _boundary(text, i) and _boundary(text, i + len(value)):
            if found:
                raise Rejection("ambiguous_literal")
            found = True
        i = text.find(value, i + 1)
    if not found:
        raise Rejection("invalid_literal")


def snapshot(rows: list) -> tuple:
    return tuple(
        tuple(r[k] for k in ("handle", "doc", "idx", "model", "text")) for r in rows
    )


def adapt(raw: str, store, shown: list, sent: tuple) -> dict:
    """Only the originating store and immutable fitted prefix can supply a witness."""
    try:
        if not isinstance(raw, str):
            raise ValueError
        record = arch_b._decode(raw)
        claims = record["claims"]
        if not isinstance(claims, list) or len(claims) > 1:
            raise ValueError
        if claims:
            claim = claims[0]
            if (
                not isinstance(claim, dict)
                or tuple(claim) != ("key", "passage", "literal_span")
                or claim["key"] != "answer"
                or not isinstance(claim["literal_span"], str)
            ):
                raise ValueError
    except (KeyError, ValueError, TypeError, RecursionError):
        raise Rejection("schema") from None
    try:
        if snapshot(shown) != sent:
            raise ValueError
        display = arch_b.display(store, shown)
        if not claims:
            return record
        label = claim["passage"]
        index = [row["handle"] for row in display].index(label)
    except (ValueError, KeyError, TypeError, RecursionError):
        raise Rejection("invalid_binding") from None
    value = claim["literal_span"]
    witness(display[index]["text"], value)
    return record | {"claims": [dict(key="answer", value=value, sources=[label])]}


def judge(store, site, q, result, raw, policy, *, sent):
    try:
        canonical = adapt(raw, store, result.shown, sent)
    except Rejection as exc:
        result.stats.update(
            status="schema_invalid",
            failure_code="schema_invalid",
            outcome="schema_invalid",
            proposed=0,
            explicit_empty=0,
        )
        return str(exc)
    # Includes the original strict outer order, flags, consistency and budgets.
    arch_b.judge(
        store, site, q, result, canonical, policy, is_owner=False, aliases=True
    )
    return result.stats["status"]


def validate_state(state: dict) -> None:
    """Additional closed V5 envelope around the existing trace and row validators."""
    import re

    from fedrag import v5_device
    from fedrag.track_a import CFG, receipt, seal

    def require(test):
        if not test:
            raise ValueError("invalid V5 checkpoint")

    def fields(obj, names):
        require(set(obj) == set(names.split()))

    def numeric(values):
        require(all(type(v) in (int, float) and v >= 0 for v in values))

    fields(
        state,
        "kind mode candidate identity dataset jobs sessions integrity leaks violations",
    )
    require(state["kind"] == "kaggle" and state["mode"] == "development")
    require(all(type(state[k]) is bool for k in ("integrity", "leaks", "violations")))
    c = state["candidate"]
    fields(c, "spec backend_sha libraries weights development_manifest diagnostics")
    spec = c["spec"]
    require(matches(spec) and c["diagnostics"] is True)
    require(c["development_manifest"] == seal(state["dataset"]) == receipt.MANIFEST)
    require(
        spec["amendment"]["cohort"] == receipt.MANIFEST
        and spec["amendment"]["assignments"] == receipt.ASSIGNMENTS
    )
    require(set(c["weights"]) == set(spec["bge_files"]))
    # Large files have a direct SHA-256 pin. Git blob IDs are checked at acquisition.
    for name, (_, pin) in spec["bge_files"].items():
        if len(pin) == 64:
            require(c["weights"][name] == pin)
    require(
        all(re.fullmatch(r"lib[\w.-]+\.so(?:\.\d+)*", key) for key in c["libraries"])
    )
    require(
        all(
            re.fullmatch("[0-9a-f]{64}", value)
            for value in (
                c["backend_sha"],
                *c["libraries"].values(),
                *c["weights"].values(),
            )
        )
    )
    peaks = {
        "peak_rss_bytes",
        "peak_host_used_bytes",
        "peak_vram_mib",
        "peak_gpu_utilization_pct",
    }
    for sid, session in state["sessions"].items():
        require(re.fullmatch("[0-9a-f]{32}", sid))
        require(
            set(session)
            <= peaks
            | {
                "checks",
                "pending_check",
                "elapsed_s",
                "gpu_elapsed_s",
                "layers",
                "device",
                "runtime",
            }
        )
        numeric(session[k] for k in peaks & session.keys())
        require(type(session["checks"]) is int)
        numeric([session["elapsed_s"], session["gpu_elapsed_s"]])
        require(session["gpu_elapsed_s"] <= arch_b.LIMIT)
        if "device" in session or "layers" in session:
            require(session["device"] in v5_device.T4 and session["layers"] == 37)
        if "runtime" in session:
            info = session["runtime"]
            fields(
                info,
                "free_disk_gib available_ram_gib device torch cuda_build gpu free_vram_gib vram_gib model_hashes pooling width query_prefix",
            )
            from fedrag.retrieval import BGE_QUERY_PREFIX

            require(
                info["device"] == "cuda"
                and info["gpu"] in v5_device.T4
                and info["model_hashes"] == c["weights"]
            )
            require(
                info["pooling"] == "normalized CLS"
                and info["width"] == 384
                and info["query_prefix"] == BGE_QUERY_PREFIX
            )
            require(
                all(
                    re.fullmatch(r"[0-9][0-9a-z.+-]{0,40}", info[k])
                    for k in ("torch", "cuda_build")
                )
            )
            numeric(
                info[k]
                for k in (
                    "free_disk_gib",
                    "available_ram_gib",
                    "free_vram_gib",
                    "vram_gib",
                )
            )
    if state["jobs"]:
        require(len(state["sessions"]) == 1)
        session = next(iter(state["sessions"].values()))
        require(
            session["checks"] == 6 and session["layers"] == 37 and "runtime" in session
        )
    for key, job in state["jobs"].items():
        fields(job, "run audit rows finished")
        if job["rows"] and job["rows"][-1].get("reserved"):
            fields(job["rows"][-1], "question reserved seconds routes policies")
        require(
            not any(
                row.get("reserved")
                for row in (job["rows"] if job["finished"] else job["rows"][:-1])
            )
        )
        require(
            re.fullmatch("[0-9a-f]{32}", job["run"]) and type(job["finished"]) is bool
        )
        audit = job["audit"]
        fields(audit, "assignment replication overlap sites")
        require(
            audit["replication"] == {str(CFG["distributions"][key.split("-")[0]]): 200}
        )
        require(len(audit["sites"]) == len(audit["overlap"]) == 5)
        for site, row in zip(audit["sites"], audit["overlap"], strict=True):
            fields(site, "documents chunks rank_s preparation_s index_bytes")
            numeric(site.values())
            require(len(row) == 5)
            numeric(row)
