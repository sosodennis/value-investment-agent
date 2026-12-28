from datetime import UTC, datetime
from decimal import Decimal, localcontext

import pytest
from test_valuation_preparation import _facts, _market_policy, _prepare
from fundamental_service.calculator import calculate
from fundamental_service.contracts import QualityStatus, UncertaintyV1
from fundamental_service.equity_bridge import (
    CapitalBridgeEvidenceV1,
    bridge_status_for_roles,
)
from fundamental_service.policies import initial_model_specs
from fundamental_service.serialization import sha256_digest
from fundamental_service.valuation_preparation import (
    assess_prepared_valuation,
    rebind_capital_bridge_evidence,
)
from fundamental_service.verification import compare_artifact, independent_calculate


def test_profile_role_evidence_binds_to_input_without_claiming_eligibility():
    preparation = _prepare(_facts(), market_policy=_market_policy())

    evidence = preparation.capital_bridge_evidence
    assert evidence is not None
    assert evidence.status == "complete"
    assert evidence.supporting_status == "partial"
    share_claims = next(
        row
        for row in evidence.roles
        if row.role == "issuer_wide_share_claims_inventory"
    )
    assert share_claims.status == "missing"
    assert evidence.valuation_eligibility == "not_evaluated"
    assert evidence.input_digest == preparation.input.input_digest
    assert evidence.profile_id == "fcff-valuation-requirements-v4"
    assert evidence.snapshot_id == preparation.input.valuation_context.data_snapshot_id
    assert (
        evidence.data_release_manifest_digest
        == preparation.input.valuation_context.data_release_manifest_digest
    )
    assert (
        f"equity-bridge.v1:{evidence.evidence_digest}"
        in preparation.input.assumptions.trace.source_refs
    )
    assert set(evidence.required_roles) == {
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
        "common_shares_outstanding",
    }
    assert set(evidence.supporting_roles) == {
        "convertible_instruments",
        "other_share_classes",
        "equity_award_quantity",
        "equity_award_unrecognized_compensation",
        "equity_award_exercise_price",
        "equity_award_inventory",
        "issuer_wide_share_claims_inventory",
        "valuation_date_common_share_quote",
    }
    assert {row.role for row in evidence.roles} == (
        set(evidence.required_roles) | set(evidence.supporting_roles)
    )
    assert {
        row.role
        for row in evidence.roles
        if row.status not in {"present", "not_applicable"}
    } == {"issuer_wide_share_claims_inventory"}

    cash = next(row for row in evidence.roles if row.role == "cash_and_equivalents")
    witness = cash.fact_candidates[0]
    source = next(
        fact for fact in _facts() if fact.normalized_field == "cash_and_equivalents"
    )
    assert witness.fact_id == source.fact_id
    assert witness.accession_number == source.accession_number
    assert witness.content_hash == source.source.content_hash
    assert witness.period_type == "instant"
    assert witness.unit == source.unit
    assert witness.currency == "USD"
    assert witness.available_at <= evidence.valuation_timestamp

    operating_lease = next(
        row
        for row in evidence.roles
        if row.role == "current_operating_lease_liabilities"
    )
    assert operating_lease.movement == "memo"
    assert operating_lease.assumption.transform_id == "lease-treatment-v1"


def test_formal_eligibility_rejects_provisional_history_and_binds_the_assessment():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": preparation.input.valuation_context.coverage_profile}
    )
    assessed = assess_prepared_valuation(preparation, model=model, facts=_facts())
    bridge = assessed.capital_bridge_evidence
    assert bridge.valuation_eligibility == "not_eligible"
    assert bridge.eligibility_report.issue_codes == ("INSUFFICIENT_QUALITY",)
    assert bridge.calculation_readiness == "provisional"
    assert "issuer_wide_share_claims_inventory" in bridge.supporting_missing_evidence
    assert bridge.calculation_limitations == (
        "HISTORY_THRESHOLD_UNVALIDATED",
        "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
    )
    assert bridge.model_spec_digest == sha256_digest(model)
    assert assessed.quality_status is QualityStatus.PROVISIONAL
    assert "HISTORY_THRESHOLD_UNVALIDATED" in assessed.issue_codes
    assert bridge.input_digest == assessed.input.input_digest
    assert assessed.input.input_digest != preparation.input.input_digest
    assert bridge.is_bound_to_input(
        assessed.input.input_digest, assessed.input.assumptions.trace.source_refs
    )
    assert (
        f"equity-bridge.v1:{preparation.capital_bridge_evidence.evidence_digest}"
        not in assessed.input.assumptions.trace.source_refs
    )


