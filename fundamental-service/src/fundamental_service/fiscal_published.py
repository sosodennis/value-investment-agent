"""Immutable fiscal transport snapshots, prepared explicitly and served without replay."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Literal, Protocol, TypeVar

from pydantic import BaseModel, Field, model_validator

from .command_artifacts import EvidenceArtifactStore
from .data_releases import ArtifactRefV1, ReleaseModel
from .fiscal_candidate_contracts import FiscalStatementCandidateV3
from .fiscal_read_contracts import (
    FiscalReadRequestV2,
    FiscalReadResultV2,
    FiscalSourceDocumentV1,
    FiscalSourceInspectionV1,
)
from .fiscal_read_projection import assemble_fiscal_result
from .fiscal_release_contracts import (
    FiscalReleaseEnvelopeV2,
    FiscalReleaseManifestV2,
)
from .fiscal_projection_storage import read_projection_result
from .fiscal_statement_policy import fiscal_statement_policy
from .release.publication_codec import PublicationManifest
from .replay import ArtifactPublicationV1, ArtifactRecordV1
from .serialization import canonical_bytes
from .source_errors import SnapshotError

MAX_PUBLISHED_SNAPSHOT_BYTES = 16 * 1024 * 1024
_MAX_PREPARATION_BODY_BYTES = 64 * 1024 * 1024
_Model = TypeVar("_Model", bound=BaseModel)


class PublishedFiscalMetadata(Protocol):
    def get_published_data_release_manifest(
        self, manifest_digest: str
    ) -> PublicationManifest | None: ...
    def get_published_fiscal_identity(
        self, manifest_digest: str
    ) -> tuple[str, str] | None: ...


def snapshot_id(manifest_digest: str) -> str:
    return "fiscal-published-result-v1:" + manifest_digest


def _unavailable(message: str) -> SnapshotError:
    return SnapshotError("FISCAL_PUBLISHED_RESULT_UNAVAILABLE", message)


def _budget(deadline_at: datetime) -> float:
    remaining = (deadline_at - datetime.now(UTC)).total_seconds()
    if remaining <= 0:
        raise SnapshotError(
            "REQUEST_DEADLINE_EXCEEDED",
            "published fiscal read deadline expired",
            retryable=True,
        )
    return remaining


class FiscalPublishedResultV1(ReleaseModel):
    protocol: Literal["fundamental.fiscal-published-result.v1"] = (
        "fundamental.fiscal-published-result.v1"
    )
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    publication_source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    publication_verification_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    quarter: FiscalReadResultV2
    ttm: FiscalReadResultV2

    @model_validator(mode="after")
    def exact_publication(self) -> FiscalPublishedResultV1:
        a, b = self.quarter.binding, self.ttm.binding
        if (
            a.manifest_digest != self.manifest_digest
            or b.manifest_digest != self.manifest_digest
            or a.columns.frequency != "quarter"
            or b.columns.frequency != "ttm"
            or (a.approved, a.scope, a.cutoff_at, a.projection_digest)
            != (b.approved, b.scope, b.cutoff_at, b.projection_digest)
        ):
            raise ValueError("published fiscal snapshot bindings differ")
        return self


class PublishedFiscalStatementReader:
    """Read only the publication index and the snapshot's own retained bytes/status."""

    def __init__(
        self, metadata: PublishedFiscalMetadata, artifacts: EvidenceArtifactStore
    ) -> None:
        self.metadata, self.artifacts = metadata, artifacts

    def read(
        self, request: FiscalReadRequestV2, *, deadline_at: datetime
    ) -> FiscalReadResultV2:
        _budget(deadline_at)
        manifest = self.metadata.get_published_data_release_manifest(
            request.manifest_digest
        )
        if not isinstance(manifest, FiscalReleaseManifestV2):
            raise _unavailable("fiscal publication is unavailable")
        if (manifest.scope, manifest.cutoff_at) != (request.scope, request.cutoff_at):
            raise _unavailable("requested publication scope or cutoff differs")
        identity = snapshot_id(request.manifest_digest)

        def before(record: ArtifactRecordV1 | None) -> int:
            _budget(deadline_at)
            if (
                record is None
                or record.artifact_id != identity
                or record.status != "valid"
                or record.retention != "evidence"
                or record.media_type != "application/json"
            ):
                raise _unavailable(
                    "published fiscal snapshot is missing or withdrawn; explicit preparation is required"
                )
            return MAX_PUBLISHED_SNAPSHOT_BYTES

        record, raw = self.artifacts.read_bounded_checked(identity, before=before)
        if (
            len(raw) > MAX_PUBLISHED_SNAPSHOT_BYTES
            or hashlib.sha256(raw).hexdigest() != record.content_hash
        ):
            raise _unavailable("published fiscal snapshot bytes differ")
        try:
            snapshot = FiscalPublishedResultV1.model_validate_json(raw)
        except ValueError as error:
            raise _unavailable("published fiscal snapshot is invalid") from error
        result = snapshot.quarter if request.frequency == "quarter" else snapshot.ttm
        if (
            snapshot.manifest_digest,
            result.binding.scope,
            result.binding.cutoff_at,
        ) != (request.manifest_digest, request.scope, request.cutoff_at):
            raise _unavailable("published fiscal snapshot request binding differs")
        if (
            self.artifacts.get(identity) != record
            or self.metadata.get_published_data_release_manifest(
                request.manifest_digest
            )
            != manifest
        ):
            raise _unavailable("fiscal publication changed during snapshot read")
        _budget(deadline_at)
        return result


