"""Copy the finance corpus out of a filing-delta checkout (PB-DEC 024).

Run with filing-delta's own Python, because it imports filing-delta to read its catalog and its QA scoping:

    C:/dev/filing-delta/.venv/Scripts/python.exe tools/extract_filing_delta.py --filing-delta C:/dev/filing-delta

Writes, under this repo:
- data/finance/sections/<accession>/<section>.txt   the canonical section texts, byte for byte (gitignored)
- data/finance/diffs/<pair>.json                    filing-delta's year-over-year diffs, byte for byte (gitignored)
- corpus/finance.json                               the filing catalog, every part's sha256, every diff's sha256
- corpus/build3-scopes.json                         the sections Build 3's jury was shown for each of its 60 items

The checkout must be at tag b4-input-v1, the tag the inputs in inputs/filing-delta/ came from.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = "b4-input-v1"
DATA_RELEASE = "data-2026-10-20b"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8",
                    newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--filing-delta", type=Path, required=True)
    fd = ap.parse_args().filing_delta.resolve()
    commit = subprocess.run(["git", "-C", str(fd), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    tagged = subprocess.run(["git", "-C", str(fd), "rev-parse", f"{TAG}^{{commit}}"], capture_output=True, text=True,
                            check=True).stdout.strip()
    if commit != tagged:
        sys.exit(f"{fd} is at {commit[:7]}, not {TAG} ({tagged[:7]})")

    sys.path.insert(0, str(fd))
    sys.path.insert(0, str(fd / "tools"))
    from filing_delta.qa.index import catalog
    from filing_delta.qa.scope import ALIASES
    import qa_jury

    urls = {}
    for line in (fd / "corpus" / "manifest.csv").read_text(encoding="utf-8").splitlines()[1:]:
        cols = line.split(",")
        urls[cols[5]] = cols[-1]

    src_sections = fd / "data" / "sections"
    out_sections = ROOT / "data" / "finance" / "sections"
    filings = []
    for f in sorted(catalog(fd), key=lambda f: (f.cik, f.period_end, f.form)):
        parts = {}
        for sec in f.sections:
            b = (src_sections / f.accession / f"{sec}.txt").read_bytes()
            dest = out_sections / f.accession / f"{sec}.txt"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b)
            parts[sec] = {"sha256": sha(b), "chars": len(b.decode("utf-8"))}
        filings.append({"accession": f.accession, "cik": f.cik, "company": ALIASES[f.cik][0], "form": f.form,
                        "period_end": f.period_end, "fiscal_year": f.fiscal_year, "fiscal_period": f.fiscal_period,
                        "url": urls[f.accession], "parts": parts})

    out_diffs = ROOT / "data" / "finance" / "diffs"
    out_diffs.mkdir(parents=True, exist_ok=True)
    diffs = []
    for p in sorted((fd / "data" / "diffs").glob("*.json")):
        b = p.read_bytes()
        (out_diffs / p.name).write_bytes(b)
        d = json.loads(b)
        diffs.append({"file": p.name, "sha256": sha(b), "cik": d["cik"], "section": d["section"],
                      "old": d["old"]["accession"], "new": d["new"]["accession"], "state": d["state"],
                      "flags": d.get("flags", [])})

    write_json(ROOT / "corpus" / "finance.json", {
        "source": {"repo": "https://github.com/tjromack/filing-delta", "tag": TAG, "commit": commit,
                   "data_release": DATA_RELEASE},
        "filings": filings, "diffs": diffs})

    scopes = {}
    for it in qa_jury.items():
        n = int(it["id"].removeprefix("QA"))
        scopes[f"fd-qa-{n:02d}"] = [dict(zip(("accession", "section"), s["key"].split("|"))) for s in it["sections"]]
    write_json(ROOT / "corpus" / "build3-scopes.json", scopes)
    print(f"{len(filings)} filings, {sum(len(f['parts']) for f in filings)} parts, {len(diffs)} diffs, "
          f"{len(scopes)} Build 3 scopes")


if __name__ == "__main__":
    main()
