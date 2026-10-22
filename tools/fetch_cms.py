"""Fetch every distinct Internet Archive capture of the Medicare Benefit Policy Manual's chapter PDFs (PB-DEC 030).

    .venv/Scripts/python.exe tools/fetch_cms.py           # fetches what isn't cached yet
    .venv/Scripts/python.exe tools/fetch_cms.py --offline # rebuilds the manifest from the cache; fails on a miss

CMS serves only each chapter's current PDF, so earlier revisions come from the archive's captures of the same CMS
URLs. Captures are listed through the archive's CDX index (status 200, PDF, one per distinct content digest, from
2016), and each is downloaded raw (the `id_` form). PDFs are cached by sha256 under data/cms/pdf/ (gitignored), and
corpus/cms-captures.json (committed) lists every capture with its hash. Requests are spaced at least 1.5 s apart,
with a User-Agent that names this project.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "cms" / "pdf"
MANIFEST = ROOT / "corpus" / "cms-captures.json"
UA = "pub-benchmark/0.1 (research benchmark; +https://github.com/tjromack/pub-benchmark)"
SINCE = "2016"
GAP_S = 1.5
CMS = "cms.gov/Regulations-and-Guidance/Guidance/Manuals/Downloads/"
# Chapter -> the file names CMS has used for it. Chapters 3 and 8 moved to a "...pdf.pdf" name at some point.
CHAPTERS = {f"{n:02d}": [f"bp102c{n:02d}.pdf"] for n in range(1, 17)}
CHAPTERS["03"].append("bp102c03pdf.pdf")
CHAPTERS["08"].append("bp102c08pdf.pdf")

_last = 0.0


def get(url: str) -> bytes:
    global _last
    wait = GAP_S - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                _last = time.monotonic()
                return r.read()
        except Exception as e:  # the archive is slow and drops connections; back off and retry
            _last = time.monotonic()
            if attempt == 3:
                raise
            print(f"  retry {attempt + 1} after {type(e).__name__}: {url[:90]}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise AssertionError


def captures(name: str) -> list[dict]:
    q = urllib.parse.urlencode({"url": CMS + name, "from": SINCE, "filter": ["statuscode:200", "mimetype:application/pdf"],
                                "collapse": "digest", "fl": "timestamp,original,digest", "output": "json"},
                               doseq=True)
    rows = json.loads(get(f"https://web.archive.org/cdx/search/cdx?{q}") or b"[]")
    return [dict(zip(rows[0], r)) for r in rows[1:]] if rows else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    import truststore  # TLS-inspecting proxy on this machine (CLAUDE.md gotcha)

    truststore.inject_into_ssl()
    old = {(c["chapter"], c["timestamp"]): c for c in json.loads(MANIFEST.read_text(encoding="utf-8"))["captures"]} \
        if MANIFEST.exists() else {}
    if a.offline:
        listed = list(old.values())
    else:
        listed = []
        for ch, names in CHAPTERS.items():
            for name in names:
                for c in captures(name):
                    listed.append({"chapter": ch, "timestamp": c["timestamp"], "cms_url": c["original"],
                                   "archive_url": f"https://web.archive.org/web/{c['timestamp']}id_/{c['original']}"})
            print(f"chapter {ch}: {sum(1 for x in listed if x['chapter'] == ch)} captures", file=sys.stderr)
    CACHE.mkdir(parents=True, exist_ok=True)
    out, fetched = [], 0
    for c in sorted(listed, key=lambda c: (c["chapter"], c["timestamp"])):
        prev = old.get((c["chapter"], c["timestamp"]))
        if prev and (CACHE / f"{prev['sha256']}.pdf").exists():
            out.append(prev)
            continue
        if a.offline:
            print(f"missing from cache: {c['chapter']} {c['timestamp']}", file=sys.stderr)
            return 1
        b = get(c["archive_url"])
        if not b.startswith(b"%PDF"):
            print(f"  not a PDF, skipped: {c['archive_url']}", file=sys.stderr)
            continue
        h = hashlib.sha256(b).hexdigest()
        (CACHE / f"{h}.pdf").write_bytes(b)
        fetched += 1
        out.append({**c, "sha256": h, "bytes": len(b)})
    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps({"source": "Internet Archive captures of CMS IOM Pub. 100-02 chapter PDFs",
                                    "since": SINCE, "captures": out}, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"{len(out)} captures ({fetched} fetched now) across {len({c['chapter'] for c in out})} chapters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
