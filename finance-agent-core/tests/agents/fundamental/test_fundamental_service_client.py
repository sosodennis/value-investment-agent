from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from src.agents.fundamental.application.fundamental_service_port import (
    FundamentalServiceFailure,
)
from src.agents.fundamental.infrastructure.fundamental_service_client import (
    FundamentalServiceClientSettings,
    HttpFundamentalServiceClient,
)
from src.agents.fundamental.interface.fundamental_service_contracts import (
    FundamentalIdentityResolutionRequestV1,
)
from src.shared.artifacts.fundamental_contracts import (
    FundamentalCanonicalFactV1,
    fundamental_json_digest,
)
from src.shared.internal_services import InternalPrincipal


def _settings(*, max_attempts: int = 2) -> FundamentalServiceClientSettings:
    return FundamentalServiceClientSettings(
        base_url="https://fundamental.test",
        service_token="fundamental-token",
        timeout_seconds=1.0,
        max_attempts=max_attempts,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("matching_context", [True, False])
async def test_forward_review_transport_preserves_witness_and_preparation_binding(
    matching_context,
):
    witness = {
        "artifact_id": "forward-review-v1-" + "c" * 64,
        "content_hash": "c" * 64,
        "media_type": "application/json",
    }

    async def respond(request):
        envelope = json.loads(request.content)
        assert envelope["context"]["principal"]["subject_id"] == "subject-1"
        assert envelope["input"]["automatic_preparation_digest"] == "a" * 64
        return httpx.Response(
            200,
            json={
                "contract_version": "internal.v1",
                "schema_version": "fundamental.v1",
                "correlation_id": "corr-forward",
                "result": {
                    "contract_version": "fundamental.v1",
                    "status": "prepared",
                    "label": "forward-looking external evidence",
                    "policy_version": "forward-evidence-policy-v2",
                    "automatic_preparation_digest": ("a" if matching_context else "d")
                    * 64,
                    "claims": [
                        {
                            "claim_id": "claim-terminal",
                            "issuer_id": "0000320193",
                            "ticker": "AAPL",
                            "model_id": "fcff_dcf",
                            "metric": "terminal_growth",
                            "assumption_path": "assumptions.terminal_growth",
                            "value": "0.025",
                            "unit": "ratio",
                            "fiscal_period": "FY2027",
                            "period_type": "annual",
                            "period_end": "2027-09-30",
                            "extraction_method": "llm_from_source_passage",
                            "source": {
                                "source_id": "source-1",
                                "source_url": "https://issuer.test/guidance",
                                "publisher": "Issuer",
                                "source_type": "issuer_guidance",
                                "retained_passage": "Retained source passage for the terminal assumption",
                                "content_hash": "d" * 64,
                                "published_at": "2026-10-01T00:00:00Z",
                                "retrieved_at": "2026-11-01T00:00:00Z",
                                "license_status": "approved",
                                "license_reference": "issuer-terms",
                            },
                            "status": "accepted",
                            "issue_codes": [],
                            "exclusion_reasons": [],
                        }
                    ],
                    "accepted_claim_ids": ["claim-terminal"],
                    "excluded_claim_ids": [],
                    "issue_codes": [],
                    "budget": {},
                    "usage": {},
                    "reference_digest": "b" * 64,
                    "review_ref": witness,
                },
            },
        )

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    try:
        if matching_context:
            result = await client.review_forward_evidence(
                {"automatic_preparation_digest": "a" * 64},
                principal=_principal(),
                correlation_id="corr-forward",
                deadline_at=datetime.now(UTC) + timedelta(seconds=10),
            )
            assert result.review_ref.model_dump(mode="json") == witness
            assert str(result.claims[0].value) == "0.025"
            assert result.claims[0].metric == "terminal_growth"
        else:
            with pytest.raises(FundamentalServiceFailure) as error:
                await client.review_forward_evidence(
                    {"automatic_preparation_digest": "a" * 64},
                    principal=_principal(),
                    correlation_id="corr-forward",
                    deadline_at=datetime.now(UTC) + timedelta(seconds=10),
                )
            assert error.value.code == "UPSTREAM_MALFORMED"
    finally:
        await client.aclose()


def _principal() -> InternalPrincipal:
    return InternalPrincipal(
        subject_id="subject-1",
        organization_id="org-1",
        membership_id="membership-1",
    )


def _success(correlation_id: str) -> dict[str, object]:
    return {
        "contract_version": "internal.v1",
        "schema_version": "fundamental.v1",
        "correlation_id": correlation_id,
        "result": {"input_digest": "a" * 64, "quality_status": "verified"},
    }


def _facts_success(correlation_id: str) -> dict[str, object]:
    return {
        "contract_version": "internal.v1",
        "schema_version": "fundamental.v1",
        "correlation_id": correlation_id,
        "result": {
            "contract_version": "fundamental.v1",
            "snapshot_id": "snapshot-aapl-2025",
            "snapshot_manifest_digest": "a" * 64,
            "identity": {
                "issuer_id": "320193",
                "issuer_name": "Apple Inc.",
                "domicile": "US",
                "reporting_basis": "us-gaap",
                "security_id": "US0378331005",
                "share_class": "common",
                "currency": "USD",
            },
            "valuation_timestamp": "2026-01-15T00:00:00Z",
            "quality_status": "verified",
            "facts": [
                {
                    "contract_version": "fundamental.v1",
                    "fact_id": "fact-revenue-2025",
                    "issuer_id": "320193",
                    "concept": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
                    "normalized_field": "total_revenue",
                    "value": "100",
                    "unit": "USD",
                    "scale": 0,
                    "currency": "USD",
                    "period_start": "2024-10-01",
                    "period_end": "2025-09-27",
                    "context": {
                        "concept_qname": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
                        "period_type": "duration",
                        "start_date": "2024-10-01",
                        "end_date": "2025-09-27",
                        "unit_qname": "iso4217:USD",
                        "measure": "iso4217:USD",
                        "entity_scope": "320193",
                        "consolidation_scope": "consolidated",
                        "context_id": "D2025",
                    },
                    "as_of": "2025-09-27T00:00:00Z",
                    "available_at": "2025-11-01T00:00:00Z",
                    "captured_at": "2025-11-02T00:00:00Z",
                    "accession_number": "0000320193-25-000073",
                    "taxonomy_version": "us-gaap-2025",
                    "source": {
                        "source_url": "https://www.sec.gov/Archives/filing.xml",
                        "content_hash": "b" * 64,
                        "source_role": "filing",
                        "captured_at": "2025-11-02T00:00:00Z",
                        "available_at": "2025-11-01T00:00:00Z",
                        "filed_at": "2025-11-01T00:00:00Z",
                        "accession_number": "0000320193-25-000073",
                        "parser_version": "2.47.4",
                        "taxonomy_version": "us-gaap-2025",
                    },
                    "quality": "verified",
                    "mapping_decision_id": "mapping-revenue-v1",
                    "mapping_confidence": "high",
                    "rejected_candidate_reasons": [
                        {"candidate_id": "segment", "reason": "not consolidated"}
                    ],
                    "point_in_time_policy": "sec-pit-v1",
                }
            ],
        },
    }


def _identity_result() -> dict[str, object]:
    payload: dict[str, object] = {
        "ticker": "AAPL",
        "identity": {
            "issuer_id": "0000320193",
            "issuer_name": "Apple Inc.",
            "domicile": "US",
            "reporting_basis": "us-gaap",
            "security_id": "AAPL",
            "share_class": "AAPL",
            "currency": "USD",
        },
        "mapping_version": "sec-issuer-identity-v1",
        "source_evidence": [
            {
                "artifact_id": f"sec-identity-source-v1-{source_id}-" + "a" * 64,
                "source_id": source_id,
                "source_uri": source_uri,
                "content_hash": "a" * 64,
                "captured_at": "2026-11-07T00:00:00Z",
                "available_at": "2026-11-07T00:00:00Z",
                "media_type": "application/json",
                "byte_count": 1,
            }
            for source_id, source_uri in (
                (
                    "sec-company-tickers",
                    "https://www.sec.gov/files/company_tickers.json",
                ),
                (
                    "sec-submissions",
                    "https://data.sec.gov/submissions/CIK0000320193.json",
                ),
                (
                    "sec-companyfacts",
                    "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json",
                ),
            )
        ],
    }
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return {**payload, "resolution_digest": hashlib.sha256(canonical).hexdigest()}


def test_fact_projection_preserves_service_owned_accounting_evidence() -> None:
    fact = _facts_success("projection")["result"]["facts"][0]
    evidence = {
        "rule_set": {
            "protocol": "sec-accounting-role-v1",
            "policy_version": "synthetic-accounting-policy-v1",
            "raw_content_hash": "b" * 64,
            "parser_fact_digest": "c" * 64,
        },
        "period_rule": {
            "disposition": "derived",
            "components": [
                {"parsed_fact_digest": "d" * 64, "sign": 1},
                {"parsed_fact_digest": "e" * 64, "sign": -1},
            ],
        },
        "source_facts": [{"context_id": "original", "value": "120"}],
        "value": "100",
    }
    fact["accounting_evidence"] = evidence
    projected = FundamentalCanonicalFactV1.model_validate_json(json.dumps(fact))

    assert projected.accounting_evidence == evidence
    assert projected.model_dump(mode="json")["accounting_evidence"] == evidence
    assert projected.value == fact["value"]


@pytest.mark.asyncio
async def test_client_sends_signed_context_and_versioned_envelope() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    result = await client.execute(
        "validate",
        {
            "contract_version": "fundamental.v1",
            "assumptions": {"terminal_growth": "0.02"},
        },
        principal=_principal(),
        correlation_id="correlation-1",
        deadline_at=datetime.now(UTC) + timedelta(seconds=5),
    )

    assert result.correlation_id == "correlation-1"
    request = captured[0]
    assert request.url.path == "/v1/valuation/validate"
    assert request.headers["authorization"] == "Bearer fundamental-token"
    assert request.headers["x-request-id"] == "correlation-1"
    assert request.headers["x-organization-id"] == "org-1"
    body = json.loads(request.content)
    assert set(body) == {"context", "input"}
    assert body["context"]["contract_version"] == "internal.v1"
    assert body["context"]["audience"] == "fundamental-service"
    assert body["context"]["issuer"] == "finance-agent-core"
    assert body["context"]["signature"]
    assert body["input"]["assumptions"] == {"terminal_growth": "0.02"}
    await client.aclose()


@pytest.mark.asyncio
async def test_client_routes_policy_validation_to_its_versioned_endpoint() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    await client.execute(
        "validate_with_policy",
        {"contract_version": "fundamental.v1", "policy_id": "policy-v1"},
        principal=_principal(),
        correlation_id="correlation-policy-validation",
        deadline_at=datetime.now(UTC) + timedelta(seconds=5),
    )

    assert captured[0].url.path == "/v1/valuation/validate-with-policy"
    assert captured[0].method == "POST"
    await client.aclose()


@pytest.mark.asyncio
async def test_client_routes_prepared_valuation_override_to_service_endpoint() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    await client.execute(
        "override_prepared_valuation",
        {
            "contract_version": "fundamental.v1",
            "path": "assumptions.terminal_growth",
            "value": "0.03",
        },
        principal=_principal(),
        correlation_id="correlation-override",
        deadline_at=datetime.now(UTC) + timedelta(seconds=5),
    )

    assert captured[0].url.path == "/v1/valuation/prepare/override"
    assert captured[0].method == "POST"
    await client.aclose()


@pytest.mark.asyncio
async def test_client_calls_sec_ingestion_with_its_bounded_service_timeout() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    result = await client.execute(
        "ingest_sec_data",
        {"contract_version": "fundamental.v1", "ticker": "MSFT"},
        principal=_principal(),
        correlation_id="correlation-ingestion",
        deadline_at=datetime.now(UTC) + timedelta(seconds=180),
    )

    assert result.correlation_id == "correlation-ingestion"
    assert captured[0].url.path == "/v1/data/ingestions"
    assert captured[0].extensions["timeout"]["read"] == 120.0
    assert json.loads(captured[0].content)["input"]["ticker"] == "MSFT"
    await client.aclose()


@pytest.mark.asyncio
async def test_client_reads_typed_facts_from_the_immutable_snapshot_endpoint() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(
            200, json=_facts_success(body["context"]["correlation_id"])
        )

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    result = await client.read_facts(
        {
            "contract_version": "fundamental.v1",
            "snapshot_id": "snapshot-aapl-2025",
            "required_fields": ["total_revenue"],
        },
        principal=_principal(),
        correlation_id="correlation-facts",
        deadline_at=datetime.now(UTC) + timedelta(seconds=5),
    )

    assert captured[0].url.path == "/v1/data/facts"
    assert captured[0].method == "GET"
    assert result.snapshot_id == "snapshot-aapl-2025"
    assert result.snapshot_manifest_digest == "a" * 64
    assert result.identity.issuer_id == "320193"
    assert result.facts[0].fact_id == "fact-revenue-2025"
    assert result.facts[0].source.content_hash == "b" * 64
    await client.aclose()


@pytest.mark.asyncio
async def test_client_resolves_identity_with_typed_digest_bound_response() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                **_success(body["context"]["correlation_id"]),
                "result": _identity_result(),
            },
        )

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    result = await client.resolve_identity(
        FundamentalIdentityResolutionRequestV1(ticker=" aapl "),
        principal=_principal(),
        correlation_id="correlation-identity",
        deadline_at=datetime.now(UTC) + timedelta(seconds=180),
    )

    assert result.ticker == "AAPL"
    assert result.identity.issuer_id == "0000320193"
    assert result.resolution_digest
    assert captured[0].url.path == "/v1/identity/resolve"
    assert captured[0].extensions["timeout"]["read"] == 120.0
    assert json.loads(captured[0].content)["input"] == {"ticker": "AAPL"}
    await client.aclose()


