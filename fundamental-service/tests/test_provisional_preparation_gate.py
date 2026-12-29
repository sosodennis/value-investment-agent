import hashlib
import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from fundamental_service.app import create_app
from fundamental_service.calculator import calculate
from fundamental_service.application.service import (
    FundamentalApplication,
    UncertaintyRequestV1,
    _is_exact_provisional_preparation,
)
from fundamental_service.contracts import (
    PolicyValuationInputV1,
    QualityStatus,
    SourceRecordV1,
    SourceRole,
    SourceSnapshotV1,
)
from fundamental_service.operations import ServiceError
from fundamental_service.policies import initial_model_specs
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from fundamental_service.valuation_preparation import (
    assess_prepared_valuation,
    rebind_capital_bridge_evidence,
)
from fundamental_service.uncertainty import run_uncertainty
from test_valuation_preparation import _facts, _market_policy, _prepare


def _three_of_five_facts():
    return tuple(fact for fact in _facts() if fact.period_end.year >= 2023)


def _prepared(facts=None):
    facts = _facts() if facts is None else facts
    preparation = _prepare(facts, market_policy=_market_policy())
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": preparation.input.valuation_context.coverage_profile}
    )
    return assess_prepared_valuation(preparation, model=model, facts=facts)


def _service_owned_scenario_preparation():
    facts = _facts()
    preparation = _prepare(facts, market_policy=_market_policy())
    value = preparation.input.model_copy(
        update={
            "quality": preparation.input.quality.model_copy(
                update={
                    "issue_codes": (
                        *preparation.input.quality.issue_codes,
                        "WORKING_CAPITAL_INPUT_ESTIMATED",
                    )
                }
            ),
            "input_digest": None,
        }
    ).with_digest()
    preparation = preparation.model_copy(
        update={
            "input": value,
            "capital_bridge_evidence": rebind_capital_bridge_evidence(
                preparation.capital_bridge_evidence, value
            ),
        }
    )
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": value.valuation_context.coverage_profile}
    )
    return assess_prepared_valuation(preparation, model=model, facts=facts)


def test_exact_service_preparation_keeps_share_claims_missing_in_provisional_readiness():
    preparation = _prepared()
    assert preparation.input.quality.status is QualityStatus.PROVISIONAL
    assert preparation.capital_bridge_evidence.calculation_readiness == "provisional"
    assert "issuer_wide_share_claims_inventory" in (
        preparation.capital_bridge_evidence.supporting_missing_evidence
    )

    assert _is_exact_provisional_preparation(preparation.input, preparation)


def test_share_claims_provisional_preparation_has_a_versioned_numeric_scenario():
    preparation = _prepared()

    policy = preparation.share_claims_scenario_policy

    assert policy is not None
    assert policy.policy_id == "basic-share-only-unit-increment-v1"
    assert policy.interpretation == "conditional_scenario_not_inventory_or_bound"
    assert policy.basic_share_count == Decimal("100")
    assert policy.incremental_share_sensitivity == (Decimal("0"), Decimal("1"))
    assert policy.common_share_fact.fact_id
    assert policy.common_share_fact.content_hash
    assert policy.policy_digest
    assert preparation.input.uncertainty.sensitivity[0].values == (
        Decimal("120"),
        Decimal("121"),
    )
    assert preparation.capital_bridge_evidence.calculation_readiness == "provisional"
    assert preparation.capital_bridge_evidence.valuation_eligibility == "not_eligible"


def test_share_claim_sensitivity_preserves_service_owned_monte_carlo_controls():
    preparation = _prepare(_facts(), market_policy=_market_policy())

    assert preparation.input is not None
    assert preparation.share_claims_scenario_policy is not None
    assert preparation.input.uncertainty.mode == "monte_carlo"
    assert preparation.input.uncertainty.samples == 256
    assert preparation.input.uncertainty.seed is not None
    share_sensitivity = next(
        item
        for item in preparation.input.uncertainty.sensitivity
        if item.path == "assumptions.capital_bridge.diluted_shares"
    )
    assert share_sensitivity.values == (
        preparation.share_claims_scenario_policy.scenario_share_count,
        preparation.share_claims_scenario_policy.scenario_share_count + Decimal("1"),
    )


