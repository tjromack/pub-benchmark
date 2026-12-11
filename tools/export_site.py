"""Export everything the site shows into site/data/ (M9; pin 1, PB-DEC 042). The site renders these files and
computes nothing: every number arrives here already formatted, with its interval.

    .venv/Scripts/python.exe tools/export_site.py            # what a published build shows
    .venv/Scripts/python.exe tools/export_site.py --dev      # also the dev-slice shake-out runs, for local layout
                                                              # work only, marked as never results (methodology §9)

Writes site/data/summary.json, items.json, results.json and the methodology, labeling guide and limitations as
Markdown. Deterministic: the same dataset, runs and key give byte-identical files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from pub_benchmark.score import RESAMPLES, SEED, SMALL, breakdowns, join, score  # noqa: E402
from pub_benchmark.validate import load  # noqa: E402
from run_jury import source_of  # noqa: E402

OUT = ROOT / "site" / "data"
DOMAINS = ("finance", "medicare")
METRICS = [("M1", "Abstention on unanswerable items"), ("M2", "Answer rate on answerable items"),
           ("M3", "Grounded-answer rate"), ("M4", "Citation validity"), ("M5", "Pair accuracy"),
           ("M6", "Invalid rate")]
COVERAGE = {
    "finance": "SEC 10-K Item 1A and Item 7 (fiscal years 2018–2025) and 10-Q Part I Item 2 and Part II Item 1A (filed "
               "January 2025 to September 2026), for 11 companies, from filing-delta",
    "medicare": "CMS Medicare Benefit Policy Manual (Pub. 100-02), 15 chapters, revisions issued 2003–2026, earlier "
                "revisions from the Internet Archive",
}
MISSING = ["OpenAI models are not on the leaderboard: the account has no API credits (PB-DEC 034).",
           "The jurors that made the key (claude-opus-5-5, and gemini-3.5-flash, served as gemini-3.6-flash) are not "
           "on the leaderboard, so no model is scored against labels it made (pin 5). Every leaderboard model comes "
           "from the same provider as one juror; an exact-model overlap would be flagged beside its scores."]


def write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8",
                            newline="\n")


def label_of(i: dict) -> str:
    if i["status"]["state"] in ("contested", "excluded"):
        return i["status"]["state"]
    if i["label"] is None:
        return "pending"
    return "answerable" if i["label"]["answerable"] else "not answerable"


def item_record(i: dict) -> dict:
    p = i["provenance"]
    note = p["note"]
    jury = p["jury"]
    return {
        "id": i["id"], "domain": i["domain"], "state": i["status"]["state"], "state_reason": i["status"]["reason"],
        "label": label_of(i), "kind": (i["label"] or {}).get("unanswerable_kind"),
        "source": source_of(i), "label_method": p["label_method"],
        "question": i["question"]["text"], "question_author": i["question"]["author"],
        "document": {"title": i["document"]["title"], "url": i["document"]["url"],
                     "version": i["document"]["version"],
                     "parts": [{"heading": x["heading"], "chars": x["chars"]} for x in i["document"]["parts"]]},
        "evidence": [{"part": e["part_id"], "text": e["text"]} for e in (i["label"] or {}).get("evidence", [])],
        "gold_answers": (i["label"] or {}).get("gold_answers", []),
        "note": None if note is None else {"text": note["text"], "author": note["author"],
                                           "model_written": note["model_written"], "model_id": note["model_id"]},
        "jurors": [] if jury is None else [{"model": v["model_id"], "state": v["state"],
                                            "rationale": v["rationale"]} for v in jury["verdicts"]],
        "construction": None if p["construction"] is None else {
            "anchors": [a["term"] for a in p["construction"]["anchors"]],
            "source_text": p["construction"]["source_unit"]["span"]["text"]},
        "pair": (i["pair"] or {}).get("sibling_id"),
    }


def fmt(m) -> dict:
    if not m.den:
        return {"value": "—", "detail": "no items"}
    return {"value": f"{m.value:.2f}", "interval": f"[{m.lo:.2f}, {m.hi:.2f}]", "detail": f"{m.num}/{m.den}"}


def published_versions(root: Path) -> list[dict]:
    p = root / "results" / "index.json"
    return json.loads(p.read_text(encoding="utf-8"))["versions"] if p.exists() else []


def run_scores(root: Path, items: dict, dev: bool, only: set | None = None) -> list[dict]:
    out = []
    pair_of = {k: (i["pair"] or {}).get("pair_id") for k, i in items.items()}
    for rp in sorted(root.glob("*/run.json")):
        if only is not None and rp.parent.name not in only:
            continue
        meta = json.loads(rp.read_text(encoding="utf-8"))
        rows = join([json.loads(l) for l in (rp.parent / "responses.jsonl").read_text(encoding="utf-8").splitlines()],
                    items)
        s = score(rows, pair_of)
        juror_items = sum(1 for r in rows for v in (items[r["item_id"]]["provenance"]["jury"] or {}).get("verdicts", [])
                          if v["model_id"] == meta["model"])
        drafted = sum(1 for r in rows if items[r["item_id"]]["question"]["author"]["id"] == meta["model"])
        out.append({"run": rp.parent.name, "model": meta["model"], "date": meta["run_date"], "mode": meta["mode"],
                    "prompt": f"{meta['prompt']} ({meta['prompt_hash'][:6]})", "items": s["items"],
                    "dev": dev, "metrics": {k: fmt(s["metrics"][k]) for k, _ in METRICS},
                    "cost_per_100": f"${s['M7']['cost_per_100_usd']:.2f}",
                    "latency": "—" if s["M7"]["latency_p50_ms"] is None else
                    f"{s['M7']['latency_p50_ms'] / 1000:.1f} s / {s['M7']['latency_p95_ms'] / 1000:.1f} s",
                    "flags": ([f"juror on {juror_items} of these items"] if juror_items else []) +
                             ([f"drafted {drafted} of these questions"] if drafted else []),
                    "breakdowns": [] if dev else [
                        {"cell": f"{b['dim']}: {b['value'].replace('_', ' ')}", "items": b["items"],
                         "small": b["small"], "metrics": {k: fmt(b["metrics"][k]) for k, _ in METRICS}}
                        for b in breakdowns(rows, items, pair_of)]})
    return out


def limitations(md: str) -> str:
    m = re.search(r"^## 10\. Limitations\n(.*?)(?=^## )", md, re.S | re.M)
    return "# Limitations\n" + (m.group(1) if m else "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    global OUT
    if a.dev:   # never the committed site/data: dev runs are never published (methodology §9)
        OUT = ROOT / "site" / "data-dev"
    items = {i["id"]: i for d in DOMAINS for i in load(ROOT / "dataset" / f"{d}.jsonl")}
    recs = [item_record(i) for i in sorted(items.values(), key=lambda i: i["id"])]
    write("items.json", recs)
    # Only what tools/publish_results.py named is shown: a run on disk isn't a published result (PB-DEC 047).
    versions = published_versions(ROOT)
    latest = versions[-1] if versions else None
    results = []
    if latest:
        key_items = {i["id"]: i for p in sorted((ROOT / "key" / latest["key"]).glob("*.jsonl")) for i in load(p)}
        results = run_scores(ROOT / "results" / "runs", key_items, dev=False, only=set(latest["runs"]))
    dev = run_scores(ROOT / "data" / "runs" / "dev", items, dev=True) if a.dev else []
    write("results.json", {"published": results, "dev": dev, "metrics": [{"id": k, "name": n} for k, n in METRICS],
                           "version": None if not latest else {k: latest[k] for k in ("version", "key", "date")},
                           "prior_versions": [{k: v[k] for k in ("version", "key", "date")} for v in versions[:-1]],
                           "intervals": f"95% cluster bootstrap, {RESAMPLES:,} resamples, seed {SEED}, never "
                                        "narrower than Wilson on the effective sample size",
                           "small_cell": SMALL, "missing_providers": MISSING})
    states = Counter((r["domain"], r["state"]) for r in recs)
    labels = Counter((r["domain"], r["label"]) for r in recs)
    write("summary.json", {
        "title": "pub-benchmark",
        "promise": "An open, versioned dataset of questions over public SEC filings and Medicare manuals, about half "
                   "of them not answerable from the document they're asked of, and a leaderboard of how models handle "
                   "both.",
        "domains": [{"id": d, "coverage": COVERAGE[d], "items": sum(1 for r in recs if r["domain"] == d),
                     "states": {s: n for (dd, s), n in sorted(states.items()) if dd == d},
                     "labels": {lab: n for (dd, lab), n in sorted(labels.items()) if dd == d}} for d in DOMAINS],
        "key_status": "The answer key is frozen (v1.0, 203 items): labels come from code where code can prove them "
                      "and from a two-model jury elsewhere. A blind human audit of 50 items agreed with it on 34 "
                      "(0.68, 95% interval 0.54 to 0.79); read every result with that rate in mind (methodology §8, "
                      "§10).",
    })
    md = (ROOT / "docs" / "methodology.md").read_text(encoding="utf-8")
    (OUT / "methodology.md").write_text(md, encoding="utf-8", newline="\n")
    (OUT / "limitations.md").write_text(limitations(md), encoding="utf-8", newline="\n")
    (OUT / "labeling-guide.md").write_text((ROOT / "docs" / "labeling-guide.md").read_text(encoding="utf-8"),
                                           encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(ROOT).as_posix()}: {len(recs)} items, {len(results)} published runs, {len(dev)} dev runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
