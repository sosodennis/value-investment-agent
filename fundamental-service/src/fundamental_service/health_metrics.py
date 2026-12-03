"""Deterministic financial-health policy. No I/O, source discovery, or valuation."""

from __future__ import annotations

from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext

from .contracts import QualityStatus
from .historical_metric_arithmetic import operating_margin, revenue_growth
from .health_contracts import (
    HealthAvailableInputV1,
    HealthAvailableMetricV1,
    HealthFrequency,
    HealthInputBundleV1,
    HealthFiscalEvidenceV1,
    HealthMetricDefinitionV1,
    HealthMetricsV1,
    HealthMetricV1,
    HealthPeriodV1,
    HealthPolicyV1,
    HealthUnavailableInputV1,
    HealthUnavailableMetricV1,
    MetricId,
    UnavailableStatus,
)
from .serialization import sha256_digest

_ALL: tuple[HealthFrequency, ...] = ("annual", "quarter", "ttm")
_ANNUAL: tuple[HealthFrequency, ...] = ("annual",)
CAPITAL_ROLES = (
    "commercial_paper",
    "current_term_debt",
    "noncurrent_term_debt",
    "equity",
    "cash_and_equivalents",
)


def definitions() -> tuple[HealthMetricDefinitionV1, ...]:
    return (
        HealthMetricDefinitionV1(
            metric_id="revenue_yoy_growth",
            expression="revenue / prior_revenue - 1",
            roles=("revenue", "prior_revenue"),
            frequencies=_ALL,
            representation="decimal_ratio",
            denominator_policy="prior_revenue > 0",
            accounting_policy="Reported comparable fiscal year or same fiscal quarter; TTM versus year-earlier four-quarter window. Actual 52/53-week spans retained; no week normalization.",
        ),
        HealthMetricDefinitionV1(
            metric_id="operating_margin",
            expression="operating_income / revenue",
            roles=("operating_income", "revenue"),
            frequencies=_ALL,
            representation="decimal_ratio",
            denominator_policy="revenue > 0",
            accounting_policy="Reported operating income, including reported compensation expense; no SBC addback.",
        ),
        HealthMetricDefinitionV1(
            metric_id="cfo_to_net_income",
            expression="operating_cash_flow / net_income",
            roles=("operating_cash_flow", "net_income"),
            frequencies=_ALL,
            representation="decimal_ratio",
            denominator_policy="net_income > 0",
            accounting_policy="Matched-duration reported CFO and net income. Negative CFO is retained.",
        ),
        HealthMetricDefinitionV1(
            metric_id="cfo_minus_cash_capex",
            expression="operating_cash_flow - cash_capex",
            roles=("operating_cash_flow", "cash_capex"),
            frequencies=_ANNUAL,
            representation="currency_amount",
            denominator_policy="none; cash_capex >= 0",
            accounting_policy="Gross cash purchases of PP&E are positive outflows. Preserve the source sign; reject negative rather than abs(). This FCF is not FCFF. CFO retains its reported SBC reconciliation; no additional SBC adjustment.",
        ),
        HealthMetricDefinitionV1(
            metric_id="roic_reported_tax_ex_leases",
            expression="operating_income * (1 - reported_effective_tax_rate) / ((commercial_paper + current_term_debt + noncurrent_term_debt + equity - cash_and_equivalents + opening_commercial_paper + opening_current_term_debt + opening_noncurrent_term_debt + opening_equity - opening_cash_and_equivalents) / 2)",
            roles=(
                "operating_income",
                "reported_effective_tax_rate",
                *CAPITAL_ROLES,
                *("opening_" + role for role in CAPITAL_ROLES),
            ),
            frequencies=_ANNUAL,
            representation="decimal_ratio",
            denominator_policy="average invested capital > 0; reported ETR in [0,1]",
            accounting_policy="Diagnostic book ROIC using reported ETR (including its disclosed precision), not normalized cash taxes. Average opening/closing borrowings plus reported stockholders equity less cash/equivalents. Exclude all leases, restricted cash and securities; do not deduct other investments. R&D remains expensed. No SBC addback or valuation policy change.",
        ),
        HealthMetricDefinitionV1(
            metric_id="sbc_cash_flow_addback_to_revenue",
            expression="sbc_cash_flow_addback / revenue",
            roles=("sbc_cash_flow_addback", "revenue"),
            frequencies=_ANNUAL,
            representation="decimal_ratio",
            denominator_policy="revenue > 0",
            accounting_policy="Reported cash-flow ShareBasedCompensation reconciliation amount. This diagnostic is not a certification of all recognized compensation expense and makes no valuation cash-flow/dilution adjustment.",
        ),
        HealthMetricDefinitionV1(
            metric_id="period_end_common_shares_yoy",
            expression="common_shares / prior_common_shares - 1",
            roles=("common_shares", "prior_common_shares"),
            frequencies=_ANNUAL,
            representation="decimal_ratio",
            denominator_policy="both fiscal-end share counts > 0",
            accounting_policy="Fiscal-end common outstanding shares of the same class. Never substitute cover-page later-date shares or diluted weighted averages.",
        ),
        HealthMetricDefinitionV1(
            metric_id="diluted_weighted_average_shares_yoy",
            expression="diluted_weighted_average_shares / prior_diluted_weighted_average_shares - 1",
            roles=(
                "diluted_weighted_average_shares",
                "prior_diluted_weighted_average_shares",
            ),
            frequencies=_ANNUAL,
            representation="decimal_ratio",
            denominator_policy="both full-period diluted share counts > 0",
            accounting_policy="Reported full-period diluted weighted averages; separate from outstanding shares. No four-quarter summation or inferred future dilution.",
        ),
        HealthMetricDefinitionV1(
            metric_id="net_debt_ex_leases",
            expression="commercial_paper + current_term_debt + noncurrent_term_debt - cash_and_equivalents",
            roles=(
                "commercial_paper",
                "current_term_debt",
                "noncurrent_term_debt",
                "cash_and_equivalents",
            ),
            frequencies=_ANNUAL,
            representation="currency_amount",
            denominator_policy="none; borrowing and cash operands >= 0",
            accounting_policy="Carrying values of commercial paper and current/noncurrent term debt, excluding all leases. Subtract balance-sheet unrestricted cash/equivalents only. Exclude restricted cash and securities; unknown components are not zero.",
        ),
        HealthMetricDefinitionV1(
            metric_id="ebit_to_gross_interest_expense",
            expression="operating_income / gross_interest_expense",
            roles=("operating_income", "gross_interest_expense"),
            frequencies=_ANNUAL,
            representation="decimal_ratio",
            denominator_policy="gross_interest_expense > 0",
            accounting_policy="Matched-duration gross interest expense, not net interest or cash interest paid. Preserve negative EBIT coverage.",
        ),
        HealthMetricDefinitionV1(
            metric_id="current_ratio",
            expression="current_assets / current_liabilities",
            roles=("current_assets", "current_liabilities"),
            frequencies=_ALL,
            representation="decimal_ratio",
            denominator_policy="current_liabilities > 0",
            accounting_policy="Both stocks at period end, including for TTM. Never sum four quarterly balance sheets.",
        ),
    )


