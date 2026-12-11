# Self-score (M11)

Scored 2026-12-10 against the portfolio's eight-gate rubric (each gate 0, 1 or 2; a new build needs 14 or more, with
no zero on gates 1, 2, 4 or 6). Each score names its evidence, so it can be checked rather than taken on trust.

| # | Gate | Score | Evidence |
|---|---|---|---|
| 1 | Clean-clone run | 2 | One documented command (README quickstart). Verified cold: a fresh local clone with no `.env` and keys unset reproduced every committed artifact byte for byte in 435 s; and on a fresh GitHub runner, byte for byte in 415 s, then the site built (the `clean-clone` workflow, on every push) |
| 2 | README a stranger can use | 2 | What it is, who it's for (and who it isn't for), results in brief, what it doesn't let me claim, a one-line quickstart, a screenshot (`docs/img/leaderboard.png`) |
| 3 | Tests that matter | 2 | 155 tests aimed at the failures this benchmark is about: an unreadable reply scored as an abstention, citations that aren't in the document, a blind audit leaking the key, an account error scored as the model's, results published before the audit. 23 of 23 deliberate mutations of the checking code are caught (`tools/mutation_check.py`), with a baseline guard |
| 4 | Verification evidence | 2 | Named checks with published results, including the bad ones: the key's blind-audit agreement of 0.68 [0.54, 0.79], a question-only leak reported as a dataset defect, a ceiling at the top. Error analysis by kind of item, domain, label method and question author |
| 5 | Stated limits | 2 | README "What this does not let me claim"; methodology §10, fifteen limitations, written before results and extended, never softened, when they arrived |
| 6 | A path to try it | 2 | A one-line command that runs cold from a fresh clone with no API key or account (uv and a 168 MB download). The site is a static build, not yet hosted |
| 7 | Real input | 2 | Public SEC filings and 21 Medicare manual revisions, many recovered from the Internet Archive (23 of 179 captures failed and are logged); PDF extraction that started one chapter inside its table of contents; CMS rewording rather than deleting, so construction yielded 12 of 110. Sources cited by URL and version on every item; no client data |
| 8 | Demonstrates line | 2 | "Labels built by code and a model jury, with the key's error rate measured by a blind human audit." (97 characters) |

**Total: 16 of 16** (threshold 14; no zero on gates 1, 2, 4 or 6).

## Where it's weakest

The score is on the gates, not on the result, and the result has real limits. Gate 4 scores 2 because the bad news is
published, not because the news is good: the key's measured agreement is 0.68, and four of five models can't be
ordered on this set. Gate 6 would be stronger with the site hosted, so a reader could look before cloning. Gate 1's
cold run needs uv and a 168 MB download, which is documented but is still friction.
