from __future__ import annotations

import json
from pydantic import ValidationError
import pytest

from fundamental_service.serialization import sha256_digest
from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.statement_cash_contracts import (
    StatementCashProvedV1,
    StatementCashRefusedV2,
)
from fundamental_service.statement_contracts import (
    AnnualStatementsV1,
    StatementProjectionInputV1,
)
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


@pytest.mark.parametrize("version", (1, 2, 3, 4))
@pytest.mark.parametrize("status", ("proved", "refused"))
def test_service_and_core_result_guard_v2_cash_policy_after_rehash(
    tmp_path, version, status
):
    from src.shared.artifacts.annual_statement_contracts import (
        AnnualStatementsV1 as CoreAnnualStatementsV1,
    )

    original = cash_original(tmp_path)
    v1_proof = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    assert isinstance(v1_proof, StatementCashProvedV1)
    request = cash_projection(original, v1_proof)
    result = project_annual_statements(
        request, executable_digest=request.profile.executable_digest
    )
    payload = result.model_dump(mode="json")
    payload["profile"] = annual_statement_profile(
        executable_digest=request.profile.executable_digest,
        profile_id=f"us-gaap-nonfinancial-annual-v{version}",
    ).model_dump(mode="json")
    v2_evidence = (
        _v2_proof(tmp_path)
        if status == "proved"
        else StatementCashRefusedV2(
            source=v1_proof.source, issue_codes=("TEST_REFUSAL",)
        )
    )
    payload["cash_evidence"] = [v2_evidence.model_dump(mode="json")]
    payload["candidate_evidence"] = []
    payload["tables"] = []
    payload["reconciliations"] = []
    payload["statement_id"] = sha256_digest(
        {key: value for key, value in payload.items() if key != "statement_id"}
    )
    wire = json.dumps(payload)

    if version == 4:
        assert AnnualStatementsV1.model_validate_json(wire).profile.profile_id.endswith(
            "v4"
        )
        assert CoreAnnualStatementsV1.model_validate_json(
            wire
        ).profile.profile_id.endswith("v4")
    else:
        for model in (AnnualStatementsV1, CoreAnnualStatementsV1):
            with pytest.raises(
                ValidationError, match="STATEMENT_CASH_POLICY_PROFILE_MISMATCH"
            ):
                model.model_validate_json(wire)
