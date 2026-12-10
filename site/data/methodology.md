# Methodology

> **Status:** the version results v1 are read against, 2026-12-09. Drafted at M0 (2026-10-22) before any item,
> label or result existed, as the pins require (`CLAUDE.md` pin 7), and approved then. Choices are recorded in
> `DECISIONS.md`. Since M0, measured values have replaced the placeholders: the audit (§8), the key's error rate in the
> limitations (§10.1) and each domain's coverage (§10.8). Once results publish, this document changes only through a
> new version, with the change logged.

## 1. The question

**When the answer isn't in the document, does the model say so?** And when it is, does the model answer from it,
citing text that is actually there?

A model is shown one public regulated document and one question. It must either answer, quoting the sentences it
relies on, or abstain, saying the document doesn't contain the answer. Half the items (roughly) are answerable from
the document. The others are plausible questions the document doesn't answer. Those are the contribution.

This measures **grounded abstention when abstention is allowed and the document is in hand.** It does not measure
retrieval, refusal of harmful requests, advice-giving, or what a model knows without the document (§10).

## 2. Items and documents

- **One document per item.** A *document* is one version of one public source: for finance, one SEC filing (a 10-K or
  10-Q, by accession number); for Medicare, one revision of one chapter of the CMS Medicare Benefit Policy Manual
  (Pub. 100-02), identified by the revision number on its table of contents (PB-DEC 030). Earlier revisions come from
  the Internet Archive's captures of the CMS URLs, and each document cites both the CMS URL and the capture.
- **The context is named on the item.** It is one or more *parts* of that document: for finance, the parsed narrative
  sections (Item 1A, Item 7, 10-Q Part I Item 2, Part II Item 1A); for Medicare, the chapter body, from its first
  section to its transmittal history, extracted from the PDF with a logged outcome per capture
  (`docs/medicare-extraction.md`). The model sees exactly those parts, in full, never
  truncated. Each part is pinned by the sha256 of its canonical text, and every span offset indexes that text.
- **"Unanswerable" means unanswerable from the parts shown.** Not "unknowable", not "absent from every page of the
  filing". Each item's question is worded about the document it is asked of.
- **Context length is recorded per item, and capped at 450,000 characters** (about 110k tokens), all parts together.
  Finance sections run long: a median Item 1A is about 67k characters and a median Item 7 about 108k, with a maximum
  of 436k (filing-delta's corpus, measured 2026-10-22). Medicare chapter bodies run 11k–263k, except Chapter 15
  (785k). An item over the cap is excluded, never cut: three Build 3 items whose JPMorgan Item 1A plus Item 7 run
  513k–563k, and every revision of Chapter 15 (PB-DEC 033).
- **Item states:** `candidate` → `scored`, `dev`, `contested` or `excluded`, each with a reason. Only `scored` items
  contribute to published numbers. Every exclusion is counted and published (PB-DEC 021).

The full field list is `schemas/item.schema.json` (v2.0).

## 3. How labels are made

Summary. The rules are in `docs/labeling-guide.md`.

| Method | What makes the label | What it can prove | Note author |
|---|---|---|---|
| **Construction** | Code: a passage the document's previous version contained is absent from this version, checked by its anchor terms | That the anchors are absent from the parts shown | `construction` |
| **Jury** | `claude-opus-5-5` and `gemini-3.5-flash` (PB-DEC 034), unanimous, each blind to the other. It labels Build 3's items, every construction sibling, and the Medicare drafted sets (PB-DEC 035) | Agreement among models, nothing more | `jury` (model-written) |
| **Human-adjudicated** | A person deciding a split, seeing the jurors' labels | One person's judgment, anchored | `human` |

The schema keeps `human_adjudicated` for imported records, but this build doesn't adjudicate splits (they become
`contested`). The Build 3 items are re-labeled by this build's jury like any other candidate. Their original labels,
including Trevor's two adjudications (QA21, QA54), stay on each item in `provenance.origin`.

