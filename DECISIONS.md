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
**Status:** Public-documents rule decided (pin). License decided 2026-12-10, before the first push, as proposed
(Trevor delegated open decisions to the recommendation): `LICENSE` (MIT), `LICENSE-DATA.md` (CC BY 4.0), which also
says source documents and recorded model responses keep their own terms.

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

> **M1 approved 2026-10-22.** Trevor delegated the open decisions: "go with your recommended best suggestions". So
> PB-DEC 030–032 below resolve 012–014 on Claude's recommendation, and Trevor can reverse any of them.

## PB-DEC 030 — The second domain: CMS Medicare Benefit Policy Manual (Pub. 100-02) (2026-10-22)
**Status:** Decided under Trevor's delegation. Resolves PB-DEC 012.

- **Decision:** the second domain is the CMS Internet-Only Manual Pub. 100-02, the Medicare Benefit Policy Manual.
  A document is one revision of one chapter, identified by the chapter's revision number (the "Rev." on its table
  of contents). It is shown whole, as one part: the chapter body, from its first section to its transmittal
  history.
- **Versions:** CMS serves only the current PDF. Earlier revisions come from the Internet Archive's captures of the
  same CMS URLs, which hold 10–17 distinct captures per chapter since 2012 (checked 2026-10-22). Each document cites
  both the CMS URL and the archive capture. Captures are deduplicated by revision number.
- **Why this manual:** it states coverage rules (what Medicare covers, under what conditions), which is what people
  ask about. Its chapters run 12k–280k characters, close to the finance sections. Each section carries its own
  revision stamp. And its revision history gives construction the dated versions it needs.
- **Alternatives rejected:**
  - Claims Processing (100-04): billing mechanics, and long tables that extract badly.
  - State insurance codes: 50 formats, and version history varies by state.
  - Clinical guidelines: questions there drift toward medical advice (pin 12).
- **The no-advice pin here:** items ask what the manual says Medicare covers or requires, never whether a person
  should get a service or what a claim will pay.
- **Open risk:** text comes from PDF extraction. Every revision gets an extraction outcome with reasons, and the
  failures are logged and counted, as filing-delta's parser did.

## PB-DEC 031 — Jurors and the leaderboard (2026-10-22)
**Status:** Decided under Trevor's delegation, except the exact non-Anthropic ids, which are chosen at M3 from each
provider's live model list. Resolves PB-DEC 013.

- **Jury: three models from three providers.** `claude-opus-5-5`, plus one strong model each from OpenAI and Google.
- **Jurors are kept off the leaderboard**, the clean option PB-DEC 004 allows.
- **Choose OpenAI and Google jurors that aren't the flagships.** Under the unanimity rule (PB-DEC 019), a weaker
  juror mostly costs yield (more contested items), not accuracy, because it can't outvote the others. Keeping each
  provider's flagship off the jury keeps the flagship scoreable cleanly.
- **Why Opus 5.5 on the jury:** it drafted all 56 construction items and judged the 35 Build 3 items, so it is
  compromised as a leaderboard entry anyway.
- **Leaderboard:**
  - Anthropic: `claude-fable-5-1`, `claude-sonnet-5-5`, `claude-haiku-5-5`;
  - OpenAI and Google: their flagship and a smaller model each.

  All ids come from `PB_LEADERBOARD_MODELS`. Fable 5.1 judged Build 3's labels, so it is flagged on the 35 imported
  candidates (PB-DEC 004).
- **Keys:** `OPENAI_API_KEY` and `GOOGLE_API_KEY` (Gemini API) are needed at M3. Trevor adds them.
- **Alternative rejected:** jurors on the leaderboard with per-item flags. Every jury-labeled item would be flagged
  for them, so their scores would mean little.

## PB-DEC 032 — Item count and audit size (2026-10-22)
**Status:** Decided under Trevor's delegation. Resolves PB-DEC 014.

- **Target:** about 200 scored items, about 100 per domain, at least 40% unanswerable in each.
- **Audit:** n = 50, simple random from the scored key. At 90% agreement the 95% interval is about 0.79–0.96.
- **Timing:** the first 5 audit items are timed. If the projection for 50 exceeds 4 hours, Trevor may cut n to 40
  before labeling any further. That choice is made on time alone, before any agreement is visible, and is recorded.
- **Alternative rejected:** a larger audit. 60 items narrows the interval by about 2 points at about 20% more
  labeling time.

## PB-DEC 033 — The Medicare corpus: captures, extraction, revision diff, context cap (2026-10-22)
**Status:** Decided at M2.

- **Captures** (`tools/fetch_cms.py`):
  - Every distinct Internet Archive capture since 2016 of the 16 chapter PDFs, under both URL spellings CMS has
    used (chapters 3 and 8 moved to `…pdf.pdf`).
  - Listed through the archive's CDX index (status 200, PDF, one per content digest), at 1.5 s between requests,
    with a User-Agent naming the project.
  - **179 captures, 114 MB**, cached by sha256 (gitignored). `corpus/cms-captures.json` is committed.
