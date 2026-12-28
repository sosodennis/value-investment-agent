"""Source-bound Q3 noncontrolling-interest absence mapping for CVR."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1
from .registered_noncontrolling_equity import (
    select_registered_wholly_owned_nci_absence_from_report,
)
from .serialization import sha256_digest

Q3_NCI_CIK = "0000019871"
Q3_NCI_ACCESSION = "0000019871-26-000025"
Q3_NCI_PERIOD_END = date(2026, 9, 30)
Q3_NCI_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_NCI_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_NCI_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_NCI_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_NCI_FIELD: Literal["noncontrolling_interests"] = "noncontrolling_interests"


class QuarterlyNoncontrollingInterestMappingDecisionV1(ReleaseModel):
    """A source-backed Q3 NCI absence decision without release authority."""

    protocol: Literal["fundamental.quarterly-nci-decision.v1"] = (
        "fundamental.quarterly-nci-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    value: Decimal | None = None
    unit: Literal["iso4217:USD"] | None = None
    instant: date | None = None
    consolidation_note_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )
    supporting_fact_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(
        self,
    ) -> "QuarterlyNoncontrollingInterestMappingDecisionV1":
        if self.status == "approved":
            if (
                self.reason_codes
                or self.value != Decimal(0)
                or self.unit != "iso4217:USD"
                or self.instant != Q3_NCI_PERIOD_END
                or self.consolidation_note_digest is None
                or self.mapping is None
                or self.mapping.status != "approved"
                or self.mapping.confidence != "high"
                or self.mapping.normalized_field != Q3_NCI_FIELD
                or self.mapping.accounting_rules is None
                or self.mapping.accounting_rules.normalized_field != Q3_NCI_FIELD
                or self.mapping.accounting_rules.issuer_id != Q3_NCI_CIK
                or self.mapping.accounting_rules.accession_number != Q3_NCI_ACCESSION
                or tuple(
                    item.disposition for item in self.mapping.accounting_rules.periods
                )
                != ("confirmed_absent",)
                or not self.supporting_fact_digests
                or not self.evidence_refs
                or not set(self.mapping.evidence_refs) <= set(self.evidence_refs)
            ):
                raise ValueError(
                    "approved NCI absence requires exact source and balance-sheet evidence"
                )
        elif (
            any(
                value is not None
                for value in (
                    self.value,
                    self.unit,
                    self.instant,
                    self.consolidation_note_digest,
                    self.mapping,
                )
            )
            or not self.reason_codes
        ):
            raise ValueError("abstained NCI decisions retain reasons only")
        for values, label in (
            (self.reason_codes, "reason codes"),
            (self.supporting_fact_digests, "supporting digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"NCI {label} must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-noncontrolling-interest-decision-v1:{sha256_digest(self)}"


def map_q3_noncontrolling_interest_absence(
    report: ArelleParseReportV1,
    *,
    source_revision: str,
    evaluator_id: str,
    raw_content_hash: str,
    parser_input_hash: str,
    parser_fact_digest: str,
    report_artifact_hash: str,
    available_at: datetime,
    cutoff_at: datetime,
    artifact_ids: tuple[str, ...] = (),
) -> QuarterlyNoncontrollingInterestMappingDecisionV1:
    """Bind a zero NCI role to the registered wholly-owned Q3 perimeter."""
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

    def abstain(reason: str) -> QuarterlyNoncontrollingInterestMappingDecisionV1:
        return QuarterlyNoncontrollingInterestMappingDecisionV1(
            request_digest=request_digest,
            source_revision=source_revision,
            evaluator_id=evaluator_id,
            status="abstain",
            reason_codes=(reason,),
            evidence_refs=evidence_refs,
            artifact_ids=artifact_ids,
        )

    if any(
        value.tzinfo is None or value.utcoffset() is None
        for value in (available_at, cutoff_at)
    ):
        return abstain("MAPPING_Q3_NCI_TIME_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_NCI_SOURCE_AFTER_CUTOFF")
    if (
        raw_content_hash != Q3_NCI_RAW_CONTENT_HASH
        or parser_input_hash != Q3_NCI_PARSER_INPUT_HASH
        or parser_fact_digest != Q3_NCI_PARSER_FACT_DIGEST
        or report.source_content_hash != parser_input_hash
        or fact_semantic_digest(report) != parser_fact_digest
    ):
        return abstain("MAPPING_Q3_NCI_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_NCI_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_NCI_VALIDATION_PROFILE_MISMATCH")
    if not report.offline or report.blocking_finding_codes():
        return abstain("MAPPING_Q3_NCI_PARSER_VALIDATION_BLOCKED")

    selection = select_registered_wholly_owned_nci_absence_from_report(
        cik=Q3_NCI_CIK,
        accession_number=Q3_NCI_ACCESSION,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        report_period_end=Q3_NCI_PERIOD_END,
        report=report,
    )
    if selection.rules is None or len(selection.selected) != 1:
        return abstain(
            selection.reason_codes[0]
            if selection.reason_codes
            else "MAPPING_Q3_NCI_ABSENCE_WITNESS_INCOMPLETE"
        )

    note_digest = sha256_digest(selection.selected[0])
    evidence_refs = tuple(
        sorted(
            {
                *evidence_refs,
                note_digest,
                *selection.supporting_fact_digests,
            }
        )
    )
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-q3-nci-absence-"
        + sha256_digest(
            (request_digest, note_digest, selection.supporting_fact_digests)
        ),
        source_concept=f"computed:{Q3_NCI_FIELD}",
        normalized_field=Q3_NCI_FIELD,
        mapping_version=selection.rules.policy_version,
        anchor_concept="us-gaap:ConsolidationPolicyTextBlock",
        confidence="high",
        evidence_refs=evidence_refs,
        reviewer=f"automatic:{evaluator_id}",
        status="approved",
        security_scope="issuer",
        accounting_rules=selection.rules,
    )
    return QuarterlyNoncontrollingInterestMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        value=Decimal(0),
        unit="iso4217:USD",
        instant=Q3_NCI_PERIOD_END,
        consolidation_note_digest=note_digest,
        supporting_fact_digests=selection.supporting_fact_digests,
        evidence_refs=evidence_refs,
        artifact_ids=tuple(sorted(set(artifact_ids))),
        mapping=mapping,
    )
