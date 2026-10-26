"""The question-only baseline: does the wording of a question give its label away? (methodology §7, PB-DEC 039)

Each model sees the question and nothing else, and predicts whether the document it names would state the answer.
If its predictions match the labels well above the base rate, the items leak their labels through phrasing, and
that is reported as a dataset defect, not as model skill. Pairs can't leak this way: their two questions differ
only in the document they name, so the baseline is reported for paired and unpaired items separately.
"""
from __future__ import annotations

import hashlib
import json
import re

PROMPT_VERSION = "question-only-v1"

SYSTEM = """You will see one question that someone is going to ask about a specific document. You will not see the \
document. Predict whether that document is likely to state the answer to the question.

Reply with one JSON object and nothing else:
{"prediction": "answerable" | "not_answerable"}"""


def prompt_hash() -> str:
    return hashlib.sha256((PROMPT_VERSION + "\n" + SYSTEM).encode("utf-8")).hexdigest()[:12]


def anthropic_request(item: dict, model: str) -> dict:
    return {"model": model, "max_tokens": 4000, "system": SYSTEM,
            "messages": [{"role": "user", "content": f"Question: {item['question']['text']}"}]}


def google_request(item: dict, model: str) -> dict:
    return {"model": model, "body": {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": f"Question: {item['question']['text']}"}]}],
        "generationConfig": {"maxOutputTokens": 4000, "responseMimeType": "application/json"}}}


def request(item: dict, model: str) -> tuple[str, dict]:
    if model.startswith("claude-"):
        return "anthropic", anthropic_request(item, model)
    if model.startswith("gemini-"):
        return "google", google_request(item, model)
    raise ValueError(f"no provider for {model}")


def prediction(text: str | None) -> bool | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        p = json.loads(m.group(0)).get("prediction") if m else None
    except json.JSONDecodeError:
        p = None
    return {"answerable": True, "not_answerable": False}.get(p)


def score(rows: list[dict]) -> dict:
    """rows: {"answerable", "paired", "predicted"}. -> accuracy overall / paired / unpaired, with the base rate."""
    def acc(rs):
        rs = [r for r in rs if r["answerable"] is not None]
        if not rs:
            return None
        hits = sum(r["predicted"] == r["answerable"] for r in rs)
        base = max(sum(r["answerable"] for r in rs), sum(not r["answerable"] for r in rs)) / len(rs)
        return {"n": len(rs), "accuracy": hits / len(rs), "majority_rate": base,
                "unreadable": sum(r["predicted"] is None for r in rs)}
    return {"all": acc(rows), "paired": acc([r for r in rows if r["paired"]]),
            "unpaired": acc([r for r in rows if not r["paired"]])}
