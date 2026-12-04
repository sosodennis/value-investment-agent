"""Compare admitted reported operating measures without creating financial formulas."""

from __future__ import annotations

from typing import TypedDict

from .health_contracts import (
    HealthAvailableInputV1,
    HealthAvailableMetricV1,
    HealthMetricsV1,
    HealthMetricV1,
    HealthInputV1,
    HealthPeriodV1,
    HealthUnavailableMetricV1,
)
from .peer_contracts import (
    PeerAvailableCellV1,
    PeerCellV1,
    PeerComparisonV1,
    PeerInputBundleV1,
    PeerMarketMetricV1,
    PeerMetricId,
    PeerPeriodV1,
    PeerUnavailableCellV1,
)
from .serialization import sha256_digest

METRICS: tuple[PeerMetricId, ...] = (
    "revenue",
    "operating_income",
    "operating_margin",
)


class _CellIdentity(TypedDict):
    issuer_id: str
    period: PeerPeriodV1
    metric_id: PeerMetricId
    health_result_id: str
    health_period_id: str | None
    definition_version: str


def _period(company: HealthMetricsV1, period: PeerPeriodV1) -> HealthPeriodV1 | None:
    matches = [
        candidate
        for candidate in company.periods
        if (candidate.start, candidate.end, candidate.frequency)
        == (period.start, period.end, period.frequency)
    ]
    return matches[0] if len(matches) == 1 else None


def _cell(
    company: HealthMetricsV1,
    period: PeerPeriodV1,
    metric_id: PeerMetricId,
    comparison_reasons: tuple[str, ...],
) -> PeerCellV1:
    selected = _period(company, period)
    period_id = selected.period_id if selected is not None else None
    base: _CellIdentity = dict(
        issuer_id=company.binding.scope.issuer_id,
        period=period,
        metric_id=metric_id,
        health_result_id=company.result_id,
        health_period_id=period_id,
        definition_version="reported-consolidated-us-gaap-no-adjustments-v1",
    )
    if comparison_reasons:
        return PeerUnavailableCellV1(
            **base, input_ids=(), status="incomparable", reason_codes=comparison_reasons
        )
    if selected is None:
        duration_differs = any(
            candidate.end == period.end for candidate in company.periods
        )
        return PeerUnavailableCellV1(
            **base,
            input_ids=(),
            status="incomparable" if duration_differs else "missing_input",
            reason_codes=(
                "actual_duration_differs" if duration_differs else "period_unavailable",
            ),
        )
    measures: list[HealthMetricV1 | HealthInputV1]
    if metric_id == "operating_margin":
        measures = [
            metric
            for metric in company.metrics
            if metric.metric_id == metric_id and metric.period_id == period_id
        ]
    else:
        measures = [
            operand
            for operand in company.inputs
            if operand.role == metric_id and operand.period_id == period_id
        ]
    if len(measures) != 1:
        return PeerUnavailableCellV1(
            **base,
            input_ids=(),
            status="missing_input",
            reason_codes=("required_measure_unavailable_or_ambiguous",),
        )
    measure = measures[0]
    input_ids = (
        (measure.input_id,)
        if isinstance(measure, HealthAvailableInputV1)
        else (measure.input_ids if isinstance(measure, HealthAvailableMetricV1) else ())
    )
    if not isinstance(measure, HealthAvailableInputV1 | HealthAvailableMetricV1):
        return PeerUnavailableCellV1(
            **base,
            input_ids=input_ids,
            status="source_failure"
            if measure.status == "source_failure"
            else "missing_input",
            reason_codes=measure.reason_codes
            if isinstance(measure, HealthUnavailableMetricV1)
            else (measure.reason_code,),
        )
    expected_unit = (
        "1" if metric_id == "operating_margin" else company.binding.scope.unit
    )
    if measure.unit != expected_unit:
        return PeerUnavailableCellV1(
            **base,
            input_ids=input_ids,
            status="incomparable",
            reason_codes=("unit_differs",),
        )
    return PeerAvailableCellV1(
        **base,
        input_ids=input_ids,
        value=measure.value,
        unit=measure.unit,
        expression=measure.expression
        if isinstance(measure, HealthAvailableMetricV1)
        else "reported " + metric_id,
    )


def compare_operating_peers(bundle: PeerInputBundleV1) -> PeerComparisonV1:
    currencies = {company.binding.scope.currency for company in bundle.companies}
    units = {company.binding.scope.unit for company in bundle.companies}
    definitions = {
        sha256_digest((company.policy.decimal_precision, definition))
        for company in bundle.companies
        for definition in company.policy.definitions
        if definition.metric_id == "operating_margin"
    }
    cells: list[PeerCellV1] = []
    markets: list[PeerMarketMetricV1] = []
    for period in bundle.cohort.periods:
        for company in bundle.companies:
            for metric_id in METRICS:
                reasons = (
                    ("currency_differs",)
                    if len(currencies) != 1
                    else ("unit_differs",)
                    if len(units) != 1
                    else ("accounting_definition_differs",)
                    if metric_id == "operating_margin"
                    and (
                        len(definitions) != 1
                        or any(
                            not any(
                                d.metric_id == metric_id
                                for d in member.policy.definitions
                            )
                            for member in bundle.companies
                        )
                    )
                    else ()
                )
                cells.append(_cell(company, period, metric_id, reasons))
            selected = _period(company, period)
            earnings = [
                operand
                for operand in company.inputs
                if isinstance(operand, HealthAvailableInputV1)
                and operand.role == "net_income"
                and selected is not None
                and operand.period_id == selected.period_id
            ]
            negative = len(earnings) == 1 and earnings[0].value <= 0
            for market_id in ("price_to_earnings", "ev_to_revenue", "ev_to_ebitda"):
                inapplicable = market_id == "price_to_earnings" and negative
                markets.append(
                    PeerMarketMetricV1(
                        issuer_id=company.binding.scope.issuer_id,
                        period=period,
                        metric_id=market_id,
                        status="not_applicable" if inapplicable else "unavailable",
                        reason_codes=("non_positive_earnings",)
                        if inapplicable
                        else (
                            "missing_quote",
                            "security_earnings_evidence_unavailable"
                            if market_id == "price_to_earnings"
                            else "capital_evidence_unavailable",
                        ),
                        input_ids=tuple(operand.input_id for operand in earnings)
                        if market_id == "price_to_earnings"
                        else (),
                    )
                )
    payload = dict(
        **bundle.model_dump(),
        contract_version="fundamental.operating-peers.v1",
        input_digest=sha256_digest(bundle),
        cells=tuple(cells),
        market_metrics=tuple(markets),
        valuation_eligibility="not_evaluated",
    )
    return PeerComparisonV1(result_id=sha256_digest(payload), **payload)
