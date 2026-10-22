"""Text folding and whole-word search, shared by the construction check and the validator. Pure.

Folding makes typography irrelevant to matching: filer HTML spells the same word with curly or straight quotes,
en or em dashes, non-breaking spaces, and (in older filer-agent HTML) U+0092 for an apostrophe (filing-delta M0).
"""
from __future__ import annotations

import re
import unicodedata

_MAP = str.maketrans({
    "‘": "'", "’": "'", "\u0092": "'", "‛": "'", "′": "'",
    "“": '"', "”": '"', "\u0093": '"', "\u0094": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
    " ": " ", " ": " ", " ": " ",
})
_WS = re.compile(r"\s+")


def fold(s: str) -> str:
    """Casefolded, NFKC, typography mapped to ASCII, whitespace collapsed to single spaces."""
    return _WS.sub(" ", unicodedata.normalize("NFKC", s.translate(_MAP)).casefold()).strip()


def word_pattern(term: str) -> re.Pattern:
    """`term` as a whole word or phrase, allowing a plural or possessive ending ("tariff" finds "tariffs",
    "tariff's"). Matched against folded text."""
    return re.compile(rf"(?<![\w]){re.escape(fold(term))}(?:s|es|'s)?(?![\w])")


def contains_word(term: str, folded_text: str) -> bool:
    return word_pattern(term).search(folded_text) is not None