def test_assessed_bridge_cannot_drop_the_issuer_wide_share_claims_role():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": preparation.input.valuation_context.coverage_profile}
    )
    assessed = assess_prepared_valuation(preparation, model=model, facts=_facts())
    bridge = assessed.capital_bridge_evidence
    payload = bridge.model_dump(mode="python", exclude={"evidence_digest"})
    payload["roles"] = tuple(
        row for row in bridge.roles if row.role != "issuer_wide_share_claims_inventory"
    )
    payload["supporting_roles"] = tuple(
        role
        for role in bridge.supporting_roles
        if role != "issuer_wide_share_claims_inventory"
    )
    payload["supporting_status"] = bridge_status_for_roles(
        payload["supporting_roles"], payload["roles"]
    )
    payload["eligibility_report"] = bridge.eligibility_report

    with pytest.raises(ValueError, match="evaluated capital evidence requires"):
        CapitalBridgeEvidenceV1.create(**payload)


def test_assessment_binds_automatic_role_profile_to_installed_model_profile():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    model = initial_model_specs()[0]
    assert preparation.input.valuation_context.coverage_profile == (
        "fcff-valuation-requirements-v4"
    )
    assert model.profile_id == "us-gaap-public-v1"

    assessed = assess_prepared_valuation(preparation, model=model, facts=_facts())
    bridge = assessed.capital_bridge_evidence

    assert assessed.input.valuation_context.coverage_profile == model.profile_id
    assert assessed.input.input_digest != preparation.input.input_digest
    assert bridge.eligibility_report.issue_codes == ("INSUFFICIENT_QUALITY",)
    assert bridge.calculation_readiness == "provisional"
    assert "issuer_wide_share_claims_inventory" in bridge.supporting_missing_evidence
    assert bridge.calculation_limitations == (
        "HISTORY_THRESHOLD_UNVALIDATED",
        "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
    )
    assert bridge.input_digest == assessed.input.input_digest


def test_assessment_does_not_normalize_an_unrecognized_input_profile():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    input_value = preparation.input.model_copy(
        update={
            "valuation_context": preparation.input.valuation_context.model_copy(
                update={"coverage_profile": "unrecognized-profile"}
            ),
            "input_digest": None,
        }
    ).with_digest()
    preparation = preparation.model_copy(
        update={
            "input": input_value,
            "capital_bridge_evidence": rebind_capital_bridge_evidence(
                preparation.capital_bridge_evidence, input_value
            ),
        }
    )

    assessed = assess_prepared_valuation(
        preparation, model=initial_model_specs()[0], facts=_facts()
    )

    assert (
        "UNSUPPORTED_PROFILE"
        in assessed.capital_bridge_evidence.eligibility_report.issue_codes
    )
    assert assessed.capital_bridge_evidence.calculation_readiness == "refused"


def test_formal_eligibility_preserves_an_unreleased_model_refusal():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    assessed = assess_prepared_valuation(
        preparation,
        model=initial_model_specs()[0],
        facts=_facts(),
        release_issue_codes=("MODEL_RELEASE_EVIDENCE_MISSING",),
    )
    report = assessed.capital_bridge_evidence.eligibility_report
    assert report.status is QualityStatus.UNSUPPORTED
    assert report.issue_codes == ("MODEL_RELEASE_EVIDENCE_MISSING",)
    assert assessed.capital_bridge_evidence.valuation_eligibility == "not_eligible"


def test_missing_inputs_cannot_receive_a_model_eligibility_assessment():
    preparation = _prepare((), market_policy=_market_policy())
    assert (
        assess_prepared_valuation(preparation, model=initial_model_specs()[0], facts=())
        is preparation
    )
    assert preparation.capital_bridge_evidence.eligibility_report is None


