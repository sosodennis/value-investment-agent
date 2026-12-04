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
    HealthCanonicalEvidenceV1,
    HealthMappedEvidenceV1,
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
    PeerDisclosureBridgeV1,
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


def _disclosure_identity(operand: HealthAvailableInputV1) -> tuple[object, ...]:
    evidence = operand.evidence
    if isinstance(evidence, HealthCanonicalEvidenceV1):
        fact = evidence.fact
        return (
            fact.accession_number,
            fact.source.content_hash,
            fact.concept,
            fact.context.context_id,
        )
    if isinstance(evidence, HealthMappedEvidenceV1):
        return (
            evidence.accession_number,
            evidence.source_content_hash,
            evidence.fact.concept,
            evidence.fact.context_id,
        )
    return ()


def _accounting_identity(operand: HealthAvailableInputV1) -> tuple[object, ...]:
    evidence = operand.evidence
    if isinstance(evidence, HealthCanonicalEvidenceV1):
        fact = evidence.fact
        return (
            fact.issuer_id,
            fact.normalized_field,
            fact.concept,
            fact.period_start,
            fact.period_end,
            fact.instant,
            fact.unit,
            fact.context.consolidation_scope,
            tuple((d.name, d.member) for d in fact.context.dimensions),
        )
    if isinstance(evidence, HealthMappedEvidenceV1):
        parsed = evidence.fact
        return (
            parsed.entity_identifier,
            operand.role,
            parsed.concept,
            parsed.period_start,
            parsed.period_end,
            parsed.instant,
            parsed.unit,
            parsed.consolidation_scope,
            parsed.dimensions,
        )
    return ()


def _bridge(
    bundle: PeerInputBundleV1, company: HealthMetricsV1, period: PeerPeriodV1, role: str
) -> PeerDisclosureBridgeV1:
    selected_period = _period(company, period)
    selected = [
        item
        for item in company.inputs
        if selected_period is not None
        and item.period_id == selected_period.period_id
        and item.role == role
    ]
    originals = [
        item.operand
        for item in bundle.original_inputs
        if item.issuer_id == company.binding.scope.issuer_id
        and selected_period is not None
        and item.operand.period_id == selected_period.period_id
        and item.operand.role == role
    ]
    original = originals[0] if len(originals) == 1 else None
    current = selected[0] if len(selected) == 1 else None
    status = "missing_input"
    reasons: tuple[str, ...] = ("original_or_selected_witness_missing_or_ambiguous",)
    if isinstance(original, HealthAvailableInputV1) and isinstance(
        current, HealthAvailableInputV1
    ):
        accounting = _accounting_identity(original)
        if (
            not accounting
            or accounting != _accounting_identity(current)
            or accounting[0] != company.binding.scope.issuer_id
            or accounting[7] != "consolidated"
            or accounting[8]
        ):
            status, reasons = (
                "incomparable",
                ("original_selected_accounting_definition_differs",),
            )
        elif original.value != current.value:
            status, reasons = "incomparable", ("original_selected_value_differs",)
        elif _disclosure_identity(original) == _disclosure_identity(current):
            status, reasons = "same_disclosure", ()
        else:
            status, reasons = (
                "equivalent_comparative",
                ("reviewed_original_equals_selected_company_comparative",),
            )
    return PeerDisclosureBridgeV1.model_validate(
        {
            "issuer_id": company.binding.scope.issuer_id,
            "period": period,
            "role": role,
            "original_input_id": original.input_id if original is not None else None,
            "selected_input_id": current.input_id if current is not None else None,
            "status": status,
            "reason_codes": reasons,
        }
    )


def _cell(
    company: HealthMetricsV1,
    period: PeerPeriodV1,
    metric_id: PeerMetricId,
    comparison_reasons: tuple[str, ...],
    bridges: tuple[PeerDisclosureBridgeV1, ...],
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
    roles = (
        {"revenue", "operating_income"}
        if metric_id == "operating_margin"
        else {metric_id}
    )
    refused = [
        bridge
        for bridge in bridges
        if bridge.role in roles and bridge.status in {"missing_input", "incomparable"}
    ]
    if refused:
        return PeerUnavailableCellV1(
            **base,
            input_ids=tuple(
                bridge.selected_input_id
                for bridge in refused
                if bridge.selected_input_id is not None
            ),
            status="incomparable"
            if any(bridge.status == "incomparable" for bridge in refused)
            else "missing_input",
            reason_codes=tuple(
                sorted({reason for bridge in refused for reason in bridge.reason_codes})
            ),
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
    disclosure_bridges: list[PeerDisclosureBridgeV1] = []
    for period in bundle.cohort.periods:
        for company in bundle.companies:
            bridges = tuple(
                _bridge(bundle, company, period, role)
                for role in ("revenue", "operating_income", "net_income")
            )
            disclosure_bridges.extend(bridges)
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
                cells.append(_cell(company, period, metric_id, reasons, bridges))
            selected = _period(company, period)
            earnings = [
                operand
                for operand in company.inputs
                if isinstance(operand, HealthAvailableInputV1)
                and operand.role == "net_income"
                and selected is not None
                and operand.period_id == selected.period_id
            ]
            earnings_bridge = next(
                bridge for bridge in bridges if bridge.role == "net_income"
            )
            negative = (
                len(earnings) == 1
                and earnings[0].value <= 0
                and earnings_bridge.status
                in {"same_disclosure", "equivalent_comparative"}
            )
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
        disclosure_bridges=tuple(disclosure_bridges),
        valuation_eligibility="not_evaluated",
    )
    return PeerComparisonV1(result_id=sha256_digest(payload), **payload)
