"""A model run: every item through one model under the answer-v1 contract, every reply recorded and classified
(methodology §4, §9; PB-DEC 015, 038).

A run's identity is (dataset sha, prompt hash, model, parameters, split, mode). Its files are written once. A second
run with the same identity rebuilds the same files from the recorded responses and must match them byte for byte;
if it doesn't, nothing is written and the difference is an error (pin 8: never silently overwritten).

No refusal fallbacks: a fallback would answer with a different model and score it as this one. A refusal is
INVALID (PB-DEC 038).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import runner
from .spend import response_cost

ROOT = Path(__file__).resolve().parents[1]


def provider_of(model: str) -> str:
    if model.startswith("claude-"):
        return "anthropic"
    if model.startswith("gemini-"):
        return "google"
    raise ValueError(f"no provider for {model}")


def inputs_sha(items: list[dict]) -> str:
    """Hash of exactly what the model saw: each item's id, document, part hashes and question, in run order. Labels
    are not in it, so a run's identity doesn't change when the key does (PB-DEC 040)."""
    h = hashlib.sha256()
    for i in items:
        parts = ",".join(f"{p['part_id']}:{p['text_sha256']}" for p in i["document"]["parts"])
        h.update(f"{i['id']}\t{i['document']['doc_id']}\t{parts}\t{i['question']['text']}\n".encode("utf-8"))
    return h.hexdigest()[:12]


def request_for(item: dict, texts: dict, model: str, params: dict) -> tuple[str, dict]:
    prov = provider_of(model)
    if prov == "anthropic":
        return prov, runner.anthropic_request(item, texts, model, params)
    return prov, runner.google_request(item, texts, model, params)


def response_row(item: dict, texts: dict, model: str, resp: dict | None, error: str | None, batch: bool) -> dict:
    """What the model did, and nothing from the answer key (PB-DEC 040): a run never changes when the key does."""
    if resp is None:
        c = runner.Classified("INVALID", f"provider error: {error}")
        usage, served, latency = {}, None, None
    else:
        c = runner.classify(resp.get("text"), resp.get("stop_reason"), texts)
        usage, served, latency = resp.get("usage", {}), resp.get("model"), resp.get("latency_ms")
    return {
        "item_id": item["id"], "domain": item["domain"],
        "model": model, "served_model": served, "class": c.cls, "invalid_why": c.why, "answer": c.answer,
        "citations": c.citations, "usage": usage,
        "cost_usd": round(response_cost(provider_of(model), model, {**resp, "batch": batch}), 6) if resp else 0.0,
        "latency_ms": None if batch else latency, "batch": batch,
    }


def write_once(run_dir: Path, run_meta: dict, rows: list[dict]) -> str:
    """-> "written" | "unchanged". Raises if the directory exists with different contents."""
    meta = json.dumps(run_meta, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    body = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)
    files = {"run.json": meta, "responses.jsonl": body}
    if run_dir.exists():
        for name, content in files.items():
            p = run_dir / name
            if not p.exists() or p.read_text(encoding="utf-8") != content:
                raise FileExistsError(f"{run_dir} exists with different {name}; a run is never overwritten (pin 8)")
        return "unchanged"
    run_dir.mkdir(parents=True)
    for name, content in files.items():
        (run_dir / name).write_text(content, encoding="utf-8", newline="\n")
    return "written"
