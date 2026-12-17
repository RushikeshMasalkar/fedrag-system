import gzip
import json

import pytest

from fedrag.data import prepare
from fedrag.experiment import execute
from fedrag.schema import Settings


@pytest.mark.parametrize("ds", ["hotpot", "nq"])
def test_adapters(tmp_path, ds, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "data/raw" / ds
    path.mkdir(parents=True)
    for split in ["train", "dev"]:
        if ds == "hotpot":
            row = dict(
                _id=split,
                question="same question",
                answer="blue",
                context=[["doc", ["beacon glows blue."]], ["doc2", ["second fact"]]],
                supporting_facts=[["doc", 0], ["doc2", 0]],
            )
            (path / (split + ".json")).write_text(json.dumps([row]))
        else:
            row = dict(
                example_id=split,
                question_text="same question",
                annotations=[
                    dict(
                        yes_no_answer="NONE",
                        short_answers=[dict(start_token=1, end_token=2)],
                    )
                ],
            )
            if split == "train":
                row.update(document_text="is blue")
            else:
                row.update(document_tokens=[{"token": x} for x in ["is", "blue"]])
            with gzip.open(path / (split + ".jsonl.gz"), "wt") as f:
                f.write(json.dumps(row))
    m = prepare(Settings(dataset=ds))
    assert sum(x["pairs"] for x in m["clients"]) == 0
    assert len(m["files"]) == 2


def test_feb(tmp_path, monkeypatch):
    from pathlib import Path

    lock = Path("uv.lock").resolve()
    monkeypatch.chdir(tmp_path)
    Path("uv.lock").symlink_to(lock)
    p = Path("data/raw/feb")
    for d in ["engines", "queries", "qrels", "corpora/resource"]:
        (p / d).mkdir(parents=True)
    (p / "engines/engines.csv").write_text("name\nresource\n")
    (p / "queries/requests.tsv").write_text("1\tblue\n")
    (p / "corpora/resource/corpus.jsonl").write_text(
        json.dumps(dict(_id="abc", text="blue sea"))
    )
    for key, item in [("RS", "resource"), ("RM", "abc")]:
        (p / f"qrels/BEIR-QRELS-{key}.txt").write_text(f"1 Q0 {item} 2")
    report = execute(Settings(dataset="feb", clients=1))
    assert report["global_metrics"]["RM_ndcg10"] == 1
    assert report["global_metrics"]["RS_recall5"] == 1
