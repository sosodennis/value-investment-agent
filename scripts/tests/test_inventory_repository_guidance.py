"""Verify the committed inventory ledger has a reproducible disposition."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.inventory_repository_guidance import build_inventory


SCRIPT = Path(__file__).resolve().parents[1] / "inventory_repository_guidance.py"
LEDGER = "docs/acceptance/issue-698/path-decisions.json"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


@pytest.mark.parametrize("matches_target", [True, False])
def test_strict_inventory_excludes_ledger_and_requires_committed_review(
    tmp_path, matches_target
):
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    git(tmp_path, "config", "user.name", "Fixture")
    script = tmp_path / "scripts" / SCRIPT.name
    script.parent.mkdir()
    shutil.copyfile(SCRIPT, script)
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "--quiet", "-m", "Baseline")
    baseline = git(tmp_path, "rev-parse", "HEAD")
    ledger = tmp_path / LEDGER
    ledger.parent.mkdir(parents=True)
    ledger.write_text(
        json.dumps(
            [
                {
                    "path": f"scripts/{SCRIPT.name}",
                    "blob": git(tmp_path, "rev-parse", f"HEAD:scripts/{SCRIPT.name}"),
                    "owner": "Repository guidance",
                    "evidence": "Verification command",
                    "reason": "Generates the disposition report.",
                    "disposition": "retain",
                }
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    git(tmp_path, "add", LEDGER)
    git(tmp_path, "commit", "--quiet", "-m", "Ledger")
    if not matches_target:
        with ledger.open("a", encoding="utf-8") as output:
            output.write("\n")
    report = tmp_path / "report.json"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "--base",
            baseline,
            "--review",
            str(ledger),
            "--output",
            str(report),
            "--require-complete",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    inventory = json.loads(report.read_text(encoding="utf-8"))
    assert inventory["baseline_paths"] == inventory["current_paths"] == 1
    assert inventory["excluded_metadata"] == [LEDGER]
    assert [row["path"] for row in inventory["paths"]] == [f"scripts/{SCRIPT.name}"]
    assert inventory["dispositions"] == {"retain": 1}
    assert result.returncode == (0 if matches_target else 1)
    if not matches_target:
        assert "review does not match the target ledger" in result.stderr


def test_build_inventory_reviews_other_paths_without_a_ledger_row():
    path = "docs/acceptance/issue-698/qualification-audit.json"
    baseline = {}
    current = {LEDGER: "ledger-blob", path: "evidence-blob"}

    rows = build_inventory(baseline, current, {})

    assert [(row["path"], row["disposition"]) for row in rows] == [
        (path, "needs_review")
    ]