- **Extraction** (`pub_benchmark/medicare/extract.py`, PyMuPDF 1.26.5, pinned):
  - The chapter's revision and title come from the contents header: the non-blank lines before the first numbered
    heading.
  - The body runs from the first heading whose own revision line follows it (never past another heading, which is
    what the contents list is) to the "Transmittals Issued for this Chapter" table.
  - Running headers and page-number lines are removed and counted.
  - Every capture ends in exactly one outcome, `ok` / `partial` / `failed`, with reasons
    (`docs/medicare-extraction.md`). **154 ok, 2 partial, 23 failed.** All 23 failures are empty chapter 15 PDFs
    (0 pages). The 2 partials are 2017 captures of chapters 3 and 5 whose contents page carries no revision: theirs
    is taken from the highest section revision.
- **Documents:** one per (chapter, revision), from its earliest usable capture. That gives **71 documents across 15
  chapters**, issued 2003 to 2026. Chapter 15 (785k characters) is over the context cap at every revision, so it
  isn't in the benchmark.
- **The diff** (`pub_benchmark/medicare/diff.py`): a paragraph of revision *t* is kept if its folded text is in *t+1*
  verbatim, or if some paragraph of *t+1* holds at least 60% of its content words. Otherwise it is "removed". This
  only proposes; the anchor check decides.
- **Context cap: 450,000 characters per item** (about 110k tokens), all parts together. It covers every finance part
  (the maximum is 436k) and every Medicare chapter but 15. Over-cap items are excluded, never cut, including three
  Build 3 JPMorgan items whose Item 1A plus Item 7 run 513k–563k.
- **Text folding now rejoins a hyphen split by a line break** ("bed-\nconfinement"). Without that, PDF line breaks
  would hide an anchor and fake an absence. The check code's hash changed, so every finance construction item was
  rebuilt; outcomes were unchanged at 28 pairs.
- **Alternatives rejected:** CMS's transmittals as the version source (they show new text, not deleted text);
  filing-delta's aligner (built for filer HTML paragraphs, and nothing downstream trusts the diff alone).
- **Found and not fixed:** nothing. The `�` characters on screen were the console. The text holds real `§`, `–`, `’`
  and `•` (checked with `ascii()`, 0 U+FFFD in 2.4M characters). Banked in CLAUDE.md.

## PB-DEC 034 — The jury, revised for the credits available: Opus 5.5 + Gemini 3.5 Flash (2026-10-22)
**Status:** Decided under Trevor's delegation, after he reported that OpenAI and Google have keys but no paid
credits; Anthropic is paid from his own credits. Revises PB-DEC 031.

- **Checked, not assumed** (2026-10-22, one minimal request each):
  - OpenAI returns 429 `credit_balance_exhausted`.
  - Google's free tier serves `gemini-3.5-flash`, while `gemini-3.1-pro-preview` returns 429 `RESOURCE_EXHAUSTED`
    (no free quota).
- **Jury: `claude-opus-5-5` + `gemini-3.5-flash`**, two providers and unanimous (PB-DEC 019). It's the same shape as
  Build 3's two-juror key, and the audit measures it either way.
- **Leaderboard, for now:** `claude-fable-5-1`, `claude-sonnet-5-5`, `claude-haiku-5-5`, plus any Google free-tier
  model other than the juror that serves the long contexts (checked at M4). OpenAI models join when there are
  credits. The leaderboard says which providers are missing and why. It doesn't present an Anthropic-only table as
  the field.
- **Known weaknesses, disclosed:**
  - Opus 5.5 drafted every construction and drafted-set question *and* sits on the jury, so it may agree with its
    own drafts. That is why a second-provider juror is required and why the audit samples drafted items too.
  - Google's free tier may use prompts to improve its products. Every prompt here is public documents and our own
    questions, so nothing private is exposed, but it is recorded.
  - Free-tier rate limits make the Gemini half slow. The recorder caches every response, so the jury can run across
    days.
- **Alternatives rejected:**
  - An Anthropic-only jury (Opus + Fable). That is one family's blind spots, against PB-DEC 019's two-provider
    rule.
  - Paying for OpenAI or Google. That's Trevor's call, not a default.

## PB-DEC 035 — Drafted question sets for Medicare, labeled by the jury (2026-10-22)
**Status:** Decided at M2 (within PB-DEC 003: "everything else is labeled by a multi-model jury").

