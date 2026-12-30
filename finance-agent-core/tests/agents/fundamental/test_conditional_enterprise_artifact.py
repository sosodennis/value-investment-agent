import json
from datetime import datetime
from unittest.mock import AsyncMock

import pytest

from src.agents.fundamental.application.fundamental_service_port import (
    FundamentalServiceFailure,
)
from src.agents.fundamental.application.workflow_orchestrator.service_valuation_flow import (
    _conditional_enterprise_value_artifact_payload,
    run_service_valuation_flow,
)
from src.agents.fundamental.interface.fundamental_service_contracts import (
    FundamentalEnterpriseResearchResultV1,
)
from src.agents.fundamental.interface.request_contracts import (
    FundamentalEnterpriseResearchIntentV1,
)
from src.artifacts.interface.routes import get_artifact
from src.artifacts.public import build_artifact_envelope
from src.auth.entrypoint import Principal
from src.shared.artifacts.artifact_data_models import FinancialReportsArtifactData
from src.shared.artifacts.fundamental_contracts import fundamental_json_digest
from src.shared.cross_agent.domain.market_identity import CompanyProfile
from src.shared.internal_services import (
    InternalPrincipal,
    reset_request_principal,
    set_request_principal,
)

_VALUATION_TIMESTAMP = "2026-01-15T00:00:00Z"


def _identity() -> dict[str, str]:
    return {
        "issuer_id": "320193",
        "issuer_name": "Apple Inc.",
        "domicile": "US",
        "reporting_basis": "us-gaap",
        "security_id": "AAPL",
        "share_class": "common",
        "currency": "USD",
    }


def _source_fact() -> dict[str, object]:
    return {
        "contract_version": "fundamental.v1",
        "fact_id": "fact-revenue-2025",
        "issuer_id": "320193",
        "security_id": "AAPL",
        "concept": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "normalized_field": "revenue",
        "value": "100",
        "unit": "USD",
        "scale": 0,
        "currency": "USD",
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "instant": None,
        "context": {
            "concept_qname": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
            "period_type": "duration",
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "instant": None,
            "unit_qname": "iso4217:USD",
            "measure": "iso4217:USD",
            "dimensions": [],
            "entity_scope": "issuer",
            "consolidation_scope": "consolidated",
            "context_id": "context-revenue-2025",
        },
        "security_scope": "issuer",
        "as_of": _VALUATION_TIMESTAMP,
        "available_at": "2026-01-10T00:00:00Z",
        "filed_at": "2026-01-10T00:00:00Z",
        "captured_at": _VALUATION_TIMESTAMP,
        "accession_number": "0000320193-26-000001",
        "filing_version": "original",
        "is_amendment": False,
        "amends_accession": None,
        "supersedes_accession": None,
        "amendment_scope": None,
        "decimals": 0,
        "taxonomy_version": "us-gaap-2025",
        "source": {
            "source_url": "https://www.sec.gov/Archives/edgar/data/320193/filing.htm",
            "content_hash": "d" * 64,
            "source_role": "filing",
            "captured_at": _VALUATION_TIMESTAMP,
            "available_at": "2026-01-10T00:00:00Z",
            "filed_at": "2026-01-10T00:00:00Z",
            "accession_number": "0000320193-26-000001",
            "parser_version": "parser-v1",
            "taxonomy_version": "us-gaap-2025",
            "terms_reference": "sec-public-filings",
        },
        "quality": "verified",
        "issue_codes": [],
        "mapping_decision_id": "mapping-revenue-v1",
        "mapping_confidence": "high",
        "rejected_candidates": [],
        "rejected_candidate_reasons": [],
        "point_in_time_policy": "pit-v1",
        "selection_reason": "Exact reported revenue fact selected for the snapshot.",
    }


