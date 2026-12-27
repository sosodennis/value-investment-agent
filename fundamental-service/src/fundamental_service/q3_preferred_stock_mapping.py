"""Source-bound CVR Q3 preferred-share observation without valuation authority."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1, ParsedXbrlFactV1, fact_semantic_digest
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1, MappingObservationScopeV1
from .serialization import sha256_digest

Q3_PREFERRED_ACCESSION = "0000019871-26-000025"
Q3_PREFERRED_CIK = "0000019871"
Q3_PREFERRED_PERIOD_END = date(2026, 9, 30)
Q3_PREFERRED_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_PREFERRED_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_PREFERRED_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_PREFERRED_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_PREFERRED_CONCEPT = "us-gaap:PreferredStockSharesOutstanding"
Q3_PREFERRED_FIELD: Literal["preferred_shares_outstanding"] = (
    "preferred_shares_outstanding"
)


class QuarterlyPreferredStockMappingDecisionV1(ReleaseModel):
    """A source-bound preferred-share observation, separate from USD claims."""

    protocol: Literal["fundamental.quarterly-preferred-stock-decision.v1"] = (
        "fundamental.quarterly-preferred-stock-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    normalized_field: Literal["preferred_shares_outstanding"] = Q3_PREFERRED_FIELD
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    value: Decimal | None = None
    unit: str | None = None
    instant: date | None = None
    perimeter_status: (
        Literal["none_outstanding_witness", "observed_outstanding"] | None
    ) = None
    eligible_observation_digests: tuple[str, ...] = ()
    rejected_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyPreferredStockMappingDecisionV1":
        if self.status == "approved":
            if self.reason_codes or self.mapping is None:
                raise ValueError(
                    "approved preferred-share decisions require one mapping"
                )
            if self.value is None or self.unit != "xbrli:shares":
                raise ValueError("approved preferred-share decisions require shares")
            if self.instant != Q3_PREFERRED_PERIOD_END or self.perimeter_status is None:
                raise ValueError(
                    "approved preferred-share decisions require period scope"
                )
            if not self.eligible_observation_digests or not self.evidence_refs:
                raise ValueError("approved preferred-share decisions require evidence")
        elif self.mapping is not None or not self.reason_codes:
            raise ValueError("abstained preferred-share decisions retain reasons only")
        for values, label in (
            (self.reason_codes, "reason codes"),
            (self.eligible_observation_digests, "observation digests"),
            (self.rejected_observation_digests, "rejected observation digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"preferred-share {label} must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-preferred-stock-decision-v1:{sha256_digest(self)}"


def _preferred_observations(
    report: ArelleParseReportV1,
) -> tuple[ParsedXbrlFactV1, ...]:
    return tuple(
        fact
        for fact in report.facts
        if fact.concept == Q3_PREFERRED_CONCEPT
        and fact.entity_identifier == Q3_PREFERRED_CIK
        and fact.instant == Q3_PREFERRED_PERIOD_END
        and fact.unit == "xbrli:shares"
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope == "unspecified"
        and fact.is_numeric
    )


def _decimal_value(fact: ParsedXbrlFactV1) -> Decimal | None:
    try:
        value = Decimal(fact.value)
    except (InvalidOperation, ValueError):
        return None
    return value if value.is_finite() and value >= 0 else None


def map_q3_preferred_stock(
    report: ArelleParseReportV1,
    *,
    source_revision: str,
    evaluator_id: str,
    raw_content_hash: str = Q3_PREFERRED_RAW_CONTENT_HASH,
    parser_input_hash: str = Q3_PREFERRED_PARSER_INPUT_HASH,
    parser_fact_digest: str = Q3_PREFERRED_PARSER_FACT_DIGEST,
    report_artifact_hash: str,
    available_at: datetime,
    cutoff_at: datetime,
    artifact_ids: tuple[str, ...] = (),
) -> QuarterlyPreferredStockMappingDecisionV1:
    request_digest = sha256_digest(
        {
            "source_revision": source_revision,
            "evaluator_id": evaluator_id,
            "raw_content_hash": raw_content_hash,
            "parser_input_hash": parser_input_hash,
            "parser_fact_digest": parser_fact_digest,
            "report_artifact_hash": report_artifact_hash,
            "available_at": available_at,
            "cutoff_at": cutoff_at,
        }
    )
    evidence_refs = tuple(
        sorted(
            {
                raw_content_hash,
                parser_input_hash,
                parser_fact_digest,
                report_artifact_hash,
            }
        )
    )

    def abstain(code: str) -> QuarterlyPreferredStockMappingDecisionV1:
        return QuarterlyPreferredStockMappingDecisionV1(
            request_digest=request_digest,
            source_revision=source_revision,
            evaluator_id=evaluator_id,
            status="abstain",
            reason_codes=(code,),
            evidence_refs=evidence_refs,
            artifact_ids=artifact_ids,
        )

    if cutoff_at.tzinfo is None or cutoff_at.utcoffset() is None:
        return abstain("MAPPING_Q3_PREFERRED_CUTOFF_UNAWARE")
    if available_at.tzinfo is None or available_at.utcoffset() is None:
        return abstain("MAPPING_Q3_PREFERRED_AVAILABILITY_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_PREFERRED_SOURCE_AFTER_CUTOFF")
    if (raw_content_hash, parser_input_hash, parser_fact_digest) != (
        Q3_PREFERRED_RAW_CONTENT_HASH,
        Q3_PREFERRED_PARSER_INPUT_HASH,
        Q3_PREFERRED_PARSER_FACT_DIGEST,
    ):
        return abstain("MAPPING_Q3_PREFERRED_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_PREFERRED_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_PREFERRED_VALIDATION_PROFILE_MISMATCH")
    if not report.offline:
        return abstain("MAPPING_Q3_PREFERRED_REPORT_NOT_OFFLINE")
    if report.source_content_hash != parser_input_hash:
        return abstain("MAPPING_Q3_PREFERRED_PARSER_INPUT_MISMATCH")
    if fact_semantic_digest(report) != parser_fact_digest:
        return abstain("MAPPING_Q3_PREFERRED_FACT_DIGEST_MISMATCH")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_PREFERRED_PARSER_VALIDATION_BLOCKED")
    observations = _preferred_observations(report)
    if not observations:
        return abstain("MAPPING_Q3_PREFERRED_EVIDENCE_MISSING")
    values = {_decimal_value(fact) for fact in observations}
    if None in values:
        return abstain("MAPPING_Q3_PREFERRED_VALUE_INVALID")
    if len(values) != 1:
        return abstain("MAPPING_Q3_PREFERRED_CONFLICT")
    value = next(iter(values))
    assert value is not None
    digests = tuple(sorted({sha256_digest(fact) for fact in observations}))
    perimeter_status: Literal["none_outstanding_witness", "observed_outstanding"] = (
        "none_outstanding_witness" if value == 0 else "observed_outstanding"
    )
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-preferred-stock-" + request_digest,
        source_concept=Q3_PREFERRED_CONCEPT,
        normalized_field=Q3_PREFERRED_FIELD,
        mapping_version="quarterly-cvr-preferred-shares-v1",
        anchor_concept=Q3_PREFERRED_CONCEPT,
        confidence="high",
        evidence_refs=evidence_refs,
        reviewer=f"automatic:{evaluator_id}",
        status="approved",
        security_scope="issuer",
        observation_scope=MappingObservationScopeV1(
            issuer_id=Q3_PREFERRED_CIK,
            accession_number=Q3_PREFERRED_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            parser_replay_digest=report.replay_digest(),
            observation_digests=digests,
        ),
    )
    return QuarterlyPreferredStockMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        value=value,
        unit="xbrli:shares",
        instant=Q3_PREFERRED_PERIOD_END,
        perimeter_status=perimeter_status,
        eligible_observation_digests=digests,
        evidence_refs=evidence_refs,
        artifact_ids=artifact_ids,
        mapping=mapping,
    )
