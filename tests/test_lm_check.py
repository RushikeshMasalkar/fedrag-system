import runpy
import sys

import httpx
import pytest

from fedrag import endpoint


def test_check_rejects_truncated_marker(monkeypatch):
    def respond(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "fixture"}]})
        return httpx.Response(
            200,
            json={
                "model": "fixture",
                "choices": [
                    {"finish_reason": "length", "message": {"content": "FEDRAG_LM_OK"}}
                ],
            },
        )

    monkeypatch.setattr(
        endpoint,
        "client",
        lambda: httpx.Client(
            base_url="http://127.0.0.1/v1/", transport=httpx.MockTransport(respond)
        ),
    )
    monkeypatch.setenv("LM_STUDIO_MODEL", "fixture")
    monkeypatch.setattr(sys, "argv", ["scripts/check_lm.py", "--chat"])
    with pytest.raises(SystemExit, match="finish reason"):
        runpy.run_path("scripts/check_lm.py", run_name="__main__")