@pytest.mark.asyncio
async def test_client_rejects_identity_response_with_changed_source_hash() -> None:
    invalid_result = _identity_result()
    invalid_result["source_evidence"][0]["content_hash"] = "b" * 64

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                **_success(body["context"]["correlation_id"]),
                "result": invalid_result,
            },
        )

    client = HttpFundamentalServiceClient(
        _settings(max_attempts=1),
        client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
    )

    with pytest.raises(FundamentalServiceFailure) as error:
        await client.resolve_identity(
            FundamentalIdentityResolutionRequestV1(ticker="AAPL"),
            principal=_principal(),
            correlation_id="correlation-identity-invalid",
            deadline_at=datetime.now(UTC) + timedelta(seconds=5),
        )

    assert error.value.code == "UPSTREAM_MALFORMED"
    await client.aclose()


@pytest.mark.asyncio
async def test_client_retries_retryable_service_error_before_deadline() -> None:
    attempts = 0

    def respond(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        body = json.loads(request.content)
        if attempts == 1:
            return httpx.Response(
                503,
                json={
                    "contract_version": "internal.v1",
                    "correlation_id": body["context"]["correlation_id"],
                    "error": {
                        "code": "source_unavailable",
                        "message": "retry",
                        "retryable": True,
                    },
                },
            )
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    client = HttpFundamentalServiceClient(
        _settings(), client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    result = await client.execute(
        "calculate",
        {},
        principal=_principal(),
        correlation_id="correlation-2",
        deadline_at=datetime.now(UTC) + timedelta(seconds=5),
    )

    assert result.result["quality_status"] == "verified"
    assert attempts == 2
    await client.aclose()


@pytest.mark.asyncio
async def test_client_rejects_malformed_response_and_expired_deadline() -> None:
    malformed = HttpFundamentalServiceClient(
        FundamentalServiceClientSettings(
            base_url="https://fundamental.test",
            service_token="fundamental-token",
            max_attempts=1,
        ),
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda _request: httpx.Response(200, json={"result": {}})
            )
        ),
    )
    with pytest.raises(FundamentalServiceFailure) as malformed_error:
        await malformed.execute(
            "calculate",
            {},
            principal=_principal(),
            correlation_id="correlation-3",
            deadline_at=datetime.now(UTC) + timedelta(seconds=5),
        )
    assert malformed_error.value.code == "UPSTREAM_MALFORMED"
    await malformed.aclose()

    expired = HttpFundamentalServiceClient(_settings(max_attempts=1))
    with pytest.raises(FundamentalServiceFailure) as deadline_error:
        await expired.execute(
            "calculate",
            {},
            principal=_principal(),
            correlation_id="correlation-4",
            deadline_at=datetime.now(UTC) - timedelta(seconds=1),
        )
    assert deadline_error.value.code == "DEADLINE_EXCEEDED"
    await expired.aclose()


