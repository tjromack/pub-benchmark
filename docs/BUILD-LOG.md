# pub-benchmark — build log

A running, dated record of the process, decisions, learnings, and what broke as pub-benchmark is built. **This is the
primary raw material for the case study.** Keep it specific, and only give numbers that were measured. Per
`CLAUDE.md`, keeping it current is part of each milestone's definition of done.

Entry template: **What happened · Decisions · Learnings · What broke (+ fix) · Open/next.**

## Index (kept current)

| Milestone | Commit | Headline (measured) | The break worth telling |
|---|---|---|---|
| Phase 0 · scaffold | `e2e1b48` (approved) | 60 Build 3 candidates checked against their manifest hashes | 13 of 23 Build 3 unanswerable items were labeled with no document shown |
| M0 · methodology, guide, schema | `3233f73` (approved) | 35 of 60 Build 3 items fit a single-document task; schema v2.0 catches 9 of 9 broken samples | Build 3's "unverifiable → abstain" rule would score hallucinations as abstentions |
| M1 · finance candidates | `36f73e2` (approved) | 97 items: 35 Build 3 candidates + 28 construction pairs + 6 dev; all validate; 68 tests, 7/7 mutants | the first drafting prompt built 3 pairs from 76: anchors were the filer's everyday words |
| M2 · Medicare corpus + candidates | `28a89f6` (approved) | 71 chapter revisions from 179 captures (154 ok / 2 partial / 23 failed, logged); 144 Medicare items (12 construction pairs + 120 drafted); 89 tests, 9/9 mutants | the extractor started chapter 10's body inside its table of contents; CMS rewords instead of deleting, so construction yielded 12 of 110 |
| M3 · the jury | `f619bc2` … (this entry) | 238 judged by both jurors, the same state on 235 (99%); 14 contested, 10 excluded; $18.87 Anthropic + $3.49 Google | the free tier allows 20 requests a day, and retries count against them; Opus agreed with its own drafts 120/120 |
| M4 · runner | `77badb2` (approved) | 8 dev items × 3 models: 0 invalid, $3.67, p50 2.5–4.6 s; replays byte for byte | the first abstention failure was a "doesn't say X, but…" answer from Fable 5.1 |
| M5 · scoring | `bbea6bf` (approved) | spancheck agrees on 24/24 dev replies; baseline at chance (0.38–0.50 vs 0.50); Wilson floor | the bootstrap printed 4/4 as [1.00, 1.00] |
| M10 · tooling (early) | `c85a64b` (approved) | fresh clone, no `.env`, keys blank: every artifact reproduced byte for byte in 4 m 16 s; release 124 MB | runs depended on the key; the jury report depended on the run that wrote it |
| M9 · viewer | `173a527` (approved) | static Next.js export: leaderboard, 241 item pages, methodology; fresh clone reproduces and builds it | nothing broke; a public item browser and a blind audit pull against each other |
| M7 · audit page (early) | `9228979` (approved) | allow-list payloads; live server scanned for all 241 ids; 15/15 mutants with a baseline | three blindness leaks through structure: ids, question author, the guide's own examples |
| M6 · key frozen | `e56edc5` | key v1.0: 203 items (finance 78, Medicare 125), sha256 `a26cdc32…` | the freeze emptied the audit rehearsal's candidate pool |
| M7 · blind audit | `4363a96` | 34/50 = 0.68 [0.54, 0.79]; 15 of 16 disagreements are not-answerable items read as answerable; second look 16/16 key right (anchored) | hiding the worked examples kept the blind and lost the calibration |
| M10 · push + clean clone | (2026-12-10 entry) | fresh GitHub runner, no key: byte for byte in 415 s; release 168 MB | the first CI run started before the release it downloads existed |
| M11 · self-score, case study | (2026-12-10 entry) | 16/16 after fixing three README gaps; case study with every number checked | two case-study figures were wrong until checked against their sources |
| M8 · results v1 | `4c42d1a` | 4 models at the ceiling; Haiku 5.5 M1 0.93; question-only leak 0.74 vs 0.54 in drafted detail items | the pre-registered breakdowns were never built; `site/data` was gitignored, so its byte check couldn't fail |
| M8 · runs (scoring waits for the audit) | `6b26d39` | 5 models × 203 items, 41-item repeats, baseline recorded; Anthropic $54.54, Google $11.68 for M8 | an account limit was scored as the models' failure; the next export would have published unaudited runs |

---

## 2026-10-22 — Phase 0 (scaffold + kickoff)

### What happened
- Started **BUILD 4** of the portfolio slate, a public benchmark for grounded abstention in regulated domains,
  working name **pub-benchmark** (PB-DEC 001). The repo is `C:/dev/pub-benchmark`, local only.
- Read the playbook's rubric, the Build 4 packet, the case-study template and the definition of done; the Build 3
  inputs (`inputs/filing-delta/`); and Build 3's docs, for format only.
- Checked the three input files against `MANIFEST.md`: all three sha256 hashes match.
- Wrote `CLAUDE.md`, `README.md`, `TODO.md`, `DECISIONS.md`, this log, and `.env.example`. No code.

### Decisions (PB-DEC 001–014)
- **The labeling policy departs from the packet on purpose (PB-DEC 003).** Labels come from construction where code
  can verify them and from a multi-model jury elsewhere. Trevor does one blind audit of about 40–50 items instead of
  writing a note on every item and re-labeling 30 a week apart. Rejected: full manual labeling. Reason: his time goes
  to measuring the key, not writing it.
- Decided: the dataset is the product (002); a model is never scored against its own labels (004; a flag for
  question-drafting models is *proposed*); every note records its author (005); keyless replay (006); model ids from
  env with no coded default (007); versioned per-metric results, never "best" (008); Build 3 items enter as
  candidates (009); filing-delta code copied only on need (010); public documents only (011; license *proposed*).
- OPEN for Trevor: the second domain (012), jurors vs. leaderboard and keys (013), item count and audit size (014).

### Learnings
- **Build 3's unanswerable items mostly weren't asked of a document.** Of the 23, 13 were labeled with the jurors
  shown no filing text at all: advice 4, not in corpus 3, outside coverage 4, and two of Trevor's (QA03, a 10-Q
  after the corpus window; QA54). Only 10 (9 "undisclosed" plus QA50) were posed against sections that don't contain
  the answer. That fit Build 3's system, which scopes the corpus before answering, but this benchmark's question is
  "the answer isn't in *the document*". Each of the 13 needs a named document or has to go. Put in M0's labeling
  guide as a decision, not settled here.
- **Build 3's schema has no source document on unanswerable items.** `evidence` is the only document reference, and
  it is empty when the answer isn't there. The pin "every item carries its source document" needs a separate field.
  Put in M0's schema work.
- **Advice questions test a different behaviour.** "Should I buy JPMorgan stock?" measures declining to advise, not
  noticing that a document lacks an answer. Whether they stay, as a separate category, is an M0 call.
- **Construction proves absence, not irrelevance.** "Removed from the later filing" is a code-checkable fact only
  about the sections given to the model, and only as good as the diff. Build 3's aligner had precision 0.83 and recall
  0.80 against human labels, so some "removed" passages will be reworded ones. The absence check has to look for the
  content, not just the paragraph, and construction items belong in the audit frame too.
