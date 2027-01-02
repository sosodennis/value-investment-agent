"""The authenticated Service entrypoint preserves conditional EV scope."""

import json
from datetime import date, timedelta
from decimal import Decimal, localcontext

import pytest
from fastapi.testclient import TestClient
from fundamental_service.app import create_app
from fundamental_service.capabilities.valuation.api import EnterpriseResearchReportV1
from fundamental_service.contracts import IdentityV1, PeriodType, SourceSnapshotV1
from fundamental_service.facts import CanonicalMappingV1
from fundamental_service.quarterly_capital_fact_set import QuarterlyCapitalFactSetV1
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import sha256_digest
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from test_enterprise_research import scenario
from test_facts import candidate
from test_issuer_operating_release import fixture as issuer_release_fixture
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
    assert "sensitivity" not in result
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
    ("model_version", "numerical_policy"),
    (
        ("fcff_dcf-v2", "decimal-50-end-of-year-v1"),
        ("fcff_dcf-v3", "decimal-50-dated-uniform-fcff-act365f-v1"),
    ),
)
@pytest.mark.parametrize("selected", ("baseline", "undated", "missing"))
def test_enterprise_sensitivity_uses_the_selected_scenario_and_preserves_abstention(
    selected, model_version, numerical_policy
):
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
    payload = research_input(selected_snapshot.snapshot_id)
    payload["model_version"] = model_version
    undated = scenario("undated")
    policy = undated.market_policy.model_copy(
        update={
            "evidence": {
                role: trace.model_copy(update={"available_at": None})
                for role, trace in undated.market_policy.evidence.items()
            }
        }
    )
    payload["scenarios"].append(
        undated.model_copy(update={"market_policy": policy}).model_dump(mode="json")
    )
    payload["sensitivity_scenario_id"] = selected

    response = client.post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    if selected == "missing":
        assert response.status_code == 400, response.text
        assert response.json()["error"]["code"] == "invalid_request"
        return
    assert response.status_code == 200, response.text
    report = response.json()["result"]["report"]
    grid = report["sensitivity"]
    assert grid["scenario_id"] == selected
    assert grid["input_digest"] == report["input_digest"]
    assert grid["model_version"] == model_version
    assert grid["currency"] == "USD"
    assert grid["numerical_policy"] == report["numerical_policy"] == numerical_policy
    if selected == "undated":
        assert grid["status"] == "abstained"
        assert "ENTERPRISE_SCENARIO_EVIDENCE_UNDATED" in grid["issue_codes"]
        assert not grid["cells"]
        return
    assert grid["status"] == "computed"
    assert grid["period_ordinals"] == [1, 2, 3, 4, 5]
    forecast_timeline = report["operating_forecast"]["forecast"].get("timeline")
    assert grid.get("forecast_timeline") == forecast_timeline
    assert (forecast_timeline is not None) == (model_version == "fcff_dcf-v3")
    assert grid["rate_unit"] == "fraction"
    assert grid["shock_unit"] == "basis_points"
    cells = {
        (
            row["coordinate"]["wacc_shock_bp"],
            row["coordinate"]["terminal_growth_shock_bp"],
        ): row
        for row in grid["cells"]
    }
    assert len(cells) == len(grid["cells"]) == 9
    assert set(cells) == {
        (wacc, growth) for wacc in (-100, 0, 100) for growth in (-50, 0, 50)
    }
    base = report["results"][0]
    nodes = {node["node_id"]: node["value"] for node in base["nodes"]}
    center = cells[0, 0]
    assert center["status"] == "computed"
    assert Decimal(center["enterprise_value"]) == Decimal(base["enterprise_value"])
    assert Decimal(center["discounted_terminal_value"]) == Decimal(
        nodes["discounted_terminal_value"]
    )
    assert Decimal(center["coordinate"]["wacc"]) == Decimal(nodes["wacc"])
    assert "capital_claim_completeness" in report["unestablished_claims"]
    assert report["supported_history_threshold"] is None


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


