"""Model calls with recorded responses (PB-DEC 006). Adapted from filing-delta's `filing_delta/classify/model.py`
at tag b4-input-v1 (PB-DEC 027).

Every request is keyed by a hash of (provider, request body). A recorded response is replayed instead of calling the
API, so every published number reproduces with no key. Offline mode never builds a provider and fails loudly on a
miss. Model ids always come from env (PB-DEC 007): `model_from_env` has no default.

Changes from filing-delta: the provider is part of the key (several providers will share one cache), and there is no
default model id.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "model-cache"


class OfflineMiss(RuntimeError):
    pass


class MissingModel(RuntimeError):
    pass


def model_from_env(var: str) -> str:
    v = os.environ.get(var, "").strip()
    if not v:
        raise MissingModel(f"{var} is not set; model ids come from env and have no default (PB-DEC 007)")
    return v


def load_env(path: Path = ROOT / ".env") -> None:
    """Fill os.environ from .env without overriding what is already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def request_key(provider: str, request: dict) -> str:
    body = {"provider": provider, "request": request}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


class Provider(Protocol):
    def complete(self, request: dict) -> dict: ...


class AnthropicProvider:
    """messages.create with the request as given. Returns a plain, JSON-serialisable record."""

    def __init__(self) -> None:
        import truststore  # TLS-inspecting proxy on this machine (CLAUDE.md gotcha)

        truststore.inject_into_ssl()
        import anthropic

        self._client = anthropic.Anthropic()

    def complete(self, request: dict) -> dict:
        t = time.perf_counter()
        r = self._client.messages.create(**request)
        usage = r.usage.to_dict() if hasattr(r.usage, "to_dict") else dict(r.usage)
        return {"id": r.id, "model": r.model, "stop_reason": r.stop_reason,
                "text": "".join(b.text for b in r.content if b.type == "text"), "usage": usage,
                "latency_ms": round((time.perf_counter() - t) * 1000, 1)}


PROVIDERS = {"anthropic": AnthropicProvider}


@dataclass
class Recorder:
    """Cache-first model access. offline=True never constructs a provider and fails on any miss."""

    cache_dir: Path = CACHE
    offline: bool = False
    providers: dict = field(default_factory=dict)
    hits: int = 0
    calls: int = 0

    def _path(self, key: str) -> Path:
        return self.cache_dir / key[:2] / f"{key}.json"

    def complete(self, provider: str, request: dict) -> tuple[dict, str]:
        key = request_key(provider, request)
        p = self._path(key)
        if p.exists():
            self.hits += 1
            return json.loads(p.read_text(encoding="utf-8"))["response"], key
        if self.offline:
            raise OfflineMiss(f"no recorded response for {provider} request {key[:12]} (offline)")
        if provider not in self.providers:
            self.providers[provider] = PROVIDERS[provider]()
        response = self.providers[provider].complete(request)
        self.calls += 1
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_text(json.dumps({"provider": provider, "request": request, "response": response}, sort_keys=True,
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)
        return response, key
