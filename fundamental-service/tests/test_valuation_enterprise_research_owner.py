"""Verify enterprise research implementations are valuation-owned."""

from pathlib import Path
from importlib.util import find_spec


def test_enterprise_research_implementations_live_in_valuation_capability():
    from fundamental_service.capabilities.valuation import api
    from fundamental_service.capabilities.valuation import enterprise_projection
    from fundamental_service.capabilities.valuation import enterprise_research
    from fundamental_service.capabilities.valuation import enterprise_research_api
    from fundamental_service.capabilities.valuation import enterprise_research_runner
    from fundamental_service.capabilities.valuation import enterprise_sensitivity

    package_root = Path(api.__file__).parent
    assert package_root.name == "valuation"
    for module in (
        enterprise_research,
        enterprise_projection,
        enterprise_research_api,
        enterprise_research_runner,
        enterprise_sensitivity,
    ):
        assert Path(module.__file__).parent == package_root


def test_cross_capability_callers_use_the_valuation_api():
    from fundamental_service import app, calculator
    from fundamental_service.application import service
    from fundamental_service.capabilities.valuation import api
    from fundamental_service.capabilities.valuation import projection_api
    from fundamental_service.capabilities.valuation import enterprise_research

    assert service.EnterpriseResearchReportV1 is api.EnterpriseResearchReportV1
    assert service.EnterpriseResearchRequestV1 is api.EnterpriseResearchRequestV1
    assert service.EnterpriseResearchServiceRequestV1 is (
        api.EnterpriseResearchServiceRequestV1
    )
    assert app.EnterpriseResearchServiceRequestV1 is (
        api.EnterpriseResearchServiceRequestV1
    )
    assert (
        calculator.project_enterprise_nodes is projection_api.project_enterprise_nodes
    )
    assert (
        api.research_enterprise_value is enterprise_research.research_enterprise_value
    )
    assert api.research_enterprise_value.__module__ == (
        "fundamental_service.capabilities.valuation.enterprise_research"
    )


def test_root_implementation_paths_are_removed_after_clean_cutover():
    for module in (
        "fundamental_service.enterprise_projection",
        "fundamental_service.enterprise_research",
        "fundamental_service.enterprise_research_api",
        "fundamental_service.enterprise_research_runner",
        "fundamental_service.enterprise_sensitivity",
    ):
        assert find_spec(module) is None


def test_clean_cutover_has_no_old_facade_files_in_the_package():
    package = Path(__file__).resolve().parents[1] / "src/fundamental_service"
    for module in (
        "enterprise_projection.py",
        "enterprise_research.py",
        "enterprise_research_api.py",
        "enterprise_research_runner.py",
        "enterprise_sensitivity.py",
    ):
        assert not (package / module).exists()


def test_all_moved_owner_modules_have_no_root_compatibility_paths():
    moved_modules = (
        "fundamental_service.publication_codec",
        "fundamental_service.fiscal_releases",
        "fundamental_service.fiscal_release_recovery",
        "fundamental_service.fiscal_release_runtime",
        "fundamental_service.source_capture",
        "fundamental_service.public_source_catalog",
        "fundamental_service.source_evidence",
        "fundamental_service.source_admission",
        "fundamental_service.source_admission_evidence",
        "fundamental_service.treasury_source",
        "fundamental_service.market_reference",
        "fundamental_service.macro_series",
        "fundamental_service.sofr_source",
        "fundamental_service.damodaran_source",
        "fundamental_service.bea_source",
        "fundamental_service.enterprise_projection",
        "fundamental_service.enterprise_research",
        "fundamental_service.enterprise_research_api",
        "fundamental_service.enterprise_research_runner",
        "fundamental_service.enterprise_sensitivity",
    )

    remaining_paths = tuple(module for module in moved_modules if find_spec(module))

    assert remaining_paths == ()
