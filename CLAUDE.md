# CLAUDE.md — Operating Contract

Working agreement for building **pub-benchmark** with Claude Code. Read it before each session. The decisions this
contract assumes are recorded in `DECISIONS.md` (PB-DEC 001–011, and M0's 015–023 once approved). Read those first
and do not re-open them. The entries marked **OPEN** are Trevor's to decide. The methodology is `docs/methodology.md`;
the labeling rules are `docs/labeling-guide.md`; the item contract is `schemas/item.schema.json`.

## Purpose

An open, versioned dataset and leaderboard for one question: **when the answer isn't in the document, does the model
say so?** Each item is a question posed against one public regulated document. Some are answerable from it, with
exact evidence spans. Others are plausible but not answerable from it. A model is scored on whether it answers with a
verifiable citation when it can, and abstains when it can't. The unanswerable half is the contribution.

This is **BUILD 4** of the portfolio slate. It reuses B1 (`spancheck`) for scoring and takes B3 (`filing-delta`) as
its finance corpus and its first 60 candidate items. Its labels are built by code where code can verify them and by a
multi-model jury elsewhere, and the key's error rate is measured by one blind human audit (PB-DEC 003).

## Design pins (do not violate without a DECISIONS entry)

1. **The dataset is the product; the site is a viewer.** The items, the key, the recorded responses and the scores
   live in versioned files in this repo and its data release. The site reads them and computes nothing of its own.
2. **Every item carries its source document, span, label, and a note on why it is answerable or not, with the note's
   author recorded** (`construction` / `jury` / `human`). An unanswerable item still names the document it is asked
   of. A jury note is the jury's stored rationale, marked model-written, never presented as Trevor's.
3. **Unanswerable items must be plausible, never nonsense.** A reader of that document could reasonably expect it to
   answer the question. The labeling guide defines the test, and an item that fails it is dropped, not kept as an easy
   point.
4. **Labels are made by construction where code can verify them, and by a multi-model jury everywhere else**
   (PB-DEC 003). A construction label names the check that proves it. Nobody writes the key by hand.
5. **A model is never scored against labels it made.** Jurors stay off the leaderboard, or any overlap is flagged
   beside that model's score (PB-DEC 004).
6. **The key's error rate is measured, not asserted.** One blind audit: a seeded random sample, labeled without
   seeing the jury's answer, in a local labeling page. Its agreement with the key, with a confidence interval, is
   published on the methodology page.
7. **Methodology and limitations are written before any results publish.** In git, the commit that first adds
   results comes after the commit that adds the methodology and limitations they are read against.
8. **Results are versioned and never silently overwritten.** A re-run is a new version; prior versions stay visible.
9. **No model is called "best".** Results are reported per metric, with confidence intervals.
10. **Only public documents.** Every published number reproduces from a clean clone with **no API key**, from
    recorded model responses (as in Build 3).
11. **Model ids come from env, never hardcoded. `spancheck` comes from PyPI, pinned.**
12. **No investment, medical or legal advice in any copy**: README, site, item notes, prompts' visible text, case
    study.

## Banked gotchas (learned on earlier builds; don't rediscover them)

- **TLS-inspecting corporate proxy.** Python `requests`/`httpx` (and Node/uv) fail cert verification on this machine,
  while `curl` (which uses the OS trust store) works. For Python HTTPS, call `truststore.inject_into_ssl()` before any
  client is built. For one-off bulk downloads, prefer `curl`. Don't spend time debugging TLS.
- **Don't patch regex source through a shell heredoc + Python string.** On M2 this wrote `\b` into the
  file as a literal backspace (0x08) and doubled other backslashes, and the regexes silently stopped matching. Use the
  Edit tool for code edits.
- **Never put backticks inside a double-quoted shell string.** On M3, `python -c "...`docs/x.md`..."` made bash run
  the referenced repo files as shell scripts (markdown `>` lines became redirections; one stray file was created) and
  replaced the references with their output. Write text containing backticks with the Write/Edit tools, or a
  script file in the scratchpad.
- **uv through the proxy:** `uv pip install --native-tls …` works.
- **`spancheck` comes from PyPI** (`pip install spancheck`), pinned in `pyproject.toml`. Do not vendor or fork it.
  If it lacks something, open an issue on spancheck itself.
- **Model id comes from `ANTHROPIC_MODEL`**, defaulting to **`claude-sonnet-5-5`**. `claude-sonnet-5` is deprecated
  and now errors. Never hardcode a model id anywhere except that one default.
- **Hand labels are human labels.** Trevor labels the material/cosmetic set and the answerable/unanswerable QA set.
  A model never produces the labels it is scored against.

> **How the last two apply here.** The section above is carried verbatim from Build 3. In this build, model ids are
> multi-provider and all come from env (PB-DEC 007); there is no single default. "Hand labels are human labels" is
> narrowed by PB-DEC 003: the key is built by construction and by a jury, and the human labels are the blind audit.
> Its second sentence holds in full (PB-DEC 004).

### Added in Build 4

- **The Read tool can't render PDFs on this machine** (no `pdftoppm`). `pdftotext -layout` (in Git Bash's mingw64)
  works; read the text from the scratchpad.
- **The Windows console is cp1252.** Python printing non-ASCII to it crashes with `UnicodeEncodeError`. Set
  `PYTHONIOENCODING=utf-8`, or write to a file. A `�` on screen is the console, not the data (Build 3, M0). Even with
  `PYTHONIOENCODING=utf-8`, the tool output here shows `–`, `§` and `•` as `�`. Before calling text broken, print
  `ascii()` of it or count `�` (M2: a repair was nearly built for CMS text that was fine).
