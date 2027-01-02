from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Iterator
from typing import Literal

from pydantic import AwareDatetime, ConfigDict, Field

from .contracts import StrictModel
from .data_releases import ArtifactRefV1
from .fiscal_classification_contracts import Digest
from .fiscal_statement_contracts import (
    FiscalBasisFilingV1,
    FiscalBasisObservationV1,
    FiscalComparativePairV1,
    FiscalDurationPeriodV1,
    FiscalProjectionInputV1,
    FiscalProjectionResultV1,
    FiscalRevisionBasisProofV1,
    FiscalRevisionBridgeV1,
    FiscalValueNodeV1,
)
from .serialization import (
    canonical_array_parts,
    canonical_bytes,
    canonical_object_parts,
)
from .source_errors import SnapshotError

_MAXIMUM_BYTES = 8 * 1024 * 1024
_MAXIMUM_ENTRIES = 4096
INPUT_STORAGE_ROLE = "fiscal-statement-projection-input-v2"
LEGACY_INPUT_ROLE = "fiscal-statement-projection-input-v1"
RESULT_STORAGE_ROLE = "fiscal-statement-projection-v2"
LEGACY_RESULT_ROLE = "fiscal-statement-projection-v1"


def _invalid(message: str) -> SnapshotError:
    return SnapshotError("FISCAL_PROJECTION_INPUT_INVALID", message)


class _StoredBasisProofV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-revision-basis.v1"]
    row_id: str
    period: FiscalDurationPeriodV1
    observation_refs: tuple[Digest, ...] = Field(
        min_length=1, max_length=_MAXIMUM_ENTRIES
    )
    filing_refs: tuple[Digest, ...] = Field(min_length=1, max_length=_MAXIMUM_ENTRIES)
    comparative_pairs: tuple[FiscalComparativePairV1, ...] = ()
    revision_bridges: tuple[FiscalRevisionBridgeV1, ...] = ()
    intermediate_published_revisions: tuple[str, ...] = ()
    component_period_digests: tuple[Digest, ...] = ()
    source_revision: str
    cutoff_at: AwareDatetime
    public_available_at: AwareDatetime
    review_evidence_ref: ArtifactRefV1


class FiscalProjectionInputStorageV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-projection-input-storage.v2"] = (
        "fundamental.fiscal-projection-input-storage.v2"
    )
    input: FiscalProjectionInputV1
    filings: dict[Digest, FiscalBasisFilingV1] = Field(max_length=_MAXIMUM_ENTRIES)
    observations: dict[Digest, FiscalBasisObservationV1] = Field(
        max_length=_MAXIMUM_ENTRIES
    )
    proofs: tuple[_StoredBasisProofV2, ...] = Field(max_length=_MAXIMUM_ENTRIES)


class FiscalProjectionResultStorageV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-projection-result-storage.v2"] = (
        "fundamental.fiscal-projection-result-storage.v2"
    )
    result: FiscalProjectionResultV1
    filings: dict[Digest, FiscalBasisFilingV1] = Field(max_length=_MAXIMUM_ENTRIES)
    observations: dict[Digest, FiscalBasisObservationV1] = Field(
        max_length=_MAXIMUM_ENTRIES
    )
    proofs: tuple[_StoredBasisProofV2 | None, ...] = Field(max_length=_MAXIMUM_ENTRIES)


def _store_proof(
    proof: FiscalRevisionBasisProofV1,
    filings: dict[str, FiscalBasisFilingV1],
    observations: dict[str, FiscalBasisObservationV1],
    check_deadline: Callable[[], object],
) -> _StoredBasisProofV2:
    check_deadline()
    filing_refs = []
    observation_refs = []
    for filing in proof.filings:
        check_deadline()
        digest = hashlib.sha256(canonical_bytes(filing)).hexdigest()
        if filings.setdefault(digest, filing) != filing:
            raise _invalid("filing pool commitment conflicts")
        filing_refs.append(digest)
    for observation in proof.observations:
        check_deadline()
        digest = hashlib.sha256(canonical_bytes(observation)).hexdigest()
        if observations.setdefault(digest, observation) != observation:
            raise _invalid("observation pool commitment conflicts")
        observation_refs.append(digest)
    return _StoredBasisProofV2.model_validate_json(
        canonical_bytes(
            proof.model_dump(mode="json", exclude={"filings", "observations"})
            | {"filing_refs": filing_refs, "observation_refs": observation_refs}
        )
    )