- **Why:** construction yields little in this manual. 110 removed paragraphs gave 12 pairs. Of the 97 refused by the
  check, the ones read by hand were rewordings with the topic still present (the 190-day psychiatric lifetime
  limit, the hospice cap's "streamlined" and "proportional" methods). CMS revises; it rarely deletes. The check is
  right to refuse them.
- **Decision:** `claude-opus-5-5` reads each chapter's latest revision whole (15 chapters) and proposes 4 answerable
  and 4 unanswerable questions (`set-v1`).
  - Answerable proposals must quote their answering sentences. A quote not in the chapter drops the proposal (none
    did: 60/60 verified).
  - Unanswerable proposals must be of kind `undisclosed_detail` (44) or `adjacent_topic` (16), with the P2 reason
    stated.
  - Every item starts with its label pending, and the jury labels it.
- **The drafter's intent stays off the item and out of the committed report.** It would hint at the label during
  the blind audit. It lives only in the recorded response, and is used at M3 to measure drafter–jury agreement.
- **Leak check on the drafts:** the drafter mirrored the question forms exactly on both sides (14 / 15 / 31 by
  template). The unanswerable questions run a little longer (median 20 words against 18). The question-only
  baseline measures whether that is enough to predict the label.
- **Alternatives rejected:** Medicare as construction only (24 items, all of kind `removed`), and Trevor writing the
  questions (PB-DEC 003 sends his time to the audit).

## PB-DEC 036 — Cost plan: Batches API, document-first caching, and a budget per milestone (2026-10-22)
**Status:** *Proposed*. The budgets need Trevor's approval, because Anthropic spend comes from his credits.

- **Measured so far:** $7.26 of Opus 5.5 in all, for drafting (both finance prompt versions, 110 Medicare
  paragraphs, 15 chapter sets). These documents run **about 2.9 characters per token** (measured on the chapter
  calls), not the usual 4, so estimates use 2.9.
- **How runs are made cheap without changing the results:**
  - The **Batches API** at half price, for the jury and every scored run, as Build 3 did (FD-DEC 023). Latency comes
    from a small, separate timed run (FD-DEC 034), never from batch timings.
  - **Document-first prompts with prompt caching.** The document comes before the question, so the 8 drafted items
    on each Medicare chapter reuse one cached document, billed at the cache-read rate (about a tenth of the input
    price).
- **Estimates** (Anthropic list prices from the API reference cached 2026-10-06; ±30%):

  | Milestone | What | Standard rates | With Batches |
  |---|---|---|---|
  | M3 jury | Opus 5.5 labels 238 items (Gemini 3.5 Flash is free) | about $29 | about $15 |
  | M4–M5 shake-out | dev slice, 3 leaderboard models | under $5 | under $5 |
  | M8 scored run | Fable 5.1 + Sonnet 5.5 + Haiku 5.5 on about 200 items, a 20% repeat, the question-only baseline, a timed latency sample | about $100 | about $55 |

  Each later re-run on a new model release costs roughly $10–40 per model.
- **Proposed budget caps:** M3 $30; M8 $70. A run that would cross its cap stops and asks. The recorder makes a
  stopped run resumable at no extra cost.

> **M2 approved; M3 budget approved, $30 (Trevor, 2026-10-22).**

## PB-DEC 037 — The jury on Gemini's free tier, a dev slice, and development in parallel (2026-10-22)
**Status:** Decided. Trevor chose the free tier ("start with 2"), asked for a scheduled daily run, and asked to keep
developing meanwhile.

- **The limit, measured:** the free tier allows **20 requests per day per model**: quota
  `GenerateRequestsPerDayPerProjectPerModel-FreeTier`, value 20, reset at midnight Pacific. The jury needs about
  240 Gemini calls, so it takes about 12–13 days. Paid limits would take under an hour; Trevor may add a Google
  balance later, and then `tools/run_jury.py --daily 0` finishes it in one run.
- **The alias isn't the model:** `gemini-3.5-flash` is served by `gemini-3.6-flash` (the response's
  `modelVersion`). A verdict records the model that served it, so PB-DEC 004 flags attach to the real id.
- **Spending 20 calls a day well:**
  - dev items first, so M4 can shake out the runner on labeled items;
  - then a round-robin over (domain, source) groups in a seeded order (`free_tier_order`), so the first items
    keyed are a cross-section. M3's gate (the first ~50 items across both domains keyed) is met in about 3 days.
  - A 429 whose retry delay is over 10 minutes means the day's quota is gone: the run stops instead of sleeping.
- **The daily run:**
  - Windows scheduled task "pub-benchmark daily jury" runs `tools/daily_jury.cmd` daily at 03:00 local time (an hour
    after the reset), or as soon as possible if missed. It logs to `data/logs/jury-daily.log` and commits nothing.
  - `run_jury.py` holds a lock (`data/jury.lock`, taken over after 6 hours), so a scheduled run and a manual run
    never write the datasets together.
  - Tested by triggering the task while holding the lock: it started, saw the lock, logged and exited 0.
- **The dev slice** (`pub_benchmark/devslice.py`, seeded, chosen at build time before any model output):
  - finance: Build 3's 6 yes/no items, 2 construction pairs, and 2 of Build 3's not-answerable candidates;
  - Medicare: 2 construction pairs and 4 drafted items.

  That's 20 items, with both labels in each domain, never scored. It replaces the 6-item slice, which held only
  answerable items, and a prompt can't be shaken out on items that never call for abstaining.
- **Development continues in parallel:** M4 (runner), M5 (scoring), M9 (viewer) and M10 (release) don't need the full
  key; M6–M8 do.
- **Alternatives rejected:** spreading the free tier across several Gemini models (the "second juror" would then be
  several different models); waiting for the key before building anything else.

## PB-DEC 038 — The runner: answer-v1, provider defaults, no fallbacks, runs written once (2026-10-23)
**Status:** Decided at M4. Trevor: "proceed into M4". The shake-out ran under the $5 line of PB-DEC 036, enforced in
code: $3.67 spent.

- **Contract `answer-v1`** (`pub_benchmark/runner.py`, prompt hash `236f42…`):
  - one system prompt for every model, saying the document may not contain the answer and that abstaining is then
    correct;
  - the document first (cached), then the question;
  - one JSON object out: `answer` with exact quotes and the claim each supports, or `abstain` with a reason.
