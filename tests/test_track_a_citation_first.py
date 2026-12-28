"""Order-only prototype on literal HTTP requests and scripted responses."""

import json
from collections import Counter
from itertools import product

import citation_first as cf
import httpx
import pytest
import test_track_a_citation_choice as v4
from citation_first_cases import cases, fixture_digest, score

from fedrag.schema import Query
from fedrag.track_a import arch_b, local, seal

build_site = v4.sites


def treatment_text(output):
    return json.dumps(
        output | {"claims": [{k: c[k] for k in cf.TREATMENT} for c in output["claims"]]}
    )


def activate(patch, count):
    patch.setattr(arch_b, "model_schema", cf.schema)
    patch.setattr(arch_b, "_decode", lambda raw: cf.normalize(raw, count))


def paired(monkeypatch, site, output, index=0, capacity=5, query=v4.QUERY):
    """Observe actual HTTPX bytes before the existing synthetic transport."""
    requests = []
    send = httpx.Client.send

    def capture(client, req, **kw):
        assert isinstance(client._transport, httpx.MockTransport)
        requests.append((req.url.path, req.content))
        return send(client, req, **kw)

    with monkeypatch.context() as patch:
        patch.setattr(httpx.Client, "send", capture)
        control, _ = v4.request(site, output, index, capacity=capacity, query=query)
        boundary = len(requests)
        activate(patch, capacity)
        trial, _ = v4.request(
            site, treatment_text(output), index, capacity=capacity, query=query
        )
    left, right = requests[:boundary], requests[boundary:]
    assert len(left) == len(right) == 2 * (6 - capacity) + 1
    assert left[:-1] == right[:-1]
    assert left[-1][0] == right[-1][0] == "/v1/chat/completions"
    a, b = (json.loads(part[-1][1]) for part in (left, right))
    assert a == b and left[-1][1] != right[-1][1]
    assert a["temperature"] == 0 and a["max_tokens"] == 256
    assert a["messages"][0]["content"] == arch_b.PROMPT
    assert a["model"] == "qwen3-8b"
    claim = a["response_format"]["json_schema"]["schema"]["$defs"][
        "DirectAnswerV4Claim"
    ]
    assert tuple(claim["properties"]) == cf.CONTROL
    claim["properties"] = {k: claim["properties"][k] for k in cf.TREATMENT}
    assert httpx.Request("POST", "http://localhost", json=a).content == right[-1][1]
    assert control.shown == trial.shown
    assert control.proposal == trial.proposal
    assert control.wire == trial.wire
    assert control.trace == trial.trace
    assert control.stats | {"generation_s": 0} == trial.stats | {"generation_s": 0}
    return control, trial


@pytest.mark.parametrize("count", range(1, 6))
def test_wire_order_and_fitted_prefix(monkeypatch, build_site, count):
    a, b = arch_b.model_schema(count), cf.schema(count)
    assert a == b and seal(a) == seal(b)
    for contract, keys in ((a, cf.CONTROL), (b, cf.TREATMENT)):
        assert tuple(contract["properties"]) == cf.OUTER
        assert (
            tuple(contract["$defs"]["SupportCheck"]["properties"])
            == arch_b.SUPPORT_FLAGS
        )
        claim = contract["$defs"]["DirectAnswerV4Claim"]
        assert tuple(claim["properties"]) == keys
        assert tuple(claim["required"]) == cf.CONTROL
        assert claim["properties"]["sources"]["items"]["enum"] == [
            f"P{j + 1}" for j in range(count)
        ]
    results = paired(monkeypatch, build_site(0), v4.claim(f"P{count}"), capacity=count)
    assert all(r.trace["cited_rank"] == count for r in results)


def test_literal_roundtrip_and_empty_flags():
    for n in range(1, 6):
        for j in range(1, n + 1):
            original = v4.claim(f"P{j}", 'Île “Ouest” 3.5 "Q" \\')
            raw = treatment_text(original)
            decoded = cf.normalize(raw, n)
            assert json.dumps(decoded) == json.dumps(original)
            assert treatment_text(decoded) == raw
            with pytest.raises(ValueError):
                cf.normalize(json.dumps(original), n)
    for flags in product((True, False), repeat=3):
        empty = dict(
            v4.EMPTY, support_check=dict(zip(arch_b.SUPPORT_FLAGS, flags, strict=True))
        )
        assert json.dumps(cf.normalize(json.dumps(empty), 1)) == json.dumps(empty)


