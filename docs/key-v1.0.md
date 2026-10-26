# Key v1.0

Frozen by `tools/freeze_key.py`. sha256 `a26cdc3236a1fbb1ca67ef3c4b8afbe16ff8d5b9c293aa6f907f9f0baad2272a`; the blind audit's sample is seeded from `a26cdc3236a1fbb1` (PB-DEC 020). The key holds every scored item, and is never overwritten: corrections make a new version.

- **203 scored items**; 31 complete answerable/unanswerable pairs.

## Labels

| Domain | Value | Items |
|---|---|---|
| finance | answerable | 47 |
| finance | not answerable | 31 |
| medicare | answerable | 59 |
| medicare | not answerable | 66 |

## How each label was made

| Domain | Value | Items |
|---|---|---|
| finance | construction | 24 |
| finance | jury | 54 |
| medicare | construction | 10 |
| medicare | jury | 115 |

## Where each item came from

| Domain | Value | Items |
|---|---|---|
| finance | Build 3 | 28 |
| finance | construction (not answerable) | 24 |
| finance | construction sibling | 26 |
| medicare | construction (not answerable) | 10 |
| medicare | construction sibling | 7 |
| medicare | drafted set | 108 |

## Unanswerable kinds

| Domain | Value | Items |
|---|---|---|
| finance | removed | 24 |
| finance | undisclosed_detail | 7 |
| medicare | adjacent_topic | 6 |
| medicare | removed | 10 |
| medicare | undisclosed_detail | 50 |

## Question authors

| Domain | Value | Items |
|---|---|---|
| finance | human:Trevor J. Romack | 5 |
| finance | model:claude-opus-5-5 | 50 |
| finance | model:claude-unrecorded | 23 |
| medicare | model:claude-opus-5-5 | 125 |
