"""Single-site prediction. Only the projected question and ranked texts enter a pair."""

import json
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

import citation_first as cf

from fedrag import generation, grounding, staged
from fedrag.coordination import Envelope, decide
from fedrag.retrieval import Store
from fedrag.schema import Document, Query
from fedrag.track_a import arch_b, local, study

from .design import FIELDS, MODEL, ROOT, Stop, contract, digest, encode, require


class Memory(Store):
    def __init__(self, settings):
        self.c = settings
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""CREATE TABLE docs(id TEXT PRIMARY KEY,raw TEXT);
            CREATE TABLE chunks(handle TEXT PRIMARY KEY,doc TEXT,text TEXT,model TEXT,idx TEXT);""")

    def ordered(self, docs):
        self.ingest(docs)
        rows = list(self.db.execute("SELECT * FROM chunks ORDER BY rowid"))
        require([r["text"] for r in rows] == [d.text for d in docs], "binding")
        return rows


def preflight(api):
    p = staged.Profile.read(ROOT / "configs/kaggle.yaml")
    p.fixture = ROOT / p.fixture
    generate = generation.generator(
        p.settings,
        direct_answer=True,
        local_api=api,
        local_model=MODEL,
        metrics=dict(completion_attempts=0, completion_responses=0),
    )
    marker, handle = "item-" + uuid.uuid4().hex[:6], uuid.uuid4().hex
    smoke = generate(
        "What is the item code? Return only the code.",
        [dict(handle=handle, text=f"The item code is {marker}.")],
    )
    require(
        smoke["claims"] == [dict(key="answer", value=marker, sources=[handle])], "smoke"
    )
    api.checked()
    (q,) = p.queries()
    wires = []
    for i in range(5):
        store = Memory(p.settings)
        with closing(store.db):
            (doc,) = json.loads(p.corpus(i).read_bytes())
            rows = store.ordered([Document.model_validate(doc)])
            packet = generation.Silo(i, store, generate).answer(q, rows)
            require(
                len(packet.claims) == 1
                and packet.claims[0].sources == [rows[0]["handle"]],
                "parcel",
            )
            wires.append(
                (
                    i,
                    Envelope(protocol="clean-claims.v1", packet=packet)
                    .model_dump_json()
                    .encode(),
                )
            )
            api.checked()
    outcome = decide(q, list(range(5)), wires, 2)
    require(
        outcome["answer"] == "violet"
        and not outcome["conflicts"]
        and len(outcome["claims"][0]["sources"]) == 5,
        "parcel",
    )


def request_pair(api, question, evidence):
    bodies = []
    counts = []
    for arm in (0, 1):
        packed, estimate = grounding.fit(api, arch_b.PROMPT, question, evidence, 256)
        require(packed == evidence, "prefix")
        fit_ids = api.last_ids
        body = dict(
            model=MODEL,
            temperature=0,
            max_tokens=256,
            messages=[
                dict(role="system", content=arch_b.PROMPT),
                dict(
                    role="user",
                    content=json.dumps(dict(question=question, evidence=packed)),
                ),
            ],
            response_format=dict(
                type="json_schema",
                json_schema=dict(
                    name="direct_answer_claims", schema=contract(arm, len(packed))
                ),
            ),
            verbose=True,
            response_fields=FIELDS,
        )
        prompt = api.aux("apply-template", body)["prompt"]
        ids = api.aux(
            "tokenize", dict(content=prompt, add_special=True, parse_special=True)
        )["tokens"]
        require(
            len(ids) == estimate
            and ids == fit_ids
            and (not counts or ids == counts[0]),
            "tokens",
        )
        counts.append(ids)
        bodies.append(body)
    require(
        bodies[0] == bodies[1]
        and encode(bodies[0], ordered=True) != encode(bodies[1], ordered=True),
        "parity",
    )
    return bodies, len(counts[0])


def ordered(obj, keys):
    if isinstance(obj, dict):
        seen = [k for k in obj if k in keys]
        require(seen == [k for k in keys if k in seen], "order")


def observe(res, arm, n, expected, prompt_tokens, opposite):
    # This is the server's accumulated piece string, not choices[].message.
    witness = res.get("__verbose", {})
    require(isinstance(witness, dict) and set(witness) == set(FIELDS), "observation")
    require(
        witness["truncated"] is False
        and witness["stop_type"] == "eos"
        and witness["stopping_word"] == "",
        "termination",
    )
    actual = digest(witness["generation_settings/grammar"].encode())
    require(actual != opposite, "neutralized" if arm == 1 and n == 1 else "grammar")
    require(
        witness["generation_settings/grammar_lazy"] is False
        and witness["generation_settings/grammar_triggers"] == []
        and actual == expected,
        "grammar",
    )
    raw = witness["content"]
    require(isinstance(raw, str), "observation")
    try:
        data = json.loads(raw, object_pairs_hook=arch_b._unique_pairs)
    except json.JSONDecodeError:
        data = None
    except ValueError:
        raise Stop("order") from None
    if isinstance(data, dict):
        ordered(data, cf.OUTER)
        ordered(data.get("support_check"), arch_b.SUPPORT_FLAGS)
        claims = data.get("claims")
        if isinstance(claims, list):
            for claim in claims:
                ordered(claim, (cf.CONTROL, cf.TREATMENT)[arm])
                if isinstance(claim, dict):
                    sources = claim.get("sources")
                    require(
                        isinstance(sources, list)
                        and len(sources) == 1
                        and sources[0] in arch_b._labels(n),
                        "binding",
                    )
    require(
        len(res["choices"]) == 1 and generation.completion_content(res) == raw.strip(),
        "observation",
    )
    usage = res.get("usage", {})
    require(usage.get("prompt_tokens") == prompt_tokens, "tokens")
    tokens = usage.get("completion_tokens")
    require(tokens is None or type(tokens) is int and 0 <= tokens <= 256, "usage")
    return raw, tokens


def judge(store, rows, q, raw, arm):
    try:
        decoded = cf.normalize(raw, len(rows)) if arm else arch_b._decode(raw)
    except (ValueError, TypeError, KeyError):
        decoded = {}
    result = local.Result(stats={}, shown=rows)
    arch_b.judge(
        store, 0, q, result, decoded, local.context(store), is_owner=False, aliases=True
    )
    stats = result.stats
    status = stats["status"]
    valid = status != "schema_invalid"
    require((result.wire is not None) == (status in ("answer", "empty")), "privacy")
    rank = 0
    if valid and decoded["claims"]:
        claim = decoded["claims"][0]
        rank = int(claim["sources"][0][1:])
        resolved = claim | {"sources": [rows[rank - 1]["handle"]]}
        require(result.proposal == dict(claims=[resolved]), "binding")
        if result.wire:
            packet = Envelope.model_validate_json(result.wire, strict=True).packet
            require(
                stats.get("permission") == 1
                and stats.get("h4") == 1
                and [c.model_dump() for c in packet.claims] == [resolved],
                "privacy",
            )
    return (decoded if valid else None), dict(
        status=status,
        rank=rank,
        permission=stats.get("permission"),
        h4=stats.get("h4"),
        title_denial=stats.get("revised") == "title_unsupported",
    )


def pair(api, inputs, first):
    question, texts = inputs
    q = Query(id="local", query=question)
    store = Memory(study.settings(Path(".")))
    with closing(store.db):
        rows = store.ordered(
            [
                Document(id=f"d{i}", title=f"Local folio {i}", text=t)
                for i, t in enumerate(texts)
            ]
        )
        evidence = arch_b.display(store, rows)
        bodies, count = request_pair(api, question, evidence)
        out = []
        for arm in (first, 1 - first):
            require(arch_b.display(store, rows) == evidence, "binding")
            res, elapsed = api.generate(bodies[arm], arm)
            raw, tokens = observe(
                res,
                arm,
                len(rows),
                api.grammar(arm, len(rows)),
                count,
                api.grammar(1 - arm, len(rows)),
            )
            decoded, row = judge(store, rows, q, raw, arm)
            if len(rows) == 1:
                require(row["rank"] == 1, "admission")
            out.append((arm, decoded, dict(**row, tokens=tokens, latency_us=elapsed)))
            api.checked()
        return out
