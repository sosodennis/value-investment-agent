from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from fundamental_service.fiscal_projection_storage import (
    INPUT_STORAGE_ROLE,
    LEGACY_INPUT_ROLE,
    LEGACY_RESULT_ROLE,
    RESULT_STORAGE_ROLE,
    encode_projection_input,
    encode_projection_result,
    read_projection_input,
    read_projection_result,
)
from fundamental_service.fiscal_source_closure import (
    FiscalArtifactRead,
    FiscalClosureReadBudget,
    _bind_owned_closure_budget,
)
from fundamental_service.fiscal_statement_contracts import (
    FiscalProjectionInputV1,
    FiscalProjectionResultV1,
)
from fundamental_service.fiscal_statement_projection import project_fiscal_statements
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from test_fiscal_statement_projection import _case_input


def _check() -> None:
    pass


@pytest.fixture(scope="module")
def stored_input():
    value = _case_input("msft-historical")
    return value, encode_projection_input(value, check_deadline=_check)


@pytest.mark.parametrize(
    "case", ("aapl-historical", "aapl-current", "msft-historical", "msft-current")
)
def test_storage_preserves_complete_frozen_input_and_proof_order(case):
    value = _case_input(case)
    wire = canonical_bytes(encode_projection_input(value, check_deadline=_check))
    restored = read_projection_input(
        wire, role=INPUT_STORAGE_ROLE, check_deadline=_check
    )
    assert canonical_bytes(restored) == canonical_bytes(value)
    assert restored.basis_proofs == value.basis_proofs
    assert len(wire) < len(canonical_bytes(value))
    assert (
        read_projection_input(
            canonical_bytes(value), role=LEGACY_INPUT_ROLE, check_deadline=_check
        )
        == value
    )


@pytest.mark.parametrize(
    "damage", ("missing", "hash", "unused", "embedded", "noncanonical")
)
def test_storage_rejects_incomplete_or_changed_pool_bindings(stored_input, damage):
    _, stored = stored_input
    payload = json.loads(canonical_bytes(stored))
    key = next(iter(payload["filings"]))
    if damage == "missing":
        del payload["filings"][key]
    elif damage == "hash":
        payload["filings"][key]["primary_document_sha256"] = "0" * 64
    elif damage == "unused":
        extra = dict(payload["filings"][key], primary_document_sha256="0" * 64)
        payload["filings"][sha256_digest(extra)] = extra
    elif damage == "embedded":
        payload["input"]["basis_proofs"] = json.loads(
            canonical_bytes(_case_input("msft-historical"))
        )["basis_proofs"][:1]
    raw = canonical_bytes(payload) + (b"\n" if damage == "noncanonical" else b"")
    with pytest.raises(SnapshotError) as raised:
        read_projection_input(raw, role=INPUT_STORAGE_ROLE, check_deadline=_check)
    assert raised.value.code == "FISCAL_PROJECTION_INPUT_INVALID"


def test_storage_rejects_cross_version_roles_and_duplicate_json_fields(stored_input):
    value, stored = stored_input
    wire = canonical_bytes(stored)
    with pytest.raises(ValidationError):
        read_projection_input(wire, role=LEGACY_INPUT_ROLE, check_deadline=_check)
    with pytest.raises(ValidationError):
        read_projection_input(
            canonical_bytes(value), role=INPUT_STORAGE_ROLE, check_deadline=_check
        )
    with pytest.raises(SnapshotError):
        read_projection_input(wire, role="unowned-input", check_deadline=_check)
    with pytest.raises(SnapshotError):
        read_projection_input(
            wire[:-1] + b',"proofs":[]}', role=INPUT_STORAGE_ROLE, check_deadline=_check
        )


def test_storage_caps_expansion_before_accepting_large_decoded_graph(stored_input):
    _, stored = stored_input
    payload = json.loads(canonical_bytes(stored))
    payload["proofs"] = [payload["proofs"][0]] * 4096
    raw = canonical_bytes(payload)
    assert len(raw) < 8 * 1024 * 1024
    with pytest.raises(SnapshotError, match="expanded projection input exceeds"):
        read_projection_input(raw, role=INPUT_STORAGE_ROLE, check_deadline=_check)
    with pytest.raises(SnapshotError, match="stored projection input exceeds"):
        read_projection_input(
            b"x" * (8 * 1024 * 1024 + 1), role=INPUT_STORAGE_ROLE, check_deadline=_check
        )


def test_storage_does_not_turn_deadlines_into_financial_results(stored_input):
    value, stored = stored_input

    def expired() -> None:
        raise SnapshotError("REQUEST_DEADLINE_EXCEEDED", "test deadline")

    for operation in (
        lambda: encode_projection_input(value, check_deadline=expired),
        lambda: read_projection_input(
            canonical_bytes(stored), role=INPUT_STORAGE_ROLE, check_deadline=expired
        ),
    ):
        with pytest.raises(SnapshotError) as raised:
            operation()
        assert raised.value.code == "REQUEST_DEADLINE_EXCEEDED"


