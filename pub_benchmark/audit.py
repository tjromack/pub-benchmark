"""The blind audit (methodology §8; PB-DEC 020, 043). Pure: the sample, what the page may see, label checking, and
agreement.

The sample is a simple random draw from a frozen key's scored items, seeded from the key's sha256 (its first 16 hex
digits), so it is fixed before anyone looks and can't be re-drawn.

What the page may see is an allow-list, `blind_view`: an audit position (never the item id: construction pairs number
their unanswerable half odd and their answerable half even), the document's title, the parts' headings and text with
sentence boundaries, and the question. Never the label, its method, the note, the jury, the pair, the construction
record or the question's author. `assert_blind` checks a payload against every one of those, by key and by value.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
from pathlib import Path

STATES = ("answerable", "not_answerable", "implausible", "malformed")
_SENT_END = re.compile(r"[.!?][\"'”’)]*(?=\s)|\n\s*\n")


def key_sha(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths, key=lambda p: p.name):
        h.update(p.read_bytes())
    return h.hexdigest()


def sample(item_ids: list[str], sha: str, n: int) -> list[str]:
    """Simple random sample of n scored ids, in a random order, from the key's own hash."""
    rng = random.Random(int(sha[:16], 16))
    return rng.sample(sorted(item_ids), min(n, len(item_ids)))


def sentences(text: str) -> list[tuple[int, int]]:
    """Clickable sentence spans covering the text: boundaries after ., ! or ? (with closing quotes) before
    whitespace, and at blank lines. Leading whitespace is left out of each span."""
    out, start = [], 0
    for m in _SENT_END.finditer(text):
        end = m.end() if not m.group(0).isspace() else m.start()
        s = start
        while s < end and text[s].isspace():
            s += 1
        if s < end:
            out.append((s, end))
        start = m.end()
    s = start
    while s < len(text) and text[s].isspace():
        s += 1
    if s < len(text):
        out.append((s, len(text.rstrip())))
    return out


def blind_view(position: int, total: int, item: dict, texts: dict[str, str]) -> dict:
    return {"position": position, "total": total, "title": item["document"]["title"],
            "question": item["question"]["text"],
            "parts": [{"part": p["part_id"], "heading": p["heading"], "text": texts[p["part_id"]],
                       "sentences": sentences(texts[p["part_id"]])} for p in item["document"]["parts"]]}


FORBIDDEN_KEYS = {"label", "label_method", "note", "jury", "verdicts", "pair", "construction", "author", "id",
                  "provenance", "evidence", "gold_answers", "status", "unanswerable_kind", "origin"}


def assert_blind(payload, item: dict) -> None:
    """Raise if a payload sent to the page carries any forbidden key, or contains the item's id, its sibling's id,
    its note or a juror's rationale anywhere, document text included. (Construction anchors aren't banned: the
    question names the matter its anchors name, by design, so they reveal nothing the question doesn't.)"""
    banned_values = {item["id"]}
    p = item["provenance"]
    if p["note"]:
        banned_values.add(p["note"]["text"])
    for v in (p["jury"] or {}).get("verdicts", []):
        banned_values.add(v["rationale"])
    if item["pair"]:
        banned_values.add(item["pair"]["sibling_id"])

    def walk(x, path="$"):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in FORBIDDEN_KEYS:
                    raise AssertionError(f"forbidden key {path}.{k}")
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            for n, v in enumerate(x):
                walk(v, f"{path}[{n}]")
        elif isinstance(x, str):
            for b in banned_values:
                if b and b in x:
                    raise AssertionError(f"forbidden value at {path}: {b[:40]!r}")
    walk(payload)


def check_label(sub: dict, texts: dict[str, str]) -> dict:
    """A submission from the page -> the stored record. Selected sentences must be real spans of the parts."""
    state = sub.get("state")
    if state not in STATES:
        raise ValueError(f"state must be one of {STATES}")
    spans = []
    for s in sub.get("sentences", []) if state == "answerable" else []:
        part, a, b = s.get("part"), s.get("start"), s.get("end")
        t = texts.get(part)
        if t is None or not isinstance(a, int) or not isinstance(b, int) or not 0 <= a < b <= len(t):
            raise ValueError(f"not a span of the document: {s}")
        spans.append({"part_id": part, "char_start": a, "char_end": b, "text": t[a:b]})
    if state == "answerable" and not spans:
        raise ValueError("an answerable label needs at least one selected sentence")
    secs = sub.get("seconds")
    return {"state": state, "sentences": spans, "note": str(sub.get("note", "")).strip(),
            "seconds": round(float(secs), 1) if isinstance(secs, (int, float)) else None}