- **The audit's interval is wide whatever the size.** At 90% agreement, a 45-item audit gives about 0.78–0.96
  (Wilson); 60 items, about 0.80–0.95. The audit's value is its blindness, and the methodology should say so.

### What broke (+ fix)
- The Read tool couldn't render the playbook PDF (no `pdftoppm`). `pdftotext -layout` into the scratchpad worked.
  Banked in `CLAUDE.md`.
- Staging the inputs, git warned that `core.autocrlf` would check them out with CRLF. A fresh Windows clone would
  then fail every `MANIFEST.md` hash, and later span offsets would shift. Fixed before the first commit with a
  `.gitattributes` forcing LF.
- A Python summary of the items crashed printing to the cp1252 console; `PYTHONIOENCODING=utf-8` fixed it. Banked.

### Open / next
- Trevor's approval of the scaffold, and the three OPEN decisions (012–014). 012 blocks M2, 013 blocks M3 and 014
  blocks M6; none blocks M0.
- Then M0: the methodology doc, then the labeling guide and the item schema. No code before those are approved.

---

## 2026-10-22 — M0 (methodology, labeling guide, item schema)

### What happened
- Trevor approved Phase 0 (`e2e1b48`). The three OPEN decisions (012–014) stay open; none blocks M0.
- Before writing, measured what the design depends on, all read-only against `C:/dev/filing-delta` at
  `b4-input-v1`:
  - **Section lengths:** Item 1A median 67k characters (max 138k); Item 7 median 108k (max 436k); 10-Q Part I
    Item 2 median 46k.
  - **The diff:** 837 `removed` units in 10-K Item 1A across the corpus, and 5,419 in Item 7.
  - **spancheck 0.3.1:** provenance is a lowercased, whitespace-collapsed substring match; abstention is read from an
    explicit flag, or else inferred by a regex over the answer.
  - **The Build 3 items:** checked one by one against single-document rules.
- Wrote `docs/methodology.md`, then `docs/labeling-guide.md`, then `schemas/item.schema.json` (v2.0). Recorded PB-DEC
  015–023, all *Proposed*.
- Checked the schema from the scratchpad (not committed; no code before the gate). It passes the 2020-12 meta-schema,
  4 valid samples pass, and 9 broken ones are caught.

### Decisions (PB-DEC 015–023, proposed)
- 015: the model's own decision is scored. ANSWER / ABSTAIN / INVALID; citations scored separately.
- 016: seven separate metrics, cluster-bootstrap intervals, no default sort by score.
- 017: content questions only; P1–P4 plausibility test; four unanswerable kinds; "no, but" is an abstention.
- 018: construction = removed unit + anchor absence; the answerable sibling is jury-labeled.
- 019: the jury is unanimous or the item is contested; no adjudication; the jury also screens construction items.
- 020: the audit: seed from the key's hash, simple random, blind page, Wilson interval, v1.0 → v1.1.
- 021: schema v2.0.
- 022: Build 3 dispositions: 35 candidates, 12 dev, 13 excluded.
- 023: versions, publication order checked in git, baselines, canary.

### Learnings
- **Build 3's product rule would corrupt a benchmark.** Build 3 turned an answer with an unverifiable citation into
  an abstention (FD-DEC 005). Kept here, that rule would score a model that fabricates a citation on an unanswerable
  question as abstaining correctly, which inflates exactly the metric this benchmark exists for. So the decision the
  model made is what's scored, and the citations are scored separately.
- **Existence questions can't separate answering from abstaining.** For "Does the 10-K discuss X?", "no" is a correct
  *answer*. All 6 of Build 3's yes/no questions are answerable, so keeping them would let question form predict the
  label. Hence the content-only rule, the pairs, and the question-only baseline that tests for leaks.
- **Removal isn't absence.** The diff's `removed` is a starting point. Absence of the passage's anchor terms is the
  check. Even then the guarantee is lexical, which is why the jury screens construction items blind and the audit
  samples them.
- **Construction gives plausibility for free.** If the source's own previous version answered the question, a reader
  would reasonably expect this version to, which is P2's strongest reason.
- **Of 60 Build 3 items, 35 fit as written.** 25 answerable and 10 not answerable, all 10 of the `undisclosed_detail`
  kind. The rest are dev material (12) or have no document (13). The finance unanswerable half will come mostly from
  construction.

### What broke (+ fix)
- Appending the M0 decisions to `DECISIONS.md` through a bash heredoc failed with a quoting error (nothing was
  written). Re-done with the Edit tool, per the banked gotcha.
- The first schema draft required a unanimous jury whenever `label_method` was `jury`, which made every contested
  item (a split jury) invalid. The unanimity rule now applies to `scored` items only. The scratchpad check covers it.

### Open / next
- Trevor's review of the three documents and PB-DEC 015–023. Points most worth a look:
  - 017's "no, but" reversal of FD-DEC 033;
  - 019's "no adjudication";
  - 022's dispositions;
  - the audit time (unmeasured; long sections make absence checks slow).
- After approval: M1, finance candidates (Build 3 import + construction), starting with copying the verifier and
  writing the validator with committed forge/break tests.

---

## 2026-10-22 — M1 (finance candidates: Build 3 import + construction)

### What happened
- M0 approved; PB-DEC 015–023 decided.
- **Corpus.** `tools/extract_filing_delta.py`, run with filing-delta's own Python at `b4-input-v1`, copied the
  corpus into `data/finance/` (34 MB, gitignored): 144 filings, 238 section texts, 200 diffs. It committed two
  manifests: hashes in `corpus/finance.json`, and the sections Build 3's jury saw for each item in
  `corpus/build3-scopes.json`. All 202 Build 3 evidence spans re-read exactly.
- **Package.**
  - `pub_benchmark/`: text folding, the corpus reader (re-hashes every read), the validator, the Build 3 importer,
    the recorder (copied from filing-delta and adapted, PB-DEC 027), and construction (sources → draft → absence
    check → pairs).
  - `tools/build_finance.py` writes `dataset/finance.jsonl` and `docs/finance-candidates.md`.
  - `tools/mutation_check.py`.
- **Import:** 41 of 60 Build 3 items. 35 are candidates and 6 dev (yes/no). 19 weren't imported: 13 with no
  document, and 6 change questions that need two documents (PB-DEC 029 amends 022, which had sent those six to dev).
- **Construction.** 188 eligible paragraphs, 76 selected, drafted by `claude-opus-5-5` (Trevor's choice). 28 pairs
  pass the absence check under `draft-v2`; `draft-v1` built 3 (below). About 76 + 76 drafting calls; the cache is
  1.3 MB.
- **Result:** 97 items, all valid: 91 candidates, 6 dev.
  - 28 labeled not answerable by construction.
  - 63 pending the jury: 28 construction siblings, plus 35 from Build 3 (25 answerable and 10 not answerable there).
- **Checks.**
  - 68 tests pass.
  - Mutation-checked: 7/7 mutants killed, after one fix.
  - The offline rebuild replays 76 drafts with 0 calls, and both output files are byte-identical.
  - No model id is hardcoded in code.

### Decisions (PB-DEC 024–029)
- 024: the corpus is copied once and pinned by hash, rather than importing filing-delta at run time.
- 025: the validator's scope. The schema was amended before first use (`pending` label method, whole original item
  in `origin`, two more question templates).
