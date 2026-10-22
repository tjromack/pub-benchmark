"""Keyless replay must never call out, and a model id must never be defaulted (PB-DEC 006, 007)."""
import json

import pytest

from pub_benchmark.record import MissingModel, OfflineMiss, Recorder, model_from_env, request_key

REQ = {"model": "m", "max_tokens": 10, "messages": [{"role": "user", "content": "hi"}]}


def test_offline_miss_fails_loudly_without_building_a_provider(tmp_path):
    r = Recorder(cache_dir=tmp_path, offline=True)
    with pytest.raises(OfflineMiss):
        r.complete("anthropic", REQ)
    assert r.providers == {} and r.calls == 0


def test_recorded_response_replays_offline(tmp_path):
    key = request_key("anthropic", REQ)
    p = tmp_path / key[:2] / f"{key}.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"provider": "anthropic", "request": REQ, "response": {"text": "hello"}}), encoding="utf-8")
    r = Recorder(cache_dir=tmp_path, offline=True)
    assert r.complete("anthropic", REQ) == ({"text": "hello"}, key) and r.hits == 1


def test_provider_is_part_of_the_key():
    assert request_key("anthropic", REQ) != request_key("other", REQ)


def test_model_id_has_no_default(monkeypatch):
    monkeypatch.delenv("PB_TEST_MODEL", raising=False)
    with pytest.raises(MissingModel):
        model_from_env("PB_TEST_MODEL")
    monkeypatch.setenv("PB_TEST_MODEL", "  ")
    with pytest.raises(MissingModel):
        model_from_env("PB_TEST_MODEL")
