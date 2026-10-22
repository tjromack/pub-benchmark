"""Drafts are parsed strictly, and the builder refuses anything the check doesn't support (PB-DEC 018, 026)."""
import pytest

from conftest import T, T1, VENEZUELA
from pub_benchmark.construct.build import build
from pub_benchmark.construct.draft import DraftError, parse
from pub_benchmark.construct.sources import Source

GOOD = ('{"usable": true, "reason": "", "question": "What does {doc} say about Venezuela?", "answer": "controls", '
        '"anchors": [{"term": "Venezuela", "variants": ["bolívar"]}]}')


def test_parse_accepts_a_fenced_reply():
    d = parse("```json\n" + GOOD + "\n```")
    assert d["usable"] and d["anchors"] == [{"term": "Venezuela", "variants": ["bolívar"]}]


@pytest.mark.parametrize("reply,why", [
    ("no json here", "no JSON"),
    ('{"usable": "yes"}', "boolean"),
    (GOOD.replace("{doc} say", "the 10-K say"), "exactly once"),
    (GOOD.replace("{doc} say", "{doc} and {doc} say"), "exactly once"),
    (GOOD.replace('[{"term": "Venezuela", "variants": ["bolívar"]}]', "[]"), "1 to 3"),
    (GOOD.replace('"term": "Venezuela"', '"term": " "'), "no term"),
])
def test_parse_rejects(reply, why):
    with pytest.raises(DraftError, match=why):
        parse(reply)


def test_unusable_is_kept_with_its_reason():
    assert parse('{"usable": false, "reason": "boilerplate"}') == {"usable": False, "reason": "boilerplate"}


def source(corpus):
    s = corpus.text(T, "10K_1A").index(VENEZUELA)
    return Source("d.json", 9, T, T1, s, s + len(VENEZUELA), VENEZUELA)


def draft(**kw):
    d = parse(GOOD)
    d.update(kw)
    return d


def test_builds_a_pair_with_the_document_named_in_each(corpus):
    items, rejected = build([(source(corpus), draft())], corpus, "model-x")
    u, a = items
    assert not rejected
    assert u["question"]["text"] == "What does Acme's 10-K for fiscal 2020 say about Venezuela?"
    assert a["question"]["text"] == "What does Acme's 10-K for fiscal 2019 say about Venezuela?"
    assert u["provenance"]["label_method"] == "construction" and a["provenance"]["label_method"] == "pending"
    assert u["question"]["author"] == {"kind": "model", "id": "model-x"}


@pytest.mark.parametrize("d,stage", [
    (draft(anchors=[{"term": "competition", "variants": []}]), "distinctive"),   # in every filing
    (draft(anchors=[{"term": "Venezuela", "variants": ["tariffs"]}]), "check"),  # a variant is in the later filing
    (draft(anchors=[{"term": "Peru", "variants": []}]), "check"),                # not in the passage (and not common)
    ({"usable": False, "reason": "boilerplate"}, "draft"),
    ({"error": "invalid JSON"}, "draft"),
])
def test_rejections_are_kept_with_a_stage(corpus, d, stage):
    items, rejected = build([(source(corpus), d)], corpus, "model-x")
    assert items == [] and rejected[0]["stage"] == stage