def test_share_claims_scenario_calculates_numeric_basic_and_incremental_share_values():
    preparation = _prepared()
    assert preparation.input is not None
    deterministic = preparation.input.model_copy(
        update={
            "uncertainty": preparation.input.uncertainty.model_copy(
                update={
                    "mode": "none",
                    "sensitivity": (),
                }
            ),
            "input_digest": None,
        }
    ).with_digest()
    base = calculate(deterministic, allow_provisional=True)

    result = run_uncertainty(
        preparation.input,
        base_result=base,
        allow_provisional=True,
    )

    sensitivity = result.sensitivity["assumptions.capital_bridge.diluted_shares"]
    assert result.status is QualityStatus.PROVISIONAL
    assert base.per_share_value is not None
    assert len(sensitivity) == 2
    assert all(isinstance(value, Decimal) for value in sensitivity)
    assert sensitivity[0] == base.per_share_value
    assert sensitivity[1] < sensitivity[0]
    assert preparation.share_claims_scenario_policy.interpretation == (
        "conditional_scenario_not_inventory_or_bound"
    )


def test_public_calculate_api_returns_numeric_share_sensitivity_with_claims_refused(
    monkeypatch,
):
    preparation = _prepared()
    value = preparation.input
    source_hash = "f" * 64
    snapshot = SourceSnapshotV1.model_construct(
        contract_version="fundamental.v1",
        snapshot_id=value.valuation_context.data_snapshot_id,
        identity=value.identity,
        valuation_timestamp=value.valuation_context.valuation_timestamp,
        captured_at=value.valuation_context.valuation_timestamp,
        source_records=(
            SourceRecordV1.model_construct(
                source_id="retained-share-scenario-source",
                uri="https://example.test/share-scenario-source",
                role=SourceRole.FILING,
                available_at=value.valuation_context.valuation_timestamp,
                captured_at=value.valuation_context.valuation_timestamp,
                http_status=200,
                media_type="text/html",
                terms_reference="test-policy",
                content_hash=source_hash,
                parser_version="test-parser-v1",
            ),
        ),
        parser_version="test-parser-v1",
        policy_version=value.provenance.policy_version,
        coverage_status=QualityStatus.PROVISIONAL,
        issues=(),
        manifest_digest="a" * 64,
    )
    application_patches = {
        "_require_released_calculator_model": lambda self, request: None,
        "_data_release_manifest": lambda self, digest: None,
        "prepare_valuation": lambda self, *args, **kwargs: preparation,
        "snapshot": lambda self, snapshot_id: snapshot,
        "_verify_fact_references": lambda self, request: None,
    }
    for method_name, replacement in application_patches.items():
        monkeypatch.setattr(FundamentalApplication, method_name, replacement)

    app = create_app()
    response = TestClient(app).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(value.model_dump(mode="json")),
    )

    assert response.status_code == 200, response.text
    report = response.json()["result"]
    assert report["status"] == "provisional"
    assert report["base"]["per_share_value"] is not None
    sensitivity = report["sensitivity"]["assumptions.capital_bridge.diluted_shares"]
    assert len(sensitivity) == 2
    assert sensitivity[0] == report["base"]["per_share_value"]
    assert Decimal(sensitivity[1]) < Decimal(sensitivity[0])
    assert preparation.capital_bridge_evidence.valuation_eligibility == "not_eligible"
    calculation_reference = next(
        reference
        for reference in report["base"]["artifact_references"]
        if reference["artifact_type"] == "calculation_evidence"
    )
    saved_calculation = app.state.application.artifact_store.read(
        calculation_reference["artifact_id"]
    )
    assert (
        hashlib.sha256(saved_calculation).hexdigest()
        == calculation_reference["content_hash"]
    )
    saved_calculation_result = json.loads(saved_calculation)["calculation"]
    assert (
        saved_calculation_result["per_share_value"] == report["base"]["per_share_value"]
    )
    uncertainty_reference = next(
        reference
        for reference in report["artifact_references"]
        if reference["artifact_type"] == "uncertainty_evidence"
    )
    saved_uncertainty = app.state.application.artifact_store.read(
        uncertainty_reference["artifact_id"]
    )
    assert (
        hashlib.sha256(saved_uncertainty).hexdigest()
        == uncertainty_reference["content_hash"]
    )
    saved_report = json.loads(saved_uncertainty)["report"]
    assert tuple(
        saved_report["sensitivity"]["assumptions.capital_bridge.diluted_shares"]
    ) == tuple(str(value) for value in sensitivity)


