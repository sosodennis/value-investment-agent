from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

from .fiscal_admission_history import FiscalHistoryHeadV1
from .replay import ArtifactRecordV1

from pydantic import AwareDatetime, ConfigDict, Field, model_validator

from .contracts import QualityStatus, StrictModel
from .data_releases import ArtifactRefV1
from .fiscal_statement_contracts import FiscalObservationV1
from .fiscal_validation_contracts import (
    FiscalValidationPinV1,
    FiscalValidationRuntimeV1,
)
from .history_recovery_contracts import FiscalIssuanceContextV1
from .serialization import canonical_bytes, sha256_digest
from .statement_contracts import StatementScopeV1

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


@dataclass(frozen=True)
class FiscalSourceDocumentObservation:
    source_validation_ref: ArtifactRefV1
    primary_document_url: str
    primary_document_sha256: Digest
    archive_member_sha256: Digest


class FiscalSourceUseScopeV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-source-use-scope.v1"] = (
        "fundamental.fiscal-source-use-scope.v1"
    )
    source_validation_ref: ArtifactRefV1
    validation_kind: Literal["complete_matched", "complete_refused"]
    source_binding_digest: Digest
    issuer_id: str
    accession_number: str
    cutoff_at: AwareDatetime
    runtime: FiscalValidationRuntimeV1
    raw_report_digest: Digest
    parser_action_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    witness_ref: ArtifactRefV1 | None = None
    display_profile_digest: Digest
    mapping_policy_digest: Digest
    permitted_inputs: tuple[FiscalObservationV1, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def exact_source_inputs(self) -> FiscalSourceUseScopeV1:
        if self.validation_kind == "complete_refused" and self.witness_ref is None:
            raise ValueError("refused candidate source use requires an exact witness")
        if self.validation_kind == "complete_matched" and self.witness_ref is not None:
            raise ValueError("raw-pass source use cannot carry a refusal witness")
        if self.validation_kind == "complete_refused" and any(
            item.quality is not QualityStatus.PROVISIONAL
            for item in self.permitted_inputs
        ):
            raise ValueError(
                "refused source use must preserve provisional observations"
            )
        identities = tuple(item.observation_id for item in self.permitted_inputs)
        if len(set(identities)) != len(identities):
            raise ValueError("source use observation identities must be unique")
        if any(
            item.issuer_id != self.issuer_id
            or item.accession_number != self.accession_number
            or item.source_artifact_id != self.source_validation_ref.artifact_id
            or item.source_binding_digest != self.source_binding_digest
            or item.available_at > self.cutoff_at
            or item.accepted_at > self.cutoff_at
            for item in self.permitted_inputs
        ):
            raise ValueError("source use inputs differ from the exact source scope")
        return self

    @property
    def scope_digest(self) -> str:
        return sha256_digest(self)


class VerifiedRawSourceForCandidateV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["raw_pass"] = "raw_pass"
    scope: FiscalSourceUseScopeV1

    @model_validator(mode="after")
    def requires_raw_pass(self) -> VerifiedRawSourceForCandidateV1:
        if self.scope.validation_kind != "complete_matched":
            raise ValueError("raw-pass candidate input requires matched validation")
        return self


class ClassifiedSourceForCandidateV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["classified_provisional"] = "classified_provisional"
    scope: FiscalSourceUseScopeV1
    classification_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    quality: Literal["provisional"] = "provisional"

    @model_validator(mode="after")
    def preserves_raw_refusal(self) -> ClassifiedSourceForCandidateV1:
        if self.scope.validation_kind != "complete_refused":
            raise ValueError("classified candidate input must retain raw refusal")
        if len({ref.artifact_id for ref in self.classification_refs}) != len(
            self.classification_refs
        ):
            raise ValueError("candidate classification references must be unique")
        return self


FiscalCandidateSourceUseV1 = Annotated[
    VerifiedRawSourceForCandidateV1 | ClassifiedSourceForCandidateV1,
    Field(discriminator="kind"),
]


class FiscalCandidateSourceValidationBindingV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    source_validation_ref: ArtifactRefV1

    @model_validator(mode="after")
    def exact_source_reference(self) -> FiscalCandidateSourceValidationBindingV1:
        if (
            self.source_validation_ref.role != "fiscal-original-validation"
            or self.source_validation_ref.media_type != "application/json"
        ):
            raise ValueError("candidate source binding requires a validation reference")
        return self


class FiscalCandidateClassificationBindingV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    source_validation_ref: ArtifactRefV1
    witness_ref: ArtifactRefV1
    classification_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)


