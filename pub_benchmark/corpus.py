"""The corpora: a committed catalog of documents with every part's sha256, and the canonical part texts under
data/ (gitignored). Every read is checked against the committed sha256, so an item can never be validated against
text that drifted.

Two domains share one interface (`documents`, `text`, `by_doc_id`, `text_release`), so construction and validation
don't know which domain they're in:
- finance: SEC 10-K/10-Q narrative sections from filing-delta (corpus/finance.json; PB-DEC 024);
- medicare: revisions of CMS Medicare Benefit Policy Manual chapters (corpus/medicare.json; PB-DEC 030, 033).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Characters shown to a model per item, all parts together (methodology §2; PB-DEC 033). About 110k tokens. An item
# over it is excluded, never cut.
CONTEXT_CAP = 450_000

PART_HEADING = {"10K_1A": "Item 1A. Risk Factors",
                "10K_7": "Item 7. Management's Discussion and Analysis of Financial Condition and Results of Operations",
                "10Q_P1_2": "Part I, Item 2. Management's Discussion and Analysis of Financial Condition and Results "
                            "of Operations",
                "10Q_P2_1A": "Part II, Item 1A. Risk Factors"}


class CorpusError(RuntimeError):
    pass


@dataclass(frozen=True)
class Filing:
    accession: str
    cik: int
    company: str
    form: str
    period_end: str
    fiscal_year: str
    fiscal_period: str
    url: str
    parts: dict          # part_id -> {"sha256", "chars"}

    @property
    def key(self) -> str:
        return self.accession

    @property
    def doc_id(self) -> str:
        return f"sec:{self.accession}"

    @property
    def version(self) -> str:
        return self.accession

    @property
    def version_date(self) -> str:
        return self.period_end

    @property
    def series(self) -> str:
        """Documents in one series are versions of each other (a construction pair stays within one)."""
        return f"sec:{self.cik}:{self.form}"

    @property
    def title(self) -> str:
        when = f"fiscal {self.fiscal_year}" if self.form == "10-K" else \
            f"{self.fiscal_period} of fiscal {self.fiscal_year}"
        return f"{self.company} {self.form}, {when} (period ended {self.period_end})"

    @property
    def phrase(self) -> str:
        """How a question names this document. Pair siblings differ only in this phrase (labeling guide §5)."""
        if self.form == "10-K":
            return f"{self.company}'s 10-K for fiscal {self.fiscal_year}"
        return f"{self.company}'s 10-Q for {self.fiscal_period} of fiscal {self.fiscal_year}"

    @property
    def group(self) -> str:
        return self.company

    def heading(self, part_id: str) -> str:
        return PART_HEADING[part_id]

    def locator(self) -> dict:
        return {"kind": "sec_filing", "cik": self.cik, "company": self.company, "form": self.form,
                "fiscal_year": self.fiscal_year, "fiscal_period": self.fiscal_period, "period_end": self.period_end,
                "accession": self.accession}


@dataclass(frozen=True)
class Chapter:
    key: str             # "100-02-c10-r13459"
    chapter: str         # "10"
    chapter_title: str   # "Ambulance Services"
    revision: int
    issued: str          # ISO date the revision was issued, from the chapter's table of contents
    cms_url: str
    archive_url: str
    capture: str         # archive timestamp
    pdf_sha256: str
    parts: dict          # {"body": {"sha256", "chars"}}

    MANUAL = "Medicare Benefit Policy Manual"

    @property
    def doc_id(self) -> str:
        return f"cms:100-02:c{self.chapter}:r{self.revision}"

    @property
    def url(self) -> str:
        return self.archive_url

    @property
    def version(self) -> str:
        return f"Rev. {self.revision}"

    @property
    def version_date(self) -> str:
        return self.issued

    @property
    def series(self) -> str:
        return f"cms:100-02:c{self.chapter}"

    @property
    def title(self) -> str:
        return f"{self.MANUAL}, Chapter {int(self.chapter)} - {self.chapter_title} (Rev. {self.revision}, " \
               f"issued {self.issued})"

    @property
    def phrase(self) -> str:
        return f"Chapter {int(self.chapter)} of the {self.MANUAL} (Rev. {self.revision})"

    @property
    def group(self) -> str:
        return f"{self.MANUAL}, Chapter {int(self.chapter)} - {self.chapter_title}"

    def heading(self, part_id: str) -> str:
        return f"Chapter {int(self.chapter)} - {self.chapter_title}"

    def locator(self) -> dict:
        return {"kind": "cms_iom", "publication": "100-02", "manual": self.MANUAL, "chapter": self.chapter,
                "chapter_title": self.chapter_title, "revision": self.revision, "issued": self.issued,
                "cms_url": self.cms_url, "archive_capture": self.capture, "pdf_sha256": self.pdf_sha256}


class _Corpus:
    domain = ""
    prefix = ""          # doc_id prefix
    manifest_name = ""
    text_dir = ""

    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.manifest = json.loads((root / "corpus" / self.manifest_name).read_text(encoding="utf-8"))
        self.documents = self._documents()
        self._by_id = {d.doc_id: d for d in self.documents.values()}
        self._texts: dict[tuple[str, str], str] = {}

    def _documents(self) -> dict:
        raise NotImplementedError

    def _path(self, key: str, part_id: str) -> Path:
        return self.root / "data" / self.text_dir / key / f"{part_id}.txt"

    @property
    def text_release(self) -> str:
        return self.manifest["text_release"]

    def by_doc_id(self, doc_id: str):
        d = self._by_id.get(doc_id)
        if d is None:
            raise CorpusError(f"{doc_id} is not in the {self.domain} corpus")
        return d

    def text(self, key: str, part_id: str) -> str:
        """The canonical text of one part, checked against its committed sha256."""
        k = (key, part_id)
        if k not in self._texts:
            meta = self.documents[key].parts.get(part_id) if key in self.documents else None
            if meta is None:
                raise CorpusError(f"{key} {part_id} is not in the {self.domain} corpus")
            p = self._path(key, part_id)
            if not p.exists():
                raise CorpusError(f"{p} is missing; rebuild the {self.domain} corpus texts")
            b = p.read_bytes()
            if hashlib.sha256(b).hexdigest() != meta["sha256"]:
                raise CorpusError(f"{key} {part_id}: text does not match its committed sha256")
            self._texts[k] = b.decode("utf-8")
        return self._texts[k]

    @cached_property
    def present(self) -> bool:
        return (self.root / "data" / self.text_dir).exists()


class FinanceCorpus(_Corpus):
    domain, manifest_name, text_dir = "finance", "finance.json", "finance/sections"

    def _documents(self) -> dict:
        return {f["accession"]: Filing(**f) for f in self.manifest["filings"]}

    @property
    def filings(self) -> dict:
        return self.documents

    @property
    def text_release(self) -> str:
        return f"filing-delta {self.manifest['source']['data_release']}"

    def diff(self, name: str) -> dict:
        meta = next((d for d in self.manifest["diffs"] if d["file"] == name), None)
        if meta is None:
            raise CorpusError(f"diff {name} is not in the finance corpus")
        b = (self.root / "data" / "finance" / "diffs" / name).read_bytes()
        if hashlib.sha256(b).hexdigest() != meta["sha256"]:
            raise CorpusError(f"diff {name} does not match its committed sha256")
        return json.loads(b)


class MedicareCorpus(_Corpus):
    domain, manifest_name, text_dir = "medicare", "medicare.json", "medicare/text"

    def _documents(self) -> dict:
        return {c["key"]: Chapter(**c) for c in self.manifest["documents"]}


def load_corpora(root: Path = ROOT) -> dict:
    """Every corpus whose committed catalog exists, by domain."""
    out = {}
    for cls in (FinanceCorpus, MedicareCorpus):
        if (root / "corpus" / cls.manifest_name).exists():
            out[cls.domain] = cls(root)
    return out
