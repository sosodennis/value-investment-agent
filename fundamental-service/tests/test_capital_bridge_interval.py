from datetime import timedelta
from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError

from fundamental_service.calculator import calculate
from fundamental_service.capital_bridge_interval import (
    CapitalBridgeAssetSourceRefV1,
    CapitalBridgeAssetValueBoundV1,
    CapitalBridgeIntervalCalculationV1,
    CapitalBridgeIntervalError,
    calculate_capital_bridge_interval,
)
from fundamental_service.equity_bridge import (
    BridgeAssumptionV1,
    CapitalBridgeEvidenceV1,
)
from fundamental_service.contracts import UncertaintyV1
from test_valuation_preparation import (
    RELEASE_DIGEST,
    VALUATION_TIME,
    _facts,
    _market_policy,
    _prepare,
)
from fundamental_service.valuation_preparation import (
    _bind_prepared_bridge,
    rebind_capital_bridge_evidence,
)
from fundamental_service.verification import compare_artifact, independent_calculate


def _deterministic_pair(preparation):
    assert preparation.input is not None
    assert preparation.capital_bridge_evidence is not None
    evidence = preparation.capital_bridge_evidence
    rows = tuple(
        row.model_copy(
            update={
                "status": "not_applicable",
                "issue_codes": (),
                "assumption": BridgeAssumptionV1(
                    assumption_path="fixture.issuer-wide-share-claims-absence",
                    method="approved_policy",
                    transform_id="synthetic-share-claims-coverage-v1",
                    expression=(
                        "synthetic interval fixture supplies an explicit complete "
                        "issuer-wide share-claims absence witness"
                    ),
                    policy_version="synthetic-test-only-v1",
                    as_of=preparation.input.valuation_context.valuation_timestamp,
                ),
            }
        )
        if row.role == "issuer_wide_share_claims_inventory"
        else row
        for row in evidence.roles
    )
    evidence = CapitalBridgeEvidenceV1.create(
        **evidence.model_dump(exclude={"evidence_digest", "input_digest"})
        | {
            "roles": rows,
            "supporting_status": "complete",
            "supporting_issue_codes": (),
            "supporting_missing_evidence": (),
        }
    )
    preparation = _bind_prepared_bridge(preparation, evidence)
    request = preparation.input.model_copy(
        update={
            "uncertainty": UncertaintyV1(mode="none"),
            "input_digest": None,
        }
    ).with_digest()
    evidence = rebind_capital_bridge_evidence(
        preparation.capital_bridge_evidence, request
    )
    assert evidence is not None
    return request, evidence


def _synthetic_unadmitted_economic_bound(request, evidence):
    asset_role = next(
        role for role in evidence.roles if role.role == "non_operating_assets"
    )
    source_refs = tuple(
        CapitalBridgeAssetSourceRefV1(
            artifact_id=fact.source_id,
            content_hash=fact.content_hash,
        )
        for fact in asset_role.fact_candidates
    )
    return CapitalBridgeAssetValueBoundV1.create(
        issuer_id=request.identity.issuer_id,
        security_id=request.identity.security_id,
        currency=request.identity.currency,
        model_id=request.model_id,
        model_version=request.model_version,
        valuation_timestamp=request.valuation_context.valuation_timestamp,
        snapshot_id=request.valuation_context.data_snapshot_id,
        snapshot_manifest_digest=evidence.snapshot_manifest_digest,
        data_release_manifest_digest=RELEASE_DIGEST,
        lower_bound=Decimal("0"),
        upper_bound=Decimal("1741353"),
        basis="economic_value",
        policy_id="fcff-q3-asset-range-v1",
        policy_digest="e" * 64,
        equity_tolerance=Decimal("1"),
        per_share_tolerance=Decimal("1"),
        source_refs=source_refs,
        decision_artifact_id="synthetic-unadmitted-economic-bound-fixture-v1",
    )


def _rebound_bridge(evidence, *, missing_role):
    rows = tuple(
        row.model_copy(
            update={"status": "missing", "value": None, "fact_candidates": ()}
        )
        if row.role == missing_role
        else row
        for row in evidence.roles
    )
    return CapitalBridgeEvidenceV1.create(
        **evidence.model_dump(exclude={"evidence_digest"})
        | {
            "status": "partial",
            "roles": rows,
            "issue_codes": ("CAPITAL_FACT_MISSING",),
            "missing_evidence": (missing_role,),
        }
    )


