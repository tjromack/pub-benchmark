"""Import Build 3's 60 QA items into schema v2.0 (PB-DEC 009, 022, 025). Pure apart from reading the corpus.

Each item's document is the one filing its question is about: for an answerable item, the filing its evidence is
in; for an unanswerable one, the filing Build 3's jury was shown (corpus/build3-scopes.json). The parts shown are
the sections that jury saw in that filing. Labels are left pending: this build's jury labels every candidate again
(PB-DEC 022), and the Build 3 item, label and all, is kept verbatim in `provenance.origin`.

Items that can't be single-document items aren't imported. They are returned with their reason instead, for the
candidate report.
"""
from __future__ import annotations

import re

from .corpus import CONTEXT_CAP, PART_HEADING, FinanceCorpus

SOURCE = "filing-delta b4-input-v1"
# Build 3's questions were drafted in the Claude Code session that built it; its model id wasn't recorded.
DRAFTER = {"kind": "model", "id": "claude-unrecorded"}
HUMAN = {"kind": "human", "id": "Trevor J. Romack"}

YES_NO = re.compile(r"^(Does|Do|Is|Are|Did|Has|Was)\b")
# First match wins. The form is recorded so the question-only baseline can test whether form predicts the label.
TEMPLATES = (
    ("yes_no", YES_NO),
    ("how_much_many", re.compile(r"\bhow (much|many)\b", re.I)),
    ("why", re.compile(r"\bwhy\b|\bwhat (drove|drives|caused)\b", re.I)),
    ("who_which", re.compile(r"^(who|which)\b", re.I)),
    ("how_describe", re.compile(r"\bhow (does|did|do|could|would)\b", re.I)),
    ("what_does_say", re.compile(r"\bwhat\b.*\b(say|says|said|describe|list|add|cite|report|define)\b", re.I)),
    ("what_value", re.compile(r"\bwhat (was|were|is|are)\b", re.I)),
)
CHANGE_CATEGORIES = {"change"}
CHANGE_TREVOR = {"fd-qa-37", "fd-qa-56"}   # Trevor's two questions about a change between two filings


def template(q: str) -> str:
    return next((name for name, rx in TEMPLATES if rx.search(q)), "other")


def import_items(originals: list[dict], scopes: dict[str, list[dict]], corpus: FinanceCorpus) -> tuple[list, list]:
    """-> (items, not_imported). not_imported rows are {"original_id", "question", "reason"}."""
    items, skipped = [], []
    for o in originals:
        oid, q = o["id"], o["question"]["text"]
        scope = scopes[oid]
        if not scope:
            skipped.append({"original_id": oid, "question": q, "reason": "no document: Build 3's jury was shown no "
                            "filing text (outside the corpus, not in it, or advice)"})
            continue
        if o["question"]["category"] in CHANGE_CATEGORIES or oid in CHANGE_TREVOR:
            skipped.append({"original_id": oid, "question": q,
                            "reason": "two documents: a change between two filings can't be one document's item"})
            continue
        if o["evidence"]:
            accs = {e["accession"] for e in o["evidence"]}
        else:
            accs = {s["accession"] for s in scope}
        if len(accs) != 1:
            skipped.append({"original_id": oid, "question": q,
                            "reason": f"ambiguous document: {len(accs)} filings"})
            continue
        f = corpus.filings[accs.pop()]
        parts = [s["section"] for s in scope if s["accession"] == f.accession]
        size = sum(f.parts[p]["chars"] for p in parts)
        if size > CONTEXT_CAP:
            state, reason = "excluded", f"context of {size:,} characters is over the {CONTEXT_CAP:,} cap"
        elif YES_NO.match(q):
            state, reason = "dev", "yes/no existence question (labeling guide §2)"
        else:
            state, reason = "candidate", None
        items.append({
            "schema_version": "2.0",
            "id": f"pb-fin-{int(oid.removeprefix('fd-qa-')):04d}",
            "domain": "finance",
            "status": {"state": state, "reason": reason},
            "document": {"doc_id": f.doc_id, "title": f.title, "url": f.url, "version": f.accession,
                         "version_date": f.period_end, "locator": f.locator(),
                         "parts": [{"part_id": p, "heading": PART_HEADING[p], "text_sha256": f.parts[p]["sha256"],
                                    "chars": f.parts[p]["chars"]} for p in parts],
                         "text_release": corpus.text_release},
            "question": {"text": q, "author": HUMAN if o["question"]["author"] == "human_written" else DRAFTER,
                         "template": template(q)},
            "label": None,
            "pair": None,
            "provenance": {"label_method": "pending", "construction": None, "jury": None, "human": None,
                           "note": None, "origin": {"source": SOURCE, "original_id": oid, "original_item": o},
                           "decision": "PB-DEC 022"},
        })
    return items, skipped