@pytest.mark.parametrize(
    "case", ("aapl-historical", "aapl-current", "msft-historical", "msft-current")
)
def test_result_storage_preserves_complete_projection_and_order(case):
    value = project_fiscal_statements(_case_input(case))
    raw = canonical_bytes(encode_projection_result(value, check_deadline=_check))
    restored = read_projection_result(
        raw, role=RESULT_STORAGE_ROLE, check_deadline=_check
    )
    assert canonical_bytes(restored) == canonical_bytes(value)
    assert restored.nodes == value.nodes
    assert len(raw) < len(canonical_bytes(value))
    assert (
        read_projection_result(
            canonical_bytes(value), role=LEGACY_RESULT_ROLE, check_deadline=_check
        )
        == value
    )


@pytest.fixture(scope="module")
def stored_result():
    value = project_fiscal_statements(_case_input("msft-historical"))
    return value, encode_projection_result(value, check_deadline=_check)


@pytest.mark.parametrize(
    "damage", ("missing", "hash", "unused", "slots", "embedded", "noncanonical")
)
def test_result_storage_rejects_changed_proof_bindings(stored_result, damage):
    value, stored = stored_result
    payload = json.loads(canonical_bytes(stored))
    key = next(iter(payload["filings"]))
    if damage == "missing":
        del payload["filings"][key]
    elif damage == "hash":
        payload["filings"][key]["primary_document_sha256"] = "0" * 64
    elif damage == "unused":
        extra = dict(payload["filings"][key], primary_document_sha256="0" * 64)
        payload["filings"][sha256_digest(extra)] = extra
    elif damage == "slots":
        payload["proofs"].pop()
    elif damage == "embedded":
        payload["result"]["quarter_nodes"] = json.loads(canonical_bytes(value))[
            "quarter_nodes"
        ]
    raw = canonical_bytes(payload) + (b"\n" if damage == "noncanonical" else b"")
    with pytest.raises(SnapshotError):
        read_projection_result(raw, role=RESULT_STORAGE_ROLE, check_deadline=_check)


def test_result_storage_rejects_wrong_role_and_honors_deadline(stored_result):
    value, stored = stored_result
    raw = canonical_bytes(stored)
    with pytest.raises(ValidationError):
        read_projection_result(raw, role=LEGACY_RESULT_ROLE, check_deadline=_check)
    with pytest.raises(ValidationError):
        read_projection_result(
            canonical_bytes(value), role=RESULT_STORAGE_ROLE, check_deadline=_check
        )
    with pytest.raises(SnapshotError):
        read_projection_result(raw, role=INPUT_STORAGE_ROLE, check_deadline=_check)

    def expired():
        raise SnapshotError("REQUEST_DEADLINE_EXCEEDED", "test deadline")

    for operation in (
        lambda: read_projection_result(
            raw, role=RESULT_STORAGE_ROLE, check_deadline=expired
        ),
        lambda: encode_projection_result(value, check_deadline=expired),
    ):
        with pytest.raises(SnapshotError) as raised:
            operation()
        assert raised.value.code == "REQUEST_DEADLINE_EXCEEDED"


def test_actual_failed_candidate_input_fits_existing_aggregate_losslessly(tmp_path):
    configured = os.getenv("ISSUE495_RECOVERY_ROOT")
    if not configured:
        pytest.skip("requires exact retained V6 candidate capacity evidence")
    root = Path(configured) / "isolated-restore/target-data/content"
    input_hash = "1eb49bec62b8f8b1f79c755eeef467ffb681c564f70180b22d2bdc9a8760a3ea"
    projection_hash = "7b979c84cf0c631c0c5165d9af3e40108438ea2556ea440fca88cfa8c006a063"
    original = (root / input_hash[:2] / (input_hash + ".json")).read_bytes()
    projection = (root / projection_hash[:2] / (projection_hash + ".json")).read_bytes()
    assert hashlib.sha256(original).hexdigest() == input_hash
    assert hashlib.sha256(projection).hexdigest() == projection_hash
    value = FiscalProjectionInputV1.model_validate_json(original)
    stored = encode_projection_input(value, check_deadline=_check)
    wire = canonical_bytes(stored)
    result = FiscalProjectionResultV1.model_validate_json(projection)
    result_wire = canonical_bytes(
        encode_projection_result(result, check_deadline=_check)
    )
    store = ArtifactStore(tmp_path)
    store.put_bytes_with_receipt("input", wire, media_type="application/json")
    store.put_bytes_with_receipt("result", result_wire, media_type="application/json")
    budget = FiscalClosureReadBudget()
    budget.consume(
        ("canonical", "other-observed-derived-bytes"), 5_361_195 - len(original)
    )
    with _bind_owned_closure_budget(budget):
        reader = FiscalArtifactRead(store, _check)
        restored = read_projection_input(
            reader.read("input"), role=INPUT_STORAGE_ROLE, check_deadline=_check
        )
        restored_result = read_projection_result(
            reader.read("result"), role=RESULT_STORAGE_ROLE, check_deadline=_check
        )
        assert canonical_bytes(restored_result) == projection
    assert canonical_bytes(restored) == original
    assert sum(budget._items.values()) < 8 * 1024 * 1024
