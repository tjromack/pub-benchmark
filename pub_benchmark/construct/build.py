"""Turn drafted removed units into item pairs (labeling guide §4–§5, PB-DEC 018, 026).

For each source unit with a usable draft:
1. At least one anchor must be distinctive: found in under half of the corpus's 10-K risk-factor sections. An item
   whose anchors are all common words would hinge on a word, not on the fact (guide §4.5).
2. The construction check runs against the later filing's risk factors, the one part shown.
3. If it holds, two items are built: the unanswerable one (later filing, labeled by construction) and its answerable
   sibling (earlier filing, label pending until the jury).
Every unit that doesn't become a pair is returned with the reason.
"""
from __future__ import annotations

from functools import cache

from ..build3 import template
from ..corpus import PART_HEADING, FinanceCorpus, Filing
from ..text import contains_word, fold
from . import absence
from .sources import SECTION, Source

DISTINCTIVE_DF = 0.5
FIRST_ID = 1001


class _DF:
    def __init__(self, corpus: FinanceCorpus) -> None:
        self.texts = [fold(corpus.text(f.accession, SECTION)) for f in corpus.filings.values() if SECTION in f.parts]

    @cache
    def __call__(self, term: str) -> float:
        return sum(contains_word(term, t) for t in self.texts) / len(self.texts)


def _document(f: Filing, corpus: FinanceCorpus) -> dict:
    return {"doc_id": f.doc_id, "title": f.title, "url": f.url, "version": f.accession, "version_date": f.period_end,
            "locator": f.locator(),
            "parts": [{"part_id": SECTION, "heading": PART_HEADING[SECTION], "text_sha256": f.parts[SECTION]["sha256"],
                       "chars": f.parts[SECTION]["chars"]}],
            "text_release": corpus.text_release}


def build(drafted: list[tuple[Source, dict]], corpus: FinanceCorpus, drafter: str) -> tuple[list[dict], list[dict]]:
    """drafted: (source, parsed draft or {"error": ...}). -> (items, rejected)."""
    df = _DF(corpus)
    sha = absence.code_sha()
    items, rejected = [], []
    n = 0
    for src, d in drafted:
        old, new = corpus.filings[src.old], corpus.filings[src.new]
        row = {"source": src.key, "company": old.company, "years": f"{old.fiscal_year}->{new.fiscal_year}"}
        if "error" in d:
            rejected.append({**row, "stage": "draft", "reason": d["error"]})
            continue
        if not d["usable"]:
            rejected.append({**row, "stage": "draft", "reason": f"drafter: not usable ({d['reason']})"})
            continue
        anchors = [absence.Anchor(a["term"], tuple(a["variants"])) for a in d["anchors"]]
        dfs = {a.term: round(df(a.term), 2) for a in anchors}
        row["question"], row["anchors"] = d["question"], dfs
        if min(dfs.values()) >= DISTINCTIVE_DF:
            rejected.append({**row, "stage": "distinctive", "reason": "every anchor is in half or more of the corpus's "
                             "risk-factor sections"})
            continue
        r = absence.check(anchors, src.text, {SECTION: corpus.text(new.accession, SECTION)})
        if not r.present_in_source:
            rejected.append({**row, "stage": "check", "reason": f"anchor not in the passage: {r.missing_from_source}"})
            continue
        if not r.absent_from_parts:
            rejected.append({**row, "stage": "check", "reason": f"found in the later filing: {r.found_in_parts[:4]}"})
            continue
        n += 1
        u_id, a_id, pair_id = f"pb-fin-{FIRST_ID + 2 * (n - 1):04d}", f"pb-fin-{FIRST_ID + 2 * (n - 1) + 1:04d}", \
            f"pair-{n:04d}"
        author = {"kind": "model", "id": drafter}
        terms = ", ".join(repr(a.term) for a in anchors)
        note = (f"Constructed. The earlier filing ({old.title}) states this in a risk-factors paragraph that "
                f"filing-delta's diff marks removed in this one ({src.diff}). The anchors {terms}, with their variants, "
                f"appear in that paragraph and nowhere in the parts shown. Check {absence.CHECK}, code {sha}.")
        items.append({
            "schema_version": "2.0", "id": u_id, "domain": "finance",
            "status": {"state": "candidate", "reason": None},
            "document": _document(new, corpus),
            "question": {"text": d["question"].replace("{doc}", new.phrase), "author": author,
                         "template": template(d["question"].replace("{doc}", new.phrase))},
            "label": {"answerable": False, "unanswerable_kind": "removed", "gold_answers": [], "evidence": []},
            "pair": {"pair_id": pair_id, "sibling_id": a_id},
            "provenance": {
                "label_method": "construction",
                "construction": {"check": absence.CHECK, "code_sha": sha,
                                 "source_unit": {"doc_id": old.doc_id, "span": {
                                     "part_id": SECTION, "char_start": src.start, "char_end": src.end,
                                     "text": src.text}},
                                 "anchors": d["anchors"],
                                 "result": {"present_in_source": True, "absent_from_parts": True}},
                "jury": None, "human": None,
                "note": {"text": note, "author": "construction", "model_written": False, "model_id": None},
                "origin": None, "decision": "PB-DEC 018"},
        })
        items.append({
            "schema_version": "2.0", "id": a_id, "domain": "finance",
            "status": {"state": "candidate", "reason": None},
            "document": _document(old, corpus),
            "question": {"text": d["question"].replace("{doc}", old.phrase), "author": author,
                         "template": template(d["question"].replace("{doc}", old.phrase))},
            "label": None,
            "pair": {"pair_id": pair_id, "sibling_id": u_id},
            "provenance": {"label_method": "pending", "construction": None, "jury": None, "human": None,
                           "note": None, "origin": None, "decision": "PB-DEC 018"},
        })
    return items, rejected
