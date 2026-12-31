"""Typed contracts for immutable Fundamental data releases."""

from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Literal, Protocol

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    field_validator,
    model_validator,
)

from .contracts import IdentityResolutionV1
from .mapping_computation import MappingComputationIdentityV1
from .serialization import canonical_bytes, sha256_digest
from .conditional_capital_contracts import ConditionalCapitalPolicyV1
from .conditional_reinvestment_contracts import ConditionalReinvestmentPolicyV1
from .working_capital import (
    CompositeWorkingCapitalInputV1,
    ValuationWorkingCapitalPolicyV1,
    canonical_working_capital_inputs,
)

DATA_RELEASE_CAPABILITY = "data-release-activation-v1"
REQUIRED_DATA_RELEASE_GATES = frozenset(
    {
        "manifest-integrity-v1",
        "snapshot-fact-membership-v1",
        "mapping-review-v1",
        "taxonomy-parser-compatibility-v1",
        "quality-policy-v1",
        "offline-replay-v1",
        "regulatory-validation-v1",
        "read-only-canary-v1",
    }
)


class DataReleaseError(RuntimeError):
    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class ReleaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class FactRefV1(ReleaseModel):
    fact_id: str = Field(min_length=1)
    fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class SnapshotRefV1(ReleaseModel):
    snapshot_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    facts: tuple[FactRefV1, ...] = Field(min_length=1)
    fact_set_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def fact_set_matches(self) -> SnapshotRefV1:
        if sha256_digest(self.facts) != self.fact_set_digest:
            raise ValueError("fact_set_digest does not match the declared facts")
        if len({fact.fact_id for fact in self.facts}) != len(self.facts):
            raise ValueError("snapshot fact references must be unique")
        return self


class MappingRefV1(ReleaseModel):
    mapping_id: str = Field(min_length=1)
    mapping_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class ArtifactRefV1(ReleaseModel):
    artifact_id: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: str = Field(min_length=1)
    role: str = Field(min_length=1)


