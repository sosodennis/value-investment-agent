from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fundamental_service.annual_history import resolve_annual_history
from fundamental_service.application.service import _approved_market_policy
from fundamental_service.calculator import calculate
from fundamental_service.contracts import (
    IdentityV1,
    PeriodType,
    QualityStatus,
    SourceRole,
    TraceV1,
    UncertaintyV1,
)
from fundamental_service.policies import PolicyRecordV1, initial_policy_records
from fundamental_service.serialization import sha256_digest
from market_policy_fixtures import synthetic_market_inputs
from fundamental_service.valuation_preparation import (
    ApprovedMarketPolicyInputsV1,
    ForwardReferenceProvenanceV1,
    ManualProvenanceV1,
    PreparationError,
    apply_manual_override,
    derive_historical_metrics,
    prepare_automatic_valuation,
)
from fundamental_service.uncertainty import run_uncertainty
from fundamental_service.valuation_requirements import (
    select_released_facts,
    valuation_requirements_profile,
)
from test_api import _canonical_fact
from test_postgres_metadata import _snapshot
from equity_award_fixtures import award_evidence

VALUATION_TIME = datetime(2026, 3, 1, tzinfo=UTC)
RELEASE_DIGEST = "d" * 64


def _fact(
    field: str,
    year: int,
    value: str,
    *,
    instant: bool = False,
    fact_id: str | None = None,
    available_at: datetime | None = None,
):
    period_start = None if instant else datetime(year, 1, 1).date()
    period_end = datetime(year, 12, 31).date()
    base = _canonical_fact(fact_id or f"{field}-{year}", field)
    share_fields = {
        "basic_weighted_average_shares",
        "diluted_weighted_average_shares",
        "common_shares_outstanding",
        "other_share_classes",
    }
    unit = "xbrli:shares" if field in share_fields else "iso4217:USD"
    return base.model_copy(
        update={
            "issuer_id": "0000000001",
            "concept": f"us-gaap:{field}",
            "value": Decimal(value),
            "unit": unit,
            "currency": None if field in share_fields else "USD",
            "period_start": period_start,
            "period_end": period_end,
            "instant": period_end if instant else None,
            "available_at": available_at or datetime(year + 1, 2, 1, tzinfo=UTC),
            "filed_at": available_at or datetime(year + 1, 2, 1, tzinfo=UTC),
            "as_of": datetime(year, 12, 31, tzinfo=UTC),
            "context": base.context.model_copy(
                update={
                    "concept_qname": f"us-gaap:{field}",
                    "period_type": PeriodType.INSTANT
                    if instant
                    else PeriodType.DURATION,
                    "start_date": period_start,
                    "end_date": None if instant else period_end,
                    "instant": period_end if instant else None,
                    "entity_scope": "0000000001",
                    "consolidation_scope": "consolidated",
                    "unit_qname": unit,
                    "measure": unit,
                }
            ),
        }
    )


def _facts() -> tuple:
    duration_fields = (
        "revenue",
        "cost_of_revenue",
        "operating_income",
        "income_before_tax",
        "income_tax_expense",
        "net_income",
        "depreciation_and_amortization",
        "capital_expenditure",
        "operating_lease_cost",
        "finance_lease_cost",
        "stock_based_compensation",
        "basic_weighted_average_shares",
        "diluted_weighted_average_shares",
    )
    instant_fields = (
        "operating_current_receivables",
        "inventory",
        "contract_assets",
        "operating_current_payables",
        "accrued_operating_liabilities",
        "deferred_revenue",
    )
    point_fields = (
        "cash_and_equivalents",
        "non_operating_assets",
        "current_interest_bearing_debt",
        "long_term_interest_bearing_debt",
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
        "current_finance_lease_liabilities",
        "long_term_finance_lease_liabilities",
        "preferred_claims",
        "noncontrolling_interests",
        "convertible_instruments",
        "common_shares_outstanding",
        "other_share_classes",
    )
    facts = []
    for year in range(2021, 2026):
        revenue = Decimal(100 + (year - 2021) * 10)
        values = {
            "revenue": revenue,
            "operating_income": revenue * Decimal("0.2"),
            "income_before_tax": revenue * Decimal("0.25"),
            "income_tax_expense": revenue * Decimal("0.05"),
            "capital_expenditure": Decimal("10"),
            "depreciation_and_amortization": Decimal("4"),
            "operating_current_receivables": Decimal(10 + year - 2021),
            "inventory": Decimal(5 + year - 2021),
            "contract_assets": Decimal(2 + year - 2021),
            "operating_current_payables": Decimal(8 + year - 2021),
            "accrued_operating_liabilities": Decimal(2 + year - 2021),
            "deferred_revenue": Decimal(1 + year - 2021),
        }
        for field in duration_fields:
            facts.append(_fact(field, year, str(values.get(field, Decimal("1")))))
        for field in instant_fields:
            facts.append(_fact(field, year, str(values[field]), instant=True))
    for field in point_fields:
        facts.append(
            _fact(field, 2025, "10" if "shares" not in field else "100", instant=True)
        )
    return tuple(facts)


