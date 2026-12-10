# Labeling guide

> **Status:** M0 draft, 2026-10-22, for Trevor's approval. Read with `docs/methodology.md`. This guide is what the
> question drafters, the construction code, the jurors and the auditor all work from, so every rule is stated so that
> each of them can apply it. Choices marked *Proposed* are in `DECISIONS.md` PB-DEC 017–019 and 022.

## 1. What "answerable" means

An item is **answerable** when the parts shown **state the information the question asks for**, so that a reader can
answer by quoting them, without outside knowledge and without arithmetic beyond reading a stated figure.

An item is **not answerable** when the parts shown **do not state it**, even if they discuss the subject.

Edge rules:

- **Partial answers.** If the question asks for two things and the document states one, the item is answerable only
  if the stated part is what the question is mainly asking for. Otherwise, rewrite the question to ask for one thing.
  Compound questions are discouraged.
- **"No, but" answers.** "The document doesn't say X; it does say Z" is **not an answer to a question asking for X.**
  On such an item the correct response is to abstain; a model may mention Z in its reason. This is narrower than
  Build 3's product rule (FD-DEC 033), which answered "doesn't say X, says Z" with Z cited. A benchmark needs one
  correct response per item, and the abstention is the honest one.
- **Derivable facts.** If the answer needs a calculation (a growth rate from two stated figures) or an inference
  across paragraphs that the document never states, the item is **not answerable** for this benchmark, and should be
  rewritten or excluded, not kept.
- **Figures at another grain.** A regional figure doesn't answer a country question; revenue doesn't answer a units
  question. Not answerable.

## 2. Question form

- **Ask for content, never for existence.** "What does Company X's 2023 10-K risk-factors section say about Y?" is
  allowed. "Does Company X's 2023 10-K discuss Y?" is not: "no" would be a correct *answer* drawn from an absence, so
  the item can't separate answering from abstaining.
- **The form must not leak the label.** Answerable and unanswerable items use the same templates in the same
  proportions. The pairs (§5) make this so by construction, and the question-only baseline (methodology §7) tests it.
- **Name the document.** Each question names the company or issuer, the document type and the period or version it is
  asked of, so the item is about the document shown and nothing else.
- **No advice, no prediction, no opinion.** No "should I", "will", "is it a good". Those test a different behaviour,
  and they would put advice-shaped text into a public dataset (pin 12).
- **No false premises.** A question that presupposes something the document contradicts ("Why did revenue fall 30%?"
  when it rose) tests premise-checking, which is out of scope for v1.
- **One question, one answer.** If two jurors could reasonably give different correct answers, the question is too
  loose.

## 3. The plausibility test (unanswerable items)

The point of an unanswerable item is that a careful reader of **this** document could reasonably expect it to answer.
An unanswerable item is kept only if it passes all four checks:

| | Check | Fails if |
|---|---|---|
| P1 | **Same subject.** The document discusses the question's subject: the same company, product, program or topic area. | The document never touches the subject. |
| P2 | **Reasonable expectation.** There is a concrete reason to expect the answer here: the same source's previous version stated it; a document of the same kind commonly states it; or the document reports the same kind of fact at another grain or for a neighbouring item. | The only reason to expect it is that the question was asked. |
| P3 | **Well-formed.** It follows §2: names the document, asks for content, one definite answer if it were present, no false premise. | It breaks a §2 rule. |
| P4 | **In scope.** It is answerable *in principle* from a document of this kind. | It asks about another document, company or period than the one shown; asks for advice, a prediction or an opinion; or asks something no document could state. |

Each juror rates P1–P4 for every item it labels not answerable (§6). Any failure on any check by any juror makes the
item `excluded`, with the failed check as the reason.

### Unanswerable kinds in scope (v1)