class DataReleaseManifestV1(ReleaseModel):
    profile_id: str = Field(min_length=1)
    release_id: str = Field(min_length=1)
    created_at: datetime
    snapshot_refs: tuple[SnapshotRefV1, ...] = Field(min_length=1)
    mapping_refs: tuple[MappingRefV1, ...] = Field(min_length=1)
    taxonomy_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    parser_version: str = Field(min_length=1)
    quality_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    required_fields: tuple[str, ...] = Field(min_length=1)
    artifact_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    valuation_working_capital_policy: ValuationWorkingCapitalPolicyV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_capital_policies: tuple[ConditionalCapitalPolicyV1, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    conditional_reinvestment_policies: tuple[ConditionalReinvestmentPolicyV1, ...] = (
        Field(default=(), exclude_if=lambda value: not value)
    )
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("created_at")
    @classmethod
    def created_at_has_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        return value

    @model_validator(mode="after")
    def manifest_digest_matches(self) -> DataReleaseManifestV1:
        if len({snapshot.snapshot_id for snapshot in self.snapshot_refs}) != len(
            self.snapshot_refs
        ):
            raise ValueError("snapshot references must be unique")
        if len({mapping.mapping_id for mapping in self.mapping_refs}) != len(
            self.mapping_refs
        ):
            raise ValueError("mapping references must be unique")
        if len(set(self.required_fields)) != len(self.required_fields):
            raise ValueError("required fields must be unique")
        payload = self.model_dump(mode="python", exclude={"manifest_digest"})
        if sha256_digest(payload) != self.manifest_digest:
            raise ValueError("manifest_digest does not match the release manifest")
        return self


class IssuerOperatingReleaseManifestV1(DataReleaseManifestV1):
    protocol: Literal["fundamental.issuer-operating-release.v1"] = (
        "fundamental.issuer-operating-release.v1"
    )
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    mapping_version: str = Field(min_length=1)
    requirements_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity_resolution: IdentityResolutionV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )

    @model_validator(mode="after")
    def composite_policy_matches_requirements(self) -> IssuerOperatingReleaseManifestV1:
        if self.identity_resolution is not None:
            expected_sources = {
                source.artifact_id: source
                for source in self.identity_resolution.source_evidence
            }
            identity_refs = tuple(
                ref
                for ref in self.artifact_refs
                if ref.role == "sec-identity-source-v1"
            )
            actual_sources = {ref.artifact_id: ref for ref in identity_refs}
            if (
                len(identity_refs) != len(expected_sources)
                or len(actual_sources) != len(identity_refs)
                or set(actual_sources) != set(expected_sources)
            ):
                raise ValueError(
                    "issuer release must pin every identity resolution source"
                )
            if any(
                ref.content_hash != expected_sources[artifact_id].content_hash
                or ref.media_type != "application/json"
                for artifact_id, ref in actual_sources.items()
            ):
                raise ValueError(
                    "issuer release identity source reference differs from resolution"
                )
        if self.conditional_reinvestment_policies:
            raise ValueError(
                "issuer operating releases cannot carry conditional valuation inputs"
            )
        if self.conditional_capital_policies:
            raise ValueError(
                "issuer operating releases cannot carry conditional equity inputs"
            )
        if self.valuation_working_capital_policy is not None:
            raise ValueError(
                "issuer operating releases require their operating input policy"
            )
        if self.working_capital_inputs != canonical_working_capital_inputs(
            self.working_capital_inputs
        ):
            raise ValueError("composite working-capital inputs must be canonical")
        periods = {
            (item.issuer_id, item.period_end) for item in self.working_capital_inputs
        }
        if len(periods) != len(self.working_capital_inputs):
            raise ValueError("composite working-capital issuer periods must be unique")
        if self.working_capital_inputs and any(
            item.mapping_version != self.mapping_version
            for item in self.working_capital_inputs
        ):
            raise ValueError(
                "composite working-capital inputs must pin the release mapping"
            )
        return self


class MappingReviewStatementV1(ReleaseModel):
    mapping_id: str = Field(min_length=1)
    mapping_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    author_id: str = Field(min_length=1)
    reviewer_id: str = Field(min_length=1)
    reviewed_at: datetime
    evidence_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    fixture_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def review_is_independent(self) -> MappingReviewStatementV1:
        if self.author_id == self.reviewer_id:
            raise ValueError("mapping author cannot review their own mapping")
        if self.reviewed_at.tzinfo is None or self.reviewed_at.utcoffset() is None:
            raise ValueError("reviewed_at must include a timezone")
        return self


class MappingReviewEvidenceV1(MappingReviewStatementV1):
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")

    def signing_bytes(self) -> bytes:
        return canonical_bytes(self.model_dump(mode="python", exclude={"signature"}))


class AutomaticMappingApprovalV1(ReleaseModel):
    """Machine approval, distinct from an independent person's review."""

    protocol: Literal["fundamental.automatic-mapping-approval.v1"] = (
        "fundamental.automatic-mapping-approval.v1"
    )
    mapping_id: str = Field(min_length=1)
    mapping_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    evaluator_id: str = Field(min_length=1)
    policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    computation: MappingComputationIdentityV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    evidence_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")

    def signing_bytes(self) -> bytes:
        return canonical_bytes(self.model_dump(mode="python", exclude={"signature"}))


class DataReleaseContentRequestV1(ReleaseModel):
    """Inputs for read-only validation, without release publication authority."""

    protocol: Literal["data-release-content-validation-v1"] = (
        "data-release-content-validation-v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evidence_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    mapping_reviews: tuple[
        MappingReviewEvidenceV1 | AutomaticMappingApprovalV1, ...
    ] = ()


