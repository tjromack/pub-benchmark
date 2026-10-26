"""Run the jury over every unlabeled candidate and apply its labels (M3; labeling guide §6, PB-DEC 019, 034, 036).

    .venv/Scripts/python.exe tools/run_jury.py --pilot 4   # a few items first, at full price, to check the setup
    .venv/Scripts/python.exe tools/run_jury.py             # everything: Opus via a Message Batch, Gemini paced
    .venv/Scripts/python.exe tools/run_jury.py --offline   # replay only; rebuilds labels byte for byte

Jurors come from PB_JURY_MODELS, in order; the first juror's rationale becomes the item's note. Run it after the
builders (tools/build_finance.py, tools/build_medicare.py), which write unlabeled candidates. It labels only items no
jury has seen, so re-running is safe. Writes the labels into dataset/*.jsonl and docs/jury-report.md. Before any
paid call it estimates the Anthropic cost and refuses to start past the M3 budget.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pub_benchmark import jury  # noqa: E402
from pub_benchmark.corpus import load_corpora  # noqa: E402
from pub_benchmark.record import QuotaExhausted, Recorder, load_env, model_from_env, run_batch  # noqa: E402
from pub_benchmark.spend import cost, response_cost  # noqa: E402
from pub_benchmark.validate import load, validate  # noqa: E402

BUDGET_USD = 30.0          # Trevor's M3 cap (PB-DEC 036, approved 2026-10-22)
CHARS_PER_TOKEN = 2.9      # measured on these documents (PB-DEC 036)
DOMAINS = ("finance", "medicare")


def provider_of(model: str) -> str:
    if model.startswith("claude-"):
        return "anthropic"
    if model.startswith("gemini-"):
        return "google"
    raise ValueError(f"no provider for juror {model}")


def request_for(item, texts, model):
    return jury.anthropic_request(item, texts, model) if provider_of(model) == "anthropic" else \
        jury.google_request(item, texts, model)


def needs_jury(item) -> bool:
    return item["status"]["state"] in ("candidate", "dev") and item["provenance"]["jury"] is None


def source_of(item) -> str:
    """Where an item came from, read from its structure (which labeling never changes), not its decision field
    (which it does)."""
    p = item["provenance"]
    if p["origin"]:
        return "Build 3"
    if p["construction"] is not None:
        return "construction (not answerable)"
    if item["pair"]:
        return "construction sibling"
    return "drafted set"


def outcome_of(item) -> str:
    if item["status"]["state"] in ("contested", "excluded"):
        return item["status"]["state"]
    return "answerable" if item["label"]["answerable"] else "not_answerable"


def free_tier_order(items) -> list:
    """The order the free tier's 20 calls a day are spent in (PB-DEC 037): dev items first (they unblock M4), then
    a round-robin over (domain, source) groups, each group in a seeded order, so the first items keyed are a
    cross-section rather than one domain's first file."""
    seeded = lambda i: hashlib.sha256(f"pb-jury-order|{i['id']}".encode()).hexdigest()
    groups: dict = {}
    for i in items:
        groups.setdefault((i["domain"], source_of(i)), []).append(i)
    queues = [sorted(g, key=seeded) for _, g in sorted(groups.items())]
    rotation = []
    while any(queues):
        rotation += [q.pop(0) for q in queues if q]
    return sorted(rotation, key=lambda i: i["status"]["state"] != "dev")   # stable: keeps the rotation order


def estimate(items, corpora, model) -> float:
    """Conservative: no cache discount, 3,000 output tokens each, batch rate."""
    chars = sum(sum(p["chars"] for p in i["document"]["parts"]) for i in items)
    return cost(model, {"input_tokens": int(chars / CHARS_PER_TOKEN), "output_tokens": 3000 * len(items)}, batch=True)


def verdict(recorder, provider, req, texts, model, offline):
    """Parse and locate one juror's reply, re-asking once if a quote doesn't verify or the JSON is broken.
    -> (record, parsed, located, error)."""
    resp, _ = recorder.complete(provider, req)
    for attempt in (1, 2):
        try:
            v = jury.parse(resp["text"])
            loc = jury.locate_all(v["quotes"], texts) if v["state"] == "answerable" else jury.Located([], [], [])
            if not loc.missing or attempt == 2:
                if loc.missing:
                    return None, None, None, f"quotes not in the document after a re-ask: {loc.missing[:1]}"
                # the juror is the model that served the reply: "gemini-3.5-flash" is served by gemini-3.6-flash
                return jury.verdict_record(resp.get("model") or model, v, loc), v, loc, None
            missing = loc.missing
        except jury.VerdictError as e:
            if attempt == 2:
                return None, None, None, f"unparseable after a re-ask: {e}"
            missing = [f"(your reply was not valid JSON: {e})"]
        resp, _ = recorder.complete(provider, jury.reask(req, provider, resp["text"], missing))
    raise AssertionError


