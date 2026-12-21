"""Kaggle-only helpers for staging, local model validation and verified pairing."""

import argparse
import json
import shutil
import sys
from pathlib import Path

import psutil
import torch
from check_bge_small import prepare_files
from huggingface_hub import hf_hub_download

from fedrag.hotpot_pilot import HUB, ORIGINAL, PARQUET, REV, sources
from fedrag.paired_retrieval import combine
from fedrag.pilot import CheckedEncoder, Pilot
from fedrag.retrieval import BGE_QUERY_PREFIX, checksum


def resources(device: str):
    info = dict(
        free_disk_gib=shutil.disk_usage(".").free / 2**30,
        available_ram_gib=psutil.virtual_memory().available / 2**30,
        device=device,
        torch=str(torch.__version__),
        cuda_build=torch.version.cuda,
    )
    if (
        sys.version_info[:2] != (3, 11)
        or info["free_disk_gib"] < 5
        or info["available_ram_gib"] < 4
    ):
        raise RuntimeError("check interpreter and free resources")
    if device == "cuda":
        x = torch.ones((4, 4), device="cuda")
        if not torch.equal(x @ x, x * 4):
            raise RuntimeError("CUDA matrix check failed")
        free, total = torch.cuda.mem_get_info()
        info.update(
            gpu=torch.cuda.get_device_name(),
            free_vram_gib=free / 2**30,
            vram_gib=total / 2**30,
        )
        if free < 4 * 2**30:
            raise RuntimeError("insufficient VRAM")
    return info


def fetch(mount: Path | None):
    raw = Path("data/raw/hotpot")
    raw.mkdir(parents=True, exist_ok=True)
    pins = ORIGINAL if mount and (mount / ORIGINAL["train"][0]).is_file() else PARQUET
    for name, _, _ in pins.values():
        source = (
            mount / name
            if mount
            else Path(
                hf_hub_download(
                    HUB,
                    "distractor/" + name,
                    repo_type="dataset",
                    revision=REV,
                    token=False,
                )
            )
        )
        dest = raw / name
        if not dest.is_symlink() and not dest.exists():
            dest.symlink_to(source.resolve(strict=True))
        if dest.resolve(strict=True) != source.resolve(strict=True):
            raise ValueError("different source in workspace")
    sources(raw)
    return dict(model_hashes=prepare_files(True), dataset=sorted(pins))


@torch.no_grad()
def check(c: Pilot):
    info = resources(c.device)
    hashes = prepare_files(False)
    encoder = CheckedEncoder(c)
    if (
        getattr(encoder.net[1], "pooling_mode", None) != "cls"
        or encoder.net.max_seq_length != 512
        or BGE_QUERY_PREFIX
        != "Represent this sentence for searching relevant passages: "
    ):
        raise ValueError("unsupported pooling or query encoding")
    probe = "How does retrieval work?"
    for query in (False, True):
        text = (BGE_QUERY_PREFIX if query else "") + probe
        tokens = encoder.net.tokenizer([text], return_tensors="pt").to(c.device)
        hidden = encoder.net[0].auto_model(**tokens).last_hidden_state[:, 0]
        expected = torch.nn.functional.normalize(hidden.float(), dim=1)
        actual = encoder([probe], query)
        if actual.shape != (1, 384) or actual.device.type != c.device:
            raise ValueError("unexpected model output")
        torch.testing.assert_close(actual, expected, atol=1e-5, rtol=1e-4)
    return dict(
        **info,
        model_hashes=hashes,
        pooling="normalized CLS",
        width=384,
        query_prefix=BGE_QUERY_PREFIX,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["device", "fetch", "check", "combine"])
    p.add_argument("--config")
    p.add_argument("--mount", type=Path)
    p.add_argument("--archives", nargs=3, type=Path)
    args = p.parse_args()
    if args.action == "combine":
        study = combine(*args.archives)
        print(
            json.dumps(
                dict(
                    common=study["common"],
                    missing=study["missing"],
                    paired=study["paired"],
                    sha256=checksum(args.archives[2]),
                )
            )
        )
    elif args.action == "fetch":
        print(json.dumps(fetch(args.mount)))
    else:
        c = Pilot.load(args.config)
        print(json.dumps(check(c) if args.action == "check" else resources(c.device)))


if __name__ == "__main__":
    main()
