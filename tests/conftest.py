"""A three-filing synthetic corpus in a temp directory, so validator and construction tests need no data/.

Filer 9 files 10-Ks for fiscal 2018, 2019 and 2020. The 2019 risk factors carry a paragraph about Venezuela that
2020 dropped; 2018 never had it (so "Venezuela" is in a third of the corpus, a distinctive anchor).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from pub_benchmark.corpus import FinanceCorpus

VENEZUELA = ("Our operations in Venezuela are subject to currency controls that limit our ability to repatriate "
             "cash, and further devaluation of the bolívar could reduce the value of our assets there.")
TEXTS = {
    "0000000009-19-000001": "We face intense competition.\n\nOur suppliers may fail to deliver on time.",
    "0000000009-20-000001": "We face intense competition.\n\n" + VENEZUELA + "\n\nOur suppliers may fail to deliver on time.",
    "0000000009-21-000001": "We face intense competition.\n\nOur suppliers may fail to deliver on time, and tariffs "
                            "may raise our costs.",
}
YEARS = {"0000000009-19-000001": "2018", "0000000009-20-000001": "2019", "0000000009-21-000001": "2020"}
T, T1 = "0000000009-20-000001", "0000000009-21-000001"


def write_corpus(root: Path, texts: dict[str, str]) -> None:
    filings = []
    for acc, text in texts.items():
        b = text.encode("utf-8")
        p = root / "data" / "finance" / "sections" / acc / "10K_1A.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        y = YEARS[acc]
        filings.append({"accession": acc, "cik": 9, "company": "Acme", "form": "10-K", "period_end": f"{y}-12-31",
                        "fiscal_year": y, "fiscal_period": "FY", "url": f"https://www.sec.gov/Archives/edgar/data/9/{acc}.htm",
                        "parts": {"10K_1A": {"sha256": hashlib.sha256(b).hexdigest(), "chars": len(text)}}})
    (root / "corpus").mkdir(exist_ok=True)
    (root / "corpus" / "finance.json").write_text(json.dumps({
        "source": {"repo": "x", "tag": "t", "commit": "c", "data_release": "data-test"},
        "filings": filings, "diffs": []}), encoding="utf-8")


@pytest.fixture
def corpus(tmp_path: Path) -> FinanceCorpus:
    write_corpus(tmp_path, TEXTS)
    return FinanceCorpus(tmp_path)