def health_policy(*, mapping_digest: str, executable_digest: str) -> HealthPolicyV1:
    return HealthPolicyV1(
        mapping_policy_digest=mapping_digest,
        executable_digest=executable_digest,
        definitions=definitions(),
    )


def comparison_period(
    period: HealthPeriodV1, periods: tuple[HealthPeriodV1, ...]
) -> HealthPeriodV1 | None:
    """Use explicit fiscal slots, adjacency and actual duration, not year labels."""
    if period.start is None:
        return None
    candidates = []
    for other in periods:
        if (
            other.start is None
            or other.frequency != period.frequency
            or other.end >= period.start
        ):
            continue
        current_days = (period.end - period.start).days + 1
        prior_days = (other.end - other.start).days + 1
        if abs(current_days - prior_days) > 7:
            continue
        if period.frequency == "annual":
            eligible = (
                (period.start - other.end).days == 1
                and 350 <= prior_days <= 380
                and 350 <= current_days <= 380
            )
        else:
            eligible = (
                period.fiscal_year is not None
                and other.fiscal_year is not None
                and period.fiscal_year == other.fiscal_year + 1
                and period.fiscal_slot == other.fiscal_slot
                and 350 <= (period.end - other.end).days <= 380
            )
        if eligible:
            candidates.append(other)
    return candidates[0] if len(candidates) == 1 else None