def _active_release_response(correlation_id: str) -> dict[str, object]:
    return {
        **_success(correlation_id),
        "result": {
            "active": {
                "profile_id": "configured-release-v1",
                "manifest_digest": "b" * 64,
                "revision": 2,
                "activated_at": "2026-11-07T00:00:00Z",
            },
            "manifest": {
                "profile_id": "configured-release-v1",
                "manifest_digest": "b" * 64,
                "required_fields": ["revenue", "operating_income"],
                "service_owned_policy": {"conditional_capital": True},
            },
        },
    }


@pytest.mark.asyncio
async def test_active_release_read_uses_signed_get_and_empty_operation_input() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_active_release_response("correlation-release"))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as transport:
        client = HttpFundamentalServiceClient(_settings(), client=transport)
        release = await client.read_active_release(
            "configured-release-v1",
            principal=_principal(),
            correlation_id="correlation-release",
            deadline_at=datetime.now(UTC) + timedelta(seconds=10),
        )
    request = requests[0]
    assert request.method == "GET"
    assert request.url.path == "/v1/data/releases/configured-release-v1"
    payload = json.loads(request.content)
    assert payload["input"] == {}
    assert payload["context"]["principal"]["organization_id"] == "org-1"
    assert payload["context"]["correlation_id"] == "correlation-release"
    assert payload["context"]["signature"]
    assert request.headers["authorization"] == "Bearer fundamental-token"
    assert release.manifest.required_fields == ("revenue", "operating_income")
    assert release.automatic_model is None
    assert "automatic_model" not in release.model_dump(mode="json")


