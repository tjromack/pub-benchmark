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


def test_client_side_errors_abort_a_run_and_server_side_ones_are_invalid():
    """PB-DEC 046: a spend limit scored 41 replies as INVALID before this rule. Account and request errors say
    nothing about the model."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    from run_models import client_side
    from pub_benchmark.record import QuotaExhausted

    class APIError(Exception):
        def __init__(self, status):
            self.status_code = status
    assert client_side(APIError(400)) and client_side(APIError(429)) and client_side(QuotaExhausted("x"))
    assert client_side(RuntimeError("Gemini 402: payment required"))
    assert not client_side(APIError(529)) and not client_side(RuntimeError("Gemini 503: overloaded"))


def test_new_model_detection_reports_only_unseen_ids():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    from check_new_models import new_ids
    known = {"anthropic": ["claude-a"], "google": ["gemini-a"]}
    assert new_ids(known, {"anthropic": ["claude-a", "claude-b"], "google": ["gemini-a"]}) == ["claude-b"]
    assert new_ids(known, known) == []


def test_a_salt_gives_a_repeat_its_own_key_and_no_salt_changes_nothing():
    from pub_benchmark.record import request_key
    req = {"model": "m", "max_tokens": 1}
    assert request_key("anthropic", req, "repeat-41") != request_key("anthropic", req)
    assert request_key("anthropic", req, "") == request_key("anthropic", req)