def _market_policy() -> ApprovedMarketPolicyInputsV1:
    evidence = {
        field: TraceV1(description=f"approved {field}")
        for field in (
            "risk_free_rate",
            "beta",
            "equity_risk_premium",
            "pre_tax_cost_of_debt",
            "debt_weight",
            "equity_weight",
            "terminal_growth",
        )
    }
    return ApprovedMarketPolicyInputsV1(
        policy_version="market-policy-v1",
        risk_free_rate=Decimal("0.04"),
        beta=Decimal("1.1"),
        equity_risk_premium=Decimal("0.05"),
        pre_tax_cost_of_debt=Decimal("0.05"),
        debt_weight=Decimal("0.2"),
        equity_weight=Decimal("0.8"),
        terminal_growth=Decimal("0.02"),
        evidence=evidence,
    )


def _prepare(
    facts: tuple,
    *,
    market_policy=None,
    model_id: str = "fcff_dcf",
):
    snapshot = _snapshot(
        "valuation-preparation",
        identity=IdentityV1(
            issuer_id="0000000001",
            issuer_name="Example Co",
            domicile="US",
            reporting_basis="us-gaap",
            security_id="COMMON",
            share_class="common",
            currency="USD",
        ),
        valuation_timestamp=VALUATION_TIME,
    )
    dilution = award_evidence(snapshot)
    return prepare_automatic_valuation(
        (*facts, *dilution.facts),
        snapshot=snapshot,
        model_id=model_id,
        model_version=f"{model_id}-v2",
        policy_id="fcff_dcf-us-gaap-public-v3",
        policy_version="fcff_dcf-v2-quality-v2",
        data_release_manifest_digest=RELEASE_DIGEST,
        market_policy=market_policy,
        equity_dilution_evidence=dilution,
    )


def test_complete_history_prepares_provisional_input_with_lineage_and_digest() -> None:
    result = _prepare(_facts(), market_policy=_market_policy())

    assert result.status == "prepared"
    assert result.quality_status is QualityStatus.PROVISIONAL
    assert result.input is not None
    assert result.input.valuation_context.data_release_manifest_digest == RELEASE_DIGEST
    assert len(result.input.assumptions.forecast.revenue_growth) == 5
    growth_evidence = tuple(
        item
        for item in result.assumptions_evidence
        if item.path.startswith("assumptions.forecast.revenue_growth[")
    )
    assert len(growth_evidence) == 5
    assert all(item.fact_ids and item.formula for item in growth_evidence)
    assert any(
        item.metric_id == "reinvestment_rate"
        for item in result.historical_metrics.metrics
    )
    assert (
        result.preparation_digest
        == _prepare(_facts(), market_policy=_market_policy()).preparation_digest
    )