def test_three_of_five_history_remains_provisional_with_share_claims_limit():
    preparation = _prepared(_three_of_five_facts())

    assert preparation.status == "prepared"
    assert preparation.quality_status is QualityStatus.PROVISIONAL
    assert preparation.issue_codes == (
        "HISTORY_THRESHOLD_UNVALIDATED",
        "HISTORY_WINDOW_PARTIALLY_UNAVAILABLE",
    )
    assert preparation.missing_evidence == ()
    assert preparation.capital_bridge_evidence.status == "complete"
    assert preparation.capital_bridge_evidence.supporting_status == "partial"
    assert preparation.capital_bridge_evidence.valuation_eligibility == "not_eligible"
    assert preparation.capital_bridge_evidence.calculation_readiness == "provisional"
    assert set(preparation.capital_bridge_evidence.calculation_limitations) == {
        *preparation.issue_codes,
        "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
    }
    assert "issuer_wide_share_claims_inventory" in (
        preparation.capital_bridge_evidence.supporting_missing_evidence
    )
    assert _is_exact_provisional_preparation(preparation.input, preparation)


def test_two_of_five_history_remains_abstained():
    facts = tuple(fact for fact in _facts() if fact.period_end.year >= 2024)

    preparation = _prepare(facts, market_policy=_market_policy())

    assert preparation.status == "abstained"
    assert preparation.input is None
    assert preparation.quality_status is QualityStatus.ABSTAIN
    assert "HISTORY_MINIMUM_PERIODS_UNAVAILABLE" in preparation.issue_codes


def test_changed_provisional_input_cannot_reuse_preparation_authority():
    preparation = _prepared()
    changed = preparation.input.model_copy(
        update={
            "assumptions": preparation.input.assumptions.model_copy(
                update={"terminal_growth": Decimal("0.021")}
            ),
            "input_digest": None,
        }
    ).with_digest()

    assert not _is_exact_provisional_preparation(changed, preparation)


def test_incomplete_or_refused_bridge_cannot_authorize_provisional_calculation():
    preparation = _prepared()
    bridge = preparation.capital_bridge_evidence.model_copy(
        update={"calculation_readiness": "refused"}
    )
    refused = preparation.model_copy(update={"capital_bridge_evidence": bridge})

    assert not _is_exact_provisional_preparation(refused.input, refused)


def test_calculate_reprepares_exact_input_with_share_claims_limit(
    monkeypatch,
):
    preparation = _prepared(_three_of_five_facts())
    calls = {}

    def prepare(self, request, *, policy_id, deadline_at=None):
        calls["request"] = request
        calls["policy_id"] = policy_id
        return preparation

    def calculate(self, resolved, resolution, **kwargs):
        calls["allow_assessed_provisional"] = kwargs["allow_assessed_provisional"]
        return "calculated"

    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication, "_data_release_manifest", lambda self, digest: None
    )
    monkeypatch.setattr(FundamentalApplication, "prepare_valuation", prepare)
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy",
        lambda self, value: (value, SimpleNamespace(input_digest=value.input_digest)),
    )
    monkeypatch.setattr(FundamentalApplication, "_calculate_resolved", calculate)

    result = object.__new__(FundamentalApplication).calculate_valuation(
        preparation.input, correlation_id="provisional-gate"
    )

    assert result == "calculated"
    assert (
        calls["request"].snapshot_id
        == preparation.input.valuation_context.data_snapshot_id
    )
    assert (
        calls["request"].data_release_manifest_digest
        == preparation.input.valuation_context.data_release_manifest_digest
    )
    assert calls["request"].model_id == preparation.input.model_id
    assert calls["policy_id"] == preparation.input.policy_id
    assert calls["allow_assessed_provisional"] is True


