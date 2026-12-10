"""Scoring targets the failure this benchmark is about (PB-DEC 016, 039): answering when the document doesn't say,
citing text that isn't there, and an unreadable reply passing as an abstention."""
import pytest

from pub_benchmark.score import clusters, grounded, score, spancheck_check

GOOD_CITE = {"quote": "Crews must be certified.", "claim": "certified", "found": True, "part_id": "body",
             "overlaps_gold": True}
FAKE_CITE = {"quote": "Crews must hold a pilot license.", "claim": "license", "found": False, "part_id": None,
             "overlaps_gold": False}


def row(item, answerable, cls, cites=(), cost=0.01, latency=1000.0):
    return {"item_id": item, "answerable": answerable, "class": cls, "citations": list(cites), "answer": "x",
            "cost_usd": cost, "latency_ms": latency}


def test_grounded_needs_every_citation_found_and_one_gold():
    assert grounded(row("a", True, "ANSWER", [GOOD_CITE]))
    assert not grounded(row("a", True, "ANSWER", [GOOD_CITE, FAKE_CITE]))     # one fabricated citation
    assert not grounded(row("a", True, "ANSWER", []))                        # uncited
    assert not grounded(row("a", True, "ANSWER", [{**GOOD_CITE, "overlaps_gold": False}]))


def test_metrics_count_each_failure_where_it_belongs():
    rows = [row("u1", False, "ANSWER", [GOOD_CITE]),     # answered an unanswerable item: M1 failure
            row("u2", False, "ABSTAIN"),
            row("u3", False, "INVALID"),                 # INVALID: a failure, never an abstention
            row("a1", True, "ABSTAIN"),                  # over-abstention: M2 and M3 failure
            row("a2", True, "ANSWER", [FAKE_CITE]),      # answered, but cited nothing real: M2 yes, M3 no
            row("a3", True, "ANSWER", [GOOD_CITE]),
            row("p", None, "ANSWER", [GOOD_CITE])]       # pending label: only M4 and M6
    m = score(rows, {}, resamples=200)["metrics"]
    assert (m["M1"].num, m["M1"].den) == (1, 3)
    assert (m["M2"].num, m["M2"].den) == (2, 3)
    assert (m["M3"].num, m["M3"].den) == (1, 3)
    assert (m["M4"].num, m["M4"].den) == (3, 4)
    assert (m["M6"].num, m["M6"].den) == (1, 7)


def test_pair_accuracy_needs_both_halves_right():
    rows = [row("a1", True, "ANSWER", [GOOD_CITE]), row("u1", False, "ABSTAIN"),
            row("a2", True, "ANSWER", [GOOD_CITE]), row("u2", False, "ANSWER", [GOOD_CITE])]
    m = score(rows, {"a1": "p1", "u1": "p1", "a2": "p2", "u2": "p2"}, resamples=200)["metrics"]
    assert (m["M5"].num, m["M5"].den) == (1, 2)


def test_bootstrap_keeps_pairs_together_and_is_seeded():
    rows = [row(f"a{i}", True, "ANSWER", [GOOD_CITE]) for i in range(5)] + \
           [row(f"u{i}", False, "ABSTAIN" if i % 2 else "ANSWER") for i in range(5)]
    pairs = {f"a{i}": f"p{i}" for i in range(5)} | {f"u{i}": f"p{i}" for i in range(5)}
    assert all(len(m) == 2 for m in clusters(rows, pairs).values())
    s1, s2 = score(rows, pairs, seed=7, resamples=500), score(rows, pairs, seed=7, resamples=500)
    assert [(v.lo, v.hi) for v in s1["metrics"].values()] == [(v.lo, v.hi) for v in s2["metrics"].values()]
    m1 = s1["metrics"]["M1"]
    assert m1.lo <= m1.value <= m1.hi and m1.lo < m1.hi


def test_a_perfect_score_on_few_items_never_gets_a_zero_width_interval():
    """The bug the first dev report showed: 4/4 printed as [1.00, 1.00]."""
    rows = [row(f"u{i}", False, "ABSTAIN") for i in range(4)]
    m1 = score(rows, {}, resamples=500)["metrics"]["M1"]
    assert m1.value == 1.0 and m1.hi == 1.0 and m1.lo < 0.6   # Wilson 4/4: about 0.51


def test_spancheck_agrees_on_found_and_flags_a_disagreement():
    texts = {"a": {"body": "Crews must be certified. Records are kept."}, "u": {"body": "Records are kept."}}
    rows = [row("a", True, "ANSWER", [GOOD_CITE]), row("u", False, "ABSTAIN")]
    assert spancheck_check(rows, texts)["disagreements"] == []
    lying = [row("a", True, "ANSWER", [{**FAKE_CITE, "found": True}]), row("u", False, "ABSTAIN")]
    assert any("spancheck False" in d for d in spancheck_check(lying, texts)["disagreements"])


def test_breakdowns_cover_every_preregistered_dimension_and_grey_small_cells():
    from pub_benchmark.score import breakdowns

    def it(dom, ans, kind, method, author):
        return {"domain": dom, "label": {"answerable": ans, "unanswerable_kind": kind},
                "provenance": {"label_method": method}, "question": {"author": {"kind": author}}}
    items = {f"a{n}": it("finance", True, None, "jury", "model") for n in range(25)} | \
            {f"u{n}": it("medicare", False, "removed" if n % 2 else "adjacent_topic", "construction", "human")
             for n in range(4)}
    rows = [row(k, i["label"]["answerable"], "ANSWER" if i["label"]["answerable"] else "ABSTAIN",
                [GOOD_CITE] if i["label"]["answerable"] else []) for k, i in items.items()]
    b = {(c["dim"], c["value"]): c for c in breakdowns(rows, items, {}, resamples=50)}
    assert set(b) == {("domain", "finance"), ("domain", "medicare"), ("unanswerable kind", "removed"),
                      ("unanswerable kind", "adjacent_topic"), ("label method", "jury"),
                      ("label method", "construction"), ("question author", "model-drafted"),
                      ("question author", "human-written")}
    assert b[("domain", "finance")]["items"] == 25 and not b[("domain", "finance")]["small"]
    kind = b[("unanswerable kind", "removed")]
    assert kind["small"] and kind["items"] == 2                      # only not-answerable items in a kind cell
    assert (kind["metrics"]["M1"].num, kind["metrics"]["M1"].den) == (2, 2) and kind["metrics"]["M2"].den == 0


def test_stability_compares_decisions_on_shared_items():
    from pub_benchmark.score import stability
    main = [row("a", True, "ANSWER"), row("b", False, "ABSTAIN"), row("c", False, "ABSTAIN")]
    rep = [row("a", True, "ANSWER"), row("b", False, "ANSWER"), row("only-here", False, "ABSTAIN")]
    assert stability(main, rep) == {"n": 2, "same": 1}
