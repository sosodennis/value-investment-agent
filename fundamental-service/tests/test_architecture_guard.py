from pathlib import Path

import pytest
from fundamental_service.architecture_guard import check


def test_fundamental_service_boundary_has_no_legacy_auth_or_agent_imports():
    root = Path(__file__).resolve().parents[1]
    assert check(root) == []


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
    ("relative_path", "statement", "canonical_statement", "symbol"),
    [
        (
            "src/fundamental_service/consumer.py",
            "from .snapshots import SnapshotError",
            "from .source_errors import SnapshotError",
            "SnapshotError",
        ),
        (
            "tests/test_consumer.py",
            "from fundamental_service.snapshots import SnapshotError",
            "from fundamental_service.source_errors import SnapshotError",
            "SnapshotError",
        ),
        (
            "src/fundamental_service/consumer.py",
            "from .quarterly_mapping import Q3_VALIDATION_PROFILE_DIGEST",
            "from .quarterly_accounting_contracts import Q3_VALIDATION_PROFILE_DIGEST",
            "Q3_VALIDATION_PROFILE_DIGEST",
        ),
        (
            "tests/test_consumer.py",
            "from fundamental_service.quarterly_mapping import Q3_VALIDATION_PROFILE_DIGEST",
            "from fundamental_service.quarterly_accounting_contracts import Q3_VALIDATION_PROFILE_DIGEST",
            "Q3_VALIDATION_PROFILE_DIGEST",
        ),
        (
            "src/fundamental_service/consumer.py",
            "from .uncertainty import ScenarioV1",
            "from .contracts import ScenarioInputV1",
            "ScenarioV1",
        ),
        (
            "tests/test_consumer.py",
            "from fundamental_service.uncertainty import SensitivityRequestV1",
            "from fundamental_service.contracts import SensitivityInputV1",
            "SensitivityRequestV1",
        ),
        (
            "src/fundamental_service/consumer.py",
            "from .arelle_parser import ParsedXbrlFactV1",
            "from .parser_output_contracts import ParsedXbrlFactV1",
            "ParsedXbrlFactV1",
        ),
        (
            "tests/test_consumer.py",
            "from fundamental_service.arelle_parser import ParsedXbrlFactV1",
            "from fundamental_service.parser_output_contracts import ParsedXbrlFactV1",
            "ParsedXbrlFactV1",
        ),
    ],
)
def test_guard_rejects_removed_internal_symbol_imports(
    tmp_path, relative_path, statement, canonical_statement, symbol
):
    source = tmp_path / relative_path
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(statement + "\n")

    failures = check(tmp_path)

    assert any(
        "prohibited compatibility symbol import" in failure and symbol in failure
        for failure in failures
    )

    source.write_text(canonical_statement + "\n")
    assert not check(tmp_path)