def encode_projection_input(
    value: FiscalProjectionInputV1, *, check_deadline: Callable[[], object]
) -> FiscalProjectionInputStorageV2:
    check_deadline()
    filings: dict[str, FiscalBasisFilingV1] = {}
    observations: dict[str, FiscalBasisObservationV1] = {}
    proofs = tuple(
        _store_proof(proof, filings, observations, check_deadline)
        for proof in value.basis_proofs
    )
    stored = FiscalProjectionInputStorageV2(
        input=value.model_copy(update={"basis_proofs": ()}),
        filings=filings,
        observations=observations,
        proofs=proofs,
    )
    raw = canonical_bytes(stored)
    if len(raw) > _MAXIMUM_BYTES:
        raise _invalid("stored projection input exceeds its byte bound")
    if _expand(stored, check_deadline=check_deadline) != canonical_bytes(value):
        raise _invalid("stored projection input differs from its complete input")
    check_deadline()
    return stored


def _expand_proofs(
    proofs: tuple[_StoredBasisProofV2 | None, ...],
    filings: dict[str, FiscalBasisFilingV1],
    observations: dict[str, FiscalBasisObservationV1],
    check_deadline: Callable[[], object],
) -> tuple[bytes, ...]:
    check_deadline()
    filing_bytes = {key: canonical_bytes(value) for key, value in filings.items()}
    observation_bytes = {
        key: canonical_bytes(value) for key, value in observations.items()
    }
    for pool in (filing_bytes, observation_bytes):
        for digest, raw in pool.items():
            check_deadline()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise _invalid("projection input pool hash differs")
    used_filings: set[str] = set()
    used_observations: set[str] = set()

    def references(
        keys: tuple[str, ...], pool: dict[str, bytes], used: set[str]
    ) -> Iterator[bytes]:
        for key in keys:
            check_deadline()
            if key not in pool:
                raise _invalid("projection input pool reference is missing")
            used.add(key)
            yield pool[key]

    expanded_proofs = []
    remaining = _MAXIMUM_BYTES
    for proof in proofs:
        check_deadline()
        if proof is None:
            parts: Iterable[bytes] = (b"null",)
        else:
            parts = canonical_object_parts(
                proof.model_dump(
                    mode="python", exclude={"filing_refs", "observation_refs"}
                ),
                {
                    "filings": canonical_array_parts(
                        references(proof.filing_refs, filing_bytes, used_filings)
                    ),
                    "observations": canonical_array_parts(
                        references(
                            proof.observation_refs, observation_bytes, used_observations
                        )
                    ),
                },
            )
        expanded = _bounded(parts, remaining, check_deadline)
        remaining -= len(expanded)
        expanded_proofs.append(expanded)
    if (
        used_filings != filing_bytes.keys()
        or used_observations != observation_bytes.keys()
    ):
        raise _invalid("projection input contains an unused pool entry")
    check_deadline()
    return tuple(expanded_proofs)


def _bounded(
    parts: Iterable[bytes], maximum: int, check_deadline: Callable[[], object]
) -> bytes:
    expanded = bytearray()
    for part in parts:
        check_deadline()
        if len(expanded) + len(part) > maximum:
            raise _invalid("expanded projection input exceeds its byte bound")
        expanded.extend(part)
    check_deadline()
    return bytes(expanded)


def _expand(
    stored: FiscalProjectionInputStorageV2, *, check_deadline: Callable[[], object]
) -> bytes:
    if stored.input.basis_proofs:
        raise _invalid("stored input must contain only pooled basis proofs")
    proofs = _expand_proofs(
        stored.proofs, stored.filings, stored.observations, check_deadline
    )
    return _bounded(
        canonical_object_parts(
            stored.input.model_dump(mode="python", exclude={"basis_proofs"}),
            {"basis_proofs": canonical_array_parts(proofs)},
        ),
        _MAXIMUM_BYTES,
        check_deadline,
    )