@pytest.mark.asyncio
async def test_active_release_read_retains_typed_automatic_model_binding() -> None:
    payload = _active_release_response("correlation-release")
    payload["result"]["automatic_model"] = {
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
    }
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    ) as transport:
        client = HttpFundamentalServiceClient(_settings(), client=transport)
        release = await client.read_active_release(
            "configured-release-v1",
            principal=_principal(),
            correlation_id="correlation-release",
            deadline_at=datetime.now(UTC) + timedelta(seconds=10),
        )
    assert release.automatic_model.model_id == "fcff_dcf"
    assert release.automatic_model.model_version == "fcff_dcf-v2"


def _enterprise_research_response(correlation_id: str) -> dict[str, object]:
    report: dict[str, object] = {
        "protocol": "conditional-enterprise-research-report-v1",
        "scope": "conditional_enterprise_value_only",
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
        "identity_binding_snapshot_id": "snapshot-1",
        "identity_binding_snapshot_manifest_digest": "f" * 64,
        "results": [
            {
                "scenario": {"scenario_id": "base"},
                "status": "provisional_conditional_enterprise_value",
                "enterprise_value": "75",
                "nodes": [{"node_id": "enterprise_value", "value": "75"}],
            }
        ],
    }
    return {
        "contract_version": "internal.v1",
        "schema_version": "fundamental.v1",
        "correlation_id": correlation_id,
        "result": {
            "contract_version": "fundamental.v1",
            "report": report,
            "output_digest": fundamental_json_digest(report),
        },
    }