def test_a_permissive_model_cannot_promote_provisional_input_to_eligible():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={
            "profile_id": preparation.input.valuation_context.coverage_profile,
            "minimum_quality": (QualityStatus.PROVISIONAL,),
        }
    )
    assessed = assess_prepared_valuation(preparation, model=model, facts=_facts())
    bridge = assessed.capital_bridge_evidence
    assert bridge.valuation_eligibility == "not_eligible"
    assert bridge.eligibility_report.issue_codes == ("QUALITY_NOT_VERIFIED",)
    assert assessed.quality_status is QualityStatus.PROVISIONAL
    assert assessed.input.quality.status is QualityStatus.PROVISIONAL
    assert bridge.calculation_readiness == "refused"
    assert "QUALITY_NOT_VERIFIED" in bridge.calculation_limitations
    assert bridge.model_spec_digest == sha256_digest(model)
    assert bridge.input_digest == assessed.input.input_digest


def test_zero_scalar_claims_do_not_replace_issuer_wide_coverage():
    facts = tuple(
        fact.model_copy(update={"value": Decimal("0")})
        if fact.normalized_field in {"convertible_instruments", "other_share_classes"}
        else fact
        for fact in _facts()
    )
    preparation = _prepare(facts, market_policy=_market_policy())
    value = preparation.input.model_copy(
        update={
            "quality": preparation.input.quality.model_copy(
                update={"status": QualityStatus.VERIFIED, "issue_codes": ()}
            ),
            "input_digest": None,
        }
    ).with_digest()
    preparation = preparation.model_copy(
        update={
            "input": value,
            "quality_status": QualityStatus.VERIFIED,
            "issue_codes": (),
        }
    )
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": value.valuation_context.coverage_profile}
    )
    assessed = assess_prepared_valuation(preparation, model=model, facts=facts)
    bridge = assessed.capital_bridge_evidence
    assert bridge.valuation_eligibility == "not_eligible"
    assert bridge.calculation_readiness == "refused"
    assert bridge.eligibility_report.issue_codes == ("CAPITAL_BRIDGE_INCOMPLETE",)
    assert "issuer_wide_share_claims_inventory" in bridge.supporting_missing_evidence
    assert bridge.eligibility_report.selected_model is None
    assert bridge.input_digest == assessed.input.input_digest
    assert bridge.is_bound_to_input(
        assessed.input.input_digest, assessed.input.assumptions.trace.source_refs
    )


def test_provisional_quality_with_unapproved_limitations_is_not_calculable():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    value = preparation.input.model_copy(
        update={
            "quality": preparation.input.quality.model_copy(
                update={
                    "issue_codes": ("HISTORY_THRESHOLD_UNVALIDATED", "OTHER_WARNING")
                }
            ),
            "input_digest": None,
        }
    ).with_digest()
    altered = preparation.model_copy(
        update={
            "input": value,
            "quality_status": QualityStatus.PROVISIONAL,
            "issue_codes": value.quality.issue_codes,
            "preparation_digest": "0" * 64,
        }
    )
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": value.valuation_context.coverage_profile}
    )

    assessed = assess_prepared_valuation(altered, model=model, facts=_facts())

    bridge = assessed.capital_bridge_evidence
    assert bridge.valuation_eligibility == "not_eligible"
    assert bridge.calculation_readiness == "refused"
    assert bridge.calculation_limitations == ("INSUFFICIENT_QUALITY",)


def test_three_of_five_history_keeps_the_share_claims_limit_visible():
    facts = tuple(fact for fact in _facts() if fact.period_end.year >= 2023)
    preparation = _prepare(facts, market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": preparation.input.valuation_context.coverage_profile}
    )

    assessed = assess_prepared_valuation(preparation, model=model, facts=facts)

    bridge = assessed.capital_bridge_evidence
    assert bridge.valuation_eligibility == "not_eligible"
    assert bridge.calculation_readiness == "provisional"
    assert "issuer_wide_share_claims_inventory" in bridge.supporting_missing_evidence
    assert bridge.calculation_limitations == (
        "HISTORY_THRESHOLD_UNVALIDATED",
        "HISTORY_WINDOW_PARTIALLY_UNAVAILABLE",
        "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
    )