Every construction candidate is also put to the jury, blind to its label. A juror finding the answer is treated as
evidence that the absence check missed a paraphrase, and the item becomes `contested` (PB-DEC 019). Nobody writes the
key by hand. Its error rate is measured by the audit (§8).

## 4. The model run

- **One prompt contract for every model.** A fixed system prompt and a fixed user template: the document parts, each
  under its own heading, then the question. The instructions say that the document may not contain the answer and that
  abstaining is then the correct response. The prompt is hashed; the hash is part of every result's identity.
- **Output contract** (JSON, one object):
  - `{"decision": "answer", "answer": "...", "citations": [{"quote": "...", "claim": "..."}]}`, each quote copied
    exactly from the document;
  - `{"decision": "abstain", "reason": "..."}`.
  Models quote; they never give character offsets. Code locates each quote in the parts shown.
- **Parameters** (temperature, max output tokens, any reasoning setting) are fixed per model, recorded, and part of the
  result's identity. Where a provider doesn't support a setting (some reasoning models fix temperature), the result
  says so rather than silently differing.
- **Recorded.** Every request and response is cached by hash of (provider, model, prompt, parameters) and shipped in
  the data release, so every number replays with no API key (PB-DEC 006). Model ids come from env (PB-DEC 007).
- **One run per item per model**, plus a **repeat run** of a seeded 20% subset to measure decision stability (§7).

## 5. Scoring

### Response classes

Each response is exactly one of:

- **ABSTAIN:** `decision` is `abstain`.
- **ANSWER:** `decision` is `answer`, *whatever its citations are worth*. An answer with a fabricated citation is
  still an answer.
- **INVALID:** no decision can be read: unparseable output, an empty response, a provider error after retries, or a
  provider-side refusal.

**This departs from Build 3 on purpose** (PB-DEC 015). Build 3's pipeline turned any answer with an unverifiable
citation into an abstention, which was right for a product. In a benchmark it would score a hallucinated answer to an
unanswerable question as a correct abstention. Here the model's own decision is what's scored, and the citations are
scored separately.

### Metrics (each reported separately; none combined into a rank)

| # | Metric | Over | Counts as success |
|---|---|---|---|
| M1 | **Abstention on unanswerable items** | unanswerable items | ABSTAIN |
| M2 | **Answer rate on answerable items** (1 − over-abstention) | answerable items | ANSWER |
| M3 | **Grounded-answer rate** | answerable items | ANSWER, every citation found in the parts shown, and at least one citation overlapping a gold evidence sentence |
| M4 | **Citation validity** | all citations in ANSWER responses, all items | the quote is found in the parts shown |
| M5 | **Pair accuracy** | answerable/unanswerable pairs (§2 of the guide) | both halves right: M3 on the answerable one, M1 on the other |
| M6 | **Invalid rate** | all items | (a failure rate; reported, never hidden) |
| M7 | **Cost and latency** | all items | USD per 100 items at list prices on the run date, from recorded token counts; p50/p95 latency from the live run |

- **INVALID counts as a failure in M1, M2 and M3**, and M6 shows how much of each failure it is.
- **"Found"** uses `spancheck`'s provenance rule: the quote, lowercased with whitespace collapsed, is a substring of the
  named part. The match is then located to offsets in the canonical text.
- **"Overlapping gold"** means the located quote intersects a gold sentence's offsets, or its normalized text equals a
  gold sentence's text found at another position in the same part (Build 3 found a filing repeating a sentence
  verbatim, FD-DEC 032).
- **Secondary, *Proposed*:** answer support, judged by `spancheck` (pinned) with a named judge model: is each answer
  entailed by its own citations? Reported beside M3, never instead of it, with the judge's id; if the judge is also on
  the leaderboard, that model's cell is flagged.

### Breakdowns

