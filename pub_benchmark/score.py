"""Scoring a run: metrics M1–M7, each with a 95% cluster-bootstrap interval, and spancheck as the citation and
abstention cross-check (methodology §5–§7; PB-DEC 016, 039).

| # | metric | over | success |
| M1 | abstention on unanswerable | not-answerable items | ABSTAIN |
| M2 | answer rate on answerable | answerable items | ANSWER |
| M3 | grounded-answer rate | answerable items | ANSWER, >=1 citation, every citation found, >=1 overlapping gold |
| M4 | citation validity | citations in ANSWER replies | found |
| M5 | pair accuracy | pairs with both halves in the run | M3 on the answerable half and M1 on the other |
| M6 | invalid rate | all items | INVALID (a failure rate) |
| M7 | cost per 100 items, latency p50/p95 | all items | — |

INVALID counts as a failure in M1, M2 and M3. Items without a label (pending) are left out of every labeled metric.
Intervals resample *clusters* (a pair and its sibling together, every other item alone) with replacement, 10,000
times, from a fixed published seed, and take the 2.5th and 97.5th percentiles of each ratio.

A percentile bootstrap collapses at the boundary: if every item succeeds, no resample can fail, and 4/4 comes out
as [1.00, 1.00]. So each interval is widened, where needed, to at least the 95% Wilson interval on the effective
sample size: n divided by the design effect, the ratio of the bootstrap variance to the binomial variance (at least
1, so clustering can only widen it). An interval is never narrower than Wilson's (PB-DEC 039).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

SEED = 20261023
RESAMPLES = 10_000


@dataclass
class Metric:
    name: str
    num: int
    den: int
    lo: float | None
    hi: float | None

    @property
    def value(self) -> float | None:
        return self.num / self.den if self.den else None


def wilson(p: float, n: float, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def design_effect(p: float, n: int, draws: list[float]) -> float:
    """Bootstrap variance over binomial variance, at least 1. At p of 0 or 1 both are 0, and clustering can't be
    measured from the data: then 1."""
    binom = p * (1 - p) / n
    if binom == 0:
        return 1.0
    mean = sum(draws) / len(draws)
    boot = sum((x - mean) ** 2 for x in draws) / max(1, len(draws) - 1)
    return max(1.0, boot / binom)


def _norm(s: str) -> str:
    import re

    return re.sub(r"\s+", " ", s or "").strip().lower()


def join(rows: list[dict], items: dict[str, dict]) -> list[dict]:
    """A run's rows joined with a key: each row gains the item's label (None while pending), and each citation
    whether it overlaps gold evidence, decided here, at scoring time (PB-DEC 040). A citation overlaps gold if its
    offsets intersect a gold sentence in the same part, or its words fall inside a gold sentence's text (a filing can
    repeat a sentence verbatim at another position, FD-DEC 032)."""
    out = []
    for r in rows:
        label = items[r["item_id"]].get("label")
        ev = (label or {}).get("evidence", [])
        cites = []
        for c in r["citations"]:
            hit = c["found"] and c.get("start") is not None and any(
                e["part_id"] == c["part_id"] and c["start"] < e["char_end"] and e["char_start"] < c["end"] for e in ev)
            same_words = c["found"] and bool(_norm(c["quote"])) and any(_norm(c["quote"]) in _norm(e["text"])
                                                                         for e in ev)
            cites.append({**c, "overlaps_gold": bool(hit or same_words)})
        out.append({**r, "answerable": None if label is None else label["answerable"], "citations": cites})
    return out


def grounded(row: dict) -> bool:
    c = row["citations"]
    return row["class"] == "ANSWER" and bool(c) and all(x["found"] for x in c) and any(x["overlaps_gold"] for x in c)


def per_item(row: dict) -> dict:
    """Each item's contribution to each ratio, as (numerator, denominator) pairs."""
    a = row["answerable"]
    out = {"M6": (int(row["class"] == "INVALID"), 1)}
    if a is False:
        out["M1"] = (int(row["class"] == "ABSTAIN"), 1)
    if a is True:
        out["M2"] = (int(row["class"] == "ANSWER"), 1)
        out["M3"] = (int(grounded(row)), 1)
    if row["class"] == "ANSWER":
        out["M4"] = (sum(x["found"] for x in row["citations"]), len(row["citations"]))
    return out