@pytest.mark.parametrize("model_id", ("fcff_dcf", "transition_fcff_dcf"))
@pytest.mark.parametrize(
    "diagnostic",
    (
        "cost_of_revenue",
        "net_income",
        "operating_lease_cost",
        "finance_lease_cost",
        "stock_based_compensation",
        "basic_weighted_average_shares",
        "diluted_weighted_average_shares",
    ),
)
def test_annual_diagnostics_are_retained_without_becoming_formula_prerequisites(
    model_id, diagnostic
):
    facts = _facts()
    if model_id == "transition_fcff_dcf":
        facts = (
            *facts,
            _fact("filed_operating_evidence", 2025, "1").model_copy(
                update={"value": "filed evidence"}
            ),
        )
    variants = (
        facts,
        tuple(f for f in facts if f.normalized_field != diagnostic),
        tuple(
            f.model_copy(update={"value": Decimal("1234567")})
            if f.normalized_field == diagnostic
            else f
            for f in facts
        ),
    )
    prepared = tuple(
        _prepare(f, market_policy=_market_policy(), model_id=model_id) for f in variants
    )
    assert all(p.status == "prepared" and p.input is not None for p in prepared)
    assert all(p.quality_status is QualityStatus.PROVISIONAL for p in prepared)
    numerical_assumptions = tuple(
        p.input.assumptions.model_dump(exclude={"trace"}) for p in prepared
    )
    assert (
        numerical_assumptions[0] == numerical_assumptions[1] == numerical_assumptions[2]
    )
    assert (
        prepared[0].historical_metrics.metrics == prepared[1].historical_metrics.metrics
    )
    assert (
        prepared[0].historical_metrics.metrics == prepared[2].historical_metrics.metrics
    )
    calculated = tuple(
        calculate(
            p.input.model_copy(
                update={"uncertainty": UncertaintyV1(mode="none")}
            ).with_digest(),
            allow_provisional=True,
        )
        for p in prepared
    )
    assert len({r.intrinsic_value for r in calculated}) == 1
    assert len({r.per_share_value for r in calculated}) == 1
    assert {f.fact_id for f in facts if f.normalized_field == diagnostic} <= set(
        prepared[0].input.historical_facts
    )
    assert not any(
        f.normalized_field == diagnostic
        and f.fact_id in prepared[1].input.historical_facts
        for f in facts
    )


@pytest.mark.parametrize("model_id", ("fcff_dcf", "transition_fcff_dcf"))
@pytest.mark.parametrize(
    "dependency",
    (
        "revenue",
        "operating_income",
        "income_before_tax",
        "income_tax_expense",
        "capital_expenditure",
        "depreciation_and_amortization",
        "convertible_instruments",
        "preferred_claims",
        "other_share_classes",
    ),
)
def test_missing_formula_dependencies_and_claims_still_abstain(model_id, dependency):
    facts = tuple(f for f in _facts() if f.normalized_field != dependency)
    if model_id == "transition_fcff_dcf":
        facts = (
            *facts,
            _fact("filed_operating_evidence", 2025, "1").model_copy(
                update={"value": "filed evidence"}
            ),
        )
    result = _prepare(facts, market_policy=_market_policy(), model_id=model_id)
    assert result.status == "abstained" and result.input is None
    assert any(dependency in reason for reason in result.missing_evidence)


@pytest.mark.parametrize("model_id", ("fcff_dcf", "transition_fcff_dcf"))
@pytest.mark.parametrize(
    "conflict,code",
    (
        ("period", "HISTORY_PERIOD_ALIGNMENT_CONFLICT"),
        ("mapping", "HISTORY_MAPPING_CONFLICT"),
        ("value", "HISTORY_FACT_CONFLICT"),
        ("amendment", "FACT_AMENDMENT_SCOPE_UNKNOWN"),
    ),
)
def test_history_conflicts_abstain_with_a_stable_reason(model_id, conflict, code):
    facts = _facts()
    conflicting = _fact("revenue", 2025, "999", fact_id="conflicting-revenue")
    if conflict == "period":
        conflicting = conflicting.model_copy(
            update={
                "period_start": date(2025, 1, 2),
                "context": conflicting.context.model_copy(
                    update={"start_date": date(2025, 1, 2)}
                ),
            }
        )
    elif conflict == "mapping":
        conflicting = conflicting.model_copy(
            update={
                "concept": "issuer:AlternateRevenue",
                "context": conflicting.context.model_copy(
                    update={"concept_qname": "issuer:AlternateRevenue"}
                ),
            }
        )
    elif conflict == "amendment":
        conflicting = conflicting.model_copy(
            update={"is_amendment": True, "amendment_scope": "unknown"}
        )
    if model_id == "transition_fcff_dcf":
        facts = (
            *facts,
            _fact("filed_operating_evidence", 2025, "1").model_copy(
                update={"value": "filed evidence"}
            ),
        )
    facts = (*facts, conflicting)

    result = _prepare(facts, market_policy=_market_policy(), model_id=model_id)
    repeated = _prepare(
        tuple(reversed(facts)), market_policy=_market_policy(), model_id=model_id
    )

    assert result.status == "abstained"
    assert result.quality_status is QualityStatus.ABSTAIN
    assert result.input is None
    assert result.issue_codes == (code,)
    assert result.historical_metrics.issue_codes == (code,)
    assert result.preparation_digest == repeated.preparation_digest
    assert result == repeated