def _service_result() -> FundamentalEnterpriseResearchResultV1:
    fact = _source_fact()
    report: dict[str, object] = {
        "protocol": "conditional-enterprise-research-report-v1",
        "scope": "conditional_enterprise_value_only",
        "input_digest": "b" * 64,
        "model_spec_digest": "c" * 64,
        "identity": _identity(),
        "valuation_timestamp": _VALUATION_TIMESTAMP,
        "identity_binding_snapshot_id": "snapshot-1",
        "identity_binding_snapshot_manifest_digest": "d" * 64,
        "snapshot_manifest_digest": "d" * 64,
        "operating_forecast": {
            "snapshot_id": "snapshot-1",
            "data_release_manifest_digest": "e" * 64,
            "model_id": "fcff_dcf",
            "model_version": "fcff_dcf-v2",
            "policy_id": "fcff_dcf-us-gaap-public-v3",
            "policy_version": "fcff_dcf-v2-quality-v2",
            "mapping_version": "sec-canonical-mapping-v1",
            "selected_fact_ids": ["fact-revenue-2025"],
        },
        "source_facts": [fact],
        "results": [
            {
                "scenario": {"scenario_id": "baseline"},
                "status": "provisional_conditional_enterprise_value",
                "enterprise_value": "123.45",
                "nodes": [
                    {
                        "node_id": "enterprise_value",
                        "formula": "sum(discounted_fcff) + discounted_terminal_value",
                        "inputs": ["discounted_fcff_1", "discounted_terminal_value"],
                        "value": "123.45",
                        "unit": "currency",
                        "trace": {
                            "source_refs": ["fact-revenue-2025"],
                            "source_ids": ["fact-revenue-2025"],
                            "source_uris": [],
                            "source_versions": [],
                            "terms_references": [],
                            "as_of": _VALUATION_TIMESTAMP,
                            "available_at": _VALUATION_TIMESTAMP,
                            "captured_at": _VALUATION_TIMESTAMP,
                            "expression": "sum(discounted_fcff) + discounted_terminal_value",
                            "inputs": [
                                "discounted_fcff_1",
                                "discounted_terminal_value",
                            ],
                            "description": None,
                        },
                    }
                ],
                "issue_codes": [],
            }
        ],
        "supported_history_threshold": None,
        "unestablished_claims": [
            "market_policy_authority",
            "mapping_or_release_authentication",
            "model_suitability",
            "capital_claim_completeness",
            "complete_award_inventory",
            "quote_entitlement",
            "common_equity_value",
            "per_share_value",
            "validated_history_threshold",
        ],
    }
    return FundamentalEnterpriseResearchResultV1(
        contract_version="fundamental.v1",
        report=report,
        output_digest=fundamental_json_digest(report),
    )


def _request() -> FundamentalEnterpriseResearchIntentV1:
    return FundamentalEnterpriseResearchIntentV1.model_validate_json(
        json.dumps(
            {
                "snapshot_id": "snapshot-1",
                "data_release_manifest_digest": "e" * 64,
                "model_id": "fcff_dcf",
                "model_version": "fcff_dcf-v2",
                "policy_id": "fcff_dcf-us-gaap-public-v3",
                "policy_version": "fcff_dcf-v2-quality-v2",
                "mapping_version": "sec-canonical-mapping-v1",
                "scenarios": [{"scenario_id": "baseline"}],
            }
        )
    )


def _artifact_payload() -> dict[str, object]:
    return _conditional_enterprise_value_artifact_payload(
        service_result=_service_result(), request=_request(), ticker="AAPL"
    )


def test_issuer_release_intent_requires_exact_artifact_and_source_pins():
    base = _request().model_dump(mode="json")
    valid = FundamentalEnterpriseResearchIntentV1.model_validate(
        {
            **base,
            "issuer_operating_release_artifact_id": "issuer-release-v1",
            "issuer_operating_source_snapshot_id": "issuer-source-v1",
        }
    )
    assert valid.issuer_operating_release_artifact_id == "issuer-release-v1"

    with pytest.raises(ValueError, match="artifact and source snapshot pins"):
        FundamentalEnterpriseResearchIntentV1.model_validate(
            {**base, "issuer_operating_release_artifact_id": "issuer-release-v1"}
        )


def test_conditional_enterprise_value_artifact_preserves_sources_and_withholds_equity():
    artifact = FinancialReportsArtifactData.model_validate_json(
        json.dumps(_artifact_payload())
    )

    assert artifact.fundamental_service is not None
    assert artifact.fundamental_service.projection_type == (
        "conditional_enterprise_value"
    )
    assert artifact.fundamental_service.quality_status == "provisional"
    assert artifact.fundamental_service.identity.currency == "USD"
    assert artifact.fundamental_service.identity_binding_snapshot_id == "snapshot-1"
    assert artifact.fundamental_service.valuation_timestamp.isoformat().startswith(
        "2026-01-15"
    )
    assert artifact.fundamental_service.source_facts[0].fact_id == "fact-revenue-2025"
    report = artifact.fundamental_service.service_result["report"]
    assert report["results"][0]["enterprise_value"] == "123.45"
    assert all(
        node["node_id"] not in {"equity_value", "per_share_value", "diluted_shares"}
        for node in report["results"][0]["nodes"]
    )


