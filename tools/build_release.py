"""Package the data a clean clone needs into one archive, and record what it must contain (M10, PB-DEC 041).
Adapted from filing-delta's tools/build_release.py at b4-input-v1.

    .venv/Scripts/python.exe tools/build_release.py [label]   # -> dist/pub-benchmark-data-<label>.tar.gz

The archive holds only what can't be regenerated here:
- data/finance       the filing-delta section texts and diffs (PB-DEC 024)
- data/cms/pdf       the Internet Archive captures of the Medicare chapters (PB-DEC 033)
- data/model-cache   every recorded model response
- data/runs          the recorded model runs
Everything else in data/ (the Medicare chapter texts) is rebuilt from these by tools/reproduce.py.
release/manifest.json (committed) records the archive's sha256 and a digest of each directory's contents, so
tools/fetch_release.py can verify the download and tools/reproduce.py what's on disk. The archive is deterministic
(sorted members, zeroed times and owners) and contains no .env, key or log.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENTS = ["data/finance", "data/cms/pdf", "data/model-cache", "data/runs"]
MANIFEST = ROOT / "release" / "manifest.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def files_of(rel: str) -> list[Path]:
    p = ROOT / rel
    if p.is_file():
        return [p]
    return sorted((f for f in p.rglob("*") if f.is_file() and f.suffix != ".part"), key=lambda f: f.as_posix())


def tree_digest(rel: str) -> tuple[str, int]:
    """sha256 over 'relative/posix/path<TAB>sha256\\n' for every file, in sorted order."""
    h, n = hashlib.sha256(), 0
    for f in files_of(rel):
        h.update(f"{f.relative_to(ROOT).as_posix()}\t{sha256_file(f)}\n".encode())
        n += 1
    return h.hexdigest(), n


def main() -> None:
    # A published release is never overwritten: a second build on the same day takes a revision label.
    label = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y-%m-%d")
    name = f"pub-benchmark-data-{label}.tar.gz"
    out = ROOT / "dist" / name
    out.parent.mkdir(exist_ok=True)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for rel in CONTENTS:
            for f in files_of(rel):
                ti = tar.gettarinfo(str(f), arcname=f.relative_to(ROOT).as_posix())
                ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname, ti.mode = 0, 0, 0, "", "", 0o644
                with f.open("rb") as fh:
                    tar.addfile(ti, fh)
    with out.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=6) as gz:
        gz.write(buf.getvalue())
    trees = {}
    for rel in CONTENTS:
        d, n = tree_digest(rel)
        trees[rel] = {"digest": d, "files": n}
    manifest = {"tag": f"data-{label}", "asset": name, "sha256": sha256_file(out), "bytes": out.stat().st_size,
                "contents": trees}
    MANIFEST.parent.mkdir(exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size / 1e6:.0f} MB; "
          + ", ".join(f"{k} {v['files']} files" for k, v in trees.items()))


if __name__ == "__main__":
    sys.exit(main())
