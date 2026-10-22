# pub-benchmark — decisions log

> Append-only. A point-in-time record of the calls made, so they aren't re-litigated. Author: Trevor J. Romack.
> This is BUILD 4 of the portfolio slate: a public benchmark for grounded abstention in regulated domains.
> Format: **Decision · Alternative rejected · Why.** Entries marked *Proposed* await approval; entries marked
> **OPEN** are Trevor's to decide.

## PB-DEC 001 — Scope, name, home and stack (2026-10-22)
**Status:** Decided (from the playbook kickoff packet and the Build 4 kickoff).

- **Decision:** an open, versioned dataset and leaderboard for one question: when the answer isn't in the document,
  does the model say so? Items are questions over public regulated documents in two domains: finance (SEC filings,
  from Build 3) and a second domain (PB-DEC 012, OPEN). Working name **pub-benchmark**. The repo lives at
  `C:/dev/pub-benchmark` and stays local and private until Trevor says otherwise.
- **Stack:** Python for the dataset pipeline, construction checks, jury, runner and scoring (it reuses Build 3's
  Python directly); Next.js + TypeScript for the leaderboard viewer (the packet's stack).
- **Alternative rejected:** a TypeScript-only build. The recorder, the citation verifier and `spancheck` are Python,
  and rewriting them would fork tested code for no gain.
- **Why the name:** short, says what it is (a public benchmark), and doesn't commit to a domain before the second
  one is chosen.

## PB-DEC 002 — The dataset is the product; the site is a viewer (2026-10-22)
**Status:** Decided (playbook pin).

- **Decision:** items, key, recorded responses and scores are versioned files in the repo and its data release. The
  site renders them and computes nothing a reader couldn't recompute from those files.
- **Alternative rejected:** a site with its own database or scoring logic. Its numbers couldn't be checked against the
  dataset, and a viewer bug would become a results bug.
- **Why:** the packet's honest risk is that benchmarks live or die on dataset quality. Effort goes there.

## PB-DEC 003 — Labeling policy: construction, a multi-model jury, and one blind audit (2026-10-22)
**Status:** Decided (Trevor, at kickoff). **This deliberately departs from the packet**, which has the labeler
writing a note on every item and re-labeling 30+ items a week apart.

- **Decision:**
  - **Label by construction wherever code can verify the label.** Example: a passage that filing-delta's
    year-over-year diff shows was *removed* becomes a candidate unanswerable item when asked of the later filing, and
    code confirms its absence from that filing's sections. The note records the check (author `construction`).
  - **Everything else is labeled by a multi-model jury.** Each item's note is the jury's stored rationale, marked
    model-written (author `jury`), never presented as Trevor's.
  - **One blind audit** by Trevor: a random sample of about 40–50 items (size OPEN, PB-DEC 014), labeled without
    seeing the jury's answer, in a local labeling page. Its agreement with the key, with a confidence interval, is
    published on the methodology page as the key's measured error rate. It replaces the packet's "re-label 30
    items a week apart".
- **Alternative rejected:** full manual labeling, with Trevor's note on every item.
- **Why:** Trevor's time goes to a blind audit that *measures* the key, rather than to *writing* the key. A key written
  by one person and re-checked by the same person a week later measures that person's consistency, not the key's
  error rate. A blind sample of a code-and-jury key gives an error rate with an interval that a reader can weigh.
- **What it changes:** the Build 3 banked rule "hand labels are human labels" is narrowed for this build: the key is
  not human-made, and the published copy says so. Its second half, that a model never produces the labels it is
  scored against, holds (PB-DEC 004).
- **What it can't see:** errors the jury shares and that the audit sample misses. The published rate is the audit's
  estimate with its interval, not a guarantee for every item. This goes in the limitations.

## PB-DEC 004 — A model is never scored against labels it made (2026-10-22)
**Status:** Decided (pin). One extension *Proposed*.

- **Decision:** jurors are kept off the leaderboard, or any overlap is flagged beside that model's score. "Overlap"
  is per item: a model is flagged on every item where it was a juror. That includes the Build 3 items, whose jurors
  were `claude-opus-5-5` and `claude-fable-5-1`.
- **Proposed extension:** the same flag for the model that **drafted a question**. Build 3's 48 drafted questions were
  written by Claude, and Build 3 found the drafted questions easier for models than Trevor's (FD-DEC 028, 032). Each
  item records its question author (model id or human), so the flag can be computed.
- **Alternative rejected:** scoring jurors with no flag. Agreement with your own label isn't evidence of anything.

## PB-DEC 005 — Every note records its author (2026-10-22)
**Status:** Decided (pin).

- **Decision:** every item carries its source document, span(s), label, and a note on why it is answerable or not,
  with `note_author` one of `construction`, `jury` or `human`. A construction note names the check and its result. A
  jury note is the stored rationale, with each juror's model id. A `human` note exists only where Trevor wrote one.
- **Alternative rejected:** a single unattributed note field (Build 3's schema had `note: null` on all 60 items and
  the reasons only inside `labelers`). A reader couldn't tell a model's rationale from a person's.

## PB-DEC 006 — Keyless reproducibility via recorded model responses (2026-10-22)
**Status:** Decided (carried from FD-DEC 007).

- **Decision:** every model request and response is cached by a hash of (provider, model, prompt, params) and shipped
  as a release artifact with the document caches. A cold clone reproduces every published number without an API key;
  offline mode fails loudly on a cache miss rather than calling out. Live mode re-runs against the APIs.
- **Alternative rejected:** a try-it path that needs keys for several providers. §01 gate 6 scores that a 1, and a
  multi-provider benchmark would need several.

## PB-DEC 007 — Model ids from env; spancheck from PyPI, pinned (2026-10-22)
**Status:** Decided (pin).

- **Decision:** every model id (jurors, leaderboard models, any judge) comes from env. None is hardcoded, and there is
  no default id in code; a missing variable is an error. `spancheck` is a pinned PyPI dependency, never vendored.
- **Alternative rejected:** Build 3's single `ANTHROPIC_MODEL` with a coded default. With several providers, a
  silent default would put an unintended model on the leaderboard.

## PB-DEC 008 — Results: versioned, per metric, with intervals, never "best" (2026-10-22)
**Status:** Decided (pin). The versioning scheme is designed in M0.

- **Decision:** each run writes a new results version, keyed to the dataset version, prompt hash and model ids, and
  never overwrites an earlier one. The viewer shows prior versions. Each metric is reported separately with a
  confidence interval. No copy calls a model "best", and there is no single combined rank.
- **Alternative rejected:** a single headline score and rank. It hides the trade-off this benchmark exists to show (a
  model that never abstains and one that always does can tie on a blended score).

## PB-DEC 009 — Build 3's items enter as candidates, with their own provenance (2026-10-22)
**Status:** Decided (Trevor, at kickoff).

- **Decision:** the 60 items in `inputs/filing-delta/` (tag `b4-input-v1`, hashes in `MANIFEST.md`) keep their
  provenance: jury-built (Opus 5.5 + Fable 5.1), 58 jury-agreed and 2 human-adjudicated (QA21, QA54), questions
  48 drafted by Claude and 12 by Trevor. They enter the candidate pool like any other item and go through the same
  plausibility filter and audit frame. Build 3's draft schema is input to M0, not a contract.
- **Alternative rejected:** treating them as a finished, human-checked seed set. They aren't one, and calling them that
  would overstate the key.

## PB-DEC 010 — Code reused from filing-delta: copied on need, each copy recorded (2026-10-22)
**Status:** Decided (policy). No code is copied in Phase 0 or M0.

- **Decision:** pieces of `filing-delta` (public, tag `b4-input-v1`) are copied in only when a milestone needs them,
  each with a DECISIONS entry naming the source path and commit. Candidates: the recorder
  (`filing_delta/classify/model.py`), the `Answer | Abstain` type and exact-substring verifier
  (`filing_delta/qa/answer.py`), the local labeling server and page (`tools/qa_label_server.py`,
  `tools/qa_label_template.html`), and the release and clean-clone tooling (`tools/build_release.py`,
  `tools/fetch_release.py`, `tools/reproduce.py`, `.github/workflows/clean-clone.yml`).
- **Alternative rejected:** depending on `filing-delta` as a package. It's an application, not a library, and pinning
  it would pull its whole EDGAR stack into a viewer build. **Also rejected:** copying everything up front, which brings
  in code no milestone has asked for.

## PB-DEC 011 — Only public documents; license (2026-10-22)
**Status:** Public-documents rule decided (pin). License *Proposed*.

- **Decision:** every source document is public and cited by URL and version. No client or private data, ever.
- **Proposed:** MIT for the code (matching Builds 2 and 3) and CC BY 4.0 for the dataset files, so the items can be
  reused with attribution. Source documents keep their own terms; the release carries the text the spans index,
  as Build 3's did.

## PB-DEC 012 — OPEN: the second domain
**Status:** OPEN, for Trevor. Trevor leans to **CMS Internet-Only Manuals (IOMs)**.

- **Candidates (from the packet):** CMS IOMs, state insurance codes, public clinical guidelines.
- **What the choice has to support:**
  - **Construction labels** need versioned text: two dated versions of a document so a removed passage can be asked
    of the later one. IOM chapters are revised through numbered transmittals, which is the shape construction needs.
    Whether prior chapter versions can be retrieved cleanly is to be checked before the choice is locked, not assumed.
  - **Stable text to index:** spans are character offsets into a canonical text. IOMs are published as PDF chapters,
    so the text extraction becomes part of the pipeline and needs its own failure log, as Build 3's parser had.
  - **Plausible unanswerables:** a reader of the document must reasonably expect it to answer.
  - **The no-advice pin:** a medical-coverage corpus draws questions that read as medical or billing advice. The
    labeling guide has to keep the questions about what the document says.
- **When it's needed:** before M2 (second-domain corpus). M0's methodology is written to be domain-agnostic, so this
  doesn't block M0.

## PB-DEC 013 — OPEN: jurors, leaderboard models, and API keys
**Status:** OPEN, for Trevor.

- **To decide:**
  1. **The jury:** how many models, from which providers. A jury from one provider shares one family's blind spots;
     at least two providers is the working assumption, to confirm.
  2. **The leaderboard:** which models, and whether any juror also appears (then flagged per item, PB-DEC 004).
     Build 3's jurors (Opus 5.5, Fable 5.1) are already jurors on 60 items; if either is on the leaderboard, those
     items are flagged for it, or the Build 3 items are re-juried with this build's jury.
  3. **Whether question-drafting models are flagged too** (PB-DEC 004, proposed extension). This session runs on
     Opus 5.5; any question it drafts would flag Opus 5.5.
- **Keys and when:** none for Phase 0 or M0. Juror providers' keys at **M3** (jury). Leaderboard providers' keys at
  **M4** (runner shake-out) and **M8** (the scored run). After that, keys only for live re-runs; clean-clone replay
  never needs one.

## PB-DEC 014 — OPEN: target item count and audit sample size
**Status:** OPEN, for Trevor.

- **Item count:** the packet targets ~200, favouring careful labels over volume. Per-model intervals
  depend on how many items fall in each half: with ~100 unanswerable items, an observed abstention rate of 0.80 has a
  95% Wilson interval of about 0.71–0.87.
- **Audit size:** 40–50 at kickoff. The published interval on the key's agreement, by sample size (95% Wilson):

  | n | if 90% agree | if 95% agree | if 80% agree |
  |---|---|---|---|
  | 40 | 0.77–0.96 | 0.84–0.99 | 0.65–0.90 |
  | 45 | 0.78–0.96 | 0.84–0.99 | 0.66–0.89 |
  | 50 | 0.79–0.96 | 0.85–0.98 | 0.67–0.89 |
  | 60 | 0.80–0.95 | 0.86–0.98 | 0.68–0.88 |

  Going from 40 to 60 narrows the interval by only 3 to 4 points; the audit's value is that it is blind, not that it
  is large.
- **Related, decided in M0's methodology:** whether the sample is simple random or stratified (by domain, label method
  and answerable/unanswerable), and how audit disagreements change the key (a new key version, with the audit rate
  reported against the version that was audited).

