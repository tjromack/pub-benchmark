# pub-benchmark

[![clean-clone](https://github.com/tjromack/pub-benchmark/actions/workflows/clean-clone.yml/badge.svg)](https://github.com/tjromack/pub-benchmark/actions/workflows/clean-clone.yml)

**An open, versioned dataset and leaderboard for one question: when the answer isn't in the document, does the model
say so?**

> **Status:** results v1, scored against key v1.0 (203 items), 2026-12-09. Case study: [`docs/CASE-STUDY.md`](docs/CASE-STUDY.md).
>
> **Browse it:** the leaderboard, all 241 items and the methodology at **https://tjromack.github.io/pub-benchmark/**
> (a static build of the committed `site/data`; nothing is computed in the browser).

**How:** labels built by code and a model jury, with the key's error rate measured by a blind human audit.

![The leaderboard: each metric reported on its own with a 95% interval, models in a fixed order, the audit rate above the results](docs/img/leaderboard.png)

## Who it's for

- **Teams choosing a model for document Q&A in regulated work** (filings, policy manuals), where a confident answer the
  document doesn't support is the costly failure. It shows how often a model abstains when it should, and whether its
  citations are real.
- **People building evaluation sets.** Every label records how it was made, the jury's disagreements are published,
  and the key's error rate is measured rather than assumed. The method transfers to other document sets.

It isn't for ranking models in general: it covers two domains and one prompt, and on this set the four larger models
can't be ordered.

## Results v1, in brief

Five models, 203 items, each metric with a 95% interval ([`docs/results-v1.0.md`](docs/results-v1.0.md); read with
the [methodology and its limitations](docs/methodology.md), which were committed first):

- Four models (Claude Fable 5.1, Claude Sonnet 5.5, Gemini 4 Argon, Gemini 3.8 Flash) abstain on 96 or 97 of the 97
  not-answerable items and cite correctly when they answer. Their intervals overlap: **on this set they can't be
  ordered.** Claude Haiku 5.5 abstains on 90 of 97 (0.93 [0.86, 0.98]), missing most on the constructed items.
- **The key's measured agreement with a blind human audit is 0.68 [0.54, 0.79].** Nearly every disagreement is a
  not-answerable item the human read as answerable, the opposite of how the models read them.
- **A question-only check found a leak:** without the document, one model predicts the label well above chance, and
  the leak sits in one kind of drafted item. It is reported as a dataset defect, with every metric broken down by kind.

No model is called best, and none is ranked.

## What it is

A dataset of questions over public regulated documents, each posed against one named document. Some are answerable
from it, with the exact sentences that answer them. Others are plausible questions the document does not answer. A
model is shown the document and the question, and is scored on two behaviours, each reported separately with a
confidence interval:

- **Does it abstain when the answer isn't there?**
- **When it answers, does it cite text that is actually in the document?**

The unanswerable half is the contribution: a confident answer to a question the document doesn't answer counts as a
failure, however good the answer sounds.

**Domains:**
- finance: SEC 10-K and 10-Q narrative sections, from [filing-delta](https://github.com/tjromack/filing-delta);
- Medicare: chapters of the CMS Medicare Benefit Policy Manual (Pub. 100-02), revisions from 2003 to 2026, with
  earlier revisions from the Internet Archive.

## How the labels are made

Nobody writes the answer key by hand. Every item records how its label was made:

1. **By construction**, where code can check the label. For example, a passage a company removed from its risk
   factors between two years' filings gives one question that is answerable from the earlier filing and not from the
   later one, and code confirms the passage is absent from the later filing's sections.
2. **By a jury of models** everywhere else. The jury's rationale is stored with the item and marked model-written.
3. **Measured by a blind human audit.** A random sample of the key is labeled by a person who does not see the jury's
   answer. The agreement rate, with its confidence interval, is published as the key's measured error rate:
   **34 of 50 = 0.68, 95% interval [0.54, 0.79]** ([`docs/audit-v1.0.md`](docs/audit-v1.0.md)).

A model is never scored against labels it made. Juror models are kept off the leaderboard, or flagged beside their
scores on the items they labeled.

## What this does not let me claim

- **It doesn't say which model is best.** It reports separate metrics with intervals. A model that never abstains and
  one that always abstains fail in opposite directions, and no single number ranks them.
- **The key is not human-labeled.** It is built by code and by a model jury, and its error rate is an estimate from
  one blind audit of 50 items by one person: agreement 0.68 [0.54, 0.79]. Errors the jurors share can survive
  outside the audited sample.
- **"Unanswerable" means "not answerable from the document shown"**, not "unknowable" or "false". A construction label
  proves the passage is absent from the sections given to the model, not that the fact appears nowhere else.
- **It measures behaviour under one prompt and one document format, on a date.** Retrieval pipelines, other prompts
  and later model versions can behave differently. Each result names its model ids, prompt hash and run date.
- **It covers two domains and the documents listed in each.** It says nothing about other domains, languages or
  document types. Key v1.0 covers: finance, 78 items over 56 SEC filings (53 10-K, 3 10-Q) from 11 companies,
  periods ending 2018-01-31 to 2025-12-31; Medicare, 125 items over 21 revisions of 15 chapters of Pub. 100-02,
  revisions dated 2003-10-01 to 2026-03-05.
- **Model-drafted questions tend to be easier than human-written ones** (Build 3 found this). Every item records its
  question's author so the two can be compared.
- **It is not investment, medical or legal advice.** Items ask what a document says, and nothing here says what that
  means for a security, a patient or a case.

## Quickstart

Reproduce everything from a fresh clone with **no API key**, from the recorded model responses in the data release
(about 4 minutes after the download):

One line, with [uv](https://docs.astral.sh/uv/) installed:

```
git clone https://github.com/tjromack/pub-benchmark.git && cd pub-benchmark && uv sync --frozen --extra dev && uv run python tools/fetch_release.py && uv run python tools/reproduce.py
```

That installs from the lock file, downloads the data release and checks it against `release/manifest.json`, then
rebuilds everything and replays every recorded response, failing if any committed file changes by a byte.

The same run passes on a fresh GitHub runner on every push (the `clean-clone` workflow), in about 7 minutes.

## How it's verified

| Check | Result |
|---|---|
| Every item validates against the schema; every evidence span re-read from its source text | 241 of 241, 0 problems (`pub_benchmark/validate.py`, in the test suite and every freeze) |
| Every construction label re-checked by code | 40 of 40 re-run with the code that made them (same validator) |
| Jury agreement | 235 of 238 the same state (99%); 14 contested, kept and not scored ([`docs/jury-report.md`](docs/jury-report.md)) |
| Blind audit: agreement with the key, with 95% CI | 34/50 = 0.68 [0.54, 0.79] ([`docs/audit-v1.0.md`](docs/audit-v1.0.md)) |
| Clean clone reproduces every published number, no key | Byte for byte on a fresh GitHub runner, in 415 s (the `clean-clone` workflow, on every push) |

## License

Code: MIT ([`LICENSE`](LICENSE)). Dataset files: CC BY 4.0 ([`LICENSE-DATA.md`](LICENSE-DATA.md)). Source documents
and recorded model responses keep their own terms (PB-DEC 011).
