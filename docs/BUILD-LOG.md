# pub-benchmark — build log

A running, dated record of the process, decisions, learnings, and what broke as pub-benchmark is built. **This is the
primary raw material for the case study.** Keep it specific, and only give numbers that were measured. Per
`CLAUDE.md`, keeping it current is part of each milestone's definition of done.

Entry template: **What happened · Decisions · Learnings · What broke (+ fix) · Open/next.**

## Index (kept current)

| Milestone | Commit | Headline (measured) | The break worth telling |
|---|---|---|---|
| Phase 0 · scaffold | (this entry) | 60 Build 3 candidates checked against their manifest hashes | 13 of 23 Build 3 unanswerable items were labeled with no document shown |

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