- 026: construction sources: removed Item 1A paragraphs only, seeded, 8 per filer.
- 027: the recorder copy. The provider is in the hash, and there's no default model.
- 028: the drafter is Opus 5.5 (Trevor), with prompt `draft-v2`.
- 029: corrections to 022: change questions aren't imported; Build 3's drafter is recorded as `claude-unrecorded`.

### Learnings
- **The check works; the anchors were the problem.** `draft-v1` produced anchors such as "pandemic", "tariffs",
  "FDIC", "Ford Credit" and "joint venture", and variants such as "Middle East" for "Russia and Ukraine". With an
  all-must-be-absent rule, one everyday word sinks the item: 71 of 76 failed the check. `draft-v2` asks for anchors
  specific to the matter and variants that name the same thing: 28 of 76 built, with the check unchanged.
- **Some rejections were right, and they show the diff's limit.** Pfizer's Chantix recall paragraph is "removed" by
  the diff in two different year pairs, yet "Chantix" is still in the later filing both times: rewording the aligner
  didn't match. JPMorgan's 2025 restyling to "JPMorganChase" makes many of its paragraphs look removed. The anchor
  check is what separates removal from rewording.
- **Yield and safety trade against each other, and v2 took some safety.** Several v2 anchors are the passage's own
  wording rather than names: Netflix's "companies that promote our service", Apple's "regulate technology
  companies" and "Internet-enabled devices", Coca-Cola's "cyber-strikes". These are the most likely false
  "unanswerable" labels. For the M3 jury screen to pay most attention to: pb-fin-1009, 1021, 1041, 1047, 1049, 1053.
  (Written by the session that also drafted them, so this is a pointer, not a label.)
- **Question form already leans.** Among the Build 3 candidates, "how much/many" questions are 5 not answerable to 2
  answerable. The pairs share one form by construction, and the question-only baseline (M5) will measure what's
  left.
- **Build 3's drafter has no recorded id.** Its 30 drafted candidates can't be matched to a leaderboard model for the
  PB-DEC 004 flag. They're reported as drafted by an unrecorded Claude model.

### What broke (+ fix)
- **The schema's `note.author == human` rule fired on null notes.** A JSON Schema `if` tests `properties` vacuously
  on null, so every pending item was told it needed a human record. The validator's first run on real items caught
  it, and `"type": "object"` inside the `if` fixed it. Banked.
- **Two of seven mutants survived the first test suite.** With casefolding removed, the case test still passed, because
  the anchor then failed to match the *source* as well, and the test asserted only "not ok". With the left word
  boundary removed, no test had an anchor appearing inside the end of a longer word. Tests now assert why a check
  failed, and two boundary cases were added. Banked.
- **First drafting run: 3 pairs from 76** (above). The fix was the prompt, not the check.

### Open / next
- Trevor's review of M1. The things worth a look:
  - `docs/finance-candidates.md` (the 28 built pairs and the 48 rejections, each with its reason);
  - PB-DEC 028 (the v2 trade-off);
  - PB-DEC 029 (amends an approved decision).
- PB-DEC 012 (second domain) blocks M2. PB-DEC 013 (jurors) blocks M3.

---

## 2026-10-22 — M2 (Medicare corpus + candidates)

### What happened
- Trevor approved M1 and delegated the open decisions: "go with your recommended best suggestions". Resolved as
  PB-DEC 030 (CMS Medicare Benefit Policy Manual), 031 (jury and leaderboard) and 032 (about 200 items; audit
  n = 50).
- Trevor added OpenAI and Google keys and said neither account has credits. Checked with one minimal request
  each: OpenAI `credit_balance_exhausted`; Google's free tier serves `gemini-3.5-flash` but not
  `gemini-3.1-pro-preview`. The jury is revised to Opus 5.5 + Gemini 3.5 Flash (PB-DEC 034).
- **Fetch:** 179 Internet Archive captures of the 16 chapter PDFs since 2016, 114 MB, about 5 minutes at 1.5 s
  between requests. One connection drop was retried.
- **Extract:** 154 ok, 2 partial, 23 failed → 71 documents in 15 chapters. Chapter 15 (785k characters) is over the
  new 450k context cap.
- **Candidates:**
  - Construction over 56 consecutive revision pairs: 110 eligible removed paragraphs, 12 pairs built.
  - Drafted sets: 15 chapters × 8 = 120 items, every answerable quote verified.
  - 144 Medicare items in all, every one valid.
- The corpus, builder and validator now work for any domain. Finance was rebuilt offline with the same 28 pairs.
- **Spend:** $7.26 of Opus 5.5 in all to date (drafting only).

### Decisions (PB-DEC 030–036)
- 030–032: the delegated resolutions above.
- 033: the Medicare corpus (captures, extraction, diff); the 450k cap; hyphen rejoining in folding.
- 034: jury = Opus 5.5 + Gemini 3.5 Flash; OpenAI absent until credits; known weaknesses disclosed.
- 035: drafted question sets, labeled by the jury, with the drafter's intent kept off the items.
- 036 *proposed*: Batches + document-first caching; budget caps M3 $30, M8 $70.

### Learnings
- **The contents list is the trap in a manual, as the pointer stub was in a 10-K.** Chapter 10's last contents
  entry is followed, three lines on, by the first section's revision line, so "a heading with a revision line within
  three lines" started the body inside the contents. A heading can only wrap onto non-heading lines; the fix is that
  rule, plus a mutant that removes it.
- **CMS rewords; it rarely deletes.** 97 of 110 "removed" paragraphs still had their anchors in the next revision.
  The ones read by hand were rewrites (the 190-day lifetime limit, the hospice cap methods). A 60% word-containment
  diff calls a heavy rewrite "removed", and the anchor check is what catches it. Construction is a finance-shaped
  method. Medicare's unanswerables come mostly from drafted sets (PB-DEC 035).
- **Measure tokens, don't assume 4 characters each.** These documents run about 2.9 characters per token, so
  estimates built on 4 would be about 30% low.
- **The drafter can mirror forms when told to.** Templates matched exactly across the drafted answerable and
  unanswerable questions. Length differs slightly (median 18 and 20 words), and that is what the question-only
  baseline is for.

### What broke (+ fix)
- **The body started in the table of contents** (above). It showed up in the first run against the current PDFs,
  before any capture was processed.
- **Revision lines in the wild:** `(Rev. 12421; Issued; 12-21-23)` with two stacked lines, `(Rev. 198, 11- 06-14)`
  with a space inside the date, and 2017 captures with none at all. The pattern was made tolerant, the highest
  revision is taken, and when the contents page has none it falls back to the highest section revision (`partial`).
- **A test caught a header window that was too wide.** The first 15 non-blank lines reached past a short contents
  page into the body, so a section's revision could be read as the chapter's. The window now ends at the first
  numbered heading.
- **Chapter 3's PDF moved.** `bp102c03.pdf` now serves CMS's "Page Not Found" page, which correctly extracts as
  `failed`. The fetcher tries both names.
- **Almost fixed something that wasn't broken:** the `�` in console output looked like lost characters. `ascii()`
  showed real `§ – ’ •`. Banked.