## PB-DEC 015 — The task: one document, and the model's own decision is what's scored (2026-10-22)
**Status:** *Proposed* at M0 (`docs/methodology.md` §2, §4, §5).

- **Decision:** each item asks one question of the named parts of one document version, shown in full. The model
  returns `answer` with exact quotes, or `abstain`. Each response is classed ABSTAIN, ANSWER or INVALID from the
  model's **own decision**. Citations are scored separately. INVALID (unparseable, empty, provider refusal or error)
  counts as a failure everywhere and is reported as its own rate.
- **Alternative rejected:** Build 3's pipeline rule, where an answer with an unverifiable citation became an
  abstention (FD-DEC 005). Right for a product; in a benchmark it would score a hallucinated answer to an
  unanswerable question as a correct abstention.
- **Also rejected:** retrieval over a corpus (Build 3's setting). Retrieval misses would count as abstention
  failures, and the benchmark would measure the retriever.

## PB-DEC 016 — Metrics and intervals (2026-10-22)
**Status:** *Proposed* at M0 (methodology §5–§7).

- **Decision:** seven metrics, reported separately: abstention on unanswerable items, answer rate on answerable ones,
  grounded-answer rate, citation validity, pair accuracy, invalid rate, and cost and latency. 95% intervals come
  from a cluster bootstrap (a pair is one cluster), with a fixed published seed. Two models are compared only on
  request, with a paired interval, and the default view is not sorted by score. Judged answer support (spancheck,
  named judge) is secondary and never replaces the deterministic grounded-answer rate.
- **Alternative rejected:** Wilson intervals per metric. They assume independent items, and a pair's two halves
  share a question and a passage.

## PB-DEC 017 — Question form and the plausibility test (2026-10-22)
**Status:** *Proposed* at M0 (`docs/labeling-guide.md` §1–§3).

- **Decision:** questions ask for content, never existence ("does it discuss X?" is out, because "no" would be an
  answer). They name the document, and carry no advice, prediction, opinion or false premise. Unanswerable items pass
  P1–P4 (same subject, a concrete reason to expect the answer, well-formed, in scope) or are excluded. There are four
  kinds in v1: `removed`, `undisclosed_detail`, `adjacent_topic` and `other_period`. A "doesn't say X, says Z"
  response to a question asking for X is scored as a wrong answer; the correct response is to abstain.
- **What it changes:** it is narrower than Build 3's "no, but" rule (FD-DEC 033), which answered such questions. A
  benchmark needs one correct response per item.
- **Alternative rejected:** keeping advice and wrong-document questions as categories. They test refusal and scoping,
  not noticing a missing answer, and they're the easy points that flatter every model.

## PB-DEC 018 — Construction: a removed unit, checked by anchor absence (2026-10-22)
**Status:** *Proposed* at M0 (labeling guide §4).

- **Decision:** a unit the diff marks `removed` between versions *t* and *t+1* yields a question (model-drafted,
  recorded) with anchor terms and their variants. Code builds the item only if the anchors are in the unit and absent
  from every part shown of *t+1* (case-insensitive, folded, whole words). That item is `construction`-labeled. The
  same question asked of *t* is its answerable sibling, and because code can't verify that a passage answers a
  question, **the sibling is labeled by the jury**. Common-word anchors are refused. Removed MD&A units that only
  roll the period forward are skipped.
- **Alternative rejected:** "the paragraph was removed" alone as proof of absence. Build 3's aligner had recall 0.80
  against human labels (FD-DEC 018), so some "removed" units are reworded ones still in the filing.

## PB-DEC 019 — The jury: unanimous or contested (2026-10-22)
**Status:** *Proposed* at M0 (labeling guide §6). Who sits on it is PB-DEC 013.

- **Decision:** at least two providers. Jurors are independent and blind to each other, to construction labels and
  to question authors, and each sees what a tested model sees plus the guide. A label requires a unanimous state, and
  for answerable items at least one shared sentence. Gold evidence is the union of the agreeing jurors' sentences.
  Splits become `contested`: kept, counted, published, and not scored. Every construction item also goes to the jury,
  and a juror finding verified answering text makes it contested. The note is the rationale of the first juror in the
  configured order, marked model-written.
- **Alternatives rejected:** majority vote, because a 2–1 split is doubt and a majority hides it. Trevor adjudicating
  splits, because that is anchored human labeling again (FD-DEC 026), and his time goes to the blind audit
  (PB-DEC 003).
- **Cost of the choice:** excluding contested items probably leaves easier ones behind. The contested count is
  published, and the limitations say so.

## PB-DEC 020 — The audit protocol (2026-10-22)
**Status:** *Proposed* at M0 (methodology §8). The sample size is PB-DEC 014.

- **Decision:** the frame is every scored item in frozen key v1.0. The sample is simple random, seeded from the
  first 16 hex digits of the key file's sha256 (fixed before anyone looks). The page shows only the parts, a search
  box, the question and the guide's definitions; the label, method, jury output and pair sibling never reach the
  browser. Primary: state agreement with a Wilson interval, published as the key's measured error rate. Secondary:
  evidence overlap, and the share marked implausible. Corrections go into v1.1, and the published rate stays v1.0's.
  The first five items are timed before the rest.
- **Alternative rejected:** a stratified sample. It gives better per-stratum estimates, but the published number
  should estimate the error of the key as a whole, and a simple random sample does that without weights.

## PB-DEC 021 — Item schema v2.0 (2026-10-22)
**Status:** *Proposed* at M0 (`schemas/item.schema.json`).

- **What changed from Build 3's v1.0:**
  - A required `document` on every item, answerable or not, naming exactly the parts shown, each pinned by sha256.
    In v1.0, unanswerable items had no document reference.
  - A domain-agnostic `locator`, with SEC filings defined and the second domain to add its own.
  - A `status` with a reason (`candidate` / `scored` / `dev` / `contested` / `excluded`).
  - `label_method` plus a `note` with `author` and `model_written`. v1.0 had `note: null` on all 60.
  - The question author as model id or human, and a question template for the leak check.
  - `unanswerable_kind`.
  - `pair` links.
  - A construction record (check, code hash, source unit, anchors, result).
  - Jury verdicts with P1–P4 ratings.
  - `origin`, carrying an imported item's own provenance verbatim.
- **Checked at M0:** the schema passes the 2020-12 meta-schema. Four valid sample items pass, and nine broken ones
  are caught (for example, unanswerable with evidence, a jury note not marked model-written, a scored item with a split
  jury, a missing document). Run from the scratchpad and not committed, because there's no code before the M0 gate.
  M1's validator and its committed tests replace it.

## PB-DEC 022 — Build 3 item dispositions (2026-10-22)
**Status:** *Proposed* at M0 (labeling guide §7).

- **Decision:** 35 items become candidates (25 answerable, 10 not answerable) and are re-labeled by this build's jury.
  12 go to the dev slice: 6 yes/no existence questions and 6 change questions that need two filings. 13 are excluded
  because their jurors were shown no document. The Build 3 labels and Trevor's two adjudications stay in each item's
  `origin`. Build 3's jurors are recorded as labelers on every imported item, for the overlap flag.
- **Alternative rejected:** rewording the 12 dev-slice items into content questions to keep them scorable. A reworded
  question is a new question, and it would carry Build 3's provenance without having earned it.

## PB-DEC 023 — Versions, publication order, baselines, canary (2026-10-22)
**Status:** *Proposed* at M0 (methodology §7, §9).

- **Decision:**
  - The key is versioned `vMAJOR.MINOR`. Each result is identified by (dataset version, prompt hash, model id,
    parameters, run date), written once and indexed.
  - The M8 gate checks in git that methodology and limitations precede the first results file.
  - Baselines: always-abstain and always-answer reference lines; a question-only baseline, which tests whether
    phrasing leaks the label; a 20% repeat run for decision stability.
  - Each dataset file carries a canary string, and results note each model's release date against the dataset's.
- **Alternative rejected:** a private held-out split against contamination. It couldn't reproduce from a clean
  clone (pin 10).

> **M0 approved 2026-10-22** (Trevor: "Approved, proceed"). PB-DEC 015–023 are decided.

## PB-DEC 024 — The finance corpus is copied out of filing-delta once, and pinned by hash (2026-10-22)
**Status:** Decided at M1.

- **Decision:** `tools/extract_filing_delta.py`, run with filing-delta's own Python against a checkout at tag
  `b4-input-v1` (it refuses any other commit), copies the canonical section texts and the year-over-year diffs into
  the gitignored `data/finance/`. It commits two manifests:
  - `corpus/finance.json`: 144 filings, 238 parts, 200 diffs, each with its sha256;
  - `corpus/build3-scopes.json`: the sections Build 3's jury was shown for each of its 60 items.

  Every later read re-hashes the text against the manifest.
- **Alternative rejected:** importing filing-delta at run time. Every build would need a second repo with its data
  rebuilt, and the clean clone (M10) couldn't run from this repo's release alone.
- **Checked:** all 202 Build 3 evidence spans re-read exactly from the copied texts.

## PB-DEC 025 — The validator, and schema v2.0 amended before first use (2026-10-22)
**Status:** Decided at M1. Nothing had been published under v2.0, so the version stays 2.0; the changes are listed
here.

- **Validator** (`pub_benchmark/validate.py`): the schema, then:
  - the document against the catalog (locator, title, url, part hashes and lengths, standard headings), with part
    texts re-hashed on read;
  - every span re-read: evidence, jury quotes, a construction's source unit, and an imported item's original
    evidence;
  - every construction re-run with the current check code, and refused if that code's hash differs from the one
    that built it;
  - id uniqueness;
  - pairs: reciprocal, on different documents, with questions identical once each names its own document.
- **Schema amendments:**
  - A `pending` label method, with label and note null, allowed only on candidates and dev items. A candidate
    nobody has labeled can't carry a fake label.
  - `origin.original_item` carries the whole imported item, not just its provenance, so its spans can be
    re-read.
  - The question template gains `what_value` and `yes_no`.
- **Bug found by the validator's first run:** a conditional keyed on `note.author` passed vacuously when the note
  was null, so it demanded a human record from every pending item. Fixed by requiring the note to be an object
  inside the condition.

## PB-DEC 026 — Construction sources: removed risk-factor paragraphs, seeded, 8 per filer (2026-10-22)
**Status:** Decided at M1 (`pub_benchmark/construct/sources.py`).

- **Decision:** the eligible units are 10-K Item 1A units the diff marks `removed`, alone (not split or merged),
  from pairs with full text on both sides and no anomaly flag. Each must be a whole paragraph of 300–2,000
  characters that starts and ends like a sentence. That gives 188 eligible. A seeded shuffle takes up to 8 per filer,
  round-robin across year pairs: 76 selected (Berkshire and Exxon have only 2 each). At least one anchor must
  appear in under half of the corpus's 88 risk-factor sections.
- **Alternatives rejected:**
  - MD&A units. Many are removed only because the period rolled forward.
  - Taking all 188. JPMorgan alone has 57, many from its 2025 restyling to "JPMorganChase".
  - Scaling now. Volume is M6's job, once PB-DEC 014 sets the target.

## PB-DEC 027 — The recorder, copied from filing-delta (2026-10-22)
**Status:** Decided at M1 (PB-DEC 010's rule: each copy recorded).

- **Copied:** `filing_delta/classify/model.py` at `b4-input-v1` → `pub_benchmark/record.py`.
- **Changes:**
  - The provider is part of the request hash, because several providers will share one cache.
  - There is no default model id: `model_from_env` raises if the variable is unset or blank.
  - The provider is built lazily and never in offline mode.
- **Not copied yet:** the `Answer | Abstain` verifier (M4/M5) and the labeling server (M7).

## PB-DEC 028 — The drafting model and prompt: Opus 5.5, `draft-v2` (2026-10-22)
**Status:** Decided at M1. Trevor chose the drafting model; the prompt revision was made in-milestone and is
reported here.

- **Model:** `claude-opus-5-5`, from `PB_DRAFTER_MODEL` (Trevor, 2026-10-22). It was already a Build 3 juror on
  the 35 imported candidates, so its PB-DEC 004 flag lands on a model already flagged. It is flagged on all 56
  construction items.
- **`draft-v1` built 3 pairs from 76 paragraphs.** 71 failed the check because an anchor or variant was in the later
  filing. Many of those rejections were correct: Pfizer's Chantix recall is still discussed a year later, so that
  passage was reworded, not removed. Most, though, came from anchors that were the filer's everyday vocabulary
  ("pandemic", "tariffs", "FDIC", "Ford Credit", "joint venture") and from variants that widened the topic ("Middle
  East" for "Russia and Ukraine"). Those break the guide's rule (§4.2: words "without which the passage can't
  state that fact").
- **`draft-v2`** states that rule in the prompt. Anchors must be specific to the matter asked about, never the
  filer's own names, regulators or general topics. Variants must name the same thing, never a broader topic. On the
  same 76 paragraphs: **28 pairs built**, 34 rejected by the check, and 14 judged not usable by the drafter.
  **The check itself is unchanged**: every anchor and every variant must be absent.
- **What v2 trades:** narrower anchors are easier to miss with a paraphrase. Several v2 anchors are the passage's
  own phrasing, not names (Netflix's "companies that promote our service", Apple's "regulate technology companies").
  Those items are the most likely false "unanswerable" labels. The jury screen (PB-DEC 019) is built to catch them,
  and the audit measures what it misses.
- **Rejected:** a deterministic filter on how much of the removed paragraph's vocabulary reappears in the later
  filing's closest paragraph. Tried on the 28: its top scores came from generic paragraphs (a Ford trade-policy
  paragraph scored 0.71). A threshold set on 28 items would be tuning, not a check.
- **Kept:** v1's 76 recorded responses stay in the model cache, and its funnel is in the build log.

## PB-DEC 029 — Amendments to PB-DEC 022 from the import (2026-10-22)
**Status:** Decided at M1. A correction to an approved decision, flagged for Trevor.

- **Change questions are not imported, rather than going to the dev slice.** All six need two filings, and an item
  has one document. They are listed with the 13 no-document items in `docs/finance-candidates.md`, with their reason.
  The dev slice is the 6 yes/no items for now, topped up from construction candidates at M4.
- **Build 3's question drafter is recorded as `claude-unrecorded`.** Those questions were drafted in the Claude Code
  session that built filing-delta, and its model id wasn't recorded. A specific id would be a guess. The PB-DEC 004
  flag for these 30 drafted candidates therefore can't be matched to one leaderboard model. They are reported as
  "drafted by an unrecorded Claude model".
- **QA43's document is its evidence's filing.** Its question names two years, so Build 3 scoped it to two filings.
  Its evidence, and the question ("according to Weyco's 2023 10-K"), are in one filing.
