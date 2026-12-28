"""Canonical, closed-world private ZIP. No raw completions, handles, traces or answer hashes."""

import json
import os
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import citation_first_cases as frozen

from .design import LIMITS, digest, encode, plan, require
from .report import METRICS, decide, integer, recount, summarize

PHASES = ("setup", *LIMITS, "shutdown", "complete")
STOPS = (
    "active",
    "finished",
    "deadline",
    "approval",
    "session",
    "schedule",
    "budget",
    "identity",
    "integrity",
    "smoke",
    "parcel",
    "tokens",
    "prefix",
    "parity",
    "binding",
    "privacy",
    "order",
    "admission",
    "grammar",
    "observation",
    "termination",
    "usage",
    "transport",
    "interrupted",
    "weights",
    "backend",
    "server",
    "preflight",
    "resource",
    "neutralized",
    "shutdown",
)
RESOURCES = (
    "peak_rss_bytes",
    "peak_vram_mib",
    "peak_gpu_utilization_pct",
    "peak_host_used_bytes",
)
META = (
    "arm",
    "seq",
    "scenario",
    "schema",
    "rank",
    "status",
    "h4",
    "permission",
    "tokens",
    "latency_us",
    "seal",
)
NAMES = (
    "manifest.json",
    "run.json",
    "accounting.json",
    "paired.json",
    "summary.json",
    "groups.json",
    "decision.json",
    "results.md",
    "SHA256SUMS",
)


def initial(mode, session):
    return dict(
        mode=mode,
        session=session,
        phase="setup",
        stop="active",
        reserved=0,
        completed=0,
        checked=0,
        template=0,
        tokenizer=0,
        elapsed_ms=0,
        times={p: 0 for p in PHASES[:-1]},
        resources=dict.fromkeys(RESOURCES),
        binary=None,
        libraries=None,
    )


def seal(row, run):
    return digest(
        encode([run["session"], {k: v for k, v in row.items() if k != "seal"}])
    )


