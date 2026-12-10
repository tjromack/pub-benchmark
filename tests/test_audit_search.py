"""The audit page's search (PB-DEC 049): words in any order, forgiving endings and one typo, quotes for a phrase, and
the closest sentences when none has every word. It reads only the document text already on the page. The matcher is
JavaScript, so it runs through node; the test skips where node isn't installed."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PAGE = Path(__file__).resolve().parents[1] / "tools" / "audit_search.js"
SENTENCES = [
    "Hospitals are reimbursed monthly for each covered stay.",     # 0
    "Payment is made monthly and is paid in arrears.",             # 1
    "Fees are due when the claim is filed.",                       # 2
    "The deductible is $1,000 per benefit period.",                # 3
    "A co-payment applies to each outpatient visit.",              # 4
    "Each category of service has its own rules.",                 # 5
    "Claims paid  monthly are reported quarterly.",                # 6
]
QUERIES = {
    "endings": "reimbursement",
    "order": "monthly paid",
    "typo": "reimbursment",
    "phrase": '"paid monthly"',
    "fallback": "reimbursed weekly",
    "stopwords": "what is the fee",
    "number": "1000",
    "hyphen": "copayment",
    "short": "cat",
}


@pytest.fixture(scope="module")
def results():
    node = shutil.which("node")
    if not node:
        pytest.skip("node isn't installed")
    src = PAGE.read_text(encoding="utf-8")
    a, b = src.index("// --- matcher"), src.index("// --- end matcher ---")
    script = src[a:b] + f"\nconst S = {json.dumps(SENTENCES)}, Q = {json.dumps(QUERIES)}, out = {{}};\n" \
        "for (const [k, q] of Object.entries(Q)) out[k] = search(S, q);\nconsole.log(JSON.stringify(out));\n"
    r = subprocess.run([node, "-e", script], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def hit_ids(r):
    return sorted(h["n"] for h in r["hits"])


def marked(r, n):
    h = next(h for h in r["hits"] if h["n"] == n)
    return sorted(SENTENCES[n][i:j] for i, j in h["ranges"])


def test_word_endings_are_forgiven(results):
    assert hit_ids(results["endings"]) == [0] and marked(results["endings"], 0) == ["reimbursed"]


def test_words_match_in_any_order_but_a_phrase_keeps_its_order(results):
    assert hit_ids(results["order"]) == [1, 6]
    assert hit_ids(results["phrase"]) == [6] and marked(results["phrase"], 6) == ["paid  monthly"]


def test_one_typo_in_a_longer_word_is_forgiven(results):
    assert hit_ids(results["typo"]) == [0]


def test_with_no_sentence_having_every_word_the_closest_are_shown(results):
    r = results["fallback"]
    assert (r["terms"], r["best"]) == (2, 1) and hit_ids(r) == [0]


def test_question_words_are_ignored_and_plurals_match(results):
    assert hit_ids(results["stopwords"]) == [2]


def test_numbers_match_without_their_commas(results):
    assert hit_ids(results["number"]) == [3] and marked(results["number"], 3) == ["1,000"]


def test_a_hyphenated_word_matches_written_as_one(results):
    assert hit_ids(results["hyphen"]) == [4]


def test_a_short_word_does_not_match_inside_longer_ones(results):
    assert results["short"]["hits"] == []
