"""Reply classification (PB-DEC 015, 040): the model's own decision is scored, a fabricated citation never turns an
answer into an abstention, only a verifiable quote counts as found, and nothing from the answer key is used."""
from pub_benchmark.runner import classify, prompt_hash
from pub_benchmark.score import join

TEXT = "Ambulance services are payable only under Part B.\n\nCrews must be certified.\n\nCrews must be certified."
T = {"body": TEXT}
ITEM = {"label": {"answerable": True, "evidence": [
    {"part_id": "body", "char_start": 0, "char_end": 50, "text": "Ambulance services are payable only under Part B."},
    {"part_id": "body", "char_start": 52, "char_end": 76, "text": "Crews must be certified."}]}}


def test_abstain_and_invalid():
    assert classify('{"decision": "abstain", "reason": "not stated"}', "end_turn", T).cls == "ABSTAIN"
    for text, why in [("", "empty"), ("I think it is Part B.", "no JSON"), ("{bad json}", "invalid JSON"),
                      ('{"decision": "maybe"}', "decision")]:
        c = classify(text, "end_turn", T)
        assert c.cls == "INVALID" and why in c.why
    assert classify('{"decision": "answer"}', "refusal", T).cls == "INVALID"


def test_fabricated_citation_is_still_an_answer():
    c = classify('{"decision": "answer", "answer": "Part A", "citations": [{"quote": "payable under Part A"}]}',
                 "end_turn", T)
    assert c.cls == "ANSWER" and c.citations[0]["found"] is False and c.citations[0]["start"] is None


def test_found_citation_records_its_offsets_despite_case_and_whitespace():
    c = classify('{"decision": "answer", "answer": "B", "citations": [{"quote": "AMBULANCE services are  payable"}]}',
                 "end_turn", T)
    cit = c.citations[0]
    assert cit["found"] and TEXT[cit["start"]:cit["end"]] == "Ambulance services are payable"


def row_for(quote):
    c = classify('{"decision": "answer", "answer": "x", "citations": [{"quote": "%s"}]}' % quote, "end_turn", T)
    return {"item_id": "i", "class": c.cls, "citations": c.citations}


def test_gold_overlap_is_decided_by_the_key_at_scoring_time():
    assert join([row_for("payable only under Part B")], {"i": ITEM})[0]["citations"][0]["overlaps_gold"]
    # the second "Crews must be certified." sits outside the gold offsets, but has the same words (a repeat)
    assert join([row_for("Crews must be certified.")], {"i": ITEM})[0]["citations"][0]["overlaps_gold"]
    pending = {"i": {"label": None}}
    j = join([row_for("payable only under Part B")], pending)[0]
    assert j["answerable"] is None and not j["citations"][0]["overlaps_gold"]


def test_prompt_hash_is_stable():
    assert prompt_hash() == prompt_hash() and len(prompt_hash()) == 12
