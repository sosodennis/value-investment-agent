"""Prove the acceptance oracle rejects missing and misassigned required inputs."""

import copy
import importlib.util
from pathlib import Path

import pytest

from fundamental_service.peer_comparison import compare_operating_peers
from test_peer_comparison import FREEZE, peer_bundle

spec = importlib.util.spec_from_file_location(
    "verify_operating_peers",
    Path(__file__).parents[1] / "scripts/verify_operating_peer_comparison.py",
)
assert spec is not None and spec.loader is not None
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def control():
    return compare_operating_peers(peer_bundle()).model_dump(mode="json")


def test_oracle_checks_every_fixed_witness():
    report = verifier.verify_peer_result(control(), FREEZE)
    assert set(report["checked_witnesses"]) == {
        w["witness_id"] for w in FREEZE["required_witnesses"]
    }


def test_successful_target_beside_required_peer_error_is_not_success():
    result = control()
    result["companies"][1] = {"status": "failed", "code": "REQUEST_DEADLINE_EXCEEDED"}
    with pytest.raises((ValueError, KeyError)):
        verifier.verify_peer_result(result, FREEZE)


def test_same_count_swapped_issuer_values_and_identities_are_rejected():
    result = control()
    assert len(result["cells"]) == 12
    result["cells"][0]["value"], result["cells"][3]["value"] = (
        result["cells"][3]["value"],
        result["cells"][0]["value"],
    )
    with pytest.raises(ValueError, match="comparison value"):
        verifier.verify_peer_result(result, FREEZE)
    other = control()
    (
        other["companies"][0]["binding"]["scope"]["issuer_id"],
        other["companies"][1]["binding"]["scope"]["issuer_id"],
    ) = (
        other["companies"][1]["binding"]["scope"]["issuer_id"],
        other["companies"][0]["binding"]["scope"]["issuer_id"],
    )
    with pytest.raises(ValueError):
        verifier.verify_peer_result(other, FREEZE)


def test_same_count_market_period_swap_is_rejected():
    result = control()
    result["market_metrics"][0]["period"] = copy.deepcopy(
        result["market_metrics"][-1]["period"]
    )
    with pytest.raises(ValueError, match="market applicability"):
        verifier.verify_peer_result(result, FREEZE)