class DataReleaseVerificationV1(ReleaseModel):
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    verification_suite_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    verification_run_id: str = Field(min_length=1)
    workflow_identity: str = Field(min_length=1)
    verifier_id: str = Field(min_length=1)
    passed_gate_ids: tuple[str, ...] = Field(min_length=1)
    evidence_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    mapping_reviews: tuple[
        MappingReviewEvidenceV1 | AutomaticMappingApprovalV1, ...
    ] = ()
    verification_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")

    @model_validator(mode="after")
    def verification_digest_matches(self) -> DataReleaseVerificationV1:
        if (
            set(self.passed_gate_ids) != REQUIRED_DATA_RELEASE_GATES
            or tuple(sorted(self.passed_gate_ids)) != self.passed_gate_ids
        ):
            raise ValueError(
                "verification must pass the complete ordered release gate set"
            )
        payload = self.model_dump(
            mode="python", exclude={"verification_digest", "signature"}
        )
        if sha256_digest(payload) != self.verification_digest:
            raise ValueError("verification_digest does not match its evidence")
        return self

    def signing_bytes(self) -> bytes:
        return canonical_bytes(self.model_dump(mode="python", exclude={"signature"}))


class DataReleaseVerifierV1(ReleaseModel):
    workflow_identity: str = Field(min_length=1)
    public_key_ed25519_base64: str = Field(min_length=1)
    verification_suite_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("public_key_ed25519_base64")
    @classmethod
    def public_key_is_ed25519(cls, value: str) -> str:
        try:
            key = base64.b64decode(value, validate=True)
            Ed25519PublicKey.from_public_bytes(key)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("data release trust root must be an Ed25519 key") from exc
        return value

    def public_key(self) -> bytes:
        return base64.b64decode(self.public_key_ed25519_base64, validate=True)


class AutomaticMappingEvaluatorV1(ReleaseModel):
    public_key_ed25519_base64: str = Field(min_length=1)
    policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("public_key_ed25519_base64")
    @classmethod
    def public_key_is_ed25519(cls, value: str) -> str:
        return DataReleaseVerifierV1.public_key_is_ed25519(value)


class DataReleaseTrustRootsV1(ReleaseModel):
    verifiers: dict[str, DataReleaseVerifierV1] = Field(min_length=1)
    mapping_reviewers: dict[str, str] = Field(default_factory=dict)
    automatic_mapping_evaluators: dict[str, AutomaticMappingEvaluatorV1] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )

    @model_validator(mode="after")
    def mapping_authority_is_configured(self) -> DataReleaseTrustRootsV1:
        if not self.mapping_reviewers and not self.automatic_mapping_evaluators:
            raise ValueError("a mapping approval authority must be configured")
        if any(not key.strip() for key in self.automatic_mapping_evaluators):
            raise ValueError("automatic evaluator IDs cannot be empty")
        return self

    @field_validator("verifiers")
    @classmethod
    def verifier_ids_are_valid(
        cls, value: dict[str, DataReleaseVerifierV1]
    ) -> dict[str, DataReleaseVerifierV1]:
        if any(not verifier_id.strip() for verifier_id in value):
            raise ValueError("data release verifier IDs cannot be empty")
        return value

    @field_validator("mapping_reviewers")
    @classmethod
    def reviewer_keys_are_valid(cls, value: dict[str, str]) -> dict[str, str]:
        for reviewer_id, encoded_key in value.items():
            if not reviewer_id.strip():
                raise ValueError("mapping reviewer IDs cannot be empty")
            try:
                Ed25519PublicKey.from_public_bytes(
                    base64.b64decode(encoded_key, validate=True)
                )
            except (binascii.Error, ValueError) as exc:
                raise ValueError("mapping reviewer key must be an Ed25519 key") from exc
        return value

    @classmethod
    def from_file(cls, path: Path) -> DataReleaseTrustRootsV1:
        return cls.model_validate_json(path.read_bytes())

    def mapping_reviewer_public_key(self, reviewer_id: str) -> bytes | None:
        encoded_key = self.mapping_reviewers.get(reviewer_id)
        return (
            None
            if encoded_key is None
            else base64.b64decode(encoded_key, validate=True)
        )


