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


def test_a_salted_repeat_gets_its_own_key_and_unsalted_keys_are_unchanged(tmp_path):
    """The bug this guards (PB-DEC 046): a repeat run of identical requests replayed the main run's answers."""
    import hashlib
    legacy = hashlib.sha256(json.dumps({"provider": "anthropic", "request": REQ}, sort_keys=True,
                                       ensure_ascii=False).encode("utf-8")).hexdigest()
    assert request_key("anthropic", REQ) == legacy                     # every existing recording still replays
    assert request_key("anthropic", REQ, "repeat-41") != legacy
    key = request_key("anthropic", REQ)
    p = tmp_path / key[:2] / f"{key}.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"provider": "anthropic", "request": REQ, "response": {"text": "main"}}), encoding="utf-8")
    r = Recorder(cache_dir=tmp_path, offline=True)
    assert r.has("anthropic", REQ) and not r.has("anthropic", REQ, "repeat-41")
    with pytest.raises(OfflineMiss):
        r.complete("anthropic", REQ, "repeat-41")