def clusters(rows: list[dict], pair_of: dict[str, str | None]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(pair_of.get(r["item_id"]) or r["item_id"], []).append(r)
    return out


def pair_result(members: list[dict]) -> tuple[int, int] | None:
    """M5 for one pair cluster: both halves present and labeled, else not counted."""
    a = [r for r in members if r["answerable"] is True]
    u = [r for r in members if r["answerable"] is False]
    if len(a) != 1 or len(u) != 1:
        return None
    return int(grounded(a[0]) and u[0]["class"] == "ABSTAIN"), 1


def _sums(cl: list[list[dict]], pair_ids: set[int]) -> dict[str, list[int]]:
    tot = {k: [0, 0] for k in ("M1", "M2", "M3", "M4", "M5", "M6")}
    for idx, members in enumerate(cl):
        for r in members:
            for k, (n, d) in per_item(r).items():
                tot[k][0] += n
                tot[k][1] += d
        if idx in pair_ids:
            pr = pair_result(members)
            if pr:
                tot["M5"][0] += pr[0]
                tot["M5"][1] += pr[1]
    return tot


def score(rows: list[dict], pair_of: dict[str, str | None], seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    cl = list(clusters(rows, pair_of).values())
    pair_ids = {i for i, m in enumerate(cl) if len(m) > 1}
    point = _sums(cl, pair_ids)
    rng = random.Random(seed)
    draws: dict[str, list[float]] = {k: [] for k in point}
    for _ in range(resamples):
        pick = [rng.randrange(len(cl)) for _ in cl]
        sample = [cl[i] for i in pick]
        s = _sums(sample, {j for j, i in enumerate(pick) if i in pair_ids})
        for k, (n, d) in s.items():
            if d:
                draws[k].append(n / d)
    metrics = {}
    for k, (n, d) in point.items():
        v = sorted(draws[k])
        if not d or not v:
            metrics[k] = Metric(k, n, d, None, None)
            continue
        lo, hi = v[int(0.025 * (len(v) - 1))], v[int(0.975 * (len(v) - 1))]
        wl, wh = wilson(n / d, d / design_effect(n / d, d, v))
        metrics[k] = Metric(k, n, d, min(lo, wl), max(hi, wh))
    costs = [r["cost_usd"] for r in rows]
    lat = sorted(r["latency_ms"] for r in rows if r["latency_ms"] is not None)
    m7 = {"cost_per_100_usd": round(100 * sum(costs) / len(costs), 4) if costs else None,
          "latency_p50_ms": lat[len(lat) // 2] if lat else None,
          "latency_p95_ms": lat[min(len(lat) - 1, int(0.95 * len(lat)))] if lat else None}
    return {"metrics": metrics, "M7": m7, "items": len(rows), "clusters": len(cl), "pairs": len(pair_ids),
            "seed": seed, "resamples": resamples}


SMALL = 20   # methodology §5: a breakdown cell under this many items is shown greyed, never dropped


def breakdowns(rows: list[dict], items: dict[str, dict], pair_of: dict[str, str | None],
               resamples: int = RESAMPLES) -> list[dict]:
    """Every metric by domain, by unanswerable kind, by label method and by question author (methodology §5). A kind
    cell holds only not-answerable items, so only M1, M4 and M6 apply there; empty metrics come back with den 0."""
    def author(i):
        return "model-drafted" if i["question"]["author"]["kind"] == "model" else "human-written"
    dims = [("domain", lambda i: i["domain"]),
            ("unanswerable kind", lambda i: None if i["label"]["answerable"] else i["label"]["unanswerable_kind"]),
            ("label method", lambda i: i["provenance"]["label_method"]),
            ("question author", author)]
    out = []
    for dim, f in dims:
        for value in sorted({f(items[r["item_id"]]) for r in rows} - {None}):
            sub = [r for r in rows if f(items[r["item_id"]]) == value]
            s = score(sub, pair_of, resamples=resamples)
            out.append({"dim": dim, "value": value, "items": len(sub), "small": len(sub) < SMALL,
                        "metrics": s["metrics"]})
    return out


def stability(main: list[dict], repeat: list[dict]) -> dict:
    """Decision agreement between a model's main run and its repeat, on the items in both (methodology §7)."""
    first = {r["item_id"]: r["class"] for r in main}
    both = [r for r in repeat if r["item_id"] in first]
    same = sum(1 for r in both if r["class"] == first[r["item_id"]])
    return {"n": len(both), "same": same}


# ---- spancheck cross-check ----

def spancheck_check(rows: list[dict], texts: dict[str, dict[str, str]]) -> dict:
    """Run spancheck 0.3.1's own graders over the recorded replies. Every citation's `found` must equal spancheck's
    provenance verdict, and spancheck's abstention grade must agree with M1/M2 on every non-INVALID reply. Any
    disagreement is listed."""
    import spancheck
    from spancheck import Case, Output, citation_accuracy, evaluate
    from spancheck.graders import abstention_correct
    from spancheck.span import verify_citation

    by_id = {r["item_id"]: r for r in rows}
    cases = [Case(r["item_id"], r["item_id"], meta={"answerable": bool(r["answerable"])})
             for r in rows if r["answerable"] is not None and r["class"] != "INVALID"]

    def output_for(item_id: str) -> Output:
        r = by_id[item_id]
        return Output(answer=r["answer"], contexts=list(texts[item_id].values()),
                      citations=[{"span": c["quote"], "claim": c["claim"]} for c in r["citations"]],
                      abstained=r["class"] == "ABSTAIN", latency_ms=r["latency_ms"] or 0.0)

    run = evaluate(cases, output_for, graders=[abstention_correct(), citation_accuracy(claim_split=True)])
    disagree = []
    support = [0, 0]
    for cr in run.results:
        r = by_id[cr.case_id]
        expect_ok = (r["class"] == "ABSTAIN") if r["answerable"] is False else (r["class"] == "ANSWER")
        if cr.grades[0].passed != expect_ok:
            disagree.append(f"{cr.case_id}: abstention grade {cr.grades[0].passed}, ours {expect_ok}")
        for c in r["citations"]:
            v = verify_citation({"span": c["quote"], "claim": c["claim"]}, list(texts[cr.case_id].values()),
                                r["answer"], claim_split=True)
            if v.span_found != c["found"]:
                disagree.append(f"{cr.case_id}: citation found {c['found']}, spancheck {v.span_found}")
            if v.span_found:
                support[0] += int(v.claim_supported)
                support[1] += 1
    return {"spancheck_version": spancheck.__version__ if hasattr(spancheck, "__version__") else "0.3.1",
            "cases": len(cases), "disagreements": disagree, "lexical_support": tuple(support)}
