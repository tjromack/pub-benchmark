# TODO — the build spine

Phased milestones. Each one ends at a **verification artifact + a BUILD-LOG entry + a commit + a stop for approval**.
The order follows the kickoff packet's spine (methodology → labeling guide and schema → first 50 items across two
domains → agreement check → spancheck → multi-provider runner → ~200 items → leaderboard → limitations → scheduled
re-run → launch write-up), re-cut for the labeling policy (PB-DEC 003):

- "First 50 items" becomes candidates built **by construction** (code-checked) and **by jury**, in two milestones,
  one per domain, then a jury milestone.
- "Re-label agreement check" becomes **one blind audit** of the frozen key, so it moves to after the scale-up: it
  measures the key that publishes, not a pilot.
- "Limitations page" is written in M0 as part of the methodology, and shown on the site before any result.

Acceptance bar: §01 at **14+/16**, with **no zero on gates 1, 2, 4 or 6**. Gate 7 (real input) is held hardest.
Decisions already settled: `DECISIONS.md` PB-DEC 001–011. OPEN: 012–014.

---

## Phase 0 — scaffold (this session)
- [x] `CLAUDE.md` — pins + banked gotchas (carried verbatim from Build 3) + definition of done
- [x] `README.md` — the promise, what it does not let me claim, status (`[TKTK]` until real)
- [x] `TODO.md` — this spine
- [x] `DECISIONS.md` — PB-DEC 001–011, OPEN 012–014
- [x] `docs/BUILD-LOG.md` — the journal, first entry
- [x] `.env.example`; `.gitignore` keeps `private/`
- [x] First commit, local only. **← stop for approval**

## M0 — methodology, labeling guide, item schema (design only, no code)
- [ ] `docs/methodology.md`, written first:
  - [ ] The task: what the model is shown per item (which document or sections), the prompt contract, and the output
        contract (`Answer` with exact-substring citations, or `Abstain`)
  - [ ] Metrics, each reported separately: abstention on unanswerable items, over-abstention on answerable ones,
        answer correctness, citation validity (`spancheck`), cost and latency. CI method for each
  - [ ] Splits: a dev slice for prompt shake-out, excluded from every scored number
  - [ ] Versioning: dataset version, key version, results version, and what a re-run creates
  - [ ] Jurors vs. leaderboard: the overlap flag, computed per item (PB-DEC 004)
  - [ ] The audit protocol: sample frame (the frozen key), seed committed before labeling, blind page, CI method,
        stratified or simple random (PB-DEC 014), and how audit disagreements change the key
  - [ ] **Limitations**, drafted now, before any result exists
- [ ] `docs/labeling-guide.md`:
  - [ ] What "answerable from this document" means, and the "no, but" boundary (Build 3, FD-DEC 033)
  - [ ] Unanswerable kinds that are in scope, and the **plausibility test**; how to write a plausible unanswerable
        question rather than adversarial nonsense, with worked good and bad examples
  - [ ] Decide what happens to the 13 Build 3 unanswerable items that were labeled with **no document shown**
        (advice 4, not in corpus 3, outside coverage 4, Trevor's 2): pose each against a named document, or drop it
  - [ ] Construction rules: which constructions are allowed and the code check each must pass
  - [ ] Jury protocol: what jurors see, the agreement rule, and what happens on a split (drop, or a separate state)
- [ ] `schemas/item.schema.json` v2 (adapting Build 3's v1.0):
  - [ ] A **source document on every item**, answerable or not (Build 3's unanswerable items carry none)
  - [ ] Domain-agnostic document reference (an EDGAR accession and section, or a manual chapter and revision)
  - [ ] `label_method` (`construction` / `jury` / `human_adjudicated`) and `note_author`
  - [ ] Question author (model id or human), for the PB-DEC 004 flag
  - [ ] Pair links: an answerable item and its unanswerable sibling built from the same passage
- [ ] **Gate:** the three documents approved by Trevor. **← stop**

## M1 — finance candidates: Build 3 import + construction
- [ ] Copy the pieces needed from filing-delta (each a DECISIONS entry); schema validator and span re-reader
- [ ] Import the 60 Build 3 items into schema v2, with their provenance kept
- [ ] Construction generator over filing-delta's diff: removed passages → (earlier filing: answerable, span = the
      passage) and (later filing: unanswerable), with the absence check in code; question drafted per the guide
- [ ] **Tests:** forge/break tests on the validator and the absence check (a reworded or moved passage must not pass
      as removed)
- [ ] **Gate:** every candidate validates; every span re-read; every construction label re-checked by code. **← stop**

## M2 — second-domain corpus + construction (needs PB-DEC 012)
- [ ] Lock the corpus: documents, versions, dates; text extraction with a logged, counted failure outcome per document
- [ ] Construction candidates, as in M1
- [ ] **Gate:** corpus locked with coverage stated; extraction failures logged and counted; construction labels
      re-checked by code. **← stop**

## M3 — the jury (needs PB-DEC 013)
- [ ] Provider adapters behind the recorder; juror model ids from env
- [ ] Jury labels for every non-construction candidate, with stored rationales; plausibility screen
- [ ] **Gate:** the first ~50 items across both domains have a key; jury agreement rate published; splits handled per
      the guide; keyless replay byte-identical. **← stop**

## M4 — multi-provider runner with cost and latency
- [ ] Runner: one prompt contract, every provider through the recorder; tokens, cost and latency captured
- [ ] Shake-out on the dev slice only
- [ ] **Gate:** a recorded run replays offline byte for byte; cost and latency recorded per call. **← stop**

## M5 — scoring with spancheck
- [ ] `spancheck` (PyPI, pinned) for citation validity and abstention; every metric with its CI
- [ ] **Tests** that target the failure mode: a fabricated citation, an answer on an unanswerable item, an
      abstention on an answerable one
- [ ] **Gate:** a reproducible scoring report on the dev slice. **← stop**

## M6 — scale to the target count; freeze the key (needs PB-DEC 014)
- [ ] Construction + jury to the target count, both domains
- [ ] **Gate:** key v1.0 frozen at a hash; every item validates; label-method mix and jury agreement published. **← stop**

## M7 — the blind audit
- [ ] Local labeling page (adapted from filing-delta's); jury answer never sent to the browser
- [ ] Seeded sample drawn and committed before labeling; Trevor labels it
- [ ] **Gate:** agreement with key v1.0 and its CI published on the methodology page; disagreements handled per the
      protocol, into a new key version. **← stop**

## M8 — the scored run
- [ ] Leaderboard models from env; scored run against the audited key; results v1 written, never overwritten
- [ ] **Gate:** results committed after methodology and limitations (git order checked); per-metric CIs; overlap
      flags present. **← stop**

## M9 — the viewer
- [ ] Next.js + TypeScript leaderboard reading the versioned result files; methodology and limitations pages; item
      browser with source, span, label and note author
- [ ] **Gate:** the site builds from a clean clone and shows nothing it didn't read from the dataset files. **← stop**

## M10 — release, clean clone, scheduled re-run
- [ ] Data release (document caches + recorded responses); clean-clone GitHub Action with badge
- [ ] Scheduled re-run job: a new results version per run, prior versions kept visible
- [ ] **Gate:** a cold clone on a fresh runner reproduces every published number byte for byte, no key. **← stop**

## M11 — self-score, case study, launch write-up
- [ ] Self-score against §01 (target 14+, no zero on 1/2/4/6); fix the gaps
- [ ] `docs/CASE-STUDY.md` on the §06 template; every number checked against its source
- [ ] **Gate:** 14+/16. Going public is Trevor's call.
