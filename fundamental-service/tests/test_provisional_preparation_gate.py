from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from fundamental_service.app import create_app
from fundamental_service.application.service import (
    FundamentalApplication,
    UncertaintyRequestV1,
    _is_exact_provisional_preparation,
)
from fundamental_service.contracts import (
    PolicyValuationInputV1,
    QualityStatus,
)
from fundamental_service.operations import ServiceError
from fundamental_service.policies import initial_model_specs
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from fundamental_service.valuation_preparation import (
    assess_prepared_valuation,
    rebind_capital_bridge_evidence,
)
from test_valuation_preparation import _facts, _market_policy, _prepare


def _prepared():
    facts = _facts()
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


def test_exact_service_preparation_authorizes_only_a_bound_provisional_input():
    preparation = _prepared()
    assert preparation.input.quality.status is QualityStatus.PROVISIONAL
    assert preparation.capital_bridge_evidence.calculation_readiness == "provisional"

    assert _is_exact_provisional_preparation(preparation.input, preparation)


def test_partial_history_cannot_authorize_service_provisional_calculation(monkeypatch):
    preparation = _prepared()
    issue_codes = (
        "HISTORY_THRESHOLD_UNVALIDATED",
        "HISTORY_WINDOW_PARTIALLY_UNAVAILABLE",
    )
    value = preparation.input.model_copy(
        update={
            "quality": preparation.input.quality.model_copy(
                update={"issue_codes": issue_codes}
            ),
            "input_digest": None,
        }
    ).with_digest()
    altered = preparation.model_copy(
        update={
            "input": value,
            "quality_status": QualityStatus.PROVISIONAL,
            "issue_codes": issue_codes,
        }
    )
    model = initial_model_specs()[0].model_copy(
        update={"profile_id": value.valuation_context.coverage_profile}
    )

    assessed = assess_prepared_valuation(altered, model=model, facts=_facts())

    assert assessed.capital_bridge_evidence.calculation_readiness == "refused"
    assert not _is_exact_provisional_preparation(assessed.input, assessed)

    reached_calculator = []
    monkeypatch.setattr(
        FundamentalApplication,
        "_require_released_calculator_model",
        lambda self, request: None,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_data_release_manifest",
        lambda self, digest: None,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "prepare_valuation",
        lambda self, request, *, policy_id, deadline_at=None: assessed,
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_resolve_policy",
        lambda self, request: (
            request,
            SimpleNamespace(input_digest=request.input_digest),
        ),
    )
    monkeypatch.setattr(
        FundamentalApplication,
        "_calculate_resolved",
        lambda self, *args, **kwargs: reached_calculator.append(True),
    )

    with pytest.raises(ServiceError) as error:
        object.__new__(FundamentalApplication).calculate_valuation(
            assessed.input, correlation_id="partial-history"
        )

    assert error.value.code == "PROVISIONAL_CALCULATION_NOT_PREPARED"
    assert reached_calculator == []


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


def test_calculate_reprepares_the_exact_service_input_before_allowing_provisional_math(
    monkeypatch,
):
    preparation = _prepared()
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