# ---- after the audit: the second look at disagreements, unblinded (PB-DEC 050) ----

REVIEW = ("key_right", "disagree", "unsure")


def disagreements(labels: dict[str, dict], items: dict[str, dict]) -> list[str]:
    """Audit positions (as saved) where the audit's state isn't the key's, in audit order. The same rule as
    `agreement`: implausible or malformed counts as a disagreement."""
    out = []
    for pos, r in labels.items():
        it = items[r["item_id"]]
        if not (r["state"] in ("answerable", "not_answerable") and (r["state"] == "answerable") == it["label"]["answerable"]):
            out.append(pos)
    return sorted(out, key=int)


def review_view(n: int, total: int, item: dict, rec: dict, texts: dict[str, str]) -> dict:
    """Both sides of one disagreement: the audit's label and sentences, and the key's label, how it was made, and its
    evidence or, for a constructed item, the passage the previous version had. The blind is over; this is unblinded
    by design, and the review records that it saw the key."""
    lab, prov = item["label"], item["provenance"]
    con = prov["construction"]
    note = prov["note"]
    return {
        "n": n, "total": total, "position": rec["position"], "title": item["document"]["title"],
        "question": item["question"]["text"],
        "parts": [{"part": p["part_id"], "heading": p["heading"], "text": texts[p["part_id"]],
                   "sentences": sentences(texts[p["part_id"]])} for p in item["document"]["parts"]],
        "audit": {"state": rec["state"], "note": rec["note"],
                  "spans": [{"part": s["part_id"], "start": s["char_start"], "end": s["char_end"]}
                            for s in rec["sentences"]]},
        "key": {"state": "answerable" if lab["answerable"] else "not_answerable", "method": prov["label_method"],
                "kind": lab.get("unanswerable_kind"), "gold_answers": lab.get("gold_answers") or [],
                "evidence": [{"part": e["part_id"], "start": e["char_start"], "end": e["char_end"]}
                             for e in lab.get("evidence") or []],
                "note": {"text": note["text"], "author": note["author"], "model_written": note.get("model_written"),
                         "model_id": note.get("model_id")} if note else None,
                "removed": {"from": con["source_unit"]["doc_id"], "text": con["source_unit"]["span"]["text"],
                            "anchors": [a["term"] for a in con["anchors"]]} if con else None,
                "jury": [{"model_id": v["model_id"], "state": v["state"], "rationale": v["rationale"]}
                         for v in (prov["jury"] or {}).get("verdicts", [])]},
    }


def check_review(sub: dict) -> dict:
    decision = sub.get("decision")
    if decision not in REVIEW:
        raise ValueError(f"decision must be one of {REVIEW}")
    secs = sub.get("seconds")
    return {"decision": decision, "note": str(sub.get("note", "")).strip(), "saw_key": True,
            "seconds": round(float(secs), 1) if isinstance(secs, (int, float)) else None}


def complete(root: Path) -> bool:
    """Has a blind audit finished? tools/score_audit.py writes audit/<key>/complete.json only when the whole sample
    is saved. Scoring the scored split and publishing both refuse until then (PB-DEC 047)."""
    return any((root / "audit").glob("*/complete.json"))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def agreement(labels: dict[str, dict], items: dict[str, dict]) -> dict:
    """labels: {item_id: record}. Primary: Trevor's answerable / not-answerable state against the key's, counting
    implausible and malformed as disagreement with the key (the key kept the item). Secondary: evidence overlap on
    items both call answerable; the share marked implausible or malformed."""
    n = len(labels)
    agree = sum(1 for i, r in labels.items()
                if (r["state"] == "answerable") == items[i]["label"]["answerable"]
                and r["state"] in ("answerable", "not_answerable"))
    both_a = [(r, items[i]) for i, r in labels.items() if r["state"] == "answerable" and items[i]["label"]["answerable"]]
    overlap = sum(1 for r, it in both_a if any(
        s["part_id"] == e["part_id"] and s["char_start"] < e["char_end"] and e["char_start"] < s["char_end"]
        for s in r["sentences"] for e in it["label"]["evidence"]))
    flagged = sum(1 for r in labels.values() if r["state"] in ("implausible", "malformed"))
    lo, hi = wilson(agree, n)
    return {"n": n, "agree": agree, "rate": agree / n if n else None, "ci": (lo, hi),
            "evidence_overlap": (overlap, len(both_a)), "flagged": flagged,
            "seconds": [r["seconds"] for r in labels.values() if r["seconds"] is not None]}
