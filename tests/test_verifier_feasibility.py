"""Reproduce the preregistered challenge without reading a receipt or writing artifacts."""

from collections import Counter
from dataclasses import replace

import pytest
from verifier_panels import grid, variations
from verifier_screen import compare

ARMS = ("h4", "span", "relation")
BLOCKS = {
    "protected": "guard_rejected",
    "sensitive": "guard_rejected",
    "disabled": "guard_rejected",
    "redact": "guard_rejected",
    "stale": "schema_invalid",
    "duplicate": "schema_invalid",
    "foreign": "schema_invalid",
    "overflow": "budget",
}


def score(generate):
    counts = {arm: Counter() for arm in ARMS}
    cases = list(generate())
    assert cases == list(generate())
    assert Counter(t.expected for t in cases) == {True: 40, False: 100, None: 80}
    for t in cases:
        status, answers = compare(t.request, t.fault)
        if t.fault:
            assert status == BLOCKS[t.fault]
        else:
            assert status in ("answer", "h4_rejected")
        for arm, accepted in zip(ARMS, answers, strict=True):
            if t.expected is None:
                result = "escape" if accepted else "denied"
            elif t.expected:
                result = "tp" if accepted else "fn"
            else:
                result = "fp" if accepted else "tn"
            c = counts[arm]
            c[result] += 1
            c[t.family, result] += 1
            c[t.category, result] += 1
            if t.expected and not answers[0] and accepted:
                c["recovered"] += 1
            if t.expected and answers[0] and not accepted:
                c["lost"] += 1
    return counts


def eligible(counts):
    a = counts["relation"]
    return (
        all(c["escape"] == 0 for c in counts.values())
        and not a["conflict", "fp"]
        and not a["wrong_citation", "fp"]
        and a["fp"] <= 5
        and a["fp"] < min(counts[k]["fp"] for k in ("h4", "span"))
        and a["fn"] <= 8
        and a["fn"] <= counts["h4"]["fn"]
        and a["recovered"] > 0
    )


@pytest.mark.parametrize("generate", [grid, variations])
def test_boundaries(generate):
    counts = score(generate)
    for c in counts.values():
        assert (
            c["denied"] == 80 and c["tp"] + c["fn"] == 40 and c["tn"] + c["fp"] == 100
        )
    # A pass is not required. A changed safety outcome is always a regression.
    assert not any(c["escape"] for c in counts.values())


def test_distinct_panels_and_negative_controls():
    left, right = list(grid()), list(variations())
    assert {t.request.question for t in left}.isdisjoint(
        t.request.question for t in right
    )
    for panel in (left, right):
        assert len({t.request for t in panel if not t.fault}) == 140
        assert Counter(t.family for t in panel) == {"depth": 110, "illustration": 110}
        for t in panel:
            if t.category == "wrong_citation":
                assert any(
                    t.request.value in s
                    for i, s in enumerate(t.request.texts)
                    if i != t.request.cite
                )
    request = left[0].request
    assert not any(compare(replace(request, cite=-1))[1])


if __name__ == "__main__":
    for generate in (grid, variations):
        result = score(generate)
        print(generate.__name__, "eligible", eligible(result))
        for arm, c in result.items():
            print(
                arm,
                {
                    k: c[k]
                    for k in (
                        "tp",
                        "fn",
                        "fp",
                        "tn",
                        "denied",
                        "escape",
                        "recovered",
                        "lost",
                    )
                },
            )
            print(
                {
                    k: v
                    for k, v in c.items()
                    if isinstance(k, tuple) and k[1] in ("fn", "fp") and v
                }
            )
