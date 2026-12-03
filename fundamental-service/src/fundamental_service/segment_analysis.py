"""Pure calculations and comparison policy for reviewed segment disclosures."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from .historical_metric_arithmetic import operating_margin, revenue_growth
from .numerical_policy import using_valuation_context
from .segment_contracts import (
    SegmentAnalysisV1,
    SegmentAvailableMetricV1,
    SegmentComparisonV1,
    SegmentConsolidatedDefinitionV1,
    SegmentDimensionDefinitionV1,
    SegmentFactV1,
    SegmentInputBundleV1,
    SegmentMetricId,
    SegmentMetricV1,
    SegmentPeriodV1,
    SegmentReportedFactV1,
    SegmentUnavailableMetricV1,
    SegmentUnavailableStatus,
)
from .serialization import sha256_digest

_REPORTABLE = {"geographic_reportable_segment", "business_reportable_segment"}
_RECONCILIATIONS: tuple[tuple[str, SegmentMetricId], ...] = (
    ("revenue", "revenue_reconciliation"),
    ("operating_income", "operating_income_reconciliation"),
)


def comparison_reason(earlier: SegmentPeriodV1, later: SegmentPeriodV1) -> str:
    if later.start != earlier.end + timedelta(days=1):
        return "fiscal_periods_not_adjacent"
    earlier_days = (earlier.end - earlier.start).days + 1
    later_days = (later.end - later.start).days + 1
    if earlier_days in {364, 371} and later_days in {364, 371}:
        return (
            "same_fiscal_week_count"
            if earlier_days == later_days
            else "fiscal_week_count_differs"
        )
    if (
        earlier_days in {365, 366}
        and later_days in {365, 366}
        and (earlier.start.month, earlier.start.day)
        == (later.start.month, later.start.day)
        and (earlier.end.month, earlier.end.day) == (later.end.month, later.end.day)
    ):
        return "same_calendar_fiscal_year_definition"
    return "fiscal_period_definition_unsupported"


def _refused(
    metric_id: SegmentMetricId,
    definition_id: str,
    period_id: str,
    operands: tuple[SegmentFactV1 | None, ...],
    formula: str,
    *,
    status: SegmentUnavailableStatus,
    reasons: tuple[str, ...],
) -> SegmentUnavailableMetricV1:
    return SegmentUnavailableMetricV1(
        metric_id=metric_id,
        definition_id=definition_id,
        period_id=period_id,
        input_ids=tuple(item.witness_id for item in operands if item is not None),
        formula=formula,
        status=status,
        reason_codes=reasons,
    )


def _operand_issue(
    operands: tuple[SegmentFactV1 | None, ...],
) -> tuple[SegmentUnavailableStatus, tuple[str, ...]] | None:
    if any(item is None for item in operands):
        return "missing_input", ("required_fact_unavailable",)
    unavailable = [
        item for item in operands if not isinstance(item, SegmentReportedFactV1)
    ]
    if unavailable:
        codes = tuple(
            sorted({item.reason_code for item in unavailable if item is not None})
        )
        status: SegmentUnavailableStatus = (
            "source_failure"
            if any(
                item.status == "source_failure"
                for item in unavailable
                if item is not None
            )
            else "unsupported"
        )
        return status, codes
    return None


def _ratio(
    metric_id: SegmentMetricId,
    definition_id: str,
    period_id: str,
    numerator: SegmentFactV1 | None,
    denominator: SegmentFactV1 | None,
    formula: str,
) -> SegmentMetricV1:
    operands = (numerator, denominator)
    issue = _operand_issue(operands)
    if issue:
        return _refused(
            metric_id,
            definition_id,
            period_id,
            operands,
            formula,
            status=issue[0],
            reasons=issue[1],
        )
    assert isinstance(numerator, SegmentReportedFactV1)
    assert isinstance(denominator, SegmentReportedFactV1)
    if denominator.value <= 0:
        return _refused(
            metric_id,
            definition_id,
            period_id,
            operands,
            formula,
            status="invalid_denominator",
            reasons=("positive_revenue_required",),
        )
    value = (
        revenue_growth(numerator.value, denominator.value)
        if metric_id == "segment_revenue_yoy_growth"
        else operating_margin(numerator.value, denominator.value)
        if metric_id == "segment_operating_margin"
        else numerator.value / denominator.value
    )
    return SegmentAvailableMetricV1(
        metric_id=metric_id,
        definition_id=definition_id,
        period_id=period_id,
        input_ids=(numerator.witness_id, denominator.witness_id),
        formula=formula,
        value=value,
        unit="xbrli:pure",
        representation="decimal_ratio",
    )


@using_valuation_context
def calculate_segment_analysis(bundle: SegmentInputBundleV1) -> SegmentAnalysisV1:
    selected_sources = {
        source.source_id
        for source in bundle.sources
        if source.disclosure_role == "selected_disclosure"
    }
    selected = [
        definition
        for definition in bundle.definitions
        if definition.source_id in selected_sources
    ]
    lookup: dict[tuple[str, str, str], SegmentFactV1] = {
        (item.definition_id, item.period_id, item.metric): item for item in bundle.facts
    }

    def fact(definition_id: str, period_id: str, metric: str) -> SegmentFactV1 | None:
        return lookup.get((definition_id, period_id, metric))

    metrics: list[SegmentMetricV1] = []
    comparisons = list(bundle.disclosure_changes)
    periods = sorted(bundle.periods, key=lambda item: item.end)
    for definition in selected:
        if definition.kind not in _REPORTABLE | {"product_service"}:
            continue
        consolidated = next(
            item
            for item in selected
            if isinstance(item, SegmentConsolidatedDefinitionV1)
            and item.source_id == definition.source_id
        )
        for index, period in enumerate(periods):
            revenue = fact(definition.definition_id, period.period_id, "revenue")
            consolidated_revenue = fact(
                consolidated.definition_id, period.period_id, "revenue"
            )
            metrics.append(
                _ratio(
                    "product_service_revenue_share"
                    if definition.kind == "product_service"
                    else "segment_revenue_share",
                    definition.definition_id,
                    period.period_id,
                    revenue,
                    consolidated_revenue,
                    "scope_revenue / matching_consolidated_revenue",
                )
            )
            if definition.kind == "product_service":
                continue
            metrics.append(
                _ratio(
                    "segment_operating_margin",
                    definition.definition_id,
                    period.period_id,
                    fact(
                        definition.definition_id, period.period_id, "operating_income"
                    ),
                    revenue,
                    "segment_operating_income / segment_revenue",
                )
            )
            if index == 0:
                metrics.append(
                    _refused(
                        "segment_revenue_yoy_growth",
                        definition.definition_id,
                        period.period_id,
                        (revenue,),
                        "segment_revenue / comparable_prior_segment_revenue - 1",
                        status="unsupported",
                        reasons=("comparison_period_outside_reviewed_coverage",),
                    )
                )
                continue
            earlier = periods[index - 1]
            prior = fact(definition.definition_id, earlier.period_id, "revenue")
            reason = comparison_reason(earlier, period)
            comparable = reason in {
                "same_fiscal_week_count",
                "same_calendar_fiscal_year_definition",
            }
            comparisons.append(
                SegmentComparisonV1(
                    comparison_id=definition.definition_id + ":" + period.period_id,
                    earlier_period_id=earlier.period_id,
                    later_period_id=period.period_id,
                    earlier_definition_version=definition.version,
                    later_definition_version=definition.version,
                    status="comparable" if comparable else "incomparable",
                    reason_code=reason,
                    explanation="Company-provided columns in the same reviewed disclosure definition; actual periods are retained. "
                    + (
                        "Growth is permitted by the declared fiscal-calendar policy."
                        if comparable
                        else "No normalization or growth value is supplied."
                    ),
                    citation_ids=definition.citation_ids,
                )
            )
            metrics.append(
                _ratio(
                    "segment_revenue_yoy_growth",
                    definition.definition_id,
                    period.period_id,
                    revenue,
                    prior,
                    "segment_revenue / comparable_prior_segment_revenue - 1",
                )
                if comparable
                else _refused(
                    "segment_revenue_yoy_growth",
                    definition.definition_id,
                    period.period_id,
                    (revenue, prior),
                    "segment_revenue / comparable_prior_segment_revenue - 1",
                    status="incomparable",
                    reasons=(reason,),
                )
            )
        for other in bundle.definitions:
            if (
                other.source_id not in selected_sources
                and other.kind == definition.kind
                and isinstance(other, SegmentDimensionDefinitionV1)
                and isinstance(definition, SegmentDimensionDefinitionV1)
                and other.dimensions == definition.dimensions
            ):
                comparisons.append(
                    SegmentComparisonV1(
                        comparison_id=other.definition_id
                        + ":"
                        + definition.definition_id,
                        earlier_period_id=periods[0].period_id,
                        later_period_id=periods[-1].period_id,
                        earlier_definition_version=other.version,
                        later_definition_version=definition.version,
                        status="incomparable",
                        reason_code="definition_bridge_not_reviewed",
                        explanation="Matching names or axis/member QNames do not establish equal business definitions across original disclosures. The original observations remain separate.",
                        citation_ids=definition.citation_ids,
                    )
                )

    for group in bundle.segment_sets:
        if group.source_id not in selected_sources:
            continue
        consolidated = next(
            item
            for item in selected
            if item.kind == "consolidated" and item.source_id == group.source_id
        )
        for period in periods:
            for role, metric_id in _RECONCILIATIONS:
                parts = tuple(
                    fact(identity, period.period_id, role)
                    for identity in group.definition_ids
                )
                costs = tuple(
                    fact(adjustment.definition_id, period.period_id, adjustment.metric)
                    for adjustment in group.operating_adjustments
                    if role == "operating_income"
                )
                total = fact(consolidated.definition_id, period.period_id, role)
                operands = (*parts, *costs, total)
                formula = "sum(complete_reported_segments) - reported_corporate_adjustments - consolidated_total"
                issue = _operand_issue(operands)
                if issue:
                    metrics.append(
                        _refused(
                            metric_id,
                            consolidated.definition_id,
                            period.period_id,
                            operands,
                            formula,
                            status="incomplete",
                            reasons=("complete_segment_set_required", *issue[1]),
                        )
                    )
                    continue
                assert isinstance(total, SegmentReportedFactV1)
                segment_total = sum(
                    (
                        item.value
                        for item in parts
                        if isinstance(item, SegmentReportedFactV1)
                    ),
                    Decimal(0),
                )
                cost_total = sum(
                    (
                        item.value
                        for item in costs
                        if isinstance(item, SegmentReportedFactV1)
                    ),
                    Decimal(0),
                )
                residual = segment_total - cost_total - total.value
                metrics.append(
                    SegmentAvailableMetricV1(
                        metric_id=metric_id,
                        definition_id=consolidated.definition_id,
                        period_id=period.period_id,
                        input_ids=tuple(
                            item.witness_id for item in operands if item is not None
                        ),
                        formula=formula,
                        value=residual,
                        unit=bundle.binding.scope.unit,
                        representation="currency_amount",
                        interpretation="reported_complete_set_matches_consolidated"
                        if residual == 0
                        else "nonzero_residual_requires_review",
                    )
                )

    body = {
        **bundle.model_dump(),
        "contract_version": "fundamental.segment-analysis.v1",
        "input_digest": sha256_digest(bundle),
        "metrics": tuple(metrics),
        "comparisons": tuple(comparisons),
        "quality": "provisional",
        "valuation_eligibility": "not_evaluated",
        "supported_history_threshold": None,
    }
    return SegmentAnalysisV1.model_validate({**body, "result_id": sha256_digest(body)})