@pytest.mark.parametrize(
    ("module", "symbol", "owner"),
    [
        ("automatic_mapping", "AutomaticMappingSourceV1", "automatic_mapping_evidence"),
        (
            "automatic_data_release",
            "decode_release_manifest",
            "release.publication_codec",
        ),
        (
            "automatic_mapping",
            "AutomaticMappingApprovalV1",
            "data_releases",
        ),
        ("application.service", "ServiceError", "operations"),
        (
            "equity_award_evidence",
            "EQUITY_QUOTE_SOURCE_ROLE",
            "quote_admission",
        ),
        ("facts", "fact_semantic_digest", "arelle_parser"),
        ("metadata", "_MetadataBudget", "metadata_budget"),
        ("metadata", "_check_metadata_budget", "metadata_budget"),
        ("metadata", "_metadata_budget", "metadata_budget"),
        ("metadata", "metadata_operation_budget", "metadata_budget"),
        (
            "quarterly_mapping",
            "QuarterlyAssetPerimeterDecisionV1",
            "q3_asset_perimeter_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyCashMappingDecisionV1",
            "q3_cash_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyCommonSharesMappingDecisionV1",
            "q3_common_stock_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyCurrentDebtMappingDecisionV1",
            "quarterly_accounting_contracts",
        ),
        (
            "quarterly_mapping",
            "QuarterlyHeldForSaleAssetMappingDecisionV1",
            "q3_held_for_sale_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyNoncontrollingInterestMappingDecisionV1",
            "q3_noncontrolling_interest_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyOperatingLeaseMappingDecisionV1",
            "q3_lease_mapping",
        ),
        (
            "quarterly_mapping",
            "QuarterlyParserEvidencePackageV1",
            "quarterly_accounting_contracts",
        ),
        (
            "quarterly_mapping",
            "QuarterlyPreferredStockMappingDecisionV1",
            "q3_preferred_stock_mapping",
        ),
        (
            "release.fiscal_release_recovery",
            "verify_publication_pair",
            "release.publication_codec",
        ),
        (
            "release.fiscal_releases",
            "verify_publication_pair",
            "release.publication_codec",
        ),
        (
            "fiscal_candidate_preparation",
            "CurrentFiscalCandidate",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_candidate_preparation",
            "FiscalCandidateRead",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_candidate_preparation",
            "FiscalCandidateMaterialization",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_candidate_preparation",
            "FiscalCandidateMaterializer",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_candidate_preparation",
            "FiscalMaterializationRead",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "CurrentFiscalCandidate",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "FiscalCandidateMaterialization",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "FiscalCandidatePreparationPort",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "FiscalCandidateReadOperation",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "FiscalDisplayCandidateRead",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "FiscalReleaseCandidateRead",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_projection_builder",
            "_ActualDerivationInput",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_display_admission",
            "CurrentFiscalCandidate",
            "fiscal_preparation_ports",
        ),
        ("fiscal_display_admission", "FiscalCandidateRead", "fiscal_preparation_ports"),
        (
            "fiscal_display_admission",
            "FiscalCandidateReaderPort",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_display_admission",
            "FiscalDisplayCandidateRead",
            "fiscal_preparation_ports",
        ),
        (
            "fiscal_display_contracts",
            "CurrentFiscalCandidate",
            "fiscal_preparation_ports",
        ),
        ("fiscal_discovery", "FiscalCandidateV1", "fiscal_validation_contracts"),
        (
            "fiscal_discovery",
            "FiscalDiscoveryEvidenceV1",
            "fiscal_validation_contracts",
        ),
        ("fiscal_discovery", "FiscalDiscoveryRequestV1", "fiscal_validation_contracts"),
        ("fiscal_discovery", "FiscalSelectionV1", "fiscal_validation_contracts"),
        ("fiscal_discovery", "FiscalSourceCaptureV1", "fiscal_validation_contracts"),
        (
            "fiscal_parser_evidence",
            "fiscal_source_closure_contract_digest",
            "fiscal_source_closure",
        ),
        (
            "operating_scenario_contracts",
            "BASELINE_SCENARIO_POLICY",
            "operating_scenario_policy",
        ),
        (
            "operating_scenario_contracts",
            "BASELINE_SOURCE_POLICY",
            "operating_scenario_policy",
        ),
        ("operating_scenario_contracts", "CORE_FIELDS", "operating_scenario_policy"),
        (
            "operating_scenario_contracts",
            "PARENT_CONCEPTS",
            "operating_scenario_policy",
        ),
        (
            "operating_scenario_contracts",
            "SCENARIO_POLICY",
            "operating_scenario_policy",
        ),
        (
            "operating_scenario_contracts",
            "UNRESOLVED_CLASSES",
            "operating_scenario_policy",
        ),
        (
            "operating_scenario_contracts",
            "UnconsumedBaselineCapexV1",
            "operating_scenario_policy",
        ),
        (
            "operating_scenario_contracts",
            "scenario_policy_digest",
            "operating_scenario_policy",
        ),
        (
            "quarterly_capital_fact_set",
            "QuarterlyMappingDecisionV1",
            "quarterly_accounting_contracts",
        ),
        (
            "quarterly_mapping",
            "QuarterlyMappingDecisionArtifactV1",
            "quarterly_accounting_contracts",
        ),
        (
            "quarterly_mapping",
            "QuarterlySourceReceiptRefV1",
            "quarterly_accounting_contracts",
        ),
        ("release.fiscal_releases", "assemble_fiscal_result", "fiscal_read_projection"),
    ],
)
def test_guard_rejects_removed_owner_reexport_paths(tmp_path, module, symbol, owner):
    source = tmp_path / "src/fundamental_service/consumer.py"
    source.parent.mkdir(parents=True)
    source.write_text(f"from fundamental_service.{module} import {symbol}\n")

    failures = check(tmp_path)

    assert any(
        "prohibited compatibility symbol import" in failure and symbol in failure
        for failure in failures
    )

    source.write_text(f"from fundamental_service.{owner} import {symbol}\n")
    assert not check(tmp_path)


