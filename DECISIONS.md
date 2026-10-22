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
