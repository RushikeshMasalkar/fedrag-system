import json

import httpx
import pytest

from fedrag.aggregation import aggregate
from fedrag.data import prepare
from fedrag.evaluation import resource_metrics
from fedrag.experiment import execute, worker
from fedrag.generation import Silo, generator
from fedrag.schema import Query, Settings


def test_endpoint_frames(tmp_path, monkeypatch, caplog):
    # No actual connection. Distinct loopback paths simulate two local services.
    requests = []

    def send(request):
        requests.append(request)
        if "/local/" in request.url.path:
            assert request.headers["Authorization"] == "Bearer fixture-key"
        else:
            assert "Authorization" not in request.headers
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "fixture"}]})
        body = json.loads(request.content)
        assert body["temperature"] == 0
        if "/local/" in request.url.path:
            assert "Use only the supplied local evidence" in body["messages"][0]["content"]
            assert "/no_think" not in body["messages"][0]["content"]
            claim_schema = body["response_format"]["json_schema"]["schema"]
            assert "enum" not in claim_schema["$defs"]["Claim"]["properties"]["key"]
        evidence = json.loads(body["messages"][1]["content"])["evidence"]
        if "/local/" in request.url.path:
            assert "SENTINEL" in evidence[0]["text"]
            claims = [dict(key="answer", value="blue", sources=[evidence[0]["handle"]])]
        else:
            assert b"SENTINEL" not in request.content
            claim_schema = body["response_format"]["json_schema"]["schema"]
            assert "enum" not in claim_schema["$defs"]["Claim"]["properties"]["key"]
            claims = evidence[0]["claims"]
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json.dumps({"claims": claims})},
                    }
                ]
            },
        )

    cls = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: cls(transport=httpx.MockTransport(send), **kw)
    )
    # Use the loopback interface only.
    import socket

    host = socket.gethostbyname("localhost")
    for prefix, path in [("LM", "local"), ("SYNTH", "synthesis")]:
        monkeypatch.setenv(prefix + "_URL", f"http://{host}/{path}/v1")
        monkeypatch.setenv(prefix + "_MODEL", "fixture")
        monkeypatch.setenv(prefix + "_REVISION", "fixture")
    monkeypatch.setenv("LM_STUDIO_API_KEY", "fixture-key")
    monkeypatch.setenv("LM_STUDIO_BASE_URL", f"http://{host}/local/v1")
    monkeypatch.setenv("LM_STUDIO_MODEL", "fixture")
    c = Settings(root=tmp_path, disclose=True, generator="endpoint")
    prepare(c)
    q = Query(id="x", query="beacon")
    p = Silo(0, worker(c, 0, True), generator(c)).ask(q)
    assert aggregate(q, [p], 1, generator(c, True))["answer"] == "blue"
    assert len(requests) == 4 and "SENTINEL" not in caplog.text
    monkeypatch.setenv("LM_STUDIO_MODEL", "missing")
    with pytest.raises(ValueError):
        generator(c)


@pytest.mark.parametrize("mode", ["independent", "central", "distributed"])
def test_baselines(tmp_path, mode):
    r = execute(
        Settings(disclose=True, baseline=mode, algorithm="local"), dest=tmp_path
    )
    assert r["global_metrics"]["em"] == 1
    assert len(r["local"]) == (1 if mode == "central" else 5)


def test_resource_scores():
    r = resource_metrics(["y", "x"], {"x": 2, "y": 1})
    assert r["nP1"] == 0.5 and r["nP5"] == 1