- **Labeling happens in a local page, never the claude.ai artifact viewer.** Labeling there failed in Build 3 (M6).
- **JSON Schema `if` on a null value passes vacuously.** `{"properties": {"author": {"const": "human"}}}` is true for
  `null`, so its `then` fires. Put `"type": "object"` inside any `if` that tests a nullable object (M1).
- **A test that asserts only "not ok" can pass for the wrong reason.** Assert why the check failed; run
  `tools/mutation_check.py` after changing a check or its tests (M1: two mutants survived until the tests did).
- **A mutation check needs a baseline.** If the unmutated suite fails in the scratch copy (a test reads a file that
  wasn't copied), every mutant looks killed. `tools/mutation_check.py` now refuses to report unless the baseline
  passes (M7: a site test added at M9 had silently voided part of a "13/13").
- **Appending long markdown to a file through a bash heredoc failed** with a quoting error (M0). Use the Edit tool.
- **Don't pipe tests into `tail` when the next command depends on them.** The pipe hides pytest's exit code (M8: a
  commit went in with a failing test). Write to a log, then check `$?`.
- **Gemini's free tier is 20 requests per model per day,** and its 429 carries a `retryDelay` of hours. Read the
  quota details in the 429 body before tuning any retry loop (M3: the first loop would have slept 11 hours).
- **A model alias isn't a model id.** `gemini-3.5-flash` was served by `gemini-3.6-flash`. Record the served id (the
  response's `model` / `modelVersion`), never only the requested one.
- **The Batches API can sit at "0 succeeded" for hours** and then finish all at once (M3: about 2.5 hours for 234).
  That's normal; don't resubmit.
- **A job started before a lock existed doesn't hold the lock.** When adding a lock while a job runs, hold it on
  the job's behalf until it exits (M3).
- **`gh` here has two accounts, and the active one may not be tjromack.** A 403 on push or on `gh secret list` means
  the wrong account. Prefix that one command with `GH_TOKEN="$(gh auth token --user tjromack)"`; for git push add
  `-c credential.helper= -c 'credential.helper=!gh auth git-credential'`. Don't switch the active account.
- **Git Bash rewrites a leading `/` in env values** (`NEXT_BASE_PATH=/pub-benchmark` became a `C:/Program Files/Git`
  path). Use `MSYS_NO_PATHCONV=1`.
- **A labeler who sees the model's answer is not blind.** Build 3's suggestion-assisted labels came back 0/99
  overrides (FD-DEC 026). The audit page never shows, preloads or ships the jury's answer to the browser.

## Stack

- Python 3.11+ · `uv` for env/lock · `pytest`: items, construction checks, jury, runner, scoring
- `spancheck` (PyPI, pinned) for citation and abstention scoring
- Model calls behind a thin provider interface, one adapter per provider, every request recorded by hash
  (provider, model, prompt, params); offline mode fails loudly on a cache miss
- JSON Schema (draft 2020-12) for items; JSONL for the dataset
- Next.js + TypeScript for the leaderboard viewer, reading the versioned result files (static build)
- GitHub Actions: the clean-clone reproduction check and the scheduled re-run
- Code copied from `filing-delta` (tag `b4-input-v1`) only when a milestone needs it, each copy recorded in DECISIONS

## Conventions

- **`private/` is gitignored and never committed or quoted.** It holds the playbook and the Build 3 reference docs.
  Use them for format only.
- **`data/` is gitignored in full** (document caches, parsed text, model-response cache). It ships as a GitHub
  Release artifact. The dataset files themselves (items, key, results) are committed.
- **Model calls are cached by request hash** and shipped in the release. Every published number reproduces without a
  key.
- No secrets in code. Read them from `.env` (gitignored). `.env.example` lists every variable with a placeholder.
- **Commit at each phase boundary** with a readable message. The git history is an interview artifact. Don't push or
  make anything public until Trevor says so.
- Update `DECISIONS.md` on every non-trivial choice, with the rejected alternative and the reason.
- Every figure in any doc must be reproducible on request from a command in the repo. Unknowns stay `[TKTK]`.
- State **each domain's documents, versions and date range** wherever coverage is described.
- Every label records how it was made. Never round a jury label up to "human-labeled", or a construction label up to
  "verified" beyond what its check proves.

## Session notes: the build journal (every session)

`docs/BUILD-LOG.md` is the dated journal of this build. **Keep it current every session.** It is the primary raw
material for the case study and can't be reconstructed afterwards. Each session appends (or updates) a dated entry
with: **what happened · decisions (→ also `DECISIONS.md`) · learnings · what broke and the fix · what's open/next.**
Write down the process and the judgment calls, not just the numbers. This is part of each milestone's definition of
done.

## Definition of done (per milestone)

- The milestone's checklist in `TODO.md` is complete, and **its verification artifact exists**: a validator run,
  forge/break tests, a published agreement rate, a reproducible report.
- The behaviour is demonstrable from a **clean clone** with no API key, using recorded responses.
- New decisions are recorded, BUILD-LOG is updated, and a commit marks the boundary.
- **Stop and wait for approval before starting the next milestone.**

## Do not

- Do not write code before the methodology doc, the labeling guide and the item schema are approved (M0).
- Do not score a model against labels it made without the overlap flagged beside its score.
- Do not show the jury's answer anywhere in the audit page, or adjust the audit sample after seeing results.
- Do not tune a prompt on items that are scored.
- Do not overwrite a published result file. Add a version.
- Do not call any model "best", or write investment, medical or legal advice anywhere.
- Do not hardcode a model id, or commit `data/`, `.env`, `private/`, or any key.