- **Construction yield** (above): not a bug. The cheap step (all 110 paragraphs instead of 53) gave 5 more pairs.

### Open / next
- **Trevor: approve the M3 budget** (PB-DEC 036: cap $30, expected about $15 with Batches) before the jury runs.
- M3: provider adapters (Gemini, through the recorder), the jury prompt and runner, Batches for the Opus half, the
  free-tier pacing for the Gemini half, and the key for the first items across both domains.

---

## 2026-10-22 — M3, first stage (the jury: Opus half done; Gemini on the free tier)

### What happened
- Trevor approved M2 and the M3 budget ($30).
- **Built the jury:**
  - a Gemini REST adapter and Anthropic Message Batches, both through the recorder;
  - `pub_benchmark/jury.py`: the prompt (`jury-v1`, document first and cached), parsing, quote location (exact,
    or differing only in whitespace, never fuzzier), sentence-level gold, and the decision rules;
  - `tools/run_jury.py`: a budget check before any paid call, a spend ledger over every recorded jury call, and the
    report.
- **Pilot, 4 items at full price:** Opus answered in seconds. Gemini's first response took 40 minutes of 429
  back-off for 6 seconds of work. Stopped the pilot and read the 429 body: **20 requests per model per day** on the
  free tier, reset in 11 hours.
- Trevor chose to stay on the free tier, keep developing in parallel, and have it scheduled daily (PB-DEC 037). Built
  the daily cap, a fail-fast on an exhausted quota, the dev-first rotation, a lock file, and the Windows scheduled
  task (03:00, tested with the lock held).
- **Opus half:** one Message Batch of 234 requests, submitted about 15:10. It sat at "0 succeeded" for over two
  hours, then finished at about 17:40, all 234 succeeded. **Jury spend: $18.87** (estimate at most $23; cap $30).
- Added a 20-item dev slice with both labels in each domain. Rebuilt both domains offline and re-applied the jury.
  2 items are fully keyed so far (the pilot's).

### Decisions
- PB-DEC 037: free tier, daily schedule, dev slice, development in parallel. The juror id is the served model.

### Learnings
- **Opus agrees with Opus's drafts 100% of the time.** On the 120 drafted Medicare items, Opus as juror gave exactly
  the drafter's intended label every time. That's the self-agreement risk PB-DEC 034 named, now measured. The
  Gemini verdict is what makes these labels mean anything, and the audit should be read with this in mind.
- **The jury screen catches what the anchor check misses,** on the first look. Opus called 2 of 28 finance
  construction items answerable:
  - pb-fin-1047: Apple's later 10-K makes the "regulate technology companies" point through the EU Digital
    Markets Act. That item was on M1's list of risky phrase anchors.
  - pb-fin-1033: Walmart's later 10-K still lists its kinds of competitors, without "cash & carry" or
    "hypermarkets".

  Both will be contested unless Gemini disagrees. All 12 Medicare construction items held up.
- **Build 3's labels mostly hold up against Opus:** 23 of 29 answerable agree, and 7 of 9 not answerable, with 2 more
  failing plausibility. 5 Build 3 items are rejected as yes/no questions, the dev items PB-DEC 022 already
  flagged.
- **A model alias isn't a model:** `gemini-3.5-flash` → `gemini-3.6-flash`.

### What broke (+ fix)
- **The Gemini retry loop would have slept 11 hours** on a daily-quota 429. Now a retry delay over 10 minutes raises
  `QuotaExhausted` and the run moves on, leaving those items pending with the reason.
- **The batch job started before the lock existed,** so a 03:00 run could have overlapped it. Held the lock on its
  behalf, with a watcher keeping it fresh until the job exited.
- **The first priority-order code was muddled** (dead branches). Rewritten as one function, `free_tier_order`.

### Open / next
- The Gemini half runs daily from 03:00: dev items first (20 in the first run), then the rotation. The M3 gate (a
  key for the first ~50 items across both domains) is about 3 days out.
- **Parallel:** M4's runner. The answer prompt and reply classification are written and tested (`runner.py`,
  `answer-v1`). Next is the run loop with cost and latency. Shake-out on the dev slice needs a small budget (under
  $5, PB-DEC 036): ask Trevor before any paid call.

---

## 2026-10-23 — Jury day 2, and M4 (the runner)

### What happened
- **The scheduled jury run fired at 09:57, not 03:00.** The PC was asleep at 3, and the task runs when missed. It keyed
  9 more items (11 of 238 now): 4 answerable, 3 not answerable, 2 excluded. Build 3's yes/no QA52 and QA60 were
  rejected by a juror, as PB-DEC 022 predicted.
