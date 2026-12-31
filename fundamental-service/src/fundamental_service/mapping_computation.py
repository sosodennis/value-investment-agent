"""Computational mapping identity; exact signed input identity is unchanged."""

from __future__ import annotations

import json
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, JsonValue

from .mapping_input_identity import MappingInputDigests
from .original_issuer import OriginalIssuerEvidenceV1
from .parser_action_contracts import Digest
from .serialization import canonical_bytes, sha256_digest


class _MappingComputationInput(Protocol):
    @property
    def original(self) -> OriginalIssuerEvidenceV1: ...

    def model_dump(
        self, *, mode: Literal["python"], exclude: set[str]
    ) -> dict[str, Any]: ...


class MappingComputationV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol: Literal["fundamental.mapping-computation.v1"] = (
        "fundamental.mapping-computation.v1"
    )
    policy_digest: Digest
    report_digest: Digest
    parameters: dict[str, JsonValue]


class MappingComputationIdentityV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    protocol: Literal["fundamental.mapping-computation-identity.v1"] = (
        "fundamental.mapping-computation-identity.v1"
    )
    digest: Digest


def mapping_computation(
    request: _MappingComputationInput,
    policy_digest: str,
    *,
    input_digests: MappingInputDigests | None = None,
) -> MappingComputationV1:
    """Name evaluated meaning; this fingerprint never authorizes any evidence.

    The separately signed exact input retains every source revision, raw action
    reference, issuer proof and execution coordinate. Only a full successful
    evaluation issues this nonauthorizing identity for approvals and abstentions.
    """
    fields = request.model_dump(
        mode="python", exclude={"original", "evidence_refs", "source_revision"}
    )
    original = request.original.model_dump(
        mode="python", exclude={"input_digest", "output_digest", "report"}
    )
    fields["original"] = original
    integrity = fields["integrity"]
    integrity["validation_evidence"] = tuple(
        v
        for v in integrity["validation_evidence"]
        if not v.startswith("sec-parser-action-")
    )
    parameters = json.loads(canonical_bytes(fields))
    identities = input_digests if input_digests is not None else MappingInputDigests()
    return MappingComputationV1(
        policy_digest=policy_digest,
        report_digest=identities.report_computation_digest(request.original.report),
        parameters=parameters,
    )


def mapping_computation_digest(
    request: _MappingComputationInput,
    policy_digest: str,
    *,
    input_digests: MappingInputDigests | None = None,
) -> str:
    return sha256_digest(
        mapping_computation(request, policy_digest, input_digests=input_digests)
    )
