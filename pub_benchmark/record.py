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
import re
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


class QuotaExhausted(RuntimeError):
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


def request_key(provider: str, request: dict, salt: str = "") -> str:
    """The cache key. A salt makes a deliberate second sample of an identical request (the repeat run, methodology
    §7) a different key; it's never sent to the API. Without a salt the key is unchanged, so every response recorded
    before salts existed still replays (PB-DEC 046)."""
    body = {"provider": provider, "request": request}
    if salt:
        body["salt"] = salt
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
        rec = message_record(self._client.messages.create(**request))
        rec["latency_ms"] = round((time.perf_counter() - t) * 1000, 1)
        return rec


class GoogleProvider:
    """Gemini `generateContent` over REST. The request is {"model", "body"}; the key comes from GOOGLE_API_KEY and is
    never part of the recorded request. The free tier rate-limits (PB-DEC 034): calls are spaced, and a 429 is waited
    out and retried, up to a limit."""

    # Every attempt counts toward the free tier's 20 requests a day, failed ones included, so retries are expensive.
    # Requests are spaced so the per-minute token limit is never hit (prompts run 10k-60k tokens), and each attempt
    # is logged with its status and quota id (data/logs/gemini-attempts.jsonl) so the spend of the daily 20 can be
    # read back (PB-DEC 038).
    GAP_S = 15.0   # overridden by PB_GEMINI_GAP_S at construction (the paid tier takes 2; PB-DEC 044)
    MAX_429 = 3
    ATTEMPTS = Path(__file__).resolve().parents[1] / "data" / "logs" / "gemini-attempts.jsonl"

    def _log(self, model: str, status: int, quota: str = "", delay: int = 0) -> None:
        self.ATTEMPTS.parent.mkdir(parents=True, exist_ok=True)
        with self.ATTEMPTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": model, "status": status,
                                "quota": quota, "retry_delay_s": delay}) + "\n")

    def __init__(self) -> None:
        import truststore  # TLS-inspecting proxy on this machine (CLAUDE.md gotcha)

        truststore.inject_into_ssl()
        self._key = model_from_env("GOOGLE_API_KEY")
        self._last = 0.0
        # read here, not at import: .env is loaded after this module is imported
        self.GAP_S = float(os.environ.get("PB_GEMINI_GAP_S") or self.GAP_S)

    def complete(self, request: dict) -> dict:
        import urllib.error
        import urllib.request

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{request['model']}:generateContent"
        data = json.dumps(request["body"]).encode("utf-8")
        for attempt in range(self.MAX_429 + 1):
            wait = self.GAP_S - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            t = time.perf_counter()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json",
                                                                  "x-goog-api-key": self._key})
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    d = json.loads(r.read())
                self._last = time.monotonic()
                self._log(request["model"], 200)
                break
            except urllib.error.HTTPError as e:
                self._last = time.monotonic()
                body = e.read().decode("utf-8", "replace")
                m = re.search(r'"retryDelay":\s*"(\d+)', body)
                delay = int(m.group(1)) + 2 if m else 60 * (attempt + 1)
                q = re.search(r'"quotaId":\s*"([^"]+)', body)
                self._log(request["model"], e.code, q.group(1) if q else "", delay)
                if e.code == 429 and delay > 600:
                    # a per-day quota (the free tier allows 20 requests per model per day): waiting is hours, so stop
                    raise QuotaExhausted(f"Gemini daily quota exhausted; resets in about {delay // 3600} h") from None
                if e.code in (429, 500, 503) and attempt < self.MAX_429:
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"Gemini {e.code}: {body[:300]}") from None
        cand = (d.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
        rec = {"model": d.get("modelVersion", request["model"]), "stop_reason": cand.get("finishReason"),
               "text": text, "usage": d.get("usageMetadata", {}),
               "latency_ms": round((time.perf_counter() - t) * 1000, 1),
               "recorded_at": time.strftime("%Y-%m-%d")}
        # the project moved to the paid tier on 2026-10-26 (PB-DEC 044); free-tier responses carry no stamp
        if os.environ.get("PB_GEMINI_BILLING") == "paid":
            rec["billing"] = "paid"
        return rec


PROVIDERS = {"anthropic": AnthropicProvider, "google": GoogleProvider}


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

    def has(self, provider: str, request: dict, salt: str = "") -> bool:
        return self._path(request_key(provider, request, salt)).exists()

    def complete(self, provider: str, request: dict, salt: str = "") -> tuple[dict, str]:
        key = request_key(provider, request, salt)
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
        self.record(provider, request, response, salt)
        return response, key

    def record(self, provider: str, request: dict, response: dict, salt: str = "") -> None:
        """Store a response obtained elsewhere (a Message Batches result) exactly as the direct path would."""
        p = self._path(request_key(provider, request, salt))
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        body = {"provider": provider, "request": request, "response": response}
        if salt:
            body["salt"] = salt
        tmp.write_text(json.dumps(body, sort_keys=True, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)


def message_record(r) -> dict:
    """An SDK Message (direct or from a batch) -> the plain, JSON-serialisable recorded response."""
    usage = r.usage.to_dict() if hasattr(r.usage, "to_dict") else dict(r.usage)
    return {"id": r.id, "model": r.model, "stop_reason": r.stop_reason,
            "text": "".join(b.text for b in r.content if b.type == "text"), "usage": usage}


def run_batch(recorder: Recorder, requests: dict[str, dict], poll_s: float = 30.0, log=print) -> dict[str, str]:
    """Send the not-yet-recorded Anthropic requests as one Message Batch (half price), wait, and record each result
    under the same hash a direct call would use. -> {custom_id: error} for any that failed."""
    todo = {cid: r for cid, r in requests.items() if not recorder.has("anthropic", r)}
    if not todo:
        return {}
    if recorder.offline:
        raise OfflineMiss(f"{len(todo)} requests have no recorded response (offline)")
    if "anthropic" not in recorder.providers:
        recorder.providers["anthropic"] = AnthropicProvider()
    client = recorder.providers["anthropic"]._client
    batch = client.messages.batches.create(requests=[{"custom_id": cid, "params": r} for cid, r in todo.items()])
    log(f"batch {batch.id}: {len(todo)} requests submitted")
    while True:
        b = client.messages.batches.retrieve(batch.id)
        if b.processing_status == "ended":
            break
        log(f"batch {batch.id}: {b.request_counts.processing} processing, {b.request_counts.succeeded} succeeded")
        time.sleep(poll_s)
    errors = {}
    for res in client.messages.batches.results(batch.id):
        if res.result.type == "succeeded":
            rec = message_record(res.result.message)
            rec["batch"] = True   # billed at the batch rate (pub_benchmark.spend)
            recorder.record("anthropic", todo[res.custom_id], rec)
            recorder.calls += 1
        else:
            errors[res.custom_id] = res.result.type
    return errors
