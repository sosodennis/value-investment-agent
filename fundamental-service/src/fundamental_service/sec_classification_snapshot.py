"""Read exact complete submissions already retained by SEC acquisition."""

from __future__ import annotations

from hashlib import sha256

from .contracts import SourceRole, SourceSnapshotV1
from .issuer_classification import (
    IssuerClassificationRequestV1,
    IssuerClassificationSources,
)
from .issuer_market_preparation import IssuerMarketPreparationRequestV1
from .ingestion_mapping import ValidatedOriginalV1
from .original_preparation import OriginalPreparation
from .mapping_input_storage import MappingInputReader
from .sec_jurisdiction_source import original_jurisdiction_source
from .sec_classification_source import (
    SEC_CLASSIFICATION_PROFILE,
    SEC_CLASSIFICATION_SOURCE,
)
from .sec_source import SEC_TERMS
from .snapshots import ContentAddressedStore
from .source_errors import SnapshotError
from .capabilities.source.api import RetainedSourceV1


class SecSnapshotClassificationSources:
    def __init__(
        self,
        content: ContentAddressedStore,
        *,
        originals: OriginalPreparation | None = None,
        artifacts: MappingInputReader | None = None,
    ) -> None:
        self._content = content
        self._originals = originals
        self._artifacts = artifacts

    def retained_sources(
        self, request: IssuerMarketPreparationRequestV1, snapshot: SourceSnapshotV1
    ) -> IssuerClassificationSources:
        submissions = self._submission_sources(request.classification_request, snapshot)
        reference = request.original_validation
        if reference is None:
            return IssuerClassificationSources(submissions)
        try:
            if self._originals is None or self._artifacts is None:
                raise SnapshotError(
                    "SEC_CLASSIFICATION_DEI_READER_UNAVAILABLE",
                    "original validation reader is not configured",
                )
            if (
                self._originals.reference(reference.artifact_id, reference.role)
                != reference
            ):
                raise SnapshotError(
                    "SEC_CLASSIFICATION_DEI_SOURCE_MISMATCH",
                    "original validation reference differs",
                )
            validation = self._originals.read_validation(reference.artifact_id)
            original = validation.original
            if (
                original is None
                or validation.integrity is None
                or validation.primary_media_type is None
            ):
                raise SnapshotError(
                    "SEC_CLASSIFICATION_DEI_EVIDENCE_INVALID",
                    "original validation is incomplete",
                )
            primary_records = tuple(
                x
                for x in snapshot.source_records
                if x.source_id == "sec-filing"
                and x.accession_number
                == request.classification_request.accession_number
            )
            if (
                len(primary_records) != 1
                or primary_records[0].content_hash != original.source.content_hash
                or primary_records[0].uri != original.source.uri
                or (
                    validation.integrity.submission_content_hashes
                    and validation.integrity.submission_content_hashes
                    != (sha256(submissions[0].content).hexdigest(),)
                )
                or tuple(
                    x.content_hash
                    for x in validation.captured_sources
                    if x.source_id == "sec-filing-submission"
                )
                != (sha256(submissions[0].content).hexdigest(),)
                or original.source.cik != snapshot.identity.issuer_id
                or original.source.accession_number
                != request.classification_request.accession_number
                or original.report_period_end
                != request.classification_request.report_period_end
                or original.decision_at > request.classification_request.valuation_at
            ):
                raise SnapshotError(
                    "SEC_CLASSIFICATION_DEI_SOURCE_MISMATCH",
                    "original validation differs from the snapshot",
                )
            jurisdiction = original_jurisdiction_source(
                ValidatedOriginalV1(
                    identity=snapshot.identity,
                    original=original,
                    integrity=validation.integrity,
                    captured_sources=validation.captured_sources,
                    primary_media_type=validation.primary_media_type,
                ),
                content=self._content,
                artifacts=self._artifacts,
                source_revision=request.source_revision,
            )
            return IssuerClassificationSources(submissions, jurisdiction)
        except (SnapshotError, ValueError) as error:
            if isinstance(error, SnapshotError) and error.retryable:
                raise
            return IssuerClassificationSources(
                submissions,
                issue_codes=(
                    error.code
                    if isinstance(error, SnapshotError)
                    else "SEC_CLASSIFICATION_DEI_EVIDENCE_INVALID",
                ),
            )

    def _submission_sources(
        self, request: IssuerClassificationRequestV1, snapshot: SourceSnapshotV1
    ) -> tuple[RetainedSourceV1, ...]:
        records = tuple(
            item
            for item in snapshot.source_records
            if item.source_id == "sec-filing-submission"
            and item.accession_number == request.accession_number
        )
        if len(records) != 1:
            raise SnapshotError(
                "SEC_CLASSIFICATION_SUBMISSION_MISSING"
                if not records
                else "SEC_CLASSIFICATION_SUBMISSION_AMBIGUOUS",
                "classification requires exactly one retained accession-bound submission",
            )
        record = records[0]
        if (
            snapshot.identity.issuer_id != request.issuer_id
            or snapshot.valuation_timestamp != request.valuation_at
            or record.role is not SourceRole.FILING
            or record.http_status != 200
            or record.form != "10-K"
            or record.is_amendment
            or record.available_at > request.valuation_at
            or record.captured_at > snapshot.captured_at
            or record.terms_reference != SEC_TERMS
        ):
            raise SnapshotError(
                "SEC_CLASSIFICATION_SUBMISSION_CONTEXT_MISMATCH",
                "retained submission differs from the original point-in-time context",
            )
        raw = self._content.get(record.content_hash, media_type=record.media_type)
        if sha256(raw).hexdigest() != record.content_hash:
            raise SnapshotError(
                "SOURCE_HASH_MISMATCH", "classification submission bytes changed"
            )
        return (
            RetainedSourceV1(
                source_id=SEC_CLASSIFICATION_SOURCE,
                uri=record.uri,
                source_version=SEC_CLASSIFICATION_PROFILE,
                terms_reference=record.terms_reference,
                content=raw,
                captured_at=record.captured_at,
            ),
        )