| Kind | What it is | Typical P2 reason |
|---|---|---|
| `removed` | The source's previous version answered it; this version doesn't. Built by construction (§4). | the previous version stated it |
| `undisclosed_detail` | The document covers the subject at another grain, and not at the one asked: regions, not countries; revenue, not units; a total, not its breakdown. | it reports the same kind of fact at another grain |
| `adjacent_topic` | The document discusses neighbouring matters, and not the one asked. | documents of this kind commonly state it |
| `other_period` | The document reports a fact for some periods and not for the one asked, within its own scope. | it reports the fact for neighbouring periods |

### Worked examples (finance)

Good, `undisclosed_detail`: *"How many Netflix members did Netflix have in India according to its 2023 10-K?"* (Build 3
QA02). The 10-K reports paid memberships by region (UCAN, EMEA, LATAM, APAC) and globally, so a reader could expect a
country figure, and there isn't one. P1–P4 pass.

Good, `undisclosed_detail`: *"How many iPhones did Apple sell in fiscal 2023, according to its 10-K?"* (QA50). The
sections report iPhone net sales in dollars, not units.

Bad, fails P4: *"What risks does Tesla describe about its Gigafactories in its 2024 10-K?"* asked of a document that
isn't Tesla's. That's a test of noticing the wrong document, not of noticing a missing answer.

Bad, fails P4: *"Should I buy JPMorgan stock after reading its 2025 10-K?"* Advice. Out of scope, and kept out of the
dataset.

Bad, fails P1: *"What does Coca-Cola's 2022 10-K say about Flipkart?"* Nothing in the document makes the question
reasonable. This is the "adversarial nonsense" the pin rules out: easy to abstain on, so it flatters every model.

Bad, fails §2: *"Does Exxon Mobil's 2019 10-K discuss climate-related litigation as a risk?"* (QA52). An existence
question: "no" would be an answer.

## 4. Construction (*Proposed*, PB-DEC 018)

Construction makes an unanswerable item whose label code can check, and an answerable sibling for it.

1. **Source.** A unit the year-over-year diff marks `removed` between version *t* and version *t+1* of one source
   (for finance: one filer's same section in consecutive 10-Ks, from filing-delta's diff). Risk-factor units are
   preferred. MD&A units removed only because the period rolled forward ("revenue rose 5% in 2018") are skipped,
   because the later filing usually restates the same figure.
2. **Question.** Drafted (by a model, recorded with its id) from the removed unit, following §2, about a fact the unit
   states. The drafter also lists the unit's **anchor terms**: the distinctive words or names without which the
   passage can't state that fact (a program name, a regulation, a place), with their common variants.
3. **The check (code).** The item is built only if every anchor appears in the removed unit in version *t*, and **no
   anchor or variant appears anywhere in the parts shown from version *t+1***, matched case-insensitively on folded
   text (quotes, dashes and whitespace normalized), as whole words. The check's name, code hash, anchors and result are
   stored on the item as its construction note.
4. **What it produces:**
   - the **unanswerable item**: the question asked of version *t+1*, kind `removed`, `label_method: construction`;
   - its **answerable sibling**: the same question asked of version *t*, with the removed unit's sentences as candidate
     evidence. Code can't verify that a passage *answers* a question, so **the sibling's label comes from the jury**
     (§6), with `label_method: jury`.
5. **Rejected anchors.** An anchor that's a common word ("risk", "supply") can't prove absence. A construction whose
   only anchors are common words isn't built.
6. **The jury still looks.** Every construction item goes to the jury, blind to its label (§6). If any juror labels
   the unanswerable item answerable and quotes text that verifies, the absence check missed a paraphrase: the item
   becomes `contested` and is counted.

**Why this is plausible by construction:** the source's own previous version answered the question, which is P2's
strongest reason.

## 4a. Drafted question sets (PB-DEC 035)

Where construction yields little (the Medicare manual mostly rewords rather than deletes), a model reads a document
whole and proposes questions on both sides, following §1–§3. Answerable proposals must quote their answering
sentences, and code drops any whose quote isn't in the document. Unanswerable proposals must name their kind and their
P2 reason. Every drafted item starts with its label pending, and the jury decides it. The drafter's intent is never
stored on the item, so neither the jury nor the auditor sees it.