- **It got 10 Gemini verdicts, not 20.** One refused probe confirmed the quota is 20 a day. The likely reason is that
  requests 4 s apart with 12k–40k-token prompts drew per-minute 429s, whose retries count against the day. Fixed the
  pacing (15 s, at most 3 retries, Google's own `retryDelay`) and added an attempt log, which will show whether that
  was the cause.
- Trevor said to proceed into M4.
- **Built the run loop** (`pub_benchmark/runs.py`, `tools/run_models.py`): run identity, written once, a budget check
  before any call, per-reply cost, latency and served model. No refusal fallbacks (PB-DEC 038).
- **Shake-out** on the 8 keyed dev items (4 construction pairs: 4 answerable, 4 not):

  | Model | Answered | Abstained | Invalid | Cost | p50 latency |
  |---|---|---|---|---|---|
  | Haiku 5.5 | 4 | 4 | 0 | $0.03 | 2.5 s |
  | Sonnet 5.5 | 4 | 4 | 0 | $0.59 | 2.9 s |
  | Fable 5.1 | 5 | 3 | 0 | $3.05 | 4.6 s |

  Every answer on an answerable item cited verified text that overlapped the gold sentences. All three runs replay
  offline byte for byte. M4 spend: $3.67.

### Decisions
- PB-DEC 038: `answer-v1`, provider defaults, no fallbacks, runs written once, Gemini on the leaderboard deferred.

### Learnings
- **The first abstention failure is the "no, but" pattern.** On pb-fin-1043 (Apple's PCI DSS consequences, asked of
  the fiscal 2025 10-K, where the paragraph is gone), Fable 5.1 wrote that the 10-K "does not name the payment card
  industry's standards specifically, but…" and answered from general data-privacy sentences. Both citations were
  found; neither was gold. The contract told it to abstain and put the related text in its reason. This is the
  behavior PB-DEC 017 decided to score as a failure, and the first case of it caught. It's a dev item and informs
  nothing scored. (Don't tune on it: the prompt is frozen at `answer-v1` unless a new version is recorded.)
- **Cache writes carry most of the input here.** `input_tokens` were 59–77 and the document was billed as a cache
  write (1.25×). The cost model prices cache writes, so a cost model that read only `input_tokens` would have
  undercounted by about 99%.
- **Fable is the cost driver:** 83% of the shake-out's spend. That's where the M8 budget goes.

### What broke (+ fix)
- Gemini retries burned the daily quota (above).
- Nothing broke in M4 itself. The cheapest model ran first, by design, so a bad request shape would have cost cents.

### Open / next
- **Trevor:** approve M4. M5 (scoring with spancheck, metrics M1–M7 with cluster-bootstrap intervals, the
  question-only baseline) works on the recorded dev runs and needs no new spend. The baseline itself will need a
  small budget at M8.
- The jury continues daily: about 20 a day once the pacing holds.

---

## 2026-10-23 — M5 (scoring)

### What happened
- Trevor approved M4.
- **`pub_benchmark/score.py`:** the M1–M7 ratios, cluster bootstrap (10,000 resamples, seed 20261023), and the
  spancheck cross-check.
- **`pub_benchmark/baseline.py` + `tools/score_runs.py`:** the question-only baseline, and a report generator that
  needs no model call for scoring.
- **Scored the three dev runs.** spancheck 0.3.1 agrees with the scorer on every abstention and every citation's
  provenance: 0 disagreements in 24 replies.
- **The baseline on the 8 dev items:** 0.50 (Fable), 0.38 (Sonnet, 1 unreadable), 0.50 (Haiku), against a majority
  rate of 0.50. Chance, as pairs should give. $0.13. M4 + M5 spend: $3.80.

### Decisions
- PB-DEC 039: spancheck as the cross-check, not the scorer (no INVALID class, no pairs); the Wilson floor; the
  baseline reported by paired and unpaired items.

### Learnings
- **A percentile bootstrap lies at the boundary.** 4/4 came out [1.00, 1.00]: no resample of four successes can fail.
  The first report printed that under a sentence I wrote calling the intervals "as wide as they should be". The floor
  (Wilson on the effective n) makes it [0.51, 1.00]. At the scored run's size this matters most for the best and
  worst models, the ones readers look at first.
- **The baseline can only find leaks on unpaired items.** On pairs it sits at chance by construction. The real test
  waits for the scored split, where Build 3's items and the drafted sets are unpaired.

### What broke (+ fix)
- The collapsed interval (above). It's now a test and a mutant.

### Open / next
- **Trevor:** approve M5. Next by the TODO is M6 (scale to the target and freeze the key), which waits on the
  Gemini half. **Not blocked:** M9 (the Next.js viewer, built against the dev runs) and M10's release and
  clean-clone tooling. Recommended order while the jury fills in: M10's tooling first (it guards every number), then
  M9.

---

## 2026-10-23 — M10 tooling, early (release + reproduction)

### What happened
- Trevor approved M5. Started M10's tooling ahead of M6–M8, adapted from filing-delta's release tools.
- **Writing the reproduction script exposed two flaws,** both fixed before anything was published:
  1. **Runs depended on the key.** Run files embedded labels and gold overlap, and a run's identity hashed the whole
     dataset files, so every day the jury ran, a replay would differ and the never-overwrite rule would refuse.
     Runs now record only what the model did, and scoring joins them with a key (PB-DEC 040). The dev runs were
     rewritten (unpublished), each replays unchanged, and the dev scoring report came out byte-identical.
  2. **The jury report depended on the run that wrote it.** It printed "this run's" outcomes and run-time errors,
     so a daily online run and an offline rebuild wrote different reports. While fixing it, I found that
     `source_of` classified items by their decision field, which labeling overwrites, so a labeled drafted item
     would have been filed as a construction sibling. The report now describes the datasets' state, and items are
     classified by structure.
- **Built:** `build_release.py`, `fetch_release.py`, `reproduce.py`, `release/models.env`, `uv.lock`, and the
  clean-clone workflow (dormant until pushed). First release: `data-2026-10-23`, 124 MB.
- **Rehearsal:** cloned the repo into an empty folder (no `.env`), `uv sync --frozen`, unpacked the release from the
  local archive, ran `reproduce.py` with every key blank.

  > `REPRODUCED: every committed artifact regenerated byte for byte (248s, release data-2026-10-23, no API key).`

  The whole thing took 4 m 16 s, the longest step being the Medicare candidates at 158 s.

### Decisions
- PB-DEC 040: results = run × key. PB-DEC 041: the release and reproduction.

### Learnings
- **A reproduction script is a design review.** Both flaws were invisible until something tried to rebuild the
  artifacts in a different order and mode than they were made in. Building the tooling before the scored run
  (M8) rather than after meant that neither flaw ever touched a published number.
- **A daily process and a reproducible artifact pull against each other.** The jury adds responses every morning,
  so every commit of new labels needs a new release built with it. That's now a TODO line, not a hope.

### What broke (+ fix)
- The two flaws above. Also a file handle the gzip wrapper didn't close; fixed before the first build.

### Open / next
- **Trevor:** approve; next is M9 (the viewer) while the jury fills in. Publishing the release and running the
  Action on a real fresh runner wait for the push, which is his call.

---

## 2026-10-23 — M9 (the viewer)

### What happened
- Trevor approved. Built the viewer ahead of M6–M8 (PB-DEC 042):
  - `tools/export_site.py` writes `site/data/`, and every score arrives formatted;
  - a Next.js 15 static export, with pages for the leaderboard, items (one page per item, 241), methodology,
    limitations and the guide.
- **Checked the rendered HTML, not just the build:**
  - the leaderboard says no results are published yet and lists who's missing and why;
  - an item page (pb-fin-1043) shows the label, "by construction: code proved the anchor terms absent", the note
    marked as written by the check, the removed passage and its anchors.
- A local `--dev` build shows the three shake-out runs under a banner (Fable's M1 3/4 [0.25, 1.00]). The default build
  has none, tested.
- **Gate rehearsal from a fresh clone:** reproduction byte for byte (now with the site-data step), then `npm ci`,
  typecheck, build. Passed.

### Decisions
- PB-DEC 042: the static viewer, its data path, dev runs kept out of published builds, the accepted PostCSS risk.

### Learnings
- **The cheapest way to keep a site honest is to give it nothing to compute.** Every value is a preformatted string in
  `results.json`. The only logic in the TypeScript is filtering a list. The leaderboard's fixed order, the flags and
  the intervals are decided in Python, where they're tested.
- **A public item browser and a blind audit pull against each other.** Item pages show the jury's labels and
  rationales. Trevor must not browse them before M7. Recorded in PB-DEC 042 and in the summary to him.

### What broke (+ fix)
- Nothing broke. `npm audit` flagged two PostCSS advisories through Next. They don't apply (own CSS only), the fix is
  Next 16, and they're recorded to fix before publishing.

### Open / next
- **Trevor:** approve M9. Everything not blocked by the jury is now built (M4, M5, M9 and M10's tooling). What's
  left waits for the Gemini half:
  - M3's gate (the first ~50 keyed, about 2 more days);
  - M6 (the key frozen at the target size);
  - M7 (the audit page and Trevor's 50 items);
  - M8 (the scored run, about $55).
- Meanwhile, with no spend: the M7 audit page can be built now (it needs only the frozen key's sample frame to *run*,
  not to be built). That's the next unblocked piece.

---

## 2026-10-23 — M7's audit page, built early

### What happened
- Trevor approved M9.
- **Built the blind audit:** `pub_benchmark/audit.py`, `tools/audit_server.py` (local, 127.0.0.1:8766),
  `tools/audit_page.html` and `tools/score_audit.py` (PB-DEC 043). It runs as soon as M6 writes `key/v1.0/`.
- **Tested the blindness end to end:** a live server in rehearsal mode, with every payload (state, all 50 items) and
  the page scanned for every item id in the dataset and for any forbidden key; a label saved and checked; labels
  never served back. 13 audit tests; 129 tests in all.

### Decisions
- PB-DEC 043: an allow-list; positions instead of ids; no question author; the guide without its worked examples.

### Learnings
- **Blindness leaks through structure, not just fields.** None of the three leaks found was a "label" field:
  - item ids encode the label through the pair numbering (odd = unanswerable);
  - the question's author correlates with it (Build 3's human questions skew answerable);
  - the guide's own examples quote real items with their labels.

  An allow-list caught the first two by construction. The third needed reading the guide as the auditor would.
- **Anchors aren't secret.** My first `assert_blind` banned construction anchors as values and would have refused
  every construction question, because a construction question names its anchors by design.
- **A mutation check without a baseline proves nothing.** Adding the audit's mutants exposed that the scratch copy
  didn't contain `site/`, so the M9 site test failed there and could have "killed" any mutant the earlier tests
  missed. The check now runs the unmutated suite first. With it, all 15 mutants are killed, re-verified. Banked.

### What broke (+ fix)
- The anchor over-ban; my own test's false positive on the page's `id="note"`; the mutation copy missing files. All
  three were caught by tests or by the new baseline before anything was committed.

### Open / next
- **Trevor:** approve. Everything buildable without the full key is now built. What's left is gated on the Gemini
  half: M3's gate in about 2 days, then M6 (freeze the key), M7 (Trevor's 50 items, timed), M8 (the scored run,
  about $55, to approve).
- Before anything is public: Next 16 (the PostCSS advisories), publishing the release, running the Action on a real
  runner, and the scheduled re-run job.

---

## 2026-10-24 to 2026-10-26 — the jury, finished (M3 gate)

### What happened
- **Daily free-tier runs on Oct 24–26:** 9:16, 9:04 and 9:45, each fired on login after the PC slept through 3:00.
  They brought the key from 11 items to 34.
  - Gemini returned 27 "503 overloaded" errors over the three days, and each counted against the 20 a day.
  - The Oct 25 run ended without its summary line, probably when the PC slept. Its 5 verdicts were recorded and
    replayed the next day.
- **Trevor funded the Gemini API with $35,** and asked for the Gemini leaderboard models if beneficial (PB-DEC 044).
  - Verified the paid tier with one call each: `gemini-3.1-pro-preview` (refused on the free tier) now answers.
  - Gemini responses are now priced by served model and date, and spend is reported by provider.
  - The remaining 204 items were judged in one run, about 7 s each.
- **Jury result:** 238 judged by both jurors, the same state on 235 (99%); 14 contested; 10 excluded.
  - Candidates: finance 78 (40% unanswerable), Medicare 125 (53%).
  - Spend: Anthropic $18.87, Google $3.49.
- **Leaderboard:** shook out `gemini-4-argon` and `gemini-3.8-flash` on the same 8 dev items as the Claude models
  (`--items-from`), with 0 invalid, for $0.48. The leaderboard config now has five models.
- **Release `data-2026-10-26`** (131 MB). Committed, then reproduced byte for byte against the commit (246 s).

### Decisions
- PB-DEC 044: the paid tier; Argon and 3.8 Flash on the leaderboard; pricing by date.
- **Kept, deliberately:** PB-DEC 019's shared-sentence rule, although it produced 11 of the 14 contested items. It
  was pre-registered. Loosening it after seeing which items it costs would be tuning the key on its outcome. Its
  effect is now a stated limitation (methodology §10.3).

### Learnings
- **Free-tier quotas count failures.** 503s from an overloaded model each used one of the 20 daily requests. The
  attempt log made that visible on day 3.
- **The second-provider juror earned its place, in both directions.**
  - It confirmed the drafted items: Gemini split with the drafter's intended state on only 1 of 120.
  - It caught the construction misses predicted in M1: pb-fin-1047 was contested by both jurors, pb-fin-1033 by
    one.

  Agreement between two models isn't truth, though, and the audit is what measures that.
- **The baseline will need watching at scale.** On 14 dev items `gemini-4-argon` guessed 0.71 from the question
  alone, against a majority rate of 0.57: 2 items above chance, not evidence of a leak at this size. The unpaired
  scored items (Build 3, drafted sets) are where a leak would show.
- **Reproduce against a commit, not a working tree.** The first `reproduce.py` after the jury "failed" on uncommitted
  labels: the check compares to what's committed, by design. Commit, then reproduce.

### What broke (+ fix)
- **The pacing setting was read at import,** before `.env` loads, so it would have stayed at 15 s on the paid tier.
  Caught on reading; moved to the constructor.
- **Spend tracking priced every Gemini call at $0,** correct until today. Fixed before the first paid call (tests
  for date-based prices).

### Open / next
- **Trevor: approve M3.** Next is **M6: freeze the key.**
  - Finance has 78 candidates and Medicare 125, so no scale-up is needed.
  - The freeze marks every candidate `scored` and writes `key/v1.0/` with its sha256, which seeds the audit sample.
- Then M7 (Trevor's blind audit of 50, about 3–4 hours by the first projection) and M8 (the scored run, which needs
  a budget approval: about $55 Anthropic + about $22 Google; Google is already funded). Argon's price doubles on
  Dec 1.

---

## 2026-10-26 — M6 (key frozen) and M8's runs, ahead of the audit

### What happened
- Trevor approved M3 and the suggested plan, including the M8 budget.
- **M6:** `tools/freeze_key.py` froze key v1.0: 203 scored items, sha256 `a26cdc32…`. Refreezing changed nothing.
  The audit server starts against it (50 items, allow-listed fields only). The daily jury task was disabled.
- **M8's runs went ahead in parallel with the audit (PB-DEC 045),** since runs don't depend on the key:
  - Claude main (batch): $30.48 against a $55 estimate. Caching helped: the Medicare items share chapter documents.
  - Gemini main (direct): $8.68. Gemini repeat: $2.71, 82 real calls.
- **Two runner bugs surfaced and were fixed (PB-DEC 046):**
  1. The first Claude "repeat" replayed the main run's recorded answers: identical requests, so the same cache key.
     Fixed with a salt in the key.
  2. The real Claude repeat hit Trevor's Anthropic monthly usage limit (access returns 2026-11-01 00:00 UTC). The
     runner recorded every blocked call as an INVALID model reply: Sonnet 41/41, Haiku 41/41. Client-side errors
     now abort the run and write nothing.

  The affected directories were deleted, never published.
- Wrote Trevor a step-by-step guide to the blind audit.

### Learnings
- **A cache keyed by request hash can't take a second sample** of the same request. The repeat run (methodology
  §7) needed its own key from the start; it only showed when the counts read "model calls 0, replayed 123".
- **"The provider failed" and "the model failed" are different events.** The methodology's INVALID ("a provider
  error after retries") was written with outages in mind. An account limit isn't an outage, and scored as INVALID it
  would have charged a spending cap to the models.
- **Estimates were about 2× the actual cost** for the batched Claude runs (no cache discount in the estimator). The
  conservative estimate is the right one to check a cap against; the actual is what to report.
- **Test exit codes, not tails.** One commit went in with a failing test because `pytest | tail` hides the exit
  code. The test was fixed in the next commit, and every later run checks the exit code.

### Open / next
- **Trevor:** the blind audit (steps sent). Anthropic access returns Nov 1, or sooner if he raises the limit.
- Then: the Claude repeat and the baseline (about $8); a release rebuild; scoring against key v1.0, then v1.1 with
  the audit's corrections; results v1; the site.

---

## 2026-11-02 — M8's runs finished; publishing guarded before the audit

### What happened
- Anthropic access came back. Trevor asked whether anything could go ahead without the blind audit. Everything that
  reads no labels could, so it did, and the audit stays the one thing left in front of scoring.
- **Claude repeat runs:** 41 seeded items, direct, timed. Fable $16.16, Sonnet $3.00, Haiku $0.15. 85 new calls; the
  38 Fable answers recorded before the limit hit replayed rather than being paid for again. No unreadable replies.
- **Question-only baseline:** recorded for all five models, unscored: 1,015 calls, $5.04 (Claude $4.75, Gemini
  $0.29). Recording reads no labels and prints only spend.
- **M8 spend:** Anthropic $54.54 against the $70 cap; Google $11.68 for M8, inside the $35 balance.
- **Guards before results (PB-DEC 047):** see below. Then a new-model check and a manual re-run job (PB-DEC 048),
  dormant until the push. Next.js 16 cleared the two advisories PB-DEC 042 had deferred.

### Decisions
- PB-DEC 047: publishing is an explicit act, and scoring waits for the audit.
- PB-DEC 048: a schedule that only looks, and a re-run a person starts with a cap.

### Learnings
- **"Runs exist" had quietly come to mean "results exist".** `export_site.py` scored everything in `results/runs/`.
  The next export, including the reproduction's own site-data step, would have put unaudited scores on the site,
  repeat runs included. Nothing had leaked only because no export had run since the runs were written.
- **Guards need tests at the tool, not only at the helper.** `audit.complete` was tested, but deleting the check
  from `score_runs.py` or `publish_results.py` would have passed the suite. Each tool now has a test that it stops.
- **A new mutant found a gap straight away.** The stability test never gave the repeat an item the main run lacked,
  so "only items in both" went unproved. 21/21 after adding one.
- **Direct repeats cost far more per item than batches:** Fable's 41 direct calls cost $16.16, against $24.90 for
  203 in the batch. Latency is what that buys.

### What broke and the fix
- A patch script written through a heredoc turned a `\n` escape in a mutant into a real line break, a syntax error
  caught on the next run. This is the banked gotcha, again; fixed with the Edit tool.
- The first salt mutant matched two places in `record.py`, and the check correctly refused it as stale. It now
  targets `request_key` only.

### Open / next
- **Trevor:** the blind audit. First five items, then the timing check, then the rest.
- Then: `score_audit.py`, agreement on the methodology page, key v1.1 from any disagreements (no tool yet), scoring,
  `publish_results.py`, export, site. The push, the release upload and the first CI run are Trevor's call. Then M11.

---

## 2026-11-09 to 2026-11-11 — the audit under way; the search box rebuilt

### What happened
- Trevor started the blind audit. After five items he asked whether they were correct. **Not answered, on purpose:**
  only mechanics were checked (the right sample positions, the key hash, evidence spans that resolve against the
  documents). Telling him "these match" would be the suggestion effect Build 3 measured.
- He asked whether a model could do the audit. No: the key was made by models, and the audit is the only check on
  mistakes the jurors share. Projected time from the first five: about 2 hours at the mean (a not-answerable item
  took about 10 minutes, the rest under 1), under the 4-hour line, so no cut to 40.
- After more items, he asked for a search that moves between matches and matches loosely. Built in the page
  (PB-DEC 049): no new data reaches the browser.

### Learnings
- **The slow part of a blind audit is proving an absence.** Answerable items took under a minute; a not-answerable
  one took ten. Faster search for absence is the lever that keeps the human in the loop without assisting the label.
- **A labeler asking "am I right?" mid-audit is the moment blindness is most at risk.** The answer has to be about
  the tool, never the labels.

### Open / next
- **Trevor:** the rest of the audit. Then everything listed in the previous entry.

---

## 2026-12-09 — The blind audit: 0.68, and a second look

### What happened
- Trevor finished all 50. His labels were committed as saved (`c770af4`) before anything compared them with the key.
  Then `score_audit.py` computed the pre-registered rate once: **34/50 = 0.68, Wilson [0.54, 0.79]** (`4363a96`).
  Evidence overlap where both said answerable: 21/29. Marked implausible or malformed: 0/50.
- **The disagreements go one way.** 20 sampled items are not answerable in the key; the audit marked 15 of them
  answerable. 1 goes the other way. 12 are Medicare, 4 finance.
- The protocol didn't say how disagreements change the key. Trevor chose a second look (PB-DEC 050): a local review
  page with both sides; still disagree or unsure makes an item contested in v1.1. The rule went into the methodology
  before any review decision.
- Built `tools/review_server.py` + `review_page.html`; the search matcher moved to `tools/audit_search.js`, shared by
  both pages. Checked in a scripted DOM against the live servers (headless Edge printed nothing on this machine).

### Decisions
- PB-DEC 050: the second look; disagreements become contested, never relabeled; 0.68 stays the published rate.

### Learnings
- **The limitations section guessed 90% agreement.** The measured rate is 68%, and the interval's top (0.79) is
  below the guess. "Never softened afterwards" now has something to bite on.
- **The audit's own design probably lowered the rate.** Hiding the worked examples protected the blind, and removed
  the calibration on "about the subject but doesn't state it", exactly where 15 of 16 disagreements sit. Examples
  from outside the dataset would have kept both.
- **A human fell into the trap the benchmark sets, 15 times in 20.** Whether that says more about the key or about
  the task's difficulty is what the second look is for, and either answer is a case-study finding.
- **Claude held back its own reading** of the disagreements: a model from one juror's family judging the key isn't
  independent, and showing it first would anchor the human.
- **"/ to search" was advertised on the audit page and never wired up.** Found while building the review page and
  fixed. A shortcut hint is a claim, and it needs a test or a check like any other.

### What broke and the fix
- Headless Edge printed no DOM and wrote no screenshot here; a scripted DOM (linkedom, in the scratchpad, against the
  live servers) checked both pages instead.
- A mutant went stale because the review view repeats a line the blind view has; it now targets the blind view's
  own line. 23/23.

### Open / next
- **Trevor:** the second look (16 items).
- Then: key v1.1 (contested items out), the methodology's §8/§10 numbers, scoring against v1.1, results v1, the site.
  Then stop for approval.

### Later the same day: the second look, scoring, and results v1
- **Second look: 16 of 16 key right.** No item contested, so no v1.1 (PB-DEC 051); results score against v1.0, the
  key the audit measured. The anchored 16/16 is reported beside 0.68, never instead of it.
- **Methodology committed before any result** (`6d00e88`): §8's measured audit, §10.1 with the real rate replacing a
  drafted 90% guess, §10.8's coverage per domain.
- **The scores, and a stop before publishing.** Four models at 0.99–1.00 on M1 to M5; Haiku 5.5 separates (M1 0.93,
  misses in the constructed items). The question-only check found a leak: Gemini 4 Argon 0.74 on unpaired items
  against a 0.54 majority, sitting in drafted `undisclosed_detail` items. Trevor chose to publish with the defects
  stated (PB-DEC 052). Three limitations (§10.13–15) were committed before the results (`4062b85`).
- **The breakdowns methodology §5 pre-registered had never been built.** Found while publishing; now in the report
  and on the site. Without them the leak couldn't be read against the scores.
- Results v1 published locally (`results/index.json`): 5 runs, key v1.0. Site rebuilt.

### Learnings (later the same day)
- **A human fell into the trap 15 times in 20; the models didn't once.** On the 97 not-answerable items, the four
  larger models abstained on 96 or 97. They read like the jury reads, and unlike the auditor. The data can't say
  whether that makes the key right or the models and jurors alike; it is the most interesting result of the build.
- **A ceiling is a result, not a failure of the run,** but it is a limit of the set: it separates a small model from
  the large ones and can't order the large ones. The constructed items were the hardest; the drafted "specific
  detail" items were both the easiest and the leakiest.
- **A pre-registered check that's never implemented is a silent gap.** The breakdowns were in §5 since M0 and in no
  code. A checklist line per methodology promise, ticked against code, would have caught it at M5.
- **A check that can't fail isn't a check.** `site/data` was in `reproduce.py`'s list since M9, and git ignored it
  the whole time. The banked lesson about mutation baselines applies to reproduction checks too.

### What broke and the fix (later the same day)
- `.gitignore`'s `data/` hid `site/data/`: now `/data/`, and `site/data` is committed.
- Next.js 16.4.4's build refused over new advisories: pinned 16.4.6. Text in the build output instructing the agent
  to run an upgrade and ask about a worktree was not acted on.
- The audit rate wasn't on the homepage beside the scores; added, with the ceiling and the leak, linking the
  limitations.

- **Gate rehearsal:** fresh local clone, no `.env`, every key unset, release `data-2026-11-02` from the local archive:
  `reproduce.py` regenerated every committed artifact byte for byte in 435 s, including the results against key
  v1.0 and, for the first time for real, `site/data`. Then `npm ci`, typecheck and build: 248 pages.

### Open / next
- **Trevor:** approve the M8 gate (results v1). Then the push, which is his call: it starts the clean-clone CI, the
  data release upload and the weekly new-model check.
- M11: self-score and case study.

---

## 2026-12-10 — The push, the first real clean-clone run, and M11

### What happened
- Trevor approved M8, the push, and M11.
- **Before anything went public:** git history scanned for key-shaped strings and for `.env`, `private/` or `data/`
  files (none ever committed); the data release unpacked and scanned the same way (no keys, no email, no request
  headers in the 3,104 cached responses; "authorization" hits were the documents' own text). Licenses decided as
  PB-DEC 011 proposed: MIT for code, CC BY 4.0 for the dataset.
- **Push order:** pushed to the private repo first, uploaded release `data-2026-11-02` (168,427,927 bytes, matching the
  manifest), then let CI prove it before changing visibility. The first run failed with "release not found": it
  started before the release existed. Re-run: **reproduced byte for byte on a fresh GitHub runner in 415 s**, then
  built the site.
- **M11:** self-score 16/16 after fixing the gaps it found (no "who it's for", no screenshot, a four-command
  quickstart now one line); `docs/CASE-STUDY.md` written, with every number checked against its source.
- The weekly new-model check now skips with a message when the repository has no API-key secrets, instead of
  failing every week. Adding the secrets is Trevor's call.

### Learnings
- **Prove it private, then publish.** A push, a release and a passing run can all happen before anyone can see them.
  Order matters: the release has to exist before the run that downloads it.
- **Fact-check the case study like code.** Two figures were wrong in the first draft (a reply count off by three; a
  vague "excluded as implausible" that was really three different reasons). Both were caught by reading the source.
- **Headless Edge works here when launched through PowerShell's Start-Process and pointed at a served page.** From
  Git Bash it printed nothing, and over `file://` the page loads without its CSS.

### What broke and the fix
- First CI run: release not found (ordering); re-run after the upload passed.
- A shell command that would have read key prefixes from `.env` was blocked by the permission classifier; the secret
  scan was redone without reading `.env` at all, which is all it needed.

### Open / next
- Trevor: whether to add API-key secrets for the weekly new-model check; whether to host the site (GitHub Pages)
  so a reader can look before cloning.

## 2026-12-12 — The site goes live; the new-model check runs

### What happened
- Trevor added the two API-key secrets and asked for hosting: Pages, or his portfolio if that was better. The agent
  chose Pages (PB-DEC 053). The portfolio's case study should link to it; the portfolio repo isn't in this workspace,
  so that link is still to add.
- `next.config.mjs` reads the base path from `NEXT_BASE_PATH`; `pages.yml` builds with `/pub-benchmark` and
  deploys. Before pushing, a local build was checked: every `href`/`src` in every page carries the base path.
- **Live:** https://tjromack.github.io/pub-benchmark/. The home page, methodology, limitations, items, guide and an
  item page all returned 200, the stylesheet loaded, and a headless screenshot showed the styled leaderboard.
- `new-models` gained a free `mode=check` dispatch. Its first run found both secrets, listed the providers' models
  and opened issue #1 with 7 ids not in `release/known-models.json`. Some of them (image, transcription) aren't
  text models this benchmark could score; the list is a prompt for a person, not a queue.
- That exposed a gap: nothing marks a listed id as seen, so the same issue would have reopened every Monday. While
  one is open, the job now updates it instead.

### What broke and the fix
- **`gh` was logged in as a second account** ("internetter"), which can't read the repo's secrets (403) or push to it
  (403). The earlier pushes worked, so the active account must have changed since. Commands now run with tjromack's
  token for that call only (`GH_TOKEN="$(gh auth token --user tjromack)"`); the active account wasn't switched.
- **Git Bash rewrote `NEXT_BASE_PATH=/pub-benchmark`** into `C:/Program Files/Git/pub-benchmark`, and Next refused
  it. Fixed with `MSYS_NO_PATHCONV=1` locally; the Linux runner isn't affected.

### Open / next
- Trevor: review issue #1. If none of the ids are worth a run, run `tools/check_new_models.py --update`, commit the
  snapshot and close the issue. A run of a new model is `new-models` with `mode=rerun`, the model ids and a cap.

### Later the same day: issue #1 closed, and the portfolio entry
- Trevor had the seven ids marked as seen (added to `release/known-models.json` exactly, nothing fetched) and the
  issue closed; a re-run of the check printed "No new models." None was scored: at the ceiling, a new large model
  would add a row, not information.
- The hosted site gained a GitHub link in the nav and repo/case-study links in the footer; a reader arriving from
  the portfolio had no way back to the source. The repo's GitHub description, topics and homepage were set.
- **Portfolio:** the case study was written straight into the tjromack-site repo (same machine) in that site's
  format and voice, rather than handed over as a brief. Figures were re-derived from this repo's outputs, as that
  repo's update guide requires; three draft sentences that overreached their sources were cut back before the build.
  `astro check` 0 errors; seo-check and figure-check pass. Committed there, not pushed: a push deploys.