@pytest.mark.asyncio
async def test_enterprise_research_uses_typed_route_and_preserves_signed_context() -> (
    None
):
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200, json=_enterprise_research_response("correlation-enterprise")
        )

    input_payload = {
        "contract_version": "fundamental.v1",
        "snapshot_id": "snapshot-aapl-2025",
        "ticker": "AAPL",
        "scenarios": [{"scenario_id": "base"}],
    }
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as transport:
        client = HttpFundamentalServiceClient(_settings(), client=transport)
        result = await client.research_enterprise_value(
            input_payload,
            principal=_principal(),
            correlation_id="correlation-enterprise",
            deadline_at=datetime.now(UTC) + timedelta(seconds=10),
        )

    request = requests[0]
    payload = json.loads(request.content)
    assert request.method == "POST"
    assert request.url.path == "/v1/valuation/enterprise-research"
    assert payload["input"] == input_payload
    assert payload["context"]["principal"]["organization_id"] == "org-1"
    assert payload["context"]["correlation_id"] == "correlation-enterprise"
    assert payload["context"]["signature"]
    assert request.headers["authorization"] == "Bearer fundamental-token"
    assert result.report["scope"] == "conditional_enterprise_value_only"


@pytest.mark.asyncio
async def test_enterprise_research_rejects_equity_nodes_at_transport_boundary() -> None:
    payload = _enterprise_research_response("correlation-enterprise")
    result = payload["result"]
    report = result["report"]
    report["results"][0]["nodes"] = [{"node_id": "per_share_value", "value": "1"}]
    result["output_digest"] = fundamental_json_digest(report)
    client = HttpFundamentalServiceClient(
        _settings(),
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
        ),
    )
    try:
        with pytest.raises(FundamentalServiceFailure) as error:
            await client.research_enterprise_value(
                {"contract_version": "fundamental.v1"},
                principal=_principal(),
                correlation_id="correlation-enterprise",
                deadline_at=datetime.now(UTC) + timedelta(seconds=10),
            )
    finally:
        await client.aclose()
    assert error.value.code == "UPSTREAM_MALFORMED"


