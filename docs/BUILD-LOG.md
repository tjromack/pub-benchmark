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
| M1 · finance candidates | (this entry) | 97 items: 35 Build 3 candidates + 28 construction pairs + 6 dev; all validate; 68 tests, 7/7 mutants | the first drafting prompt built 3 pairs from 76: anchors were the filer's everyday words |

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
