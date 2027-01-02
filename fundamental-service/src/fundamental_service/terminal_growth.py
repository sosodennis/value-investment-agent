"""Source-neutral stable-growth policy; this is an assumption, not a forecast."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .contracts import MarketPolicyEvidenceV1, StrictModel, TraceV1
from .capabilities.source.api import (
    MacroObservationV1,
    MacroSeriesVintageV1,
    select_macro_vintage,
)
from .market_source_selection import (
    DailyMarketRatePolicyV1,
    MarketSourceError,
    select_market_rate,
)
from .numerical_policy import using_valuation_context
from .serialization import sha256_digest
from .capabilities.source.api import SourceAdmissionV1


class NominalGdpGrowthCeilingV1(BaseModel):
    """Versioned deterministic derivation from a source-neutral GDP vintage."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_version: str = "nominal-gdp-cagr-ceiling-v1"
    vintage_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    valuation_at: datetime
    available_at: datetime
    start_year: int
    end_year: int
    start_value: Decimal = Field(gt=0)
    end_value: Decimal = Field(gt=0)
    horizon_years: int = Field(gt=0)
    nominal_gdp_cagr: Decimal
    content_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @classmethod
    @using_valuation_context
    def derive(
        cls,
        vintage: MacroSeriesVintageV1,
        *,
        valuation_at: datetime,
        horizon_years: int = 10,
    ) -> NominalGdpGrowthCeilingV1:
        if (
            vintage.series_id != "us.nominal_gdp"
            or vintage.unit != "USD millions"
            or vintage.frequency != "annual"
        ):
            raise ValueError("GDP ceiling requires the canonical nominal GDP series")
        if valuation_at.tzinfo is None or valuation_at.utcoffset() is None:
            raise ValueError("valuation timestamp must include a timezone")
        valuation_at = valuation_at.astimezone(UTC)
        available_at = vintage.available_at.astimezone(UTC)
        if available_at > valuation_at:
            raise ValueError("GDP vintage is unavailable at the valuation timestamp")
        if horizon_years < 1:
            raise ValueError("GDP ceiling horizon must be positive")
        eligible: dict[int, MacroObservationV1] = {}
        for item in vintage.observations:
            if (
                item.period_start.month == 1
                and item.period_start.day == 1
                and item.period_end.month == 12
                and item.period_end.day == 31
                and item.period_start.year == item.period_end.year
                and item.period_end <= valuation_at.date()
            ):
                eligible[item.period_end.year] = item
        if not eligible:
            raise ValueError("GDP vintage has no annual observation by valuation date")
        end_year = max(eligible)
        start_year = end_year - horizon_years
        if start_year not in eligible:
            raise ValueError("GDP vintage lacks a complete nominal GDP horizon")
        if any(year not in eligible for year in range(start_year, end_year + 1)):
            raise ValueError("GDP vintage has a gap in the nominal GDP horizon")
        start_value, end_value = eligible[start_year].value, eligible[end_year].value
        if start_value <= 0 or end_value <= 0:
            raise ValueError("GDP ceiling endpoints must be positive")
        growth = (end_value / start_value) ** (Decimal(1) / Decimal(horizon_years)) - 1
        payload = {
            "policy_version": "nominal-gdp-cagr-ceiling-v1",
            "vintage_digest": vintage.content_digest,
            "valuation_at": valuation_at,
            "available_at": available_at,
            "start_year": start_year,
            "end_year": end_year,
            "start_value": start_value,
            "end_value": end_value,
            "horizon_years": horizon_years,
            "nominal_gdp_cagr": growth,
        }
        return cls.model_validate({**payload, "content_digest": sha256_digest(payload)})

    @model_validator(mode="after")
    def digest_matches(self) -> NominalGdpGrowthCeilingV1:
        if self.valuation_at.tzinfo is None or self.valuation_at.utcoffset() is None:
            raise ValueError("valuation timestamp must include a timezone")
        if self.available_at.tzinfo is None or self.available_at.utcoffset() is None:
            raise ValueError("GDP vintage availability must include a timezone")
        expected = sha256_digest(self.model_dump(exclude={"content_digest"}))
        if expected != self.content_digest:
            raise ValueError("GDP ceiling digest does not match content")
        return self