def validate(run, rows, config):
    require(
        set(run) == set(initial("", "")) and run["mode"] in ("scripted", "synthetic")
    )
    require(re.fullmatch("[a-f0-9]{32}", run["session"]) and run["stop"] in STOPS)
    phase = run["phase"]
    require(phase in PHASES and (phase == "complete") == (run["stop"] == "finished"))
    require(
        set(run["times"]) == set(PHASES[:-1])
        and set(run["resources"]) == set(RESOURCES)
    )
    for p, ms in run["times"].items():
        require(
            integer(ms, 3600000) and (not ms or PHASES.index(p) <= PHASES.index(phase))
        )
    require(
        integer(run["elapsed_ms"], 3600000)
        and sum(run["times"].values()) == run["elapsed_ms"]
    )
    for k, v in run["resources"].items():
        require(v is None or integer(v, 100 if k.endswith("pct") else 2**50))
    for k in ("binary", "libraries"):
        require(
            (run[k] is None and (phase == "setup" or run["mode"] == "scripted"))
            or re.fullmatch("[a-f0-9]{64}", run[k] or "")
        )
    reserved, completed, checked = [
        run[k] for k in ("reserved", "completed", "checked")
    ]
    require(all(integer(n, 88) for n in (reserved, completed, checked)))
    require(checked <= completed <= reserved <= checked + 1)
    offset = {
        "setup": 0,
        "preflight": 0,
        "admission": 6,
        "study": 8,
        "shutdown": 88,
        "complete": 88,
    }[phase]
    require(offset <= checked <= reserved <= offset + LIMITS.get(phase, 0))
    for k in ("tokenizer", "template"):
        require(integer(run[k], 164))
    require(run["template"] - run["tokenizer"] in (0, 1))
    require(
        4 * ((max(0, reserved - 6) + 1) // 2)
        <= run["tokenizer"]
        <= run["template"]
        <= (
            0
            if phase in ("setup", "preflight")
            else 4 * ((max(0, checked - 6) // 2) + 1)
        )
    )
    require(len(rows) % 2 == 0 and len(rows) <= max(0, checked - 8) <= len(rows) + 2)
    if phase in ("shutdown", "complete"):
        require(len(rows) == 80 and run["template"] == run["tokenizer"] == 164)
    if phase == "complete":
        require(run["elapsed_ms"] < 3540000)
    if run["stop"] == "neutralized":
        require(phase == "admission" and checked == 7 and completed == 8)
    if phase == "complete" and run["mode"] == "synthetic":
        require(
            run["resources"]["peak_vram_mib"] and run["resources"]["peak_rss_bytes"]
        )
    cases = frozen.cases()
    for j, r in enumerate(rows):
        i = j // 2
        arm = config["schedule"][i] ^ (j % 2)
        require(set(r) == set(META) | set(METRICS) and r["seal"] == seal(r, run))
        require(
            encode([r["scenario"], r["seq"], r["arm"], r["schema"]])
            == encode([i, j + 9, arm, config["ordered_by_prefix"][arm][4]])
        )
        require(all(r[k] is v for k, v in recount(r, cases[i]).items()))


def account(run, rows):
    result = {}
    start = 0
    for name, cap in LIMITS.items():

        def count(key):
            return max(0, min(cap, run[key] - start))

        result[name] = dict(
            reserved=count("reserved"),
            completed=count("completed"),
            checked=count("checked"),
            uncertain=count("reserved") - count("completed"),
            unused=cap - count("reserved"),
        )
        start += cap
    return dict(
        phases=result,
        admission_checks=[
            dict(
                arm=arm,
                nonempty=True,
                rank=1,
                order=True,
                grammar=True,
                token_parity=True,
            )
            for arm in range(result["admission"]["checked"])
        ],
        closed_pairs=len(rows) // 2,
        unpaired_checked=result["study"]["checked"] - len(rows),
        template=run["template"],
        tokenizer=run["tokenizer"],
        unused=88 - run["reserved"],
        uncertain=run["reserved"] - run["completed"],
    )


def members(run, rows, config):
    validate(run, rows, config)
    summary, groups = summarize(rows)
    decision = decide(
        summary, groups, run["phase"] == "complete", run["stop"] == "neutralized"
    )
    accounting = account(run, rows)
    label = (
        "SCRIPTED ENGINEERING VALIDATION"
        if run["mode"] == "scripted"
        else "SYNTHETIC LOCAL BEHAVIOR"
    )
    lines = [
        f"# {label}",
        "",
        f"Closed pairs {len(rows) // 2}/40. Stop {run['stop']}. Decision {decision['outcome']}.",
        "No benchmark estimate or execution permission.",
        "",
        "|Measure|Control|Citation first|Wins|Losses|Unchanged|",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, table in summary["binary"].items():
        a, b = [s["counts"][k] for s in summary["arms"]]
        lines.append(
            f"|{k}|{a}|{b}|{table['wins']}|{table['losses']}|{table['unchanged']}|"
        )
    files = {
        name: encode(obj)
        for name, obj in zip(
            NAMES[:-2],
            (config, run, accounting, rows, summary, groups, decision),
            strict=True,
        )
    }
    files["results.md"] = ("\n".join(lines) + "\n").encode()
    files["SHA256SUMS"] = "".join(
        f"{digest(v)}  {k}\n" for k, v in files.items()
    ).encode()
    return files


def save(path: Path, run, rows, config):
    files = members(run, rows, config)
    temp = path.with_suffix(".tmp")
    with ZipFile(temp, "w", compression=ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    os.replace(temp, path)


def verify(path: Path):
    require(path.stat().st_size <= 2000000)
    with ZipFile(path) as z:
        require(tuple(z.namelist()) == NAMES and not z.comment)
        require(
            all(
                m.file_size <= 1000000 and not m.comment and not m.extra
                for m in z.infolist()
            )
        )
        files = {n: z.read(n) for n in NAMES}
    run = json.loads(files["run.json"])
    rows = json.loads(files["paired.json"])
    require(files == members(run, rows, plan()))
    return dict(
        mode=run["mode"],
        phase=run["phase"],
        stop=run["stop"],
        calls=account(run, rows),
        decision=json.loads(files["decision.json"]),
        sha256=digest(path.read_bytes()),
    )
