"""Freeze the answer key (M6; methodology §9, PB-DEC 045).

    .venv/Scripts/python.exe tools/freeze_key.py --version v1.0

Every labeled candidate becomes `scored`. The key files key/<version>/{finance,medicare}.jsonl hold exactly the
scored items, and key/<version>/index.json records each file's sha256 and the key's combined sha256, whose first 16
hex digits seed the blind audit's sample (PB-DEC 020). A key is written once: run again, it must come out byte for
byte, or nothing is written. Writes docs/key-<version>.md, the key's makeup. Run it after the builders and the jury,
which tools/reproduce.py does.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from pub_benchmark import audit  # noqa: E402
from pub_benchmark.corpus import load_corpora  # noqa: E402
from pub_benchmark.validate import load, validate  # noqa: E402
from run_jury import source_of  # noqa: E402

DOMAINS = ("finance", "medicare")


def dump(items) -> str:
    return "".join(json.dumps(i, sort_keys=True, ensure_ascii=False) + "\n" for i in items)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    a = ap.parse_args()
    data = {d: load(ROOT / "dataset" / f"{d}.jsonl") for d in DOMAINS}
    pending = [i["id"] for d in DOMAINS for i in data[d] if i["status"]["state"] == "candidate" and i["label"] is None]
    if pending:
        sys.exit(f"{len(pending)} candidates have no label yet ({pending[:3]}); finish the jury first")
    for d in DOMAINS:
        for i in data[d]:
            if i["status"]["state"] == "candidate":
                i["status"] = {"state": "scored", "reason": None}
    problems = validate(data["finance"] + data["medicare"], load_corpora(ROOT))
    if problems:
        print("\n".join(problems[:20]))
        sys.exit(f"{len(problems)} validation problems; nothing frozen")
    kdir = ROOT / "key" / a.version
    files = {f"{d}.jsonl": dump([i for i in data[d] if i["status"]["state"] == "scored"]) for d in DOMAINS}
    if kdir.exists():
        for name, body in files.items():
            if (kdir / name).read_text(encoding="utf-8") != body:
                sys.exit(f"key {a.version} exists and {name} would differ; a frozen key is never overwritten "
                         "(make a new version)")
    kdir.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (kdir / name).write_text(body, encoding="utf-8", newline="\n")
    sha = audit.key_sha(sorted(kdir.glob("*.jsonl")))
    scored = [i for d in DOMAINS for i in data[d] if i["status"]["state"] == "scored"]
    index = {"version": a.version, "sha256": sha, "audit_seed": sha[:16],
             "files": {n: hashlib.sha256(b.encode("utf-8")).hexdigest() for n, b in sorted(files.items())},
             "items": len(scored)}
    (kdir / "index.json").write_text(json.dumps(index, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                     newline="\n")
    for d in DOMAINS:
        (ROOT / "dataset" / f"{d}.jsonl").write_text(dump(data[d]), encoding="utf-8", newline="\n")

    by = Counter((i["domain"], "answerable" if i["label"]["answerable"] else "not answerable") for i in scored)
    meth = Counter((i["domain"], i["provenance"]["label_method"]) for i in scored)
    src = Counter((i["domain"], source_of(i)) for i in scored)
    kinds = Counter((i["domain"], i["label"]["unanswerable_kind"]) for i in scored if not i["label"]["answerable"])
    authors = Counter((i["domain"], i["question"]["author"]["kind"] + ":" + i["question"]["author"]["id"])
                      for i in scored)
    pairs = sum(1 for i in scored if i["pair"] and any(j["id"] == i["pair"]["sibling_id"] for j in scored)) // 2
    L = [f"# Key {a.version}", "",
         f"Frozen by `tools/freeze_key.py`. sha256 `{sha}`; the blind audit's sample is seeded from `{sha[:16]}` "
         "(PB-DEC 020). The key holds every scored item, and is never overwritten: corrections make a new version.",
         "", f"- **{len(scored)} scored items**; {pairs} complete answerable/unanswerable pairs.", ""]
    for title, c in (("Labels", by), ("How each label was made", meth), ("Where each item came from", src),
                     ("Unanswerable kinds", kinds), ("Question authors", authors)):
        L += [f"## {title}", "", "| Domain | Value | Items |", "|---|---|---|"]
        L += [f"| {d} | {v} | {n} |" for (d, v), n in sorted(c.items())] + [""]
    (ROOT / "docs" / f"key-{a.version}.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(f"key {a.version}: {len(scored)} items, sha256 {sha[:16]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
