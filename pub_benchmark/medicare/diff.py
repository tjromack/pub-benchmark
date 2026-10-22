"""Which paragraphs of one chapter revision are gone from the next (PB-DEC 033). Pure and deterministic.

A paragraph of revision t is *kept* if its folded text appears verbatim in revision t+1, or if some paragraph of t+1
contains at least 60% of its content words (a rewording or a move). Otherwise it is *removed*. Only removed
paragraphs become construction sources, and the anchor check (PB-DEC 018) still has to prove their content is
absent. This step only proposes; it doesn't need filing-delta's aligner, because nothing downstream trusts it alone.
"""
from __future__ import annotations

import re
from collections import Counter

from ..text import fold
from .extract import Unit

KEEP = 0.6
_WORD = re.compile(r"[a-z][a-z0-9'-]{2,}")
STOP = set("the and for are was were been its this that with from our any other such these those which their than "
           "also not may can will must shall under over into upon only all each both when where what who whom whose "
           "has have had does did being".split())


def content_words(t: str) -> set[str]:
    return {w for w in _WORD.findall(fold(t)) if w not in STOP}


def removed(old_body: str, old_units: list[Unit], new_body: str, new_units: list[Unit]) -> list[Unit]:
    new_folded = fold(new_body)
    new_sets = [content_words(new_body[u.start:u.end]) for u in new_units if u.kind == "paragraph"]
    index: dict[str, list[int]] = {}
    for i, s in enumerate(new_sets):
        for w in s:
            index.setdefault(w, []).append(i)
    out = []
    for u in old_units:
        if u.kind != "paragraph":
            continue
        t = old_body[u.start:u.end]
        if fold(t) in new_folded:
            continue
        words = content_words(t)
        if not words:
            continue
        shared = Counter(i for w in words for i in index.get(w, ()))
        best = max(shared.values(), default=0) / len(words)
        if best < KEEP:
            out.append(u)
    return out
