"""Exercise the actual Service v3 result through Core's saved-read transport."""

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.statement_profiles import statement_executable_digest
from test_statement_cash import cash_original, cash_projection
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from src.shared.artifacts.annual_statement_contracts import (
    AnnualStatementsReadResponseV1,
)


def wire(tmp_path):
    original = cash_original(tmp_path)
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    statement = project_annual_statements(
        cash_projection(original, proof),
        executable_digest=statement_executable_digest(),
    )
    return {
        "contract_version": "fundamental.annual-statements.v1",
        "data_release_manifest_digest": "1" * 64,
        "statements": statement.model_dump(mode="json"),
    }


def test_actual_cash_wire_round_trips_without_changing_decimal_or_digest(tmp_path):
    payload = wire(tmp_path)
    decoded = AnnualStatementsReadResponseV1.model_validate(payload)
    assert canonical_bytes(decoded.model_dump(mode="json")) == canonical_bytes(payload)
    assert decoded.statements.cash_evidence[0].status == "proved"


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_scope",
        "missing_ref",
        "wrong_ref",
        "wrong_scope",
        "missing_proof",
        "wrong_issuer",
        "wrong_check_proof",
        "numeric_observation",
    ],
)
def test_v3_wire_rejects_broken_cash_membership_even_with_a_new_result_digest(
    tmp_path, mutation
):
    payload = wire(tmp_path)
    statement = payload["statements"]
    evidence = statement["candidate_evidence"][0]
    if mutation == "missing_scope":
        evidence.pop("cash_scope")
    elif mutation == "missing_ref":
        evidence.pop("cash_proof_ref")
    elif mutation == "wrong_ref":
        evidence["cash_proof_ref"]["observation_digest"] = "f" * 64
    elif mutation == "wrong_scope":
        evidence["cash_scope"] = {
            "kind": "activity",
            "activity": "investing",
            "discontinued_operations": "including",
        }
    elif mutation == "missing_proof":
        statement.pop("cash_evidence")
    elif mutation == "wrong_issuer":
        statement["cash_evidence"][0]["source"]["issuer_id"] = "0000000002"
    elif mutation == "numeric_observation":
        statement["cash_evidence"][0]["observations"][0]["value"] = 42
    else:
        next(
            check
            for check in statement["reconciliations"]
            if check.get("cash_evidence_digest")
        )["cash_evidence_digest"] = "e" * 64
    statement["statement_id"] = sha256_digest(
        {key: value for key, value in statement.items() if key != "statement_id"}
    )
    with pytest.raises(ValidationError):
        AnnualStatementsReadResponseV1.model_validate(payload)


def test_old_payload_preserves_its_saved_content_and_omits_new_fields():
    path = (
        Path(__file__).resolve().parents[2]
        / "contracts/fixtures/annual-statements.v1.json"
    )
    payload = json.loads(path.read_text())
    before = copy.deepcopy(payload)
    decoded = AnnualStatementsReadResponseV1.model_validate(payload)
    assert canonical_bytes(decoded.model_dump(mode="json")) == canonical_bytes(before)
    assert "cash_evidence" not in decoded.statements.model_dump(mode="json")
