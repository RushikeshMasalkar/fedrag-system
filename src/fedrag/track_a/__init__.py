"""Bounded single-hop development and locked evaluation."""

import hashlib
import json
from pathlib import Path

CONFIG = Path("configs/track_a.json")
PIN = "aecc593c6b4809434f52554514d893666d93a4f5d923c7491b40a542e801e1f6"
if hashlib.sha256(CONFIG.read_bytes()).hexdigest() != PIN:
    raise ValueError("protocol mismatch")
CFG = json.loads(CONFIG.read_text())
SEEDS = CFG["seeds"]
POLICIES = CFG["policies"]


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def seal(value):
    return hashlib.sha256(encode(value)).hexdigest()
