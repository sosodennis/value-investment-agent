"""Source-bound CVR Q3 preferred-share and claim witnesses without valuation authority."""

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
Q3_PREFERRED_CLAIMS_FIELD: Literal["preferred_claims"] = "preferred_claims"


class PreferredClaimsAbsenceWitnessV1(ReleaseModel):
    """Prove a zero preferred-equity claim from a same-instant zero share count."""

    protocol: Literal["sec-preferred-claims-none-outstanding-v1"] = (
        "sec-preferred-claims-none-outstanding-v1"
    )
    policy_version: Literal["quarterly-cvr-preferred-claims-zero-outstanding-v1"] = (
        "quarterly-cvr-preferred-claims-zero-outstanding-v1"
    )
    issuer_id: str = Field(pattern=r"^\d{10}$")
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_replay_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    available_at: datetime
    cutoff_at: datetime
    period_end: date
    claim_unit: Literal["iso4217:USD"] = "iso4217:USD"
    outstanding_shares_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    authorized_shares_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    reported_value_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    def source_fact_digests(self) -> tuple[str, ...]:
        return tuple(
            sorted(
                {
                    self.outstanding_shares_fact_digest,
                    self.authorized_shares_fact_digest,
                    self.reported_value_fact_digest,
                }
            )
        )

    @model_validator(mode="after")
    def witness_is_canonical(self) -> "PreferredClaimsAbsenceWitnessV1":
        if (
            self.issuer_id != Q3_PREFERRED_CIK
            or self.accession_number != Q3_PREFERRED_ACCESSION
            or self.raw_content_hash != Q3_PREFERRED_RAW_CONTENT_HASH
            or self.parser_input_hash != Q3_PREFERRED_PARSER_INPUT_HASH
            or self.parser_fact_digest != Q3_PREFERRED_PARSER_FACT_DIGEST
            or self.period_end != Q3_PREFERRED_PERIOD_END
            or any(
                value.tzinfo is None or value.utcoffset() is None
                for value in (self.available_at, self.cutoff_at)
            )
            or self.available_at > self.cutoff_at
            or len(
                {
                    self.outstanding_shares_fact_digest,
                    self.authorized_shares_fact_digest,
                    self.reported_value_fact_digest,
                }
            )
            != 3
        ):
            raise ValueError("preferred-claims absence witness identity differs")
        return self


