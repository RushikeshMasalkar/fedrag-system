import json
import math
from pathlib import Path

import pytest

from fedrag.evaluation import ranked_metrics, score_answer
from fedrag.reporting import ranks
from fedrag.scenarios import Plan, estimate, generate
from fedrag.schema import words


def test_design_reproducible_and_labels_separate(tmp_path):
    p = Plan.read("pilot")
    groups = generate(p, tmp_path / "one")
    again = generate(p, tmp_path / "two")
    assert estimate(p, groups) == estimate(p, again)
    different = generate(Plan.read("pilot", seeds=[0]), tmp_path / "varied")
    assert all(a.fingerprint != b.fingerprint for a, b in zip(groups, different))
    assert len({q.id for g in groups for q in g.queries}) == 16
    assert sum(g.empty for g in groups) == 2
    old, new = [g for g in groups if g.scenario == "S12"]
    assert (
        old.queries[0].query == new.queries[0].query
        and old.fingerprint != new.fingerprint
    )
    assert (
        old.labels()[old.queries[0].id]["aliases"]
        != new.labels()[new.queries[0].id]["aliases"]
    )
    counts = []
    for g in groups:
        (q,) = g.queries
        assert set(json.loads((g.folder / "queries.json").read_text())[0]) == {
            "id",
            "query",
        }
        truth = g.labels()[q.id]
        assert not set(words(q.query)) & set(truth["aliases"])
        total = 0
        for i in range(5):
            docs = json.loads((g.folder / f"{i}.json").read_text())
            assert docs or g.scenario == "S10"
            label = g.labels(i)[q.id]
            assert set(label["gold"]) <= {r["id"] for r in docs}
            assert all(not r["metadata"] for r in docs)
            for r in docs:
                if r["id"] not in label["gold"]:
                    assert not set(words(r["text"])) & set(truth["aliases"])
            total += bool(label["gold"])
            if g.scenario == "S15":
                assert label["answer"] is None
        counts.append(total)
    old.verify()
    (old.folder / "gold-0.json").write_text("{}")
    with pytest.raises(ValueError):
        old.verify()
    assert counts == [5, 4, 3, 2, 1, 0, 5, 4, 5, 3, 5, 5, 5, 2, 5, 2]


def test_profile_instances_and_cost(tmp_path):
    for name, count, calls in (
        ("pilot", 16, 78),
        ("standard", 80, 390),
        ("extended", 320, 1560),
    ):
        p = Plan.read(name)
        groups = generate(p, tmp_path / name)
        b = estimate(p, groups)
        assert b["questions"] == count and b["max_calls"] == calls
        assert len({q.id for g in groups for q in g.queries}) == count
    with pytest.raises(ValueError):
        Plan.read("extended", seeds=[1, 1])
    with pytest.raises(ValueError):
        Plan.read("pilot", retrieval_only=True, ablate=True)
    with pytest.raises(ValueError):
        Plan.read("pilot", clients=4)


def test_ranking_document_scope_and_means():
    x = ranked_metrics(["d", "d", "a", "b"], {"a", "b", "c"}, 3)
    assert x["mrr"] == 0.5 and x["precision"] == x["recall3"] == 2 / 3
    assert x["recall1"] == 0 and x["hit"] and x["retrieved"] == 3
    gain = 1 / math.log2(3) + 0.5
    assert x["ndcg"] == pytest.approx(gain / (1 + gain))
    missing = ranked_metrics([], set(), 3)
    assert missing["empty"] and missing["mrr"] is missing["recall1"] is None
    agg = ranks([x, missing, ranked_metrics(["x"], {"x"}, 3)])
    assert agg["micro_recall1"] == 0.25 and agg["recall1"] == 0.5
    assert agg["recall1_n"] == 2 and agg["no_gold"] == 1
    assert ranked_metrics([], {"a"}, 1)["recall5"] == 0


def test_em_f1_and_conditional_coverage():
    assert score_answer("The iris!", ["iris"])["em"]
    assert score_answer("iris", ["red iris"])["f1"] == pytest.approx(2 / 3)
    assert score_answer("", [])["em"] is None
    assert score_answer("guess", [])["selective_correct"] is False
    assert score_answer("", ["iris"])["selective_correct"] is None


def test_notebooks():
    for name, n in (("FedRAG_Kaggle", 14), ("FedRAG_MultiScenario_Kaggle", 23)):
        book = json.loads(Path("notebooks", name + ".ipynb").read_text())
        assert (
            book["nbformat"] == 4
            and len({c["id"] for c in book["cells"]}) == len(book["cells"]) == n
        )
        for i, c in enumerate(book["cells"], 1):
            assert f"{i} · " in c["source"][0]
            if c["cell_type"] == "code":
                assert not c["outputs"] and c["execution_count"] is None
                compile("".join(c["source"]), name, "exec")
    assert 'PROFILE = "pilot"' in "".join(c for c in book["cells"][1]["source"])
