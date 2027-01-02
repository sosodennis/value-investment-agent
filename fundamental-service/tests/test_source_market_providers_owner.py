"""Verify source-owned market provider implementations and public imports."""

from pathlib import Path


def test_market_provider_implementations_and_contracts_live_in_source_providers():
    from fundamental_service.capabilities.source import api
    from fundamental_service.capabilities.source.providers import bea_source as bea_impl
    from fundamental_service.capabilities.source.providers import (
        damodaran_source as damodaran_impl,
    )
    from fundamental_service.capabilities.source.providers import (
        macro_series as macro_impl,
    )
    from fundamental_service.capabilities.source.providers import (
        market_reference as reference_impl,
    )
    from fundamental_service.capabilities.source.providers import (
        sofr_source as sofr_impl,
    )
    from fundamental_service.capabilities.source.providers import (
        treasury_source as treasury_impl,
    )

    implementations = (
        bea_impl,
        damodaran_impl,
        macro_impl,
        reference_impl,
        sofr_impl,
        treasury_impl,
    )
    assert all(
        Path(module.__file__).parent.name == "providers" for module in implementations
    )

    assert bea_impl.BeaNominalGdpVintageProvider is api.BeaNominalGdpVintageProvider
    assert damodaran_impl.DamodaranReferenceProvider is api.DamodaranReferenceProvider
    assert macro_impl.MacroSeriesVintageV1 is api.MacroSeriesVintageV1
    assert reference_impl.MarketReferenceVintageV1 is api.MarketReferenceVintageV1
    assert sofr_impl.parse_new_york_fed_sofr is api.parse_new_york_fed_sofr
    assert treasury_impl.TreasuryParYieldVintageProvider is (
        api.TreasuryParYieldVintageProvider
    )


def test_non_pinned_production_callers_use_source_provider_contracts():
    from fundamental_service import (
        application,
        industry_capital,
        market_policy_deployment,
        market_source_selection,
        public_admission,
        terminal_growth,
    )
    from fundamental_service.capabilities.source import api

    assert application.service.MacroSeriesProviderPort is api.MacroSeriesProviderPort
    assert (
        application.service.MarketReferenceProviderPort
        is api.MarketReferenceProviderPort
    )
    assert industry_capital.ReferenceMetric is api.ReferenceMetric
    assert market_policy_deployment.MarketReferenceProviderPort is (
        api.MarketReferenceProviderPort
    )
    assert market_source_selection.MacroSeriesVintageV1 is api.MacroSeriesVintageV1
    assert (
        public_admission.MarketReferenceProviderPort is api.MarketReferenceProviderPort
    )
    assert terminal_growth.MacroSeriesVintageV1 is api.MacroSeriesVintageV1


def test_terminal_growth_policy_stays_with_valuation_owner():
    from fundamental_service import terminal_growth
    from fundamental_service.capabilities.source.providers import macro_series

    assert terminal_growth.NominalGdpGrowthCeilingV1.__module__ == (
        "fundamental_service.terminal_growth"
    )
    assert not hasattr(macro_series, "NominalGdpGrowthCeilingV1")


def test_pinned_composition_callers_use_canonical_provider_contracts():
    from fundamental_service import app, automatic_data_release
    from fundamental_service.capabilities.source import api
    from fundamental_service.capabilities.source.providers import (
        macro_series,
        market_reference,
    )

    assert app.MacroSeriesProviderPort is api.MacroSeriesProviderPort
    assert app.MarketReferenceProviderPort is api.MarketReferenceProviderPort
    assert automatic_data_release.MacroSeriesProviderPort is api.MacroSeriesProviderPort
    assert automatic_data_release.MarketReferenceProviderPort is (
        api.MarketReferenceProviderPort
    )
    assert macro_series.MacroSeriesProviderPort is api.MacroSeriesProviderPort
    assert (
        market_reference.MarketReferenceProviderPort is api.MarketReferenceProviderPort
    )