class FiscalCandidateSourceReplayRefV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    source_validation_ref: ArtifactRefV1
    input_binding_ref: ArtifactRefV1


class FiscalCandidateContentV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-candidate-content.v2"] = (
        "fundamental.fiscal-candidate-content.v2"
    )
    discovery_ref: ArtifactRefV1
    materialization: FiscalValidationPinV1
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    source_uses: tuple[FiscalCandidateSourceUseV1, ...] = Field(min_length=1)
    mapping_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    projection_ref: ArtifactRefV1
    projection_input_ref: ArtifactRefV1
    period_set_digest: Digest
    row_lineage_digest: Digest
    source_set_digest: Digest
    projection_policy_digest: Digest
    executable_digest: Digest
    basis_review_ref: ArtifactRefV1
    source_replay_refs: tuple[FiscalCandidateSourceReplayRefV1, ...] = Field(
        min_length=1
    )

    @model_validator(mode="after")
    def exact_source_set(self) -> FiscalCandidateContentV2:
        scopes = tuple(item.scope for item in self.source_uses)
        if (
            self.basis_review_ref.role != "fiscal-basis-review-v1"
            or self.projection_ref.role
            not in {
                "fiscal-statement-projection-v1",
                "fiscal-statement-projection-v2",
            }
            or self.projection_ref.media_type != "application/json"
            or self.projection_input_ref.role
            not in {
                "fiscal-statement-projection-input-v1",
                "fiscal-statement-projection-input-v2",
            }
            or self.projection_input_ref.media_type != "application/json"
            or self.basis_review_ref.media_type != "application/json"
            or tuple(item.source_validation_ref for item in self.source_replay_refs)
            != tuple(item.source_validation_ref for item in scopes)
            or any(
                item.input_binding_ref.role != "fiscal-retained-input-binding-v1"
                or item.input_binding_ref.media_type != "application/json"
                for item in self.source_replay_refs
            )
        ):
            raise ValueError("candidate requires exact source replay and basis roots")
        if len({item.scope_digest for item in scopes}) != len(scopes):
            raise ValueError("candidate source uses must be unique")
        if any(
            item.issuer_id != self.scope.issuer_id or item.cutoff_at != self.cutoff_at
            for item in scopes
        ):
            raise ValueError("candidate source use differs from issuer or cutoff")
        if (
            len(self.mapping_refs) != 2 * len(scopes)
            or len({ref.artifact_id for ref in self.mapping_refs})
            != len(self.mapping_refs)
            or any(
                ref.role != "fiscal-statement-mapping-v1"
                for ref in self.mapping_refs[::2]
            )
            or any(
                ref.role != "fiscal-mapping-approval" for ref in self.mapping_refs[1::2]
            )
        ):
            raise ValueError(
                "candidate mappings and approvals must cover every source exactly once"
            )
        if self.source_set_digest != sha256_digest(self.source_uses):
            raise ValueError("candidate source-set digest differs")
        return self

    @property
    def content_digest(self) -> str:
        return sha256_digest(self)

    @property
    def dependency_hashes(self) -> tuple[str, ...]:
        hashes = {
            self.discovery_ref.content_hash,
            self.projection_ref.content_hash,
            self.projection_input_ref.content_hash,
            self.basis_review_ref.content_hash,
            *(item.input_binding_ref.content_hash for item in self.source_replay_refs),
            self.source_set_digest,
            *(ref.content_hash for ref in self.mapping_refs),
        }
        for use in self.source_uses:
            hashes.add(use.scope.source_validation_ref.content_hash)
            hashes.update(ref.content_hash for ref in use.scope.parser_action_refs)
            if isinstance(use, ClassifiedSourceForCandidateV1):
                hashes.update(ref.content_hash for ref in use.classification_refs)
                if use.scope.witness_ref is not None:
                    hashes.add(use.scope.witness_ref.content_hash)
        return tuple(sorted(hashes))


