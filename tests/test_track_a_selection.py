"""Offline invariants for the single locked question-only partition."""

from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from eligibility_order import eligible, order
from selection_fixtures import SEEDS, suite
from selection_study import LocalRows, evaluate, ledger, pack, report, summarize

from fedrag import grounding
from fedrag.retrieval import Store
from fedrag.schema import Claim, Document, Packet, Query, Settings
from fedrag.track_a import arch_b, local

DOCS = Path("docs/research")


def test_precomparison_locks():
    for path, expected in (
        (
            DOCS / "TRACK_A_EVIDENCE_SELECTION_PROTOCOL.md",
            "168788792cb31720c85454fb4c9e2739df8500f59c7a2cafed1d4cc4ed87dd22",
        ),
        (
            Path("tests/selection_fixtures.py"),
            "af445e8e7320dd4429a2ef81944f44f6ca0e78d9ee856e11e8730bc34866baac",
        ),
        (
            Path("tests/eligibility_order.py"),
            "5020036a6a0f7cca1db65ca5d7db2d14aeb60d82efc78f09344d66fab899eded",
        ),
    ):
        assert sha256(path.read_bytes()).hexdigest() == expected


def test_stable_membership_and_h4_question_side():
    h = "0" * 32
    packet = Packet(
        client_id=0,
        query_id="q",
        model_version="mock",
        claims=[Claim(key="answer", value="quartz", sources=[h])],
    )
    assert order("", ()) == ()
    assert order("Who?", ("x", "y")) == (0, 1)
    assert order("alpha", ("x", "y")) == (0, 1)
    assert order("alpha", ("alpha",)) == (0,)
    assert order("X９ R2", ("X９", "R2 X９", "R2 X９", "R2")) == (1, 2, 0, 3)
    for p in suite():
        for rows in p.owners:
            texts = tuple(r.text for r in rows)
            expected = []
            for i, text in enumerate(texts):
                # Supply a known value absent from every question to isolate H4's query check.
                passed = grounding.verified(
                    p.query, packet, [dict(handle=h, text=text + " quartz")]
                )
                assert passed == eligible(p.query, text)
                if passed:
                    expected.append(i)
            indices = order(p.query, texts)
            assert indices == order(p.query, texts)
            assert sorted(indices) == list(range(len(rows)))
            assert indices == tuple(
                expected + [i for i in range(len(rows)) if i not in expected]
            )
            assert texts == tuple(r.text for r in rows)


def test_annotation_and_other_client_blindness():
    pair = next(suite())
    original = evaluate(pair)
    changed = replace(
        pair,
        truth=replace(pair.truth, value="Other"),
        family=99,
        seed=0,
        variant=99,
        owners=tuple(
            tuple(
                replace(r, fact=None, page="other", decoy=True, protected=True)
                for r in rows
            )
            for rows in reversed(pair.owners)
        ),
    )
    # Swapping client labels and changing every annotation changes scoring only.
    for before, after in zip(original, evaluate(changed), strict=True):
        for arm, relabeled in zip(before, after, strict=True):
            assert [v.prefix for v in arm] == [v.prefix for v in reversed(relabeled)]
            assert not any(v.useful for v in relabeled)
    assert all(v.useful for v in original[1][1])
    other = replace(
        pair, owners=(pair.owners[0], (replace(pair.owners[1][0], text="Unknown"),))
    )
    for before, after in zip(original, evaluate(other), strict=True):
        assert [a[0] for a in before] == [a[0] for a in after]


