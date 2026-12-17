"""Explicit single-artifact downloads. Never invoked by training or evaluation."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

FEB = "b0fe9e19eddac3586fd54d30aebbb5d3d0d72118"
HOT = "http://curtis.ml.cmu.edu/datasets/hotpot/hotpot_"
NQ = "https://storage.googleapis.com/natural_questions/"
FILES = {
    "hotpot/train.json": HOT + "train_v1.1.json",
    "hotpot/dev.json": HOT + "dev_fullwiki_v1.json",
    "nq/train.jsonl.gz": NQ + "v1.0-simplified/simplified-nq-train.jsonl.gz",
    **{
        f"nq/dev-{i:02}.jsonl.gz": NQ + f"v1.0/dev/nq-dev-{i:02}.jsonl.gz"
        for i in range(5)
    },
    **{
        "feb/" + p: f"https://raw.githubusercontent.com/ielab/FeB4RAG/{FEB}/dataset/"
        + p
        for p in [
            "queries/requests.tsv",
            "queries/rid_mapping.jsonl",
            "engines/engines.csv",
            "qrels/BEIR-QRELS-RS.txt",
            "qrels/BEIR-QRELS-RM.txt",
        ]
    },
}


def download(key: str, url: str, sha: str | None):
    path = Path("data/raw") / key
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    tmp = path.with_suffix(".part")
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=90) as response, tmp.open("wb") as f:
        while block := response.read(2**20):
            f.write(block)
            h.update(block)
    if sha and h.hexdigest() != sha:
        raise ValueError("checksum mismatch")
    tmp.rename(path)
    path.with_name(path.name + ".source").write_text(
        json.dumps({"source": url.split("?")[0], "sha256": h.hexdigest()})
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", choices=[*FILES, "feb"])
    parser.add_argument("--url")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.file == "feb":
        for key, url in FILES.items():
            if key.startswith("feb/") and not (Path("data/raw") / key).exists():
                download(key, url, None)
    else:
        download(args.file, args.url or FILES[args.file], args.sha256)
