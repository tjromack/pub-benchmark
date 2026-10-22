# Inputs from filing-delta (Build 3)

Source: https://github.com/tjromack/filing-delta, tag `b4-input-v1` (commit `8ba51e4`). Copied byte for byte from the
tag with `git show`; regenerate or check with `sha256sum`.

| File | sha256 | What it is |
|---|---|---|
| `b4-finance-qa.jsonl` | `1492f74e4f8224392ed8c5beebb150ee02ac2312edff74de125016f24bfa07d3` | 60 QA items over SEC 10-K/10-Q narrative sections (37 answerable with 202 exact sentence-level evidence spans, 23 not answerable) |
| `b4-qa-item.schema.json` | `79da46b5744653c0f2cb92afeee208c97fb0bd32e36c7895f2f88b362791b6c6` | The item schema proposed in filing-delta (FD-DEC 039). A draft, not a contract: Build 4's M0 owns the schema |
| `b4-export.md` | `7909c9f4a0891d94f5ffba5f6fddb1ecbb842effcfa89f1daa3bf7728197cafd` | How the export was built and validated, and each label's provenance |

## Provenance caveats (read before using these items)

- **Questions:** 48 drafted by Claude, 12 written by Trevor.
- **Labels are model-built.** A two-model jury (Opus 5.5 and Fable 5.1) labeled all 60 from the full section text
  and agreed on 58. Trevor decided the 2 disagreements (QA21, QA54), both among his own questions. No item has a
  human-written note.
- **Coverage:** 10-K with a period of report from 2018-01-01 to 2025-12-31 and 10-Q filed 2025-01-01 to
  2026-09-30, for 11 companies. Section texts are not included; spans point into filing-delta's parsed sections,
  which reproduce from its public data release (`data-2026-10-20b`).
- In Build 4 these are **candidate items**. They go through the same labeling and audit pipeline as every other
  item.
