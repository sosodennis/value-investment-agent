import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from select_fundamental_service_gate import fundamental_service_changed


def test_documentation_only_change_does_not_select_the_full_service_suite():
    assert not fundamental_service_changed(
        [
            "docs/research-paper/fundamental-service-architecture-review-2026-12-30.md",
            "AGENTS.md",
        ]
    )


def test_service_code_and_retained_test_inputs_select_the_full_service_suite():
    assert fundamental_service_changed(
        ["fundamental-service/src/fundamental_service/calculator.py"]
    )
    assert fundamental_service_changed(
        ["fundamental-service/tests/fixtures/retained/original.json"]
    )
    assert fundamental_service_changed(
        ["finance-agent-core/src/shared/internal_services/context.py"]
    )


def test_build_contract_and_service_compose_changes_select_the_full_service_suite():
    assert fundamental_service_changed(["contracts/openapi.json"])
    assert fundamental_service_changed(["scripts/generate-contracts.sh"])
    assert fundamental_service_changed(
        ["compose/verification/docker-compose.parser-actions.yml"]
    )


def test_service_gate_workflow_changes_select_the_full_service_suite():
    assert fundamental_service_changed(
        [".github/workflows/monorepo-contract-gates.yml"]
    )


def test_uncertain_or_shared_runtime_changes_keep_the_full_gate():
    assert fundamental_service_changed([])
    assert fundamental_service_changed(["internal-contracts/pyproject.toml"])
    assert fundamental_service_changed(["docs/acceptance/issue-500-acceptance.md"])
    assert fundamental_service_changed(["docs/research-paper/captured-source.json"])
    assert fundamental_service_changed(
        ["docs/research-paper/memo.md", "scripts/select_fundamental_service_gate.py"]
    )


def test_cli_selects_from_git_diff_nul_delimited_paths(tmp_path):
    script = Path(__file__).resolve().parents[1] / "select_fundamental_service_gate.py"
    output = tmp_path / "github-output"
    for paths, expected, eval_only in (
        ("docs/research-paper/architecture review.md\0", "false", "false"),
        (
            "docs/acceptance/issue-698/qualification-recovery-eval.json\0",
            "false",
            "true",
        ),
        (
            "docs/research-paper/architecture review.md\0internal-contracts/pyproject.toml\0",
            "true",
            "false",
        ),
    ):
        subprocess.run(
            [sys.executable, str(script), "--github-output", str(output)],
            input=paths,
            text=True,
            check=True,
        )
        assert output.read_text().splitlines()[-2:] == [
            f"qualification_recovery_eval_only={eval_only}",
            f"fundamental_service={expected}",
        ]


def test_qualification_recovery_eval_paths_skip_only_when_isolated():
    eval_paths = [
        "docs/acceptance/issue-698/README.md",
        "docs/acceptance/issue-698/path-decisions.json",
        "docs/acceptance/issue-698/qualification-recovery-eval.json",
    ]
    assert not fundamental_service_changed(eval_paths)
    for path in eval_paths:
        assert not fundamental_service_changed([path])

    for other_path in (
        "AGENTS.md",
        "docs/research-paper/memo.md",
        "docs/acceptance/issue-698/qualification-audit.json",
        "docs/acceptance/issue-500-evidence/retained-execution-v70/qualification-input.json",
        "fundamental-service/tests/fixtures/retained/original.json",
        "fundamental-service/src/fundamental_service/snapshots.py",
        "contracts/openapi.json",
        "internal-contracts/pyproject.toml",
        "unknown-path",
    ):
        assert fundamental_service_changed([*eval_paths, other_path])