@pytest.mark.asyncio
async def test_enterprise_research_requires_identity_snapshot_binding() -> None:
    payload = _enterprise_research_response("correlation-enterprise")
    result = payload["result"]
    report = result["report"]
    del report["identity_binding_snapshot_manifest_digest"]
    result["output_digest"] = fundamental_json_digest(report)
    client = HttpFundamentalServiceClient(
        _settings(),
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
        ),
    )
    try:
        with pytest.raises(FundamentalServiceFailure) as error:
            await client.research_enterprise_value(
                {"contract_version": "fundamental.v1"},
                principal=_principal(),
                correlation_id="correlation-enterprise",
                deadline_at=datetime.now(UTC) + timedelta(seconds=10),
            )
    finally:
        await client.aclose()
    assert error.value.code == "UPSTREAM_MALFORMED"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "binding",
    [
        {},
        {"model_id": "ddm", "model_version": "ddm-v1"},
        {"model_id": "fcff_dcf", "model_version": ""},
        {"model_id": "fcff_dcf", "model_version": "   "},
        {"model_id": "fcff_dcf", "model_version": 2},
        {"model_id": "fcff_dcf", "model_version": "fcff_dcf-v2", "fallback": True},
    ],
)
async def test_active_release_read_rejects_malformed_automatic_model_binding(binding):
    payload = _active_release_response("correlation-release")
    payload["result"]["automatic_model"] = binding
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    ) as transport:
        client = HttpFundamentalServiceClient(_settings(), client=transport)
        with pytest.raises(FundamentalServiceFailure) as error:
            await client.read_active_release(
                "configured-release-v1",
                principal=_principal(),
                correlation_id="correlation-release",
                deadline_at=datetime.now(UTC) + timedelta(seconds=10),
            )
    assert error.value.code == "UPSTREAM_MALFORMED"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "changed",
    [
        "pointer_profile",
        "pointer_digest",
        "requested_profile",
        "missing_fields",
        "duplicate_fields",
    ],
)
async def test_active_release_read_rejects_malformed_or_differently_bound_metadata(
    changed: str,
) -> None:
    payload = _active_release_response("correlation-release")
    result = payload["result"]
    if changed == "pointer_profile":
        result["active"]["profile_id"] = "wrong-profile"
    elif changed == "pointer_digest":
        result["active"]["manifest_digest"] = "c" * 64
    elif changed == "requested_profile":
        result["active"]["profile_id"] = result["manifest"]["profile_id"] = (
            "wrong-profile"
        )
    elif changed == "missing_fields":
        result["manifest"]["required_fields"] = []
    else:
        result["manifest"]["required_fields"] = ["revenue", "revenue"]
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    ) as transport:
        client = HttpFundamentalServiceClient(_settings(), client=transport)
        with pytest.raises(FundamentalServiceFailure) as error:
            await client.read_active_release(
                "configured-release-v1",
                principal=_principal(),
                correlation_id="correlation-release",
                deadline_at=datetime.now(UTC) + timedelta(seconds=10),
            )
    assert error.value.code == (
        "RELEASE_PROFILE_MISMATCH"
        if changed == "requested_profile"
        else "UPSTREAM_MALFORMED"
    )