def prepare_published_fiscal_snapshot(
    metadata: PublishedFiscalMetadata,
    artifacts: EvidenceArtifactStore,
    manifest_digest: str,
    *,
    deadline_at: datetime,
) -> ArtifactPublicationV1:
    """Explicitly index an already published release; never validate or refresh its sources."""

    def budget() -> float:
        return _budget(deadline_at)

    budget()
    manifest = metadata.get_published_data_release_manifest(manifest_digest)
    identity_record = metadata.get_published_fiscal_identity(manifest_digest)
    if not isinstance(manifest, FiscalReleaseManifestV2) or identity_record is None:
        raise _unavailable(
            "snapshot preparation requires an existing fiscal publication pair"
        )
    identity = snapshot_id(manifest_digest)
    # The normal reader also makes explicit preparation idempotent without re-opening upstream evidence.
    try:
        existing = artifacts.get(identity)
    except SnapshotError as error:
        if error.code != "ARTIFACT_NOT_FOUND":
            raise
    else:
        request = FiscalReadRequestV2(
            manifest_digest=manifest_digest,
            scope=manifest.scope,
            cutoff_at=manifest.cutoff_at,
            frequency="quarter",
        )
        PublishedFiscalStatementReader(metadata, artifacts).read(
            request, deadline_at=deadline_at
        )
        return ArtifactPublicationV1(artifact=existing, wrote=False)

    def raw_reference(ref: ArtifactRefV1) -> bytes:
        budget()
        record, raw = artifacts.read_bounded_checked(
            ref.artifact_id, before=lambda record: _MAX_PREPARATION_BODY_BYTES
        )
        if (
            record.content_hash != ref.content_hash
            or record.media_type != ref.media_type
            or hashlib.sha256(raw).hexdigest() != ref.content_hash
        ):
            raise _unavailable("published immutable preparation reference differs")
        budget()
        return raw

    def load(ref: ArtifactRefV1, model: type[_Model]) -> _Model:
        return model.model_validate_json(raw_reference(ref))

    envelope = load(manifest.envelope_ref, FiscalReleaseEnvelopeV2)
    candidate = load(envelope.approved.candidate_ref, FiscalStatementCandidateV3)
    content = candidate.body.content
    if (
        content.content_digest != envelope.candidate_content_digest
        or content.projection_ref != envelope.projection_ref
    ):
        raise _unavailable("published candidate/projection binding differs")
    policy = fiscal_statement_policy()
    if content.projection_policy_digest != policy.digest:
        raise _unavailable(
            "explicit snapshot preparation requires the original published row policy version"
        )
    projection = read_projection_result(
        raw_reference(envelope.projection_ref),
        role=envelope.projection_ref.role,
        check_deadline=budget,
    )
    sources = []
    for index, use in enumerate(content.source_uses):
        source = json.loads(raw_reference(use.scope.source_validation_ref))
        integrity = source["outcome"]["integrity"]
        sources.append(
            FiscalSourceInspectionV1(
                source_validation_ref=use.scope.source_validation_ref,
                source_document=FiscalSourceDocumentV1(
                    issuer_id=use.scope.issuer_id,
                    accession_number=use.scope.accession_number,
                    primary_document_url=integrity["primary_document_uri"],
                    primary_document_sha256=integrity["raw_content_hash"],
                    archive_member_sha256=integrity["archive_member_hash"],
                ),
                validation_kind=use.scope.validation_kind,
                source_binding_digest=use.scope.source_binding_digest,
                raw_report_digest=use.scope.raw_report_digest,
                parser_action_refs=use.scope.parser_action_refs,
                witness_ref=use.scope.witness_ref,
                classification_refs=getattr(use, "classification_refs", ()),
                mapping_ref=content.mapping_refs[index * 2],
                mapping_approval_ref=content.mapping_refs[index * 2 + 1],
            )
        )

    def result(frequency: Literal["quarter", "ttm"]) -> FiscalReadResultV2:
        return assemble_fiscal_result(
            FiscalReadRequestV2(
                manifest_digest=manifest_digest,
                scope=manifest.scope,
                cutoff_at=manifest.cutoff_at,
                frequency=frequency,
            ),
            manifest,
            envelope.approved,
            projection,
            tuple(sources),
        )

    snapshot = FiscalPublishedResultV1(
        manifest_digest=manifest_digest,
        publication_source_revision=identity_record[0],
        publication_verification_digest=identity_record[1],
        quarter=result("quarter"),
        ttm=result("ttm"),
    )
    raw = canonical_bytes(snapshot)
    if len(raw) > MAX_PUBLISHED_SNAPSHOT_BYTES:
        raise _unavailable("published fiscal snapshot exceeds its payload bound")
    budget()
    return artifacts.put_bytes_with_receipt(
        identity, raw, (), media_type="application/json", publication_budget=budget
    )
