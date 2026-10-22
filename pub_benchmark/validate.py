"""Item validation: the JSON Schema, then every check a schema can't express (PB-DEC 021, 025).

- Ids are unique; every pair is reciprocal, and its two questions are the same once each names its own document.
- The document is in its domain's corpus, and every field naming it (locator, title, url, parts' hashes, lengths and
  headings) agrees with the committed catalog. Part texts are re-hashed on read.
- Every span is re-read: gold evidence, jury quotes, a construction's source unit, and an imported item's original
  evidence. Each must be the exact slice of its part's canonical text.
- Every construction label is re-checked by running the check again, with the code that made it.

`validate` returns a list of problems; an empty list means valid.
"""
from __future__ import annotations

import json
from collections import Counter
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from .construct import absence
from .corpus import CorpusError

ROOT = Path(__file__).resolve().parents[1]


@cache
def _schema_validator() -> Draft202012Validator:
    schema = json.loads((ROOT / "schemas" / "item.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _span(corpus, key: str, span: dict, where: str) -> list[str]:
    try:
        text = corpus.text(key, span["part_id"])
    except CorpusError as e:
        return [f"{where}: {e}"]
    s, e = span["char_start"], span["char_end"]
    if not 0 <= s < e <= len(text):
        return [f"{where}: offsets [{s}, {e}) outside {span['part_id']} (length {len(text)})"]
    if text[s:e] != span["text"]:
        return [f"{where}: text is not the part's slice [{s}, {e})"]
    return []


def _document(corpus, doc: dict) -> list[str]:
    try:
        f = corpus.by_doc_id(doc["doc_id"])
    except CorpusError as e:
        return [f"document: {e}"]
    out = []
    expect = {"title": f.title, "url": f.url, "version": f.version, "version_date": f.version_date,
              "locator": f.locator(), "text_release": corpus.text_release}
    out += [f"document.{k}: {doc[k]!r} does not match the catalog ({v!r})" for k, v in expect.items() if doc[k] != v]
    seen = set()
    for p in doc["parts"]:
        pid = p["part_id"]
        if pid in seen:
            out.append(f"document.parts: {pid} listed twice")
        seen.add(pid)
        meta = f.parts.get(pid)
        if meta is None:
            out.append(f"document.parts: {pid} is not a part of {f.doc_id}")
            continue
        if p["text_sha256"] != meta["sha256"] or p["chars"] != meta["chars"]:
            out.append(f"document.parts: {pid} hash or length does not match the catalog")
        if p["heading"] != f.heading(pid):
            out.append(f"document.parts: {pid} heading is not the standard heading")
        try:
            corpus.text(f.key, pid)
        except CorpusError as e:
            out.append(f"document.parts: {e}")
    return out


def _construction(corpus, item: dict) -> list[str]:
    c = item["provenance"]["construction"]
    out = []
    if c["code_sha"] != absence.code_sha():
        out.append(f"construction: made by check code {c['code_sha']}, current code is {absence.code_sha()}; rebuild")
    try:
        src = corpus.by_doc_id(c["source_unit"]["doc_id"])
    except CorpusError as e:
        return out + [f"construction.source_unit: {e}"]
    out += _span(corpus, src.key, c["source_unit"]["span"], "construction.source_unit")
    if out:
        return out
    doc = corpus.by_doc_id(item["document"]["doc_id"])
    if src.series != doc.series or src.version_date >= doc.version_date:
        out.append("construction: the source unit is not from an earlier version of the same document")
    parts = {p["part_id"]: corpus.text(doc.key, p["part_id"]) for p in item["document"]["parts"]}
    anchors = [absence.Anchor(a["term"], tuple(a["variants"])) for a in c["anchors"]]
    r = absence.check(anchors, c["source_unit"]["span"]["text"], parts)
    if not r.present_in_source:
        out.append(f"construction: anchors not in the source unit: {r.missing_from_source}")
    if not r.absent_from_parts:
        out.append(f"construction: anchors found in the parts shown: {r.found_in_parts}")
    return out


def validate_item(item: dict, corpora: dict) -> list[str]:
    errs = [f"schema: {e.json_path}: {e.message[:160]}" for e in _schema_validator().iter_errors(item)]
    if errs:
        return errs
    corpus = corpora.get(item["domain"])
    if corpus is None:
        return [f"domain: no corpus for {item['domain']!r}"]
    out = _document(corpus, item["document"])
    if out:
        return out
    key = corpus.by_doc_id(item["document"]["doc_id"]).key
    shown = {p["part_id"] for p in item["document"]["parts"]}
    if "{doc}" in item["question"]["text"]:
        out.append("question: an unfilled {doc} placeholder")
    label = item["label"] or {}
    for i, s in enumerate(label.get("evidence", [])):
        if s["part_id"] not in shown:
            out.append(f"label.evidence[{i}]: {s['part_id']} is not a part shown")
        out += _span(corpus, key, s, f"label.evidence[{i}]")
    for v in (item["provenance"]["jury"] or {}).get("verdicts", []):
        for i, s in enumerate(v["quotes"]):
            if s["part_id"] not in shown:
                out.append(f"jury {v['model_id']} quote {i}: {s['part_id']} is not a part shown")
            out += _span(corpus, key, s, f"jury {v['model_id']} quote {i}")
    if item["provenance"]["construction"] is not None:
        out += _construction(corpus, item)
    origin = item["provenance"]["origin"]
    for i, e in enumerate((origin or {}).get("original_item", {}).get("evidence", [])):
        meta = corpus.documents.get(e["accession"])
        if meta is None or meta.parts.get(e["section"], {}).get("sha256") != e["section_sha256"]:
            out.append(f"origin evidence[{i}]: its section hash does not match the corpus")
            continue
        out += _span(corpus, e["accession"], {"part_id": e["section"], "char_start": e["char_start"],
                                             "char_end": e["char_end"], "text": e["text"]}, f"origin evidence[{i}]")
    return out


def validate(items: list[dict], corpora) -> list[str]:
    """Problems across a whole dataset, each prefixed with the item id. `corpora` is {domain: corpus}, or one
    corpus."""
    if not isinstance(corpora, dict):
        corpora = {corpora.domain: corpora}
    out = []
    ids = Counter(it.get("id") for it in items)
    out += [f"{i}: id used {n} times" for i, n in ids.items() if n > 1]
    by_id = {it.get("id"): it for it in items}
    for it in items:
        out += [f"{it.get('id')}: {p}" for p in validate_item(it, corpora)]
    for it in items:
        pair = it.get("pair")
        if not pair:
            continue
        sib = by_id.get(pair["sibling_id"])
        if sib is None:
            out.append(f"{it['id']}: pair sibling {pair['sibling_id']} is missing")
            continue
        if not sib.get("pair") or sib["pair"] != {"pair_id": pair["pair_id"], "sibling_id": it["id"]}:
            out.append(f"{it['id']}: pair with {sib['id']} is not reciprocal")
            continue
        try:
            a, b = (corpora[x["domain"]].by_doc_id(x["document"]["doc_id"]) for x in (it, sib))
        except (CorpusError, KeyError):
            continue   # reported per item
        if a.doc_id == b.doc_id:
            out.append(f"{it['id']}: pair siblings ask the same document")
        if a.phrase not in it["question"]["text"]:
            out.append(f"{it['id']}: a paired question must name its document as {a.phrase!r}")
        if it["question"]["text"].replace(a.phrase, "{doc}") != sib["question"]["text"].replace(b.phrase, "{doc}"):
            out.append(f"{it['id']}: pair questions differ beyond the document each names")
    return out


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