def apply(item, jurors_out, d):
    p = item["provenance"]
    states = [r["state"] for r in jurors_out]
    p["jury"] = {"agreement": "unanimous" if len(set(states)) == 1 else "split", "verdicts": jurors_out}
    first = jurors_out[0]
    if d["outcome"] in ("contested", "excluded"):
        item["status"] = {"state": d["outcome"], "reason": d["reason"]}
        return
    if p["label_method"] == "construction":
        return   # the code-made label stands; the jury agreed it isn't answerable
    if d["outcome"] == "answerable":
        item["label"] = {"answerable": True, "unanswerable_kind": None, "gold_answers": d["gold_answers"] or [""],
                         "evidence": d["evidence"]}
    else:
        item["label"] = {"answerable": False, "unanswerable_kind": d["kind"], "gold_answers": [], "evidence": []}
    p["label_method"] = "jury"
    p["note"] = {"text": first["rationale"], "author": "jury", "model_written": True, "model_id": first["model_id"]}
    p["decision"] = "PB-DEC 019"


LOCK = ROOT / "data" / "jury.lock"
STALE_S = 6 * 3600


def acquire_lock() -> bool:
    """One jury run at a time: the daily scheduled run and a manual run must never write the datasets together. A
    lock older than six hours is from a run that died, and is taken over."""
    import time

    LOCK.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        if time.time() - LOCK.stat().st_mtime < STALE_S:
            return False
        LOCK.unlink()
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    return True


def main() -> int:
    if not acquire_lock():
        print(f"another jury run holds {LOCK}; not starting")
        return 0
    try:
        return run()
    finally:
        LOCK.unlink(missing_ok=True)


def run() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--pilot", type=int, default=0, help="label only this many items per domain")
    ap.add_argument("--daily", type=int, default=20, help="new Gemini calls per run (the free tier allows 20 a day; "
                                                          "re-asks count); 0 for no cap")
    a = ap.parse_args()
    load_env()
    jurors = [m.strip() for m in model_from_env("PB_JURY_MODELS").split(",") if m.strip()]
    if len({provider_of(m) for m in jurors}) < 2:
        sys.exit("the jury needs at least two providers (PB-DEC 019)")
    corpora = load_corpora(ROOT)
    data = {dom: load(ROOT / "dataset" / f"{dom}.jsonl") for dom in DOMAINS}
    todo = []
    for dom in DOMAINS:
        mine = [i for i in data[dom] if needs_jury(i)]
        todo += mine[:a.pilot] if a.pilot else mine
    texts = {}
    for i in todo:
        c = corpora[i["domain"]]
        doc = c.by_doc_id(i["document"]["doc_id"])
        texts[i["id"]] = {p["part_id"]: c.text(doc.key, p["part_id"]) for p in i["document"]["parts"]}
    recorder = Recorder(offline=a.offline)
    reqs = {m: {i["id"]: request_for(i, texts[i["id"]], m) for i in todo} for m in jurors}

    paid = [m for m in jurors if provider_of(m) == "anthropic"]
    for m in paid:
        missing = [i for i in todo if not recorder.has("anthropic", reqs[m][i["id"]])]
        est = estimate(missing, corpora, m) * (2 if a.pilot else 1)
        print(f"{m}: {len(todo) - len(missing)} recorded, {len(missing)} to run; estimated at most ${est:.2f}")
        if missing and not a.offline and est > BUDGET_USD:
            sys.exit(f"estimated ${est:.2f} is over the ${BUDGET_USD:.0f} M3 budget; stopping before any call")
        if missing and not a.offline:
            if a.pilot:   # direct calls: quick, and they land in the same cache the batch would use
                for i in missing:
                    recorder.complete("anthropic", reqs[m][i["id"]])
            else:
                errors = run_batch(recorder, {i["id"].replace("-", "_"): reqs[m][i["id"]] for i in missing})
                if errors:
                    print(f"  {len(errors)} batch requests failed: {dict(Counter(errors.values()))}")

    results, problems = {}, []
    for m in jurors:
        prov = provider_of(m)
        fails = 0
        new_calls = 0
        for i in free_tier_order(todo) if prov == "google" else todo:
            uncached = not recorder.has(prov, reqs[m][i["id"]])
            if prov == "google" and uncached and a.daily and not a.offline and new_calls >= a.daily:
                problems.append(f"{i['id']}: {m} not run (today's {a.daily} free-tier calls are used; re-run tomorrow)")
                continue
            before = recorder.calls
            if prov == "google" and not a.offline and fails >= 3:
                problems.append(f"{i['id']}: {m} not run (stopped after 3 consecutive errors; re-run to resume)")
                continue
            try:
                rec, v, loc, err = verdict(recorder, prov, reqs[m][i["id"]], texts[i["id"]], m, a.offline)
                fails = 0
            except Exception as e:  # a provider error or an offline miss: leave the item unlabeled, say why
                rec, v, loc, err = None, None, None, f"{type(e).__name__}: {str(e)[:160]}"
                fails += 3 if isinstance(e, QuotaExhausted) else 1
            new_calls += recorder.calls - before
            if err:
                problems.append(f"{i['id']}: {m}: {err}")
            else:
                results.setdefault(i["id"], []).append((rec, v, loc))

    outcomes = Counter()
    labeled = {}
    for i in todo:
        rs = results.get(i["id"], [])
        if len(rs) < len(jurors):
            continue
        d = jury.decide(rs, construction=i["provenance"]["label_method"] == "construction")
        apply(i, [r for r, _, _ in rs], d)
        outcomes[d["outcome"]] += 1
        labeled[i["id"]] = (i, d, rs)
    for dom in DOMAINS:
        (ROOT / "dataset" / f"{dom}.jsonl").write_text(
            "".join(json.dumps(i, sort_keys=True, ensure_ascii=False) + "\n" for i in data[dom]), encoding="utf-8",
            newline="\n")
    errs = validate(data["finance"] + data["medicare"], corpora)

    spent = jury_spend(recorder.cache_dir)
    report(jurors, spent, data)
    print(f"{len(labeled)} labeled ({dict(outcomes)}); {len(problems)} not labeled; spend this run's items "
          f"${spent['anthropic']:.2f} Anthropic + ${spent['google']:.2f} Google; model calls {recorder.calls}, replayed "
          f"{recorder.hits}; {len(errs)} validation problems")
    for p in (problems + errs)[:15]:
        print("  ", p)
    return 1 if errs else 0


