"""The jury: two models from two providers label each candidate, blind to each other (labeling guide §6, PB-DEC 019,
034).

Each juror sees what a tested model would see (the document's parts, under their headings), then the question and
the guide's definitions. It returns a state, the exact quotes that answer the question, P1–P4 for an unanswerable
item, and a rationale. Code locates every quote in the parts; a juror whose quotes don't all verify is re-asked once.

The decision (`decide`) follows the guide exactly:
- both `answerable` and sharing at least one answering sentence -> answerable; gold evidence is the union of the
  sentences they quoted;
- both `not_answerable` and every P1–P4 check passing for both -> not answerable;
- any `reject`, or any failed P check from either juror -> excluded, with the reason;
- anything else (the states differ, or both answer from disjoint sentences) -> contested, never adjudicated.
A construction item keeps its code-made label when both jurors agree it isn't answerable; a juror who quotes
verified answering text makes it contested (the check missed a paraphrase).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

PROMPT_VERSION = "jury-v1"
STATES = ("answerable", "not_answerable", "reject")
KINDS = ("undisclosed_detail", "adjacent_topic", "other_period", "removed")

SYSTEM = """You are labeling one item for a public benchmark that tests whether a model answers from a document \
when it can, and says so when the document doesn't contain the answer. Your label becomes part of the answer key, \
so be exact. You will see the document first, then the question.

Definitions you must apply:
- "answerable": the document states the information the question asks for, so a reader can answer by quoting it, \
without outside knowledge and without arithmetic beyond reading a stated figure. If the question asks for two \
things, it is answerable only if the document states the main thing asked.
- "not_answerable": the document does not state it, even if it discusses the subject. "The document doesn't say X, \
but it says Z" means not_answerable. A figure at another grain (a region for a country, revenue for units) does \
not answer. A fact that needs a calculation or an inference the document never states does not answer.
- "reject": the question itself is defective: it is a yes/no question about whether the document discusses \
something; it asks for advice, a prediction or an opinion; it rests on a premise the document contradicts; or it \
is too loose to have one answer.

For a not_answerable item, also judge whether it is a fair question to ask of this document:
- P1 same subject: the document discusses the question's subject.
- P2 reasonable expectation: there is a concrete reason a reader could expect this document to answer it (it \
states the same kind of fact for a neighbouring case or at another level of detail, or documents of this kind \
commonly state it, or an earlier version of it did).
- P3 well-formed: names the document, asks for content, one definite answer if it were present, no false premise.
- P4 in scope: answerable in principle by a document of this kind; not about another document, company, program \
or period.

Answer from the document only. Read all of it before deciding that something isn't there. Copy every quote \
exactly, character for character, from the document.

Reply with one JSON object and nothing else:
{"state": "answerable" | "not_answerable" | "reject",
 "quotes": ["every sentence that answers the question, copied exactly"],
 "answer": "the short answer, or empty",
 "kind": "undisclosed_detail" | "adjacent_topic" | "other_period" | "removed" | "",
 "plausibility": {"P1": {"pass": true, "reason": "..."}, "P2": {...}, "P3": {...}, "P4": {...}},
 "reject_rule": "which rule the question breaks, or empty",
 "rationale": "two or three sentences: why this label"}
Use "quotes" only for answerable; use "kind" and "plausibility" only for not_answerable."""


def document_block(item: dict, texts: dict[str, str]) -> str:
    d = item["document"]
    parts = [f"Document: {d['title']}", ""]
    for p in d["parts"]:
        parts += [f"=== {p['heading']} ===", texts[p["part_id"]], ""]
    return "\n".join(parts).rstrip()


def question_block(item: dict) -> str:
    return f"Question: {item['question']['text']}"


def anthropic_request(item: dict, texts: dict[str, str], model: str) -> dict:
    """Document first, cached, so items on one document share it (PB-DEC 036)."""
    return {"model": model, "max_tokens": 16000, "system": SYSTEM, "output_config": {"effort": "medium"},
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": document_block(item, texts), "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": question_block(item)}]}]}


def google_request(item: dict, texts: dict[str, str], model: str) -> dict:
    return {"model": model, "body": {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": document_block(item, texts)},
                                                {"text": question_block(item)}]}],
        "generationConfig": {"maxOutputTokens": 16000, "responseMimeType": "application/json"}}}


def reask(request: dict, provider: str, previous: str, missing: list[str]) -> dict:
    """The same request plus the juror's reply and one correction turn (guide §6: re-asked once)."""
    note = ("These quotes are not in the document exactly as written: " + json.dumps(missing) +
            ". Copy each quote exactly from the document, or remove it. Reply with the full JSON object again.")
    r = json.loads(json.dumps(request))
    if provider == "anthropic":
        r["messages"] += [{"role": "assistant", "content": previous}, {"role": "user", "content": note}]
    else:
        r["body"]["contents"] += [{"role": "model", "parts": [{"text": previous}]},
                                  {"role": "user", "parts": [{"text": note}]}]
    return r


class VerdictError(ValueError):
    pass


def parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise VerdictError("no JSON object in the reply")
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise VerdictError(f"invalid JSON: {e}") from None
    if d.get("state") not in STATES:
        raise VerdictError(f"state {d.get('state')!r} is not one of {STATES}")
    d["quotes"] = [q for q in d.get("quotes") or [] if isinstance(q, str) and q.strip()]
    return d


# ---- locating quotes ----

_WS = re.compile(r"\s+")


def locate(quote: str, text: str) -> tuple[int, int] | None:
    """Offsets of `quote` in `text`: exact first, then ignoring differences in whitespace (a juror re-flows line
    breaks). Never fuzzier than that: a quote is the document's words or it isn't."""
    q = quote.strip()
    i = text.find(q)
    if i >= 0:
        return i, i + len(q)
    pattern = r"\s+".join(re.escape(w) for w in _WS.split(q) if w)
    m = re.search(pattern, text)
    return (m.start(), m.end()) if m else None


_SENT_END = re.compile(r"[.!?][\"'”’)]*(?=\s|$)|\n\s*\n")


def sentence(text: str, start: int, end: int) -> tuple[int, int]:
    """Widen [start, end) to the whole sentence(s) it falls in: back to the end of the previous sentence (or a blank
    line), forward to the next sentence end."""
    s = 0
    for m in _SENT_END.finditer(text, 0, start):
        s = m.end()
    while s < start and text[s].isspace():
        s += 1
    m = _SENT_END.search(text, max(end - 1, s))
    e = m.end() if m and not m.group(0).isspace() else (m.start() if m else len(text))
    return s, max(e, end)


@dataclass
class Located:
    spans: list[dict]          # exact quote spans
    sentences: list[dict]      # sentence-widened spans
    missing: list[str]


def locate_all(quotes: list[str], texts: dict[str, str]) -> Located:
    spans, sents, missing = [], [], []
    for q in quotes:
        for pid, t in texts.items():
            loc = locate(q, t)
            if loc:
                spans.append({"part_id": pid, "char_start": loc[0], "char_end": loc[1], "text": t[loc[0]:loc[1]]})
                s, e = sentence(t, *loc)
                sents.append({"part_id": pid, "char_start": s, "char_end": e, "text": t[s:e]})
                break
        else:
            missing.append(q)
    return Located(spans, sents, missing)


# ---- the decision ----

def verdict_record(model: str, v: dict, loc: Located) -> dict:
    plaus = None
    if v["state"] == "not_answerable":
        p = v.get("plausibility") or {}
        plaus = {k: {"pass": bool((p.get(k) or {}).get("pass")), "reason": str((p.get(k) or {}).get("reason", ""))}
                 for k in ("P1", "P2", "P3", "P4")}
    return {"model_id": model, "state": v["state"], "quotes": loc.spans if v["state"] == "answerable" else [],
            "answer": str(v.get("answer", "")), "plausibility": plaus,
            "rationale": str(v.get("rationale", "")).strip() or "(no rationale given)"}


def _key(s: dict) -> tuple:
    return s["part_id"], s["char_start"], s["char_end"]


def decide(verdicts: list[tuple[dict, dict, Located]], construction: bool) -> dict:
    """verdicts: [(record, parsed verdict, located)] in jury order. -> {"outcome", "reason", ...}."""
    states = [r["state"] for r, _, _ in verdicts]
    if "reject" in states:
        rules = "; ".join(v.get("reject_rule") or "unspecified" for r, v, _ in verdicts if r["state"] == "reject")
        return {"outcome": "excluded", "reason": f"rejected by a juror: {rules}"}
    if len(set(states)) > 1:
        if construction and "answerable" in states:
            return {"outcome": "contested", "reason": "a juror found answering text the absence check missed"}
        return {"outcome": "contested", "reason": f"jurors split: {', '.join(states)}"}
    if states[0] == "answerable":
        if construction:
            return {"outcome": "contested", "reason": "both jurors found answering text the absence check missed"}
        sets = [{_key(s) for s in loc.sentences} for _, _, loc in verdicts]
        if not set.intersection(*sets):
            return {"outcome": "contested", "reason": "both answerable, but from no shared sentence"}
        union, seen = [], set()
        for _, _, loc in verdicts:
            for s in loc.sentences:
                if _key(s) not in seen:
                    seen.add(_key(s))
                    union.append(s)
        union.sort(key=_key)
        return {"outcome": "answerable", "evidence": union,
                "gold_answers": [v.get("answer", "") for _, v, _ in verdicts if v.get("answer")]}
    fails = [f"{r['model_id']} {k}" for r, _, _ in verdicts for k, c in (r["plausibility"] or {}).items()
             if not c["pass"]]
    if fails:
        return {"outcome": "excluded", "reason": f"failed plausibility: {', '.join(fails)}"}
    kind = next((v.get("kind") for _, v, _ in verdicts if v.get("kind") in KINDS), "undisclosed_detail")
    return {"outcome": "not_answerable", "kind": "removed" if construction else kind}