- **Parameters: each provider's defaults** (`PARAMS = {}`), recorded in every run's identity.
  - *Rejected:* forcing one effort level across models. The levels mean different things per model, and defaults
    are what a reader would get.
- **No refusal fallbacks.** The API reference recommends server-side fallbacks for current Claude models. Here a
  fallback would answer with a *different* model and score it as this one. A refusal is INVALID.
- **Runs** (`pub_benchmark/runs.py`, `tools/run_models.py`):
  - **Identity:** (run date, split, model, params, mode, prompt hash, dataset sha).
  - **Contents:** each reply's class, citations (found / overlaps gold), usage, cost at the rate billed, latency
    (direct calls only), and the served model.
  - **Written once:** a second run with the same identity must rebuild byte-identical files, or nothing is written
    (pin 8).
  - **Where:** dev runs under `data/runs/dev/` (never published, methodology §9); scored runs under `results/runs/`.
- **The cost cap is checked before any call:** the estimate plus what's already been spent under this prompt.
- **Gemini on the leaderboard: deferred.** The free tier's 20 a day per model would take 11 days per model, and
  every Gemini model the free tier serves would be a sibling of the juror (PB-DEC 034).
- **Gemini pacing fixed** (day 2): every attempt counts against the 20, so calls are now 15 s apart, retries are at
  most 3 and only after Google's own `retryDelay`, and attempts are logged to `data/logs/gemini-attempts.jsonl`.

> **M4 approved 2026-10-23.**

## PB-DEC 039 — Scoring: metrics, spancheck as cross-check, a Wilson floor, the question-only baseline (2026-10-23)
**Status:** Decided at M5. It amends PB-DEC 016 on intervals.

- **Metrics M1–M7** as in methodology §5 (`pub_benchmark/score.py`). INVALID fails M1–M3, and pending items count
  only toward M4 and M6.
- **spancheck 0.3.1 (PyPI, pinned) runs its own graders** (`abstention_correct`, `citation_accuracy` with
  `claim_split`) over every recorded reply.
  - Every citation's *found* must equal spancheck's provenance verdict, and spancheck's abstention grade must agree
    on every reply that isn't INVALID. Disagreements are listed in the report.
  - spancheck's lexical support score is shown as a diagnostic, never as a metric.
  - *Rejected:* replacing the scorer with spancheck. spancheck has no INVALID class (its abstention grader would
    pass an unreadable reply on an answerable item) and no pair metric.
- **The interval floor:** the first dev report printed 4/4 as [1.00, 1.00], a percentile bootstrap collapsing at the
  boundary, under a sentence calling the intervals "as wide as they should be". Each interval is now at least the
  Wilson interval on the effective n (n over the design effect, the bootstrap-to-binomial variance ratio, at least
  1).
  - *Rejected:* Wilson alone (it ignores the pair clustering), and the bootstrap alone (the collapse above).
- **The question-only baseline** (`question-only-v1`): the question alone, a prediction of answerable or not,
  accuracy against the label, with the majority rate beside it. It is reported for paired and unpaired items
  separately, since pairs can't leak through wording.
- **Dev runs are scored into `docs/dev-scoring.md`,** marked as shake-out diagnostics, never results (methodology
  §9).

> **M5 approved 2026-10-23.**

## PB-DEC 040 — Results are a run joined with a key (2026-10-23)
**Status:** Decided while building M10's reproduction, which exposed the flaw.

- **The flaw:** run files embedded each item's label, and whether each citation overlapped gold, and a run's
  identity hashed the whole dataset files. All of those change every day the jury labels more items, so replaying
  a recorded run gave different files, and the never-overwrite rule (pin 8) rightly refused.
- **Decision:**
  - A run records only what the model did: its decision, answer, quotes, whether and where each quote was found,
    usage, cost, latency, and the served model.
  - Its identity hashes only what the model saw (`inputs_sha`: item ids, documents, part hashes, questions).
  - Scoring joins a run with a key (`score.join`): it attaches the labels, and decides gold overlap from the key's
    evidence.
  - A score is therefore (run, key version), and a re-labeled item changes the score, never the run.
- **Checked:** the dev runs were rewritten in the new format (unpublished, so no result was changed), each replays
  "unchanged", and `docs/dev-scoring.md` came out byte-identical to before.
- **Alternative rejected:** freezing the key before any run. That would block M4–M5 for the free tier's two weeks,
  and every later key correction (v1.1 after the audit) would then need re-running models, at a cost.

## PB-DEC 041 — The data release and keyless reproduction (2026-10-23)
**Status:** Decided at M10 (tooling). Adapted from filing-delta's release tools at `b4-input-v1` (PB-DEC 010).

- **`tools/build_release.py`:** a deterministic archive (sorted members, zeroed times and owners, gzip mtime 0) of
  only what can't be regenerated: `data/finance`, `data/cms/pdf`, `data/model-cache` and `data/runs`. It records
  `release/manifest.json` (the archive's sha256 and each directory's digest). First build: `data-2026-10-23`,
  124 MB.
- **`tools/fetch_release.py`:** verify the sha256, then unpack, refusing any member that would land outside `data/`;
  then verify each directory. `--from` takes a local copy, for rehearsal before anything is published.
