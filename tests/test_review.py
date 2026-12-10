"""The second look at the audit's disagreements (PB-DEC 050). It opens only after the blind audit is complete, shows
both sides, and records that the decision was made after seeing the key."""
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

ITEM = {"id": "pb-fin-1043", "pair": None,
        "document": {"title": "Acme 10-K, fiscal 2025", "parts": [{"part_id": "10K_1A", "heading": "Item 1A"}]},
        "question": {"text": "What does Acme's 10-K say about tariffs on steel?"},
        "label": {"answerable": False, "evidence": [], "gold_answers": [], "unanswerable_kind": "removed"},
        "provenance": {"label_method": "construction",
                       "note": {"text": "Constructed.", "author": "construction", "model_written": False,
                                "model_id": None},
                       "jury": {"verdicts": [{"model_id": "m1", "state": "not_answerable", "rationale": "No steel."}]},
                       "construction": {"anchors": [{"term": "steel tariffs"}],
                                        "source_unit": {"doc_id": "sec:old", "span": {"text": "Steel tariffs rose."}}}}}
TEXTS = {"10K_1A": "We face competition. Tariffs may rise."}
REC = {"item_id": "pb-fin-1043", "position": 7, "state": "answerable", "note": "",
       "sentences": [{"part_id": "10K_1A", "char_start": 21, "char_end": 38, "text": "Tariffs may rise."}]}


def test_disagreements_follow_the_agreement_rule():
    items = {"a": {"label": {"answerable": True}}, "b": {"label": {"answerable": False}},
             "c": {"label": {"answerable": False}}, "d": {"label": {"answerable": True}}}
    labels = {"10": {"item_id": "a", "state": "answerable"},          # agrees
              "2": {"item_id": "b", "state": "answerable"},           # disagrees
              "9": {"item_id": "c", "state": "implausible"},          # implausible counts as disagreement
              "11": {"item_id": "d", "state": "not_answerable"}}      # disagrees
    assert audit.disagreements(labels, items) == ["2", "9", "11"]     # numeric order, not string order


def test_review_view_shows_both_sides():
    v = audit.review_view(1, 16, ITEM, REC, TEXTS)
    assert v["audit"] == {"state": "answerable", "note": "", "spans": [{"part": "10K_1A", "start": 21, "end": 38}]}
    k = v["key"]
    assert k["state"] == "not_answerable" and k["method"] == "construction"
    assert k["removed"] == {"from": "sec:old", "text": "Steel tariffs rose.", "anchors": ["steel tariffs"]}
    assert k["jury"] == [{"model_id": "m1", "state": "not_answerable", "rationale": "No steel."}]
    assert v["position"] == 7 and v["parts"][0]["sentences"] == [(0, 20), (21, 38)]


def test_a_review_decision_is_marked_as_made_after_seeing_the_key():
    assert audit.check_review({"decision": "disagree", "note": " x ", "seconds": 3.04}) == \
        {"decision": "disagree", "note": "x", "saw_key": True, "seconds": 3.0}
    with pytest.raises(ValueError, match="decision must be one of"):
        audit.check_review({"decision": "answerable"})


def test_the_review_refuses_to_open_before_the_audit_is_complete(tmp_path):
    from review_server import Review
    (tmp_path / "audit" / "v1.0").mkdir(parents=True)
    (tmp_path / "audit" / "v1.0" / "labels.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="isn't complete"):
        Review("v1.0", root=tmp_path)


corpus_ready = (ROOT / "data" / "finance").exists() and (ROOT / "data" / "medicare").exists()
audited = (ROOT / "audit" / "v1.0" / "complete.json").exists()


@pytest.mark.skipif(not (corpus_ready and audited), reason="data/ or the completed v1.0 audit not present")
def test_live_review_serves_each_disagreement_and_saves_a_decision(tmp_path):
    from review_server import Review, handler
    r = Review("v1.0")
    r.out = tmp_path / "review.json"
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler(r))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        state = json.loads(urllib.request.urlopen(f"{base}/api/state").read())
        assert state["total"] == len(r.positions) > 0 and state["done"] == []
        for n in range(1, state["total"] + 1):
            v = json.loads(urllib.request.urlopen(f"{base}/api/item/{n}").read())
            assert v["audit"]["state"] != v["key"]["state"]
        assert "function search" in urllib.request.urlopen(f"{base}/search.js").read().decode()
        req = urllib.request.Request(f"{base}/api/review/1", method="POST", data=json.dumps(
            {"decision": "unsure", "seconds": 4}).encode(), headers={"Content-Type": "application/json"})
        assert json.loads(urllib.request.urlopen(req).read())["saved"] == 1
        saved = json.loads(r.out.read_text(encoding="utf-8"))[r.positions[0]]
        assert saved["decision"] == "unsure" and saved["saw_key"] is True
        assert saved["item_id"] == r.labels[r.positions[0]]["item_id"]
    finally:
        srv.shutdown()