def test_removed_owner_reexports_are_absent_at_runtime():
    from importlib import import_module

    from fundamental_service.architecture_guard import PROHIBITED_SYMBOL_IMPORTS

    for module_name, symbols in PROHIBITED_SYMBOL_IMPORTS.items():
        module = import_module(module_name)
        for symbol in symbols:
            assert not hasattr(module, symbol), (
                f"{module_name}.{symbol} remains exported"
            )


def test_release_codec_cannot_depend_on_compatibility_facade(tmp_path):
    import runpy

    package = tmp_path / "src/fundamental_service"
    (package / "release").mkdir(parents=True)
    (package / "publication_codec.py").write_text("value = 1\n")
    (package / "release" / "publication_codec.py").write_text(
        "from .. import publication_codec\n"
    )
    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.release.publication_codec -> "
        "fundamental_service.publication_codec" in failures
    )


@pytest.mark.parametrize(
    ("source", "target", "statement"),
    [
        (
            "release.fiscal_releases",
            "fiscal_releases",
            "from ..fiscal_releases import FiscalReleaseReader",
        ),
        (
            "release.fiscal_release_runtime",
            "fiscal_release_runtime",
            "from .. import fiscal_release_runtime",
        ),
        (
            "release.fiscal_release_recovery",
            "fiscal_release_recovery",
            "import fundamental_service.fiscal_release_recovery",
        ),
        (
            "fiscal_release_runner",
            "fiscal_release_runtime",
            "from .fiscal_release_runtime import FiscalReleaseRuntime",
        ),
        (
            "release_runner",
            "fiscal_releases",
            "from . import fiscal_releases",
        ),
        (
            "persistence_recovery",
            "fiscal_release_recovery",
            "from .fiscal_release_recovery import verify_retained_fiscal_publication",
        ),
        (
            "release.fiscal_release_runtime",
            "fiscal_release_runtime",
            "from .. import fiscal_release_runtime",
        ),
        (
            "release_runner",
            "fiscal_releases",
            "from .fiscal_releases import FiscalReleaseReader",
        ),
        (
            "persistence_recovery",
            "fiscal_release_recovery",
            "from . import fiscal_release_recovery",
        ),
    ],
)
def test_release_owner_cannot_import_removed_root_paths(
    tmp_path, source, target, statement
):
    import runpy

    package = tmp_path / "fundamental_service"
    source_path = package.joinpath(*source.split(".")).with_suffix(".py")
    source_path.parent.mkdir(parents=True, exist_ok=True)
    module_name = f"fundamental_service.{source}"
    (package / f"{target}.py").write_text("value = 1\n")
    source_path.write_text(statement + "\n")
    repo = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(repo / "scripts/architecture_guard.py"))
    failures, _ = graph_guard["check"](
        package, repo / "architecture-import-contract.json"
    )
    assert any(
        f"{module_name} -> fundamental_service.{target}" in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    ("source", "target", "statement"),
    [
        (
            "capabilities.source.source_capture",
            "source_capture",
            "from ... import source_capture",
        ),
        (
            "capabilities.source.source_capture",
            "source_capture",
            "import fundamental_service.source_capture",
        ),
        (
            "capabilities.source.public_source_catalog",
            "public_source_catalog",
            "from ...public_source_catalog import PUBLIC_SOURCE_SPECS",
        ),
        (
            "public_acquisition",
            "source_capture",
            "from .source_capture import SourceCaptureRequest",
        ),
        (
            "public_source",
            "source_capture",
            "from . import source_capture",
        ),
        (
            "public_source",
            "public_source_catalog",
            "from .public_source_catalog import default_public_source_registrations",
        ),
        (
            "quote_capture",
            "source_capture",
            "from .source_capture import SourceCaptureRequest",
        ),
        (
            "quote_capture",
            "public_source_catalog",
            "from . import public_source_catalog",
        ),
        (
            "governance",
            "public_source_catalog",
            "from .public_source_catalog import PUBLIC_SOURCE_SPECS",
        ),
        (
            "application.service",
            "capabilities.source.source_capture",
            "from fundamental_service.capabilities.source.source_capture import SourceCaptureRequest",
        ),
        (
            "application.service",
            "capabilities.source.public_source_catalog",
            "from fundamental_service.capabilities.source.public_source_catalog import PUBLIC_SOURCE_SPECS",
        ),
        (
            "source_acquisition",
            "capabilities.source.source_capture",
            "from .capabilities.source.source_capture import SourceCaptureRequest",
        ),
        (
            "source_acquisition",
            "capabilities.source.public_source_catalog",
            "from .capabilities.source.public_source_catalog import PUBLIC_SOURCE_SPECS",
        ),
        (
            "preparation_runner",
            "capabilities.source.public_source_catalog",
            "from .capabilities.source.public_source_catalog import PUBLIC_SOURCE_SPECS",
        ),
        (
            "preparation_runner",
            "capabilities.source.source_capture",
            "from .capabilities.source.source_capture import SourceCaptureRequest",
        ),
    ],
)
def test_source_capture_uses_source_capability_facade_boundaries(
    tmp_path, source, target, statement
):
    import runpy

    package = tmp_path / "fundamental_service"
    source_path = package.joinpath(*source.split(".")).with_suffix(".py")
    target_path = package.joinpath(*target.split("."))
    source_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.with_suffix(".py").write_text("value = 1\n")
    source_path.write_text(statement + "\n")
    repo = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(repo / "scripts/architecture_guard.py"))
    failures, _ = graph_guard["check"](
        package, repo / "architecture-import-contract.json"
    )
    assert any(
        "forbidden import edge: "
        f"fundamental_service.{source} -> fundamental_service.{target}" == failure
        for failure in failures
    )