def read_projection_input(
    raw: bytes, *, role: str, check_deadline: Callable[[], object]
) -> FiscalProjectionInputV1:
    check_deadline()
    if len(raw) > _MAXIMUM_BYTES:
        raise _invalid("stored projection input exceeds its byte bound")
    if role == LEGACY_INPUT_ROLE:
        value = FiscalProjectionInputV1.model_validate_json(raw)
        if canonical_bytes(value) != raw:
            raise _invalid("projection input differs from canonical JSON")
    elif role == INPUT_STORAGE_ROLE:
        stored = FiscalProjectionInputStorageV2.model_validate_json(raw)
        if canonical_bytes(stored) != raw:
            raise _invalid("stored projection input differs from canonical JSON")
        value = FiscalProjectionInputV1.model_validate_json(
            _expand(stored, check_deadline=check_deadline)
        )
    else:
        raise _invalid("projection input storage role is unsupported")
    check_deadline()
    return value


def encode_projection_result(
    value: FiscalProjectionResultV1, *, check_deadline: Callable[[], object]
) -> FiscalProjectionResultStorageV2:
    check_deadline()
    filings: dict[str, FiscalBasisFilingV1] = {}
    observations: dict[str, FiscalBasisObservationV1] = {}
    proofs = tuple(
        _store_proof(node.revision_basis_proof, filings, observations, check_deadline)
        if node.revision_basis_proof is not None
        else None
        for node in value.nodes
    )
    stripped = value.model_copy(
        update={
            "quarter_nodes": tuple(
                node.model_copy(update={"revision_basis_proof": None})
                for node in value.quarter_nodes
            ),
            "ttm_nodes": tuple(
                node.model_copy(update={"revision_basis_proof": None})
                for node in value.ttm_nodes
            ),
        }
    )
    stored = FiscalProjectionResultStorageV2(
        result=stripped, filings=filings, observations=observations, proofs=proofs
    )
    if len(canonical_bytes(stored)) > _MAXIMUM_BYTES:
        raise _invalid("stored projection result exceeds its byte bound")
    if _expand_result(stored, check_deadline=check_deadline) != canonical_bytes(value):
        raise _invalid("stored projection result differs from its complete result")
    check_deadline()
    return stored


def _expand_result(
    stored: FiscalProjectionResultStorageV2, *, check_deadline: Callable[[], object]
) -> bytes:
    check_deadline()
    if len(stored.proofs) != len(stored.result.nodes) or any(
        node.revision_basis_proof is not None for node in stored.result.nodes
    ):
        raise _invalid("stored projection result proof slots differ")
    proofs = iter(
        _expand_proofs(
            stored.proofs, stored.filings, stored.observations, check_deadline
        )
    )

    def nodes(values: tuple[FiscalValueNodeV1, ...]) -> Iterator[bytes]:
        yield b"["
        for index, node in enumerate(values):
            check_deadline()
            if index:
                yield b","
            yield from canonical_object_parts(
                node.model_dump(mode="python", exclude={"revision_basis_proof"}),
                {"revision_basis_proof": (next(proofs),)},
            )
        yield b"]"

    return _bounded(
        canonical_object_parts(
            stored.result.model_dump(
                mode="python", exclude={"quarter_nodes", "ttm_nodes"}
            ),
            {
                "quarter_nodes": nodes(stored.result.quarter_nodes),
                "ttm_nodes": nodes(stored.result.ttm_nodes),
            },
        ),
        _MAXIMUM_BYTES,
        check_deadline,
    )


def read_projection_result(
    raw: bytes, *, role: str, check_deadline: Callable[[], object]
) -> FiscalProjectionResultV1:
    check_deadline()
    if len(raw) > _MAXIMUM_BYTES:
        raise _invalid("stored projection result exceeds its byte bound")
    if role == LEGACY_RESULT_ROLE:
        value = FiscalProjectionResultV1.model_validate_json(raw)
        if canonical_bytes(value) != raw:
            raise _invalid("projection result differs from canonical JSON")
    elif role == RESULT_STORAGE_ROLE:
        stored = FiscalProjectionResultStorageV2.model_validate_json(raw)
        if canonical_bytes(stored) != raw:
            raise _invalid("stored projection result differs from canonical JSON")
        value = FiscalProjectionResultV1.model_validate_json(
            _expand_result(stored, check_deadline=check_deadline)
        )
    else:
        raise _invalid("projection result storage role is unsupported")
    check_deadline()
    return value