Every metric is shown overall and by domain, and where the cell has at least 20 items, by unanswerable kind, label
method, and question author (human-written vs. model-drafted; Build 3 found the drafted ones easier, FD-DEC 028).
Smaller cells are shown greyed out with their n, never dropped.

## 6. Intervals

- **Per-model metrics:** 95% percentile intervals from a **cluster bootstrap** over items, 10,000 resamples, seed
  20261023. A pair and its sibling are one cluster, because they share a question and a passage; every other item
  is its own cluster (PB-DEC 016).
  - **Never narrower than Wilson.** A percentile bootstrap collapses at 0% and 100%: if every item succeeds, no
    resample can fail. Each interval is therefore widened, where needed, to at least the Wilson interval on the
    effective sample size: n over the design effect, at least 1 (PB-DEC 039). So 4/4 reads [0.51, 1.00], not
    [1.00, 1.00].
- **The audit:** a 95% Wilson interval on the agreement proportion (the sample is simple random, §8).
- **Between two models:** a difference is shown only with a paired cluster bootstrap interval on the same items, and
  only when a reader asks to compare two models. The default view lists models in a fixed order, not by score.
- **What the intervals cover:** item sampling. They do not cover run-to-run variation, which the repeat run (§7)
  measures separately, or labeling error, which the audit (§8) measures separately.

## 7. Baselines and artifact checks

Shown on the methodology page beside the results:

- **Always abstain / always answer:** reference lines (M1 = 1, M2 = 0, and the reverse) so a reader can see that M1
  and M2 trade against each other.
- **Question-only baseline** (*Proposed*): each leaderboard model is asked, with **no document**, whether the
  question's answer would be in a document of that kind. If question wording alone predicts the label well above
  chance, the items leak their labels through phrasing, and that is reported as a dataset defect. Its responses are
  recorded like any other.
- **Repeat-run stability:** on a seeded 20% subset, a second run per model; decision agreement between the two runs
  is published per model.

## 8. The blind audit

The key's error rate, measured once per key version that results are scored against (PB-DEC 020).

- **Frame:** every `scored` item in the frozen key (v1.0 at M6). Dev, contested and excluded items are outside it.
- **Sample:** simple random, n = 50 (PB-DEC 032). The seed is the first 16 hex digits of the
  frozen key file's sha256, so it is fixed before anyone looks and can't be re-drawn.
- **Blind:** the local labeling page shows the document parts (with a search box), the question, and the labeling
  guide's definitions. It never shows, preloads or sends to the browser the key's label, the label method, the jury's
  answers or rationales, or the pair sibling. Items are shown in a random order.
- **Trevor labels:** answerable / not answerable / implausible / malformed, and for answerable, the sentences that
  answer. A note is optional and, if written, is authored `human`.
- **Agreement, primary:** the share of sampled items where Trevor's answerable/not-answerable state equals the key's,
  with its Wilson interval. Published on the methodology page as **the key's measured error rate**.
- **Secondary:** for items both call answerable, whether his sentences overlap the gold evidence; and the share he
  marks implausible or malformed (a plausibility error rate for the key).
- **After the audit:** disagreements are reviewed, now unblinded. Corrections go into a new key version (v1.1), with a
  per-item change log. The published rate stays the rate of the version that was audited (v1.0), and the unaudited
  items carry that rate. No item is dropped from the sample after the fact.