def test_capability_api_boundary_rejects_removed_and_private_import_spellings(
    tmp_path,
):
    import json
    import runpy

    package = tmp_path / "fundamental_service"
    source_package = package / "capabilities/source"
    source_package.mkdir(parents=True)
    (package / "source_admission.py").write_text("value = 1\n")
    (source_package / "api.py").write_text("value = 1\n")
    (source_package / "source_admission.py").write_text("value = 1\n")
    external = package / "automatic_market_policy.py"
    external.write_text("from .capabilities.source.api import SourceAdmissionV1\n")
    implementation = source_package / "source_admission_evidence.py"
    implementation.write_text("value = 1\n")
    pinned = package / "automatic_data_release.py"
    pinned.write_text("from .capabilities.source.api import SourceUsePolicyV1\n")

    contract_path = tmp_path / "architecture-import-contract.json"
    contract_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "active_legacy_cycle_edges": [],
                "forbidden_edges": [],
                "capability_api_boundaries": [
                    {
                        "name": "source",
                        "public_api": "fundamental_service.capabilities.source.api",
                        "implementation_modules": [
                            "fundamental_service.capabilities.source.source_admission",
                            "fundamental_service.capabilities.source.source_admission_evidence",
                        ],
                        "removed_modules": [
                            "fundamental_service.source_admission",
                        ],
                        "external_callers": [
                            "fundamental_service.automatic_market_policy",
                        ],
                    }
                ],
            }
        )
    )
    root = Path(__file__).resolve().parents[1]
    guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))

    failures, _ = guard["check"](package, contract_path)
    assert not failures

    contract = json.loads(contract_path.read_text())
    contract["capability_api_boundaries"][0]["compatibility_facades"] = [
        "fundamental_service.old_source_admission"
    ]
    contract_path.write_text(json.dumps(contract))
    failures, _ = guard["check"](package, contract_path)
    assert any("prohibited compatibility facades" in failure for failure in failures)

    del contract["capability_api_boundaries"][0]["compatibility_facades"]
    contract_path.write_text(json.dumps(contract))

    external.write_text("from .source_admission import SourceAdmissionV1\n")
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    external.write_text(
        "from .capabilities.source.source_admission import SourceAdmissionV1\n"
    )
    failures, _ = guard["check"](package, contract_path)
    assert any("bypasses capability API" in failure for failure in failures)

    external.write_text("from .capabilities.source.api import SourceAdmissionV1\n")
    implementation.write_text("from ...source_admission import SourceUsePolicyV1\n")
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    pinned.write_text("from .source_admission import SourceUsePolicyV1\n")
    implementation.write_text("value = 1\n")
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    pinned.write_text("from .capabilities.source.api import SourceUsePolicyV1\n")
    failures, _ = guard["check"](package, contract_path)
    assert not failures