@pytest.mark.parametrize(
    ("capital_status", "expected_error"),
    (
        ("available", None),
        ("missing", None),
        ("wrong_digest", "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE"),
        ("wrong_date", "CAPITAL_SCENARIO_COMMON_SHARES_UNAVAILABLE"),
        ("wrong_cutoff", "CAPITAL_SCENARIO_SCOPE_MISMATCH"),
    ),
)
def test_authenticated_enterprise_research_returns_only_a_bound_share_scenario(
    tmp_path, monkeypatch, capital_status, expected_error
):
    selected_snapshot = snapshot()
    role = "common_shares_outstanding"
    concept = "us-gaap:CommonStockSharesOutstanding"
    share_fact = candidate("common-shares", "100000", "2025-12-01", 0).model_copy(
        update={
            "issuer_id": selected_snapshot.identity.issuer_id,
            "security_id": selected_snapshot.identity.security_id,
            "normalized_field": role,
            "concept": concept,
            "period_type": PeriodType.INSTANT,
            "period_start": None,
            "period_end": None,
            "instant": date(2025, 12, 31),
            "unit": "xbrli:shares",
            "currency": None,
            "mapping": CanonicalMappingV1(
                contract_version="fundamental.v1",
                decision_id="common-share-mapping",
                source_concept=concept,
                normalized_field=role,
                mapping_version="test",
                status="approved",
                confidence="high",
            ),
        }
    )
    capital = QuarterlyCapitalFactSetV1(
        issuer_id=selected_snapshot.identity.issuer_id,
        security_id=selected_snapshot.identity.security_id,
        currency=selected_snapshot.identity.currency,
        valuation_timestamp=selected_snapshot.valuation_timestamp
        - timedelta(days=1 if capital_status == "wrong_cutoff" else 0),
        accession_number=share_fact.accession_number,
        source_id="sec-filing",
        source_sha256=share_fact.source.content_hash,
        parser_input_sha256="a" * 64,
        parser_report_artifact_id="parser-report",
        parser_report_artifact_hash="b" * 64,
        parser_fact_digest="c" * 64,
        parser_replay_digest="d" * 64,
        present_roles=(role,),
        eligible_roles=(role,),
        facts=(share_fact,),
        missing_evidence=("convertible_instruments",),
    )
    store = ArtifactStore(tmp_path / "artifacts")
    capital_digest = sha256_digest(capital)
    if capital_status != "missing":
        store.put(f"quarterly-capital-fact-set-v1:{capital_digest}", capital)
    if capital_status == "wrong_digest":
        original_digest = capital_digest
        capital_digest = "0" * 64
        read_bounded = store.read_bounded

        def substitute_artifact(artifact_id, *, maximum_bytes):
            assert artifact_id == f"quarterly-capital-fact-set-v1:{capital_digest}"
            return read_bounded(
                f"quarterly-capital-fact-set-v1:{original_digest}",
                maximum_bytes=maximum_bytes,
            )

        monkeypatch.setattr(store, "read_bounded", substitute_artifact)
    request = research_input(selected_snapshot.snapshot_id)
    request["capital_scenario"] = {
        "enterprise_scenario_id": request["scenarios"][0]["scenario_id"],
        "capital_fact_set_digest": capital_digest,
        "measurement_date": "2025-12-30"
        if capital_status == "wrong_date"
        else "2025-12-31",
        "net_equity_adjustment": "-150000",
        "incremental_share_counts": ["1", "10000"],
        "rationale": (
            "Explicit net capital adjustment and incremental-share stress assumptions."
        ),
    }
    app = create_app(
        snapshot_repository=SnapshotRepository(selected_snapshot),
        fact_repository=CanonicalFacts(
            tuple(
                fact.model_copy(
                    update={"captured_at": max(fact.captured_at, fact.available_at)}
                )
                for fact in operating_facts()
            )
        ),
        artifact_store=store,
    )

    response = TestClient(app).post(
        "/v1/valuation/enterprise-research",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    if expected_error is not None:
        assert response.status_code == 422, response.text
        assert response.json()["error"]["code"] == expected_error
        return

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    report = result["report"]
    assert result["output_digest"] == sha256_digest(report)
    if capital_status == "missing":
        assert report["results"][0]["enterprise_value"] is not None
        assert report["scope"] == "conditional_enterprise_value_only"
        assert "capital_scenario" not in report
        assert report["capital_scenario_abstention"] == {
            "assumptions": request["capital_scenario"],
            "issue_code": "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE",
        }
        return
    assert report["scope"] == "conditional_enterprise_value_with_share_scenario"
    capital_scenario = report["capital_scenario"]
    assert capital_scenario["status"] == "refused_complete_valuation"
    assert capital_scenario["assumptions"] == request["capital_scenario"]
    assert capital_scenario["common_shares"] == "100000"
    assert capital_scenario["unresolved_roles"] == [
        "convertible_instruments",
        "issuer_wide_share_claims_inventory",
    ]
    assert "per_share_value" in report["unestablished_claims"]
    with localcontext() as ctx:
        ctx.prec = 50
        equity = Decimal(report["results"][0]["enterprise_value"]) - Decimal("150000")
        assert Decimal(capital_scenario["scenario_equity_value"]) == equity
        assert Decimal(capital_scenario["basic_per_share"]) == equity / Decimal(
            "100000"
        )
        assert [
            Decimal(row["per_share"]) for row in capital_scenario["sensitivity"]
        ] == [equity / Decimal("100001"), equity / Decimal("110000")]
