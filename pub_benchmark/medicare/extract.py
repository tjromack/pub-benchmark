"""Chapter text from a Medicare Benefit Policy Manual PDF's page texts (PB-DEC 033). Pure: page strings in,
canonical body and an outcome out.

A chapter PDF is a table of contents (with the chapter's revision, "(Rev. 13459, Issued: 11-26-25)"), then the
sections, each heading followed within three lines by its own revision line ("(Rev. 103; Issued: 02-20-09; ...)"),
then a "Transmittals Issued for this Chapter" table. The table of contents lists the same headings without revision
lines, which is how the body's start is found. The body runs from the first heading that has a revision line to the
transmittal table, and that span is the canonical text every offset indexes.

Lines repeated at the top or bottom of most pages (running headers, page numbers) are removed and counted. Every
capture ends in exactly one outcome, with reasons:
- `ok`: title, revision, body start and transmittal table all found;
- `partial`: the body is usable but something was missing (no transmittal table: the body runs to the end);
- `failed`: no usable body (not a chapter, no revision on the contents, scanned, or too short).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

DASH = "-‐‑‒–—"
HEAD = re.compile(rf"^\s*(\d+(?:\.\d+)*)\s*[{DASH}]\s*(\S.*?)\s*$")
REV_LINE = re.compile(r"^\s*\(\s*Rev\.?\s*\d+")
# Seen in the wild: "(Rev. 13459, Issued: 11-26-25)", "(Rev. 12421; Issued; 12-21-23)", "(Rev. 198, 11- 06-14)"
TOC_REV = re.compile(r"\(\s*Rev\.?\s*(\d+)\s*[,;]?\s*(?:Issued\s*[:;]?\s*)?(\d{1,2})\s*[-/]\s*(\d{1,2})\s*[-/]\s*(\d{2,4})",
                     re.I)
TITLE = re.compile(rf"^\s*Chapter\s+(\d+)\s*[{DASH}]\s*(.+?)\s*$", re.I)
TRANSMITTALS = re.compile(r"Transmittals?\s+Issued\s+for\s+this\s+Chapter", re.I)
PAGE_NUMBER = re.compile(r"^\s*(?:Page\s+)?\d{1,3}(?:\s+of\s+\d{1,3})?\s*$", re.I)
MIN_BODY = 1000


@dataclass
class Extraction:
    outcome: str
    reasons: list[str]
    chapter: str = ""
    chapter_title: str = ""
    revision: int = 0
    issued: str = ""
    body: str = ""
    sections: list[tuple[str, str, int]] = field(default_factory=list)   # (number, title, start offset)
    furniture_removed: int = 0


def _date(m: re.Match) -> str:
    mo, d, y = int(m.group(2)), int(m.group(3)), int(m.group(4))
    y = y + 2000 if y < 100 else y
    return f"{y:04d}-{mo:02d}-{d:02d}"


def _furniture(pages: list[list[str]]) -> set[str]:
    """Lines at the top or bottom of more than half the pages, and page-number lines there."""
    if len(pages) < 4:
        return set()
    edge = Counter()
    for p in pages:
        nonblank = [l.strip() for l in p if l.strip()]
        edge.update(set(nonblank[:2] + nonblank[-2:]))
    out = {l for l, n in edge.items() if n > len(pages) / 2 and not HEAD.match(l) and not REV_LINE.match(l)}
    for p in pages:
        nonblank = [l.strip() for l in p if l.strip()]
        out |= {l for l in nonblank[:1] + nonblank[-1:] if PAGE_NUMBER.match(l)}
    return out


def _has_rev(lines: list[str], i: int) -> bool:
    """A section heading: its revision line follows within three lines, past blank lines and lines where the
    heading wraps, but never past another heading (the table of contents is headings with no revision lines)."""
    if not HEAD.match(lines[i]):
        return False
    for n in lines[i + 1:i + 4]:
        if REV_LINE.match(n):
            return True
        if HEAD.match(n):
            return False
    return False


def extract(page_texts: list[str], min_body: int = MIN_BODY) -> Extraction:
    if not page_texts:
        return Extraction("failed", ["the PDF has no pages"])
    pages = [[l.rstrip() for l in t.split("\n")] for t in page_texts]
    lines = [l for p in pages for l in p]
    # the contents header: non-blank lines before the first numbered heading (at most 15), so that a section's
    # revision line is never read as the chapter's
    head = []
    for l in (l for l in lines if l.strip()):
        if HEAD.match(l) or len(head) == 15:
            break
        head.append(l)
    ti = next((i for i, l in enumerate(head) if TITLE.match(l)), None)
    if ti is None:
        return Extraction("failed", ["no 'Chapter N - Title' line in the first 15 lines (not a chapter, or scanned)"])
    title = TITLE.match(head[ti])
    chapter_title = title.group(2)
    # a long title wraps: "Chapter 1 - Inpatient Hospital Services Covered Under" / "Part A"
    nxt = head[ti + 1].strip() if ti + 1 < len(head) else ""
    if nxt and not re.match(r"(Table of Contents|Transmittals|\(\s*Rev)", nxt, re.I) and not HEAD.match(nxt):
        chapter_title = f"{chapter_title} {nxt}"
    reasons = []
    # some contents pages carry two revision lines; the chapter's revision is the highest
    rev = max((m for l in head for m in TOC_REV.finditer(l)), key=lambda m: int(m.group(1)), default=None)
    if rev is None:
        # older captures omit it; the chapter's revision is then the highest revision any section carries
        rev = max((m for l in lines if REV_LINE.match(l) for m in TOC_REV.finditer(l)),
                  key=lambda m: int(m.group(1)), default=None)
        if rev is None:
            return Extraction("failed", ["no revision on the table of contents or on any section"])
        reasons.append("no revision on the table of contents: taken from the highest section revision")
    x = Extraction("partial" if reasons else "ok", reasons, chapter=f"{int(title.group(1)):02d}",
                   chapter_title=chapter_title, revision=int(rev.group(1)), issued=_date(rev))
    furniture = _furniture(pages)
    kept = []
    for l in lines:
        if l.strip() and l.strip() in furniture:
            x.furniture_removed += 1
            continue
        kept.append(l)
    start = next((i for i in range(len(kept)) if _has_rev(kept, i)), None)
    if start is None:
        x.outcome, x.reasons = "failed", ["no section heading followed by a revision line"]
        return x
    ends = [i for i, l in enumerate(kept) if i > start and TRANSMITTALS.search(l)]
    end = ends[-1] if ends else len(kept)
    if not ends:
        x.outcome = "partial"
        x.reasons.append("no transmittal table: the body runs to the end of the document")
    body_lines = kept[start:end]
    while body_lines and not body_lines[-1].strip():
        body_lines.pop()
    x.body = "\n".join(body_lines)
    if len(x.body) < min_body:
        x.outcome, x.reasons = "failed", [f"body is only {len(x.body)} characters"]
        return x
    pos = 0
    for i, l in enumerate(body_lines):
        if _has_rev(body_lines, i):
            m = HEAD.match(l)
            x.sections.append((m.group(1), m.group(2), pos))
        pos += len(l) + 1
    if x.furniture_removed:
        x.reasons.append(f"{x.furniture_removed} running header/footer or page-number lines removed")
    return x


def sections_of(body: str) -> list[tuple[str, str, int]]:
    """The (number, title, start offset) of every section heading in a canonical body."""
    lines = body.split("\n")
    out, pos = [], 0
    for i, l in enumerate(lines):
        if _has_rev(lines, i):
            m = HEAD.match(l)
            out.append((m.group(1), m.group(2), pos))
        pos += len(l) + 1
    return out


@dataclass(frozen=True)
class Unit:
    kind: str      # paragraph | heading | revision
    start: int
    end: int
    section: str   # "10.2.3 - Medicare Policy Concerning Bed-Confinement"


def units(body: str, sections: list[tuple[str, str, int]]) -> list[Unit]:
    """Blank-line-separated blocks of the body, with heading and revision lines as their own units."""
    out = []
    pos = 0
    block_start = None
    block_end = 0

    def section_at(o: int) -> str:
        cur = ""
        for num, title, s in sections:
            if s <= o:
                cur = f"{num} - {title}"
        return cur

    def flush():
        nonlocal block_start
        if block_start is not None:
            out.append(Unit("paragraph", block_start, block_end, section_at(block_start)))
            block_start = None

    for line in body.split("\n"):
        s, e = pos, pos + len(line)
        pos = e + 1
        if not line.strip():
            flush()
            continue
        if REV_LINE.match(line) or (HEAD.match(line) and len(line) <= 140 and not line.rstrip().endswith(".")):
            flush()
            out.append(Unit("revision" if REV_LINE.match(line) else "heading", s, e, section_at(s)))
            continue
        if block_start is None:
            block_start = s
        block_end = e
    flush()
    return out
