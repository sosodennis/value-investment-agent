"""Frozen financial values with explicitly synthetic admission/publication refs."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.shared.artifacts.peer_comparison_contracts import PeerComparisonV1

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