def test_source_provider_boundary_rejects_removed_and_private_import_spellings(
    tmp_path,
):
    import json
    import runpy

    package = tmp_path / "fundamental_service"
    providers = package / "capabilities/source/providers"
    providers.mkdir(parents=True)
    (package / "macro_series.py").write_text("value = 1\n")
    (providers / "macro_series.py").write_text("value = 1\n")
    (package / "capabilities/source/api.py").write_text("value = 1\n")
    (package / "market_source_selection.py").write_text(
        "from .capabilities.source.api import MacroSeriesVintageV1\n"
    )
    (package / "app.py").write_text("from .macro_series import MacroSeriesVintageV1\n")

    contract_path = tmp_path / "architecture-import-contract.json"
    contract_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "active_legacy_cycle_edges": [],
                "forbidden_edges": [],
                "capability_api_boundaries": [
                    {
                        "name": "source",
                        "public_api": "fundamental_service.capabilities.source.api",
                        "implementation_modules": [
                            "fundamental_service.capabilities.source.providers.macro_series"
                        ],
                        "removed_modules": ["fundamental_service.macro_series"],
                        "external_callers": [
                            "fundamental_service.market_source_selection"
                        ],
                    }
                ],
            }
        )
    )
    root = Path(__file__).resolve().parents[1]
    guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))

    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    (providers / "macro_series.py").write_text(
        "from ....macro_series import MacroSeriesVintageV1\n"
    )
    (package / "app.py").write_text(
        "from .capabilities.source.api import MacroSeriesVintageV1\n"
    )
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    (providers / "macro_series.py").write_text("value = 1\n")
    (package / "app.py").write_text(
        "from .capabilities.source.api import MacroSeriesVintageV1\n"
    )
    failures, _ = guard["check"](package, contract_path)
    assert not failures