def sign_mapping_review_evidence(
    payload: Mapping[str, object], private_key: Ed25519PrivateKey
) -> MappingReviewEvidenceV1:
    unsigned = MappingReviewEvidenceV1.model_validate(
        {**payload, "signature": "0" * 128}
    )
    signature = private_key.sign(unsigned.signing_bytes()).hex()
    return unsigned.model_copy(update={"signature": signature})


def sign_automatic_mapping_approval(
    payload: Mapping[str, object], private_key: Ed25519PrivateKey
) -> AutomaticMappingApprovalV1:
    unsigned = AutomaticMappingApprovalV1.model_validate(
        {**payload, "signature": "0" * 128}
    )
    return unsigned.model_copy(
        update={"signature": private_key.sign(unsigned.signing_bytes()).hex()}
    )


def sign_data_release_verification(
    payload: Mapping[str, object], private_key: Ed25519PrivateKey
) -> DataReleaseVerificationV1:
    verification_payload = dict(payload)
    verification_payload.pop("signature", None)
    verification_payload.pop("verification_digest", None)
    verification_payload["verification_digest"] = sha256_digest(verification_payload)
    unsigned = DataReleaseVerificationV1.model_validate(
        {**verification_payload, "signature": "0" * 128}
    )
    signature = private_key.sign(unsigned.signing_bytes()).hex()
    return unsigned.model_copy(update={"signature": signature})


def verify_data_release_verification(
    verification: DataReleaseVerificationV1,
    trust_roots: DataReleaseTrustRootsV1,
) -> None:
    verifier = trust_roots.verifiers.get(verification.verifier_id)
    if verifier is None:
        raise DataReleaseError(
            "DATA_RELEASE_VERIFIER_UNTRUSTED", "data release verifier is not trusted"
        )
    if (
        verification.workflow_identity != verifier.workflow_identity
        or verification.verification_suite_digest != verifier.verification_suite_digest
    ):
        raise DataReleaseError(
            "DATA_RELEASE_VERIFIER_MISMATCH",
            "verification workflow or suite does not match deployment trust roots",
        )
    try:
        Ed25519PublicKey.from_public_bytes(verifier.public_key()).verify(
            bytes.fromhex(verification.signature), verification.signing_bytes()
        )
    except (InvalidSignature, ValueError) as exc:
        raise DataReleaseError(
            "DATA_RELEASE_VERIFICATION_SIGNATURE_INVALID",
            "data release verification signature is invalid",
        ) from exc
    payload = verification.model_dump(
        mode="python", exclude={"verification_digest", "signature"}
    )
    if sha256_digest(payload) != verification.verification_digest:
        raise DataReleaseError(
            "DATA_RELEASE_VERIFICATION_DIGEST_INVALID",
            "data release verification digest is invalid",
        )


def verify_mapping_review_evidence(
    review: MappingReviewEvidenceV1 | AutomaticMappingApprovalV1,
    trust_roots: DataReleaseTrustRootsV1,
) -> None:
    public_key: bytes | None
    if isinstance(review, AutomaticMappingApprovalV1):
        evaluator = trust_roots.automatic_mapping_evaluators.get(review.evaluator_id)
        if evaluator is None or evaluator.policy_digest != review.policy_digest:
            raise DataReleaseError(
                "DATA_RELEASE_MAPPING_POLICY_UNTRUSTED",
                "automatic mapping evaluator or policy is not trusted",
            )
        public_key = base64.b64decode(
            evaluator.public_key_ed25519_base64, validate=True
        )
    else:
        public_key = trust_roots.mapping_reviewer_public_key(review.reviewer_id)
    if public_key is None:
        raise DataReleaseError(
            "DATA_RELEASE_MAPPING_REVIEWER_UNTRUSTED",
            "mapping reviewer is not trusted",
        )
    try:
        Ed25519PublicKey.from_public_bytes(public_key).verify(
            bytes.fromhex(review.signature), review.signing_bytes()
        )
    except (InvalidSignature, ValueError) as exc:
        raise DataReleaseError(
            "DATA_RELEASE_MAPPING_REVIEW_SIGNATURE_INVALID",
            "mapping review signature is invalid",
        ) from exc


