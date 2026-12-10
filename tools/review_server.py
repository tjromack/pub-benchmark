"""The second look at the audit's disagreements, served on this computer (PB-DEC 050). Unblinded by design.

    .venv/Scripts/python.exe tools/review_server.py --key v1.0     # then open http://127.0.0.1:8767/

The blind audit is over and its rate is committed (audit/<key>/complete.json); this page can't open before that.
For each item where the audit's state isn't the key's, it shows both sides: the audit's label and sentences, and the
key's label, how it was made, its evidence or the passage a constructed item's previous version had, and the jurors'
rationales (model-written). Trevor records key_right, disagree or unsure. Decisions are saved after each item to
audit/<key>/review.json (committed: a human record, marked as made after seeing the key). Disagree and unsure make
the item contested in the next key version. Listens on 127.0.0.1 only.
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
sys.path.insert(0, str(ROOT / "tools"))
from audit_server import guide_excerpt  # noqa: E402
from pub_benchmark import audit  # noqa: E402
from pub_benchmark.corpus import load_corpora  # noqa: E402
from pub_benchmark.validate import load  # noqa: E402

PORT = 8767


class Review:
    def __init__(self, key: str, root: Path = ROOT) -> None:
        adir = root / "audit" / key
        if not (adir / "complete.json").exists():
            raise SystemExit(f"the blind audit of key {key} isn't complete; the review opens only after it")
        items = {i["id"]: i for p in sorted((root / "key" / key).glob("*.jsonl")) for i in load(p)}
        self.labels = json.loads((adir / "labels.json").read_text(encoding="utf-8"))
        self.positions = audit.disagreements(self.labels, items)
        self.items = items
        self.out = adir / "review.json"
        corpora = load_corpora(root)
        self.texts = {}
        for pos in self.positions:
            it = items[self.labels[pos]["item_id"]]
            c = corpora[it["domain"]]
            doc = c.by_doc_id(it["document"]["doc_id"])
            self.texts[pos] = {p["part_id"]: c.text(doc.key, p["part_id"]) for p in it["document"]["parts"]}
        self.guide = guide_excerpt()

    def decisions(self) -> dict:
        return json.loads(self.out.read_text(encoding="utf-8")) if self.out.exists() else {}

    def view(self, n: int) -> dict:
        pos = self.positions[n - 1]
        rec = self.labels[pos]
        return audit.review_view(n, len(self.positions), self.items[rec["item_id"]], rec, self.texts[pos])

    def save(self, n: int, sub: dict) -> None:
        pos = self.positions[n - 1]
        rec = audit.check_review(sub)
        data = self.decisions()
        data[pos] = {**rec, "item_id": self.labels[pos]["item_id"], "position": int(pos),
                     "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        tmp = self.out.with_suffix(".part")
        tmp.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8",
                       newline="\n")
        os.replace(tmp, self.out)

    def state(self) -> dict:
        done = self.decisions()
        return {"total": len(self.positions), "guide": self.guide,
                "done": [n for n, pos in enumerate(self.positions, 1) if pos in done],
                "saved": {n: done[pos]["decision"] for n, pos in enumerate(self.positions, 1) if pos in done}}


def handler(r: Review):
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
                self._send(200, (ROOT / "tools" / "review_page.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/search.js":
                self._send(200, (ROOT / "tools" / "audit_search.js").read_bytes(), "text/javascript; charset=utf-8")
            elif self.path == "/api/state":
                self._json(200, r.state())
            elif m := re.fullmatch(r"/api/item/(\d+)", self.path):
                n = int(m.group(1))
                if not 1 <= n <= len(r.positions):
                    return self._json(404, {"error": "no such item"})
                self._json(200, r.view(n))
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            m = re.fullmatch(r"/api/review/(\d+)", self.path)
            if not m or not 1 <= int(m.group(1)) <= len(r.positions):
                return self._json(404, {"error": "not found"})
            try:
                r.save(int(m.group(1)), json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            except (ValueError, json.JSONDecodeError) as e:
                return self._json(400, {"error": str(e)})
            self._json(200, {"saved": int(m.group(1))})

        def log_message(self, fmt: str, *args) -> None:
            if args and "POST" in str(args[0]):
                print("saved", str(args[0]).split()[1], flush=True)
    return H


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--port", type=int, default=PORT)
    x = ap.parse_args()
    r = Review(x.key)
    srv = ThreadingHTTPServer(("127.0.0.1", x.port), handler(r))
    print(f"Review of {len(r.positions)} audit disagreements (key {x.key}): http://127.0.0.1:{x.port}/   "
          "(Ctrl+C to stop; each decision saves as you go)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