def _value(
    metric: MetricId, values: dict[str, Decimal]
) -> tuple[Decimal | None, str | None]:
    if metric == "operating_margin" and values["revenue"] > 0:
        return operating_margin(values["operating_income"], values["revenue"]), None
    if metric == "revenue_yoy_growth" and values["prior_revenue"] > 0:
        return revenue_growth(values["revenue"], values["prior_revenue"]), None
    if metric == "cfo_minus_cash_capex":
        if values["cash_capex"] < 0:
            return None, "HEALTH_CAPEX_OUTFLOW_SIGN_INVALID"
        return values["operating_cash_flow"] - values["cash_capex"], None
    if metric == "net_debt_ex_leases":
        if any(value < 0 for value in values.values()):
            return None, "HEALTH_BORROWING_OR_CASH_NEGATIVE"
        return values["commercial_paper"] + values["current_term_debt"] + values[
            "noncurrent_term_debt"
        ] - values["cash_and_equivalents"], None
    if metric == "roic_reported_tax_ex_leases":
        tax = values["reported_effective_tax_rate"]
        if not 0 <= tax <= 1:
            return None, "HEALTH_REPORTED_TAX_RATE_OUT_OF_RANGE"
        for prefix in ("", "opening_"):
            if any(
                values[prefix + role] < 0 for role in CAPITAL_ROLES if role != "equity"
            ):
                return None, "HEALTH_BORROWING_OR_CASH_NEGATIVE"
        capital = (
            sum(
                (
                    values[prefix + "commercial_paper"]
                    + values[prefix + "current_term_debt"]
                    + values[prefix + "noncurrent_term_debt"]
                    + values[prefix + "equity"]
                    - values[prefix + "cash_and_equivalents"]
                    for prefix in ("", "opening_")
                ),
                Decimal(0),
            )
            / 2
        )
        if capital <= 0:
            return None, "HEALTH_INVESTED_CAPITAL_NONPOSITIVE"
        return values["operating_income"] * (1 - tax) / capital, None
    ratio_roles: dict[MetricId, tuple[str, str, bool]] = {
        "revenue_yoy_growth": ("revenue", "prior_revenue", True),
        "operating_margin": ("operating_income", "revenue", False),
        "cfo_to_net_income": ("operating_cash_flow", "net_income", False),
        "sbc_cash_flow_addback_to_revenue": ("sbc_cash_flow_addback", "revenue", False),
        "period_end_common_shares_yoy": ("common_shares", "prior_common_shares", True),
        "diluted_weighted_average_shares_yoy": (
            "diluted_weighted_average_shares",
            "prior_diluted_weighted_average_shares",
            True,
        ),
        "ebit_to_gross_interest_expense": (
            "operating_income",
            "gross_interest_expense",
            False,
        ),
        "current_ratio": ("current_assets", "current_liabilities", False),
    }
    numerator, denominator, growth = ratio_roles[metric]
    if values[denominator] <= 0:
        return None, "HEALTH_DENOMINATOR_ZERO" if values[
            denominator
        ] == 0 else "HEALTH_DENOMINATOR_NEGATIVE"
    if (
        metric
        in {"period_end_common_shares_yoy", "diluted_weighted_average_shares_yoy"}
        and values[numerator] <= 0
    ):
        return None, "HEALTH_SHARES_NONPOSITIVE"
    result = values[numerator] / values[denominator]
    return result - 1 if growth else result, None


