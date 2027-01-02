"""Provider-neutral issuer classification evidence from retained originals."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .capabilities.source.api import RetainedSourceV1, SourceArtifactV1
from .serialization import sha256_digest
from .source_errors import SnapshotError


class ClassificationModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IssuerClassificationRequestV1(ClassificationModel):
    """Exact historical issuer/original scope; no expected classification values."""

    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    report_period_end: date
    valuation_at: datetime

    @field_validator("valuation_at")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("classification requires a valuation timezone")
        return value.astimezone(UTC)


class IssuerClassificationAttributeV1(ClassificationModel):
    """A source's own classification; not a reference-provider industry mapping."""

    role: Literal["incorporation_jurisdiction", "industry_code"]
    scheme: str = Field(min_length=1)
    value: str = Field(min_length=1)
    source_value: str = Field(min_length=1)
    locator: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("value", "source_value")
    @classmethod
    def canonical_value(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("classification value must use canonical whitespace")
        return value


class IssuerClassificationObservationV1(ClassificationModel):
    """One dated original, retaining incomplete attributes and amendment identity."""

    provider_id: str = Field(min_length=1)
    source_version: str = Field(min_length=1)
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: Literal["10-K", "10-K/A"]
    report_period_end: date
    accepted_at: datetime
    available_at: datetime
    captured_at: datetime
    artifacts: tuple[SourceArtifactV1, ...] = Field(min_length=1)
    attributes: tuple[IssuerClassificationAttributeV1, ...]
    content_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @classmethod
    def build(cls, **values: object) -> IssuerClassificationObservationV1:
        return cls.model_validate({**values, "content_digest": sha256_digest(values)})

    @model_validator(mode="after")
    def canonical_evidence(self) -> IssuerClassificationObservationV1:
        times = (self.accepted_at, self.available_at, self.captured_at)
        if any(x.tzinfo is None or x.utcoffset() is None for x in times):
            raise ValueError("classification source dates require timezones")
        if not self.accepted_at <= self.available_at <= self.captured_at:
            raise ValueError("classification source dates are inconsistent")
        if self.report_period_end > self.accepted_at.date():
            raise ValueError("classification report period is after acceptance")
        if (
            self.artifacts != tuple(sorted(self.artifacts, key=sha256_digest))
            or len({(x.source_id, x.uri) for x in self.artifacts})
            != len(self.artifacts)
            or any(x.captured_at > self.captured_at for x in self.artifacts)
        ):
            raise ValueError("classification originals must be canonical and distinct")
        if self.attributes != tuple(sorted(self.attributes, key=lambda x: x.role)):
            raise ValueError("classification attributes must be in canonical order")
        if len({x.role for x in self.attributes}) != len(self.attributes):
            raise ValueError("classification contains duplicate or conflicting roles")
        hashes = {x.content_sha256 for x in self.artifacts}
        if any(x.source_sha256 not in hashes for x in self.attributes):
            raise ValueError("classification attribute lacks its original bytes")
        if self.content_digest != sha256_digest(
            self.model_dump(exclude={"content_digest"})
        ):
            raise ValueError("classification observation digest does not match content")
        return self


class IssuerClassificationProviderPort(Protocol):
    """Reproduce source classifications without I/O, issuer policy or valuation."""

    provider_id: str

    def reproduce_classification(
        self, *, sources: tuple[RetainedSourceV1, ...]
    ) -> IssuerClassificationObservationV1: ...


class IssuerClassificationEvidenceV1(ClassificationModel):
    """Retain the exact request, every source hash, and all stable refusal codes."""

    protocol: Literal["issuer-classification-v1"] = "issuer-classification-v1"
    request: IssuerClassificationRequestV1
    provider_id: str = Field(min_length=1)
    source_artifacts: tuple[SourceArtifactV1, ...]
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    observation: IssuerClassificationObservationV1 | None
    status: Literal["matched", "refused"]
    issue_codes: tuple[str, ...]
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def canonical_result(self) -> IssuerClassificationEvidenceV1:
        if self.source_artifacts != tuple(
            sorted(self.source_artifacts, key=sha256_digest)
        ):
            raise ValueError("classification input sources are not canonical")
        if self.issue_codes != tuple(sorted(set(self.issue_codes))):
            raise ValueError("classification issues are not canonical")
        if self.status != ("refused" if self.issue_codes else "matched"):
            raise ValueError("classification status differs from its refusals")
        if self.observation is None:
            if "ISSUER_CLASSIFICATION_REPRODUCTION_FAILED" not in self.issue_codes:
                raise ValueError("classification must retain reproduction failure")
        elif (
            self.observation.provider_id != self.provider_id
            or self.observation.artifacts != self.source_artifacts
            or self.issue_codes != _scope_issues(self.request, self.observation)
        ):
            raise ValueError("classification differs from its original scope")
        if self.input_digest != sha256_digest(
            {
                "protocol": self.protocol,
                "request": self.request,
                "provider_id": self.provider_id,
                "source_artifacts": self.source_artifacts,
            }
        ) or self.output_digest != sha256_digest(
            self.model_dump(exclude={"output_digest"})
        ):
            raise ValueError("classification evidence digest does not match content")
        return self


def _scope_issues(
    request: IssuerClassificationRequestV1,
    observation: IssuerClassificationObservationV1,
) -> tuple[str, ...]:
    codes = set()
    if observation.issuer_id != request.issuer_id:
        codes.add("ISSUER_CLASSIFICATION_ISSUER_MISMATCH")
    if observation.accession_number != request.accession_number:
        codes.add("ISSUER_CLASSIFICATION_ACCESSION_MISMATCH")
    if observation.report_period_end != request.report_period_end:
        codes.add("ISSUER_CLASSIFICATION_PERIOD_MISMATCH")
    if observation.form != "10-K":
        codes.add("ISSUER_CLASSIFICATION_AMENDMENT_UNSUPPORTED")
    if observation.available_at > request.valuation_at:
        codes.add("ISSUER_CLASSIFICATION_NOT_AVAILABLE")
    roles = {x.role for x in observation.attributes}
    if "industry_code" not in roles:
        codes.add("ISSUER_CLASSIFICATION_INDUSTRY_MISSING")
    if "incorporation_jurisdiction" not in roles:
        codes.add("ISSUER_CLASSIFICATION_JURISDICTION_MISSING")
    return tuple(sorted(codes))


def reproduce_issuer_classification(
    provider: IssuerClassificationProviderPort,
    *,
    request: IssuerClassificationRequestV1,
    sources: tuple[RetainedSourceV1, ...],
    expected: IssuerClassificationEvidenceV1 | None = None,
) -> IssuerClassificationEvidenceV1:
    """Reproduce before comparing; a content digest is never source authority."""
    artifacts = tuple(
        sorted(
            (
                SourceArtifactV1(
                    source_id=x.source_id,
                    uri=x.uri,
                    source_version=x.source_version,
                    terms_reference=x.terms_reference,
                    captured_at=x.captured_at,
                    content_sha256=hashlib.sha256(x.content).hexdigest(),
                )
                for x in sources
            ),
            key=sha256_digest,
        )
    )
    observation = None
    try:
        candidate = provider.reproduce_classification(
            sources=tuple(sorted(sources, key=lambda x: (x.source_id, x.uri)))
        )
        # Validate at the provider boundary, including adapters using model_copy.
        candidate = IssuerClassificationObservationV1.model_validate_json(
            candidate.model_dump_json()
        )
        if (
            candidate.provider_id != provider.provider_id
            or candidate.artifacts != artifacts
        ):
            raise SnapshotError(
                "ISSUER_CLASSIFICATION_PROVIDER_MISMATCH",
                "classification provider did not bind every exact original",
            )
        observation = candidate
        codes = _scope_issues(request, observation)
    except (ValueError, SnapshotError) as error:
        codes = tuple(
            sorted(
                {"ISSUER_CLASSIFICATION_REPRODUCTION_FAILED"}
                | ({error.code} if isinstance(error, SnapshotError) else set())
            )
        )
    inputs = {
        "protocol": "issuer-classification-v1",
        "request": request,
        "provider_id": provider.provider_id,
        "source_artifacts": artifacts,
    }
    payload = {
        **inputs,
        "input_digest": sha256_digest(inputs),
        "observation": observation,
        "status": "refused" if codes else "matched",
        "issue_codes": codes,
    }
    result = IssuerClassificationEvidenceV1.model_validate(
        {**payload, "output_digest": sha256_digest(payload)}
    )
    if expected is not None and result != expected:
        raise SnapshotError(
            "ISSUER_CLASSIFICATION_REPLAY_MISMATCH",
            "classification no longer reproduces its retained original evidence",
        )
    return result


class IssuerJurisdictionOccurrenceV1(ClassificationModel):
    """Source observations, including unusable candidates, before adoption policy."""

    concept_namespace: str
    concept_local_name: str
    context_id: str | None
    entity_scheme: str | None
    entity_identifier: str | None
    period_start: date | None
    period_end: date | None
    instant: date | None
    dimensions: tuple[tuple[str, str], ...]
    dimension_namespaces: tuple[tuple[str, str | None, str | None], ...]
    has_non_dimensional_content: bool
    is_numeric: bool | None
    unit: str | None
    is_nil: bool
    is_valid: bool
    value: str
    raw_lexical: str
    format_lexical: str | None
    format_namespace: str | None
    format_local_name: str | None
    document_name: str
    document_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    element_path: str
    element_id: str | None
    fact_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class IssuerJurisdictionSourceV1(ClassificationModel):
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: str
    report_period_start: date
    report_period_end: date | None
    accepted_at: datetime
    available_at: datetime
    captured_at: datetime
    artifacts: tuple[SourceArtifactV1, ...] = Field(min_length=1)
    parser_version: str
    parser_input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_execution_evidence: tuple[str, ...]
    occurrences: tuple[IssuerJurisdictionOccurrenceV1, ...]

    @model_validator(mode="after")
    def canonical_source(self) -> IssuerJurisdictionSourceV1:
        keys = [(x.document_name, x.element_path) for x in self.occurrences]
        if keys != sorted(set(keys)):
            raise ValueError(
                "jurisdiction source locations must be ordered and distinct"
            )
        if self.artifacts != tuple(sorted(self.artifacts, key=sha256_digest)):
            raise ValueError("jurisdiction originals must be canonical")
        hashes = {x.content_sha256 for x in self.artifacts}
        if any(x.document_sha256 not in hashes for x in self.occurrences):
            raise ValueError("jurisdiction occurrence lacks its original document")
        times = (self.accepted_at, self.available_at, self.captured_at)
        if any(x.tzinfo is None or x.utcoffset() is None for x in times):
            raise ValueError("jurisdiction source dates require timezones")
        if not self.accepted_at <= self.available_at <= self.captured_at:
            raise ValueError("jurisdiction source dates conflict")
        return self


@dataclass(frozen=True)
class IssuerClassificationSources:
    submissions: tuple[RetainedSourceV1, ...]
    jurisdiction: IssuerJurisdictionSourceV1 | None = None
    issue_codes: tuple[str, ...] = ()


ORIGINAL_CLASSIFICATION_PROVIDER: Literal["sec-submission-original-dei-v2"] = (
    "sec-submission-original-dei-v2"
)
ORIGINAL_CLASSIFICATION_PROFILE = "same-original-header-dei-v1"
_DEI_NAMESPACE = re.compile(r"http://xbrl\.(?:sec\.gov|us)/dei/\d{4}(?:-\d{2}-\d{2})?")
_SEC_TRANSFORM_NAMESPACE = "http://www.sec.gov/inlineXBRL/transformation/2015-08-31"


def _original_jurisdiction_decision(
    header: IssuerClassificationEvidenceV1,
    source: IssuerJurisdictionSourceV1 | None,
    source_issue_codes: tuple[str, ...],
) -> tuple[IssuerClassificationObservationV1 | None, tuple[str, ...]]:
    request = header.request
    codes = set(header.issue_codes) - {"ISSUER_CLASSIFICATION_JURISDICTION_MISSING"}
    codes.update(source_issue_codes)
    observation = header.observation
    if source is None:
        codes.add("ISSUER_CLASSIFICATION_REPRODUCTION_FAILED")
    else:
        if source.issuer_id != request.issuer_id:
            codes.add("ISSUER_CLASSIFICATION_ISSUER_MISMATCH")
        if source.accession_number != request.accession_number:
            codes.add("ISSUER_CLASSIFICATION_ACCESSION_MISMATCH")
        if source.report_period_end != request.report_period_end:
            codes.add("ISSUER_CLASSIFICATION_PERIOD_MISMATCH")
        if source.form != "10-K":
            codes.add("ISSUER_CLASSIFICATION_AMENDMENT_UNSUPPORTED")
        if source.available_at > request.valuation_at:
            codes.add("ISSUER_CLASSIFICATION_NOT_AVAILABLE")
        if observation is not None and source.accepted_at != observation.accepted_at:
            codes.add("ISSUER_CLASSIFICATION_ACCEPTANCE_MISMATCH")
    if observation is None:
        return None, tuple(sorted(codes))
    attributes = {item.role: item for item in observation.attributes}
    header_jurisdiction = attributes.get("incorporation_jurisdiction")
    candidates: list[IssuerJurisdictionOccurrenceV1] = []
    for item in source.occurrences if source is not None else ():
        if (
            _DEI_NAMESPACE.fullmatch(item.concept_namespace) is None
            or item.concept_local_name != "EntityIncorporationStateCountryCode"
        ):
            codes.add("ISSUER_CLASSIFICATION_DEI_NAMESPACE_UNSUPPORTED")
        elif (
            item.entity_scheme != "http://www.sec.gov/CIK"
            or not (item.entity_identifier or "").isascii()
            or not (item.entity_identifier or "").isdigit()
            or int(item.entity_identifier or "0") != int(request.issuer_id)
        ):
            codes.add("ISSUER_CLASSIFICATION_DEI_ISSUER_MISMATCH")
        elif (
            item.context_id is None
            or item.period_start is None
            or source is None
            or item.period_start != source.report_period_start
            or item.period_end != request.report_period_end
            or item.period_start > request.report_period_end
            or item.instant is not None
            or item.dimensions
            or item.dimension_namespaces
            or item.has_non_dimensional_content
            or item.is_numeric is not False
            or item.unit is not None
        ):
            codes.add("ISSUER_CLASSIFICATION_DEI_CONTEXT_UNSUPPORTED")
        elif item.is_nil or not item.is_valid or item.fact_digest is None:
            codes.add("ISSUER_CLASSIFICATION_DEI_VALUE_INVALID")
        elif (
            item.format_lexical is not None
            and (item.format_namespace, item.format_local_name)
            != (_SEC_TRANSFORM_NAMESPACE, "stateprovnameen")
        ) or (
            item.format_lexical is None
            and (
                item.format_namespace is not None or item.format_local_name is not None
            )
        ):
            codes.add("ISSUER_CLASSIFICATION_DEI_TRANSFORM_UNSUPPORTED")
        elif re.fullmatch(r"[A-Z0-9]{2}", item.value) is None:
            codes.add("ISSUER_CLASSIFICATION_DEI_VALUE_UNSUPPORTED")
        else:
            candidates.append(item)
    values = {item.value for item in candidates}
    if len(values) > 1:
        codes.add("ISSUER_CLASSIFICATION_JURISDICTION_AMBIGUOUS")
    if header_jurisdiction is not None and values - {header_jurisdiction.value}:
        codes.add("ISSUER_CLASSIFICATION_JURISDICTION_CONFLICT")
    if header_jurisdiction is None and len(values) == 1:
        selected = candidates[0]
        attributes["incorporation_jurisdiction"] = IssuerClassificationAttributeV1(
            role="incorporation_jurisdiction",
            scheme="sec-state-country-v1",
            value=selected.value,
            source_value=selected.raw_lexical.strip(),
            locator=selected.document_name + "#" + selected.element_path,
            source_sha256=selected.document_sha256,
        )
    if "incorporation_jurisdiction" not in attributes:
        codes.add("ISSUER_CLASSIFICATION_JURISDICTION_MISSING")
    artifacts = tuple(
        sorted(
            set(observation.artifacts) | set(source.artifacts if source else ()),
            key=sha256_digest,
        )
    )
    observation = IssuerClassificationObservationV1.build(
        **observation.model_dump(
            exclude={
                "provider_id",
                "source_version",
                "attributes",
                "artifacts",
                "content_digest",
                "available_at",
                "captured_at",
            }
        ),
        provider_id=ORIGINAL_CLASSIFICATION_PROVIDER,
        source_version=ORIGINAL_CLASSIFICATION_PROFILE,
        attributes=tuple(sorted(attributes.values(), key=lambda x: x.role)),
        artifacts=artifacts,
        available_at=max(
            observation.available_at,
            source.available_at if source else observation.available_at,
        ),
        captured_at=max(
            observation.captured_at,
            source.captured_at if source else observation.captured_at,
        ),
    )
    return observation, tuple(sorted(codes))


class IssuerClassificationEvidenceV2(ClassificationModel):
    protocol: Literal["issuer-classification-v2"] = "issuer-classification-v2"
    provider_id: Literal["sec-submission-original-dei-v2"] = (
        ORIGINAL_CLASSIFICATION_PROVIDER
    )
    request: IssuerClassificationRequestV1
    header: IssuerClassificationEvidenceV1
    jurisdiction_source: IssuerJurisdictionSourceV1 | None
    source_issue_codes: tuple[str, ...]
    source_artifacts: tuple[SourceArtifactV1, ...]
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    observation: IssuerClassificationObservationV1 | None
    status: Literal["matched", "refused"]
    issue_codes: tuple[str, ...]
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def reproduced_decision(self) -> IssuerClassificationEvidenceV2:
        observation, codes = _original_jurisdiction_decision(
            self.header, self.jurisdiction_source, self.source_issue_codes
        )
        if (
            self.request != self.header.request
            or self.source_issue_codes != tuple(sorted(set(self.source_issue_codes)))
            or self.observation != observation
            or self.issue_codes != codes
            or self.status != ("refused" if codes else "matched")
            or self.source_artifacts
            != (observation.artifacts if observation else self.header.source_artifacts)
            or self.input_digest
            != sha256_digest(
                self.model_dump(
                    include={
                        "protocol",
                        "provider_id",
                        "request",
                        "header",
                        "jurisdiction_source",
                        "source_issue_codes",
                    }
                )
            )
            or self.output_digest
            != sha256_digest(self.model_dump(exclude={"output_digest"}))
        ):
            raise ValueError("original classification differs from its source decision")
        return self


IssuerClassificationEvidence = Annotated[
    IssuerClassificationEvidenceV1 | IssuerClassificationEvidenceV2,
    Field(discriminator="protocol"),
]


def classify_original_jurisdiction(
    *,
    header: IssuerClassificationEvidenceV1,
    source: IssuerJurisdictionSourceV1 | None,
    source_issue_codes: tuple[str, ...] = (),
    expected: IssuerClassificationEvidenceV2 | None = None,
) -> IssuerClassificationEvidenceV2:
    observation, codes = _original_jurisdiction_decision(
        header, source, source_issue_codes
    )
    inputs = {
        "protocol": "issuer-classification-v2",
        "provider_id": ORIGINAL_CLASSIFICATION_PROVIDER,
        "request": header.request,
        "header": header,
        "jurisdiction_source": source,
        "source_issue_codes": source_issue_codes,
    }
    payload = {
        **inputs,
        "input_digest": sha256_digest(inputs),
        "source_artifacts": observation.artifacts
        if observation
        else header.source_artifacts,
        "observation": observation,
        "status": "refused" if codes else "matched",
        "issue_codes": codes,
    }
    result = IssuerClassificationEvidenceV2.model_validate(
        {**payload, "output_digest": sha256_digest(payload)}
    )
    if expected is not None and result != expected:
        raise SnapshotError(
            "ISSUER_CLASSIFICATION_REPLAY_MISMATCH",
            "original jurisdiction differs from retained evidence",
        )
    return result
