"""The site is a viewer (pin 1, PB-DEC 042): it reads only the exported files, through one module, and a published
export never carries dev runs."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def sources():
    return [p for p in SITE.rglob("*.ts*") if "node_modules" not in p.parts and ".next" not in p.parts
            and p.name != "next-env.d.ts"]


def test_only_lib_data_touches_the_filesystem_or_network():
    readers = [p.relative_to(SITE).as_posix() for p in sources()
               if re.search(r"node:fs|readFileSync|\bfetch\(|XMLHttpRequest", p.read_text(encoding="utf-8"))]
    assert readers == ["lib/data.ts"]


def test_published_export_has_no_dev_runs():
    results = json.loads((SITE / "data" / "results.json").read_text(encoding="utf-8"))
    assert results["dev"] == [] and all(not r["dev"] for r in results["published"])
