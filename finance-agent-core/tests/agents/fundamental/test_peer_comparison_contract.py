"""Frozen financial values with explicitly synthetic admission/publication refs."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from src.agents.fundamental.infrastructure.fundamental_service_client import (
    FundamentalServiceClientSettings,
    HttpFundamentalServiceClient,
)
from src.shared.artifacts.peer_comparison_contracts import (
    PeerComparisonV1,
    PeerReadRequestV1,
)
from src.shared.internal_services import InternalPrincipal

FIXTURE = Path(__file__).parents[4] / "contracts/fixtures/operating-peers.v1.json"


def test_service_peer_wire_roundtrips_and_preserves_each_company_period_value():
    peer = PeerComparisonV1.model_validate_json(FIXTURE.read_bytes())
    assert PeerComparisonV1.model_validate_json(peer.model_dump_json()) == peer
    assert {
        member.issuer_id for member in peer.cohort.members if member.kind == "included"
    } == {"0001318605", "0001874178"}
    assert len(peer.cells) == 12
    assert any(
        m.status == "not_applicable" and "non_positive_earnings" in m.reason_codes
        for m in peer.market_metrics
    )


@pytest.mark.parametrize(
    "mutation", ["value", "period", "issuer", "result_id", "required_cell"]
)
def test_peer_consumer_refuses_corruption_or_identity_mismatch(mutation):
    wire = json.loads(FIXTURE.read_text())
    if mutation == "value":
        wire["cells"][0]["value"] = "0"
    elif mutation == "period":
        wire["cells"][0]["period"]["start"] = "2022-02-01"
    elif mutation == "issuer":
        wire["companies"][0]["binding"]["scope"]["issuer_id"] = "0000320193"
    elif mutation == "result_id":
        wire["result_id"] = "0" * 64
    else:
        wire["cells"].pop()
    with pytest.raises(ValidationError):
        PeerComparisonV1.model_validate_json(json.dumps(wire))


@pytest.mark.asyncio
async def test_typed_peer_client_uses_real_transport_boundary_and_preserves_request_identity():
    peer = PeerComparisonV1.model_validate_json(FIXTURE.read_bytes())
    request = PeerReadRequestV1(
        result_id=peer.result_id, binding=peer.binding, cohort_id=peer.cohort.cohort_id
    )
    observed = []

    async def respond(http_request):
        body = json.loads(http_request.content)
        observed.append((http_request.url.path, body))
        return httpx.Response(
            200,
            json={
                "contract_version": "internal.v1",
                "schema_version": "fundamental.v1",
                "correlation_id": "peer-transport",
                "result": peer.model_dump(mode="json"),
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as transport:
        client = HttpFundamentalServiceClient(
            FundamentalServiceClientSettings(
                base_url="http://fundamental", service_token="peer-test-key"
            ),
            client=transport,
        )
        result = await client.read_peer_comparison(
            request,
            principal=InternalPrincipal(
                subject_id="reader", organization_id="org-1", membership_id="member-1"
            ),
            correlation_id="peer-transport",
            deadline_at=datetime.now(UTC) + timedelta(seconds=20),
        )
    assert result == peer
    assert observed[0][0] == "/v1/data/peer-comparisons"
    assert observed[0][1]["input"] == request.model_dump(mode="json")
    assert observed[0][1]["context"]["principal"]["organization_id"] == "org-1"
