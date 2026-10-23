"""Download the data release named in release/manifest.json, verify it, and unpack it into data/ (M10, PB-DEC 041).
Adapted from filing-delta's tools/fetch_release.py at b4-input-v1.

    python tools/fetch_release.py                 # GitHub CLI (gh) if installed, else curl from the release URL
    python tools/fetch_release.py --from FILE     # a local copy of the archive (rehearsal before publishing)

Verifies the archive's sha256 against the committed manifest before unpacking, refuses any member that would land
outside data/, then checks each directory's digest.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_release import MANIFEST, sha256_file, tree_digest  # noqa: E402

REPO = "tjromack/pub-benchmark"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", type=Path)
    ap.add_argument("--no-gh", action="store_true")
    a = ap.parse_args()
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    archive = ROOT / "dist" / m["asset"]
    archive.parent.mkdir(exist_ok=True)
    if a.src:
        if a.src.resolve() != archive.resolve():
            shutil.copyfile(a.src, archive)
    elif not (archive.exists() and sha256_file(archive) == m["sha256"]):
        if shutil.which("gh") and not a.no_gh:
            subprocess.run(["gh", "release", "download", m["tag"], "--repo", REPO, "--pattern", m["asset"],
                            "--dir", str(archive.parent), "--clobber"], check=True, cwd=ROOT)
        else:
            # No GitHub CLI: the public release URL, fetched with curl (the OS trust store; CLAUDE.md TLS gotcha).
            url = f"https://github.com/{REPO}/releases/download/{m['tag']}/{m['asset']}"
            if subprocess.run(["curl", "-fSL", "--retry", "3", "-o", str(archive), url], cwd=ROOT).returncode:
                raise SystemExit(f"Couldn't download {url}. If the repository is private, install the GitHub CLI "
                                 "(gh) and log in, then run this again.")
    if sha256_file(archive) != m["sha256"]:
        raise SystemExit(f"{m['asset']}: sha256 doesn't match release/manifest.json; refusing to unpack.")
    data = (ROOT / "data").resolve()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            target = (ROOT / member.name).resolve()
            if not (member.isfile() or member.isdir()) or not str(target).startswith(str(data)):
                raise SystemExit(f"refusing archive member {member.name!r}")
        if hasattr(tarfile, "data_filter"):
            tar.extractall(ROOT, filter="data")     # also blocks links, devices and absolute paths
        else:
            tar.extractall(ROOT)
    for rel, want in m["contents"].items():
        got, n = tree_digest(rel)
        if got != want["digest"]:
            raise SystemExit(f"{rel}: contents don't match the manifest ({n} files vs {want['files']}).")
    print(f"data release {m['tag']} verified and unpacked ({m['bytes'] / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
