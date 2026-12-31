"""Verify the committed inventory ledger has a reproducible disposition."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.inventory_repository_guidance import (
    archived_qualification_tree,
    build_inventory,
)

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


def test_archive_keeps_paths_added_after_baseline_in_the_inventory(tmp_path):
    prefix = "docs/acceptance/issue-500-evidence/retained-execution-v70"
    path = f"{prefix}/README.md"
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    git(tmp_path, "config", "user.name", "Fixture")
    (tmp_path / prefix).mkdir(parents=True)
    (tmp_path / path).write_text("qualification")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "--quiet", "-m", "Introduce qualification")
    revision = git(tmp_path, "rev-parse", "HEAD")
    blob = git(tmp_path, "rev-parse", f"HEAD:{path}")
    subtree = git(tmp_path, "rev-parse", f"HEAD:{prefix}")
    index = {
        "archived_qualification_packets": {
            "v70": {
                "path": prefix + "/",
                "archive_commit": revision,
                "git_tree_oid": subtree,
            }
        }
    }
    index_path = "docs/acceptance/issue-500-evidence/archive-index.json"
    git(tmp_path, "rm", path)
    (tmp_path / index_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / index_path).write_text(json.dumps(index))
    git(tmp_path, "add", index_path)
    git(tmp_path, "commit", "--quiet", "-m", "Archive qualification")
    target = git(tmp_path, "rev-parse", "HEAD")
    archived = archived_qualification_tree(tmp_path, target)
    assert archived == {path: blob}
    assert (
        build_inventory({}, {}, {}, archived=archived)[0]["disposition"]
        == "needs_review"
    )
    decision = {
        "blob": blob,
        "owner": "Qualification owner",
        "evidence": revision,
        "reason": "Archived at the verified Git revision.",
        "disposition": "remove",
    }
    assert (
        build_inventory({}, {}, {path: decision}, archived=archived)[0]["disposition"]
        == "remove"
    )
    with pytest.raises(ValueError, match="stale review"):
        build_inventory(
            {}, {}, {path: {**decision, "blob": "wrong"}}, archived=archived
        )

    index["archived_qualification_packets"]["v70"]["git_tree_oid"] = "wrong"
    (tmp_path / index_path).write_text(json.dumps(index))
    git(tmp_path, "commit", "-qam", "Break archive tree pin")
    with pytest.raises(ValueError, match="archive tree mismatch"):
        archived_qualification_tree(tmp_path, git(tmp_path, "rev-parse", "HEAD"))
