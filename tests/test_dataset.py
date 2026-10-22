"""The committed finance dataset, checked against the real corpus. Skipped when data/ is absent (a fresh clone
before the data release is fetched); the clean-clone job (M10) runs them with the release in place."""
import json
from pathlib import Path

import pytest

from pub_benchmark.build3 import import_items, template
from pub_benchmark.corpus import FinanceCorpus
from pub_benchmark.validate import load, validate

ROOT = Path(__file__).resolve().parents[1]
corpus = FinanceCorpus(ROOT)
needs_data = pytest.mark.skipif(not corpus.present, reason="data/finance not present")


@needs_data
def test_every_committed_item_validates():
    items = load(ROOT / "dataset" / "finance.jsonl")
    assert items and validate(items, corpus) == []


@needs_data
def test_build3_import_matches_the_dispositions():
    """PB-DEC 022 as amended by 029: 35 candidates, 6 dev, 13 without a document, 6 needing two documents."""
    originals = load(ROOT / "inputs" / "filing-delta" / "b4-finance-qa.jsonl")
    scopes = json.loads((ROOT / "corpus" / "build3-scopes.json").read_text(encoding="utf-8"))
    items, skipped = import_items(originals, scopes, corpus)
    states = [i["status"]["state"] for i in items]
    assert (states.count("candidate"), states.count("dev")) == (35, 6)
    reasons = [s["reason"].split(":")[0] for s in skipped]
    assert (reasons.count("no document"), reasons.count("two documents"), len(skipped)) == (13, 6, 19)
    assert all(i["provenance"]["origin"]["original_item"] in originals for i in items)


@pytest.mark.parametrize("q,t", [
    ("How many iPhones did Apple sell in fiscal 2023, according to its 10-K?", "how_much_many"),
    ("Does Weyco have long-term contracts with its foreign manufacturers?", "yes_no"),
    ("What drove the decline in Walmart International's gross profit rate?", "why"),
    ("According to JPMorgan's 2021 10-K, how could regulation outside the U.S. affect its operations?", "how_describe"),
    ("What does GE's 2024 10-K say about whether its cyber insurance will cover liabilities?", "what_does_say"),
    ("What were the pre-tax earnings of Berkshire's retail group in 2019?", "what_value"),
    ("Who does Berkshire's 2022 10-K say would replace Warren Buffett?", "who_which"),
])
def test_template(q, t):
    assert template(q) == t