def test_refused_readiness_preserves_partial_supporting_roles():
    facts = _facts()
    preparation = _prepare(facts, market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": preparation.input.valuation_context.coverage_profile}
    )
    assessed = assess_prepared_valuation(preparation, model=model, facts=facts)
    bridge = assessed.capital_bridge_evidence
    roles = tuple(
        role.model_copy(update={"status": "missing", "value": None})
        if role.role == "convertible_instruments"
        else role
        for role in bridge.roles
    )
    draft = bridge.model_copy(
        update=dict(
            roles=roles,
            supporting_status=bridge_status_for_roles(bridge.supporting_roles, roles),
            supporting_missing_evidence=("convertible_instruments",),
            supporting_issue_codes=("CAPITAL_FACT_MISSING",),
            calculation_readiness="refused",
            calculation_limitations=("CAPITAL_BRIDGE_INCOMPLETE",),
            input_digest=None,
            evidence_digest="0" * 64,
        )
    )

    refused = CapitalBridgeEvidenceV1.model_validate(
        {
            **draft.model_dump(mode="python"),
            "evidence_digest": CapitalBridgeEvidenceV1.digest_for(draft),
        }
    )

    assert refused.status == "complete"
    assert refused.supporting_status == "partial"
    assert refused.calculation_readiness == "refused"
    assert "convertible_instruments" in refused.supporting_missing_evidence


def test_base_revenue_calculation_node_links_its_exact_source_assumption():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    assert preparation.input is not None
    evidence = next(
        item
        for item in preparation.assumptions_evidence
        if item.path == "assumptions.forecast.base_revenue"
    )
    assert evidence.value == preparation.input.assumptions.forecast.base_revenue
    assert evidence.fact_ids == ("revenue-2025",)
    assert evidence.source_refs

    request = preparation.input.model_copy(
        update={"uncertainty": UncertaintyV1(mode="none"), "input_digest": None}
    ).with_digest()
    artifact = calculate(request, allow_provisional=True)
    base_revenue = next(
        node for node in artifact.nodes if node.node_id == "base_revenue"
    )
    assert base_revenue.inputs == ("assumptions.forecast.base_revenue",)


def test_missing_capital_role_stays_missing_and_withholds_prepared_input():
    facts = tuple(
        fact for fact in _facts() if fact.normalized_field != "non_operating_assets"
    )
    preparation = _prepare(facts, market_policy=_market_policy())

    assert preparation.status == "abstained"
    assert preparation.input is None
    evidence = preparation.capital_bridge_evidence
    assert evidence is not None
    assert evidence.valuation_eligibility == "not_evaluated"
    assert evidence.status == "partial"
    row = next(role for role in evidence.roles if role.role == "non_operating_assets")
    assert row.status == "missing"
    assert row.value is None
    assert "non_operating_assets" in evidence.missing_evidence


def test_missing_long_tail_role_does_not_expand_the_bridge_required_role_set():
    facts = tuple(
        fact for fact in _facts() if fact.normalized_field != "other_share_classes"
    )
    preparation = _prepare(facts, market_policy=_market_policy())

    evidence = preparation.capital_bridge_evidence
    assert evidence is not None
    assert "other_share_classes" in evidence.supporting_roles
    assert "other_share_classes" in evidence.supporting_missing_evidence
    assert evidence.status == "complete"
    assert evidence.supporting_status in {"partial", "missing"}
    assert evidence.valuation_eligibility == "not_evaluated"


def test_conflicting_capital_candidates_are_retained_with_stable_digest():
    facts = _facts()
    source = next(
        fact for fact in facts if fact.normalized_field == "non_operating_assets"
    )
    conflict = source.model_copy(
        update={"fact_id": "conflicting-non-operating-assets", "value": Decimal("999")}
    )
    expected = _prepare((*facts, conflict), market_policy=_market_policy())
    reversed_input = _prepare((*facts, conflict)[::-1], market_policy=_market_policy())

    assert expected.status == "abstained"
    assert expected.capital_bridge_evidence.status == "conflict"
    assert (
        expected.capital_bridge_evidence.evidence_digest
        == reversed_input.capital_bridge_evidence.evidence_digest
    )
    row = next(
        role
        for role in expected.capital_bridge_evidence.roles
        if role.role == "non_operating_assets"
    )
    assert row.status == "conflict"
    assert row.value is None
    assert {item.candidate_status for item in row.fact_candidates} == {"conflicting"}
    assert {item.fact_id for item in row.fact_candidates} == {
        source.fact_id,
        conflict.fact_id,
    }


