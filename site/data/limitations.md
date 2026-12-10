# Limitations

Drafted now, before any result exists. Updated with measured values as they arrive, never softened afterwards.

1. **The key is built by code and by models, not by people, and its measured agreement with a blind human reading
   is 0.68 [0.54, 0.79]** on 50 sampled items (§8). This was drafted expecting about 0.90; the measured rate is
   lower, and its interval's top is below that guess. Nearly every disagreement is a not-answerable item the human
   read as answerable, so the not-answerable labels carry the doubt. The human's later, unblinded second look sided
   with the key on all 16, but that look saw the key and can't stand in for a blind rate. Read every metric that
   depends on not-answerable labels (M1, M5) with this in mind. Errors the jurors share can survive outside the
   sample, and nothing here measures two humans' agreement.
2. **"Unanswerable" is relative to the parts shown.** A construction label proves its anchor terms are absent from
   those parts. A paraphrase the anchors miss would make the label wrong, which is why the jury screens construction
   items and the audit samples them.
3. **The items are a selection, not a census.** They over-represent what can be constructed (passages a filer removed
   in a later version) and what jurors agree on unanimously. Contested items are excluded, which probably leaves easier
   items behind. The contested count is published: 14 of 238. Eleven of those 14 are answerable items where both
   jurors agreed it was answerable but quoted different sentences. The key requires a shared sentence, so it leans
   toward items whose answer sits in one clearly identifiable place, and away from answers spread across a
   document.
4. **Many questions are model-drafted,** and drafted questions were easier for models in Build 3. Every item records
   its question's author, and results are broken down by it. The model that drafted a question is flagged on it
   (PB-DEC 004).
5. **One prompt, one format, explicit permission to abstain.** The benchmark measures abstention when invited. Models
   behave differently under other prompts, with retrieval, or when not told the answer may be missing.
6. **One run per item.** Intervals cover item sampling only. Run-to-run variation is measured on a 20% subset and
   reported separately.
7. **Long contexts.** Documents are shown whole, up to tens of thousands of tokens. Results reflect long-context
   reading as much as abstention, and a model whose window can't hold an item isn't scored on it (shown as such).
8. **Two domains, English, U.S. public documents.** Key v1.0 covers: **finance**, 78 items over 56 SEC filings
   (53 10-K, 3 10-Q) from 11 companies, periods ending 2018-01-31 to 2025-12-31, parts Item 1A, Item 7 and the
   10-Q's Part I Item 2 and Part II Item 1A; **Medicare**, 125 items over 21 revisions of 15 chapters of the Medicare
   Benefit Policy Manual (100-02: chapters 1–14 and 16), revisions dated 2003-10-01 to 2026-03-05. Nothing here speaks to
   other domains, languages or document types.
9. **Medicare text is PDF extraction, and older revisions are archive captures.** The canonical text is what PyMuPDF
   (pinned) extracts, with tables flattened to lines. A revision the archive never captured is missing, so
   "consecutive revisions" means consecutive *captured* revisions, and one removal may span several CMS revisions.
10. **Contamination.** Once published, the items can enter training data. The canary and the release-date note
   mitigate that, but they can't prevent it.
11. **Costs are list prices on the run date** and change.
12. **Not advice.** Items ask what a document says. Nothing here says what it means for a security, a patient's care,
    a claim or a case.

Added before results v1 published, from measured values (`docs/results-v1.0.md`, from
`tools/score_runs.py --split scored --key v1.0 --baseline --offline`):

13. **A ceiling at the top.** On key v1.0, Fable 5.1, Sonnet 5.5, Gemini 4 Argon and Gemini 3.8 Flash abstain on 96
    or 97 of the 97 not-answerable items, and their intervals overlap on every metric from M1 to M5. The set separates
    a smaller model (Haiku 5.5, M1 0.93 [0.86, 0.98]) from them, and can't order them. Every model made the same
    decision on 41/41 repeated items, so run-to-run noise isn't hiding a difference either. Haiku's misses sit in the
    constructed items (M1 29/34 on the `removed` kind), where a passage the previous version had is gone.
14. **The question-only check found a leak, a dataset defect (§7).** With no document, Gemini 4 Argon's accuracy on
    unpaired items is 0.74 against a majority rate of 0.54 (Fable 5.1: 0.68). The leak sits in the drafted
    `undisclosed_detail` items: from the question alone, Argon calls 37 of 57 of them not answerable, against 15 of
    106 answerable items (Fable 5.1: 20 of 57 against 3 of 106). These questions ask for a detail specific enough
    that its absence can be guessed, or the model knows the public manual from training. On those items, M1 partly
    measures that guess, not reading. The leak is smaller on constructed items (Argon: 10 of 34). The breakdowns by
    kind show every metric for each kind.
15. **The models read the not-answerable items as the jury did, and the human audit didn't.** The audit marked 15 of
    20 sampled not-answerable items answerable (§8); the four larger models abstained on 96 or 97 of all 97. Either
    the key is right and the items are subtle for a person working through 50 of them, or models and model jurors
    share a reading a person doesn't. This data can't tell which. A second human audit, calibrated with worked
    examples from outside the dataset, is the test.