def jury_spend(cache_dir: Path) -> dict:
    """Every recorded jury response (pilot, batch, re-asks), at the rate it was billed, by provider."""
    total = {"anthropic": 0.0, "google": 0.0}
    for p in sorted(cache_dir.glob("*/*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        req = r["request"]
        system = req.get("system") if r["provider"] == "anthropic" else \
            req.get("body", {}).get("systemInstruction", {}).get("parts", [{}])[0].get("text")
        if system == jury.SYSTEM:
            total[r["provider"]] += response_cost(r["provider"], req["model"], r["response"])
    return total


def report(jurors, spent, data):
    """Describes the datasets' state, never the run that produced it, so a daily online run and an offline rebuild
    write the same report (M10 reproduction depends on it)."""
    all_items = [i for dom in DOMAINS for i in data[dom]]
    judged = [i for i in all_items if i["provenance"]["jury"]]
    waiting = [i for i in all_items if needs_jury(i)]
    agree = sum(1 for i in judged if i["provenance"]["jury"]["agreement"] == "unanimous")
    st = Counter((i["domain"], i["status"]["state"]) for i in all_items)
    L = ["# Jury report (M3)", "",
         "Generated by `tools/run_jury.py` from the recorded juror responses. It describes the datasets' state, not "
         "a particular run, so regenerating it offline reproduces it byte for byte. Labels here are **agreement "
         "among models**, not human judgments (PB-DEC 003); the blind audit (M7) measures their error rate.", "",
         f"- Jurors, in order: {', '.join(f'`{m}`' for m in jurors)}. Prompt `{jury.PROMPT_VERSION}`. Each saw the "
         "document parts, then the question and the guide's definitions; neither saw the other's verdict, the "
         "item's construction label or its drafter. A verdict records the model that served it.",
         (f"- **Items judged by both jurors: {len(judged)}.** They gave the same state on {agree} "
          f"({agree / len(judged):.0%}).") if judged else "- No items judged by both jurors yet.",
         f"- **Waiting for a verdict: {len(waiting)}.**",
         f"- Spend on the jury so far, every recorded call at the rate it was billed: Anthropic "
         f"**${spent['anthropic']:.2f}** (budget ${BUDGET_USD:.0f}); Google **${spent['google']:.2f}** (free tier "
         "until 2026-10-26, paid since; PB-DEC 037, 044).", "", "## Item states", "",
         "| Domain | State | Items |", "|---|---|---|"]
    for (dom, s), n in sorted(st.items()):
        L.append(f"| {dom} | {s} | {n} |")
    L += ["", "## Outcome by source (items judged by both jurors)", "", "| Domain | Source | Outcome | Items |",
          "|---|---|---|---|"]
    for (dom, src, o), n in sorted(Counter((i["domain"], source_of(i), outcome_of(i)) for i in judged).items()):
        L.append(f"| {dom} | {src} | {o} | {n} |")
    L += ["", "## Contested and excluded", "", "| Item | Source | State | Reason |", "|---|---|---|---|"]
    for i in judged:
        if i["status"]["state"] in ("contested", "excluded"):
            L.append(f"| {i['id']} | {source_of(i)} | {i['status']['state']} | "
                     f"{i['status']['reason'].replace('|', '/')} |")
    (ROOT / "docs" / "jury-report.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
