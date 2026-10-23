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
]


def main() -> int:
    killed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, rel, old, new in MUTANTS:
            work = Path(tmp) / "work"
            if work.exists():
                shutil.rmtree(work)
            for d in ("pub_benchmark", "tests", "schemas"):
                shutil.copytree(ROOT / d, work / d)
            p = work / rel
            src = p.read_text(encoding="utf-8")
            if src.count(old) != 1:
                print(f"STALE    {name}: the code it mutates has changed; update the mutant")
                return 2
            p.write_text(src.replace(old, new), encoding="utf-8")
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                               cwd=work, capture_output=True, text=True)
            ok = r.returncode != 0
            killed += ok
            print(f"{'killed  ' if ok else 'SURVIVED'} {name}")
    print(f"{killed}/{len(MUTANTS)} mutants killed")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