@pytest.mark.asyncio
async def test_saved_conditional_ev_can_be_read_through_artifact_api(monkeypatch):
    envelope = build_artifact_envelope(
        kind="financial_reports",
        produced_by="fundamental_analysis",
        data=_artifact_payload(),
    )
    artifacts = AsyncMock()
    artifacts.get_run_thread_id.return_value = "thread-1"
    artifacts.get_artifact_thread_id.return_value = "thread-1"
    artifacts.is_agent_output_for_run.return_value = True
    artifacts.get_artifact_envelope.return_value = envelope
    monkeypatch.setattr(
        "src.artifacts.interface.routes.get_ownership_service",
        lambda: AsyncMock(owns=AsyncMock(return_value=True)),
    )
    response = await get_artifact(
        "artifact-1",
        principal=Principal(
            user_id="user-1",
            subject="user-1",
            email="user@example.com",
            organization_id="org-1",
            membership_id="membership-1",
        ),
        run_id="run-1",
        expected_thread_id="thread-1",
        artifacts=artifacts,
    )

    actual = json.loads(response.body)["data"]["fundamental_service"]
    retained = envelope.data["fundamental_service"]
    assert response.status_code == 200
    assert actual["service_result"] == retained["service_result"]
    assert actual["output_digest"] == retained["output_digest"]
    assert actual["valuation_timestamp"] == retained["valuation_timestamp"]
    assert actual["source_facts"] == retained["source_facts"]


def test_conditional_artifact_preserves_distinct_identity_and_operating_snapshots():
    response = _service_result().model_dump(mode="json")
    response["report"]["operating_forecast"]["snapshot_id"] = (
        "issuer-operating-source-v1"
    )
    response["output_digest"] = fundamental_json_digest(response["report"])
    service_result = FundamentalEnterpriseResearchResultV1.model_validate(response)
    request_payload = _request().model_dump(mode="json")
    request_payload.update(
        {
            "issuer_operating_release_artifact_id": "issuer-release-v1",
            "issuer_operating_source_snapshot_id": "issuer-operating-source-v1",
        }
    )
    request = FundamentalEnterpriseResearchIntentV1.model_validate(request_payload)

    artifact_payload = _conditional_enterprise_value_artifact_payload(
        service_result=service_result,
        request=request,
        ticker="AAPL",
    )
    artifact = FinancialReportsArtifactData.model_validate_json(
        json.dumps(artifact_payload)
    )

    assert artifact.fundamental_service is not None
    assert artifact.fundamental_service.snapshot_id == "issuer-operating-source-v1"
    assert artifact.fundamental_service.identity_binding_snapshot_id == "snapshot-1"
    assert artifact.fundamental_service.data_release_manifest_digest == "e" * 64


@pytest.mark.parametrize("numeric_request", [False, True])
@pytest.mark.parametrize("capital_state", ["legacy", "computed", "unavailable"])
def test_conditional_artifact_preserves_the_caller_share_scenario(
    numeric_request, capital_state
):
    assumptions = {
        "enterprise_scenario_id": "baseline",
        "capital_fact_set_digest": "a" * 64,
        "measurement_date": "2025-12-31",
        "net_equity_adjustment": "-2",
        "incremental_share_counts": ["0", "1"],
        "rationale": "Explicit share sensitivity assumptions retained by the caller.",
    }
    caller_assumptions = (
        {
            **assumptions,
            "net_equity_adjustment": -2,
            "incremental_share_counts": [0, 1],
        }
        if numeric_request
        else assumptions
    )
    request = FundamentalEnterpriseResearchIntentV1.model_validate(
        {
            **_request().model_dump(),
            "capital_scenario": caller_assumptions,
        }
    )
    response = _service_result().model_dump(mode="json")
    report = response["report"]
    capital_scenario = {
        "protocol": "conditional-share-scenario-v1",
        "status": "refused_complete_valuation",
        "assumption_source": "explicit_caller_input",
        "assumptions": assumptions,
    }
    if capital_state == "computed":
        report["scope"] = "conditional_enterprise_value_with_share_scenario"
        capital_scenario["basic_per_share"] = "1.25"
    if capital_state == "unavailable":
        outcome_key = "capital_scenario_abstention"
        outcome = {
            "assumptions": assumptions,
            "issue_code": "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE",
        }
    else:
        outcome_key = "capital_scenario"
        outcome = capital_scenario
    report[outcome_key] = outcome
    response["output_digest"] = fundamental_json_digest(report)
    service_result = FundamentalEnterpriseResearchResultV1.model_validate(response)

    payload = _conditional_enterprise_value_artifact_payload(
        service_result=service_result, request=request, ticker="AAPL"
    )
    persisted = FinancialReportsArtifactData.model_validate_json(json.dumps(payload))
    assert persisted.fundamental_service is not None
    assert persisted.fundamental_service.quality_status == "provisional"
    assert (
        persisted.fundamental_service.service_result["report"][outcome_key] == outcome
    )

    with pytest.raises(FundamentalServiceFailure, match="explicit caller input"):
        _conditional_enterprise_value_artifact_payload(
            service_result=service_result, request=_request(), ticker="AAPL"
        )


