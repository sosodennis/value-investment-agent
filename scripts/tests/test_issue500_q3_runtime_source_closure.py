import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = (
    ROOT / "docs/acceptance/issue-500-evidence/run-q3-share-cash-owner-probes-v48.py"
)
CURRENT_RUNNER_PATH = (
    ROOT / "docs/acceptance/issue-500-evidence/run-q3-current-debt-fact-set-v62.py"
)
VERIFIER_PATH = (
    ROOT
    / "docs/acceptance/issue-500-evidence/retained-execution-v45/tools/verify-q3-capital-owner-v48.py"
)
QUARTERLY_MAPPING_PATH = (
    ROOT / "fundamental-service/src/fundamental_service/quarterly_mapping.py"
)
QUARTERLY_ACCOUNTING_CONTRACTS_PATH = QUARTERLY_MAPPING_PATH.with_name(
    "quarterly_accounting_contracts.py"
)
CAPITAL_OWNER_RECEIPT_PATH = (
    ROOT
    / "docs/acceptance/issue-500-evidence/cvr-q3-capital-owner-current-head-2026-12-28.json"
)
CAPITAL_OWNER_REPORT_PATH = (
    ROOT
    / "docs/acceptance/issue-500-evidence/cvr-q3-capital-owner-current-head-2026-12-28.md"
)


def _assignment_value(path: Path, name: str) -> ast.expr:
    module = ast.parse(path.read_text())
    for statement in module.body:
        if isinstance(statement, ast.Assign):
            targets = statement.targets
        elif isinstance(statement, ast.AnnAssign):
            targets = [statement.target]
        else:
            continue
        if any(
            isinstance(target, ast.Name) and target.id == name for target in targets
        ):
            value = statement.value
            assert value is not None
            return value
    raise AssertionError(f"assignment {name} was not found in {path}")


def _q3_owner_modules(path: Path) -> set[str]:
    module = ast.parse(path.read_text())
    return {
        f"{statement.module}.py"
        for statement in ast.walk(module)
        if isinstance(statement, ast.ImportFrom)
        and statement.level == 1
        and statement.module is not None
        and statement.module.startswith("q3_")
    }


def test_q3_runtime_source_hashes_cover_quarterly_mapping_owner_modules() -> None:
    runner_sources = set(
        ast.literal_eval(_assignment_value(RUNNER_PATH, "SOURCE_FILE_PATHS"))
    )
    verifier_sources = set(
        ast.literal_eval(
            _assignment_value(VERIFIER_PATH, "expected_service_source_hashes")
        )
    )
    assert runner_sources == verifier_sources

    current_runner_sources = set(
        ast.literal_eval(_assignment_value(CURRENT_RUNNER_PATH, "SOURCE_FILE_PATHS"))
    )
    assert runner_sources <= current_runner_sources
    assert (
        _q3_owner_modules(QUARTERLY_MAPPING_PATH)
        | _q3_owner_modules(QUARTERLY_ACCOUNTING_CONTRACTS_PATH)
        | {QUARTERLY_ACCOUNTING_CONTRACTS_PATH.name}
    ) <= current_runner_sources
    assert "quarterly_capital_fact_set.py" in current_runner_sources
    assert "registered_noncontrolling_equity.py" in current_runner_sources


def test_q3_capital_owner_receipt_binds_selected_share_fact_date() -> None:
    receipt = json.loads(CAPITAL_OWNER_RECEIPT_PATH.read_text())
    report = CAPITAL_OWNER_REPORT_PATH.read_text()

    assert receipt["common_shares"]["instant"] == "2026-09-30"
    assert receipt["common_shares"]["value"] == "966132"
    assert receipt["unselected_common_share_cover_observation"] == {
        "instant": "2026-11-04",
        "status": "unselected",
    }
    assert (
        "selected 966,132 common-share fact is the 2026-09-30 balance-sheet instant"
        in report
    )
