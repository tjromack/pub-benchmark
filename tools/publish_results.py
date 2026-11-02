"""Publish a results version: name the runs and the key the site will show (methodology §9; pins 7, 8; PB-DEC 047).

    .venv/Scripts/python.exe tools/publish_results.py --version v1 --key v1.1

A run on disk isn't a result. Only the runs named in results/index.json are shown, and this is the one thing that
writes it. It refuses unless the blind audit is complete and the methodology, with its limitations, is already
committed with no pending change (pin 7). Versions are appended and never replaced (pin 8). Repeat runs are never
leaderboard entries: they feed the stability table.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pub_benchmark import audit  # noqa: E402

INDEX = ROOT / "results" / "index.json"


def methodology_committed(root: Path) -> bool:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True).stdout.strip()
    return bool(git("log", "-1", "--format=%H", "--", "docs/methodology.md")) and \
        not git("status", "--porcelain", "--", "docs/methodology.md")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--key", required=True)
    a = ap.parse_args()
    if not audit.complete(ROOT):
        sys.exit("the blind audit isn't complete: nothing can be published (tools/score_audit.py)")
    if not methodology_committed(ROOT):
        sys.exit("docs/methodology.md must be committed, with no pending change, before results publish (pin 7)")
    if not (ROOT / "key" / a.key / "index.json").exists():
        sys.exit(f"no frozen key {a.key}")
    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {"versions": []}
    if any(v["version"] == a.version for v in index["versions"]):
        sys.exit(f"results {a.version} already exist; a version is never replaced (pin 8)")
    runs = []
    for rp in sorted((ROOT / "results" / "runs").glob("*/run.json")):
        if "repeat_sample" not in json.loads(rp.read_text(encoding="utf-8")):
            runs.append(rp.parent.name)
    if not runs:
        sys.exit("no runs to publish")
    index["versions"].append({"version": a.version, "key": a.key, "date": time.strftime("%Y-%m-%d"), "runs": runs})
    INDEX.write_text(json.dumps(index, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"results {a.version}: {len(runs)} runs against key {a.key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
