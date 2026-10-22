"""The construction check must refuse anything that isn't a real absence (PB-DEC 018).

The failure this build is about: a passage the diff calls "removed" that is really still there, reworded or moved.
Each test here is one way that happens.
"""
from pub_benchmark.construct.absence import Anchor, check, code_sha

SOURCE = ("Our operations in Venezuela are subject to currency controls, and the U.K.'s exit from the European "
          "Union (Brexit) may disrupt our supply chain.")


def parts(text):
    return {"10K_1A": text}


def test_true_absence_passes():
    r = check([Anchor("Venezuela")], SOURCE, parts("We face intense competition. Tariffs may raise costs."))
    assert r.ok and r.present_in_source and r.absent_from_parts


def test_reworded_passage_still_carrying_the_anchor_fails():
    later = "Currency restrictions in Venezuela continue to limit how much cash we can bring home."
    r = check([Anchor("Venezuela")], SOURCE, parts(later))
    assert not r.ok and r.found_in_parts == ["'Venezuela' in 10K_1A"]


def test_moved_passage_fails():
    later = "We face intense competition.\n\n" + SOURCE
    assert not check([Anchor("Venezuela"), Anchor("Brexit")], SOURCE, parts(later)).ok


def test_paraphrase_caught_by_a_variant():
    later = "The United Kingdom's withdrawal from the European Union may disrupt our supply chain."
    a = Anchor("Brexit", ("withdrawal from the European Union", "exit from the European Union"))
    assert not check([a], SOURCE, parts(later)).ok


def test_any_one_anchor_present_fails():
    later = "Our operations in Venezuela are small."
    assert not check([Anchor("Brexit"), Anchor("Venezuela")], SOURCE, parts(later)).ok


def found_later(anchor, source, later):
    """The check fails *because the later filing has the anchor*, with the anchor present in the source.
    Asserting only `not ok` would pass for the wrong reason (a mutation test caught exactly that)."""
    r = check([anchor], source, parts(later))
    return r.present_in_source and r.found_in_parts != []


def test_case_typography_and_line_breaks_are_folded():
    assert found_later(Anchor("venezuela"), SOURCE, "VENEZUELA remains a risk.")
    assert found_later(Anchor("U.K.'s exit"), SOURCE, "the U.K.’s exit could hurt")
    assert found_later(Anchor("European Union"), SOURCE, "the European\nUnion")
    assert found_later(Anchor("cross-border"), "cross-border flows", "cross–border flows")


def test_plural_and_possessive_endings_match():
    assert found_later(Anchor("tariff"), "a tariff on steel", "new tariffs on steel")
    assert found_later(Anchor("Venezuela"), SOURCE, "Venezuela's controls")


def test_whole_words_only():
    # an anchor must not match inside a longer word, at either end
    assert check([Anchor("EU")], "EU rules", parts("Europe is a large market.")).ok
    assert check([Anchor("art")], "art sales", parts("this article")).ok
    assert check([Anchor("union")], "union rules", parts("a reunion of suppliers")).ok
    assert check([Anchor("rail")], "rail freight", parts("guardrails were added")).ok


def test_anchor_missing_from_the_source_fails():
    r = check([Anchor("Argentina")], SOURCE, parts("nothing relevant"))
    assert not r.ok and r.missing_from_source == ["Argentina"]


def test_variant_alone_does_not_satisfy_presence():
    # presence needs the term itself; a variant in the passage doesn't prove the term's fact was stated
    r = check([Anchor("Caracas", ("Venezuela",))], SOURCE, parts("nothing relevant"))
    assert not r.present_in_source


def test_no_anchors_or_no_parts_is_never_ok():
    assert not check([], SOURCE, parts("x")).ok
    assert not check([Anchor("Venezuela")], SOURCE, {}).ok


def test_code_sha_is_stable():
    assert code_sha() == code_sha() and len(code_sha()) == 12