class TerminalGrowthPlanV1(StrictModel):
    protocol: Literal["nominal-gdp-riskfree-ceiling-v1"] = (
        "nominal-gdp-riskfree-ceiling-v1"
    )
    issuer_id: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    valuation_at: datetime
    currency: Literal["USD"] = "USD"
    gdp_horizon_years: int = Field(ge=1, le=100)
    maximum_gdp_period_age_days: int = Field(ge=0)
    risk_free_policy: DailyMarketRatePolicyV1

    @field_validator("valuation_at")
    @classmethod
    def aware_valuation(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("terminal policy requires a valuation timezone")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def compatible_rate(self) -> "TerminalGrowthPlanV1":
        if (
            self.risk_free_policy.currency != self.currency
            or self.risk_free_policy.series_id != "us.treasury_par_yield_10y"
        ):
            raise ValueError("terminal policy requires the USD long-term rate metric")
        return self


class TerminalGrowthSelectionV1(StrictModel):
    plan: TerminalGrowthPlanV1
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    value: Decimal = Field(allow_inf_nan=False)
    gdp_ceiling: NominalGdpGrowthCeilingV1
    risk_free_value: Decimal = Field(allow_inf_nan=False)
    risk_free_selection_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    trace: TraceV1
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def bounded_content(self) -> "TerminalGrowthSelectionV1":
        if self.value != min(self.risk_free_value, self.gdp_ceiling.nominal_gdp_cagr):
            raise ValueError("terminal assumption differs from its executable rule")
        if self.output_digest != sha256_digest(
            self.model_dump(exclude={"output_digest"})
        ):
            raise ValueError("terminal selection digest does not match content")
        return self


@using_valuation_context
def select_terminal_growth(
    plan: TerminalGrowthPlanV1, *, admissions: tuple[SourceAdmissionV1, ...]
) -> TerminalGrowthSelectionV1:
    """Use the latest admitted GDP vintage and rate without filling missing data."""
    ordered = tuple(
        sorted(
            {item.output_digest: item for item in admissions}.values(),
            key=lambda item: item.output_digest,
        )
    )
    candidates = tuple(
        item.vintage
        for item in ordered
        if item.status == "admitted"
        and item.request.intended_use == "valuation_preparation"
        and isinstance(item.vintage, MacroSeriesVintageV1)
        and item.vintage.series_id == "us.nominal_gdp"
    )
    try:
        vintage = select_macro_vintage(
            candidates, series_id="us.nominal_gdp", valuation_at=plan.valuation_at
        )
    except ValueError as error:
        raise MarketSourceError(
            "TERMINAL_GDP_SOURCE_UNAVAILABLE", str(error)
        ) from error
    try:
        ceiling = NominalGdpGrowthCeilingV1.derive(
            vintage,
            valuation_at=plan.valuation_at,
            horizon_years=plan.gdp_horizon_years,
        )
    except ValueError as error:
        raise MarketSourceError(
            "TERMINAL_GDP_HORIZON_UNAVAILABLE", str(error)
        ) from error
    age = (plan.valuation_at.date() - date(ceiling.end_year, 12, 31)).days
    if age > plan.maximum_gdp_period_age_days:
        raise MarketSourceError(
            "TERMINAL_GDP_PERIOD_STALE", "latest annual GDP period is stale"
        )
    rate = select_market_rate(
        ordered,
        policy=plan.risk_free_policy,
        valuation_at=plan.valuation_at,
        currency=plan.currency,
    )
    assert rate.trace.as_of is not None
    assert rate.trace.available_at is not None
    assert rate.trace.captured_at is not None
    originals = tuple(sorted(vintage.artifacts, key=lambda x: (x.source_id, x.uri)))
    input_digest = sha256_digest({"plan": plan, "admissions": ordered})
    payload = {
        "plan": plan,
        "input_digest": input_digest,
        "value": min(rate.value, ceiling.nominal_gdp_cagr),
        "gdp_ceiling": ceiling,
        "risk_free_value": rate.value,
        "risk_free_selection_digest": rate.output_digest,
        "trace": TraceV1(
            expression="min(nominal_gdp_cagr, long_term_risk_free_rate)",
            inputs=(ceiling.content_digest, rate.output_digest, sha256_digest(plan)),
            source_refs=tuple(
                sorted(
                    {
                        *rate.trace.source_refs,
                        *(item.content_sha256 for item in originals),
                        ceiling.content_digest,
                        rate.output_digest,
                        sha256_digest(plan),
                        input_digest,
                    }
                )
            ),
            source_ids=tuple(
                sorted(
                    {*rate.trace.source_ids, *(item.source_id for item in originals)}
                )
            ),
            source_uris=tuple(
                sorted({*rate.trace.source_uris, *(item.uri for item in originals)})
            ),
            source_versions=tuple(
                sorted(
                    {
                        *rate.trace.source_versions,
                        *(x.source_version for x in originals),
                    }
                )
            ),
            terms_references=tuple(
                sorted(
                    {
                        *rate.trace.terms_references,
                        *(x.terms_reference for x in originals),
                    }
                )
            ),
            as_of=rate.trace.as_of,
            available_at=max(rate.trace.available_at, vintage.available_at),
            captured_at=max(rate.trace.captured_at, vintage.captured_at),
            description="Explicit stable-growth policy assumption bounded by nominal "
            "GDP and long-term risk-free rate; not observed issuer growth or a "
            "history-sufficiency conclusion.",
        ),
    }
    return TerminalGrowthSelectionV1.model_validate(
        {**payload, "output_digest": sha256_digest(payload)}
    )


def terminal_growth_evidence(
    selection: TerminalGrowthSelectionV1,
) -> MarketPolicyEvidenceV1:
    """Describe a reproduced policy assumption without relabeling it as observed."""
    trace = selection.trace
    assert trace.as_of is not None
    assert trace.available_at is not None
    assert trace.captured_at is not None
    return MarketPolicyEvidenceV1(
        role="terminal_growth",
        method="approved_policy",
        value=selection.value,
        source_id="terminal-growth:" + selection.plan.protocol,
        source_uri="urn:fundamental:terminal-growth:" + selection.plan.protocol,
        content_hash=selection.output_digest,
        source_version=selection.plan.protocol,
        terms_reference="deployment-policy:" + selection.plan.policy_id,
        as_of=trace.as_of,
        available_at=trace.available_at,
        captured_at=trace.captured_at,
        rationale=trace.description or "Explicit bounded stable-growth assumption",
    )
