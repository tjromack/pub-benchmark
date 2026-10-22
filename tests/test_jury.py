"""The jury's offline logic (labeling guide §6, PB-DEC 019): quotes must really be in the document, gold evidence is
whole sentences, and the decision rules never resolve a disagreement."""
import pytest

from pub_benchmark.jury import Located, decide, locate, locate_all, parse, sentence, verdict_record

TEXT = ("Ambulance services are payable only under Part B. Air ambulance is covered when ground transport\n"
        "would endanger the beneficiary. Crews must be certified.\n\nRecords are kept for seven years.")


def test_locate_exact_and_reflowed_but_never_fuzzy():
    assert locate("Crews must be certified.", TEXT) is not None
    s, e = locate("ground transport would endanger the beneficiary.", TEXT)   # juror joined the line break
    assert TEXT[s:e] == "ground transport\nwould endanger the beneficiary."
    assert locate("Crews must be licensed.", TEXT) is None
    assert locate("crews must be certified.", TEXT) is None   # case matters: a quote is the document's words


def test_sentence_widens_to_whole_sentences_and_stops_at_blank_lines():
    s, e = locate("ground transport", TEXT)
    s, e = sentence(TEXT, s, e)
    assert TEXT[s:e] == "Air ambulance is covered when ground transport\nwould endanger the beneficiary."
    s, e = sentence(TEXT, *locate("seven years", TEXT))
    assert TEXT[s:e] == "Records are kept for seven years."


def test_parse_requires_a_known_state():
    assert parse('```json\n{"state": "answerable", "quotes": ["x", ""]}\n```')["quotes"] == ["x"]
    with pytest.raises(ValueError):
        parse('{"state": "maybe"}')


def ans(model, quote):
    loc = locate_all([quote], {"body": TEXT})
    v = {"state": "answerable", "quotes": [quote], "answer": "a", "rationale": "r"}
    return verdict_record(model, v, loc), v, loc


def na(model, fail=None, kind="adjacent_topic"):
    p = {k: {"pass": k != fail, "reason": ""} for k in ("P1", "P2", "P3", "P4")}
    v = {"state": "not_answerable", "quotes": [], "kind": kind, "plausibility": p, "rationale": "r"}
    return verdict_record(model, v, Located([], [], [])), v, Located([], [], [])


def rej(model):
    v = {"state": "reject", "quotes": [], "reject_rule": "yes/no", "rationale": "r"}
    return verdict_record(model, v, Located([], [], [])), v, Located([], [], [])


def test_agreeing_answers_union_their_sentences():
    d = decide([ans("a", "Crews must be certified."), ans("b", "Air ambulance is covered")], construction=False)
    assert d["outcome"] == "contested"   # disjoint sentences: no shared sentence
    d = decide([ans("a", "Air ambulance is covered"), ans("b", "would endanger the beneficiary.")], construction=False)
    assert d["outcome"] == "answerable" and len(d["evidence"]) == 1


@pytest.mark.parametrize("verdicts,construction,outcome,why", [
    ([na("a"), na("b")], False, "not_answerable", None),
    ([na("a"), na("b", fail="P2")], False, "excluded", "b P2"),
    ([na("a"), rej("b")], False, "excluded", "rejected"),
    ([na("a"), ans("b", "Crews must be certified.")], False, "contested", "split"),
    ([na("a"), na("b")], True, "not_answerable", None),
    ([na("a"), ans("b", "Crews must be certified.")], True, "contested", "absence check missed"),
    ([ans("a", "Crews must be certified."), ans("b", "Crews must be certified.")], True, "contested", "missed"),
])
def test_decision_rules(verdicts, construction, outcome, why):
    d = decide(verdicts, construction)
    assert d["outcome"] == outcome
    if why:
        assert why in d["reason"]


def test_construction_kind_is_always_removed():
    assert decide([na("a", kind="adjacent_topic"), na("b")], construction=True)["kind"] == "removed"
