from pathlib import Path
import ast
import subprocess
import sys

import pytest

from fundamental_service.architecture_guard import check


def test_fundamental_service_boundary_has_no_legacy_auth_or_agent_imports():
    root = Path(__file__).resolve().parents[1]
    assert check(root) == []


def test_equity_coverage_owner_does_not_import_http_composition():
    root = Path(__file__).resolve().parents[1]
    source = root / "src/fundamental_service/equity_coverage.py"
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = ["fundamental_service"][: 1 - node.level + 1]
                prefix = ".".join((*base, *((node.module or "").split("."))))
            else:
                prefix = node.module or ""
            imports.add(prefix)
            imports.update(
                f"{prefix}.{alias.name}" for alias in node.names if alias.name != "*"
            )
    assert "fundamental_service.app" not in imports


def test_content_publication_policy_does_not_import_snapshot_storage():
    root = Path(__file__).resolve().parents[1]
    source = root / "src/fundamental_service/content_publication.py"
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    imported_modules = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }
    assert "snapshots" not in imported_modules
    assert "fundamental_service.snapshots" not in imported_modules


def test_empty_award_coverage_commands_keep_their_help_entrypoints():
    for module in (
        "fundamental_service.equity_coverage",
        "fundamental_service.empty_award_coverage_runner",
    ):
        result = subprocess.run(
            [sys.executable, "-m", module, "--help"],
            capture_output=True,
            check=False,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert "--statement" in result.stdout
        assert "--source-revision" in result.stdout


def test_guard_excludes_third_party_environment_sources(tmp_path):
    dependency = tmp_path / ".venv/lib/site-packages/dependency.py"
    dependency.parent.mkdir(parents=True)
    dependency.write_bytes(b"# coding: cp1252\nmessage = '\x93vendor\x94'\n")
    owned = tmp_path / "src/package.py"
    owned.parent.mkdir()
    owned.write_text("import decimal\n")
    assert check(tmp_path) == []


@pytest.mark.parametrize("directory", ["src", "tests", "scripts"])
@pytest.mark.parametrize(
    "statement",
    [
        "import agents.private",
        "import decimal, agents.private",
        "from finance_agent_core import internal",
    ],
)
def test_guard_still_rejects_forbidden_imports_in_every_owned_root(
    tmp_path, directory, statement
):
    source = tmp_path / directory / "owned.py"
    source.parent.mkdir()
    source.write_text(statement + "\n")
    assert len(check(tmp_path)) == 1
    assert "forbidden import" in check(tmp_path)[0]


def test_guard_retains_legacy_marker_and_docker_composition_checks(tmp_path):
    source = tmp_path / "src/owned.py"
    source.parent.mkdir()
    source.write_text("def require" + "_auth(): pass\n")
    (tmp_path / "Dockerfile").write_text("FROM python:3.12\n")
    failures = check(tmp_path)
    assert any("legacy authentication marker" in failure for failure in failures)
    assert any("internal-contract package" in failure for failure in failures)


@pytest.mark.parametrize(
    "module",
    ["source_plan_contracts", "current_preparation", "original_source_plan"],
)
@pytest.mark.parametrize(
    "statement",
    [
        "from .preparation_runner import SourcePreparationPlanV2",
        "import fundamental_service.preparation_runner",
        "from fundamental_service import preparation_runner",
        "from . import preparation_runner",
    ],
)
def test_source_plan_policy_cannot_depend_on_runtime_composition(
    tmp_path, module, statement
):
    source = tmp_path / "src/fundamental_service" / f"{module}.py"
    source.parent.mkdir(parents=True)
    source.write_text(statement + "\n")
    assert any("imports runtime composition" in failure for failure in check(tmp_path))