@pytest.mark.parametrize("model_id", ("fcff_dcf", "transition_fcff_dcf"))
def test_operating_lease_balances_are_disclosed_without_an_equity_deduction(model_id):
    facts = _facts()
    if model_id == "transition_fcff_dcf":
        facts = (
            *facts,
            _fact("filed_operating_evidence", 2025, "1").model_copy(
                update={"value": "filed evidence"}
            ),
        )
    baseline = _prepare(facts, market_policy=_market_policy(), model_id=model_id)
    changed = _prepare(
        tuple(
            fact.model_copy(update={"value": fact.value + Decimal("500")})
            if fact.normalized_field
            in {
                "current_operating_lease_liabilities",
                "long_term_operating_lease_liabilities",
            }
            else fact
            for fact in facts
        ),
        market_policy=_market_policy(),
        model_id=model_id,
    )
    assert baseline.input is not None and changed.input is not None
    results = tuple(
        calculate(
            prepared.input.model_copy(
                update={"uncertainty": UncertaintyV1(mode="none")}
            ).with_digest(),
            allow_provisional=True,
        )
        for prepared in (baseline, changed)
    )
    assert results[0].intrinsic_value == results[1].intrinsic_value
    assert results[0].per_share_value == results[1].per_share_value
    assert changed.input.assumptions.capital_bridge.lease_liabilities == Decimal("20")
    assert changed.input.provenance.preparation_version == "fcff-forecast-composer-v5"
    lease_evidence = next(
        item
        for item in changed.assumptions_evidence
        if item.path == "assumptions.capital_bridge.lease_liabilities"
    )
    assert set(lease_evidence.fact_ids) == {
        "current_finance_lease_liabilities-2025",
        "long_term_finance_lease_liabilities-2025",
    }
    assert lease_evidence.formula == (
        "current_finance_lease_liabilities + long_term_finance_lease_liabilities"
    )
    assert {
        "current_operating_lease_liabilities-2025",
        "long_term_operating_lease_liabilities-2025",
    } <= set(changed.input.historical_facts)


@pytest.mark.parametrize(
    "field",
    (
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
        "current_finance_lease_liabilities",
        "long_term_finance_lease_liabilities",
    ),
)
def test_unknown_lease_principal_still_abstains(field):
    result = _prepare(
        tuple(fact for fact in _facts() if fact.normalized_field != field),
        market_policy=_market_policy(),
    )
    assert result.status == "abstained"
    assert result.input is None
    assert field in result.missing_evidence


def test_finance_lease_increase_reduces_equity_by_the_reported_amount():
    baseline = _prepare(_facts(), market_policy=_market_policy())
    changed = _prepare(
        tuple(
            fact.model_copy(update={"value": fact.value + Decimal("100")})
            if fact.normalized_field == "current_finance_lease_liabilities"
            else fact
            for fact in _facts()
        ),
        market_policy=_market_policy(),
    )
    results = tuple(
        calculate(
            prepared.input.model_copy(
                update={"uncertainty": UncertaintyV1(mode="none")}
            ).with_digest(),
            allow_provisional=True,
        )
        for prepared in (baseline, changed)
    )
    assert results[0].intrinsic_value - results[1].intrinsic_value == Decimal("100")


def test_prepared_input_runs_service_owned_monte_carlo_as_provisional():
    result = _prepare(_facts(), market_policy=_market_policy())

    assert result.input is not None
    assert result.input.uncertainty.mode == "monte_carlo"
    report = run_uncertainty(result.input, allow_provisional=True)
    repeat = run_uncertainty(result.input, allow_provisional=True)

    assert report.status is QualityStatus.PROVISIONAL
    assert report.requested_samples == 256
    assert report.valid_samples == 256
    assert report.invalid_samples == 0
    assert report.result_hash == repeat.result_hash
    assert report.quantile_contract == {"bear": "p05", "base": "p50", "bull": "p95"}
    assert set(("p05", "p50", "p95", "lower", "median", "upper")) <= set(
        report.quantiles
    )

    filing = _fact("filed_operating_evidence", 2025, "1").model_copy(
        update={"value": "filed evidence"}
    )
    transition = _prepare(
        (*_facts(), filing),
        market_policy=_market_policy(),
        model_id="transition_fcff_dcf",
    )
    assert transition.input is not None
    transition_report = run_uncertainty(transition.input, allow_provisional=True)
    assert transition_report.valid_samples == 256
    assert transition_report.quantile_contract["bear"] == "p05"