class QuarterlyPreferredStockMappingDecisionV1(ReleaseModel):
    """Bind the share count and any derived USD claim to one Q3 source package."""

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
    preferred_claims_value: Decimal | None = None
    preferred_claims_unit: str | None = None
    preferred_claims_reason_codes: tuple[str, ...] = ()
    preferred_claims_mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    preferred_claims_witness: PreferredClaimsAbsenceWitnessV1 | None = Field(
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
            if self.preferred_claims_mapping is None:
                if (
                    self.preferred_claims_value is not None
                    or self.preferred_claims_unit is not None
                    or self.preferred_claims_witness is not None
                    or not self.preferred_claims_reason_codes
                ):
                    raise ValueError(
                        "unresolved preferred claims require a reason and no value"
                    )
            else:
                witness = self.preferred_claims_witness
                claims_mapping = self.preferred_claims_mapping
                if (
                    self.value != 0
                    or self.perimeter_status != "none_outstanding_witness"
                    or self.preferred_claims_value != 0
                    or self.preferred_claims_unit != "iso4217:USD"
                    or self.preferred_claims_reason_codes
                    or witness is None
                    or claims_mapping.status != "approved"
                    or claims_mapping.confidence != "high"
                    or claims_mapping.normalized_field != "preferred_claims"
                    or claims_mapping.mapping_version
                    != "quarterly-cvr-preferred-claims-zero-outstanding-v1"
                    or claims_mapping.evidence_refs
                    != tuple(sorted(set(claims_mapping.evidence_refs)))
                    or not set(
                        (
                            witness.outstanding_shares_fact_digest,
                            witness.authorized_shares_fact_digest,
                            witness.reported_value_fact_digest,
                            sha256_digest(witness),
                        )
                    )
                    <= set(claims_mapping.evidence_refs)
                    or not set(claims_mapping.evidence_refs) <= set(self.evidence_refs)
                    or claims_mapping.observation_scope is None
                    or claims_mapping.observation_scope.issuer_id != witness.issuer_id
                    or claims_mapping.observation_scope.accession_number
                    != witness.accession_number
                    or claims_mapping.observation_scope.raw_content_hash
                    != witness.raw_content_hash
                    or claims_mapping.observation_scope.parser_input_hash
                    != witness.parser_input_hash
                    or claims_mapping.observation_scope.parser_replay_digest
                    != witness.parser_replay_digest
                    or set(claims_mapping.observation_scope.observation_digests)
                    != {
                        witness.outstanding_shares_fact_digest,
                        witness.authorized_shares_fact_digest,
                        witness.reported_value_fact_digest,
                    }
                    or not {
                        witness.raw_content_hash,
                        witness.parser_input_hash,
                        witness.parser_fact_digest,
                        witness.report_artifact_hash,
                    }
                    <= set(claims_mapping.evidence_refs)
                ):
                    raise ValueError(
                        "preferred claims require a source-bound zero-share witness"
                    )
        elif self.mapping is not None or not self.reason_codes:
            raise ValueError("abstained preferred-share decisions retain reasons only")
        elif any(
            value is not None
            for value in (
                self.preferred_claims_value,
                self.preferred_claims_unit,
                self.preferred_claims_mapping,
                self.preferred_claims_witness,
            )
        ):
            raise ValueError("abstained preferred shares cannot retain claim values")
        for values, label in (
            (self.reason_codes, "reason codes"),
            (self.eligible_observation_digests, "observation digests"),
            (self.rejected_observation_digests, "rejected observation digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
            (self.preferred_claims_reason_codes, "claim reason codes"),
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


def _preferred_claims_supporting_fact(
    report: ArelleParseReportV1,
    *,
    concept: str,
    unit: str,
    value: str,
    context_id: str,
) -> ParsedXbrlFactV1 | None:
    matches = tuple(
        fact
        for fact in report.facts
        if fact.concept == concept
        and fact.entity_identifier == Q3_PREFERRED_CIK
        and fact.instant == Q3_PREFERRED_PERIOD_END
        and fact.unit == unit
        and fact.value == value
        and fact.context_id == context_id
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope == "unspecified"
    )
    return matches[0] if len(matches) == 1 else None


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
    preferred_claims_mapping = None
    preferred_claims_witness = None
    preferred_claims_value = None
    preferred_claims_unit = None
    preferred_claims_reason_codes: tuple[str, ...] = (
        "MAPPING_Q3_PREFERRED_CLAIMS_SHARES_OUTSTANDING",
    )
    if value == 0 and len(observations) == 1:
        share_fact = observations[0]
        authorized_fact = _preferred_claims_supporting_fact(
            report,
            concept="us-gaap:PreferredStockSharesAuthorized",
            unit="xbrli:shares",
            value="500000",
            context_id=share_fact.context_id,
        )
        reported_value_fact = _preferred_claims_supporting_fact(
            report,
            concept="us-gaap:PreferredStockValue",
            unit="iso4217:USD",
            value="",
            context_id=share_fact.context_id,
        )
        if authorized_fact is None or reported_value_fact is None:
            preferred_claims_reason_codes = (
                "MAPPING_Q3_PREFERRED_CLAIMS_WITNESS_INCOMPLETE",
            )
        else:
            preferred_claims_witness = PreferredClaimsAbsenceWitnessV1(
                issuer_id=Q3_PREFERRED_CIK,
                accession_number=Q3_PREFERRED_ACCESSION,
                raw_content_hash=raw_content_hash,
                parser_input_hash=parser_input_hash,
                parser_fact_digest=parser_fact_digest,
                report_artifact_hash=report_artifact_hash,
                parser_replay_digest=report.replay_digest(),
                available_at=available_at,
                cutoff_at=cutoff_at,
                period_end=Q3_PREFERRED_PERIOD_END,
                outstanding_shares_fact_digest=sha256_digest(share_fact),
                authorized_shares_fact_digest=sha256_digest(authorized_fact),
                reported_value_fact_digest=sha256_digest(reported_value_fact),
            )
            claim_observation_digests = tuple(
                sorted(
                    {
                        sha256_digest(share_fact),
                        sha256_digest(authorized_fact),
                        sha256_digest(reported_value_fact),
                    }
                )
            )
            claim_evidence_refs = tuple(
                sorted(
                    {
                        *evidence_refs,
                        *claim_observation_digests,
                        sha256_digest(preferred_claims_witness),
                    }
                )
            )
            preferred_claims_mapping = CanonicalMappingV1(
                contract_version="fundamental.v1",
                decision_id="quarterly-cvr-preferred-claims-"
                + sha256_digest(
                    (
                        claim_evidence_refs,
                        source_revision,
                    )
                ),
                source_concept=Q3_PREFERRED_CONCEPT,
                normalized_field=Q3_PREFERRED_CLAIMS_FIELD,
                mapping_version=preferred_claims_witness.policy_version,
                anchor_concept=Q3_PREFERRED_CONCEPT,
                confidence="high",
                evidence_refs=claim_evidence_refs,
                reviewer=f"automatic:{evaluator_id}",
                status="approved",
                security_scope="issuer",
                observation_scope=MappingObservationScopeV1(
                    issuer_id=Q3_PREFERRED_CIK,
                    accession_number=Q3_PREFERRED_ACCESSION,
                    raw_content_hash=raw_content_hash,
                    parser_input_hash=parser_input_hash,
                    parser_replay_digest=report.replay_digest(),
                    observation_digests=claim_observation_digests,
                ),
            )
            evidence_refs = tuple(
                sorted(
                    {
                        *evidence_refs,
                        *claim_evidence_refs,
                    }
                )
            )
            preferred_claims_value = Decimal(0)
            preferred_claims_unit = "iso4217:USD"
            preferred_claims_reason_codes = ()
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
        preferred_claims_value=preferred_claims_value,
        preferred_claims_unit=preferred_claims_unit,
        preferred_claims_reason_codes=preferred_claims_reason_codes,
        preferred_claims_mapping=preferred_claims_mapping,
        preferred_claims_witness=preferred_claims_witness,
    )