@pytest.mark.parametrize("scenario_id", ["unknown", "baseline"])
def test_conditional_capital_abstention_requires_a_computed_ev_scenario(scenario_id):
    payload = _artifact_payload()
    artifact = payload["fundamental_service"]
    service_result = artifact["service_result"]
    report = service_result["report"]
    if scenario_id == "baseline":
        report["results"][0].update(status="abstained", enterprise_value=None, nodes=[])
    report["capital_scenario_abstention"] = {
        "assumptions": {
            "enterprise_scenario_id": scenario_id,
            "capital_fact_set_digest": "0" * 64,
            "measurement_date": "2026-03-31",
            "net_equity_adjustment": "0",
            "incremental_share_counts": ["0", "1"],
            "rationale": "Illustrative capital sensitivity.",
        },
        "issue_code": "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE",
    }
    digest = fundamental_json_digest(report)
    service_result["output_digest"] = digest
    artifact["output_digest"] = digest

    with pytest.raises(ValueError, match="unbound capital scenario abstention"):
        FundamentalEnterpriseResearchResultV1.model_validate(service_result)
    with pytest.raises(ValueError, match="unbound capital scenario abstention"):
        FinancialReportsArtifactData.model_validate_json(json.dumps(payload))


def test_conditional_enterprise_value_artifact_rejects_incomplete_claim_scope():
    payload = _artifact_payload()
    service_result = payload["fundamental_service"]["service_result"]
    service_result["report"]["unestablished_claims"] = []
    output_digest = fundamental_json_digest(service_result["report"])
    service_result["output_digest"] = output_digest
    payload["fundamental_service"]["output_digest"] = output_digest

    with pytest.raises(ValueError, match="unestablished claims"):
        FinancialReportsArtifactData.model_validate_json(json.dumps(payload))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda artifact: artifact.update(output_digest="0" * 64), "digest"),
        (lambda artifact: artifact.update(snapshot_id="snapshot-other"), "bindings"),
        (
            lambda artifact: artifact["service_result"]["report"]["results"][0][
                "nodes"
            ].append({"node_id": "per_share_value", "value": "1"}),
            "digest",
        ),
    ],
)
def test_conditional_artifact_rejects_mismatched_or_out_of_scope_values(
    mutate, message
):
    artifact = _artifact_payload()["fundamental_service"]
    mutate(artifact)

    with pytest.raises(ValueError, match=message):
        FinancialReportsArtifactData.model_validate_json(
            json.dumps(
                {
                    "financial_reports": [],
                    "fundamental_service": artifact,
                    "ticker": "AAPL",
                    "company_name": "Apple Inc.",
                    "model_type": "fcff_dcf",
                    "status": "done",
                }
            )
        )


class _ResearchRuntime:
    def __init__(self) -> None:
        self.saved: list[dict[str, object]] = []

    def build_valuation_error_update(self, error: str) -> dict[str, object]:
        return {"error": error}

    async def save_financial_reports(
        self,
        *,
        data: dict[str, object],
        produced_by: str,
        key_prefix: str | None = None,
    ) -> str:
        self.saved.append(
            {"data": data, "produced_by": produced_by, "key_prefix": key_prefix}
        )
        return "conditional-enterprise-artifact"