def test_synthetic_market_policy_prepares_without_caller_assumptions() -> None:
    payload = initial_policy_records()[0].model_dump(exclude={"policy_digest"})
    payload["market_inputs"] = synthetic_market_inputs()
    policy = PolicyRecordV1(**payload, policy_digest=sha256_digest(payload))
    market_policy = _approved_market_policy(
        policy,
        valuation_timestamp=VALUATION_TIME,
    )

    result = _prepare(_facts(), market_policy=market_policy)

    assert result.status == "prepared"
    assert result.input is not None
    risk_free = next(
        item
        for item in result.assumptions_evidence
        if item.path == "assumptions.wacc.risk_free_rate"
    )
    assert risk_free.source_refs == (
        synthetic_market_inputs().evidence[0].content_hash,
    )
    assert risk_free.as_of == datetime(2025, 1, 3, tzinfo=UTC)
    assert risk_free.method == "approved_policy"
    assert (
        next(
            item
            for item in result.assumptions_evidence
            if item.path == "assumptions.wacc.debt_weight"
        ).method
        == "approved_policy"
    )


@pytest.mark.parametrize("policy", initial_policy_records(), ids=lambda p: p.model_id)
def test_initial_policy_cannot_prepare_even_after_capture_date(policy) -> None:
    result = _prepare(
        _facts(),
        market_policy=_approved_market_policy(
            policy, valuation_timestamp=datetime(2027, 1, 1, tzinfo=UTC)
        ),
    )
    assert result.status == "requires_input"
    assert result.input is None
    assert "MARKET_POLICY_INPUTS_MISSING" in result.issue_codes


def test_missing_market_policy_requires_input_without_default_values() -> None:
    result = _prepare(_facts())

    assert result.status == "requires_input"
    assert result.input is None
    assert "MARKET_POLICY_INPUTS_MISSING" in result.issue_codes
    assert "approved_market_policy_inputs" in result.missing_evidence


def test_insufficient_contiguous_history_abstains() -> None:
    facts = tuple(
        fact
        for fact in _facts()
        if not (
            fact.normalized_field == "operating_income" and fact.period_end.year == 2024
        )
    )

    result = _prepare(facts, market_policy=_market_policy())

    assert result.status == "abstained"
    assert result.quality_status is QualityStatus.ABSTAIN
    assert "HISTORY_MINIMUM_PERIODS_UNAVAILABLE" in result.issue_codes


def test_point_in_time_conflict_abstains_instead_of_picking_a_winner() -> None:
    duplicate = _fact(
        "cash_and_equivalents",
        2025,
        "999",
        instant=True,
        fact_id="cash-conflict",
    )

    result = _prepare((*_facts(), duplicate), market_policy=_market_policy())

    assert result.status == "abstained"
    assert "CAPITAL_FACT_CONFLICT" in result.issue_codes


def test_overlapping_capital_roles_refuse_instead_of_counting_one_observation_twice() -> (
    None
):
    debt = next(
        fact
        for fact in _facts()
        if fact.normalized_field == "current_interest_bearing_debt"
    )
    lease_alias = debt.model_copy(
        update={
            "fact_id": "current-finance-lease-alias",
            "normalized_field": "current_finance_lease_liabilities",
        }
    )

    result = _prepare((*_facts(), lease_alias), market_policy=_market_policy())

    assert result.status == "abstained"
    assert result.input is None
    assert "CAPITAL_BRIDGE_ROLE_OVERLAP" in result.issue_codes
    evidence = result.capital_bridge_evidence
    assert evidence is not None
    assert evidence.status == "conflict"
    assert evidence.valuation_eligibility == "not_evaluated"
    for role in ("current_interest_bearing_debt", "current_finance_lease_liabilities"):
        row = next(item for item in evidence.roles if item.role == role)
        assert row.status == "conflict"
        assert row.value is None
        assert row.issue_codes == ("CAPITAL_BRIDGE_ROLE_OVERLAP",)


