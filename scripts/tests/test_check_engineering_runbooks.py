"""Exercise documentation policy against isolated Git repositories."""

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_engineering_runbooks import check


def git(root, *args):
    return (
        subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)
        .decode()
        .strip()
    )


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def commit(root):
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "fixture")
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    git(tmp_path, "config", "user.name", "Fixture")
    write(tmp_path, "docs/engineering-runbook.md", "# Engineering runbook\n")
    write(tmp_path, "example-service/src/owner.py", "# Existing module\n")
    commit(tmp_path)
    return tmp_path


def test_commonmark_links_and_github_headings(repo):
    write(
        repo, "docs/source notes.md", "# Repeat `value`\n# Repeat `value`\n# 真實期間\n"
    )
    write(
        repo,
        "docs/engineering-runbook.md",
        """# Engineering runbook

[First](source%20notes.md#repeat-value)
[Duplicate][again]
[期間](source%20notes.md#真實期間)
![Diagram](diagram.svg)
[External](https://example.invalid/not-queried)
[Site route](/api/does-not-belong-to-repository)

[again]: <source notes.md#repeat-value-1>

`[not a link](missing-inline.md)`

```md
[not a link](missing-fenced.md)
```
""",
    )
    write(repo, "docs/diagram.svg", "<svg/>\n")
    errors, count = check(repo)
    assert errors == []
    assert count == 4


@pytest.mark.parametrize(
    "path",
    [
        "docs/engineering_runbook.md",
        "docs/Engineering-Runbook.md",
        "docs/ENGINEERING-RUNBOOK.MD",
        "docs/engineering-runbook-v2.md",
        "docs/2026-engineering-runbook.md",
        "docs/nested/engineering-runbook.md",
        "unknown-module/docs/engineering-runbook.md",
        "example-service/engineering-runbook.md",
    ],
)
def test_rejects_variants_and_wrong_locations(repo, path):
    # Model an actual Git case-only replacement on case-insensitive filesystems.
    if path.lower() == "docs/engineering-runbook.md":
        git(repo, "rm", "--quiet", "docs/engineering-runbook.md")
    write(repo, path, "# Wrong location\n")
    git(repo, "add", path)
    errors, _ = check(repo)
    assert len(errors) == 1
    assert path in errors[0]
    assert "use docs/engineering-runbook.md" in errors[0]


def test_accepts_supplement_under_existing_code_module(repo):
    write(
        repo,
        "example-service/docs/engineering-runbook.md",
        "# Supplement\n[Shared](../../docs/engineering-runbook.md)\n",
    )
    assert check(repo)[0] == []


@pytest.mark.parametrize(
    "href, reason",
    [
        ("missing.md", "missing file"),
        ("#missing", "missing heading"),
        ("../../outside.md", "outside repository"),
    ],
)
def test_managed_broken_link(repo, href, reason):
    write(repo, "docs/engineering-runbook.md", f"# Guide\n[Target]({href})\n")
    errors, _ = check(repo)
    assert len(errors) == 1
    assert reason in errors[0]


@pytest.mark.parametrize("change", ["delete", "move", "heading"])
def test_incoming_regression_from_document_outside_managed_scope(repo, change):
    write(repo, "docs/target.md", "# Original\n")
    write(repo, "archive/consumer.md", "[Result](../docs/target.md#original)\n")
    base = commit(repo)
    if change == "heading":
        write(repo, "docs/target.md", "# Renamed\n")
    else:
        (repo / "docs/target.md").unlink()
        if change == "move":
            write(repo, "docs/moved.md", "# Original\n")
    errors, _ = check(repo, base)
    assert len(errors) == 1
    assert "archive/consumer.md" in errors[0]


def test_move_with_updated_incoming_link_passes(repo):
    write(repo, "docs/target.md", "# Original\n")
    write(repo, "archive/consumer.md", "[Result](../docs/target.md#original)\n")
    base = commit(repo)
    (repo / "docs/target.md").rename(repo / "docs/moved.md")
    write(repo, "archive/consumer.md", "[Result](../docs/moved.md#original)\n")
    assert check(repo, base)[0] == []


def test_unrelated_legacy_breakage_does_not_block(repo):
    write(repo, "docs/target.md", "# Original\n")
    write(
        repo,
        "archive/consumer.md",
        "[Old](../docs/target.md#already-missing)\n[Other](absent.md)\n",
    )
    base = commit(repo)
    write(repo, "docs/target.md", "# Original\nNew prose.\n")
    assert check(repo, base)[0] == []
    write(repo, "archive/consumer.md", "[New mistake](../docs/target.md#new-missing)\n")
    errors, _ = check(repo, base)
    assert len(errors) == 1
    assert "new-missing" in errors[0]


def test_new_outgoing_links_in_changed_secondary_document_are_checked(repo):
    write(repo, "docs/design.md", "# Design\n[Existing](prior-gap.md)\n")
    base = commit(repo)
    write(
        repo,
        "docs/design.md",
        "# Design\n[Existing](prior-gap.md)\n[New](new-gap.md#contract)\n",
    )
    errors, _ = check(repo, base)
    assert errors == ["docs/design.md: new-gap.md#contract: missing file"]


def test_deleted_non_markdown_asset_is_checked_from_unchanged_document(repo):
    write(repo, "docs/example.md", "[Fixture](example.json)\n")
    write(repo, "docs/example.json", "{}\n")
    base = commit(repo)
    (repo / "docs/example.json").unlink()
    errors, _ = check(repo, base)
    assert errors == ["docs/example.md: example.json: missing file"]


def test_removed_directory_is_checked_from_unchanged_document(repo):
    write(repo, "docs/example.md", "[Fixtures](fixtures/)\n")
    write(repo, "docs/fixtures/example.json", "{}\n")
    base = commit(repo)
    (repo / "docs/fixtures/example.json").unlink()
    errors, _ = check(repo, base)
    assert errors == ["docs/example.md: fixtures/: missing file"]


def test_no_document_change_still_returns_success(repo):
    base = git(repo, "rev-parse", "HEAD")
    write(repo, "example-service/src/owner.py", "# Code-only change\n")
    assert check(repo, base)[0] == []


def test_cli_reports_failure_then_success_without_mutating_files(repo):
    script = Path(__file__).resolve().parents[1] / "check_engineering_runbooks.py"
    write(repo, "docs/engineering-runbook.md", "[Missing](missing.md)\n")
    before = git(repo, "status", "--porcelain")
    result = subprocess.run(
        [sys.executable, str(script), "--root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "missing file" in result.stdout
    assert git(repo, "status", "--porcelain") == before
    write(repo, "docs/missing.md", "# Recovered\n")
    result = subprocess.run(
        [sys.executable, str(script), "--root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "0 errors" in result.stdout