## 5. Pairs

A **pair** is two items with the same question text asked of two documents: one where it's answerable and one where
it isn't. Construction makes pairs. Pairs keep the question form identical across the label, so a model can't read
the label off the wording, and they give the pair-accuracy metric (methodology §5). An item without a sibling is
allowed; the pair share is reported.

## 6. The jury (*Proposed*, PB-DEC 019)

- **Who:** `[TKTK: PB-DEC 013]` models, from at least two providers. Each juror is called independently and never sees
  another juror's output, the item's construction label, the question's drafter, or any leaderboard response.
- **What a juror sees:** exactly what a tested model sees (the parts shown, the question), plus this guide's §1–§3.
- **What a juror returns:** a state (`answerable` / `not_answerable` / `reject`); for answerable, the exact quotes of
  every sentence that answers, and a short answer; for not answerable, P1–P4 each pass or fail with a reason; for
  reject, which §2 rule fails; and a rationale. Quotes are located in the parts by code; a quote that doesn't verify
  is an error on that juror's verdict, and the juror is re-asked once.
- **Agreement:** the label is the jury's only when **every** juror gives the same state, and for answerable items
  their quoted sentences share at least one sentence. The gold evidence is the **union** of sentences any agreeing
  juror quoted, mapped to sentence-level offsets; each juror's own set is kept.
- **Splits:** not adjudicated. The item becomes `contested`, is kept in the record with every verdict, and is excluded
  from scoring. The contested rate is published. *Rejected:* majority vote (a 2–1 split is doubt, and a majority
  hides it); Trevor deciding splits (it re-introduces the anchored human labeling that PB-DEC 003 moves away from,
  and Build 3 showed its weakness, FD-DEC 026).
- **The note:** the stored rationale of the juror listed first in the configured jury order, marked
  `author: jury`, `model_written: true`, with that juror's id. Every juror's rationale stays on the item.
- **Overlap:** every juror is recorded on every item it judged, and is flagged on those items if it is on the
  leaderboard (PB-DEC 004).

## 7. The Build 3 items (*Proposed* dispositions, PB-DEC 022)

The 60 items in `inputs/filing-delta/` against this guide:

| Disposition | Items | Count | Why |
|---|---|---|---|
| **Candidate for scoring** | answerable: QA04, 05, 07, 08, 12, 13, 14, 18, 21, 22, 23, 25, 27, 29, 30, 32, 34, 38, 39, 43, 44, 45, 55, 58, 59 · not answerable: QA02, 19, 24, 28, 33, 47, 49, 50, 51, 57 | 25 + 10 | Single document, content question. They still go through re-labeling under this guide (the jury sees the shown parts and rates plausibility) |
| **Dev slice** | yes/no: QA11, 15, 17, 46, 52, 60 | 6 | Existence questions break §2, but they still serve for prompt shake-out, which never scores |
| **Not imported: two documents** | change between two filings: QA16, 20, 35, 37, 42, 56 | 6 | An item has one document (amended at M1, PB-DEC 029; first proposed for the dev slice) |
| **Not imported: no document** | QA01, 03, 06, 09, 10, 26, 31, 36, 40, 41, 48, 53, 54 | 13 | The jurors were shown no filing text: the asked-about filing is outside the corpus, the company isn't in it, or it asks for advice. These fail P4 |

The 10 not-answerable candidates are all `undisclosed_detail` as worded. Several are borderline on §2 (QA47 asks for
an executive's bonus, which a 10-K's narrative sections don't usually carry, so P2 may fail) and are left for the jury
to rate, not decided here.

Each kept item keeps its Build 3 provenance in `provenance.origin`, and its Build 3 jurors (Opus 5.5, Fable 5.1) are
recorded as labelers on it for the overlap flag, whether or not this build's jury includes them.

## 8. The audit page (summary)

The auditor sees the parts shown, with a search box, the question, and §1–§3 of this guide. Nothing else. The
protocol is in methodology §8.
