"""Audit native gate inputs without interpreting them as sampler observations."""

import json
from itertools import permutations

import generation_grounding
import pytest
from behavior.design import GRAMMARS
from grammar_path import verify
from grammar_path import verify_grounding as gate


def test_wire_and_expected_masks():
    lines = gate.inputs().splitlines()
    assert len(lines) == 60
    original = list(verify.bodies())
    for i in range(0, 60, 2):
        n = 1 + i // 12
        req = json.loads(lines[i])
        reference = json.loads(original[i - i % 12])
        if i % 4 == 0:
            assert lines[i : i + 2] == original[i : i + 2]
            continue
        schema = req.pop("response_format")["json_schema"]["schema"]
        del reference["response_format"]
        assert req == reference
        texts = json.loads(req["messages"][1]["content"])["evidence"]
        assert len(texts) == n
        props = schema["$defs"]["DirectAnswerV4Claim"]["properties"]
        assert tuple(props) == ("key", "passage", "literal_span")
        assert props["passage"]["enum"] == [p["handle"] for p in texts]
        checks = json.loads(lines[i + 1])
        assert len(checks) == 91
        assert checks[0] == json.loads(original[i - 1])[0]
        seen = set()
        for raw, expected in checks[1:-6]:
            claim = json.loads(raw)["claims"][0]
            label = claim["passage"]
            seen.add((label, tuple(claim)))
            assert expected == 2 * int(
                tuple(claim) == tuple(props) and label in props["passage"]["enum"]
            )
            if expected:
                row = texts[int(label[1:]) - 1]
                assert not generation_grounding.witnessed(
                    row["text"], claim["literal_span"]
                )
        assert seen == {
            (f"P{j}", order) for order in permutations(props) for j in range(7)
        }
        for raw, expected in checks[-6:]:
            assert expected == int(raw.endswith('"p'))


def test_native_result_replay_or_drift_rejected():
    historic = GRAMMARS.splitlines()
    for rows in (historic, historic[:-1], historic[::-1], ["0" * 64] * 10):
        with pytest.raises(ValueError):
            gate.verify_digests(("\n".join(rows) + "\n").encode())


def test_missing_source_stops_before_model(tmp_path):
    with pytest.raises(ValueError, match=verify.REV):
        gate.run(tmp_path, tmp_path / "absent.gguf")