def verify_data_release_candidate(
    manifest: DataReleaseManifestV1,
    verification: DataReleaseVerificationV1,
    trust_roots: DataReleaseTrustRootsV1,
) -> None:
    if verification.manifest_digest != manifest.manifest_digest:
        raise DataReleaseError(
            "DATA_RELEASE_VERIFICATION_MISMATCH",
            "verification evidence does not match the candidate manifest",
        )
    verify_data_release_verification(verification, trust_roots)

    verify_release_mapping_approvals(
        manifest, verification.mapping_reviews, trust_roots
    )


def verify_release_mapping_approvals(
    manifest: DataReleaseManifestV1,
    reviews: tuple[MappingReviewEvidenceV1 | AutomaticMappingApprovalV1, ...],
    trust_roots: DataReleaseTrustRootsV1,
) -> None:
    """Check mapping authority independently of a release verifier signature."""

    expected_reviews = {
        mapping.mapping_id: mapping.mapping_digest for mapping in manifest.mapping_refs
    }
    actual_reviews: dict[str, str] = {}
    for review in reviews:
        if review.mapping_id in actual_reviews:
            raise DataReleaseError(
                "DATA_RELEASE_MAPPING_REVIEW_DUPLICATE",
                "candidate contains duplicate mapping review evidence",
            )
        actual_reviews[review.mapping_id] = review.mapping_digest
        verify_mapping_review_evidence(review, trust_roots)
    if actual_reviews != expected_reviews:
        raise DataReleaseError(
            "DATA_RELEASE_MAPPING_REVIEW_MISMATCH",
            "candidate mappings require matching human or automatic approval evidence",
        )


class DataReleaseActivationCommandV1(ReleaseModel):
    profile_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    expected_revision: int = Field(ge=0)
    expected_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    operation: Literal["activate", "rollback"]
    command_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    organization_id: str = Field(min_length=1)
    correlation_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)

    @model_validator(mode="after")
    def expected_pointer_is_coherent(self) -> DataReleaseActivationCommandV1:
        if (self.expected_revision == 0) != (self.expected_manifest_digest is None):
            raise ValueError(
                "revision zero requires a missing digest; later revisions require one"
            )
        return self


def data_release_manifest_model(
    fields: Mapping[str, object],
) -> type[DataReleaseManifestV1]:
    if "protocol" not in fields:
        return DataReleaseManifestV1
    if fields["protocol"] == "fundamental.issuer-operating-release.v1":
        return IssuerOperatingReleaseManifestV1
    raise DataReleaseError(
        "DATA_RELEASE_PROTOCOL_UNSUPPORTED",
        "release manifest protocol is unsupported",
    )


_MANIFEST_OBJECT = TypeAdapter(dict[str, object])


class DataReleaseCandidatePublishRequestV1(ReleaseModel):
    manifest: IssuerOperatingReleaseManifestV1 | DataReleaseManifestV1
    verification: DataReleaseVerificationV1

    @field_validator("manifest", mode="before")
    @classmethod
    def exact_purpose(cls, value: object) -> DataReleaseManifestV1:
        raw = canonical_bytes(value)
        fields = _MANIFEST_OBJECT.validate_json(raw)
        if fields.get("protocol") == "fundamental.fiscal-release-manifest.v2":
            raise ValueError(
                "fiscal publication requires its refs-only protected workflow"
            )
        return data_release_manifest_model(fields).model_validate_json(raw)