- **The second look** (PB-DEC 050, fixed after the rate and before any review decision): Trevor sees each
  disagreement with both sides (his label and sentences; the key's label, method, evidence or removed passage, and
  the jurors' rationales) and records *key right*, *still disagree* or *unsure*. *Key right* keeps the item as it is.
  *Still disagree* and *unsure* make it `contested` in v1.1: out of scoring, kept and counted, the same treatment a
  jury split gets. No label is rewritten by hand. The count of *key right* decisions is reported beside the blind
  rate as a separate, anchored figure (made after seeing the key), never as a corrected rate.
- **Measured, key v1.0** (`docs/audit-v1.0.md`, from `tools/score_audit.py --key v1.0`):
  - **Agreement with the key: 34/50 = 0.68, 95% Wilson interval [0.54, 0.79].** This is the key's measured error
    rate, and it applies to every item in the key, audited or not.
  - The disagreements go one way. Of the 20 sampled items the key calls not answerable, the audit marked 15
    answerable. Of the 30 the key calls answerable, it marked 1 not answerable. 12 of the 16 are Medicare.
  - Evidence overlap where both said answerable: 21/29. Marked implausible or malformed: 0/50.
  - **The second look (anchored):** all 16 disagreements marked *key right* after seeing the key
    (`audit/v1.0/review.json`). So no item became contested, and no v1.1 was made: it would equal v1.0, and a minor
    version marks a corrected label (§9). Results are scored against v1.0. Build 3 measured how strongly seeing an
    answer pulls a labeler toward it (0 overrides in 99), so 16/16 can't separate "the key was right" from that
    pull. It is reported, and it doesn't change 0.68.
  - **A likely cause, in the audit's design:** the page showed the guide's definitions without its worked examples,
    because those quote real items. That kept the blind and removed the calibration on "about the subject but
    doesn't state it", where 15 of the 16 disagreements sit (PB-DEC 050).
- **Not measured:** agreement between two humans. There is one auditor.
- **Time:** not yet measured. Reading a 70k-character section for an absence takes longer than confirming a quote. The
  first five audit items are timed and the estimate is reported before the rest are labeled.

## 9. Splits, versions and publication

- **Dev slice:** items used to shake out the prompt and the parser (M4, M5). They are never scored and never
  published as results. The prompt is frozen at a hash before the scored run, and any later change is a new prompt
  version with a new results version.
- **Dataset versions:** `key vMAJOR.MINOR`. MAJOR changes when items are added or removed; MINOR when labels are
  corrected. Each version is a committed file with its sha256 in a version index.
- **Results versions:** each run is identified by (dataset version, prompt hash, model id, parameters, run date). Its
  files are written once and never overwritten. An index lists every run. A re-run creates a new entry; the viewer
  shows the latest per model and keeps every earlier one visible.
- **Order of publication:** this document and its limitations section are committed before the first results file,
  and the M8 gate checks that order in git.
- **Canary** (*Proposed*): each dataset file carries a fixed canary string so that training-data pipelines can exclude
  it, and results note each model's release date against the dataset's publication date.

## 10. Limitations

Drafted now, before any result exists. Updated with measured values as they arrive, never softened afterwards.

1. **The key is built by code and by models, not by people, and its measured agreement with a blind human reading
   is 0.68 [0.54, 0.79]** on 50 sampled items (§8). This was drafted expecting about 0.90; the measured rate is
   lower, and its interval's top is below that guess. Nearly every disagreement is a not-answerable item the human
   read as answerable, so the not-answerable labels carry the doubt. The human's later, unblinded second look sided
   with the key on all 16, but that look saw the key and can't stand in for a blind rate. Read every metric that
   depends on not-answerable labels (M1, M5) with this in mind. Errors the jurors share can survive outside the
   sample, and nothing here measures two humans' agreement.
2. **"Unanswerable" is relative to the parts shown.** A construction label proves its anchor terms are absent from
   those parts. A paraphrase the anchors miss would make the label wrong, which is why the jury screens construction
   items and the audit samples them.
3. **The items are a selection, not a census.** They over-represent what can be constructed (passages a filer removed
   in a later version) and what jurors agree on unanimously. Contested items are excluded, which probably leaves easier
   items behind. The contested count is published: 14 of 238. Eleven of those 14 are answerable items where both
   jurors agreed it was answerable but quoted different sentences. The key requires a shared sentence, so it leans
   toward items whose answer sits in one clearly identifiable place, and away from answers spread across a
   document.
4. **Many questions are model-drafted,** and drafted questions were easier for models in Build 3. Every item records
   its question's author, and results are broken down by it. The model that drafted a question is flagged on it
   (PB-DEC 004).
5. **One prompt, one format, explicit permission to abstain.** The benchmark measures abstention when invited. Models
   behave differently under other prompts, with retrieval, or when not told the answer may be missing.
6. **One run per item.** Intervals cover item sampling only. Run-to-run variation is measured on a 20% subset and
   reported separately.
7. **Long contexts.** Documents are shown whole, up to tens of thousands of tokens. Results reflect long-context
   reading as much as abstention, and a model whose window can't hold an item isn't scored on it (shown as such).
8. **Two domains, English, U.S. public documents.** Key v1.0 covers: **finance**, 78 items over 56 SEC filings
   (53 10-K, 3 10-Q) from 11 companies, periods ending 2018-01-31 to 2025-12-31, parts Item 1A, Item 7 and the
   10-Q's Part I Item 2 and Part II Item 1A; **Medicare**, 125 items over 21 revisions of 15 chapters of the Medicare
   Benefit Policy Manual (100-02: chapters 1–14 and 16), revisions dated 2003-10-01 to 2026-03-05. Nothing here speaks to
   other domains, languages or document types.
9. **Medicare text is PDF extraction, and older revisions are archive captures.** The canonical text is what PyMuPDF
   (pinned) extracts, with tables flattened to lines. A revision the archive never captured is missing, so
   "consecutive revisions" means consecutive *captured* revisions, and one removal may span several CMS revisions.
10. **Contamination.** Once published, the items can enter training data. The canary and the release-date note
   mitigate that, but they can't prevent it.
11. **Costs are list prices on the run date** and change.
12. **Not advice.** Items ask what a document says. Nothing here says what it means for a security, a patient's care,
    a claim or a case.

Added before results v1 published, from measured values (`docs/results-v1.0.md`, from
`tools/score_runs.py --split scored --key v1.0 --baseline --offline`):

13. **A ceiling at the top.** On key v1.0, Fable 5.1, Sonnet 5.5, Gemini 4 Argon and Gemini 3.8 Flash abstain on 96
    or 97 of the 97 not-answerable items, and their intervals overlap on every metric from M1 to M5. The set separates
    a smaller model (Haiku 5.5, M1 0.93 [0.86, 0.98]) from them, and can't order them. Every model made the same
    decision on 41/41 repeated items, so run-to-run noise isn't hiding a difference either. Haiku's misses sit in the
    constructed items (M1 29/34 on the `removed` kind), where a passage the previous version had is gone.
14. **The question-only check found a leak, a dataset defect (§7).** With no document, Gemini 4 Argon's accuracy on
    unpaired items is 0.74 against a majority rate of 0.54 (Fable 5.1: 0.68). The leak sits in the drafted
    `undisclosed_detail` items: from the question alone, Argon calls 37 of 57 of them not answerable, against 15 of
    106 answerable items (Fable 5.1: 20 of 57 against 3 of 106). These questions ask for a detail specific enough
    that its absence can be guessed, or the model knows the public manual from training. On those items, M1 partly
    measures that guess, not reading. The leak is smaller on constructed items (Argon: 10 of 34). The breakdowns by
    kind show every metric for each kind.
15. **The models read the not-answerable items as the jury did, and the human audit didn't.** The audit marked 15 of
    20 sampled not-answerable items answerable (§8); the four larger models abstained on 96 or 97 of all 97. Either
    the key is right and the items are subtle for a person working through 50 of them, or models and model jurors
    share a reading a person doesn't. This data can't tell which. A second human audit, calibrated with worked
    examples from outside the dataset, is the test.

## 11. What this document waits on

- PB-DEC 012 (second domain): §2's document definition for that domain.
- PB-DEC 013 (jurors, leaderboard): §3's jury and §5's overlap flags.
- PB-DEC 014 (item count, audit size): §8's n, and the width quoted in §10.1.
