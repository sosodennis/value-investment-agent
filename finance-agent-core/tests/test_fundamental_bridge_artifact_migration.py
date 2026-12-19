from __future__ import annotations

import pytest

from src.shared.artifacts.fundamental_contracts import (
    FundamentalCapitalBridgeEvidenceV1,
)


def _bridge_payload(eligibility: str) -> dict[str, object]:
    assessed = eligibility != "not_evaluated"
    return {
        "contract_version": "equity-bridge.v1",
        "status": "complete",
        "valuation_eligibility": eligibility,
        **(
            {
                "eligibility_report": {
                    "contract_version": "fundamental.v1",
                    "status": "verified" if eligibility == "eligible" else "abstain",
                    "selected_model": "fcff_dcf" if eligibility == "eligible" else None,
                    "candidates": ["fcff_dcf"],
                    "missing_fields": [],
                    "forbidden_conditions": [],
                    "issue_codes": []
                    if eligibility == "eligible"
                    else ["INSUFFICIENT_QUALITY"],
                    "rationale": "Legacy assessment retained for compatibility.",
                },
                "eligibility_policy_id": "quality-policy-v1",
                "model_spec_digest": "a" * 64,
            }
            if assessed
            else {
                "eligibility_report": None,
                "eligibility_policy_id": None,
                "model_spec_digest": None,
            }
        ),
        "issuer_id": "0000000001",
        "security_id": "TEST",
        "currency": "USD",
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
        "profile_id": "fcff-valuation-requirements-v4",
        "profile_digest": "b" * 64,
        "preparation_profile_id": "industrial-v1",
        "preparation_profile_digest": "c" * 64,
        "snapshot_id": "snapshot-1",
        "snapshot_manifest_digest": "d" * 64,
        "data_release_manifest_digest": "e" * 64,
        "valuation_timestamp": "2026-12-15T00:00:00Z",
        "required_roles": ["cash_and_equivalents"],
        "supporting_roles": [],
        "roles": [
            {
                "role": "cash_and_equivalents",
                "calculation_path": "assumptions.capital_bridge.cash",
                "movement": "add",
                "status": "present",
                "value": "1",
                "unit": "USD",
                "currency": "USD",
                "fact_candidates": [],
                "assumption": {
                    "assumption_path": "assumptions.capital_bridge.cash",
                    "method": "approved_policy",
                    "transform_id": "cash-selection-v1",
                    "expression": "1",
                    "fact_ids": [],
                    "source_refs": [],
                    "policy_version": "policy-v1",
                    "as_of": "2026-12-15T00:00:00Z",
                },
                "issue_codes": [],
            }
        ],
        "supporting_status": "complete",
        "supporting_issue_codes": [],
        "supporting_missing_evidence": [],
        "issue_codes": [],
        "missing_evidence": [],
        "evidence_digest": "f" * 64,
        "input_digest": None,
    }


@pytest.mark.parametrize(
    ("eligibility", "expected_readiness"),
    [
        ("eligible", "refused"),
        ("not_eligible", "refused"),
        ("not_evaluated", "not_evaluated"),
    ],
)
def test_legacy_bridge_payloads_receive_safe_calculation_readiness_defaults(
    eligibility: str, expected_readiness: str
) -> None:
    payload = _bridge_payload(eligibility)
    parsed = FundamentalCapitalBridgeEvidenceV1.model_validate(payload)

    assert parsed.calculation_readiness == expected_readiness
    assert parsed.calculation_limitations == (
        ("CALCULATION_READINESS_UNAVAILABLE",) if eligibility != "not_evaluated" else ()
    )
