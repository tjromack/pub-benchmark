"""The finance corpus: the filing catalog (corpus/finance.json, committed) and the canonical section texts
(data/finance/sections/, gitignored; from tools/extract_filing_delta.py). Every read is checked against the
committed sha256, so an item can never be validated against text that drifted.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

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
    def doc_id(self) -> str:
        return f"sec:{self.accession}"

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

    def locator(self) -> dict:
        return {"kind": "sec_filing", "cik": self.cik, "company": self.company, "form": self.form,
                "fiscal_year": self.fiscal_year, "fiscal_period": self.fiscal_period, "period_end": self.period_end,
                "accession": self.accession}


class FinanceCorpus:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.manifest = json.loads((root / "corpus" / "finance.json").read_text(encoding="utf-8"))
        self.filings = {f["accession"]: Filing(**f) for f in self.manifest["filings"]}
        self._texts: dict[tuple[str, str], str] = {}

    @property
    def text_release(self) -> str:
        return f"filing-delta {self.manifest['source']['data_release']}"

    def by_doc_id(self, doc_id: str) -> Filing:
        f = self.filings.get(doc_id.removeprefix("sec:"))
        if f is None or not doc_id.startswith("sec:"):
            raise CorpusError(f"{doc_id} is not in the finance corpus")
        return f

    def text(self, accession: str, part_id: str) -> str:
        """The canonical text of one part, checked against its committed sha256."""
        k = (accession, part_id)
        if k not in self._texts:
            meta = self.filings[accession].parts.get(part_id) if accession in self.filings else None
            if meta is None:
                raise CorpusError(f"{accession} {part_id} is not in the finance corpus")
            p = self.root / "data" / "finance" / "sections" / accession / f"{part_id}.txt"
            if not p.exists():
                raise CorpusError(f"{p} is missing; run tools/extract_filing_delta.py")
            b = p.read_bytes()
            if hashlib.sha256(b).hexdigest() != meta["sha256"]:
                raise CorpusError(f"{accession} {part_id}: text does not match its committed sha256")
            self._texts[k] = b.decode("utf-8")
        return self._texts[k]

    def diff(self, name: str) -> dict:
        meta = next((d for d in self.manifest["diffs"] if d["file"] == name), None)
        if meta is None:
            raise CorpusError(f"diff {name} is not in the finance corpus")
        b = (self.root / "data" / "finance" / "diffs" / name).read_bytes()
        if hashlib.sha256(b).hexdigest() != meta["sha256"]:
            raise CorpusError(f"diff {name} does not match its committed sha256")
        return json.loads(b)

    @cached_property
    def present(self) -> bool:
        return (self.root / "data" / "finance" / "sections").exists()
