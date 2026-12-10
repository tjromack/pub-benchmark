"""The blind audit page, served on this computer (M7; methodology §8, PB-DEC 020, 043). Adapted from filing-delta's
tools/qa_label_server.py at b4-input-v1; the page is new.

    .venv/Scripts/python.exe tools/audit_server.py --key v1.0     # then open http://127.0.0.1:8766/
    .venv/Scripts/python.exe tools/audit_server.py --rehearsal    # a throwaway frame, for testing the page only

The sample is drawn from the frozen key's sha256 (pub_benchmark.audit.sample), so it is fixed before anyone looks.
The browser gets only what `blind_view` allows: an audit position, the document, the question, and the guide's
definitions (§1, §2 and the P1–P4 table, never §3's worked examples, which quote real items with their labels).
Every payload is checked by `assert_blind` before it is sent. Labels are saved after each item to
audit/<key>/labels.json (committed: they are the human record) and never served back. Listens on 127.0.0.1 only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pub_benchmark import audit  # noqa: E402
from pub_benchmark.corpus import load_corpora  # noqa: E402
from pub_benchmark.validate import load  # noqa: E402

PORT = 8766
N = 50   # PB-DEC 032


def guide_excerpt() -> str:
    """§1, §2 and the P1–P4 table of the labeling guide, without the worked examples (they name real items)."""
    md = (ROOT / "docs" / "labeling-guide.md").read_text(encoding="utf-8")
    s1 = re.search(r"^## 1\..*?(?=^## 3\.)", md, re.S | re.M).group(0)
    s3 = re.search(r"^## 3\..*?(?=^### Unanswerable kinds)", md, re.S | re.M).group(0)
    return s1 + s3


class Audit:
    def __init__(self, key: str | None, rehearsal: bool) -> None:
        corpora = load_corpora(ROOT)
        if rehearsal:
            pool = {i["id"]: i for d in ("finance", "medicare") for i in load(ROOT / "dataset" / f"{d}.jsonl")
                    if i["status"]["state"] in ("candidate", "scored") and i["label"] is not None}
            sha = audit.key_sha([ROOT / "dataset" / f"{d}.jsonl" for d in ("finance", "medicare")])
            self.out = ROOT / "data" / "audit-rehearsal" / "labels.json"
        else:
            kdir = ROOT / "key" / key
            paths = sorted(kdir.glob("*.jsonl"))
            if not paths:
                raise SystemExit(f"no frozen key at {kdir} (M6 freezes it)")
            pool = {i["id"]: i for p in paths for i in load(p) if i["status"]["state"] == "scored"}
            sha = audit.key_sha(paths)
            self.out = ROOT / "audit" / key / "labels.json"
        self.ids = audit.sample(list(pool), sha, N)
        self.items = pool
        self.sha = sha
        self.texts = {}
        for i in self.ids:
            it = pool[i]
            c = corpora[it["domain"]]
            doc = c.by_doc_id(it["document"]["doc_id"])
            self.texts[i] = {p["part_id"]: c.text(doc.key, p["part_id"]) for p in it["document"]["parts"]}
        self.guide = guide_excerpt()

    def labels(self) -> dict:
        return json.loads(self.out.read_text(encoding="utf-8")) if self.out.exists() else {}

    def view(self, pos: int) -> dict:
        iid = self.ids[pos - 1]
        v = audit.blind_view(pos, len(self.ids), self.items[iid], self.texts[iid])
        audit.assert_blind(v, self.items[iid])
        return v

    def save(self, pos: int, sub: dict) -> None:
        iid = self.ids[pos - 1]
        rec = audit.check_label(sub, self.texts[iid])
        data = self.labels()
        data[str(pos)] = {**rec, "item_id": iid, "position": pos, "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                          "key_sha": self.sha}
        self.out.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.out.with_suffix(".part")
        tmp.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8",
                       newline="\n")
        os.replace(tmp, self.out)

    def state(self) -> dict:
        return {"total": len(self.ids), "done": sorted(int(k) for k in self.labels()), "guide": self.guide}


def handler(a: Audit):
    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")

        def do_GET(self) -> None:
            if self.path == "/":
                self._send(200, (ROOT / "tools" / "audit_page.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/search.js":
                self._send(200, (ROOT / "tools" / "audit_search.js").read_bytes(), "text/javascript; charset=utf-8")
            elif self.path == "/api/state":
                self._json(200, a.state())
            elif m := re.fullmatch(r"/api/item/(\d+)", self.path):
                pos = int(m.group(1))
                if not 1 <= pos <= len(a.ids):
                    return self._json(404, {"error": "no such position"})
                self._json(200, a.view(pos))
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            m = re.fullmatch(r"/api/label/(\d+)", self.path)
            if not m or not 1 <= int(m.group(1)) <= len(a.ids):
                return self._json(404, {"error": "not found"})
            try:
                a.save(int(m.group(1)), json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            except (ValueError, json.JSONDecodeError) as e:
                return self._json(400, {"error": str(e)})
            self._json(200, {"saved": int(m.group(1))})

        def log_message(self, fmt: str, *args) -> None:
            if args and "POST" in str(args[0]):
                print("saved", str(args[0]).split()[1], flush=True)
    return H


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", help="the frozen key version under key/, e.g. v1.0")
    ap.add_argument("--rehearsal", action="store_true")
    ap.add_argument("--port", type=int, default=PORT)
    x = ap.parse_args()
    if not x.key and not x.rehearsal:
        sys.exit("give --key <version> (or --rehearsal, for testing the page)")
    a = Audit(x.key, x.rehearsal)
    srv = ThreadingHTTPServer(("127.0.0.1", x.port), handler(a))
    print(f"Audit of {len(a.ids)} items ({'rehearsal' if x.rehearsal else 'key ' + x.key}, sample seed "
          f"{a.sha[:16]}): http://127.0.0.1:{x.port}/   (Ctrl+C to stop; progress saves after every item)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