class _ResearchClient:
    def __init__(
        self, result: FundamentalEnterpriseResearchResultV1 | None = None
    ) -> None:
        self.result = result or _service_result()
        self.payload: dict[str, object] | None = None
        self.call_count = 0

    async def research_enterprise_value(self, input_payload, **_kwargs):
        self.call_count += 1
        self.payload = dict(input_payload)
        return self.result

    async def execute(self, *_args, **_kwargs):
        raise AssertionError("conditional EV must call the dedicated service route")


@pytest.mark.asyncio
@pytest.mark.parametrize("issuer_release", (False, True))
async def test_service_workflow_saves_conditional_ev_without_full_calculation(
    issuer_release,
):
    runtime = _ResearchRuntime()
    service_result = _service_result()
    request_payload = _request().model_dump(mode="json")
    expected_operating_snapshot_id = "snapshot-1"
    if issuer_release:
        response_payload = service_result.model_dump(mode="json")
        response_payload["report"]["operating_forecast"]["snapshot_id"] = (
            "issuer-operating-source-v1"
        )
        response_payload["output_digest"] = fundamental_json_digest(
            response_payload["report"]
        )
        service_result = FundamentalEnterpriseResearchResultV1.model_validate(
            response_payload
        )
        request_payload.update(
            {
                "issuer_operating_release_artifact_id": "issuer-release-v1",
                "issuer_operating_source_snapshot_id": ("issuer-operating-source-v1"),
            }
        )
        expected_operating_snapshot_id = "issuer-operating-source-v1"
    client = _ResearchClient(service_result)
    token = set_request_principal(
        InternalPrincipal(
            subject_id="caller-1",
            organization_id="org-1",
            membership_id="membership-1",
        )
    )
    try:
        result = await run_service_valuation_flow(
            runtime,
            {
                "company_profile": CompanyProfile(ticker="AAPL", name="Apple Inc."),
                "enterprise_research_request": request_payload,
            },
            client=client,
            clock=lambda: datetime.fromisoformat(
                _VALUATION_TIMESTAMP.replace("Z", "+00:00")
            ),
        )
    finally:
        reset_request_principal(token)

    assert client.call_count == 1
    assert client.payload is not None
    assert client.payload["ticker"] == "AAPL"
    assert client.payload["snapshot_id"] == "snapshot-1"
    assert client.payload.get("issuer_operating_source_snapshot_id") == (
        "issuer-operating-source-v1" if issuer_release else None
    )
    assert "facts" not in client.payload
    assert len(runtime.saved) == 1
    artifact = runtime.saved[0]["data"]
    projection = artifact["fundamental_service"]
    assert projection["projection_type"] == "conditional_enterprise_value"
    assert projection["identity"]["currency"] == "USD"
    assert projection["snapshot_id"] == expected_operating_snapshot_id
    assert projection["identity_binding_snapshot_id"] == "snapshot-1"
    assert result.update["fundamental_analysis"]["valuation_status"] == (
        "conditional_enterprise_value"
    )
    assert result.update["fundamental_analysis"]["quality_status"] == "provisional"
    assert result.update["workflow_activity_updates"]["calculation"] == "done"


@pytest.mark.parametrize("service_selection", ("baseline", "different", None))
def test_conditional_artifact_preserves_only_the_requested_sensitivity(
    service_selection,
):
    request = FundamentalEnterpriseResearchIntentV1.model_validate_json(
        json.dumps(
            {
                **_request().model_dump(mode="json"),
                "sensitivity_scenario_id": "baseline",
            }
        )
    )
    payload = _service_result().model_dump(mode="json")
    report = payload["report"]
    if service_selection is not None:
        report["sensitivity"] = {
            "scenario_id": service_selection,
            "input_digest": report["input_digest"],
            "model_version": "fcff_dcf-v2",
            "valuation_timestamp": _VALUATION_TIMESTAMP,
            "currency": "USD",
        }
    payload["output_digest"] = fundamental_json_digest(report)
    result = FundamentalEnterpriseResearchResultV1.model_validate(payload)
    if service_selection != "baseline":
        with pytest.raises(FundamentalServiceFailure, match="sensitivity"):
            _conditional_enterprise_value_artifact_payload(
                service_result=result, request=request, ticker="AAPL"
            )
        return
    artifact = FinancialReportsArtifactData.model_validate_json(
        json.dumps(
            _conditional_enterprise_value_artifact_payload(
                service_result=result, request=request, ticker="AAPL"
            )
        )
    )
    assert artifact.fundamental_service is not None
    saved = artifact.fundamental_service.service_result["report"]
    assert saved["sensitivity"] == report["sensitivity"]
