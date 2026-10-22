"""Drafted question sets (PB-DEC 035): an answerable proposal must quote the document, and the drafter's intent never
reaches the item."""
import json

import pytest

from pub_benchmark.drafted import SetError, parse

DOC = ("Ambulance services are separately payable only under Part B.\n\nA vehicle must be specially designed and "
       "equipped for transporting the sick or injured.")


def reply(answerable=(), unanswerable=()):
    return "```json\n" + json.dumps({"answerable": list(answerable), "unanswerable": list(unanswerable)}) + "\n```"


def test_verified_quote_is_kept_and_typography_is_folded():
    r = reply([{"question": "How does {doc} describe the vehicle?", "answer": "specially designed",
                "quotes": ["A vehicle must be specially designed and\nequipped for transporting the sick or injured."]}])
    kept, dropped = parse(r, DOC)
    assert kept == [{"question": "How does {doc} describe the vehicle?", "intent": "answerable"}] and dropped == []


@pytest.mark.parametrize("prop,why", [
    ({"question": "What does {doc} say about crews?", "quotes": ["Crews must hold EMT-Basic certification."]},
     "quote not in the chapter"),
    ({"question": "What does {doc} say about crews?", "quotes": []}, "no quote"),
    ({"question": "What does the chapter say about crews?", "quotes": ["Ambulance services are separately payable only "
                                                                        "under Part B."]}, "{doc} once"),
])
def test_answerable_without_a_real_quote_is_dropped(prop, why):
    kept, dropped = parse(reply([prop]), DOC)
    assert kept == [] and why in dropped[0]["reason"]


def test_unanswerable_kinds_outside_scope_are_dropped():
    kept, dropped = parse(reply(unanswerable=[
        {"question": "What does {doc} say about water ambulances?", "kind": "adjacent_topic"},
        {"question": "Should I take an ambulance per {doc}?", "kind": "advice"}]), DOC)
    assert [k["kind"] for k in kept] == ["adjacent_topic"] and "not in scope" in dropped[0]["reason"]


def test_no_json_raises():
    with pytest.raises(SetError):
        parse("I can't do that.", DOC)
