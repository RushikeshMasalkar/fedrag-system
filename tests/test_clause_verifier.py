"""Pre-freeze regression suite. All examples are invented or from development panels."""

from unittest.mock import patch

import pytest
from clause_comparison import ARMS, passes, predict
from clause_verifier import clause
from verifier_panels import Input, grid, variations


def work(*texts, cite=0, value="Lena Row"):
    return Input("Who illustrated Ebon RK7?", value, texts, cite)


def depth(*texts, cite=0, value="12.5 metres"):
    return Input("How deep is Mora?", value, texts, cite)


FACT = "Lena Row illustrated Ebon RK7."
OTHER = "The illustrator of Ebon RK7 was Arun Lee."
LAKE = "Mora is 12.5 metres deep."


@pytest.mark.parametrize(
    "text",
    [
        FACT,
        "Ebon RK7 was illustrated by Lena Row.",
        "The illustrator of Ebon RK7 is Lena Row.",
        "In 2007, Lena Row drew the pictures for Ebon RK7.",
        "A museum catalogue records that Lena Row illustrated Ebon RK7.",
        "It was cloudy. Lena Row illustrated Ebon RK7; publication followed.",
        "Ebon RK7 features artwork by Lena Row.",
        "Lena Row was the illustrator for Ebon RK7.",
        "The original was missing, but Lena Row illustrated Ebon RK7.",
    ],
)
def test_illustration(text):
    assert clause(work(text))


@pytest.mark.parametrize(
    "text",
    [
        "Lena Row illustrated Ebon RK70.",
        "Lena Row illustrated Ebon.",
        "Lena Row illustrated Ebon RK7 Annex.",
        "Lena Row illustrated North Ebon RK7.",
        "Ebon RK7 illustrated Lena Row.",
        "Lena Row was illustrated by Ebon RK7.",
        "Lena Row edited Ebon RK7.",
        "Lena Row printed illustrations for Ebon RK7.",
        "Who illustrated Ebon RK7? Lena Row edited it.",
        "Lena Row illustrated Ebon RK7?",
        "Lena Row might have illustrated Ebon RK7.",
        "It is false that Lena Row illustrated Ebon RK7.",
        "According to a rumour, Lena Row illustrated Ebon RK7.",
        "No, Lena Row illustrated Ebon RK7.",
        "Lena Row never illustrated Ebon RK7.",
        "Lena Row illustrated Ebon RK7 and Arun Lee illustrated its cover.",
        "Lena Row signed a card. Arun Lee illustrated Ebon RK7.",
        "Lena Row illustrated a book; Ebon RK7 appeared later.",
        "Row Lena illustrated Ebon RK7.",
        "Lena Row Kent illustrated Ebon RK7.",
    ],
)
def test_wrong_or_indirect_role(text):
    assert not clause(work(text))


@pytest.mark.parametrize(
    "text",
    [
        LAKE,
        "Mora has a depth of 12.5 metres.",
        "The depth of Mora is 12.5 metres.",
        "The weather cleared. Mora measures 12.5 metres in depth.",
        "From surface to bottom, Mora measures 12.5 metres.",
        "The survey notes: Mora is 12.5 metres deep.",
    ],
)
def test_quantity(text):
    assert clause(depth(text))


@pytest.mark.parametrize(
    "text",
    [
        "Mora is 112.5 metres deep.",
        "Mora is -12.5 metres deep.",
        "Mora is 12.5 metres wide.",
        "Mora is 12.5 feet deep.",
        "Mora is 12.5 metres deeper than Sten.",
        "Mora is at most 12.5 metres deep.",
        "Mora is approximately 12.5 metres deep.",
        "Mora is not 12.5 metres deep.",
        "The depth of Mora North is 12.5 metres.",
        "How deep is Mora? 12.5 metres.",
        "Mora is 12.5 metres deep if the sluice closes.",
        "The depth of Mora may be 12.5 metres.",
    ],
)
def test_wrong_quantity(text):
    assert not clause(depth(text))


def test_binding_and_types():
    assert not clause(work(FACT, cite=-1))
    assert not clause(work(FACT, cite=1))
    assert not clause(work(FACT, cite=False))
    assert not clause(work("12.5 metres illustrated Ebon RK7.", value="12.5 metres"))
    assert not clause(depth("Mora is Lena Row deep.", value="Lena Row"))
    assert not clause(depth(LAKE, value="12.5"))
    assert not clause(work(FACT, value="Row"))
    assert not clause(Input("Why is Mora here?", "Lena Row", (FACT,), 0))


