"""The authenticated Service entrypoint preserves conditional EV scope."""

import json
from datetime import timedelta

from fastapi.testclient import TestClient
import pytest

from fundamental_service.app import create_app
from fundamental_service.contracts import IdentityV1, SourceSnapshotV1
from fundamental_service.enterprise_research import EnterpriseResearchReportV1
from fundamental_service.serialization import sha256_digest
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from test_issuer_operating_release import fixture as issuer_release_fixture
from test_enterprise_research import scenario
from test_operating_forecast import operating_facts, snapshot


class SnapshotRepository:
    def __init__(self, value):
        self.value = value

    def get(self, snapshot_id):
        assert snapshot_id == self.value.snapshot_id
        return self.value


class SnapshotRepositoryMap:
    def __init__(self, values):
        self.values = values

    def get(self, snapshot_id):
        return self.values[snapshot_id]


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
    assert result["identity_binding_snapshot_id"] == selected_snapshot.snapshot_id
    assert (
        result["identity_binding_snapshot_manifest_digest"]
        == selected_snapshot.manifest_digest
    )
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


@pytest.mark.parametrize(
    "mismatch",
    (None, "issuer", "issuer_name", "cutoff", "reporting_basis", "currency", "ticker"),
)
@pytest.mark.parametrize("directory_name", (None, "EXAMPLE CO."))
def test_authenticated_enterprise_research_consumes_pinned_issuer_release(
    tmp_path, mismatch, directory_name
):
    bundle, release_service, _, _, _ = issuer_release_fixture(
        tmp_path, directory_issuer_name=directory_name
    )
    release_service.publish(bundle)
    issuer_source = bundle.sources[0]
    base_snapshot = snapshot()
    identity = IdentityV1(
        issuer_id=(
            issuer_source.identity.issuer_id if mismatch != "issuer" else "0000000002"
        ),
        issuer_name=(
            "Different issuer name"
            if mismatch == "issuer_name"
            else bundle.manifest.identity_resolution.identity.issuer_name
        ),
        domicile="US",
        reporting_basis="ifrs" if mismatch == "reporting_basis" else "us-gaap",
        security_id="OTHER" if mismatch == "ticker" else "COMMON",
        share_class="OTHER" if mismatch == "ticker" else "COMMON",
        currency="EUR" if mismatch == "currency" else "USD",
    )
    snapshot_payload = base_snapshot.model_dump(
        mode="python", exclude={"manifest_digest", "snapshot_id"}
    )
    snapshot_payload["identity"] = identity
    if mismatch == "cutoff":
        snapshot_payload["valuation_timestamp"] = (
            base_snapshot.valuation_timestamp + timedelta(days=1)
        )
    identity_snapshot = SourceSnapshotV1(
        snapshot_id="ticker-identity-binding",
        manifest_digest=sha256_digest(snapshot_payload),
        **snapshot_payload,
    )
    client = TestClient(
        create_app(
            snapshot_repository=SnapshotRepositoryMap(
                {identity_snapshot.snapshot_id: identity_snapshot}
            ),
            issuer_operating_release_service=release_service,
        )
    )
    request_payload = research_input(
        identity_snapshot.snapshot_id,
        ticker="OTHER" if mismatch == "ticker" else "COMMON",
    )
    request_payload.update(
        {
            "data_release_manifest_digest": bundle.manifest.manifest_digest,
            "issuer_operating_release_artifact_id": bundle.artifact_id,
            "issuer_operating_source_snapshot_id": issuer_source.snapshot_id,
            "model_id": bundle.manifest.model_id,
            "model_version": bundle.manifest.model_version,
            "policy_id": bundle.manifest.policy_id,
            "policy_version": bundle.manifest.policy_version,
            "mapping_version": bundle.manifest.mapping_version,
        }
    )

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(request_payload),
    )

    if mismatch is not None:
        assert response.status_code == 422, response.text
        assert response.json()["error"]["code"] == "IDENTITY_OR_CUTOFF_MISMATCH"
        return

    assert response.status_code == 200, response.text
    result = EnterpriseResearchReportV1.model_validate_json(
        json.dumps(response.json()["result"]["report"])
    )
    assert result.identity == identity
    assert result.identity_binding_snapshot_id == identity_snapshot.snapshot_id
    assert (
        result.identity_binding_snapshot_manifest_digest
        == identity_snapshot.manifest_digest
    )
    assert result.snapshot_manifest_digest == issuer_source.manifest_digest
    assert result.source_facts == bundle.facts
    assert result.operating_forecast.data_release_manifest_digest == (
        bundle.manifest.manifest_digest
    )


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


def test_enterprise_research_contract_requires_complete_issuer_release_pins():
    selected_snapshot = snapshot()
    client = TestClient(create_app())
    payload = research_input(selected_snapshot.snapshot_id)
    payload["issuer_operating_release_artifact_id"] = "release-artifact"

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
