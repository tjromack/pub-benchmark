"""The dev slice: items set aside for shaking out the answer prompt and the scorer, never scored or published as
results (methodology §9, PB-DEC 037). Chosen by a seeded hash at build time, so it is fixed before any model output.

A slice must contain both answerable and unanswerable items, or a prompt could be tuned to always answer. So it takes
whole construction pairs (one of each by construction), plus single items from each domain's other sources.
"""
from __future__ import annotations

import hashlib

SEED = "pb-dev-slice-v1"
REASON = "dev slice: prompt and scorer shake-out, never scored (PB-DEC 037)"


def _rank(key: str) -> str:
    return hashlib.sha256(f"{SEED}|{key}".encode()).hexdigest()


def mark(items: list[dict], pairs: int, singles: int, single_pool) -> list[str]:
    """Move `pairs` construction pairs and `singles` items for which `single_pool(item)` is true from candidate to
    dev. Returns the ids moved."""
    cand = [i for i in items if i["status"]["state"] == "candidate"]
    pair_ids = sorted({i["pair"]["pair_id"] for i in cand if i["pair"]}, key=_rank)[:pairs]
    chosen = [i for i in cand if i["pair"] and i["pair"]["pair_id"] in pair_ids]
    chosen += sorted((i for i in cand if not i["pair"] and single_pool(i)), key=lambda i: _rank(i["id"]))[:singles]
    for i in chosen:
        i["status"] = {"state": "dev", "reason": REASON}
    return sorted(i["id"] for i in chosen)