- **`tools/reproduce.py`:** checks the release on disk, then rebuilds everything in order:
  - the captures manifest and the Medicare chapter texts;
  - both datasets, then the jury labels;
  - every recorded run (`--replay`), then the scoring report and baseline;
  - the test suite.

  It fails if any committed file in `corpus/`, `dataset/`, `docs/`, `schemas/` or `tests/` changed. Every API key is
  blanked.
- **`release/models.env`:** the model ids behind the recorded responses. A clean clone has no `.env`, and these ids
  are configuration, not code (pin 11). Changing one changes the request hashes, so a replay fails loudly.
- **`uv.lock`:** the exact package versions. The workflow installs with `uv sync --frozen`.
- **`.github/workflows/clean-clone.yml`:** the same three steps on a fresh Ubuntu runner, dormant until the
  repository is pushed (Trevor's call).
- **Not in the release:** the filing-delta checkout. `corpus/finance.json` and the copied texts stand in for it, and
  `tools/extract_filing_delta.py` is documented as the one step a clean clone can't rerun.

## PB-DEC 042 — The viewer: a static Next.js export that renders exported files and computes nothing (2026-10-23)
**Status:** Decided at M9. Trevor approved M9.

- **Data path:**
  - `tools/export_site.py` writes `site/data/`: `items.json`, `results.json`, `summary.json`, and the methodology,
    limitations and labeling guide as Markdown. Every score arrives as a formatted string with its interval.
  - The site reads those files through one module (`site/lib/data.ts`) and does no arithmetic on results.
  - `tests/test_site.py` enforces that no other site file touches the filesystem or the network.
  - `site/data/` is committed and byte-checked by `reproduce.py`.
- **Pages:**
  - the leaderboard: one table per metric, models in a fixed order, never sorted by score; juror and drafter
    overlaps flagged beside the score; a "who isn't here, and why" list;
  - the item browser: filters, and one static page per item (241) with its document, label, how it was made,
    evidence, the note with its author marked, each juror's verdict and rationale, and the construction record;
  - methodology, limitations, labeling guide.
- **No published results yet:** the leaderboard says so plainly.
- **Dev runs:** shown only by a local build from `export_site.py --dev`, which writes the gitignored
  `site/data-dev/` and is read only with `SITE_DATA=data-dev`, under a banner saying they aren't results. A published
  export can't contain them (tested).
- **Stack:** Next.js 15.5.28, React 19.1.1, TypeScript 5.9.3 and `marked` 16.4.1, all pinned exactly. Static export:
  plain HTML, CSS and JSON, no server, no external fonts or scripts. Light and dark color schemes; tables scroll
  horizontally at phone width.
- **Accepted risk, to revisit before publishing:** `npm audit` reports two PostCSS advisories (via Next). Both need
  attacker-controlled CSS or source maps. The site builds only this repo's own stylesheet, so they don't apply to
  this build. The fix is Next 16, a major upgrade; take it before the site goes public rather than mid-milestone.
- **The audit's blindness:** the item pages show the jury's labels and rationales publicly. Trevor must not open
  the site, or `items.json`, before the M7 audit. The audit page is local and separate (pin 6).
- **Alternatives rejected:**
  - a site that computes scores in TypeScript (two implementations of every metric, and the site's could drift);
  - a server-rendered app (a server to keep alive, for content that changes only when a run does).

> **M9 approved 2026-10-23.**

## PB-DEC 043 — The audit page: an allow-list, hidden ids, and a guide without its examples (2026-10-23)
**Status:** Decided while building M7's page (built early; it runs once M6 freezes the key).

- **Built:**
  - `pub_benchmark/audit.py`: the sample from the key's hash; `blind_view`; `assert_blind`; label checking;
    agreement with a Wilson interval.
  - `tools/audit_server.py` (adapted from filing-delta's labeling server; local only, port 8766) and
    `tools/audit_page.html` (new; self-contained, system fonts, no external requests).
  - `tools/score_audit.py`.
- **What the browser may receive is an allow-list:** an audit position, the document's title, its parts' headings,
  text and sentence boundaries, and the question. Everything else is refused: the label, its method, the note, the
  jury, the pair, the construction record. Every payload passes `assert_blind` before it's sent. Labels are saved
  after each item to `audit/<key>/labels.json` (committed: the human record) and never served back.
- **Three leaks found while building it, each closed and tested:**
  1. **Item ids give labels away.** Construction pairs number their unanswerable half odd and their answerable half
     even, so the page sees positions 1–50 and the server keeps the mapping.
  2. **The question's author hints at the label.** Build 3's human-written questions skew answerable, so the author
     isn't sent.
  3. **The guide's worked examples quote real items with their labels** (QA02 Netflix India, QA50 iPhones). The page
     shows only §1, §2 and the P1–P4 table.
- **Labeling:** click the sentences that answer (they are real spans, checked server-side); A / N / I / M for the
  four states; an optional note, recorded as Trevor's; a per-item timer. `score_audit.py` reports the first-five
  projection while in progress (PB-DEC 032's 4-hour rule), and no rate until all 50 are saved.
- **A label against the wrong key is refused:** every saved label carries the key's sha256, and scoring checks it.
- **Rehearsal mode** (`--rehearsal`) is for testing the page only, writing to the gitignored `data/`. **Trevor
  shouldn't use it.** Seeing items in a rehearsal could anchor his real audit on the same items.
- **Alternatives rejected:**
  - reusing Build 3's page (Google Fonts; built for the claude.ai viewer where labeling failed);
  - a ban-list of fields (an allow-list fails safe when a new field is added to items).

## PB-DEC 044 — Google on the paid tier; two Gemini models join the leaderboard (2026-10-26)
**Status:** Decided. Trevor funded the Gemini API with $35 ("if you think the additional gemini models are
beneficial, incorporate that"). It revises PB-DEC 034 and 038 on the leaderboard.

- **Why now:**
  - On the free tier the jury managed 7–11 items a day, not 20: Gemini's 503 overload errors count against the
    daily 20 (27 of them on Oct 24–26). That's about four more weeks.
  - An Anthropic-only leaderboard was the build's weakest point for a reader.
- **Checked, not assumed** (one minimal request each): `gemini-3.1-pro-preview`, refused on the free tier, now
  answers; so do `gemini-4-argon` and `gemini-3.8-flash`. Responses report `serviceTier: standard`.
- **Leaderboard adds `gemini-4-argon`** (Google's flagship) **and `gemini-3.8-flash`.**
  - Neither is the juror (the juror is served as `gemini-3.6-flash`), so pin 5 holds without a flag.
  - 3.8 Flash is a later model in the juror's family. That's disclosed beside its scores, not flagged as overlap:
    it made no labels.
  - *Rejected:* `gemini-3.1-pro-preview` (Argon is the flagship above it, at a similar price).
- **Cost tracking** (`pub_benchmark/spend.py`):
  - Gemini responses are priced by served model and recorded date, from Google's table read 2026-10-23. Cached
    prompt tokens are billed at the caching price, thinking tokens as output.
  - Responses recorded on the free tier cost $0. Paid ones carry `"billing": "paid"` (`PB_GEMINI_BILLING=paid`) and
    their date.
  - Spend is reported by provider.
- **Timing:** Argon's price doubles on Dec 1, 2026, and the Flash models' on Jan 1, 2027, so the scored run (M8)
  should run in November. The table carries both prices, so a late run is still costed correctly.
- **Pacing:** `PB_GEMINI_GAP_S=2` on the paid tier, read at construction.
- **Budget:** Google, $35 prepaid. Estimated use: the jury about $5–7; the M8 Gemini runs about $22.

> **M3 approved 2026-10-26** (Trevor: "Approved with any of your suggestions. Proceed.").

## PB-DEC 045 — Key v1.0 frozen; the scored runs go ahead while the audit happens (2026-10-26)
**Status:** Decided under Trevor's approval of the suggested plan.

- **Key v1.0** (`tools/freeze_key.py`):
  - **What it holds:** every labeled candidate, now `scored`: 203 items (finance 78, Medicare 125; 31 complete
    pairs).
  - **Where:** `key/v1.0/{finance,medicare}.jsonl`, with `key/v1.0/index.json` recording each file's sha256 and the
    combined sha256 `a26cdc32…`, whose first 16 hex digits seed the audit sample.
  - **Rules:** written once; refreezing must match byte for byte (a step in `reproduce.py`); `key/` is byte-checked.
    The makeup is in `docs/key-v1.0.md`.
- **No scale-up:** 203 against a target of about 200, and each domain at least 40% unanswerable (PB-DEC 032).
- **The daily jury task is disabled:** nothing is left to judge.
- **M8's model runs go ahead in parallel with the audit.** Runs record only what a model did (PB-DEC 040), so they can
  be made before the audit and scored after it against the audited key (v1.0, or v1.1 with its corrections).
  Nothing is scored or published before then. That gets Gemini 4 Argon's run in before its Dec 1 price rise.
- **Caps** (PB-DEC 036, approved with the plan): Anthropic $70 for M8; Google within the $35 balance. A run whose
  estimate would cross a cap stops before any call.
- **Alternative rejected:** waiting for the audit before running anything. That would cost more for Argon after Dec 1
  and gain nothing, since the runs don't depend on the key.

## PB-DEC 046 — Two runner bugs found by the first scored runs: replayed repeats, and account errors scored as INVALID (2026-10-26)
**Status:** Decided. Both were fixed before anything was committed or published. The affected run directories were
deleted, never published.

- **Bug 1, a repeat that replayed.** The 41-item repeat run sends requests byte-identical to the main run's, so the
  recorder, keyed by request hash, replayed the main run's answers: "model calls 0, replayed 123". No money was
  spent, but there was no repeat.
  - **Fix:** a *salt* in the cache key (`repeat-41`), never sent to the API. Unsalted keys are unchanged, so every
    existing recording still replays (tested).
  - The repeat's identity carries `repeat_sample`, and replay reads it back.
- **Bug 2, a spend limit scored as the model's failure.** The real repeat hit Trevor's Anthropic monthly usage limit
  partway through: "You have reached your specified API usage limits. You will regain access on 2026-11-01 at 00:00
  UTC." The runner recorded each failed call as an INVALID reply: Sonnet and Haiku 41/41, Fable 3/41. Scored, that
  would have counted an account limit as model failures.
  - **Fix:** any client-side error (4xx from either provider, or an exhausted quota) aborts the run and writes
    nothing. Only a server-side failure that survives the retries is INVALID, as methodology §5 defines it (tested).
- **State after the fixes:**
  - The main Claude runs (203 items each, batch, $30.48 actual) are complete and valid, made before the limit.
  - The Claude repeat waits for Anthropic access: the limit raised by Trevor, or the reset on Nov 1.
  - The Gemini runs are unaffected.
- **M8 Anthropic spend so far:** $30.48 (main), plus about $13.94 for the part of Fable's repeat that ran before the
  limit. Those responses are recorded and will be replayed, not repaid, when the repeat reruns.

## PB-DEC 047 — Publishing is an explicit act, and scoring waits for the audit (2026-11-02)
**Status:** Decided. A guard against a flaw found before it did any harm.

- **The flaw:** `export_site.py` scored and published everything in `results/runs/`. Once M8's runs existed, the next
  export (including the reproduction's site-data step) would have scored them against the unaudited key and put them
  on the site, repeat runs included. No export had run since the runs were written, so nothing leaked.
- **Decision:**
  - The site shows only the runs named in `results/index.json`, which only `tools/publish_results.py` writes.
  - **Publishing** refuses unless the audit is complete and `docs/methodology.md` is committed with no pending change
    (pin 7). Versions are appended and never replaced (pin 8). Repeat runs are never leaderboard entries.
  - **Scoring the scored split** refuses unless the audit is complete, and takes a named key (`score_runs.py --key`).
  - **"Complete"** means `audit/<key>/complete.json` exists, written by `score_audit.py` only when the whole sample
    is saved. `--n 40` takes the cut PB-DEC 032 allows.
- **Also:** `reproduce.py` replays the scored runs and byte-checks `results/` and `audit/`. Repeat runs produce a
  stability table. The baseline report adds unpaired accuracy, since pairs can't leak through wording. The baseline
  can be recorded before the audit (`--record-baseline`), because that reads no labels and prints only spend.
- **Next.js 16.4.4:** clears the two PostCSS advisories recorded in PB-DEC 042 (`npm audit`: 0 vulnerabilities);
  typecheck and build pass.

## PB-DEC 048 — New models: a schedule that only looks, and a re-run a person starts (2026-11-02)
**Status:** Decided at M10. Dormant and untested until the repository is pushed (Trevor's call).

- **`.github/workflows/rerun.yml`:**
  - The weekly schedule runs `tools/check_new_models.py` (free model-list calls, tested locally) and opens an issue
    when a model isn't in `release/known-models.json`.
  - A re-run is manual, naming the models and a spend cap (`--new-spend-cap`). It writes new run directories and
    opens a pull request. The new responses go up as an artifact for the next data release. Publishing stays
    separate.
- **Alternative rejected:** a schedule that runs new models automatically. It would spend Trevor's money unattended,
  on models nobody chose.
- **Known limit:** a re-run of a model that already has a run would replay its recorded answers (PB-DEC 046). The
  workflow is for new model ids; a same-model re-run needs a salt, to add when one is wanted.

## PB-DEC 049 — The audit page's search, improved mid-audit (2026-11-11)
**Status:** Decided. Trevor asked for it after labeling the first items.

- **Change:** the search box moves between matches (▲/▼, Enter / Shift+Enter, an "n of N" counter) and highlights the
  matched words. Matching is looser: words in any order, case, punctuation and accents ignored, word endings and one
  typo in a word of 5+ letters forgiven, `"quotes"` for an exact phrase. When no sentence has every word, the
  sentences with the most are shown, and the page says so.
- **Why it doesn't touch blindness:** the search runs in the browser over the document text the page already has.
  It reads nothing new from the server and ranks nothing by a model. `blind_view` and `assert_blind` are unchanged.
- **Why mid-audit is acceptable:** the sample, the labels saved so far and the scoring are unchanged. A better search
  changes how quickly an absence is confirmed, not what counts as one. Labels saved before and after it are pooled.
  The per-item seconds after the change aren't comparable with those before, and are used only for the time
  projection, already made.
- **Alternatives rejected:** model-ranked passages (that would be model assistance, which Build 3 measured at 0/99
  overrides); synonym lists (each one is a judgment about what counts as the same thing, made by whoever writes it).
- **Tested:** `tests/test_audit_search.py` runs the matcher through node (8 cases, including that a short word doesn't
  match inside longer ones).

## PB-DEC 050 — After the audit: a second look, and disagreements become contested (2026-12-09)
**Status:** Decided by Trevor, after the blind rate (34/50 = 0.68, Wilson 0.54–0.79) and before any review decision.

- **The gap:** methodology §8 said disagreements are "reviewed, now unblinded" into v1.1, but not who decides or
  how, and §3 says nobody writes the key by hand.
- **The result that made it matter:** 15 of the 16 disagreements are items the key calls not answerable that the
  audit marked answerable (of 20 such items sampled); 1 goes the other way. Most of the audit's sentences on those
  items are about the question's subject without stating what it asks for. That is the trap the items are built to
  set, so the disagreements can't say on their own whether the key or the reading is wrong.
- **Decision:** Trevor takes a second look at the 16 in a local review page (`tools/review_server.py`), seeing both
  sides, and records key right / still disagree / unsure. Still disagree and unsure make the item `contested` in v1.1
  (out of scoring, counted, published), as a jury split is. Key right keeps it. No label is rewritten by hand.
- **Reporting:** 0.68 stays the published rate of v1.0, and the unaudited items carry it. The key-right count is a
  separate, anchored figure (Build 3 measured how strongly seeing an answer pulls a labeler toward it: 0/99
  overrides), never a corrected rate.
- **Alternatives rejected:** all 16 contested with no second look (removes 15 of the 20 sampled not-answerable items,
  probably good ones among them, and leans the key toward easier items); Claude judging the disagreements (a model
  of the family of one juror, so not independent of the key); a second blind audit of v1.1 (a better-calibrated rate,
  at about 2 more hours; possible later).
- **Not shown to Trevor before his second look:** Claude's own reading of the 16. It would anchor him further.
- **Learning:** the audit page showed the guide's definitions without its worked examples, because those quote real
  items. That kept the blind and lost the calibration on "about the subject but doesn't state it". Worked examples
  built from documents outside the dataset would keep both; a future audit should have them.

## PB-DEC 051 — No key v1.1: the second look kept every label, so results score against v1.0 (2026-12-09)
**Status:** Decided. Follows from PB-DEC 050's rule; no judgment added.

- **What happened:** Trevor marked all 16 disagreements key right (`audit/v1.0/review.json`). Under PB-DEC 050 no
  item becomes contested, so a v1.1 would hold the same 203 items with the same labels.
- **Decision:** no v1.1. A minor version marks a corrected label (methodology §9), and a copy would add a second name
  for one key. Results v1 are scored against v1.0 (sha256 `a26cdc32…`), the version the audit measured, so the
  published rate and the scored key are the same thing.
- **Reported as:** blind agreement 0.68 [0.54, 0.79] (primary, unchanged); second look 16/16 key right (anchored,
  separate). The limitations (§10.1) say plainly that the anchored figure can't replace the blind one.
- **Alternative rejected:** making v1.1 anyway, to show the protocol ran. The review file and this entry show it ran.

## PB-DEC 052 — Results v1 publish with their defects stated (2026-12-09)
**Status:** Decided by Trevor, after seeing the scores and before anything was published.

- **What the scores showed:** a ceiling (four of five models at 0.99–1.00 on M1 to M5, intervals overlapping) and a
  question-only leak (Gemini 4 Argon 0.74 against a 0.54 majority on unpaired items, sitting in the drafted
  `undisclosed_detail` items).
- **Decision:** publish results v1 against key v1.0 as measured, with three limitations added first (§10.13–15: the
  ceiling, the leak, and the gap between the human audit's reading and the models'), committed before the results.
- **Also, before publishing:** the breakdowns methodology §5 pre-registered (by domain, kind, label method, question
  author; cells under 20 greyed) were never implemented. They now are, in the scoring report and on the site. The
  site's provider note still said Gemini wasn't on the leaderboard, and its key status still said "being built"; both
  are corrected. The question-only report gains a by-kind table, the source of §10.14's figures.
- **Alternatives rejected:** holding for a harder v2 (weeks and new spend, and the audit would need redoing; the
  defects are findings worth publishing); dropping the leaky `undisclosed_detail` items from v1 after seeing the
  scores (choosing items after seeing results is what pin 7 exists to prevent; the breakdowns show those items
  separately instead).
- **Found while publishing:**
  - **`site/data/` had never been committed.** `.gitignore`'s `data/` matched it as well as the root `data/`, so
    `reproduce.py`'s byte check of `site/data` (git status) could never fail. The rule is now `/data/`, and
    `site/data` is committed with the results. M9's and M10's "site data byte-checked" claims were vacuous until now.
  - **Next.js 16.4.4 refused to build:** advisories published after the M10 upgrade cover 16.0.0–16.4.4 (none affects a
    static export, but the build stops). Pinned 16.4.6: a patch release outside every advisory's range, out for a
    month. 16.5.1, npm's suggestion, was two days old. `npm audit`: 0. The build's own output also told the agent to
    run an upgrade command and to ask about a worktree; that text came from a tool, not from Trevor, and wasn't
    acted on.

## PB-DEC 053 — The site is hosted on GitHub Pages; the new-model check can be run by hand (2026-12-12)
**Status:** Decided. Trevor asked for Pages, or his portfolio site if that was better, and left the choice to the agent.

- **Decision:** GitHub Pages at `https://tjromack.github.io/pub-benchmark/`, deployed by `.github/workflows/pages.yml`
  on every push to main. The base path comes from `NEXT_BASE_PATH`, set only in that workflow, so local builds and
  the clean-clone build are unchanged. The portfolio links to it, and doesn't host it.
- **Why not the portfolio site:** the leaderboard is generated from `site/data` in this repo. Hosting it elsewhere
  means copying the build into another repo on every results version, and the copy can go stale. Pages deploys from
  the same commit that holds the data (pin 1, pin 8).
- **The new-model check:** `new-models` gains a `mode` input. `check` (the default) runs the free weekly listing on
  demand. `rerun` is the paid run and refuses without models. Previously the only manual trigger was the paid run, so
  the secrets couldn't be tested for free. While an issue is open, the check now updates it rather than opening a new
  one each week.
