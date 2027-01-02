"""Verify source-owned market provider implementations and public imports."""

from pathlib import Path


def test_market_provider_implementations_and_contracts_live_in_source_providers():
    from fundamental_service import bea_source
    from fundamental_service import damodaran_source
    from fundamental_service import macro_series
    from fundamental_service import market_reference
    from fundamental_service import sofr_source
    from fundamental_service import treasury_source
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

    assert bea_source.BeaNominalGdpVintageProvider is api.BeaNominalGdpVintageProvider
    assert damodaran_source.DamodaranReferenceProvider is api.DamodaranReferenceProvider
    assert macro_series.MacroSeriesVintageV1 is api.MacroSeriesVintageV1
    assert market_reference.MarketReferenceVintageV1 is api.MarketReferenceVintageV1
    assert sofr_source.parse_new_york_fed_sofr is api.parse_new_york_fed_sofr
    assert treasury_source.TreasuryParYieldVintageProvider is (
        api.TreasuryParYieldVintageProvider
    )


def test_non_pinned_production_callers_use_source_provider_contracts():
    from fundamental_service import application
    from fundamental_service import industry_capital
    from fundamental_service import market_policy_deployment
    from fundamental_service import market_source_selection
    from fundamental_service import public_admission
    from fundamental_service import terminal_growth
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


def test_terminal_growth_policy_stays_with_valuation_owner_and_legacy_import():
    from fundamental_service import macro_series, terminal_growth
    from fundamental_service.capabilities.source import api

    assert (
        macro_series.NominalGdpGrowthCeilingV1
        is terminal_growth.NominalGdpGrowthCeilingV1
    )
    assert not hasattr(api, "NominalGdpGrowthCeilingV1")


def test_v76_pinned_composition_callers_keep_legacy_provider_identities():
    from fundamental_service import app, automatic_data_release
    from fundamental_service import macro_series, market_reference
    from fundamental_service.capabilities.source import api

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
