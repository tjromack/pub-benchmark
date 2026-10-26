"""Run leaderboard models over a split (M4; methodology §4, PB-DEC 038).

    .venv/Scripts/python.exe tools/run_models.py --split dev --labeled-only --budget 5
    .venv/Scripts/python.exe tools/run_models.py --split dev --labeled-only --offline   # replay; must match

Models come from PB_LEADERBOARD_MODELS (or --models). Direct calls by default, so latency is measured; --batch for
half price without latency. Each (model, split) run is written once under data/runs/<split>/<run id>/ for the dev
slice (never published, methodology §9) or results/runs/ for scored splits (M8). Before any paid call, the
estimated cost is checked against --budget, less what earlier runs under this prompt already spent.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pub_benchmark import runner, runs  # noqa: E402
from pub_benchmark.corpus import load_corpora  # noqa: E402
from pub_benchmark.record import Recorder, load_env, model_from_env, run_batch  # noqa: E402
from pub_benchmark.spend import cost, response_cost  # noqa: E402
from pub_benchmark.validate import load  # noqa: E402

CHARS_PER_TOKEN = 2.9
OUT_TOKENS_EST = 2000
PARAMS: dict = {}   # every model at its provider defaults; recorded in each run's identity
DOMAINS = ("finance", "medicare")


def runner_spend(cache_dir: Path) -> float:
    total = 0.0
    for p in sorted(cache_dir.glob("*/*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        req = r["request"]
        system = req.get("system") if r["provider"] == "anthropic" else \
            (req.get("body", {}).get("systemInstruction", {}).get("parts", [{}])[0].get("text"))
        if system == runner.SYSTEM:
            total += response_cost(r["provider"], req["model"], r["response"])
    return total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["dev", "candidate", "scored"])
    ap.add_argument("--labeled-only", action="store_true")
    ap.add_argument("--models", default="")
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--budget", type=float, default=5.0, help="USD cap on this prompt's runs (PB-DEC 036)")
    ap.add_argument("--run-date", default=date.today().isoformat(), help="part of the run id; replay with the "
                    "original date")
    ap.add_argument("--replay", default="", help="a run directory: rerun exactly its items, model, split, mode and "
                    "date, offline; its files must come out byte for byte (M10 reproduction)")
    ap.add_argument("--items-from", default="", help="a run directory: use exactly its items, so a new model is "
                    "compared on the same set")
    a = ap.parse_args()
    load_env()
    paths = [ROOT / "dataset" / f"{d}.jsonl" for d in DOMAINS]
    all_items = {i["id"]: i for p in paths for i in load(p)}
    if a.replay:
        rd = Path(a.replay)
        meta = json.loads((rd / "run.json").read_text(encoding="utf-8"))
        ids = [json.loads(l)["item_id"] for l in (rd / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
        a.split, a.labeled_only, a.models, a.run_date = meta["split"], meta["labeled_only"], meta["model"], \
            meta["run_date"]
        a.batch, a.offline = meta["mode"] == "batch", True
        items = [all_items[i] for i in ids]
    elif a.items_from:
        rd = Path(a.items_from)
        meta = json.loads((rd / "run.json").read_text(encoding="utf-8"))
        a.split, a.labeled_only = meta["split"], meta["labeled_only"]
        items = [all_items[json.loads(l)["item_id"]]
                 for l in (rd / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    else:
        items = [i for i in all_items.values() if i["status"]["state"] == a.split]
        if a.labeled_only:
            items = [i for i in items if i["label"] is not None]
    models = [m.strip() for m in (a.models or model_from_env("PB_LEADERBOARD_MODELS")).split(",") if m.strip()]
    corpora = load_corpora(ROOT)
    texts = {}
    for i in items:
        c = corpora[i["domain"]]
        doc = c.by_doc_id(i["document"]["doc_id"])
        texts[i["id"]] = {p["part_id"]: c.text(doc.key, p["part_id"]) for p in i["document"]["parts"]}
    recorder = Recorder(offline=a.offline)
    reqs = {m: {i["id"]: runs.request_for(i, texts[i["id"]], m, PARAMS) for i in items} for m in models}

    spent = runner_spend(recorder.cache_dir)
    est = 0.0
    for m in models:
        for i in items:
            prov, r = reqs[m][i["id"]]
            if not recorder.has(prov, r):
                chars = sum(len(t) for t in texts[i["id"]].values())
                est += cost(m, {"input_tokens": int(chars / CHARS_PER_TOKEN), "output_tokens": OUT_TOKENS_EST},
                            batch=a.batch)
    print(f"{len(items)} items x {len(models)} models; spent under {runner.PROMPT_VERSION} so far ${spent:.2f}; "
          f"this run's new calls estimated ${est:.2f}; budget ${a.budget:.2f}")
    if est and not a.offline and spent + est > a.budget:
        sys.exit("over budget: stopping before any call")

    ds = runs.inputs_sha(items)
    out_root = (ROOT / "data" / "runs" / a.split) if a.split == "dev" else (ROOT / "results" / "runs")
    for m in models:
        if a.batch and not a.offline and runs.provider_of(m) == "anthropic":
            errs = run_batch(recorder, {i["id"].replace("-", "_"): reqs[m][i["id"]][1] for i in items})
            if errs:
                print(f"  {m}: {len(errs)} batch requests failed")
        rows = []
        for i in items:
            prov, r = reqs[m][i["id"]]
            try:
                resp, _ = recorder.complete(prov, r)
                err = None
            except Exception as e:   # a provider error is an INVALID reply, recorded with its reason
                resp, err = None, f"{type(e).__name__}: {str(e)[:160]}"
            rows.append(runs.response_row(i, texts[i["id"]], m, resp, err, a.batch))
        meta = {"run_date": a.run_date, "split": a.split, "labeled_only": a.labeled_only, "model": m,
                "params": PARAMS, "mode": "batch" if a.batch else "direct", "prompt": runner.PROMPT_VERSION,
                "prompt_hash": runner.prompt_hash(), "inputs_sha": ds, "items": len(rows)}
        run_id = f"{a.run_date}_{a.split}_{m}_{runner.prompt_hash()[:6]}_{'batch' if a.batch else 'direct'}"
        state = runs.write_once(out_root / run_id, meta, rows)
        cls = {k: sum(1 for r in rows if r["class"] == k) for k in ("ANSWER", "ABSTAIN", "INVALID")}
        usd = sum(r["cost_usd"] for r in rows)
        lat = sorted(r["latency_ms"] for r in rows if r["latency_ms"])
        p50 = lat[len(lat) // 2] if lat else None
        print(f"{m}: {state} {run_id} | {cls} | ${usd:.2f} | p50 {p50} ms")
    print(f"model calls {recorder.calls}, replayed {recorder.hits}; spent under {runner.PROMPT_VERSION} now "
          f"${runner_spend(recorder.cache_dir):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
