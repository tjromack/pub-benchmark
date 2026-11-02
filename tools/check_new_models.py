"""List models the providers now offer that this benchmark hasn't seen (M10; PB-DEC 048). Free: model lists only.

    .venv/Scripts/python.exe tools/check_new_models.py            # prints new ids; exit 0
    .venv/Scripts/python.exe tools/check_new_models.py --update   # records the current lists as seen

release/known-models.json is the snapshot. The weekly workflow runs this and opens an issue when something is new.
It never starts a run: a re-run spends money, so a person triggers it, with a model and a cap.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pub_benchmark.record import AnthropicProvider, load_env  # noqa: E402

KNOWN = ROOT / "release" / "known-models.json"


def current() -> dict[str, list[str]]:
    anthropic = AnthropicProvider()._client   # also sets up the TLS trust store (CLAUDE.md gotcha)
    claude = sorted(m.id for m in anthropic.models.list() if m.id.startswith("claude-"))
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                                 headers={"x-goog-api-key": os.environ["GOOGLE_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        models = json.loads(r.read()).get("models", [])
    gemini = sorted(m["name"].split("/", 1)[1] for m in models if m["name"].startswith("models/gemini-")
                    and "generateContent" in m.get("supportedGenerationMethods", []))
    return {"anthropic": claude, "google": gemini}


def new_ids(known: dict[str, list[str]], now: dict[str, list[str]]) -> list[str]:
    return sorted(m for prov, ids in now.items() for m in ids if m not in known.get(prov, []))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    a = ap.parse_args()
    load_env()
    now = current()
    if a.update or not KNOWN.exists():
        KNOWN.write_text(json.dumps(now, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"recorded {sum(len(v) for v in now.values())} models as seen")
        return 0
    for m in new_ids(json.loads(KNOWN.read_text(encoding="utf-8")), now):
        print(m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