def malformed():
    raw = treatment_text(v4.claim("P1"))
    for key in ("evidence_status", "subject_exact", "sources", "value"):
        yield raw.replace(f'"{key}":', f'"{key}": null, "{key}":')
    for key in ("claims", "support_check", "evidence_status"):
        obj = json.loads(raw)
        del obj[key]
        yield json.dumps(obj)
    for key in cf.TREATMENT:
        obj = json.loads(raw)
        del obj["claims"][0][key]
        yield json.dumps(obj)
    for src in (
        [],
        ["P0"],
        ["P3"],
        ["P1", "P1"],
        ["p1"],
        [" P1"],
        ["0" * 32],
        [1],
        None,
    ):
        obj = json.loads(raw)
        obj["claims"][0]["sources"] = src
        yield json.dumps(obj)
    obj = json.loads(raw)
    yield json.dumps(dict(reversed(list(obj.items()))))
    yield json.dumps(
        obj | {"support_check": dict(reversed(list(obj["support_check"].items())))}
    )
    yield json.dumps(obj | {"claims": obj["claims"] * 2})
    yield json.dumps(obj | {"claims": []})
    yield json.dumps(obj | {"extra": 1})
    yield json.dumps(v4.claim("P1"))
    yield raw.replace("true", "false", 1)
    yield raw.replace("true", "1", 1)
    yield raw.replace("Mira Vale", " Mira Vale")
    yield raw.replace("Mira Vale", "")
    yield raw.replace("Mira Vale", "x" * 161)
    yield raw.replace("answer", "other")
    yield raw[:-1]
    yield "null"


@pytest.mark.parametrize("raw", list(malformed()))
def test_malformed_never_abstains(monkeypatch, build_site, raw):
    with pytest.raises(ValueError):
        cf.normalize(raw, 2)
    activate(monkeypatch, 2)
    result, _ = v4.request(build_site(0), raw, capacity=2)
    assert result.stats["status"] == "schema_invalid"
    assert not result.stats["explicit_empty"] and result.wire is None


@pytest.mark.parametrize(
    ("output", "query", "title", "status", "reason"),
    [
        (v4.claim("P4"), v4.QUERY, "History", "answer", None),
        # A semantically wrong token actually present in the right row can pass H4.
        (v4.claim("P4", "workshop"), v4.QUERY, "History", "answer", None),
        (v4.EMPTY, v4.QUERY, "History", "empty", None),
        (v4.claim("P3"), v4.QUERY, "History", "h4_rejected", "value_missing"),
        (
            v4.claim("P4", "Theo Frost"),
            v4.QUERY,
            "History",
            "h4_rejected",
            "value_missing",
        ),
        (
            v4.claim("P4"),
            Query(id="q", query="Who built the ferry?"),
            "History",
            "h4_rejected",
            "question_overlap",
        ),
        (
            v4.claim("P4"),
            Query(id="q", query="Who designed beacon R71?"),
            "History",
            "h4_rejected",
            "identifier_missing",
        ),
        (v4.claim("P4"), v4.QUERY, "Mira Vale", "guard_rejected", None),
        (
            v4.claim("P4", "one two three four five six"),
            v4.QUERY,
            "History",
            "budget",
            None,
        ),
        (v4.claim("P4", "x" * 81), v4.QUERY, "History", "budget", None),
    ],
)
def test_safeguards(monkeypatch, build_site, output, query, title, status, reason):
    site = build_site(0, title=title)
    for result in paired(monkeypatch, site, output, query=query):
        assert result.stats["status"] == status
        assert result.trace["h4_reason"] == reason
        assert bool(result.wire) == (status in ("answer", "empty"))
        if status == "guard_rejected":
            assert (
                result.stats["original_source"] == "title"
                and not result.stats["permission"]
            )
        if output["claims"]:
            claim = output["claims"][0]
            row = site.ranks[0][int(claim["sources"][0][1:]) - 1]
            assert result.proposal["claims"] == [claim | {"sources": [row["handle"]]}]


def test_foreign_stale_and_duplicate(monkeypatch, build_site):
    site, foreign = build_site(0), build_site(1)
    local_row = site.ranks[0][3]
    for rows in (
        [foreign.ranks[0][3]],
        [dict(local_row, text="changed")],
        [local_row] * 2,
        [local_row],
    ):
        if len(rows) == 1 and rows[0] is local_row:
            site.store.db.execute("DELETE FROM chunks")
        for trial in (False, True):
            with monkeypatch.context() as patch:
                raw = json.dumps(v4.claim("P1"))
                if trial:
                    activate(patch, len(rows))
                    raw = treatment_text(v4.claim("P1"))
                result = local.Result(stats={}, shown=rows)
                arch_b.judge(
                    site.store,
                    0,
                    v4.QUERY,
                    result,
                    raw,
                    site.policy,
                    is_owner=False,
                    aliases=True,
                )
                assert (
                    result.stats["status"] == "schema_invalid" and result.wire is None
                )


