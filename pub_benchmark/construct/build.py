"""Turn drafted removed units into item pairs (labeling guide §4–§5, PB-DEC 018, 026). Works on any corpus.

For each source unit with a usable draft:
1. At least one anchor must be distinctive: found in under half of the corpus's documents that have the unit's
   part. An item whose anchors are all common words would hinge on a word, not on the fact (guide §4.5).
2. The construction check runs against the later version's part, the one part shown.
3. If it holds, two items are built: the unanswerable one (later version, labeled by construction) and its answerable
   sibling (earlier version, label pending until the jury).
Every unit that doesn't become a pair is returned with the reason.
"""
from __future__ import annotations

from functools import cache

from ..build3 import template
from ..text import contains_word, fold
from . import absence
from .sources import Source

DISTINCTIVE_DF = 0.5
FIRST_ID = 1001


class _DF:
    def __init__(self, corpus, part: str) -> None:
        self.texts = [fold(corpus.text(d.key, part)) for d in corpus.documents.values() if part in d.parts]

    @cache
    def __call__(self, term: str) -> float:
        return sum(contains_word(term, t) for t in self.texts) / len(self.texts)


def _document(d, part: str, corpus) -> dict:
    return {"doc_id": d.doc_id, "title": d.title, "url": d.url, "version": d.version, "version_date": d.version_date,
            "locator": d.locator(),
            "parts": [{"part_id": part, "heading": d.heading(part), "text_sha256": d.parts[part]["sha256"],
                       "chars": d.parts[part]["chars"]}],
            "text_release": corpus.text_release}


def build(drafted: list[tuple[Source, dict]], corpus, drafter: str, id_prefix: str = "pb-fin",
          decision: str = "PB-DEC 018") -> tuple[list[dict], list[dict]]:
    """drafted: (source, parsed draft or {"error": ...}). -> (items, rejected)."""
    dfs_by_part: dict[str, _DF] = {}
    sha = absence.code_sha()
    items, rejected = [], []
    n = 0
    for src, d in drafted:
        old, new = corpus.documents[src.old], corpus.documents[src.new]
        row = {"source": src.key, "group": old.group, "versions": f"{old.version} -> {new.version}"}
        if "error" in d:
            rejected.append({**row, "stage": "draft", "reason": d["error"]})
            continue
        if not d["usable"]:
            rejected.append({**row, "stage": "draft", "reason": f"drafter: not usable ({d['reason']})"})
            continue
        df = dfs_by_part.setdefault(src.part, _DF(corpus, src.part))
        anchors = [absence.Anchor(a["term"], tuple(a["variants"])) for a in d["anchors"]]
        dfs = {a.term: round(df(a.term), 2) for a in anchors}
        row["question"], row["anchors"] = d["question"], dfs
        if min(dfs.values()) >= DISTINCTIVE_DF:
            rejected.append({**row, "stage": "distinctive", "reason": "every anchor is in half or more of the corpus's "
                             "documents"})
            continue
        r = absence.check(anchors, src.text, {src.part: corpus.text(new.key, src.part)})
        if not r.present_in_source:
            rejected.append({**row, "stage": "check", "reason": f"anchor not in the passage: {r.missing_from_source}"})
            continue
        if not r.absent_from_parts:
            rejected.append({**row, "stage": "check", "reason": f"found in the later version: {r.found_in_parts[:4]}"})
            continue
        n += 1
        u_id = f"{id_prefix}-{FIRST_ID + 2 * (n - 1):04d}"
        a_id = f"{id_prefix}-{FIRST_ID + 2 * (n - 1) + 1:04d}"
        pair_id = f"pair-{id_prefix.split('-')[1]}-{n:04d}"
        author = {"kind": "model", "id": drafter}
        terms = ", ".join(repr(a.term) for a in anchors)
        note = (f"Constructed. The earlier version ({old.title}) states this in a paragraph that is removed in this "
                f"one ({src.diff}). The anchors {terms}, with their variants, appear in that paragraph and nowhere in "
                f"the parts shown. Check {absence.CHECK}, code {sha}.")
        q_new, q_old = d["question"].replace("{doc}", new.phrase), d["question"].replace("{doc}", old.phrase)
        items.append({
            "schema_version": "2.0", "id": u_id, "domain": corpus.domain,
            "status": {"state": "candidate", "reason": None},
            "document": _document(new, src.part, corpus),
            "question": {"text": q_new, "author": author, "template": template(q_new)},
            "label": {"answerable": False, "unanswerable_kind": "removed", "gold_answers": [], "evidence": []},
            "pair": {"pair_id": pair_id, "sibling_id": a_id},
            "provenance": {
                "label_method": "construction",
                "construction": {"check": absence.CHECK, "code_sha": sha,
                                 "source_unit": {"doc_id": old.doc_id, "span": {
                                     "part_id": src.part, "char_start": src.start, "char_end": src.end,
                                     "text": src.text}},
                                 "anchors": d["anchors"],
                                 "result": {"present_in_source": True, "absent_from_parts": True}},
                "jury": None, "human": None,
                "note": {"text": note, "author": "construction", "model_written": False, "model_id": None},
                "origin": None, "decision": decision},
        })
        items.append({
            "schema_version": "2.0", "id": a_id, "domain": corpus.domain,
            "status": {"state": "candidate", "reason": None},
            "document": _document(old, src.part, corpus),
            "question": {"text": q_old, "author": author, "template": template(q_old)},
            "label": None,
            "pair": {"pair_id": pair_id, "sibling_id": u_id},
            "provenance": {"label_method": "pending", "construction": None, "jury": None, "human": None,
                           "note": None, "origin": None, "decision": decision},
        })
    return items, rejected
