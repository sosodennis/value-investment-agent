from __future__ import annotations

import re

from .capabilities.source.api import RetainedSourceV1
from .contracts import SecCapturedSourceEvidenceV1, SourceRole
from .data_releases import DataReleaseError
from .ingestion_mapping import ValidatedOriginalV1
from .issuer_classification import (
    IssuerClassificationEvidence,
    IssuerClassificationRequestV1,
    classify_original_jurisdiction,
    reproduce_issuer_classification,
)
from .mapping_input_storage import MappingInputReader
from .sec_classification_source import (
    SEC_CLASSIFICATION_PROFILE,
    SEC_CLASSIFICATION_SOURCE,
    SecSubmissionClassificationProvider,
)
from .sec_jurisdiction_source import original_jurisdiction_source
from .sec_source import SEC_TERMS
from .snapshots import ContentAddressedStore
from .source_errors import SnapshotError


def reproduce_statement_issuer_classification(
    *,
    request: IssuerClassificationRequestV1,
    captured_sources: tuple[SecCapturedSourceEvidenceV1, ...],
    content: ContentAddressedStore,
    validated: ValidatedOriginalV1 | None = None,
    artifacts: MappingInputReader | None = None,
    source_revision: str | None = None,
) -> IssuerClassificationEvidence:
    sources = tuple(
        RetainedSourceV1(
            source_id=SEC_CLASSIFICATION_SOURCE,
            uri=source.uri,
            source_version=SEC_CLASSIFICATION_PROFILE,
            terms_reference=SEC_TERMS,
            content=content.get(source.content_hash, media_type=source.media_type),
            captured_at=source.captured_at,
        )
        for source in captured_sources
        if source.source_id == "sec-filing-submission"
        and source.accession_number == request.accession_number
        and source.form == "10-K"
        and source.role is SourceRole.FILING
        and source.http_status == 200
        and source.available_at <= request.valuation_at
    )
    header = reproduce_issuer_classification(
        SecSubmissionClassificationProvider(), request=request, sources=sources
    )
    if validated is None:
        return header
    if artifacts is None or source_revision is None:
        raise ValueError("original classification requires the parser evidence reader")
    try:
        source = original_jurisdiction_source(
            validated,
            content=content,
            artifacts=artifacts,
            source_revision=source_revision,
        )
    except (SnapshotError, ValueError) as error:
        if isinstance(error, SnapshotError) and error.retryable:
            raise
        return classify_original_jurisdiction(
            header=header,
            source=None,
            source_issue_codes=(
                error.code
                if isinstance(error, SnapshotError)
                else "SEC_CLASSIFICATION_DEI_EVIDENCE_INVALID",
            ),
        )
    return classify_original_jurisdiction(header=header, source=source)


def require_statement_issuer_scope(
    classification: IssuerClassificationEvidence,
) -> None:
    if classification.status != "matched" or classification.observation is None:
        raise DataReleaseError(
            "STATEMENT_ISSUER_CLASSIFICATION_UNAVAILABLE",
            "annual statements require the original's point-in-time SEC classification",
        )
    industry = next(
        attribute
        for attribute in classification.observation.attributes
        if attribute.role == "industry_code"
    )
    if industry.scheme != "sec-sic-v1" or not re.fullmatch(r"[0-9]{4}", industry.value):
        raise DataReleaseError(
            "STATEMENT_ISSUER_CLASSIFICATION_UNSUPPORTED",
            "annual statements require the SEC original's four-digit SIC",
        )
    if 6000 <= int(industry.value) <= 6999:
        raise DataReleaseError(
            "STATEMENT_FINANCIAL_ISSUER_UNSUPPORTED",
            "the registered annual statement profile excludes financial SIC industries",
        )
