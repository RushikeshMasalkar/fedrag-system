"""Immutable synthetic experiment inputs. No benchmark launcher or data."""

import json
from hashlib import sha256
from pathlib import Path

import citation_first as cf
import citation_first_cases as frozen

from fedrag import kaggle
from fedrag.track_a import arch_b

ROOT = Path(__file__).resolve().parents[2]
VERSION = "track-a.citation-first-behavior.v1"
LIMITS = dict(preflight=6, admission=2, study=80)
MODEL = "qwen3-8b"
REV = "07ebe812301319d9947477e3a94ab8aa587bb3af"
WEIGHTS = "a7676d257b10f3ce23aedba45e64ba61a5aa295f0009d87c5627f6c026a8f35f"
BEACON = (
    "Who designed the lunar beacon?",
    ("The lunar beacon was designed by Mira Vale in a coastal workshop.",),
)
SCHEMAS = [
    "9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015",
    "f88276464526ed71c753ee83684281ad14255b940b4686b5922d6ccbfa67c79a",
]
GRAMMARS = """199c3a30873a758c0c8e435462bf635ea752801c89be90e14c759ff975e90561
f9e1c8b9c12ba7a51ee373755c3d453a9bcab01a1d5d94af8fecda55358c0035
f40fd14d746dc78f62844c6c894a9668a9316ce9dc0814f7c9e7ad4026a0cb96
a377622db206a31caa67926d2257eeb6a8219016fde53b39c728ab3f9b3f988f
cba3c160d40132e2f810e327ec3666414b546a44a3d432e0d8f96cb22f8d8ec1
7fa8b4645587fceeef5fac225d4a6e691c14b87595683fcc7da2d2989ea52ba9
d9eb6a1925ec7d183b9554ada3a1b6baa4629fadb8875fc730c1fd82b06fa3f4
b5cf1534d81287a5505b13cd68425c08a9271045a017aa0e9391bf6ad2ce0060
776fd37cafb97faa42e2c3362f75246a0741817b365f3a8397d2ad12e11cebb5
34f23c575704821e71461c221b25f8746ab30e698ff93fb5c1163d4ee98d1f9f
"""
FIELDS = [
    "content",
    "stop_type",
    "stopping_word",
    "truncated",
    "generation_settings/grammar",
    "generation_settings/grammar_lazy",
    "generation_settings/grammar_triggers",
]


class Stop(Exception):
    """Only fixed categories may cross the worker boundary."""


def require(ok, code="integrity"):
    if not ok:
        raise Stop(code)


def encode(obj, *, ordered=False):
    return json.dumps(
        obj, sort_keys=not ordered, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(data):
    return sha256(data).hexdigest()


def contract(arm, n):
    return (arch_b.model_schema, cf.schema)[arm](n)


def source():
    paths = [
        ROOT / p
        for p in (
            "run",
            "pyproject.toml",
            "uv.lock",
            "configs/kaggle.yaml",
            "tests/citation_behavior.py",
            "tests/citation_first.py",
            "tests/citation_first_cases.py",
        )
    ]
    for folder, pattern in [
        ("src/fedrag", "*.py"),
        ("tests/behavior", "*.py"),
        ("configs/synthetic/parcel", "*.json"),
    ]:
        paths.extend((ROOT / folder).rglob(pattern))
    return digest(
        encode({str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths})
    )


def plan():
    require(
        digest((ROOT / "tests/citation_first.py").read_bytes())
        == "98b4284c427c22597e965bdcb0c562910aa2333d17367eea37330c89f7f3d1f7"
    )
    require(
        digest((ROOT / "tests/citation_first_cases.py").read_bytes())
        == "c7576ed5e3fce0a42e1f784e5fe44c3be860fcf014b3ee50f1768fe617183287"
    )
    require(
        frozen.fixture_digest()
        == "98269bc600a5f9c924f3639c87c9e69b22883e5b667593f0e191c31f7aae2cae"
    )
    schemas = [[contract(a, n) for n in range(1, 6)] for a in range(2)]
    require(
        [digest(encode(s, ordered=True)) for s in schemas] == SCHEMAS
        and schemas[0] == schemas[1]
    )
    require(
        digest(GRAMMARS.encode())
        == "f691754bf6933c474a988f244d993ad56c82e69bdb101c5a7f642d8f9432e7ab"
    )
    cases = frozen.cases()
    require(
        len(cases) == 40
        and sum(bool(c.answers) for c in cases) == 30
        and sum(c.control_first for c in cases) == 20
        and all(len(c.passages) == 5 for c in cases)
    )
    return dict(
        version=VERSION,
        source=source(),
        fixture=frozen.fixture_digest(),
        schemas=SCHEMAS,
        ordered_by_prefix=[
            [digest(encode(s, ordered=True)) for s in arm] for arm in schemas
        ],
        grammars=GRAMMARS.splitlines(),
        llama=kaggle.COMMIT,
        release=kaggle.TAG,
        archives=kaggle.ASSETS,
        flags=kaggle.flags(0),
        model=MODEL,
        revision=REV,
        weights=WEIGHTS,
        limits=LIMITS,
        seconds=3600,
        temperature=0,
        completion=256,
        safety=32,
        device="T4",
        observation=FIELDS,
        schedule=[int(not c.control_first) for c in cases],
        approval="PENDING HUMAN APPROVAL",
    )
