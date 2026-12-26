"""Source-bound operating-lease mapping for the retained CVR Q3 filing."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from .accounting_roles import evaluate_period_rule
from .arelle_parser import ArelleParseReportV1, ParsedXbrlFactV1, fact_semantic_digest
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1
from .lease_liability_mapping import (
    LeaseLiabilitySelection,
    select_lease_liability_from_report,
)
from .serialization import sha256_digest

Q3_LEASE_ACCESSION = "0000019871-26-000025"
Q3_LEASE_CIK = "0000019871"
Q3_LEASE_PERIOD_END = date(2026, 9, 30)
Q3_LEASE_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_LEASE_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_LEASE_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_LEASE_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_LEASE_CONCEPT = "us-gaap:OperatingLeaseLiability"
Q3_LEASE_FIELDS = (
    "current_operating_lease_liabilities",
    "long_term_operating_lease_liabilities",
)
_CURRENT_LOCATION = (
    ("us-gaap:BalanceSheetLocationAxis", "us-gaap:OtherCurrentLiabilitiesMember"),
)


class QuarterlyOperatingLeaseMappingDecisionV1(ReleaseModel):
    """A mapping-only decision for the Q3 current and noncurrent lease roles."""

    protocol: Literal["fundamental.quarterly-operating-lease-decision.v1"] = (
        "fundamental.quarterly-operating-lease-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    mapping_version: Literal["quarterly-cvr-operating-lease-v1"] = (
        "quarterly-cvr-operating-lease-v1"
    )
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    current_value: Decimal | None = None
    noncurrent_value: Decimal | None = None
    total_value: Decimal | None = None
    unit: str | None = None
    instant: date | None = None
    eligible_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    mappings: tuple[CanonicalMappingV1, ...] = ()

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyOperatingLeaseMappingDecisionV1":
        if self.status == "approved":
            if self.reason_codes or len(self.mappings) != 2:
                raise ValueError("approved lease decision requires both role mappings")
            if (
                self.current_value is None
                or self.noncurrent_value is None
                or self.total_value is None
                or self.current_value + self.noncurrent_value != self.total_value
                or self.unit != "iso4217:USD"
                or self.instant != Q3_LEASE_PERIOD_END
            ):
                raise ValueError(
                    "approved lease decision requires a reconciled Q3 total"
                )
            if (
                tuple(item.normalized_field for item in self.mappings)
                != Q3_LEASE_FIELDS
            ):
                raise ValueError("approved lease decision must cover both lease roles")
            if any(
                item.status != "approved" or item.accounting_rules is None
                for item in self.mappings
            ):
                raise ValueError("approved lease mappings require accounting rules")
            if len(self.eligible_observation_digests) < 3 or not self.evidence_refs:
                raise ValueError("approved lease decision requires source observations")
        elif (
            self.mappings
            or any(
                value is not None
                for value in (
                    self.current_value,
                    self.noncurrent_value,
                    self.total_value,
                    self.unit,
                    self.instant,
                )
            )
            or not self.reason_codes
        ):
            raise ValueError("abstained lease decision retains reasons only")
        for values, label in (
            (self.reason_codes, "reason codes"),
            (self.eligible_observation_digests, "observation digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"lease {label} must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-operating-lease-decision-v1:{sha256_digest(self)}"


def _selected_value(
    selection: LeaseLiabilitySelection,
) -> tuple[Decimal | None, tuple[ParsedXbrlFactV1, ...]]:
    if selection.rules is None or len(selection.rules.periods) != 1:
        return None, ()
    period = selection.rules.periods[0]
    if period.period.period_end != Q3_LEASE_PERIOD_END or not period.period.instant:
        return None, ()
    references = set(period.source_references())
    facts = tuple(
        fact for fact in selection.selected if sha256_digest(fact) in references
    )
    try:
        value = evaluate_period_rule(selection.rules, period, facts)
    except ValueError:
        return None, ()
    return value, facts


def map_q3_operating_leases(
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
) -> QuarterlyOperatingLeaseMappingDecisionV1:
    """Bind Q3 current and noncurrent operating leases through the lease owner."""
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

    def abstain(reason: str) -> QuarterlyOperatingLeaseMappingDecisionV1:
        return QuarterlyOperatingLeaseMappingDecisionV1(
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
        return abstain("MAPPING_Q3_OPERATING_LEASE_TIME_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_OPERATING_LEASE_SOURCE_AFTER_CUTOFF")
    if Q3_LEASE_PERIOD_END > cutoff_at.date():
        return abstain("MAPPING_Q3_OPERATING_LEASE_PERIOD_AFTER_CUTOFF")
    if (
        raw_content_hash != Q3_LEASE_RAW_CONTENT_HASH
        or parser_input_hash != Q3_LEASE_PARSER_INPUT_HASH
        or parser_fact_digest != Q3_LEASE_PARSER_FACT_DIGEST
        or report.source_content_hash != parser_input_hash
        or fact_semantic_digest(report) != parser_fact_digest
    ):
        return abstain("MAPPING_Q3_OPERATING_LEASE_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_LEASE_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_OPERATING_LEASE_VALIDATION_PROFILE_MISMATCH")
    if not report.offline:
        return abstain("MAPPING_Q3_OPERATING_LEASE_REPORT_NOT_OFFLINE")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_OPERATING_LEASE_PARSER_VALIDATION_BLOCKED")

    current_observations = tuple(
        fact
        for fact in report.facts
        if (
            (fact.concept == Q3_LEASE_CONCEPT and fact.dimensions == _CURRENT_LOCATION)
            or (
                fact.concept == "us-gaap:OperatingLeaseLiabilityCurrent"
                and not fact.dimensions
            )
        )
        and fact.instant == Q3_LEASE_PERIOD_END
    )
    if not current_observations:
        return abstain("MAPPING_LEASE_COMPONENT_MISSING")

    selections = tuple(
        select_lease_liability_from_report(
            report,
            issuer_id=Q3_LEASE_CIK,
            accession_number=Q3_LEASE_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            report_period_end=Q3_LEASE_PERIOD_END,
            normalized_field=role,
            target_instant=Q3_LEASE_PERIOD_END,
        )
        for role in Q3_LEASE_FIELDS
    )
    if any(item.rules is None for item in selections):
        reason_codes = tuple(
            sorted({reason for item in selections for reason in item.reason_codes})
        )
        return abstain(reason_codes[0])

    current_value, current_facts = _selected_value(selections[0])
    noncurrent_value, noncurrent_facts = _selected_value(selections[1])
    if current_value is None or noncurrent_value is None:
        return abstain("MAPPING_Q3_OPERATING_LEASE_COMPONENT_INVALID")
    totals = tuple(
        fact
        for fact in noncurrent_facts
        if fact.concept == Q3_LEASE_CONCEPT and not fact.dimensions
    )
    if len(totals) != 1:
        return abstain("MAPPING_LEASE_COMPONENT_MISSING")
    total_value = Decimal(totals[0].value)
    if current_value + noncurrent_value != total_value:
        return abstain("MAPPING_Q3_OPERATING_LEASE_TOTAL_CONFLICT")
    direct_noncurrent = tuple(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:OperatingLeaseLiabilityNoncurrent"
        and fact.instant == Q3_LEASE_PERIOD_END
        and not fact.dimensions
    )
    if not direct_noncurrent:
        return abstain("MAPPING_LEASE_COMPONENT_MISSING")
    if Decimal(min(direct_noncurrent, key=sha256_digest).value) != noncurrent_value:
        return abstain("MAPPING_OBSERVATION_CONFLICT")

    selected = tuple(
        sorted(
            {
                sha256_digest(fact): fact
                for fact in (
                    *current_facts,
                    *noncurrent_facts,
                    min(direct_noncurrent, key=sha256_digest),
                )
            }.values(),
            key=sha256_digest,
        )
    )
    observation_digests = tuple(sorted(sha256_digest(fact) for fact in selected))
    complete_evidence_refs = tuple(
        sorted(set(evidence_refs) | set(observation_digests))
    )
    mappings = tuple(
        CanonicalMappingV1(
            contract_version="fundamental.v1",
            decision_id="quarterly-operating-lease-"
            + sha256_digest((request_digest, role, observation_digests)),
            source_concept=f"computed:{role}",
            normalized_field=role,
            mapping_version="quarterly-cvr-operating-lease-v1",
            anchor_concept=Q3_LEASE_CONCEPT,
            confidence="high",
            evidence_refs=complete_evidence_refs,
            reviewer=f"automatic:{evaluator_id}",
            status="approved",
            security_scope="issuer",
            accounting_rules=selection.rules,
        )
        for role, selection in zip(Q3_LEASE_FIELDS, selections, strict=True)
    )
    return QuarterlyOperatingLeaseMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        current_value=current_value,
        noncurrent_value=noncurrent_value,
        total_value=total_value,
        unit="iso4217:USD",
        instant=Q3_LEASE_PERIOD_END,
        eligible_observation_digests=observation_digests,
        evidence_refs=complete_evidence_refs,
        artifact_ids=tuple(sorted(set(artifact_ids))),
        mappings=mappings,
    )