def test_binding_after_reorder_and_truncation():
    pair = next(p for p in suite() if p.family == 17)
    texts = tuple(r.text for r in pair.owners[0])
    store = LocalRows(texts)
    indices = order(pair.query, texts)
    pre, post = pack(pair.query, store, indices)
    assert pre.tokens > 1760 >= post.tokens and len(post.indices) == 4
    shown = [store.rows[i] for i in post.indices]
    labels = arch_b.model_schema(len(shown))["$defs"]["DirectAnswerV4Claim"][
        "properties"
    ]["sources"]["items"]["enum"]
    assert labels == [r["handle"] for r in arch_b.display(store, shown)]

    def bind(label, resolver):
        return arch_b._resolve({"claims": [{"sources": [label]}]}, resolver, shown)[
            "claims"
        ][0]["sources"]

    for label, i in zip(labels, post.indices, strict=True):
        assert bind(label, store) == [store.rows[i]["handle"]]
    with pytest.raises(KeyError):
        bind("P5", store)
    with pytest.raises(ValueError):
        bind("P1", LocalRows(texts))
    with pytest.raises(ValueError, match="No whole passage"):
        pack("Who?", LocalRows(("wall " * 2000,)), (0,))


@pytest.mark.parametrize("value,public", [("Mira Vale", False), ("Secret Vale", True)])
def test_title_guard_after_promotion(tmp_path, value, public):
    query = Query(id="q", query="Who designed the northern tower?")
    store = Store(tmp_path / "titles", Settings(disclose=True))
    try:
        store.ingest(
            [
                Document(
                    id="0",
                    title="Field notes",
                    text="Wildflowers grow beside the river.",
                ),
                Document(
                    id="1",
                    title=value,
                    metadata={"public_title": public},
                    text=f"{value} designed the northern tower in the old city district.",
                ),
            ]
        )
        rows = [
            dict(r) for r in store.db.execute("SELECT * FROM chunks ORDER BY rowid")
        ]
        promoted = order(query.query, tuple(r["text"] for r in rows))
        assert promoted == (1, 0)
        for indices in ((0, 1), promoted):
            result = local.Result(stats={}, trace={}, shown=[rows[i] for i in indices])
            raw = dict(
                evidence_status="sufficient_single_passage",
                support_check=dict.fromkeys(arch_b.SUPPORT_FLAGS, True),
                claims=[
                    dict(
                        key="answer", value=value, sources=[f"P{indices.index(1) + 1}"]
                    )
                ],
            )
            arch_b.judge(
                store,
                0,
                query,
                result,
                raw,
                local.context(store),
                is_owner=True,
                aliases=True,
            )
            assert result.stats["status"] == "guard_rejected"
            assert result.stats["original_source"] == "title"
            assert result.trace["title_sensitive"] is public
            assert not result.stats["permission"] and result.wire is None
            assert "title_sensitive" not in result.stats
            assert result.trace["cited_rank"] == indices.index(1) + 1
    finally:
        store.db.close()


def test_paired_reproduction_and_regressions():
    results = [(p, evaluate(p)) for p in suite()]
    assert len({p.truth.subject for p, _ in results}) == len(results) == 300
    assert len(list(ledger(results))) == 1200
    assert (
        "\n".join(report(results))
        == (DOCS / "diagnostics/track-a-selection-tables.md").read_text()
    )
    totals: Counter[str] = Counter()
    losses = set()
    for p, stages in results:
        d = summarize(p, stages, 1)
        totals.update(d)
        if d["pair_useful_loss"]:
            losses.add((p.family, p.seed))
        if p.family in (5, 18):
            assert d["exit"] == 0
        if p.family == 17:
            assert d["pair_trap"] and d["ttrim"] == 2 and not d["ctrim"]
        if p.family == 15:
            assert d["pair_lexical_keep"] and d["pair_useful_neither"]
        if p.family == 10:
            assert d["pair_joint_neither"]
        for arm, pre in zip(stages[1], stages[0], strict=True):
            for fitted, initial in zip(arm, pre, strict=True):
                assert fitted.prefix.tokens <= 1760
                assert (
                    fitted.prefix.indices
                    == initial.prefix.indices[: len(fitted.prefix.indices)]
                )
    assert {(f, s) for f in (7, 8, 11, 17) for s in SEEDS} <= losses
    assert [totals["pair_joint_" + k] for k in ("keep", "loss", "gain", "neither")] == [
        49,
        0,
        113,
        138,
    ]
    assert totals["exit"] == 123 and totals["pair_trap"] == 45
