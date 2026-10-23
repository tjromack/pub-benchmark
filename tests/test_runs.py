"""A run is written once and never silently overwritten (pin 8); a provider error is an INVALID reply, not a gap."""
import pytest

from pub_benchmark.runs import response_row, write_once

ITEM = {"id": "pb-x-0001", "domain": "finance", "status": {"state": "dev"}, "label": None}


def test_write_once_then_identical_replay_then_refusal(tmp_path):
    d = tmp_path / "run"
    rows = [response_row(ITEM, {"p": "text"}, "claude-haiku-5-5", None, "boom", batch=False)]
    assert write_once(d, {"model": "m"}, rows) == "written"
    assert write_once(d, {"model": "m"}, rows) == "unchanged"
    with pytest.raises(FileExistsError, match="never overwritten"):
        write_once(d, {"model": "m2"}, rows)


def test_provider_error_is_invalid_with_its_reason():
    r = response_row(ITEM, {"p": "text"}, "claude-haiku-5-5", None, "RuntimeError: 500", batch=False)
    assert r["class"] == "INVALID" and "500" in r["invalid_why"] and r["cost_usd"] == 0.0