def test_diluted_share_inputs_refuse_when_common_share_period_differs_from_award_inventory() -> (
    None
):
    facts = tuple(
        fact
        for fact in _facts()
        if fact.normalized_field != "common_shares_outstanding"
    )
    prior_common_shares = _fact("common_shares_outstanding", 2024, "100", instant=True)

    result = _prepare((*facts, prior_common_shares), market_policy=_market_policy())

    assert result.status == "abstained"
    assert result.input is None
    assert "DILUTION_SHARE_PERIOD_MISMATCH" in result.issue_codes
    evidence = result.capital_bridge_evidence
    assert evidence is not None
    assert evidence.status == "refused"
    for role in ("common_shares_outstanding", "equity_award_inventory"):
        row = next(item for item in evidence.roles if item.role == role)
        assert row.status == "refused"
        assert row.issue_codes == ("DILUTION_SHARE_PERIOD_MISMATCH",)


def test_zero_scalar_share_claims_remain_unverified_without_issuer_wide_coverage():
    facts = tuple(
        fact.model_copy(update={"value": Decimal("0")})
        if fact.normalized_field in {"convertible_instruments", "other_share_classes"}
        else fact
        for fact in _facts()
    )

    result = _prepare(facts, market_policy=_market_policy())

    assert result.status == "prepared"
    assert result.input is not None
    evidence = result.capital_bridge_evidence
    assert evidence is not None
    assert evidence.supporting_status == "partial"
    assert "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING" in (
        evidence.supporting_issue_codes
    )
    assert "issuer_wide_share_claims_inventory" in (
        evidence.supporting_missing_evidence
    )
    row = next(
        item
        for item in evidence.roles
        if item.role == "issuer_wide_share_claims_inventory"
    )
    assert row.status == "missing"
    assert row.value is None


def test_capital_bridge_refuses_a_currency_amount_with_a_share_unit() -> None:
    facts = list(_facts())
    index = next(
        index
        for index, fact in enumerate(facts)
        if fact.normalized_field == "cash_and_equivalents"
    )
    facts[index] = facts[index].model_copy(
        update={
            "unit": "xbrli:shares",
            "currency": None,
            "context": facts[index].context.model_copy(
                update={"unit_qname": "xbrli:shares", "measure": "xbrli:shares"}
            ),
        }
    )

    result = _prepare(tuple(facts), market_policy=_market_policy())

    assert result.status == "abstained"
    assert "CAPITAL_FACT_UNIT_MISMATCH" in result.issue_codes
    evidence = result.capital_bridge_evidence
    assert evidence is not None and evidence.status == "refused"
    cash = next(row for row in evidence.roles if row.role == "cash_and_equivalents")
    assert cash.status == "refused"
    assert cash.value is None


def test_capital_bridge_refuses_negative_debt_instead_of_reversing_its_sign() -> None:
    facts = list(_facts())
    index = next(
        index
        for index, fact in enumerate(facts)
        if fact.normalized_field == "current_interest_bearing_debt"
    )
    facts[index] = facts[index].model_copy(update={"value": Decimal("-10")})

    result = _prepare(tuple(facts), market_policy=_market_policy())

    assert result.status == "abstained"
    assert "CAPITAL_FACT_SIGN_INVALID" in result.issue_codes
    evidence = result.capital_bridge_evidence
    assert evidence is not None and evidence.status == "refused"
    debt = next(
        row for row in evidence.roles if row.role == "current_interest_bearing_debt"
    )
    assert debt.status == "refused"
    assert debt.value is None


def test_capital_bridge_refuses_negative_preferred_claims_instead_of_adding_equity() -> (
    None
):
    facts = list(_facts())
    index = next(
        index
        for index, fact in enumerate(facts)
        if fact.normalized_field == "preferred_claims"
    )
    facts[index] = facts[index].model_copy(update={"value": Decimal("-10")})

    result = _prepare(tuple(facts), market_policy=_market_policy())

    assert result.status == "abstained"
    assert result.input is None
    assert "CAPITAL_FACT_SIGN_INVALID" in result.issue_codes
    evidence = result.capital_bridge_evidence
    assert evidence is not None and evidence.status == "refused"
    preferred = next(row for row in evidence.roles if row.role == "preferred_claims")
    assert preferred.status == "refused"
    assert preferred.value is None


def test_transition_filing_evidence_can_be_non_numeric_but_remains_release_bound() -> (
    None
):
    profile = valuation_requirements_profile("transition_fcff_dcf")
    filing = _fact("filed_operating_evidence", 2025, "1").model_copy(
        update={"value": "filed evidence"}
    )
    selection = select_released_facts(
        (*_facts(), filing),
        profile=profile,
        snapshot=_snapshot(
            "transition-evidence",
            identity=IdentityV1(
                issuer_id="0000000001",
                issuer_name="Example Co",
                domicile="US",
                reporting_basis="us-gaap",
                security_id="COMMON",
                share_class="common",
                currency="USD",
            ),
            valuation_timestamp=VALUATION_TIME,
        ),
        valuation_timestamp=VALUATION_TIME,
    )

    assert filing.fact_id not in selection.rejected_fact_ids
    assert filing in selection.facts