class FiscalPrepareCandidateCommandV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.prepare-fiscal-candidate.v2"] = (
        "fundamental.prepare-fiscal-candidate.v2"
    )
    command_id: str = Field(min_length=1, max_length=256)
    discovery_ref: ArtifactRefV1
    security_id: str | None = Field(default=None, min_length=1, max_length=256)
    classification_bindings: tuple[FiscalCandidateClassificationBindingV1, ...] = ()
    source_validation_bindings: tuple[FiscalCandidateSourceValidationBindingV1, ...] = (
        Field(default=(), exclude_if=lambda value: not value)
    )
    expires_at: AwareDatetime

    @model_validator(mode="after")
    def exact_bindings(self) -> FiscalPrepareCandidateCommandV2:
        if (
            self.discovery_ref.role != "fiscal-discovery"
            or self.discovery_ref.media_type != "application/json"
        ):
            raise ValueError("candidate command requires its exact discovery reference")
        accessions = tuple(
            binding.accession_number for binding in self.source_validation_bindings
        )
        if accessions != tuple(sorted(set(accessions))) or len(
            {
                binding.source_validation_ref.artifact_id
                for binding in self.source_validation_bindings
            }
        ) != len(accessions):
            raise ValueError("source validation bindings must be sorted and unique")
        if any(
            len({ref.artifact_id for ref in binding.classification_refs})
            != len(binding.classification_refs)
            for binding in self.classification_bindings
        ):
            raise ValueError("candidate classification references must be unique")
        identities = tuple(
            binding.source_validation_ref.artifact_id
            for binding in self.classification_bindings
        )
        if identities != tuple(sorted(set(identities))):
            raise ValueError("classification bindings must be sorted and unique")
        return self

    @property
    def command_digest(self) -> str:
        return sha256_digest(self)

    @property
    def locator_digest(self) -> str:
        return sha256_digest((self.protocol, self.command_id))

    def artifact_id(self, role: str) -> str:
        return role + ":" + self.locator_digest


class FiscalCandidatePreparationExecutionV2(StrictModel):
    model_config = ConfigDict(frozen=True)

    authority_id: str = Field(min_length=1, max_length=256)
    grant_ref: ArtifactRefV1
    principal_id: str = Field(min_length=1, max_length=256)
    principal_kind: Literal["machine"] = "machine"
    key_id: Digest
    execution_id: str = Field(pattern=r"^candidate-job:[0-9a-f]{32}$")
    issuance: FiscalIssuanceContextV1
    command_digest: Digest
    content_digest: Digest
    correctness_digest: Digest
    closure_contract_digest: Digest
    preparation_executable_digest: Digest
    started_at: AwareDatetime
    completed_at: AwareDatetime

    @model_validator(mode="after")
    def ordered_execution(self) -> FiscalCandidatePreparationExecutionV2:
        if self.completed_at < self.started_at:
            raise ValueError("candidate execution clock reversed")
        return self


CorrectnessOwner = Literal[
    "discovery",
    "source_ingestion",
    "parser_binding",
    "witness",
    "classification_resolver",
    "classification",
    "accounting",
    "mapping",
    "basis_projection",
]


class FiscalOwnerCorrectnessV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    owner: CorrectnessOwner
    use_path: str = Field(min_length=1, max_length=1024)
    root_ref: ArtifactRefV1
    contract_digest: Digest
    executable_digest: Digest
    policy_digest: Digest
    input_footprint_digest: Digest