def test_valuation_boundary_rejects_root_facade_and_private_imports(tmp_path):
    import json
    import runpy

    package = tmp_path / "fundamental_service"
    valuation = package / "capabilities/valuation"
    valuation.mkdir(parents=True)
    (valuation / "api.py").write_text("value = 1\n")
    (valuation / "enterprise_research.py").write_text("value = 1\n")
    (package / "enterprise_research.py").write_text("value = 1\n")
    caller = package / "calculator.py"
    caller.write_text("from .capabilities.valuation.api import project\n")
    app = package / "app.py"
    app.write_text("from .capabilities.valuation.api import Request\n")

    contract_path = tmp_path / "architecture-import-contract.json"
    contract_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "active_legacy_cycle_edges": [],
                "forbidden_edges": [],
                "capability_api_boundaries": [
                    {
                        "name": "valuation",
                        "public_api": "fundamental_service.capabilities.valuation.api",
                        "implementation_modules": [
                            "fundamental_service.capabilities.valuation.enterprise_research"
                        ],
                        "removed_modules": [
                            "fundamental_service.enterprise_research",
                            "fundamental_service.enterprise_research_api",
                        ],
                        "external_callers": [
                            "fundamental_service.app",
                            "fundamental_service.calculator",
                        ],
                    }
                ],
            }
        )
    )
    root = Path(__file__).resolve().parents[1]
    guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))

    failures, _ = guard["check"](package, contract_path)
    assert not failures

    caller.write_text("from .enterprise_research import research_enterprise_value\n")
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)

    caller.write_text(
        "from .capabilities.valuation.enterprise_research import research_enterprise_value\n"
    )
    failures, _ = guard["check"](package, contract_path)
    assert any("bypasses capability API" in failure for failure in failures)

    caller.write_text(
        "from .capabilities.valuation.api import research_enterprise_value\n"
    )
    (valuation / "enterprise_research.py").write_text(
        "from ...enterprise_research import research_enterprise_value\n"
    )
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in x for x in failures)

    app.write_text("from .enterprise_research_api import Request\n")
    (valuation / "enterprise_research.py").write_text("value = 1\n")
    failures, _ = guard["check"](package, contract_path)
    assert any("imports removed module" in failure for failure in failures)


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


