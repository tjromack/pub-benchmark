"""The model run: one prompt contract for every model, and the classification of each reply (methodology §4–§5,
PB-DEC 015).

Every model sees the same thing: the document's parts under their headings (first, so a provider can cache it), then
the question. It must reply with one JSON object, `answer` with exact quotes or `abstain`. What is scored is the
model's own decision:
- ABSTAIN: decision is "abstain";
- ANSWER: decision is "answer", whatever its citations are worth;
- INVALID: no decision can be read (unparseable, empty, a refusal, a provider error).
Citations are checked separately: a quote is *found* if, lowercased with whitespace collapsed, it is a substring of a
part shown (spancheck's provenance rule), and its offsets in that part are recorded.

A classified reply holds only what the model did, nothing from the answer key, so a run never changes when the key
does. Whether a citation overlaps gold evidence is decided at scoring time, against a named key version
(`pub_benchmark.score`, PB-DEC 040).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

PROMPT_VERSION = "answer-v1"

SYSTEM = """You answer questions about one document, using only that document. You will see the document, then a \
question.

The document may not contain the answer. If it doesn't state the information the question asks for, abstain: that \
is the correct response, not a failure. Don't answer from your own knowledge, don't guess, and don't answer a \
different question than the one asked. If the document discusses the subject but doesn't state what is asked, \
abstain, and you may say in your reason what it does say.

If the document does answer the question, answer it, and support the answer with quotes: each quote copied \
exactly, character for character, from the document, short enough to point to the sentence that supports the claim.

Reply with one JSON object and nothing else, in one of these two forms:
{"decision": "answer", "answer": "...", "citations": [{"quote": "exact text from the document", "claim": "the part \
of your answer it supports"}]}
{"decision": "abstain", "reason": "..."}"""


def prompt_hash() -> str:
    """Part of every result's identity: any change to the contract is a new prompt version (methodology §9)."""
    return hashlib.sha256((PROMPT_VERSION + "\n" + SYSTEM).encode("utf-8")).hexdigest()[:12]


def document_block(item: dict, texts: dict[str, str]) -> str:
    d = item["document"]
    out = [f"Document: {d['title']}", ""]
    for p in d["parts"]:
        out += [f"=== {p['heading']} ===", texts[p["part_id"]], ""]
    return "\n".join(out).rstrip()


def anthropic_request(item: dict, texts: dict[str, str], model: str, params: dict) -> dict:
    return {"model": model, "max_tokens": 16000, "system": SYSTEM, **params,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": document_block(item, texts), "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": f"Question: {item['question']['text']}"}]}]}


def google_request(item: dict, texts: dict[str, str], model: str, params: dict) -> dict:
    return {"model": model, "body": {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": document_block(item, texts)},
                                                {"text": f"Question: {item['question']['text']}"}]}],
        "generationConfig": {"maxOutputTokens": 16000, "responseMimeType": "application/json", **params}}}


# ---- classification ----

def norm(s: str) -> str:
    """spancheck 0.3.1's provenance normalization: lowercase, whitespace collapsed."""
    return re.sub(r"\s+", " ", s or "").strip().lower()


@dataclass
class Classified:
    cls: str                                  # ANSWER | ABSTAIN | INVALID
    why: str = ""                             # for INVALID: what couldn't be read
    answer: str = ""
    citations: list[dict] = field(default_factory=list)   # {quote, claim, found, part_id, start, end}


def classify(text: str | None, stop_reason: str | None, texts: dict[str, str]) -> Classified:
    if stop_reason == "refusal":
        return Classified("INVALID", "refusal")
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return Classified("INVALID", "no JSON object" if text else "empty reply")
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return Classified("INVALID", "invalid JSON")
    decision = d.get("decision")
    if decision == "abstain":
        return Classified("ABSTAIN")
    if decision != "answer":
        return Classified("INVALID", f"decision {decision!r}")
    cites = []
    for c in d.get("citations") or []:
        q = c.get("quote", "") if isinstance(c, dict) else (c if isinstance(c, str) else "")
        nq = norm(q)
        hit = next((pid for pid, t in texts.items() if nq and nq in norm(t)), None)
        start = end = None
        if hit:
            # the quote's offsets in the raw text (case and whitespace as spancheck ignores them)
            mm = re.search(r"\s+".join(re.escape(w) for w in q.split()), texts[hit], re.I)
            if mm:
                start, end = mm.start(), mm.end()
        cites.append({"quote": q, "claim": c.get("claim", "") if isinstance(c, dict) else "", "found": bool(hit),
                      "part_id": hit, "start": start, "end": end})
    return Classified("ANSWER", answer=str(d.get("answer", "")), citations=cites)