class DataReleaseActivationRequestV1(ReleaseModel):
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    expected_revision: int = Field(ge=0)
    expected_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    operation: Literal["activate", "rollback"]
    command_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)

    @model_validator(mode="after")
    def expected_pointer_is_coherent(self) -> DataReleaseActivationRequestV1:
        if (self.expected_revision == 0) != (self.expected_manifest_digest is None):
            raise ValueError(
                "revision zero requires a missing digest; later revisions require one"
            )
        return self


class DataReleaseCandidateReceiptV1(ReleaseModel):
    profile_id: str = Field(min_length=1)
    release_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    verification_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    issuer_operating_release: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class ActiveDataReleaseV1(ReleaseModel):
    profile_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    revision: int = Field(ge=1)
    activated_at: datetime


class AutomaticValuationModelV1(ReleaseModel):
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)


class ActiveDataReleaseWithManifestV1(ReleaseModel):
    active: ActiveDataReleaseV1
    manifest: DataReleaseManifestV1
    automatic_model: AutomaticValuationModelV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def pointer_matches_manifest(self) -> ActiveDataReleaseWithManifestV1:
        if (
            self.active.profile_id != self.manifest.profile_id
            or self.active.manifest_digest != self.manifest.manifest_digest
        ):
            raise ValueError("active release pointer does not match its manifest")
        return self


class ReleaseResolutionCacheKeyV1(ReleaseModel):
    profile_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_refs: tuple[SnapshotRefV1, ...] = Field(min_length=1)
    mapping_refs: tuple[MappingRefV1, ...] = Field(min_length=1)
    taxonomy_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    artifact_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    parser_version: str = Field(min_length=1)
    quality_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity_selection_policy: str = Field(default="exact-identity-v1", min_length=1)
    valuation_timestamp: datetime
    source_selection_policy: str = Field(min_length=1)
    coverage_profile: str = Field(min_length=1)
    required_fields: tuple[str, ...] = Field(min_length=1)
    fiscal_period_selector_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("valuation_timestamp")
    @classmethod
    def valuation_timestamp_has_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("valuation_timestamp must include a timezone")
        return value

    def digest(self) -> str:
        return sha256_digest(self)


class DataReleaseRepository(Protocol):
    def publish_candidate(
        self,
        manifest: DataReleaseManifestV1,
        verification: DataReleaseVerificationV1,
    ) -> None: ...

    def get_active(self, profile_id: str) -> ActiveDataReleaseV1 | None: ...

    def compare_and_swap(
        self, command: DataReleaseActivationCommandV1
    ) -> ActiveDataReleaseV1: ...


__all__ = [
    "DATA_RELEASE_CAPABILITY",
    "REQUIRED_DATA_RELEASE_GATES",
    "ActiveDataReleaseV1",
    "ActiveDataReleaseWithManifestV1",
    "AutomaticValuationModelV1",
    "ArtifactRefV1",
    "DataReleaseActivationCommandV1",
    "DataReleaseActivationRequestV1",
    "DataReleaseCandidatePublishRequestV1",
    "DataReleaseCandidateReceiptV1",
    "DataReleaseContentRequestV1",
    "DataReleaseError",
    "DataReleaseManifestV1",
    "DataReleaseRepository",
    "DataReleaseTrustRootsV1",
    "DataReleaseVerificationV1",
    "DataReleaseVerifierV1",
    "FactRefV1",
    "MappingRefV1",
    "MappingReviewEvidenceV1",
    "ReleaseResolutionCacheKeyV1",
    "SnapshotRefV1",
    "sign_data_release_verification",
    "sign_mapping_review_evidence",
    "verify_data_release_verification",
    "verify_data_release_candidate",
    "verify_mapping_review_evidence",
    "verify_release_mapping_approvals",
]