@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("fiscal_candidate_preparation", "fiscal_projection_builder"),
        ("fiscal_projection_builder", "fiscal_candidate_preparation"),
    ],
)
@pytest.mark.parametrize(
    "statement", ["from .{target} import SomeType", "from . import {target}"]
)
def test_fiscal_preparation_and_projection_cannot_import_each_other(
    tmp_path, source, target, statement
):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / f"{target}.py").touch()
    (package / f"{source}.py").write_text(
        "from typing import TYPE_CHECKING\n"
        f"if TYPE_CHECKING:\n    {statement.format(target=target)}\n"
    )

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        f"forbidden import edge: fundamental_service.{source} -> fundamental_service.{target}"
        in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .fiscal_releases import assemble_fiscal_result",
        "from . import fiscal_releases",
    ],
)
def test_fiscal_snapshot_cannot_import_the_release_service(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "fiscal_releases.py").touch()
    (package / "fiscal_published.py").write_text(f"def prepare():\n    {statement}\n")

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        "forbidden import edge: fundamental_service.fiscal_published -> "
        "fundamental_service.fiscal_releases" in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .source_acquisition import SecAcquisitionUseCase",
        "from . import source_acquisition",
    ],
)
def test_fiscal_validation_cannot_depend_on_acquisition_use_case(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "source_acquisition.py").touch()
    (package / "fiscal_source_validation.py").write_text(
        f"from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    {statement}\n"
    )
    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        "forbidden import edge: fundamental_service.fiscal_source_validation -> "
        "fundamental_service.source_acquisition" in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .fiscal_parser_evidence import fiscal_source_closure_contract_digest",
        "from . import fiscal_parser_evidence",
    ],
)
def test_fiscal_source_closure_cannot_import_parser_evidence(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "fiscal_parser_evidence.py").touch()
    (package / "fiscal_source_closure.py").write_text(
        f"def complete_source_graph():\n    {statement}\n"
    )
    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        "forbidden import edge: fundamental_service.fiscal_source_closure -> "
        "fundamental_service.fiscal_parser_evidence" in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .ingestion import read_sec_xbrl_member",
        "from . import ingestion",
    ],
)
def test_fiscal_parser_evidence_cannot_import_ingestion(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "ingestion.py").touch()
    (package / "fiscal_parser_evidence.py").write_text(
        f"def bind_retained_inputs():\n    {statement}\n"
    )
    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        "forbidden import edge: fundamental_service.fiscal_parser_evidence -> "
        "fundamental_service.ingestion" in failure
        for failure in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .fiscal_discovery import FiscalDiscovery",
        "from . import fiscal_discovery",
    ],
)
def test_fiscal_source_closure_cannot_import_fiscal_discovery(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "fiscal_discovery.py").touch()
    (package / "fiscal_source_closure.py").write_text(
        f"def read_source():\n    {statement}\n"
    )

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.fiscal_source_closure -> "
        "fundamental_service.fiscal_discovery" in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .metadata import PostgresMetadataStore",
        "from . import metadata",
    ],
)
def test_fiscal_admission_history_cannot_import_metadata(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "metadata.py").touch()
    (package / "fiscal_admission_history.py").write_text(statement + "\n")

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.fiscal_admission_history -> "
        "fundamental_service.metadata" in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .publication_codec import decode_release_manifest",
        "from . import publication_codec",
    ],
)
def test_data_release_contracts_cannot_import_publication_codec(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "publication_codec.py").write_text(
        "from .data_releases import DataReleaseManifestV1\n"
    )
    (package / "data_releases.py").write_text(f"def decode():\n    {statement}\n")

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.data_releases -> "
        "fundamental_service.publication_codec" in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .automatic_mapping import AutomaticMappingRequestV1",
        "from . import automatic_mapping",
    ],
)
def test_mapping_computation_cannot_import_automatic_mapping(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "automatic_mapping.py").write_text(
        "from .mapping_computation import mapping_computation_digest\n"
    )
    (package / "mapping_computation.py").write_text(
        f"from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    {statement}\n"
    )

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.mapping_computation -> "
        "fundamental_service.automatic_mapping" in failures
    )


@pytest.mark.parametrize(
    "statement",
    [
        "from .automatic_mapping import AutomaticMappingSourceV1",
        "from . import automatic_mapping",
    ],
)
def test_mapping_evidence_cannot_import_automatic_mapping(tmp_path, statement):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "automatic_mapping.py").write_text(
        "from .automatic_mapping_evidence import AutomaticMappingEvidenceChecks\n"
    )
    (package / "automatic_mapping_evidence.py").write_text(
        f"from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    {statement}\n"
    )

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert (
        "forbidden import edge: fundamental_service.automatic_mapping_evidence -> "
        "fundamental_service.automatic_mapping" in failures
    )


@pytest.mark.parametrize(
    "source",
    ["contracts", "accounting_roles", "award_disclosures", "parser_output_contracts"],
)
@pytest.mark.parametrize(
    "statement",
    [
        "from .arelle_parser import ParsedXbrlFactV1",
        "from . import arelle_parser",
        "import fundamental_service.arelle_parser",
    ],
)
def test_contract_and_accounting_readers_cannot_import_arelle_adapter(
    tmp_path, source, statement
):
    import runpy

    root = Path(__file__).resolve().parents[1]
    graph_guard = runpy.run_path(str(root / "scripts/architecture_guard.py"))
    package = tmp_path / "fundamental_service"
    package.mkdir()
    (package / "arelle_parser.py").touch()
    (package / f"{source}.py").write_text(statement + "\n")

    failures, _ = graph_guard["check"](
        package, root / "architecture-import-contract.json"
    )
    assert any(
        f"forbidden import edge: fundamental_service.{source} -> "
        "fundamental_service.arelle_parser" in failure
        for failure in failures
    )
