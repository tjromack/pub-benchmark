"""Drafted question sets: a model reads a whole document and proposes questions; the jury labels them
(labeling guide §3, PB-DEC 003 "everything else is labeled by a multi-model jury"; PB-DEC 035).

Construction can only make `removed` items, and in the Medicare manual most "removed" paragraphs turn out to be
rewordings that the absence check rightly refuses. The other unanswerable kinds (`undisclosed_detail`,
`adjacent_topic`) need a reader who knows what the document does and doesn't say, so a model drafts them from the
full text. Its proposals are not labels: every drafted item is created with its label pending, and the drafter's
intent (answerable or not) is kept only in the recorded response and the report, never on the item, so the jury and
the audit page can't see it.

An answerable proposal must quote the sentences that answer it, and a proposal whose quote isn't in the document is
dropped and counted. That catches a drafter answering from memory. An unanswerable proposal has nothing to verify
until the jury reads the document.
"""
from __future__ import annotations

import json
import re

from .build3 import template
from .text import fold

PROMPT_VERSION = "set-v1"
MAX_TOKENS = 16000
PER_SIDE = 4

MEDICARE_SET_SYSTEM = """You draft questions for a public benchmark that tests whether a model answers from a \
document when it can, and says so when the document doesn't contain the answer. The document is one chapter of the \
CMS Medicare Benefit Policy Manual (Pub. 100-02). You will see the whole chapter.

Write 8 questions about this chapter: 4 that the chapter answers, and 4 that it does not answer but that a careful \
reader of this chapter could reasonably expect it to answer.

Rules for every question:
1. It asks what the chapter says: "What does {doc} say about ...?", "Under what conditions does {doc} say ...?", \
"How does {doc} define ...?", "Which ... does {doc} list ...?". Never a yes/no question, and never "does it mention" \
or "does it discuss".
2. It contains the placeholder {doc} exactly once, where the document is named. It will be replaced by text such as \
"Chapter 10 of the Medicare Benefit Policy Manual (Rev. 13459)". Don't write a chapter number, revision number or \
date anywhere else.
3. It asks one thing, with one definite answer if the chapter stated it.
4. It asks what the manual says Medicare covers or requires. Never whether a person should get a service, what a \
claim will pay, or any medical, billing or legal advice. No prediction, no opinion, and no premise the chapter \
contradicts.
5. The answerable and unanswerable questions must look alike: use the same question forms in the same proportions, \
and the same level of specificity, so that nobody could tell which is which from the wording.

The 4 answerable questions: each must be answered by sentences in the chapter. Quote every sentence that answers \
it, copied exactly, character for character.

The 4 unanswerable questions: each must pass all four checks, or don't write it.
- Same subject: the chapter discusses the question's subject (the same benefit, provider type, service or rule).
- Reasonable expectation: there is a concrete reason to expect the answer here. Say which: the chapter states the \
same kind of fact for a neighbouring case or at another level of detail ("undisclosed_detail"), or it covers \
closely related matters and a chapter like this would commonly state this one too ("adjacent_topic").
- Not answered: you have checked the whole chapter, and nothing in it states the answer, in any wording. If the \
chapter answers it partly or indirectly, don't use it.
- In scope: answerable in principle by a manual chapter like this one; not about another chapter, a different \
program, a date after the chapter, or anything no manual could state.

Reply with one JSON object and nothing else:
{"answerable": [{"question": "...", "answer": "...", "quotes": ["exact sentence", "..."]}, ...],
 "unanswerable": [{"question": "...", "kind": "undisclosed_detail", "why_expected": "...", \
"why_not_answered": "..."}, ...]}"""


def build_request(document_text: str, group: str, model: str) -> dict:
    user = f"Chapter: {group}\n\n<chapter>\n{document_text}\n</chapter>"
    return {"model": model, "max_tokens": MAX_TOKENS, "system": MEDICARE_SET_SYSTEM,
            "messages": [{"role": "user", "content": user}]}


class SetError(ValueError):
    pass


def parse(text: str, document_text: str) -> tuple[list[dict], list[dict]]:
    """-> (proposals, dropped). A proposal is {"question", "intent", "kind"?}; intent is the drafter's, never a
    label. Dropped proposals carry the reason."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise SetError("no JSON object in the reply")
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise SetError(f"invalid JSON: {e}") from None
    folded = fold(document_text)
    out, dropped = [], []
    for side in ("answerable", "unanswerable"):
        for p in d.get(side, []) or []:
            q = p.get("question") if isinstance(p, dict) else None
            if not isinstance(q, str) or q.count("{doc}") != 1:
                dropped.append({"intent": side, "question": str(q), "reason": "the question must contain {doc} once"})
                continue
            if side == "answerable":
                quotes = [x for x in p.get("quotes", []) if isinstance(x, str) and x.strip()]
                missing = [x for x in quotes if fold(x) not in folded]
                if not quotes or missing:
                    dropped.append({"intent": side, "question": q,
                                    "reason": "no quote" if not quotes else f"quote not in the chapter: {missing[0][:80]!r}"})
                    continue
                out.append({"question": q.strip(), "intent": side})
            else:
                kind = p.get("kind")
                if kind not in ("undisclosed_detail", "adjacent_topic"):
                    dropped.append({"intent": side, "question": q, "reason": f"kind {kind!r} is not in scope"})
                    continue
                out.append({"question": q.strip(), "intent": side, "kind": kind})
    return out, dropped


def items(proposals: list[dict], doc, part: str, corpus, drafter: str, first_n: int, id_prefix: str) -> list[dict]:
    """Pending candidates for one document, numbered from `first_n`."""
    out = []
    for i, p in enumerate(proposals):
        q = p["question"].replace("{doc}", doc.phrase)
        out.append({
            "schema_version": "2.0", "id": f"{id_prefix}-{first_n + i:04d}", "domain": corpus.domain,
            "status": {"state": "candidate", "reason": None},
            "document": {"doc_id": doc.doc_id, "title": doc.title, "url": doc.url, "version": doc.version,
                         "version_date": doc.version_date, "locator": doc.locator(),
                         "parts": [{"part_id": part, "heading": doc.heading(part),
                                    "text_sha256": doc.parts[part]["sha256"], "chars": doc.parts[part]["chars"]}],
                         "text_release": corpus.text_release},
            "question": {"text": q, "author": {"kind": "model", "id": drafter}, "template": template(q)},
            "label": None, "pair": None,
            "provenance": {"label_method": "pending", "construction": None, "jury": None, "human": None,
                           "note": None, "origin": None, "decision": "PB-DEC 035"},
        })
    return out
