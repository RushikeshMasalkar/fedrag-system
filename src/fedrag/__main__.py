import argparse
import json
from pathlib import Path

from .schema import Query, Settings, models


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "action",
        choices=[
            "prepare",
            "build",
            "train",
            "evaluate",
            "run",
            "query",
            "fetch-model",
            "matrix",
        ],
    )
    p.add_argument("-c", default="configs/demo.yaml")
    p.add_argument("--query", default="What color is the beacon?")
    p.add_argument("--model", choices=models)
    p.add_argument("--set", default="{}", help="JSON overrides")
    a = p.parse_args()
    c = Settings.model_validate(
        {**Settings.load(a.c).model_dump(), **json.loads(a.set)}
    )
    if a.action == "fetch-model":
        from huggingface_hub import snapshot_download

        name, rev, *_ = models[a.model]
        print(
            snapshot_download(
                name,
                revision=rev,
                ignore_patterns=["*.bin", "onnx/*", "*.h5", "*.msgpack", "*.ot"],
            )
        )
    elif a.action == "matrix":
        from itertools import product

        import yaml

        dimensions = yaml.safe_load(Path("configs/matrix.yaml").read_text())
        for settings in product(*dimensions.values()):
            values = dict(zip(dimensions, settings))
            if values["encoder"] == "embedding" and values["algorithm"] != "frozen":
                continue
            if values["dataset"] == "feb" and (
                values["clients"] != 5
                or values["partition"] != "iid"
                or values["algorithm"] != "frozen"
                or values["synthesis"]
            ):
                continue
            if values["dataset"] != "hotpot":
                values["fullwiki"] = False
            if values["dataset"] == "feb":
                values["clients"] = 16
            print(
                Settings.model_validate({**c.model_dump(), **values}).model_dump_json()
            )
    elif a.action == "query":
        from .api import ask

        print(json.dumps(ask(c, Query(id="interactive", query=a.query)), indent=2))
    else:
        from .experiment import execute

        r = execute(c, a.action)
        print(r["path"], r.get("global_metrics", ""))
        answer = Path(r["path"]) / "answer.json"
        if answer.exists():
            print(answer.read_text())


if __name__ == "__main__":
    main()
