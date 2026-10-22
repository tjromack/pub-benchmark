"""The construction check: `removed_unit_anchor_absence` (labeling guide §4, PB-DEC 018). Pure.

An unanswerable item is built only if every anchor term appears in the removed unit (so the passage really did state
the fact), and no anchor and no variant appears anywhere in the parts shown from the later version. Matching is on
folded text, whole words, with plural and possessive endings allowed (pub_benchmark.text).

The label this proves is narrow: the anchors are absent from the parts shown. A paraphrase that avoids every anchor
and variant would make it wrong, which is why the jury screens these items and the audit samples them.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from ..text import contains_word, fold

CHECK = "removed_unit_anchor_absence"


def code_sha() -> str:
    """Hash of the code that decides the check: this module and the text folding it relies on."""
    here = Path(__file__).resolve()
    h = hashlib.sha256()
    for p in (here, here.parents[1] / "text.py"):
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


@dataclass(frozen=True)
class Anchor:
    term: str
    variants: tuple[str, ...] = ()

    def forms(self) -> tuple[str, ...]:
        return (self.term, *self.variants)


@dataclass
class Result:
    present_in_source: bool
    absent_from_parts: bool
    missing_from_source: list[str] = field(default_factory=list)   # anchor terms not found in the removed unit
    found_in_parts: list[str] = field(default_factory=list)        # "<form> in <part_id>" for every hit

    @property
    def ok(self) -> bool:
        return self.present_in_source and self.absent_from_parts


def check(anchors: list[Anchor], source_text: str, parts: dict[str, str]) -> Result:
    """`source_text` is the removed unit; `parts` maps each part_id shown from the later version to its text."""
    if not anchors:
        return Result(False, False, missing_from_source=["(no anchors)"])
    src = fold(source_text)
    missing = [a.term for a in anchors if not contains_word(a.term, src)]
    found = []
    for pid, text in parts.items():
        t = fold(text)
        found += [f"{form!r} in {pid}" for a in anchors for form in a.forms() if contains_word(form, t)]
    return Result(not missing, not found and bool(parts), missing, found)