def calculate_health_metrics(bundle: HealthInputBundleV1) -> HealthMetricsV1:
    ledger = {(item.period_id, item.role): item for item in bundle.inputs}
    metrics: list[HealthMetricV1] = []
    for period in bundle.periods:
        prior = comparison_period(period, bundle.periods)
        for definition in bundle.policy.definitions:
            metric_id = definition.metric_id
            has_comparison = any(role.startswith("prior_") for role in definition.roles)
            comparison_id = prior.period_id if has_comparison and prior else None
            selected = []
            missing = []
            values = {}
            for role in definition.roles:
                source_role = role.removeprefix("prior_")
                source_period = prior if role.startswith("prior_") else period
                item = (
                    ledger.get((source_period.period_id, source_role))
                    if source_period
                    else None
                )
                if item is not None:
                    selected.append(item)
                if isinstance(item, HealthAvailableInputV1):
                    values[role] = item.value
                else:
                    missing.append(role)
            status: UnavailableStatus | None = None
            reasons: tuple[str, ...] = ()
            if bundle.applicability == "financial":
                status, reasons = (
                    "not_applicable",
                    ("HEALTH_FINANCIAL_INDUSTRY_NOT_APPLICABLE",),
                )
            elif period.start is None:
                status, reasons = "incomparable", ("HEALTH_ACTUAL_DURATION_UNRESOLVED",)
            elif period.frequency not in definition.frequencies:
                status, reasons = (
                    "unsupported",
                    ("HEALTH_SUPPLEMENT_FREQUENCY_UNSUPPORTED_V1",),
                )
            elif has_comparison and prior is None:
                status, reasons = (
                    "incomparable",
                    ("HEALTH_COMPARABLE_PRIOR_PERIOD_REQUIRED",),
                )
            elif missing:
                priorities: tuple[UnavailableStatus, ...] = (
                    "conflict",
                    "incomparable",
                    "source_failure",
                    "purpose_unconfirmed",
                    "unsupported",
                    "missing_input",
                )
                unavailable = [
                    item
                    for item in selected
                    if isinstance(item, HealthUnavailableInputV1)
                ]
                status = next(
                    (
                        candidate
                        for candidate in priorities
                        if any(item.status == candidate for item in unavailable)
                    ),
                    "missing_input",
                )
                reasons = tuple(
                    dict.fromkeys(item.reason_code for item in unavailable)
                ) or ("HEALTH_REQUIRED_INPUT_MISSING",)
            elif has_comparison and prior is not None:
                issues = tuple(
                    issue
                    for issue in bundle.comparison_issues
                    if issue.earlier_period_id == prior.period_id
                    and issue.later_period_id == period.period_id
                    and (
                        not issue.roles
                        or any(
                            role.removeprefix("prior_") in issue.roles
                            for role in definition.roles
                        )
                    )
                )
                if issues:
                    status = "incomparable"
                    reasons = tuple(
                        dict.fromkeys(
                            code for issue in issues for code in issue.reason_codes
                        )
                    )
            fiscal_operands = [
                item
                for item in selected
                if isinstance(item, HealthAvailableInputV1)
                and isinstance(item.evidence, HealthFiscalEvidenceV1)
            ]
            if status is None and fiscal_operands:
                bases = [
                    item.evidence.node.reporting_basis
                    for item in fiscal_operands
                    if isinstance(item.evidence, HealthFiscalEvidenceV1)
                ]
                if any(basis is None for basis in bases):
                    status, reasons = (
                        "incomparable",
                        ("HEALTH_FISCAL_ACCOUNTING_BASIS_UNAVAILABLE",),
                    )
                elif has_comparison:
                    current, previous = bases
                    assert current is not None and previous is not None
                    if (
                        not current.same_accounting_scope(previous)
                        or current.revision_basis_id != previous.revision_basis_id
                    ):
                        status, reasons = (
                            "incomparable",
                            ("HEALTH_FISCAL_COMPARISON_BASIS_MISMATCH",),
                        )
                else:
                    shared_bases = [
                        basis.model_dump(exclude={"cash_basis", "revision_basis_id"})
                        for basis in bases
                        if basis is not None
                    ]
                    if any(basis != shared_bases[0] for basis in shared_bases[1:]):
                        status, reasons = (
                            "incomparable",
                            ("HEALTH_FISCAL_OPERAND_SCOPE_MISMATCH",),
                        )
            value = None
            if status is None:
                with localcontext(
                    Context(
                        prec=bundle.policy.decimal_precision, rounding=ROUND_HALF_EVEN
                    )
                ):
                    value, reason = _value(metric_id, values)
                if reason is not None:
                    status = (
                        "invalid_denominator"
                        if "DENOMINATOR" in reason or "CAPITAL_NONPOSITIVE" in reason
                        else "invalid_input"
                    )
                    reasons = (reason,)
            input_ids = tuple(item.input_id for item in selected)
            if status is not None:
                metrics.append(
                    HealthUnavailableMetricV1(
                        metric_id=metric_id,
                        period_id=period.period_id,
                        comparison_period_id=comparison_id,
                        expression=definition.expression,
                        input_ids=input_ids,
                        status=status,
                        reason_codes=reasons,
                        required_inputs=tuple(missing) if missing else definition.roles,
                        quality=QualityStatus.UNSUPPORTED
                        if status in {"not_applicable", "unsupported"}
                        else QualityStatus.ABSTAIN,
                    )
                )
            else:
                assert value is not None
                quality = (
                    QualityStatus.VERIFIED
                    if all(
                        isinstance(item, HealthAvailableInputV1)
                        and item.quality is QualityStatus.VERIFIED
                        for item in selected
                    )
                    else QualityStatus.PROVISIONAL
                )
                metrics.append(
                    HealthAvailableMetricV1(
                        metric_id=metric_id,
                        period_id=period.period_id,
                        comparison_period_id=comparison_id,
                        expression=definition.expression,
                        input_ids=input_ids,
                        value=value,
                        unit=bundle.binding.scope.currency
                        if definition.representation == "currency_amount"
                        else "1",
                        representation=definition.representation,
                        quality=quality,
                    )
                )
    fields = dict(
        input_digest=sha256_digest(bundle),
        binding=bundle.binding,
        periods=bundle.periods,
        policy=bundle.policy,
        inputs=bundle.inputs,
        source_refs=bundle.source_refs,
        fiscal_evidence=bundle.fiscal_evidence,
        metrics=tuple(metrics),
        valuation_eligibility="not_evaluated",
    )
    return HealthMetricsV1.model_validate(
        {
            **fields,
            "result_id": sha256_digest(
                {"contract_version": "fundamental.health-metrics.v1", **fields}
            ),
        }
    )
