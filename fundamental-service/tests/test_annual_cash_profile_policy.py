from __future__ import annotations

from pydantic import ValidationError
import pytest

from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_cash_contracts import StatementCashProvedV1
from fundamental_service.statement_contracts import StatementProjectionInputV1
from fundamental_service.statement_profiles import annual_statement_profile
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from test_statement_cash import cash_original, cash_projection
from test_statement_cash_contracts_v2 import _v2_proof


@pytest.mark.parametrize(
    "profile_id",
    (
        "us-gaap-nonfinancial-annual-v1",
        "us-gaap-nonfinancial-annual-v2",
        "us-gaap-nonfinancial-annual-v3",
    ),
)
def test_old_profiles_reject_v2_cash_proof(tmp_path, profile_id):
    original = cash_original(tmp_path)
    v1_proof = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    assert isinstance(v1_proof, StatementCashProvedV1)
    request = cash_projection(original, v1_proof)
    v2_proof = _v2_proof(tmp_path)
    proof_digest = sha256_digest(v2_proof)
    facts = tuple(
        item.model_copy(
            update={
                "cash_proof_ref": item.cash_proof_ref.model_copy(
                    update={"proof_digest": proof_digest}
                )
            }
        )
        if item.cash_proof_ref is not None
        else item
        for item in request.facts
    )
    profile = annual_statement_profile(
        executable_digest=request.profile.executable_digest,
        profile_id=profile_id,
    )
    payload = request.model_dump()
    payload.update(profile=profile, facts=facts, cash_evidence=(v2_proof,))

    with pytest.raises(ValidationError, match="STATEMENT_CASH_POLICY_PROFILE_MISMATCH"):
        StatementProjectionInputV1.model_validate(payload)


def test_v4_accepts_v2_cash_proof_with_exact_profile_policy(tmp_path):
    original = cash_original(tmp_path)
    v1_proof = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    assert isinstance(v1_proof, StatementCashProvedV1)
    request = cash_projection(original, v1_proof)
    v2_proof = _v2_proof(tmp_path)
    proof_digest = sha256_digest(v2_proof)
    facts = tuple(
        item.model_copy(
            update={
                "cash_proof_ref": item.cash_proof_ref.model_copy(
                    update={"proof_digest": proof_digest}
                )
            }
        )
        if item.cash_proof_ref is not None
        else item
        for item in request.facts
    )
    profile = annual_statement_profile(
        executable_digest=request.profile.executable_digest,
        profile_id="us-gaap-nonfinancial-annual-v4",
    )
    payload = request.model_dump()
    payload.update(profile=profile, facts=facts, cash_evidence=(v2_proof,))

    validated = StatementProjectionInputV1.model_validate(payload)
    assert validated.profile.cash_policy == "source-primary-cash-relations-v2"
