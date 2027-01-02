"""Small dependency guard for the isolated service package."""

from __future__ import annotations

import ast
from pathlib import Path

FORBIDDEN_PREFIXES = ("src.agents", "finance_agent_core", "agents")
SOURCE_PLAN_MODULES = frozenset(
    {"source_plan_contracts.py", "current_preparation.py", "original_source_plan.py"}
)
LEGACY_AUTH_MARKERS = (
    "FUNDAMENTAL_SERVICE_" + "AUTH_TOKEN",
    "FUNDAMENTAL_SERVICE_" + "SIGNING_KEY",
    "OperationsConfig." + "auth_token",
    "OperationsConfig." + "signing_key",
    "require" + "_auth",
)
PROHIBITED_SYMBOL_IMPORTS = {
    "fundamental_service.automatic_data_release": frozenset(
        {"decode_release_manifest"}
    ),
    "fundamental_service.automatic_mapping": frozenset(
        {"AutomaticMappingApprovalV1", "AutomaticMappingSourceV1"}
    ),
    "fundamental_service.application.service": frozenset({"ServiceError"}),
    "fundamental_service.equity_award_evidence": frozenset(
        {"EQUITY_QUOTE_SOURCE_ROLE"}
    ),
    "fundamental_service.facts": frozenset({"fact_semantic_digest"}),
    "fundamental_service.metadata": frozenset(
        {
            "_MetadataBudget",
            "_check_metadata_budget",
            "_metadata_budget",
            "metadata_operation_budget",
        }
    ),
    "fundamental_service.snapshots": frozenset({"SnapshotError"}),
    "fundamental_service.arelle_parser": frozenset({"ParsedXbrlFactV1"}),
    "fundamental_service.fiscal_candidate_preparation": frozenset(
        {
            "CurrentFiscalCandidate",
            "FiscalCandidateRead",
            "FiscalCandidateMaterialization",
            "FiscalCandidateMaterializer",
            "FiscalMaterializationRead",
        }
    ),
    "fundamental_service.fiscal_projection_builder": frozenset(
        {
            "CurrentFiscalCandidate",
            "FiscalCandidateMaterialization",
            "FiscalCandidatePreparationPort",
            "FiscalCandidateReadOperation",
            "FiscalDisplayCandidateRead",
            "FiscalReleaseCandidateRead",
            "_ActualDerivationInput",
        }
    ),
    "fundamental_service.fiscal_display_admission": frozenset(
        {
            "CurrentFiscalCandidate",
            "FiscalCandidateRead",
            "FiscalCandidateReaderPort",
            "FiscalDisplayCandidateRead",
        }
    ),
    "fundamental_service.fiscal_display_contracts": frozenset(
        {"CurrentFiscalCandidate"}
    ),
    "fundamental_service.fiscal_discovery": frozenset(
        {
            "FiscalCandidateV1",
            "FiscalDiscoveryEvidenceV1",
            "FiscalDiscoveryRequestV1",
            "FiscalSelectionV1",
            "FiscalSourceCaptureV1",
        }
    ),
    "fundamental_service.fiscal_parser_evidence": frozenset(
        {"fiscal_source_closure_contract_digest"}
    ),
    "fundamental_service.operating_scenario_contracts": frozenset(
        {
            "BASELINE_SCENARIO_POLICY",
            "BASELINE_SOURCE_POLICY",
            "CORE_FIELDS",
            "PARENT_CONCEPTS",
            "SCENARIO_POLICY",
            "UNRESOLVED_CLASSES",
            "UnconsumedBaselineCapexV1",
            "scenario_policy_digest",
        }
    ),
    "fundamental_service.quarterly_capital_fact_set": frozenset(
        {"QuarterlyMappingDecisionV1"}
    ),
    "fundamental_service.quarterly_mapping": frozenset(
        {
            "QuarterlyAssetPerimeterDecisionV1",
            "QuarterlyCashMappingDecisionV1",
            "QuarterlyCommonSharesMappingDecisionV1",
            "QuarterlyCurrentDebtMappingDecisionV1",
            "QuarterlyMappingDecisionArtifactV1",
            "QuarterlyHeldForSaleAssetMappingDecisionV1",
            "QuarterlyNoncontrollingInterestMappingDecisionV1",
            "QuarterlyOperatingLeaseMappingDecisionV1",
            "QuarterlyParserEvidencePackageV1",
            "QuarterlyPreferredStockMappingDecisionV1",
            "QuarterlySourceReceiptRefV1",
            "Q3_VALIDATION_PROFILE_DIGEST",
        }
    ),
    "fundamental_service.release.fiscal_release_recovery": frozenset(
        {"verify_publication_pair"}
    ),
    "fundamental_service.release.fiscal_releases": frozenset(
        {"assemble_fiscal_result", "verify_publication_pair"}
    ),
    "fundamental_service.uncertainty": frozenset(
        {"ScenarioV1", "SensitivityRequestV1"}
    ),
}


def _source_module(path: Path, package_root: Path) -> str | None:
    source_root = package_root / "src" / "fundamental_service"
    try:
        relative = path.relative_to(source_root).with_suffix("")
    except ValueError:
        return None
    parts = relative.parts
    return ".".join(("fundamental_service", *parts))


def _imported_module(node: ast.ImportFrom, source_module: str | None) -> str:
    if not node.level:
        return node.module or ""
    if source_module is None:
        return ""
    parts = source_module.split(".")
    package = parts[:-1]
    base = package[: len(package) - node.level + 1]
    if node.module:
        base.extend(node.module.split("."))
    return ".".join(base)


def check(root: Path | None = None) -> list[str]:
    package_root = root or Path(__file__).resolve().parents[2]
    failures: list[str] = []
    paths = sorted(
        path
        for directory in ("src", "tests", "scripts")
        for path in (package_root / directory).rglob("*.py")
    )
    for path in paths:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        source_module = _source_module(path, package_root)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = tuple(alias.name for alias in node.names)
                composition_names = names
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = (node.module,)
                composition_names = (
                    node.module,
                    *(f"{node.module}.{alias.name}" for alias in node.names),
                )
                imported_module = _imported_module(node, source_module)
                prohibited_symbols = PROHIBITED_SYMBOL_IMPORTS.get(imported_module, ())
                for alias in node.names:
                    if alias.name in prohibited_symbols:
                        failures.append(
                            f"{path}: prohibited compatibility symbol import "
                            f"{imported_module}.{alias.name}"
                        )
            elif isinstance(node, ast.ImportFrom):
                names = tuple(alias.name for alias in node.names)
                composition_names = names
            else:
                continue
            for name in names:
                if name.startswith(FORBIDDEN_PREFIXES):
                    failures.append(f"{path}: forbidden import {name}")
            for name in composition_names:
                if (
                    path.name in SOURCE_PLAN_MODULES
                    and name.rsplit(".", 1)[-1] == "preparation_runner"
                ):
                    failures.append(
                        f"{path}: source-plan policy imports runtime composition {name}"
                    )
        for marker in LEGACY_AUTH_MARKERS:
            if marker in source:
                failures.append(f"{path}: legacy authentication marker {marker}")
    dockerfile = package_root / "Dockerfile"
    if dockerfile.is_file() and "internal-contracts" not in dockerfile.read_text(
        encoding="utf-8"
    ):
        failures.append(f"{dockerfile}: shared internal-contract package is not copied")
    return failures


if __name__ == "__main__":
    errors = check()
    if errors:
        raise SystemExit("\n".join(errors))