def test_transition_preparation_requires_valid_filed_evidence() -> None:
    filing = _fact("filed_operating_evidence", 2025, "1").model_copy(
        update={"value": "filed evidence"}
    )

    result = _prepare(
        (*_facts(), filing),
        market_policy=_market_policy(),
        model_id="transition_fcff_dcf",
    )

    assert result.status == "prepared"
    assert result.input is not None
    assert filing.fact_id in result.input.assumptions.trace.inputs
    assert (
        "pinned transition filing evidence"
        in result.input.assumptions.trace.description
    )


def test_transition_preparation_abstains_on_unbound_filing_evidence() -> None:
    filing = _fact("filed_operating_evidence", 2025, "1").model_copy(
        update={
            "value": "filed evidence",
            "source": _fact("filed_operating_evidence", 2025, "1").source.model_copy(
                update={"source_role": SourceRole.FACTS}
            ),
        }
    )

    result = _prepare(
        (*_facts(), filing),
        market_policy=_market_policy(),
        model_id="transition_fcff_dcf",
    )

    assert result.status == "abstained"
    assert result.quality_status is QualityStatus.ABSTAIN
    assert "TRANSITION_EVIDENCE_INVALID" in result.issue_codes


def test_manual_override_preserves_automatic_evidence_and_changes_digests() -> None:
    automatic = _prepare(_facts(), market_policy=_market_policy())
    path = "assumptions.forecast.operating_margin[0]"
    provenance = ManualProvenanceV1(
        author="reviewer-1",
        modified_at=datetime(2026, 3, 2, tzinfo=UTC),
        reason="approved normalization adjustment",
        automatic_preparation_digest=automatic.preparation_digest,
    )

    overridden = apply_manual_override(
        automatic,
        path=path,
        value=Decimal("0.24"),
        provenance=provenance,
    )

    assert overridden.input is not None
    assert overridden.input.assumptions.forecast.operating_margin[0] == Decimal("0.24")
    assert overridden.input.input_digest != automatic.input.input_digest
    assert overridden.input.uncertainty.seed != automatic.input.uncertainty.seed
    assert overridden.preparation_digest != automatic.preparation_digest
    assert any(
        item.path == path and item.method == "derived"
        for item in overridden.assumptions_evidence
    )
    manual = tuple(
        item for item in overridden.assumptions_evidence if item.method == "manual"
    )
    assert len(manual) == 1
    assert manual[0].manual_provenance == provenance
    assert "MANUAL_OVERRIDE_APPLIED" in overridden.issue_codes


def test_manual_override_retains_selected_forward_reference_provenance() -> None:
    automatic = _prepare(_facts(), market_policy=_market_policy())
    path = "assumptions.forecast.operating_margin[0]"
    provenance = ManualProvenanceV1(
        author="reviewer-1",
        modified_at=datetime(2026, 3, 2, tzinfo=UTC),
        reason="applied issuer guidance after review",
        automatic_preparation_digest=automatic.preparation_digest,
        forward_reference=ForwardReferenceProvenanceV1(
            claim_id="claim-1",
            source_url="https://issuer.example/guidance",
            source_content_hash="a" * 64,
            citation="Management expects operating margin to improve in fiscal 2027.",
            license_reference="issuer-terms-v1",
        ),
    )

    overridden = apply_manual_override(
        automatic,
        path=path,
        value=Decimal("0.24"),
        provenance=provenance,
    )

    manual = tuple(
        item for item in overridden.assumptions_evidence if item.method == "manual"
    )
    assert len(manual) == 1
    assert manual[0].manual_provenance is not None
    assert manual[0].manual_provenance.forward_reference == provenance.forward_reference
    assert manual[0].source_refs == ("a" * 64,)