def test_future_or_wrong_security_capital_candidate_is_refused_with_identity():
    facts = list(_facts())
    source = next(
        fact for fact in facts if fact.normalized_field == "non_operating_assets"
    )
    facts.remove(source)
    wrong = source.model_copy(
        update={"fact_id": "wrong-security-asset", "security_id": "OTHER-CLASS"}
    )
    facts.append(wrong)
    preparation = _prepare(tuple(facts), market_policy=_market_policy())

    evidence = preparation.capital_bridge_evidence
    row = next(role for role in evidence.roles if role.role == "non_operating_assets")
    assert row.status == "refused"
    assert row.value is None
    assert row.fact_candidates[0].security_id == "OTHER-CLASS"
    assert row.fact_candidates[0].rejection_reason == "FACT_SECURITY_MISMATCH"

    future = source.model_copy(
        update={
            "fact_id": "future-asset",
            "available_at": datetime(2030, 1, 1, tzinfo=UTC),
            "filed_at": datetime(2030, 1, 1, tzinfo=UTC),
        }
    )
    facts[-1] = future
    future_preparation = _prepare(tuple(facts), market_policy=_market_policy())
    future_row = next(
        role
        for role in future_preparation.capital_bridge_evidence.roles
        if role.role == "non_operating_assets"
    )
    assert future_row.status == "refused"
    assert future_row.value is None
    assert (
        future_row.fact_candidates[0].rejection_reason
        == "FACT_AFTER_AVAILABILITY_CUTOFF"
    )


def _assert_decimal_bridge_oracle(request):
    request = request.model_copy(
        update={"uncertainty": UncertaintyV1(mode="none"), "input_digest": None}
    ).with_digest()
    independent = independent_calculate(request, scope="conditional-arithmetic-v1")
    artifact = calculate(request, allow_provisional=True)
    assert compare_artifact(independent, artifact) == ()

    nodes = {node.node_id: node for node in artifact.nodes}
    enterprise_value = nodes["enterprise_value"].value
    bridge = request.assumptions.capital_bridge
    assert enterprise_value is not None
    assert bridge is not None
    with localcontext() as context:
        context.prec = 50
        expected_equity = (
            enterprise_value
            + bridge.cash
            + bridge.non_operating_assets
            - bridge.debt
            - bridge.preferred_stock
            - bridge.lease_liabilities
            - bridge.non_controlling_interest
        )
        expected_per_share = expected_equity / bridge.diluted_shares
    assert artifact.intrinsic_value == nodes["equity_value"].value == expected_equity
    assert (
        artifact.per_share_value == nodes["per_share_value"].value == expected_per_share
    )
    assert nodes["diluted_shares"].value == bridge.diluted_shares
    assert nodes["equity_value"].unit == "currency"
    assert nodes["diluted_shares"].unit == "shares"
    assert nodes["per_share_value"].unit == "currency/share"
    return artifact


def test_decimal_oracle_reconciles_positive_enterprise_to_equity_and_per_share():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    assert preparation.input is not None

    artifact = _assert_decimal_bridge_oracle(preparation.input)

    assert artifact.intrinsic_value > 0
    assert artifact.per_share_value > 0


def test_decimal_oracle_reconciles_negative_equity_and_per_share_without_sign_flip():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    assert preparation.input is not None
    bridge = preparation.input.assumptions.capital_bridge
    assert bridge is not None
    negative_equity_bridge = bridge.model_copy(
        update={
            "cash": Decimal("10"),
            "non_operating_assets": Decimal("0"),
            "debt": Decimal("1000000"),
            "preferred_stock": Decimal("0"),
            "lease_liabilities": Decimal("0"),
            "non_controlling_interest": Decimal("0"),
            "diluted_shares": Decimal("100"),
        }
    )
    request = preparation.input.model_copy(
        update={
            "assumptions": preparation.input.assumptions.model_copy(
                update={"capital_bridge": negative_equity_bridge}
            ),
            "input_digest": None,
        }
    ).with_digest()

    artifact = _assert_decimal_bridge_oracle(request)

    assert artifact.intrinsic_value < 0
    assert artifact.per_share_value < 0
