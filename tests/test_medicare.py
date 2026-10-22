"""Chapter extraction and the revision diff (PB-DEC 033), on synthetic pages shaped like the real PDFs.

The failure this build is about, here: a body that starts in the table of contents, or a paragraph called removed
when it was only reworded or moved.
"""
import pytest

from pub_benchmark.medicare.diff import removed
from pub_benchmark.medicare.extract import extract, sections_of, units

TOC = """Medicare Benefit Policy Manual
Chapter 10 - Ambulance Services

Table of Contents
(Rev. 13459, Issued: 11-26-25)

Transmittals for Chapter 10
10 - Ambulance Service
10.1 - Vehicle and Crew Requirement
20 - Coverage Guidelines
"""
# The trap from the real chapter 10: the contents' last entry is followed, three lines on, by the first section's
# revision line. A three-line lookahead that ignores headings in between starts the body in the contents.
BODY = """10 - Ambulance Service
(Rev. 1, 10-01-03)

Ambulance services are separately payable only under Part B. There are certain
circumstances in which the service is covered under Part A.

10.1 - Vehicle and Crew
Requirement
(Rev. 103; Issued: 02-20-09; Effective Date: 01-05-09)

A vehicle must be specially designed and equipped for transporting the sick or injured.
"""
TAIL = """20 - Coverage Guidelines
(Rev. 1, 10-01-03)

The contractor reviews claims for bed-confinement.

Transmittals Issued for this Chapter
Rev # Issue Date Subject
R13459BP 11/26/2025 Ambulance update
"""


def test_ok_chapter():
    x = extract([TOC, BODY, TAIL], min_body=100)
    assert (x.outcome, x.chapter, x.chapter_title, x.revision, x.issued) == \
        ("ok", "10", "Ambulance Services", 13459, "2025-11-26")
    assert x.body.startswith("10 - Ambulance Service\n(Rev. 1")
    assert x.body.rstrip().endswith("bed-confinement.")
    assert "Transmittals Issued" not in x.body and "Table of Contents" not in x.body
    assert [s[0] for s in x.sections] == ["10", "10.1", "20"]
    assert x.body[x.sections[1][2]:].startswith("10.1 - Vehicle and Crew")


@pytest.mark.parametrize("line,rev,issued", [
    ("(Rev. 12421; Issued; 12-21-23)\n(Rev. 12425; Issued; 12-21-23)", 12425, "2023-12-21"),
    ("(Rev. 198, 11- 06-14)", 198, "2014-11-06"),
])
def test_contents_revision_variants(line, rev, issued):
    x = extract([TOC.replace("(Rev. 13459, Issued: 11-26-25)", line), BODY, TAIL], min_body=100)
    assert (x.outcome, x.revision, x.issued) == ("ok", rev, issued)


def test_wrapped_title_is_joined():
    toc = TOC.replace("Chapter 10 - Ambulance Services\n", "Chapter 10 - Ambulance Services Covered Under\nPart B\n")
    assert extract([toc, BODY, TAIL], min_body=100).chapter_title == "Ambulance Services Covered Under Part B"


def test_missing_contents_revision_falls_back_to_the_highest_section_revision():
    x = extract([TOC.replace("(Rev. 13459, Issued: 11-26-25)\n", ""), BODY, TAIL], min_body=100)
    assert (x.outcome, x.revision, x.issued) == ("partial", 103, "2009-02-20")
    assert "highest section revision" in x.reasons[0]


def test_empty_pdf_fails_with_its_reason():
    assert extract([]).reasons == ["the PDF has no pages"]


def test_not_a_chapter_fails():
    x = extract(["CMS\nPage Not Found\nSorry, we can't find this page on CMS.gov."])
    assert x.outcome == "failed" and "not a chapter" in x.reasons[0]


def test_no_transmittal_table_is_partial():
    x = extract([TOC, BODY, TAIL.split("Transmittals")[0]], min_body=100)
    assert x.outcome == "partial" and "no transmittal table" in x.reasons[0]


def test_short_body_fails():
    x = extract([TOC, "10 - A\n(Rev. 1, 10-01-03)\nShort.\n"])
    assert x.outcome == "failed" and "only" in x.reasons[0]


def test_running_headers_and_page_numbers_are_removed_and_counted():
    pages = [TOC] + [f"Medicare Benefit Policy Manual Chapter 10\n{p}\n{i}\n" for i, p in
                     enumerate([BODY, "More text about crews that continues the section.\n", TAIL], 2)]
    x = extract(pages, min_body=100)
    assert x.outcome == "ok" and x.furniture_removed >= 3
    assert "Medicare Benefit Policy Manual Chapter 10" not in x.body
    assert [s[0] for s in x.sections] == ["10", "10.1", "20"]


def test_units_split_headings_revisions_and_paragraphs():
    x = extract([TOC, BODY, TAIL], min_body=100)
    us = units(x.body, sections_of(x.body))
    kinds = [u.kind for u in us]
    assert kinds[:3] == ["heading", "revision", "paragraph"]
    para = next(u for u in us if u.kind == "paragraph" and "specially designed" in x.body[u.start:u.end])
    assert para.section == "10.1 - Vehicle and Crew"
    assert sections_of(x.body) == x.sections


OLD = """10 - Rules
(Rev. 1, 10-01-03)

Air ambulance transports canceled because of weather are not covered after the aircraft has departed.

Payment for ground transport is based on the level of service furnished, not the vehicle used.

Ambulance suppliers must keep trip records for seven years in the supplier's files.
"""


def diff(old, new):
    return [old[u.start:u.end] for u in removed(old, units(old, sections_of(old)), new, units(new, sections_of(new)))]


def test_unchanged_and_moved_paragraphs_are_kept():
    new = OLD.replace("Payment for ground", "XX").replace("XX", "Payment for ground")   # identical
    assert diff(OLD, new) == []
    paras = OLD.split("\n\n")
    moved = "\n\n".join([paras[0], paras[3], paras[2], paras[1]])
    assert diff(OLD, moved) == []


def test_reworded_paragraph_is_kept():
    new = OLD.replace("Payment for ground transport is based on the level of service furnished, not the vehicle used.",
                      "For ground transport, payment is based on the level of service actually furnished rather than on "
                      "the vehicle used.")
    assert diff(OLD, new) == []


def test_removed_paragraph_is_found():
    new = OLD.replace("Air ambulance transports canceled because of weather are not covered after the aircraft has "
                      "departed.\n\n", "")
    assert diff(OLD, new) == ["Air ambulance transports canceled because of weather are not covered after the "
                              "aircraft has departed."]