class FiscalPreparedCorrectnessV1(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-prepared-correctness.v1"] = (
        "fundamental.fiscal-prepared-correctness.v1"
    )
    candidate_content_digest: Digest
    closure_contract_digest: Digest
    owners: tuple[FiscalOwnerCorrectnessV1, ...] = Field(min_length=1, max_length=4096)

    @model_validator(mode="after")
    def unique_owners(self) -> FiscalPreparedCorrectnessV1:
        keys = tuple((item.owner, item.use_path) for item in self.owners)
        if len(set(keys)) != len(keys):
            raise ValueError("correctness owners and use paths must be unique")
        return self


class FiscalCandidateBodyV3(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-candidate-body.v3"] = (
        "fundamental.fiscal-candidate-body.v3"
    )
    command: FiscalPrepareCandidateCommandV2
    content: FiscalCandidateContentV2
    preparation: FiscalCandidatePreparationExecutionV2
    correctness: FiscalPreparedCorrectnessV1
    issuance: FiscalIssuanceContextV1
    signed_at: AwareDatetime

    @model_validator(mode="after")
    def exact_execution(self) -> FiscalCandidateBodyV3:
        if (
            self.command.discovery_ref != self.content.discovery_ref
            or self.command.security_id != self.content.scope.security_id
            or self.preparation.command_digest != self.command.command_digest
            or self.preparation.content_digest != self.content.content_digest
            or self.correctness.candidate_content_digest != self.content.content_digest
            or self.preparation.correctness_digest != sha256_digest(self.correctness)
            or self.preparation.closure_contract_digest
            != self.correctness.closure_contract_digest
            or self.preparation.issuance != self.issuance
            or not self.preparation.completed_at
            <= self.signed_at
            < self.command.expires_at
        ):
            raise ValueError("candidate body differs from command or execution")
        if self.command.source_validation_bindings and tuple(
            (binding.accession_number, binding.source_validation_ref)
            for binding in self.command.source_validation_bindings
        ) != tuple(
            sorted(
                (
                    (use.scope.accession_number, use.scope.source_validation_ref)
                    for use in self.content.source_uses
                ),
                key=lambda item: item[0],
            )
        ):
            raise ValueError("candidate body source uses differ from command bindings")
        return self


class FiscalStatementCandidateV3(StrictModel):
    model_config = ConfigDict(frozen=True)

    protocol: Literal["fundamental.fiscal-statement-candidate.v3"] = (
        "fundamental.fiscal-statement-candidate.v3"
    )
    body: FiscalCandidateBodyV3
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")

    def signing_bytes(self) -> bytes:
        return canonical_bytes(self.body)

    @property
    def candidate_digest(self) -> str:
        return sha256_digest(self)

    @property
    def artifact_id(self) -> str:
        return self.body.command.artifact_id("fiscal-statement-candidate-v3")


@dataclass(frozen=True)
class _TrustedCandidateCorrectness:
    candidate: FiscalStatementCandidateV3
    operation_identity: object


@dataclass(frozen=True)
class VerifiedFiscalActivity:
    purpose: Literal[
        "source_preparation",
        "focus_validation",
        "source_classification",
        "candidate_preparation",
    ]
    authority_id: str
    principal_id: str
    principal_kind: Literal["machine", "human"] | None
    key_id: str
    grant_ref: ArtifactRefV1 | None
    execution_ids: tuple[str, ...]
    evidence_refs: tuple[ArtifactRefV1, ...]


@dataclass(frozen=True)
class VerifiedRawCandidateSource:
    source_use: VerifiedRawSourceForCandidateV1
    parser_action_refs: tuple[ArtifactRefV1, ...]
    consumed_metadata: tuple[ArtifactRecordV1, ...]


@dataclass(frozen=True)
class VerifiedClassifiedCandidateSource:
    source_use: ClassifiedSourceForCandidateV1
    activities: tuple[VerifiedFiscalActivity, ...]
    consumed_metadata: tuple[ArtifactRecordV1, ...]
    history_heads: tuple[FiscalHistoryHeadV1, ...]
    expires_at: tuple[datetime, ...]


VerifiedFiscalCandidateSource = (
    VerifiedRawCandidateSource | VerifiedClassifiedCandidateSource
)
