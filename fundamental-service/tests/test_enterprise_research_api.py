"""The authenticated Service entrypoint preserves conditional EV scope."""

import json

from fastapi.testclient import TestClient

from fundamental_service.app import create_app
from fundamental_service.enterprise_research import EnterpriseResearchReportV1
from fundamental_service.serialization import sha256_digest
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from test_enterprise_research import scenario
from test_operating_forecast import operating_facts, snapshot


class SnapshotRepository:
    def __init__(self, value):
        self.value = value

    def get(self, snapshot_id):
        assert snapshot_id == self.value.snapshot_id
        return self.value


class CanonicalFacts:
    def __init__(self, facts):
        self.facts = facts

    def list(self):
        return self.facts

    def get(self, fact_id):
        return next(fact for fact in self.facts if fact.fact_id == fact_id)

    def resolve(self, *, snapshot, valuation_timestamp, required_fields):
        _ = snapshot, valuation_timestamp
        return tuple(
            fact for fact in self.facts if fact.normalized_field in required_fields
        )


def research_input(snapshot_id, ticker="COMMON"):
    return {
        "contract_version": "fundamental.v1",
        "ticker": ticker,
        "snapshot_id": snapshot_id,
        "data_release_manifest_digest": None,
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
        "policy_id": "fcff_dcf-us-gaap-public-v3",
        "policy_version": "fcff_dcf-v2-quality-v2",
        "mapping_version": "sec-canonical-mapping-v1",
        "history_window_years": None,
        "working_capital_inputs": [],
        "scenarios": [scenario().model_dump(mode="json")],
    }


def test_authenticated_enterprise_research_returns_ev_without_equity_or_per_share():
    selected_snapshot = snapshot()
    facts = tuple(
        fact.model_copy(
            update={"captured_at": max(fact.captured_at, fact.available_at)}
        )
        for fact in operating_facts()
    )
    client = TestClient(
        create_app(
            snapshot_repository=SnapshotRepository(selected_snapshot),
            fact_repository=CanonicalFacts(facts),
        )
    )

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(research_input(selected_snapshot.snapshot_id)),
    )

    assert response.status_code == 200, response.text
    service_result = response.json()["result"]
    result = service_result["report"]
    report = EnterpriseResearchReportV1.model_validate_json(json.dumps(result))
    assert service_result["output_digest"] == sha256_digest(report)
    assert result["scope"] == "conditional_enterprise_value_only"
    assert result["identity"] == selected_snapshot.identity.model_dump(mode="json")
    assert result[
        "valuation_timestamp"
    ] == selected_snapshot.valuation_timestamp.isoformat().replace("+00:00", "Z")
    assert {fact["fact_id"] for fact in result["source_facts"]} == {
        fact.fact_id for fact in facts
    }
    assert result["results"][0]["status"] == "provisional_conditional_enterprise_value"
    assert result["results"][0]["enterprise_value"] is not None
    assert not {"equity_value", "per_share_value"} & {
        node["node_id"] for node in result["results"][0]["nodes"]
    }
    assert result["input_digest"]
    assert "capital_claim_completeness" in result["unestablished_claims"]


def test_incomplete_operating_facts_return_typed_abstention_through_service():
    selected_snapshot = snapshot()
    facts = tuple(
        fact.model_copy(
            update={"captured_at": max(fact.captured_at, fact.available_at)}
        )
        for fact in operating_facts()
        if fact.normalized_field != "revenue"
    )
    client = TestClient(
        create_app(
            snapshot_repository=SnapshotRepository(selected_snapshot),
            fact_repository=CanonicalFacts(facts),
        )
    )

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(research_input(selected_snapshot.snapshot_id)),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]["report"]
    assert result["results"][0]["status"] == "abstained"
    assert result["results"][0]["enterprise_value"] is None
    assert (
        "ENTERPRISE_OPERATING_INPUTS_UNAVAILABLE" in result["results"][0]["issue_codes"]
    )
    assert not result["results"][0]["nodes"]


def test_enterprise_research_contract_rejects_caller_supplied_facts():
    selected_snapshot = snapshot()
    client = TestClient(create_app())
    payload = research_input(selected_snapshot.snapshot_id)
    payload["facts"] = []

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_enterprise_research_rejects_snapshot_for_another_ticker():
    selected_snapshot = snapshot()
    client = TestClient(
        create_app(
            snapshot_repository=SnapshotRepository(selected_snapshot),
            fact_repository=CanonicalFacts(()),
        )
    )

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(
            research_input(selected_snapshot.snapshot_id, ticker="OTHER")
        ),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "IDENTITY_MISMATCH"


def test_enterprise_research_openapi_uses_typed_request_envelope():
    client = TestClient(create_app())

    operation = client.app.openapi()["paths"]["/v1/valuation/enterprise-research"][
        "post"
    ]

    assert operation["requestBody"]["required"] is True
    schema = operation["requestBody"]["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/FundamentalEnterpriseResearchRequestEnvelopeV1")
    assert "EnterpriseResearchServiceResultV1" in str(operation["responses"]["200"])
