"""Bootstrap source-bound mappings from validated originals in the service."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import Field, model_validator

from .automatic_mapping import (
    AutomaticMappingDecisionV1,
    automatic_mapping_policy_digest,
)
from .automatic_mapping_batch import (
    AutomaticMappingBatchDecisionV1,
    AutomaticMappingBatchRequestV1,
    StatementMappingBatchDecisionV1,
    StatementMappingBatchRequestV1,
)
from .automatic_mapping_runner import (
    approve_mapping_batch,
    require_automatic_mapping_authority,
)
from .command_artifacts import EvidenceArtifactStore
from .contracts import InitialModelId, IssueV1, SecSourceRequestV1, Severity
from .data_releases import ArtifactRefV1, DataReleaseError, DataReleaseTrustRootsV1
from .facts import CanonicalMappingV1
from .ingestion_mapping import (
    IngestionMappingResolutionV1,
    IngestionMappingResolverPort,
    ValidatedOriginalV1,
)
from .issuer_classification import IssuerClassificationRequestV1
from .policies import executable_model_specs
from .public_acquisition import PublicSourceCutoffV1
from .parser_action_evidence import require_parser_action_evidence
from .parser_action_identity import ParserBuildChecks
from .serialization import sha256_digest
from .registered_statement_rows import require_registered_primary_statement_scope
from .primary_statement_scope import select_primary_statement_scope
from .snapshots import ContentAddressedStore
from .source_errors import SnapshotError
from .statement_issuer_scope import (
    reproduce_statement_issuer_classification,
    require_statement_issuer_scope,
)
from .taxonomy_evidence import (
    TAXONOMY_CACHE_ARCHIVE_ROLE,
    build_taxonomy_cache_archive,
    taxonomy_cache_archive_digest,
)
from .valuation_requirements import automatic_source_requirements_profile
from .statement_contracts import StatementProfileV1
from .statement_profiles import annual_statement_profile, statement_executable_digest


class AutomaticSecIngestionRequestV1(SecSourceRequestV1):
    protocol: Literal["automatic-sec-ingestion-v1"] = "automatic-sec-ingestion-v1"
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1, max_length=128)
    mapping_policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    mapping_version: str = Field(min_length=1, max_length=128)
    model_id: InitialModelId
    model_version: str = Field(min_length=1, max_length=128)
    requirements_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_preparation: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    public_source_cutoff: PublicSourceCutoffV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def automatic_source_is_pinned(self) -> AutomaticSecIngestionRequestV1:
        profile = automatic_source_requirements_profile(
            self.model_id, self.requirements_digest
        )
        if (
            self.identity_basis != "original-filing-dei-v1"
            or self.filing.accession_number is None
            or self.filing.forms != ("10-K",)
            or self.supplemental_filing_policy
            not in {
                "sec-equity-award-proxy.v2",
                "sec-equity-award-coverage.v3",
            }
        ):
            raise ValueError(
                "automatic mapping requires a pinned annual filing and award-source policy"
            )
        if (
            self.requirements_digest != profile.digest
            or set(self.required_fields) != set(profile.required_fact_fields)
            or not any(
                m.model_id == self.model_id and m.model_version == self.model_version
                for m in executable_model_specs()
            )
        ):
            raise ValueError(
                "automatic acquisition requires exact service model requirements"
            )
        if self.original_preparation is not None and (
            self.original_preparation.role != "sec-original-preparation-v1"
            or self.original_preparation.media_type != "application/json"
        ):
            raise ValueError(
                "automatic acquisition requires original preparation evidence"
            )
        if self.public_source_cutoff is not None and (
            self.original_preparation is None
            or self.public_source_cutoff.valuation_at != self.valuation_timestamp
        ):
            raise ValueError("current acquisition must bind its original and cutoff")
        return self


class AutomaticStatementSecIngestionRequestV1(SecSourceRequestV1):
    protocol: Literal["automatic-statement-sec-ingestion-v1"] = (
        "automatic-statement-sec-ingestion-v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1, max_length=128)
    mapping_policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    mapping_version: str = Field(min_length=1, max_length=128)
    statement_profile: StatementProfileV1
    primary_selection_policy: Literal[
        "reviewed-original-primary-row-v1",
        "source-structural-primary-rows-v2",
    ] = Field(
        default="reviewed-original-primary-row-v1",
        exclude_if=lambda value: value == "reviewed-original-primary-row-v1",
    )
    original_preparation: ArtifactRefV1
    issuer_classification_policy: Literal["same-original-header-dei-v1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    public_source_cutoff: None = None

    @model_validator(mode="after")
    def statement_source_is_pinned(self) -> AutomaticStatementSecIngestionRequestV1:
        profile = annual_statement_profile(
            executable_digest=statement_executable_digest()
        )
        if (
            self.statement_profile != profile
            or tuple(sorted(self.required_fields))
            != tuple(sorted(row.row_id for row in profile.rows))
            or self.coverage_profile != profile.profile_id
            or self.identity_basis != "original-filing-dei-v1"
            or self.filing.accession_number is None
            or self.filing.forms != ("10-K",)
            or self.supplemental_filing_policy is not None
            or self.original_preparation.role != "sec-original-preparation-v1"
            or self.original_preparation.media_type != "application/json"
        ):
            raise ValueError(
                "statement acquisition requires the exact original and installed row profile"
            )
        return self


AutomaticSourceRequestV1 = (
    AutomaticSecIngestionRequestV1 | AutomaticStatementSecIngestionRequestV1
)


def original_selection_at(request: AutomaticSourceRequestV1) -> datetime:
    """Select the original at the requested cutoff before public capture freezes it."""
    cutoff = request.public_source_cutoff
    return cutoff.requested_at if cutoff is not None else request.valuation_timestamp


class MappingPublisherPort(Protocol):
    def publish_mapping(self, mapping: CanonicalMappingV1) -> None: ...


@dataclass(frozen=True)
class AutomaticSourceMappingAuthority:
    artifacts: EvidenceArtifactStore
    content: ContentAddressedStore
    metadata: MappingPublisherPort
    trust_roots: DataReleaseTrustRootsV1
    private_key: Ed25519PrivateKey
    source_revision: str
    taxonomy_cache_dir: Path
    taxonomy_cache_sha256: str

    def runtime_pin(self, request: AutomaticSourceRequestV1) -> str:
        require_automatic_mapping_authority(
            request.evaluator_id,
            trust_roots=self.trust_roots,
            private_key=self.private_key,
        )
        if (
            request.source_revision != self.source_revision
            or request.mapping_policy_digest != automatic_mapping_policy_digest()
        ):
            raise DataReleaseError(
                "MAPPING_AUTOMATIC_RUNTIME_MISMATCH",
                "automatic source revision and policy must match the installed runtime",
            )
        return sha256_digest(
            {
                "source_revision": self.source_revision,
                "evaluator_id": request.evaluator_id,
                "evaluator": self.trust_roots.automatic_mapping_evaluators[
                    request.evaluator_id
                ],
                "taxonomy_cache_sha256": self.taxonomy_cache_sha256,
            }
        )

    def resolver_for(
        self,
        request: AutomaticSourceRequestV1,
        *,
        build_checks: ParserBuildChecks | None = None,
    ) -> IngestionMappingResolverPort:
        self.runtime_pin(request)
        return _AutomaticSourceMappingResolver(
            self,
            request,
            build_checks if build_checks is not None else ParserBuildChecks(),
        )

    def _retain_bytes(
        self, digest: str, *, media_type: str, role: str
    ) -> ArtifactRefV1:
        publication = self.artifacts.put_bytes_with_receipt(
            "automatic-source-bytes-" + digest,
            self.content.get(digest, media_type=media_type),
        )
        return ArtifactRefV1(
            artifact_id=publication.artifact.artifact_id,
            content_hash=publication.artifact.content_hash,
            media_type=publication.artifact.media_type,
            role=role,
        )

    def _taxonomy_ref(self, digest: str) -> ArtifactRefV1:
        # An existing manifest is sufficient; otherwise retain the exact cache tree.
        try:
            return self._retain_bytes(
                digest,
                media_type="application/octet-stream",
                role="sec-taxonomy-manifest-v1",
            )
        except SnapshotError as error:
            if error.code not in {"SOURCE_BYTES_UNAVAILABLE", "CONTENT_NOT_FOUND"}:
                raise
        artifact_id = "automatic-source-taxonomy-" + digest
        try:
            record = self.artifacts.get(artifact_id)
        except SnapshotError as error:
            if error.code != "ARTIFACT_NOT_FOUND":
                raise
            archive = build_taxonomy_cache_archive(self.taxonomy_cache_dir)
            if taxonomy_cache_archive_digest(archive) != digest:
                raise DataReleaseError(
                    "MAPPING_AUTOMATIC_TAXONOMY_MISMATCH",
                    "installed taxonomy differs from the validated original",
                )
            record = self.artifacts.put_bytes_with_receipt(
                artifact_id, archive, media_type="application/zip"
            ).artifact
        else:
            if (
                taxonomy_cache_archive_digest(self.artifacts.read(artifact_id))
                != digest
            ):
                raise DataReleaseError(
                    "MAPPING_AUTOMATIC_TAXONOMY_MISMATCH",
                    "retained taxonomy differs from the validated original",
                )
        return ArtifactRefV1(
            artifact_id=record.artifact_id,
            content_hash=record.content_hash,
            media_type=record.media_type,
            role=TAXONOMY_CACHE_ARCHIVE_ROLE,
        )


@dataclass(frozen=True)
class _AutomaticSourceMappingResolver:
    authority: AutomaticSourceMappingAuthority
    request: AutomaticSourceRequestV1
    build_checks: ParserBuildChecks

    def resolve(self, validated: ValidatedOriginalV1) -> IngestionMappingResolutionV1:
        authority, request = self.authority, self.request
        authority.runtime_pin(request)
        original, integrity = validated.original, validated.integrity
        if (
            validated.identity != request.identity
            or original.source.cik != request.cik
            or original.source.accession_number != request.filing.accession_number
            or original.decision_at != original_selection_at(request)
            or original.report.taxonomy_cache_hash != authority.taxonomy_cache_sha256
        ):
            raise DataReleaseError(
                "MAPPING_AUTOMATIC_SOURCE_MISMATCH",
                "validated original differs from the pinned acquisition",
            )
        refs = []
        if isinstance(request, AutomaticStatementSecIngestionRequestV1):
            if original.report_period_end is None:
                raise DataReleaseError(
                    "STATEMENT_ISSUER_CLASSIFICATION_UNAVAILABLE",
                    "annual statements require an established original report period",
                )
            classification = reproduce_statement_issuer_classification(
                request=IssuerClassificationRequestV1(
                    issuer_id=request.cik,
                    accession_number=original.source.accession_number,
                    report_period_end=original.report_period_end,
                    valuation_at=request.valuation_timestamp,
                ),
                captured_sources=validated.captured_sources,
                content=authority.content,
                validated=validated
                if request.issuer_classification_policy is not None
                else None,
                artifacts=authority.artifacts,
                source_revision=request.source_revision,
            )
            publication = authority.artifacts.put_with_receipt(
                "annual-statement-issuer-classification-"
                + classification.output_digest,
                classification,
            )
            refs.append(
                ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role="annual-statement-" + classification.protocol,
                )
            )
            require_statement_issuer_scope(classification)
            if request.primary_selection_policy == "reviewed-original-primary-row-v1":
                require_registered_primary_statement_scope(original)
            else:
                scope = select_primary_statement_scope(
                    original,
                    cash_relations=request.statement_profile.cash_policy is not None,
                    cash_policy=request.statement_profile.cash_policy
                    or "source-primary-cash-relations-v1",
                )
                publication = authority.artifacts.put_with_receipt(
                    "primary-statement-scope-v1:" + sha256_digest(scope),
                    scope,
                    (original.source.content_hash, original.source.parser_input_hash),
                )
                refs.append(
                    ArtifactRefV1(
                        artifact_id=publication.artifact.artifact_id,
                        content_hash=publication.artifact.content_hash,
                        media_type=publication.artifact.media_type,
                        role="primary-statement-scope-v1",
                    )
                )
        for identity, record in require_parser_action_evidence(
            original,
            artifacts=authority.artifacts,
            delivery_revision=request.source_revision,
            build_checks=self.build_checks,
        ):
            refs.append(
                ArtifactRefV1(
                    artifact_id=identity,
                    content_hash=record.content_hash,
                    media_type=record.media_type,
                    role=identity.split(":", 1)[0],
                )
            )
        for source in validated.captured_sources:
            refs.append(
                authority._retain_bytes(
                    source.content_hash,
                    media_type=source.media_type,
                    role="sec-original-source-v1",
                )
            )
        for digest in integrity.parser_content_hashes:
            refs.append(
                authority._retain_bytes(
                    digest,
                    media_type="application/json"
                    if integrity.inline_documents
                    and digest == integrity.parser_input_hash
                    else validated.primary_media_type,
                    role="sec-parser-input-v1",
                )
            )
        refs.append(authority._taxonomy_ref(original.report.taxonomy_cache_hash or ""))
        for role, value in (
            ("sec-original-issuer-evidence-v1", original),
            ("sec-issuer-integrity-v1", integrity),
        ):
            publication = authority.artifacts.put_with_receipt(
                role + "-" + sha256_digest(value), value
            )
            refs.append(
                ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role=role,
                )
            )
        unique = {ref.artifact_id: ref for ref in refs}
        common = dict(
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            original=original,
            integrity=integrity,
            security_identity=validated.identity,
            evidence_refs=tuple(unique[key] for key in sorted(unique)),
            mapping_version=request.mapping_version,
        )
        batch_request: AutomaticMappingBatchRequestV1 | StatementMappingBatchRequestV1
        if isinstance(request, AutomaticStatementSecIngestionRequestV1):
            batch_request = StatementMappingBatchRequestV1.model_validate(
                {
                    **common,
                    "statement_profile": request.statement_profile,
                    "primary_selection_policy": request.primary_selection_policy,
                }
            )
        else:
            batch_request = AutomaticMappingBatchRequestV1.model_validate(
                {
                    **common,
                    "model_version": request.model_version,
                    "requirements": automatic_source_requirements_profile(
                        request.model_id, request.requirements_digest
                    ),
                }
            )
        receipt = approve_mapping_batch(
            batch_request,
            artifacts=authority.artifacts,
            trust_roots=authority.trust_roots,
            private_key=authority.private_key,
            build_checks=self.build_checks,
        )
        raw = authority.artifacts.read(
            receipt.decision_publication.artifact.artifact_id
        )
        if hashlib.sha256(raw).hexdigest() != receipt.output_digest:
            raise DataReleaseError(
                "MAPPING_AUTOMATIC_DECISION_HASH_MISMATCH",
                "retained batch decision differs from its digest",
            )
        batch: AutomaticMappingBatchDecisionV1 | StatementMappingBatchDecisionV1
        if isinstance(request, AutomaticStatementSecIngestionRequestV1):
            batch = StatementMappingBatchDecisionV1.model_validate_json(raw)
        else:
            batch = AutomaticMappingBatchDecisionV1.model_validate_json(raw)
        mappings: list[CanonicalMappingV1] = []
        issues: list[IssueV1] = []
        missing: list[str] = []
        for role_decision in batch.roles:
            for outcome in role_decision.proposal_decisions():
                if outcome.status == "abstain":
                    missing.append(role_decision.normalized_field)
                    issues.extend(
                        IssueV1(
                            code=code,
                            field=role_decision.normalized_field,
                            severity=Severity.ERROR,
                            message="automatic source mapping abstained for this original",
                        )
                        for code in outcome.reason_codes
                    )
                    continue
                assert outcome.decision is not None
                raw = authority.artifacts.read(outcome.decision.artifact_id)
                if hashlib.sha256(raw).hexdigest() != outcome.decision.content_hash:
                    raise DataReleaseError(
                        "MAPPING_AUTOMATIC_DECISION_HASH_MISMATCH",
                        "retained role decision differs from its digest",
                    )
                decision = AutomaticMappingDecisionV1.model_validate_json(raw)
                assert decision.mapping is not None
                self.build_checks.verify()
                authority.metadata.publish_mapping(decision.mapping)
                mappings.append(decision.mapping)
        self.build_checks.verify()
        return IngestionMappingResolutionV1(
            mappings=tuple(mappings),
            evidence_ref=receipt.decision_publication.artifact.artifact_id,
            missing_fields=tuple(sorted(set(missing))),
            issues=tuple(issues),
        )
