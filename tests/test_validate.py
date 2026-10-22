"""The validator must catch every forged or broken item (PB-DEC 025).

Valid items are built by the real construction builder over the synthetic corpus (conftest), then broken one way at
a time. Each break must be reported, and the untouched set must report nothing.
"""
import copy
import hashlib
import json

import pytest

from conftest import T, T1, VENEZUELA, TEXTS, write_corpus
from pub_benchmark.construct.build import build
from pub_benchmark.construct.sources import Source
from pub_benchmark.corpus import FinanceCorpus
from pub_benchmark.validate import validate

DRAFT = {"usable": True, "reason": "", "question": "What does {doc} say in its risk factors about Venezuela?",
         "answer": "currency controls", "anchors": [{"term": "Venezuela", "variants": ["bolívar"]}]}


def pair(corpus):
    text = corpus.text(T, "10K_1A")
    s = text.index(VENEZUELA)
    src = Source("9_10K_1A.json", 9, T, T1, s, s + len(VENEZUELA), VENEZUELA)
    items, rejected = build([(src, DRAFT)], corpus, "model-x")
    assert not rejected
    return items


def answerable(corpus, u, a):
    """The pending sibling, labeled as a unanimous jury would label it."""
    text = corpus.text(T, "10K_1A")
    s = text.index(VENEZUELA)
    span = {"part_id": "10K_1A", "char_start": s, "char_end": s + len(VENEZUELA), "text": VENEZUELA}
    chk = None
    a = copy.deepcopy(a)
    a["label"] = {"answerable": True, "unanswerable_kind": None, "gold_answers": ["currency controls"],
                  "evidence": [span]}
    a["provenance"]["label_method"] = "jury"
    a["provenance"]["jury"] = {"agreement": "unanimous", "verdicts": [
        {"model_id": m, "state": "answerable", "quotes": [span], "answer": "currency controls", "plausibility": chk,
         "rationale": "The paragraph states it."} for m in ("j1", "j2")]}
    a["provenance"]["note"] = {"text": "The paragraph states it.", "author": "jury", "model_written": True,
                               "model_id": "j1"}
    return a


@pytest.fixture
def items(corpus):
    u, a = pair(corpus)
    return [u, answerable(corpus, u, a)]


def test_valid_set_passes(corpus, items):
    assert validate(items, corpus) == []


def test_pending_sibling_passes(corpus):
    assert validate(pair(corpus), corpus) == []


def caught(corpus, items, mutate, expect):
    items = copy.deepcopy(items)
    mutate(items)
    problems = validate(items, corpus)
    assert any(expect in p for p in problems), problems


@pytest.mark.parametrize("name,mutate,expect", [
    ("forged evidence text", lambda it: it[1]["label"]["evidence"][0].update(text=VENEZUELA.upper()), "not the part's slice"),
    ("shifted offsets", lambda it: it[1]["label"]["evidence"][0].update(char_start=it[1]["label"]["evidence"][0]["char_start"] + 1), "not the part's slice"),
    ("offsets past the end", lambda it: it[1]["label"]["evidence"][0].update(char_end=10**6), "outside"),
    ("forged jury quote", lambda it: it[1]["provenance"]["jury"]["verdicts"][1]["quotes"][0].update(text="x" * len(VENEZUELA)), "jury j2 quote 0"),
    ("evidence in a part not shown", lambda it: it[1]["label"]["evidence"][0].update(part_id="10K_7"), "not a part shown"),
    ("forged source unit", lambda it: it[0]["provenance"]["construction"]["source_unit"]["span"].update(text="Our operations elsewhere."), "construction.source_unit"),
    ("anchor not in the source", lambda it: it[0]["provenance"]["construction"]["anchors"].append({"term": "Argentina", "variants": []}), "not in the source unit"),
    ("anchor that is in the later filing", lambda it: it[0]["provenance"]["construction"]["anchors"].append({"term": "competition", "variants": []}), "found in the parts shown"),
    ("variant that is in the later filing", lambda it: it[0]["provenance"]["construction"]["anchors"][0]["variants"].append("tariffs"), "found in the parts shown"),
    ("stale check code", lambda it: it[0]["provenance"]["construction"].update(code_sha="0" * 12), "rebuild"),
    ("source from a later filing", lambda it: it[0]["provenance"]["construction"]["source_unit"].update(doc_id=f"sec:{T1}"), "construction"),
    ("wrong document title", lambda it: it[0]["document"].update(title="Acme 10-K"), "document.title"),
    ("wrong part hash", lambda it: it[0]["document"]["parts"][0].update(text_sha256="0" * 64), "hash or length"),
    ("document not in corpus", lambda it: it[0]["document"].update(doc_id="sec:0000000009-99-000001"), "not in the finance corpus"),
    ("unfilled placeholder", lambda it: it[1]["question"].update(text="What does {doc} say?"), "placeholder"),
    ("pair questions differ", lambda it: it[1]["question"].update(text=it[1]["question"]["text"].replace("Venezuela", "Peru")), "differ beyond"),
    ("pair not reciprocal", lambda it: it[1]["pair"].update(pair_id="pair-0999"), "not reciprocal"),
    ("pair sibling missing", lambda it: it.pop(1), "is missing"),
    ("duplicate id", lambda it: it[1].update(id=it[0]["id"]), "used 2 times"),
    ("unanswerable with evidence", lambda it: it[0]["label"]["evidence"].append(it[1]["label"]["evidence"][0]), "schema"),
    ("jury note not model-written", lambda it: it[1]["provenance"]["note"].update(model_written=False), "schema"),
    ("construction labeled answerable", lambda it: it[0]["label"].update(answerable=True, unanswerable_kind=None), "schema"),
    ("scored with a split jury", lambda it: (it[1]["status"].update(state="scored"), it[1]["provenance"]["jury"].update(agreement="split")), "schema"),
    ("pending item scored", lambda it: it.__setitem__(1, {**it[1], "status": {"state": "scored", "reason": None}, "label": None, "provenance": {**it[1]["provenance"], "label_method": "pending", "jury": None, "note": None}}), "schema"),
    ("labeled item without a note", lambda it: it[1]["provenance"].update(note=None), "schema"),
])
def test_break_is_caught(corpus, items, name, mutate, expect):
    caught(corpus, items, mutate, expect)


def test_corpus_text_edited_on_disk_is_caught(tmp_path, items):
    corpus = FinanceCorpus(tmp_path)
    p = tmp_path / "data" / "finance" / "sections" / T1 / "10K_1A.txt"
    p.write_text(TEXTS[T1] + " Venezuela.", encoding="utf-8")
    assert any("committed sha256" in x for x in validate(items, corpus))


def test_corpus_that_now_contains_the_anchor_fails_the_recheck(tmp_path, items):
    """Even with every hash consistent, a later text that mentions an anchor fails the re-run check."""
    texts = dict(TEXTS)
    texts[T1] = TEXTS[T1] + " Venezuela remains a risk."
    write_corpus(tmp_path, texts)
    corpus = FinanceCorpus(tmp_path)
    meta = json.loads((tmp_path / "corpus" / "finance.json").read_text(encoding="utf-8"))
    new = next(f for f in meta["filings"] if f["accession"] == T1)["parts"]["10K_1A"]
    items = copy.deepcopy(items)
    items[0]["document"]["parts"][0].update(text_sha256=new["sha256"], chars=new["chars"])
    problems = validate(items, corpus)
    assert problems and all("found in the parts shown" in p for p in problems), problems
    assert hashlib.sha256(texts[T1].encode()).hexdigest() == new["sha256"]
