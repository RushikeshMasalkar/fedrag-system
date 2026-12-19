import json

import pytest

from fedrag.research.sensitivity import measure


def test_synthetic_restoration():
    with pytest.raises(ValueError):
        measure()
    result = measure(enabled=True)
    observations = result["measurements"]
    assert observations["clean"] == observations["restored"]
    assert observations["updated"]["P1"]["conflict"]
    assert observations["updated"]["P1"]["abstain"]
    assert observations["updated"]["P2"]["reference_match"]
    assert "harbour" not in json.dumps(result)
