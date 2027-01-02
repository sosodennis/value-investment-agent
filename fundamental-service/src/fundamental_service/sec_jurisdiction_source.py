"""Project checked Arelle observations from the same retained SEC original."""

from __future__ import annotations

from hashlib import sha256
from urllib.parse import urljoin

from .capabilities.source.api import SourceArtifactV1
from .contracts import SecCapturedSourceEvidenceV1, SourceRole
from .data_releases import DataReleaseError
from .ingestion_mapping import ValidatedOriginalV1
from .issuer_classification import (
    ORIGINAL_CLASSIFICATION_PROFILE,
    IssuerJurisdictionOccurrenceV1,
    IssuerJurisdictionSourceV1,
)
from .issuer_release_evidence import verify_original_bytes, verify_original_integrity
from .mapping_input_storage import MappingInputReader
from .parser_action_evidence import require_parser_action_evidence
from .sec_source import SEC_TERMS
from .serialization import sha256_digest
from .snapshots import ContentAddressedStore
from .source_errors import SnapshotError


def original_jurisdiction_source(
    validated: ValidatedOriginalV1,
    *,
    content: ContentAddressedStore,
    artifacts: MappingInputReader,
    source_revision: str,
) -> IssuerJurisdictionSourceV1:
    original, integrity = validated.original, validated.integrity
    report, source = original.report, original.source
    if (
        original.status != "matched"
        or report.jurisdiction_occurrences is None
        or integrity.accession_number != source.accession_number
        or integrity.raw_content_hash != source.content_hash
        or integrity.primary_document_uri != source.uri
        or integrity.parser_input_hash != report.source_content_hash
        or integrity.parser_input_hash != source.parser_input_hash
        or integrity.validation_profile_digest != report.validation_profile_digest
        or integrity.quality_decision != "pass"
    ):
        raise SnapshotError(
            "SEC_CLASSIFICATION_DEI_EVIDENCE_INVALID",
            "jurisdiction requires the checked original's current parser observations",
        )
    if not require_parser_action_evidence(
        original, artifacts=artifacts, delivery_revision=source_revision
    ):
        raise SnapshotError(
            "SEC_CLASSIFICATION_DEI_ACTION_MISSING",
            "jurisdiction requires independently retained parser action evidence",
        )
    byte_hashes = {
        integrity.raw_content_hash,
        integrity.archive_hash,
        integrity.archive_index_hash,
        integrity.normalized_content_hash,
        *integrity.parser_content_hashes,
        *integrity.submission_content_hashes,
        *(item.raw_content_hash for item in integrity.inline_documents),
    }
    contents = {
        digest: content.get(
            digest,
            media_type=(
                "application/json"
                if digest == integrity.archive_index_hash
                or integrity.inline_documents
                and digest == integrity.parser_input_hash
                else "application/octet-stream"
            ),
        )
        for digest in byte_hashes
    }
    try:
        verify_original_integrity(
            original, integrity, parser_version=report.parser_version
        )
        verify_original_bytes(integrity, contents)
    except DataReleaseError as error:
        raise SnapshotError(error.code, str(error)) from error
    captures = tuple(
        item
        for item in validated.captured_sources
        if item.source_id
        in {
            "sec-filing-index",
            "sec-filing",
            "sec-filing-archive",
            "sec-filing-submission",
        }
    )
    submissions = tuple(x for x in captures if x.source_id == "sec-filing-submission")
    primaries = tuple(x for x in captures if x.source_id == "sec-filing")
    expected_sources = {
        "sec-filing": (source.uri, source.content_hash),
        "sec-filing-index": (integrity.archive_index_uri, integrity.archive_index_hash),
        "sec-filing-archive": (integrity.archive_uri, integrity.archive_hash),
        "sec-filing-submission": (
            source.uri.rsplit("/", 1)[0] + "/" + source.accession_number + ".txt",
            submissions[0].content_hash if len(submissions) == 1 else "",
        ),
    }
    if (
        sorted(x.source_id for x in captures) != sorted(expected_sources)
        or len(submissions) != 1
        or len(primaries) != 1
        or primaries[0].content_hash != source.content_hash
        or primaries[0].uri != source.uri
        or (
            integrity.submission_content_hashes
            and integrity.submission_content_hashes != (submissions[0].content_hash,)
        )
    ):
        raise SnapshotError(
            "SEC_CLASSIFICATION_DEI_SOURCE_MISMATCH",
            "jurisdiction source differs from the original capture and integrity proof",
        )
    for capture in captures:
        if (
            (capture.uri, capture.content_hash) != expected_sources[capture.source_id]
            or capture.accession_number != source.accession_number
            or capture.form != source.form
            or capture.role
            is not (
                SourceRole.REFERENCE
                if capture.source_id == "sec-filing-index"
                else SourceRole.FILING
            )
            or capture.http_status != 200
        ):
            raise SnapshotError(
                "SEC_CLASSIFICATION_DEI_SOURCE_MISMATCH",
                "jurisdiction source capture differs from its original filing",
            )
    originals: dict[tuple[str, str], SourceArtifactV1] = {}

    def retain(capture: SecCapturedSourceEvidenceV1) -> None:
        raw = content.get(capture.content_hash, media_type=capture.media_type)
        if sha256(raw).hexdigest() != capture.content_hash:
            raise SnapshotError(
                "SOURCE_HASH_MISMATCH", "jurisdiction source bytes changed"
            )
        artifact = SourceArtifactV1(
            source_id=capture.source_id,
            uri=capture.uri,
            source_version=ORIGINAL_CLASSIFICATION_PROFILE,
            terms_reference=SEC_TERMS,
            content_sha256=capture.content_hash,
            captured_at=capture.captured_at,
        )
        originals[(artifact.source_id, artifact.uri)] = artifact

    for capture in captures:
        retain(capture)
    members = (
        {
            x.document.filename: x.document.content_hash
            for x in integrity.inline_documents
        }
        if integrity.inline_documents
        else {integrity.archive_member_name: integrity.normalized_content_hash}
    )
    facts = {sha256_digest(fact): fact for fact in report.facts}
    annual_starts = {
        fact.period_start
        for fact in report.facts
        if fact.concept.rsplit(":", 1)[-1] == "DocumentPeriodEndDate"
        and fact.namespace_uri is not None
        and fact.period_end == original.report_period_end
    }
    if len(annual_starts) != 1 or None in annual_starts:
        raise SnapshotError(
            "SEC_CLASSIFICATION_DEI_PERIOD_INVALID",
            "original annual context is unresolved",
        )
    annual_start = next(iter(annual_starts))
    assert annual_start is not None
    observations = []
    for occurrence in report.jurisdiction_occurrences:
        if members.get(occurrence.document_name) != occurrence.document_sha256:
            raise SnapshotError(
                "SEC_CLASSIFICATION_DEI_DOCUMENT_MISMATCH",
                "jurisdiction occurrence is outside the original parser members",
            )
        raw = content.get(
            occurrence.document_sha256, media_type=validated.primary_media_type
        )
        if sha256(raw).hexdigest() != occurrence.document_sha256:
            raise SnapshotError(
                "SOURCE_HASH_MISMATCH", "jurisdiction parser member changed"
            )
        artifact = SourceArtifactV1(
            source_id="sec-parser-member",
            uri=urljoin(source.uri, occurrence.document_name),
            source_version=ORIGINAL_CLASSIFICATION_PROFILE,
            terms_reference=SEC_TERMS,
            content_sha256=occurrence.document_sha256,
            captured_at=source.captured_at,
        )
        originals[(artifact.source_id, artifact.uri)] = artifact
        fact = facts.get(occurrence.fact_digest or "")
        observations.append(
            IssuerJurisdictionOccurrenceV1(
                **occurrence.model_dump(
                    exclude={"normalized_lexical", "has_non_dimensional_content"}
                ),
                value=occurrence.normalized_lexical,
                entity_scheme=fact.entity_scheme if fact else None,
                entity_identifier=fact.entity_identifier if fact else None,
                period_start=fact.period_start if fact else None,
                period_end=fact.period_end if fact else None,
                instant=fact.instant if fact else None,
                dimensions=fact.dimensions if fact else (),
                dimension_namespaces=fact.dimension_namespace_uris if fact else (),
                has_non_dimensional_content=occurrence.has_non_dimensional_content,
                is_numeric=fact.is_numeric if fact else None,
                unit=fact.unit if fact else None,
            )
        )
    return IssuerJurisdictionSourceV1(
        issuer_id=source.cik,
        accession_number=source.accession_number,
        form=source.form,
        report_period_start=annual_start,
        report_period_end=original.report_period_end,
        accepted_at=source.available_at,
        available_at=max(x.available_at for x in captures),
        captured_at=max(x.captured_at for x in captures),
        artifacts=tuple(sorted(originals.values(), key=sha256_digest)),
        parser_version=report.parser_version,
        parser_input_sha256=integrity.parser_input_hash,
        parser_report_digest=report.replay_digest(),
        validation_profile_digest=report.validation_profile_digest,
        parser_execution_evidence=tuple(
            sorted(set((*report.validation_evidence, *report.execution_evidence)))
        ),
        occurrences=tuple(observations),
    )
