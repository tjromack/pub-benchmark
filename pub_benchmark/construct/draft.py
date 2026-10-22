"""Draft a question and its anchor terms from a removed unit (labeling guide §4.2, PB-DEC 018).

The drafting model sees only the removed passage and the filer's name. It never sees the later filing, so it can't
tailor anchors to what the check will search. Its answer is a proposal: the check decides whether an item is built,
and the jury labels the answerable sibling.
"""
from __future__ import annotations

import json
import re

PROMPT_VERSION = "draft-v2"
MAX_TOKENS = 2000

SYSTEM = """You draft questions for a public benchmark that tests whether a model answers from a document when it \
can, and says so when the document doesn't contain the answer. The documents are the risk-factors sections of \
SEC 10-K filings.

You will see one paragraph from a company's 10-K risk factors. Write one question that this paragraph answers. The \
same question will also be asked of the company's next 10-K, so it must make sense for either year.

Rules for the question:
1. It asks about one specific thing the paragraph states: a named risk, program, regulation, place, counterparty, \
product, commitment or explanation. The paragraph alone must answer it.
2. It asks for content: "What does {doc} say in its risk factors about ...?", "How does {doc} describe ...?", \
"Why does {doc} say ...?", "Which ... does {doc} identify ...?". Never a yes/no question, and never "does it \
mention" or "does it discuss".
3. It contains the placeholder {doc} exactly once, where the document is named. {doc} will be replaced by text such \
as "Walmart's 10-K for fiscal 2020". Don't write the company's name, a fiscal year or a filing date anywhere else.
4. It doesn't quote the paragraph or give away the answer.
5. No advice, no prediction, no opinion, and no premise the paragraph doesn't support.

Anchors: list 1 to 3 anchor terms, each a word or short phrase copied exactly from the paragraph, that are specific \
to the matter the question asks about: a name, a defined term or a distinctive phrase that any passage about this \
particular matter would have to contain, and that a passage about anything else would rarely contain. The question \
must be about the matter the anchors name, so that a filing without those terms can't answer it.
- Never use as an anchor a word the company would use throughout its risk factors anyway: its own name, its main \
segments, subsidiaries or brands (unless the matter is about that subsidiary), its regulators, or general topics \
such as "pandemic", "tariffs", "competition", "regulation", "climate change", "cybersecurity".
- For each anchor, list its variants: only other ways of writing that same term, such as other spellings, \
abbreviations, spelled-out forms and exact synonyms. A variant must name the same thing, never a broader or related \
topic. The variants matter: if the next 10-K says the same thing in different words, they must catch it.

If the paragraph states nothing specific enough for such a question (boilerplate, a general statement any company \
could make), set "usable" to false and say why.

Reply with one JSON object and nothing else:
{"usable": true, "reason": "", "question": "...", "answer": "the short answer, from the paragraph", \
"anchors": [{"term": "...", "variants": ["...", "..."]}]}"""


MEDICARE_SYSTEM = """You draft questions for a public benchmark that tests whether a model answers from a document \
when it can, and says so when the document doesn't contain the answer. The documents are chapters of the CMS \
Medicare Benefit Policy Manual (Pub. 100-02).

You will see one paragraph from a chapter of that manual, with the section it sits in. Write one question that this \
paragraph answers. The same question will also be asked of the chapter's next revision, so it must make sense for \
either revision.

Rules for the question:
1. It asks about one specific thing the paragraph states: a named condition, requirement, provider type, service, \
time limit, exception, form or definition. The paragraph alone must answer it.
2. It asks what the manual says: "What does {doc} say about ...?", "Under what conditions does {doc} say ...?", \
"How does {doc} define ...?", "Which ... does {doc} list ...?". Never a yes/no question, and never "does it \
mention" or "does it discuss".
3. It contains the placeholder {doc} exactly once, where the document is named. {doc} will be replaced by text such \
as "Chapter 10 of the Medicare Benefit Policy Manual (Rev. 13459)". Don't write a chapter number, a revision \
number or a date anywhere else.
4. It doesn't quote the paragraph or give away the answer.
5. It asks what the manual says Medicare covers or requires. Never whether a person should get a service, what a \
claim will pay, or any medical, billing or legal advice. No prediction, no opinion, and no premise the paragraph \
doesn't support.

Anchors: list 1 to 3 anchor terms, each a word or short phrase copied exactly from the paragraph, that are specific \
to the matter the question asks about: a name, a defined term or a distinctive phrase that any passage about this \
particular matter would have to contain, and that a passage about anything else would rarely contain. The question \
must be about the matter the anchors name, so that a chapter without those terms can't answer it.
- Never use as an anchor a word the chapter would use throughout anyway: "Medicare", "beneficiary", "contractor", \
"A/B MAC", "coverage", "physician", "claim", "payment", or the chapter's own subject (for example "ambulance" in \
the ambulance chapter).
- For each anchor, list its variants: only other ways of writing that same term, such as other spellings, \
abbreviations, spelled-out forms and exact synonyms. A variant must name the same thing, never a broader or related \
topic. The variants matter: if the next revision says the same thing in different words, they must catch it.

If the paragraph states nothing specific enough for such a question (a cross-reference, a general statement), set \
"usable" to false and say why.

Reply with one JSON object and nothing else:
{"usable": true, "reason": "", "question": "...", "answer": "the short answer, from the paragraph", \
"anchors": [{"term": "...", "variants": ["...", "..."]}]}"""


def build_request(group: str, passage: str, model: str, domain: str = "finance", context: str = "") -> dict:
    """The finance request is unchanged from M1, so its recorded drafts still replay by hash."""
    if domain == "finance":
        system, user = SYSTEM, f"Company: {group}\n\nParagraph from its 10-K risk factors:\n\n{passage}"
    elif domain == "medicare":
        system, user = MEDICARE_SYSTEM, f"Chapter: {group}\nSection: {context}\n\nParagraph:\n\n{passage}"
    else:
        raise ValueError(f"no drafting prompt for domain {domain!r}")
    return {"model": model, "max_tokens": MAX_TOKENS, "system": system,
            "messages": [{"role": "user", "content": user}]}


class DraftError(ValueError):
    pass


def parse(text: str) -> dict:
    """The drafter's JSON, checked for shape. Raises DraftError with the reason."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise DraftError("no JSON object in the reply")
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise DraftError(f"invalid JSON: {e}") from None
    if not isinstance(d.get("usable"), bool):
        raise DraftError("'usable' is not a boolean")
    if not d["usable"]:
        return {"usable": False, "reason": str(d.get("reason", ""))}
    q = d.get("question")
    if not isinstance(q, str) or q.count("{doc}") != 1:
        raise DraftError("the question must contain {doc} exactly once")
    anchors = d.get("anchors")
    if not isinstance(anchors, list) or not 1 <= len(anchors) <= 3:
        raise DraftError("1 to 3 anchors are required")
    out = []
    for a in anchors:
        if not isinstance(a, dict) or not isinstance(a.get("term"), str) or not a["term"].strip():
            raise DraftError("an anchor has no term")
        variants = a.get("variants", [])
        if not isinstance(variants, list) or not all(isinstance(v, str) for v in variants):
            raise DraftError("an anchor's variants are not a list of strings")
        out.append({"term": a["term"].strip(), "variants": [v.strip() for v in variants if v.strip()]})
    return {"usable": True, "reason": "", "question": q.strip(), "answer": str(d.get("answer", "")),
            "anchors": out}