def test_interval_replays_exact_decimal_equity_and_per_share_endpoints():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)

    interval = calculate_capital_bridge_interval(
        request,
        bridge_evidence=evidence,
        asset_value_bound=_synthetic_unadmitted_economic_bound(request, evidence),
        allow_provisional=True,
    )

    assert interval.base_input.input_digest == request.input_digest
    assert interval.admission_status == "unadmitted_candidate"
    assert interval.status == "candidate_range"
    assert interval.data_release_manifest_digest == RELEASE_DIGEST
    assert interval.asset_value_bound.basis == "economic_value"
    assert interval.single_point_disposition == "range_only"
    assert interval.lower_input.assumptions.capital_bridge.non_operating_assets == 0
    assert (
        interval.upper_input.assumptions.capital_bridge.non_operating_assets
        == Decimal("1741353")
    )
    assert (
        CapitalBridgeIntervalCalculationV1.model_validate_json(
            interval.model_dump_json()
        )
        == interval
    )
    assert interval.lower_calculation.intrinsic_value is not None
    assert interval.upper_calculation.intrinsic_value is not None
    assert interval.lower_calculation.per_share_value is not None
    assert interval.upper_calculation.per_share_value is not None
    assert (
        compare_artifact(
            independent_calculate(
                interval.lower_input, scope="conditional-arithmetic-v1"
            ),
            interval.lower_calculation,
        )
        == ()
    )
    assert (
        compare_artifact(
            independent_calculate(
                interval.upper_input, scope="conditional-arithmetic-v1"
            ),
            interval.upper_calculation,
        )
        == ()
    )

    with localcontext() as context:
        context.prec = 50
        expected_lower_per_share = (
            interval.lower_calculation.intrinsic_value
            / request.assumptions.capital_bridge.diluted_shares
        )
        expected_upper_per_share = (
            interval.upper_calculation.intrinsic_value
            / request.assumptions.capital_bridge.diluted_shares
        )
        assert (
            interval.upper_calculation.intrinsic_value
            - interval.lower_calculation.intrinsic_value
            == Decimal("1741353")
        )
        assert interval.lower_calculation.per_share_value == expected_lower_per_share
        assert interval.upper_calculation.per_share_value == expected_upper_per_share


@pytest.mark.parametrize("changed_assumption", ["wacc", "diluted_shares"])
def test_interval_rejects_an_endpoint_that_changes_other_assumptions(
    changed_assumption,
):
    request, evidence = _deterministic_pair(
        _prepare(_facts(), market_policy=_market_policy())
    )
    interval = calculate_capital_bridge_interval(
        request,
        bridge_evidence=evidence,
        asset_value_bound=_synthetic_unadmitted_economic_bound(request, evidence),
        allow_provisional=True,
    )
    assumptions = interval.upper_input.assumptions
    if changed_assumption == "wacc":
        assert assumptions.wacc is not None
        assumptions = assumptions.model_copy(
            update={
                "wacc": assumptions.wacc.model_copy(
                    update={
                        "risk_free_rate": assumptions.wacc.risk_free_rate
                        - Decimal("0.001")
                    }
                )
            }
        )
    else:
        assert assumptions.capital_bridge is not None
        assumptions = assumptions.model_copy(
            update={
                "capital_bridge": assumptions.capital_bridge.model_copy(
                    update={
                        "diluted_shares": assumptions.capital_bridge.diluted_shares - 1
                    }
                )
            }
        )
    upper_input = interval.upper_input.model_copy(
        update={"assumptions": assumptions, "input_digest": None}
    ).with_digest()
    upper_calculation = calculate(upper_input, allow_provisional=True)
    assert upper_calculation.input_digest == upper_input.input_digest
    assert (
        upper_calculation.per_share_value != interval.upper_calculation.per_share_value
    )

    changed_interval = interval.model_copy(
        update={"upper_input": upper_input, "upper_calculation": upper_calculation}
    )
    changed_interval = changed_interval.model_copy(
        update={
            "result_digest": CapitalBridgeIntervalCalculationV1.digest_for(
                changed_interval
            )
        }
    )
    with pytest.raises(ValidationError, match="must derive from the same base input"):
        CapitalBridgeIntervalCalculationV1.model_validate_json(
            changed_interval.model_dump_json()
        )


def test_interval_applies_model_bound_tolerances_and_qualitative_triggers():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    bound = _synthetic_unadmitted_economic_bound(request, evidence)

    within_policy = CapitalBridgeAssetValueBoundV1.create(
        **bound.model_dump(exclude={"evidence_digest"})
        | {
            "equity_tolerance": Decimal("2000000"),
            "per_share_tolerance": Decimal("20000"),
        }
    )
    accepted_range = calculate_capital_bridge_interval(
        request,
        bridge_evidence=evidence,
        asset_value_bound=within_policy,
        allow_provisional=True,
    )
    assert accepted_range.single_point_disposition == "within_policy"

    qualitative_override = CapitalBridgeAssetValueBoundV1.create(
        **bound.model_dump(exclude={"evidence_digest"})
        | {
            "equity_tolerance": Decimal("2000000"),
            "per_share_tolerance": Decimal("20000"),
            "qualitative_triggers": ("UNRESOLVED_CONTROL_RIGHTS",),
        }
    )
    overridden_range = calculate_capital_bridge_interval(
        request,
        bridge_evidence=evidence,
        asset_value_bound=qualitative_override,
        allow_provisional=True,
    )
    assert overridden_range.single_point_disposition == "qualitative_override"