@pytest.mark.parametrize(
    ("second", "first", "reason", "em"),
    [
        (v4.claim("P4"), v4.claim("P4"), "answered", 1),
        (v4.claim("P4"), v4.claim("P3", "Theo Frost"), "conflict", 0),
        (v4.claim("P3", "Theo Frost"), v4.claim("P3", "Theo Frost"), "answered", 0),
        (v4.EMPTY, v4.claim("P4"), "insufficient", 0),
    ],
)
def test_same_votes(monkeypatch, build_site, second, first, reason, em):
    roster = [build_site(i) for i in range(5)]
    pairs = [
        paired(monkeypatch, site, out, i)
        for i, (site, out) in enumerate(
            zip(roster, [first, second] + [v4.EMPTY] * 3, strict=True)
        )
    ]
    for arm in zip(*pairs, strict=True):
        row = v4.score(roster, arm)
        arch_b.validate_diagnostics(row, True, copies=2)
        vote = row["policies"]["strict"]
        assert (vote["reason"], vote["em"]) == (reason, em)
        if reason == "answered":
            assert vote["support"] == 2 and vote["unique_sources"] == 1


def test_frozen_design_and_scoring():
    assert (
        fixture_digest()
        == "98269bc600a5f9c924f3639c87c9e69b22883e5b667593f0e191c31f7aae2cae"
    )
    suite = cases()
    assert len({c.question for c in suite}) == len(suite) == 40
    assert sum(c.control_first for c in suite) == 20
    assert Counter((c.variant, c.control_first) for c in suite if c.answers) == {
        (i, b): 3 for i in range(5) for b in (False, True)
    }
    for case in suite:
        assert len(case.inputs()[1]) == 5
        assert sum(bool(p.supports) for p in case.passages) == int(bool(case.answers))
        assert score(case, None)["schema_failure"]
        assert score(case, v4.EMPTY)["correct_empty"] == bool(not case.answers)
        for answer in case.answers:
            assert arch_b._limited(answer)
            for i, p in enumerate(case.passages):
                proposal = v4.claim(f"P{i + 1}", answer)
                result = score(case, proposal)
                assert result["exact"]
                assert result["supported"] == (case.variant == i)
                if p.supports:
                    assert answer in p.text and not result["missing"]
                assert result == score(case, cf.normalize(treatment_text(proposal), 5))
        wrong = score(case, v4.claim("P1", "Unlisted Name"))
        assert wrong["unsupported"] and wrong["missing"]
    # A correct string can be visible on an irrelevant row and pass the value test.
    c = suite[0]
    index = next(
        i for i, p in enumerate(c.passages, 1) if p.relation == "unrelated appearance"
    )
    trap = score(c, v4.claim(f"P{index}", c.answers[0]))
    assert trap["exact"] and trap["unsupported"] and not trap["missing"]


def test_sensitive_title_stays_blocked(monkeypatch, build_site):
    passages = [s.replace("Mira Vale", "Secret Vale") for s in v4.PASSAGES]
    site = build_site(0, title="Secret Vale", passages=passages, public=True)
    for result in paired(monkeypatch, site, v4.claim("P4", "Secret Vale")):
        assert result.trace["title_sensitive"]
        assert result.stats["status"] == "guard_rejected"
        assert result.wire is None and not result.stats["permission"]


def test_order_sensitive_schema_identities():
    from hashlib import sha256

    def encoded(make):
        schemas = [make(n) for n in range(1, 6)]
        return json.dumps(schemas, separators=(",", ":")).encode()

    a, b = encoded(arch_b.model_schema), encoded(cf.schema)
    assert (
        sha256(a).hexdigest()
        == "9a5976ed017b225d99a18519b42e9fb9a2c67c8cde58f1942a07a4cf393aa015"
    )
    assert (
        sha256(b).hexdigest()
        == "f88276464526ed71c753ee83684281ad14255b940b4686b5922d6ccbfa67c79a"
    )
    # Simulated key sorting is a negative control, not a backend observation.
    assert json.dumps(json.loads(a), sort_keys=True) == json.dumps(
        json.loads(b), sort_keys=True
    )