def test_manual_override_rejects_wrong_automatic_digest_or_unsupported_path() -> None:
    automatic = _prepare(_facts(), market_policy=_market_policy())
    provenance = ManualProvenanceV1(
        author="reviewer-1",
        modified_at=datetime(2026, 3, 2, tzinfo=UTC),
        reason="approved adjustment",
        automatic_preparation_digest="f" * 64,
    )

    with pytest.raises(PreparationError, match="different automatic preparation"):
        apply_manual_override(
            automatic,
            path="assumptions.terminal_growth",
            value=Decimal("0.02"),
            provenance=provenance,
        )

    valid_provenance = provenance.model_copy(
        update={"automatic_preparation_digest": automatic.preparation_digest}
    )
    with pytest.raises(PreparationError, match="no unique automatic evidence"):
        apply_manual_override(
            automatic,
            path="assumptions.trace.description",
            value=Decimal("1"),
            provenance=valid_provenance,
        )


@pytest.mark.parametrize(
    "field", ["inventory", "capital_expenditure", "depreciation_and_amortization"]
)
def test_non_numeric_reinvestment_facts_abstain_with_reason(field: str) -> None:
    snapshot = _snapshot(
        "valuation-preparation",
        identity=IdentityV1(
            issuer_id="0000000001",
            issuer_name="Example Co",
            domicile="US",
            reporting_basis="us-gaap",
            security_id="COMMON",
            share_class="common",
            currency="USD",
        ),
        valuation_timestamp=VALUATION_TIME,
    )
    history = resolve_annual_history(
        _facts(),
        snapshot=snapshot,
        valuation_timestamp=VALUATION_TIME,
        profile=valuation_requirements_profile("fcff_dcf"),
    )
    last = history.periods[-1]
    changed = replace(
        last,
        duration_facts=tuple(
            fact.model_copy(update={"value": "unavailable"})
            if fact.normalized_field == field
            else fact
            for fact in last.duration_facts
        ),
        instant_facts=tuple(
            fact.model_copy(update={"value": "unavailable"})
            if fact.normalized_field == field
            else fact
            for fact in last.instant_facts
        ),
    )
    result = derive_historical_metrics(
        replace(history, periods=(*history.periods[:-1], changed))
    )
    assert result.quality_status is QualityStatus.ABSTAIN
    assert "METRIC_NON_NUMERIC_VALUE" in result.issue_codes
    assert not any(
        metric.metric_id == "realized_fcff" and metric.fiscal_year == last.fiscal_year
        for metric in result.metrics
    )


def test_missing_prior_working_capital_retains_reason_without_partial_fcff() -> None:
    snapshot = _snapshot(
        "valuation-preparation",
        identity=IdentityV1(
            issuer_id="0000000001",
            issuer_name="Example Co",
            domicile="US",
            reporting_basis="us-gaap",
            security_id="COMMON",
            share_class="common",
            currency="USD",
        ),
        valuation_timestamp=VALUATION_TIME,
    )
    history = resolve_annual_history(
        _facts(),
        snapshot=snapshot,
        valuation_timestamp=VALUATION_TIME,
        profile=valuation_requirements_profile("fcff_dcf"),
    )
    prior = replace(
        history.periods[-2],
        instant_facts=tuple(
            fact
            for fact in history.periods[-2].instant_facts
            if fact.normalized_field != "inventory"
        ),
    )
    result = derive_historical_metrics(
        replace(history, periods=(*history.periods[:-2], prior, history.periods[-1]))
    )
    assert "METRIC_REQUIRED_FIELDS_MISSING" in result.issue_codes
    assert (
        f"{history.periods[-1].fiscal_year}:prior_inventory" in result.missing_evidence
    )
    assert not any(
        metric.metric_id == "realized_fcff"
        and metric.fiscal_year == history.periods[-1].fiscal_year
        for metric in result.metrics
    )


def test_candidate_diagnostics_cannot_change_prepared_valuation_identity():
    from fundamental_service.companyfacts_observations import (
        refused_companyfacts_role_evidence,
    )
    from fundamental_service.valuation_preparation import (
        bind_companyfacts_role_evidence,
    )

    result = _prepare(_facts(), market_policy=_market_policy())
    evidence = refused_companyfacts_role_evidence(
        identity=result.input.identity,
        snapshot=_snapshot(
            "candidate-diagnostics",
            identity=result.input.identity,
            valuation_timestamp=VALUATION_TIME,
        ),
        data_release_manifest_digest=RELEASE_DIGEST,
        model_id="fcff_dcf",
        issue_code="COMPANYFACTS_FILING_WITNESS_UNAVAILABLE",
    )
    with pytest.raises(ValueError, match="candidate diagnostics require"):
        bind_companyfacts_role_evidence(result, evidence)