def test_interval_refuses_missing_required_capital_role():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    incomplete = _rebound_bridge(evidence, missing_role="cash_and_equivalents")
    preparation = preparation.model_copy(
        update={"input": request, "capital_bridge_evidence": evidence}
    )
    incomplete_preparation = _bind_prepared_bridge(preparation, incomplete)
    assert incomplete_preparation.input is not None
    assert incomplete_preparation.capital_bridge_evidence is not None

    with pytest.raises(CapitalBridgeIntervalError, match="cash_and_equivalents"):
        calculate_capital_bridge_interval(
            incomplete_preparation.input,
            bridge_evidence=incomplete_preparation.capital_bridge_evidence,
            asset_value_bound=_synthetic_unadmitted_economic_bound(
                incomplete_preparation.input,
                incomplete_preparation.capital_bridge_evidence,
            ),
            allow_provisional=True,
        )


@pytest.mark.parametrize(
    "omitted_role",
    [
        "current_interest_bearing_debt",
        "convertible_instruments",
        "issuer_wide_share_claims_inventory",
        "equity_award_inventory",
        "valuation_date_common_share_quote",
    ],
)
def test_interval_refuses_incomplete_bridge_role_declarations(omitted_role):
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    incomplete = CapitalBridgeEvidenceV1.create(
        **evidence.model_dump(exclude={"evidence_digest", "input_digest"})
        | {
            "roles": tuple(row for row in evidence.roles if row.role != omitted_role),
            "required_roles": tuple(
                role for role in evidence.required_roles if role != omitted_role
            ),
            "supporting_roles": tuple(
                role for role in evidence.supporting_roles if role != omitted_role
            ),
        }
    )
    preparation = _bind_prepared_bridge(
        preparation.model_copy(
            update={"input": request, "capital_bridge_evidence": evidence}
        ),
        incomplete,
    )
    assert preparation.input is not None
    assert preparation.capital_bridge_evidence is not None

    with pytest.raises(CapitalBridgeIntervalError, match=omitted_role):
        calculate_capital_bridge_interval(
            preparation.input,
            bridge_evidence=preparation.capital_bridge_evidence,
            asset_value_bound=_synthetic_unadmitted_economic_bound(request, incomplete),
            allow_provisional=True,
        )


def test_interval_refuses_bound_from_a_different_cutoff():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    bound = _synthetic_unadmitted_economic_bound(request, evidence).model_copy(
        update={"valuation_timestamp": VALUATION_TIME + timedelta(days=1)}
    )
    bound = CapitalBridgeAssetValueBoundV1.create(
        **bound.model_dump(exclude={"evidence_digest"})
    )

    with pytest.raises(CapitalBridgeIntervalError, match="cutoff"):
        calculate_capital_bridge_interval(
            request,
            bridge_evidence=evidence,
            asset_value_bound=bound,
            allow_provisional=True,
        )


def test_interval_refuses_currency_mismatch_across_input_evidence_and_bound():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    euro_draft = evidence.model_copy(
        update={"currency": "EUR", "evidence_digest": "0" * 64}
    )
    euro_evidence = CapitalBridgeEvidenceV1.model_validate(
        {
            **euro_draft.model_dump(mode="python"),
            "evidence_digest": CapitalBridgeEvidenceV1.digest_for(euro_draft),
        }
    )
    euro_bound = CapitalBridgeAssetValueBoundV1.create(
        **_synthetic_unadmitted_economic_bound(request, euro_evidence).model_dump(
            exclude={"evidence_digest"}
        )
        | {"currency": "EUR"}
    )

    with pytest.raises(CapitalBridgeIntervalError, match="currency"):
        calculate_capital_bridge_interval(
            request,
            bridge_evidence=euro_evidence,
            asset_value_bound=euro_bound,
            allow_provisional=True,
        )


def test_interval_refuses_untrusted_or_incoherent_bounds():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, evidence = _deterministic_pair(preparation)
    bound = _synthetic_unadmitted_economic_bound(request, evidence)

    carrying_amount_only = CapitalBridgeAssetValueBoundV1.create(
        **bound.model_dump(exclude={"evidence_digest"}) | {"basis": "carrying_amount"}
    )
    with pytest.raises(CapitalBridgeIntervalError, match="economic-value"):
        calculate_capital_bridge_interval(
            request,
            bridge_evidence=evidence,
            asset_value_bound=carrying_amount_only,
            allow_provisional=True,
        )

    with pytest.raises(ValidationError, match="source_refs"):
        CapitalBridgeAssetValueBoundV1.create(
            **bound.model_dump(exclude={"evidence_digest"}) | {"source_refs": ()}
        )