def test_calculate_refuses_a_preparation_with_changed_top_level_quality(monkeypatch):
    preparation = _prepared()
    changed = preparation.model_copy(update={"quality_status": QualityStatus.VERIFIED})
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication, "_data_release_manifest", lambda self, digest: None
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, *args, **kwargs: changed,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy",
        lambda self, value: (value, SimpleNamespace(input_digest=value.input_digest)),
    )
    reached_calculator = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: reached_calculator.append(True),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).calculate_valuation(
            preparation.input, correlation_id="changed-quality"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert reached_calculator == []


def test_monte_carlo_provenance_cannot_replace_the_prepared_input_digest(monkeypatch):
    preparation = _prepared()
    uncertainty = preparation.input.uncertainty.model_copy(
        update={"policy_version": "caller-selected-prior"}
    )
    caller_value = preparation.input.model_copy(
        update={"uncertainty": uncertainty, "input_digest": None}
    ).with_digest()
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication, "_data_release_manifest", lambda self, digest: None
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, *args, **kwargs: preparation,
    )
    reached_calculator = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: reached_calculator.append(True),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).calculate_valuation(
            caller_value, correlation_id="caller-monte-carlo"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert reached_calculator == []


def test_public_calculate_refuses_service_scenario_when_bridge_readiness_is_refused(
    monkeypatch,
):
    preparation = _service_owned_scenario_preparation()
    assert preparation.capital_bridge_evidence.calculation_readiness == "refused"
    calls = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication, "_data_release_manifest", lambda self, digest: None
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, *args, **kwargs: preparation,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy",
        lambda self, value: (value, SimpleNamespace(input_digest=value.input_digest)),
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: calls.append("calculator"),
    )

    response = TestClient(create_app()).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(preparation.input.model_dump(mode="json")),
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert calls == []


def test_prepared_service_monte_carlo_cannot_bypass_refused_bridge_readiness(
    monkeypatch,
):
    preparation = _service_owned_scenario_preparation()
    assert preparation.capital_bridge_evidence.calculation_readiness == "refused"
    calls = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication, "_data_release_manifest", lambda self, digest: None
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, *args, **kwargs: preparation,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy",
        lambda self, value: (value, SimpleNamespace(input_digest=value.input_digest)),
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: calls.append("calculator"),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication)._calculate_prepared_scenario(
            preparation, correlation_id="refused-service-monte-carlo"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert calls == []


def test_calculate_refuses_provisional_input_without_a_release_identity(monkeypatch):
    preparation = _prepared()
    context = preparation.input.valuation_context.model_copy(
        update={"data_release_manifest_digest": None}
    )
    value = preparation.input.model_copy(
        update={"valuation_context": context, "input_digest": None}
    ).with_digest()
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, *args, **kwargs: pytest.fail(
            "unbound release must be refused first"
        ),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).calculate_valuation(
            value, correlation_id="missing-release"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"


def test_calculate_with_policy_refuses_caller_authorized_provisional_input(monkeypatch):
    preparation = _prepared()
    policy_input = PolicyValuationInputV1.model_construct(
        **preparation.input.model_dump()
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy_overrides",
        lambda self, value: (
            preparation.input,
            SimpleNamespace(input_digest=preparation.input.input_digest),
        ),
    )
    reached_calculator = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: reached_calculator.append(True),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).calculate_with_policy(
            policy_input, correlation_id="caller-policy"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert reached_calculator == []


def test_uncertainty_route_refuses_provisional_caller_controls(monkeypatch):
    preparation = _prepared()
    request = UncertaintyRequestV1.model_construct(
        **preparation.input.__dict__, scenarios=(), sensitivity=(), monte_carlo=None
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_data_release_manifest",
        lambda self, digest: None,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, value: None,
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).uncertainty_valuation(request)

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
