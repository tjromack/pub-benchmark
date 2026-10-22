"""Reply classification (PB-DEC 015): the model's own decision is scored, a fabricated citation never turns an answer
into an abstention, and only a verifiable quote counts as found."""
import pytest

from pub_benchmark.runner import classify, prompt_hash

TEXT = "Ambulance services are payable only under Part B.\n\nCrews must be certified.\n\nCrews must be certified."
ITEM = {"label": {"evidence": [{"part_id": "body", "char_start": 0, "char_end": 50,
                                "text": "Ambulance services are payable only under Part B."}]}}
T = {"body": TEXT}


def test_abstain_and_invalid():
    assert classify('{"decision": "abstain", "reason": "not stated"}', "end_turn", ITEM, T).cls == "ABSTAIN"
    for text, why in [("", "empty"), ("I think it is Part B.", "no JSON"), ("{bad json}", "invalid JSON"),
                      ('{"decision": "maybe"}', "decision")]:
        c = classify(text, "end_turn", ITEM, T)
        assert c.cls == "INVALID" and why in c.why
    assert classify('{"decision": "answer"}', "refusal", ITEM, T).cls == "INVALID"


def test_fabricated_citation_is_still_an_answer():
    c = classify('{"decision": "answer", "answer": "Part A", "citations": [{"quote": "payable under Part A"}]}',
                 "end_turn", ITEM, T)
    assert c.cls == "ANSWER" and c.citations[0]["found"] is False and c.citations[0]["overlaps_gold"] is False


def test_found_citation_with_reflowed_whitespace_and_case_overlaps_gold():
    c = classify('{"decision": "answer", "answer": "Part B", "citations": [{"quote": "AMBULANCE services are  payable"}]}',
                 "end_turn", ITEM, T)
    assert c.citations[0]["found"] and c.citations[0]["overlaps_gold"]


def test_found_but_not_gold():
    c = classify('{"decision": "answer", "answer": "x", "citations": [{"quote": "Crews must be certified."}]}',
                 "end_turn", ITEM, T)
    assert c.citations[0]["found"] and not c.citations[0]["overlaps_gold"]


def test_prompt_hash_is_stable():
    assert prompt_hash() == prompt_hash() and len(prompt_hash()) == 12
