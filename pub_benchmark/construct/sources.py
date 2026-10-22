"""Pick the removed units that construction drafts questions from (labeling guide §4, PB-DEC 026). Deterministic.

Finance: a 10-K Item 1A unit that filing-delta's diff marks `removed`, on its own (not part of a split or merge),
from a pair with full text on both sides and no anomaly flag (a flag can mean a boundary error upstream, filing-delta
FD-DEC 019). Risk factors only: MD&A units are often removed just because the period rolled forward, and the later
filing restates the figure (guide §4.1). Medicare units come from `pub_benchmark.medicare.diff` (PB-DEC 033).

Either way the unit must be a whole paragraph of 300 to 2,000 characters that starts like a sentence and ends with
one, so it states something a question can ask about and isn't a page-break fragment.

Selection is a seeded shuffle within each group (a filer, a manual chapter), taken round-robin across that group's
version pairs, so every group and every pair is represented before any one contributes more.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

SEED = "pb-m1-construction-v1"
SECTION = "10K_1A"
MIN_CHARS, MAX_CHARS = 300, 2000
_STARTS = re.compile(r"^[A-Z0-9\"'“‘(]")
_ENDS = re.compile(r"[.!?][\"'”’)]?$")


@dataclass(frozen=True)
class Source:
    diff: str            # the version pair it was removed in
    group: object        # what selection spreads across: a filer's CIK, a manual chapter
    old: str             # document key of version t (the unit is in it)
    new: str             # document key of version t+1 (the unit is gone from it)
    start: int
    end: int
    text: str
    part: str = SECTION
    context: str = ""    # the section heading over the unit, when the domain has one

    @property
    def key(self) -> str:
        return f"{self.old}|{self.part}|{self.start}"


def paragraph_ok(t: str) -> bool:
    return MIN_CHARS <= len(t) <= MAX_CHARS and bool(_STARTS.match(t)) and bool(_ENDS.search(t.strip()))


def eligible(corpus) -> list[Source]:
    """Finance: removed Item 1A paragraphs from filing-delta's diffs."""
    out = []
    for meta in corpus.manifest["diffs"]:
        if meta["section"] != SECTION or meta["state"] != "full -> full" or meta["flags"]:
            continue
        d = corpus.diff(meta["file"])
        text = corpus.text(meta["old"], SECTION)
        for op in d["ops"]:
            if op["status"] != "removed" or len(op["old"]) != 1:
                continue
            kind, s, e = d["old_units"][op["old"][0]]
            t = text[s:e]
            if kind == "paragraph" and paragraph_ok(t):
                out.append(Source(meta["file"], meta["cik"], meta["old"], meta["new"], s, e, t))
    return out


def _rank(src: Source) -> str:
    return hashlib.sha256(f"{SEED}|{src.key}".encode()).hexdigest()


def select(sources: list[Source], per_group: int) -> list[Source]:
    """Up to `per_group` units per group: seeded order within each version pair, then round-robin across pairs."""
    picked = []
    for g in sorted({s.group for s in sources}, key=lambda g: (isinstance(g, str), g)):   # CIKs stay numeric
        by_pair: dict[str, list[Source]] = {}
        for s in sorted((s for s in sources if s.group == g), key=_rank):
            by_pair.setdefault(s.diff, []).append(s)
        queues = [by_pair[k] for k in sorted(by_pair, key=lambda k: _rank(by_pair[k][0]))]
        mine = []
        while len(mine) < per_group and any(queues):
            for q in queues:
                if q and len(mine) < per_group:
                    mine.append(q.pop(0))
        picked += mine
    return picked
