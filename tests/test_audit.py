"""The blind audit (PB-DEC 020, 043): the sample is fixed by the key's hash, and nothing the browser receives can
reveal a label. The failure this guards against is the one Build 3 measured: a labeler who can see the answer agrees
with it (FD-DEC 026: 0/99 overrides)."""
import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from pub_benchmark import audit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def test_sample_is_fixed_by_the_key_hash():
    ids = [f"pb-x-{n:04d}" for n in range(200)]
    s1, s2 = audit.sample(ids, "ab" * 32, 50), audit.sample(list(reversed(ids)), "ab" * 32, 50)
    assert s1 == s2 and len(set(s1)) == 50                      # the input order doesn't matter
    assert audit.sample(ids, "cd" * 32, 50) != s1               # another key, another sample
    assert len(audit.sample(ids[:10], "ab" * 32, 50)) == 10


def test_sentences_are_real_spans():
    t = "First sentence. Second one?\n\nA new paragraph without a stop"
    spans = audit.sentences(t)
    assert [t[s:e] for s, e in spans] == ["First sentence.", "Second one?", "A new paragraph without a stop"]


ITEM = {"id": "pb-fin-1043", "pair": {"pair_id": "pair-fin-0001", "sibling_id": "pb-fin-1044"},
        "document": {"title": "Acme 10-K, fiscal 2025", "parts": [{"part_id": "10K_1A", "heading": "Item 1A"}]},
        "question": {"text": "What does Acme's 10-K say about tariffs?", "author": {"kind": "model", "id": "m"}},
        "label": {"answerable": False}, "provenance": {
            "note": {"text": "Constructed. The anchors appear nowhere."},
            "jury": {"verdicts": [{"rationale": "The section never mentions tariffs at all."}]},
            "construction": {"anchors": [{"term": "tariffs"}]}}}
TEXTS = {"10K_1A": "We face competition. Tariffs may rise."}


def test_blind_view_carries_only_the_allowed_fields():
    v = audit.blind_view(1, 50, ITEM, TEXTS)
    assert set(v) == {"position", "total", "title", "question", "parts"}
    audit.assert_blind(v, ITEM)   # the anchor 'tariffs' is in the question by design, and that's allowed


@pytest.mark.parametrize("leak", [
    lambda v: v.update(label="not answerable"),
    lambda v: v.update(id="pb-fin-1043"),
    lambda v: v.update(question=v["question"] + " (pb-fin-1043)"),
    lambda v: v.update(title=v["title"] + " · pair pb-fin-1044"),
    lambda v: v["parts"][0].update(text=v["parts"][0]["text"] + " The section never mentions tariffs at all."),
    lambda v: v["parts"][0].update(note="x"),
])
def test_any_leak_is_caught(leak):
    v = audit.blind_view(1, 50, ITEM, TEXTS)
    leak(v)
    with pytest.raises(AssertionError):
        audit.assert_blind(v, ITEM)


def test_guide_excerpt_has_the_definitions_but_never_the_worked_examples():
    from audit_server import guide_excerpt
    g = guide_excerpt()
    assert "What \"answerable\" means" in g and "P1" in g and "P4" in g
    for leak in ("Worked examples", "Netflix", "iPhones", "QA02", "QA50", "Tesla"):
        assert leak not in g


def test_check_label():
    rec = audit.check_label({"state": "answerable", "sentences": [{"part": "10K_1A", "start": 21, "end": 38}],
                             "seconds": 12.34}, TEXTS)
    assert rec["sentences"][0]["text"] == "Tariffs may rise." and rec["seconds"] == 12.3
    for bad in ({"state": "maybe"}, {"state": "answerable", "sentences": []},
                {"state": "answerable", "sentences": [{"part": "10K_1A", "start": 0, "end": 999}]},
                {"state": "answerable", "sentences": [{"part": "10K_7", "start": 0, "end": 5}]}):
        with pytest.raises(ValueError):
            audit.check_label(bad, TEXTS)


def test_agreement_counts_implausible_as_disagreement_and_has_an_interval():
    items = {"a": {"label": {"answerable": True, "evidence": [{"part_id": "p", "char_start": 0, "char_end": 10}]}},
             "b": {"label": {"answerable": False, "evidence": []}},
             "c": {"label": {"answerable": False, "evidence": []}}}
    labels = {"a": {"state": "answerable", "sentences": [{"part_id": "p", "char_start": 5, "char_end": 20}],
                    "seconds": 30.0},
              "b": {"state": "not_answerable", "sentences": [], "seconds": None},
              "c": {"state": "implausible", "sentences": [], "seconds": 10.0}}
    r = audit.agreement(labels, items)
    assert (r["agree"], r["n"], r["evidence_overlap"], r["flagged"]) == (2, 3, (1, 1), 1)
    assert r["ci"][0] < r["rate"] < r["ci"][1]


corpus_ready = (ROOT / "data" / "finance").exists() and (ROOT / "data" / "medicare").exists()


@pytest.mark.skipif(not corpus_ready, reason="data/ not present")
def test_live_server_never_sends_an_item_id_or_a_label(tmp_path):
    from audit_server import Audit, handler
    a = Audit(None, rehearsal=True)
    a.out = tmp_path / "labels.json"
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler(a))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    all_ids = set(a.items) | {json.loads(l)["id"] for d in ("finance", "medicare")
                              for l in (ROOT / "dataset" / f"{d}.jsonl").read_text(encoding="utf-8").splitlines()}
    try:
        payloads = [urllib.request.urlopen(f"{base}/api/state").read().decode()]
        for p in range(1, a.state()["total"] + 1):
            payloads.append(urllib.request.urlopen(f"{base}/api/item/{p}").read().decode())
        page = urllib.request.urlopen(f"{base}/").read().decode()
        assert not any(i in page for i in all_ids)           # the static page carries no data at all
        assert "function search" in urllib.request.urlopen(f"{base}/search.js").read().decode()
        for body in payloads:                                 # the JSON the server sends: no id, no label field
            assert not any(i in body for i in all_ids)
            keys = set()
            def walk(x):
                if isinstance(x, dict):
                    keys.update(x)
                    for v in x.values():
                        walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
            walk(json.loads(body))
            assert not keys & audit.FORBIDDEN_KEYS, keys & audit.FORBIDDEN_KEYS
        sents = json.loads(payloads[1])["parts"][0]["sentences"]
        part = json.loads(payloads[1])["parts"][0]["part"]
        req = urllib.request.Request(f"{base}/api/label/1", method="POST", data=json.dumps(
            {"state": "answerable", "sentences": [{"part": part, "start": sents[0][0], "end": sents[0][1]}],
             "seconds": 5}).encode(), headers={"Content-Type": "application/json"})
        assert json.loads(urllib.request.urlopen(req).read())["saved"] == 1
        saved = json.loads(a.out.read_text(encoding="utf-8"))["1"]
        assert saved["item_id"] == a.ids[0] and saved["state"] == "answerable"
        assert json.loads(urllib.request.urlopen(f"{base}/api/state").read())["done"] == [1]
        assert a.ids[0] not in urllib.request.urlopen(f"{base}/api/state").read().decode()   # never served back
    finally:
        srv.shutdown()