def test_release_selector_environment_requires_a_complete_valid_tuple(
    monkeypatch,
) -> None:
    from pydantic import ValidationError

    from src.agents.fundamental.infrastructure.fundamental_service_client import (
        load_fundamental_release_selector,
    )

    for name in (
        "FUNDAMENTAL_DATA_RELEASE_PROFILE_ID",
        "FUNDAMENTAL_COVERAGE_PROFILE",
        "FUNDAMENTAL_SOURCE_SELECTION_POLICY",
    ):
        monkeypatch.delenv(name, raising=False)
    assert load_fundamental_release_selector() is None
    monkeypatch.setenv("FUNDAMENTAL_DATA_RELEASE_PROFILE_ID", "configured-release-v1")
    with pytest.raises(ValidationError):
        load_fundamental_release_selector()
    monkeypatch.setenv("FUNDAMENTAL_COVERAGE_PROFILE", "automatic-fcff-v1")
    monkeypatch.setenv("FUNDAMENTAL_SOURCE_SELECTION_POLICY", "pit-v1")
    selector = load_fundamental_release_selector()
    assert selector.profile_id == "configured-release-v1"

    namespaced_profile = "annual-statements:" + "a" * 64
    monkeypatch.setenv("FUNDAMENTAL_DATA_RELEASE_PROFILE_ID", namespaced_profile)
    selector = load_fundamental_release_selector()
    assert selector.profile_id == namespaced_profile

    monkeypatch.setenv("FUNDAMENTAL_DATA_RELEASE_PROFILE_ID", "../another-profile")
    with pytest.raises(ValidationError):
        load_fundamental_release_selector()

    monkeypatch.setenv(
        "FUNDAMENTAL_DATA_RELEASE_PROFILE_ID",
        "annual-statements:first:second",
    )
    with pytest.raises(ValidationError):
        load_fundamental_release_selector()

    monkeypatch.setenv(
        "FUNDAMENTAL_DATA_RELEASE_PROFILE_ID",
        "a" * 64 + ":" + "b" * 64,
    )
    with pytest.raises(ValidationError):
        load_fundamental_release_selector()


@pytest.mark.asyncio
async def test_timing_v2_caller_preserves_shorter_parent_deadline() -> None:
    captured: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        body = json.loads(request.content)
        return httpx.Response(200, json=_success(body["context"]["correlation_id"]))

    settings = FundamentalServiceClientSettings(
        base_url="https://fundamental.test",
        service_token="fundamental-token",
        timeout_seconds=20.0,
        max_attempts=1,
    )
    client = HttpFundamentalServiceClient(
        settings, client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    parent_deadline = datetime.now(UTC) + timedelta(seconds=2)
    try:
        await client.execute(
            "validate",
            {
                "contract_version": "fundamental.v1",
                "assumptions": {"terminal_growth": "0.02"},
            },
            principal=_principal(),
            correlation_id="timing-v2-shorter-parent",
            deadline_at=parent_deadline,
        )
    finally:
        await client.aclose()
    assert len(captured) == 1
    assert 0 < captured[0].extensions["timeout"]["read"] <= 2
    context = json.loads(captured[0].content)["context"]
    assert datetime.fromisoformat(context["deadline_at"].replace("Z", "+00:00")) == (
        parent_deadline
    )
