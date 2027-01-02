"""Source-bound Q3 cash selection from one verified parser report.

This owner emits a mapping decision only.  It does not publish canonical facts,
release a capital snapshot, or decide the held-for-sale perimeter.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1, MappingObservationScopeV1
from .serialization import sha256_digest


Q3_CASH_ACCESSION = "0000019871-26-000025"
Q3_CASH_CIK = "0000019871"
Q3_CASH_PERIOD_END = date(2026, 9, 30)
Q3_CASH_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_CASH_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_CASH_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_CASH_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_CASH_CONCEPT = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
Q3_CASH_FIELD: Literal["cash_and_equivalents"] = "cash_and_equivalents"


class QuarterlyCashMappingDecisionV1(ReleaseModel):
    """A source-bound cash mapping decision without release authority."""

    protocol: Literal["fundamental.quarterly-cash-mapping-decision.v1"] = (
        "fundamental.quarterly-cash-mapping-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    normalized_field: Literal["cash_and_equivalents"] = Q3_CASH_FIELD
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    value: Decimal | None = None
    unit: str | None = None
    instant: date | None = None
    eligible_observation_digests: tuple[str, ...] = ()
    rejected_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyCashMappingDecisionV1":
        if self.status == "approved":
            if self.reason_codes or self.mapping is None:
                raise ValueError("approved cash decisions require one mapping")
            if self.value is None or self.unit != "iso4217:USD":
                raise ValueError("approved cash decisions require a USD value")
            if self.instant != Q3_CASH_PERIOD_END:
                raise ValueError("approved cash decisions require the Q3 instant")
            if not self.eligible_observation_digests or not self.evidence_refs:
                raise ValueError("approved cash decisions require evidence")
        elif self.mapping is not None or not self.reason_codes:
            raise ValueError("abstained cash decisions retain reasons only")
        if self.eligible_observation_digests != tuple(
            sorted(set(self.eligible_observation_digests))
        ):
            raise ValueError("cash observation digests must be ordered and unique")
        if self.rejected_observation_digests != tuple(
            sorted(set(self.rejected_observation_digests))
        ):
            raise ValueError("rejected cash digests must be ordered and unique")
        if self.evidence_refs != tuple(sorted(set(self.evidence_refs))):
            raise ValueError("cash evidence refs must be ordered and unique")
        if self.artifact_ids != tuple(sorted(set(self.artifact_ids))):
            raise ValueError("cash artifact IDs must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-cash-mapping-decision-v1:{sha256_digest(self)}"


def _cash_observations(report: ArelleParseReportV1) -> tuple[ParsedXbrlFactV1, ...]:
    return tuple(
        fact
        for fact in report.facts
        if fact.concept == Q3_CASH_CONCEPT
        and fact.entity_identifier == Q3_CASH_CIK
        and fact.instant == Q3_CASH_PERIOD_END
        and fact.unit == "iso4217:USD"
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.is_numeric
    )


def _decimal_value(fact: ParsedXbrlFactV1) -> Decimal | None:
    try:
        value = Decimal(fact.value)
    except (InvalidOperation, ValueError):
        return None
    return value if value.is_finite() else None


def map_q3_cash(
    report: ArelleParseReportV1,
    *,
    source_revision: str,
    evaluator_id: str,
    raw_content_hash: str = Q3_CASH_RAW_CONTENT_HASH,
    parser_input_hash: str = Q3_CASH_PARSER_INPUT_HASH,
    parser_fact_digest: str = Q3_CASH_PARSER_FACT_DIGEST,
    report_artifact_hash: str,
    cutoff_at: datetime,
    artifact_ids: tuple[str, ...] = (),
) -> QuarterlyCashMappingDecisionV1:
    """Select consolidated Q3 cash after replay and source identity checks."""
    request_payload = {
        "source_revision": source_revision,
        "evaluator_id": evaluator_id,
        "raw_content_hash": raw_content_hash,
        "parser_input_hash": parser_input_hash,
        "parser_fact_digest": parser_fact_digest,
        "report_artifact_hash": report_artifact_hash,
        "cutoff_at": cutoff_at,
    }
    request_digest = sha256_digest(request_payload)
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

    def abstain(code: str) -> QuarterlyCashMappingDecisionV1:
        return QuarterlyCashMappingDecisionV1(
            request_digest=request_digest,
            source_revision=source_revision,
            evaluator_id=evaluator_id,
            status="abstain",
            reason_codes=(code,),
            evidence_refs=evidence_refs,
            artifact_ids=artifact_ids,
        )

    if cutoff_at.tzinfo is None or cutoff_at.utcoffset() is None:
        return abstain("MAPPING_Q3_CASH_CUTOFF_UNAWARE")
    if raw_content_hash != Q3_CASH_RAW_CONTENT_HASH:
        return abstain("MAPPING_Q3_CASH_SOURCE_IDENTITY_MISMATCH")
    if parser_input_hash != Q3_CASH_PARSER_INPUT_HASH:
        return abstain("MAPPING_Q3_CASH_SOURCE_IDENTITY_MISMATCH")
    if parser_fact_digest != Q3_CASH_PARSER_FACT_DIGEST:
        return abstain("MAPPING_Q3_CASH_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_CASH_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_CASH_VALIDATION_PROFILE_MISMATCH")
    if not report.offline:
        return abstain("MAPPING_Q3_CASH_REPORT_NOT_OFFLINE")
    if report.source_content_hash != parser_input_hash:
        return abstain("MAPPING_Q3_CASH_PARSER_INPUT_MISMATCH")
    if fact_semantic_digest(report) != parser_fact_digest:
        return abstain("MAPPING_Q3_CASH_FACT_DIGEST_MISMATCH")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_CASH_PARSER_VALIDATION_BLOCKED")
    if Q3_CASH_PERIOD_END > cutoff_at.date():
        return abstain("MAPPING_Q3_CASH_PERIOD_AFTER_CUTOFF")

    observations = _cash_observations(report)
    if not observations:
        return abstain("MAPPING_Q3_CASH_EVIDENCE_MISSING")
    values = {_decimal_value(fact) for fact in observations}
    if None in values:
        return abstain("MAPPING_Q3_CASH_VALUE_INVALID")
    if len(values) != 1:
        return abstain("MAPPING_Q3_CASH_CONFLICT")
    value = next(iter(values))
    assert value is not None
    eligible_observation_digests = tuple(
        sorted({sha256_digest(fact) for fact in observations})
    )
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-cash-" + request_digest,
        source_concept=Q3_CASH_CONCEPT,
        normalized_field=Q3_CASH_FIELD,
        mapping_version="quarterly-cvr-cash-v1",
        anchor_concept=Q3_CASH_CONCEPT,
        confidence="high",
        evidence_refs=evidence_refs,
        reviewer=f"automatic:{evaluator_id}",
        status="approved",
        security_scope="issuer",
        observation_scope=MappingObservationScopeV1(
            issuer_id=Q3_CASH_CIK,
            accession_number=Q3_CASH_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            parser_replay_digest=report.replay_digest(),
            observation_digests=eligible_observation_digests,
        ),
    )
    return QuarterlyCashMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        value=value,
        unit="iso4217:USD",
        instant=Q3_CASH_PERIOD_END,
        eligible_observation_digests=eligible_observation_digests,
        evidence_refs=evidence_refs,
        artifact_ids=artifact_ids,
        mapping=mapping,
    )
