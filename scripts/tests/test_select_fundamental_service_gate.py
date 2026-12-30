import sys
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