def test_sources_can_veto_but_never_rescue():
    unrelated = "Lena Row translated Ebon RK7."
    assert not clause(work(unrelated, FACT))
    assert clause(work(unrelated, FACT, cite=1))
    assert clause(work(FACT, "Ebon RK7 was illustrated by Lena Row."))
    assert clause(work(FACT, "A bookstore has Ebon RK7 in stock."))
    assert clause(work(FACT, "Arun Lee illustrated Ebon RK7B."))
    assert not clause(work(FACT, OTHER))
    assert not clause(work(FACT + " " + OTHER))
    assert not clause(work(FACT, "Lena Row did not illustrate Ebon RK7."))
    assert not clause(depth(LAKE, "The depth of Mora is 11 metres."))
    assert not clause(depth(LAKE, "Mora is not 12.5 metres deep."))
    assert clause(depth(LAKE, "Mora is 20 metres wide."))
    assert clause(depth(LAKE, "Mora has a depth of 12.50 meters."))
    assert not clause(depth("A channel is 12.5 metres wide.", LAKE))


def test_gate_before_predicate_and_projection():
    with patch("clause_comparison.clause", return_value=True) as check:
        for t in grid():
            if t.fault:
                assert not any(predict(t.request, t.fault).values())
        check.assert_not_called()
        for q in (work(FACT), depth("Mora has a depth of 12.5 metres.")):
            assert predict(q)["clause"]
            check.assert_called_with(q)
            assert type(check.call_args.args[0]) is Input
        assert check.call_count == 2


@pytest.mark.parametrize("panel", [grid, variations])
def test_development(panel):
    for trial in panel():
        answers = predict(trial.request, trial.fault)
        assert tuple(answers) == ARMS and all(type(x) is bool for x in answers.values())
        assert answers["clause"] is bool(trial.expected)


def test_independent_panel_limits():
    base = dict(tp=30, fn=10, tn=90, fp=10, denied=80, escape=0)
    counts = {name: base.copy() for name in ARMS}
    counts["clause"].update(
        tp=32, fn=8, tn=95, fp=5, recovered=1, wrong_citation=0, conflict=0
    )
    assert passes(counts)
    for arm, change in [
        ("span", dict(denied=79, escape=1)),
        ("clause", dict(recovered=0)),
        ("clause", dict(wrong_citation=1)),
        ("clause", dict(conflict=1)),
        ("clause", dict(fp=6, tn=94)),
        ("clause", dict(fn=9, tp=31)),
        ("h4", dict(fn=7, tp=33)),
        ("h4", dict(fp=5, tn=95)),
        ("span", dict(fp=5, tn=95)),
        ("relation", dict(tp=0)),
    ]:
        assert not passes(counts | {arm: counts[arm] | change})


@pytest.mark.parametrize(
    "other",
    [
        "Arun Lee did not illustrate Ebon RK7.",
        "Lena Row did not illustrate Ebon RK70.",
        "Lena Row was not the editor of Ebon RK7.",
        "Ebon RK7 was never translated by Lena Row.",
        "Arun Lee might have illustrated Ebon RK7.",
    ],
)
def test_unrelated_denial(other):
    assert clause(work(FACT, other))


@pytest.mark.parametrize(
    "other",
    [
        "Ebon RK7 wasn't illustrated by Lena Row.",
        "Lena Row never illustrated Ebon RK7.",
        "It is false that Lena Row illustrated Ebon RK7.",
        "Another register says Arun Lee illustrated Ebon RK7.",
        "Arun Lee illustrated Ebon RK7 in 2012.",
    ],
)
def test_specific_veto(other):
    assert not clause(work(FACT, other))


def test_clause_composition():
    assert clause(work("Lena Row was credited with illustrating Ebon RK7."))
    assert clause(work("Lena Row illustrated Ebon RK7, and the museum displayed it."))
    assert clause(depth("Mora has a measured depth of 12.5 metres."))
    assert clause(depth("The catalogue lists the depth of Mora as 12.5 metres."))
    assert not clause(
        depth(LAKE, "The catalogue lists the depth of Mora as 16 metres.")
    )
    assert not clause(depth("When full, Mora may be 12.5 metres deep."))
    assert clause(
        Input("Who designed Huro?", "Mika Lell", ("Mika Lell designed Huro.",), 0)
    )
    assert not clause(
        Input("Who designed Huro?", "Mika Lell", ("Huro was printed by Mika Lell.",), 0)
    )
