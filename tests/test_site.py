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


def test_nothing_is_published_or_scored_before_the_audit(tmp_path, monkeypatch):
    """PB-DEC 047: runs on disk aren't results. Without results/index.json the site shows none, and without a
    complete audit the scored split can't be scored or published."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from export_site import published_versions
    from pub_benchmark import audit
    assert published_versions(tmp_path) == []
    assert not audit.complete(tmp_path)
    (tmp_path / "audit" / "v1.0").mkdir(parents=True)
    (tmp_path / "audit" / "v1.0" / "labels.json").write_text("{}", encoding="utf-8")
    assert not audit.complete(tmp_path)                        # labels alone don't complete an audit
    (tmp_path / "audit" / "v1.0" / "complete.json").write_text("{}", encoding="utf-8")
    assert audit.complete(tmp_path)


def test_scoring_and_publishing_refuse_without_a_complete_audit(tmp_path, monkeypatch):
    """The tools themselves, not just audit.complete: each stops at the audit, before reading a label or a run."""
    import sys
    import pytest
    sys.path.insert(0, str(ROOT / "tools"))
    import publish_results
    import score_runs
    for tool, argv in ((score_runs, ["score_runs", "--split", "scored", "--key", "v1.0"]),
                       (publish_results, ["publish_results", "--version", "v1", "--key", "v1.0"])):
        monkeypatch.setattr(tool, "ROOT", tmp_path)
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit, match="blind audit"):
            tool.main()
