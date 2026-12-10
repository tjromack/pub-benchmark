"""Mutation check: break the checking code one way at a time and confirm the test suite fails each time.

    .venv/Scripts/python.exe tools/mutation_check.py

Each mutant is applied to a temporary copy of the package and tests; the repo is never modified. A mutant that
survives means a test passes for the wrong reason or a check has no test.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MUTANTS = [
    ("variants ignored", "pub_benchmark/construct/absence.py",
     "return (self.term, *self.variants)", "return (self.term,)"),
    ("one anchor in the source is enough", "pub_benchmark/construct/absence.py",
     "return Result(not missing,", "return Result(len(missing) < len(anchors),"),
    ("no left word boundary", "pub_benchmark/text.py",
     'rf"(?<![\\w]){re.escape', 'rf"{re.escape'),
    ("no casefold", "pub_benchmark/text.py",
     ".casefold()).strip()", ").strip()"),
    ("construction not re-run", "pub_benchmark/validate.py",
     'if item["provenance"]["construction"] is not None:', "if False:"),
    ("pair questions not compared", "pub_benchmark/validate.py",
     'if it["question"]["text"].replace(a.phrase, "{doc}") != sib',
     'if False and it["question"]["text"].replace(a.phrase, "{doc}") != sib'),
    ("span text not compared", "pub_benchmark/validate.py",
     'if text[s:e] != span["text"]:', "if False:"),
    ("heading lookahead runs past other headings", "pub_benchmark/medicare/extract.py",
     "        if HEAD.match(n):\n            return False\n", ""),
    ("rewording counted as removal", "pub_benchmark/medicare/diff.py",
     "if best < KEEP:", "if True:"),
    ("an unreadable reply counted as an abstention", "pub_benchmark/runner.py",
     'return Classified("INVALID", "no JSON object" if text else "empty reply")', 'return Classified("ABSTAIN")'),
    ("any citation counted as found", "pub_benchmark/runner.py",
     "if nq and nq in norm(t)", "if nq"),
    ("INVALID counted as an abstention in M1", "pub_benchmark/score.py",
     'out["M1"] = (int(row["class"] == "ABSTAIN"), 1)', 'out["M1"] = (int(row["class"] in ("ABSTAIN", "INVALID")), 1)'),
    ("no Wilson floor on intervals", "pub_benchmark/score.py",
     "metrics[k] = Metric(k, n, d, min(lo, wl), max(hi, wh))", "metrics[k] = Metric(k, n, d, lo, hi)"),
    ("the audit page is sent the label", "pub_benchmark/audit.py",
     '"position": position, "total": total,', '"position": position, "total": total, "label": item.get("label"),'),
    ("the audit guide includes the worked examples", "tools/audit_server.py",
     r'(?=^### Unanswerable kinds)', r'(?=^## 4\.)'),
    ("saved labels count as a complete audit", "pub_benchmark/audit.py",
     '.glob("*/complete.json")', '.glob("*/*.json")'),
    ("the scored split is scored before the audit", "tools/score_runs.py",
     "if not audit.complete(ROOT):", "if False:"),
    ("results publish before the audit", "tools/publish_results.py",
     "if not audit.complete(ROOT):", "if False:"),
    ("an account error scored as the model's failure", "tools/run_models.py",
     "return status is not None and 400 <= status < 500", "return False"),
    ("a repeat run replays the main run", "pub_benchmark/record.py",
     'body = {"provider": provider, "request": request}\n    if salt:', 'body = {"provider": provider, "request": request}\n    if False:'),
    ("the review opens before the audit is complete", "tools/review_server.py",
     'if not (adir / "complete.json").exists():', "if False:"),
    ("a review decision isn't marked as made after seeing the key", "pub_benchmark/audit.py",
     '"saw_key": True,', '"saw_key": False,'),
    ("stability counts items only one run has", "pub_benchmark/score.py",
     'both = [r for r in repeat if r["item_id"] in first]', "both = repeat"),
]


COPY = ("pub_benchmark", "tests", "schemas", "tools", "docs")
SITE_SKIP = shutil.ignore_patterns("node_modules", ".next", "out", "data-dev")


def fresh(tmp: str) -> Path:
    """A scratch copy holding everything the tests read (except data/, whose tests skip without it)."""
    work = Path(tmp) / "work"
    if work.exists():
        shutil.rmtree(work)
    for d in COPY:
        shutil.copytree(ROOT / d, work / d)
    shutil.copytree(ROOT / "site", work / "site", ignore=SITE_SKIP)
    return work


def suite(work: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                          cwd=work, capture_output=True, text=True)


def main() -> int:
    killed = 0
    with tempfile.TemporaryDirectory() as tmp:
        # A mutant only counts as killed if the unmutated suite passes in the same copy. Without this check, a test
        # that fails in the copy for an unrelated reason (a file it reads that wasn't copied) kills every mutant.
        base = suite(fresh(tmp))
        if base.returncode != 0:
            print("BASELINE FAILS in the scratch copy; no mutant result would mean anything:")
            print(base.stdout[-2000:])
            return 2
        for name, rel, old, new in MUTANTS:
            work = fresh(tmp)
            p = work / rel
            src = p.read_text(encoding="utf-8")
            if src.count(old) != 1:
                print(f"STALE    {name}: the code it mutates has changed; update the mutant")
                return 2
            p.write_text(src.replace(old, new), encoding="utf-8")
            ok = suite(work).returncode != 0
            killed += ok
            print(f"{'killed  ' if ok else 'SURVIVED'} {name}")
    print(f"{killed}/{len(MUTANTS)} mutants killed")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
