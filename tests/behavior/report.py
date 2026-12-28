"""Recount only closed pairs from bounded observations, in control/treatment order."""

from collections import Counter
from statistics import median

import citation_first_cases as frozen

from .design import require

ERRORS = {
    "missing",
    "unsupported",
    "incorrect_empty",
    "schema_failure",
    "guard",
    "budget",
    "h4_fail",
    "permission_denied",
    "title_denial",
}
METRICS = (
    "supported",
    "missing",
    "unsupported",
    "exact",
    "proposed",
    "schema_failure",
    "correct_empty",
    "incorrect_empty",
    "answerable_proposal",
    "released",
    "budget",
    "guard",
    "permission_denied",
    "title_denial",
    "citation_valid",
    "h4_pass",
    "h4_fail",
    "unchecked",
)
COSTS = ("tokens", "latency_us")


def integer(n, limit):
    return type(n) is int and 0 <= n <= limit


def recount(row, case):
    status = row["status"]
    require(
        status
        in (
            "schema_invalid",
            "empty",
            "budget",
            "guard_rejected",
            "h4_rejected",
            "answer",
        )
    )
    require(integer(row["rank"], 5) and type(row["title_denial"]) is bool)
    for key in ("h4", "permission"):
        require(row[key] is None or integer(row[key], 1))
    for key, cap in zip(COSTS, (256, 3600000000), strict=True):
        require(row[key] is None or integer(row[key], cap))
    empty = status == "empty"
    invalid = status == "schema_invalid"
    proposed = not (invalid or empty)
    guard = status == "guard_rejected"
    require(proposed == bool(row["rank"]))
    require(row["h4"] == {"answer": 1, "h4_rejected": 0}.get(status))
    if guard:
        require(row["permission"] in (0, 1))
    else:
        require(
            not row["title_denial"]
            and row["permission"] == (1 if row["h4"] is not None else None)
        )
    exact, missing = row["exact"], row["missing"]
    require(type(exact) is bool and type(missing) is bool)
    require(not exact or (proposed and case.answers))
    require(not missing or (proposed and status != "answer"))
    if exact:
        # Reconstruct all possible scores for an exact answer. No answer index is exported.
        require(
            any(
                all(
                    row[k] == v
                    for k, v in frozen.score(
                        case, dict(claims=[dict(value=a, sources=[f"P{row['rank']}"])])
                    ).items()
                )
                for a in case.answers
            )
        )
    supported = exact and bool(case.passages[row["rank"] - 1].supports)
    return dict(
        proposed=proposed,
        supported=supported,
        unsupported=proposed and not supported,
        missing=missing,
        exact=exact,
        correct_empty=empty and not case.answers,
        incorrect_empty=empty and bool(case.answers),
        schema_failure=invalid,
        answerable_proposal=proposed and bool(case.answers),
        released=status == "answer",
        budget=status == "budget",
        guard=guard,
        permission_denied=row["permission"] == 0,
        title_denial=row["title_denial"],
        citation_valid=proposed,
        h4_pass=status == "answer",
        h4_fail=status == "h4_rejected",
        unchecked=row["h4"] is None,
    )


def state(row):
    return next(
        (k for k in ("supported", "unsupported", "schema_failure") if row[k]), "empty"
    )


def ratio(n, d):
    return n / d if d else None


def arm_summary(rows, answerable):
    counts = {k: sum(r[k] for r in rows) for k in METRICS}
    n = len(rows)

    def denominator(k):
        if k in ("incorrect_empty", "answerable_proposal"):
            return answerable
        if k == "correct_empty":
            return n - answerable
        if k in ("h4_pass", "h4_fail"):
            return n - counts["unchecked"]
        if k == "citation_valid":
            return counts["proposed"]
        return n

    return dict(
        counts=counts,
        rates={k: ratio(counts[k], denominator(k)) for k in counts},
        answerable_exact=ratio(counts["exact"], answerable),
        conditional={
            k: ratio(counts[k], counts["proposed"])
            for k in ("supported", "missing", "unsupported")
        },
        positions=[sum(r["rank"] == i for r in rows) for i in range(1, 6)],
    )


def costs(pairs, key):
    def describe(values):
        present = [x for x in values if x is not None]
        return dict(
            median=median(present) if present else None,
            missing=len(values) - len(present),
        )

    delta = [
        b[key] - a[key] if None not in (a[key], b[key]) else None for a, b in pairs
    ]
    return dict(
        arms=[describe([p[i][key] for p in pairs]) for i in range(2)],
        delta=describe(delta),
        lower=sum(x is not None and x < 0 for x in delta),
        equal=delta.count(0),
        higher=sum(x is not None and x > 0 for x in delta),
    )


def subset(pairs):
    measures = {}
    for k in METRICS:
        cells = Counter((a[k], b[k]) for a, b in pairs)
        c, t = cells[True, False], cells[False, True]
        measures[k] = dict(
            both=cells[True, True],
            neither=cells[False, False],
            control_only=c,
            treatment_only=t,
            wins=c if k in ERRORS else t,
            losses=t if k in ERRORS else c,
            unchanged=len(pairs) - c - t,
        )
    answerable = sum(a["scenario"] < 30 for a, b in pairs)
    return dict(
        n=len(pairs),
        answerable=answerable,
        arms=[arm_summary([p[i] for p in pairs], answerable) for i in range(2)],
        binary=measures,
        transitions=dict(Counter(state(a) + "_to_" + state(b) for a, b in pairs)),
        both_propose_gain=sum(
            int(b["supported"]) - int(a["supported"])
            for a, b in pairs
            if a["proposed"] and b["proposed"]
        ),
        resources={k: costs(pairs, k) for k in COSTS},
    )


def summarize(rows):
    pairs = [
        sorted(rows[i : i + 2], key=lambda r: r["arm"]) for i in range(0, len(rows), 2)
    ]
    families = {
        name: subset(pairs[i * 5 : i * 5 + 5]) for i, name in enumerate(frozen.FAMILIES)
    }
    by_position = {str(i + 1): subset(pairs[i:30:5]) for i in range(5)}
    by_first = {
        str(i): subset([p for p in pairs if p[i]["seq"] < p[1 - i]["seq"]])
        for i in range(2)
    }
    return subset(pairs), dict(
        family=families, support_position=by_position, first_arm=by_first
    )


def decide(summary, groups, complete, neutralized=False):
    if neutralized:
        return dict(outcome="reject_neutralized")
    if not complete:
        return dict(outcome="partial")
    a, b = [s["counts"] for s in summary["arms"]]
    gain = b["supported"] - a["supported"]
    if gain < 0:
        return dict(outcome="reject_net_loss")
    improved = sum(
        v["arms"][1]["counts"]["supported"] > v["arms"][0]["counts"]["supported"]
        for v in groups["family"].values()
        if v["answerable"]
    )
    checks = dict(
        net=gain >= 3, families=improved >= 2, both=summary["both_propose_gain"] > 0
    )
    for k in ("missing", "unsupported"):
        checks[k] = a[k] > b[k]
        checks[k + "_conditional"] = min(a["proposed"], b["proposed"]) > 0 and (
            b[k] * a["proposed"] <= a[k] * b["proposed"]
        )
    for k in ("answerable_proposal", "correct_empty"):
        checks[k] = b[k] >= a[k]
    for k in ("budget", "guard", "schema_failure"):
        checks[k] = b[k] <= a[k]
    return dict(
        outcome="review_only" if all(checks.values()) else "inconclusive",
        zero_control_missing=a["missing"] == 0,
        checks=checks,
    )
