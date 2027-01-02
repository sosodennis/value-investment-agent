"""Source-bound operating-lease mapping for the retained CVR Q3 filing."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .accounting_roles import evaluate_period_rule
from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1
from .lease_liability_mapping import (
    LeaseLiabilitySelection,
    select_lease_liability_from_report,
    select_registered_finance_lease_absence_from_report,
)
from .serialization import sha256_digest
from .xbrl_statement_structure import XbrlFactOccurrenceV1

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


class QuarterlyLeaseWorkingCapitalOverlapEvidenceV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-lease-wc-overlap-evidence.v1"] = (
        "fundamental.quarterly-lease-wc-overlap-evidence.v1"
    )
    issuer_id: str
    accession_number: str
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    period_end: date
    current_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    gross_current_liabilities_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current_value: Decimal = Field(ge=0)
    gross_current_liabilities_value: Decimal = Field(ge=0)
    unit: Literal["iso4217:USD"]
    document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    table_index: int = Field(ge=0)
    current_row_index: int = Field(ge=0)
    gross_current_liabilities_row_index: int = Field(ge=0)
    current_row_path: str = Field(min_length=1)
    gross_current_liabilities_row_path: str = Field(min_length=1)
    current_row_text: str = Field(min_length=1)
    gross_current_liabilities_row_text: str = Field(min_length=1)

    @model_validator(mode="after")
    def row_evidence_is_ordered(
        self,
    ) -> "QuarterlyLeaseWorkingCapitalOverlapEvidenceV1":
        if (
            self.issuer_id != Q3_LEASE_CIK
            or self.accession_number != Q3_LEASE_ACCESSION
            or self.raw_content_hash != Q3_LEASE_RAW_CONTENT_HASH
            or self.parser_input_hash != Q3_LEASE_PARSER_INPUT_HASH
            or self.period_end != Q3_LEASE_PERIOD_END
            or self.document_hash != Q3_LEASE_PARSER_INPUT_HASH
            or self.current_row_index >= self.gross_current_liabilities_row_index
            or self.current_value > self.gross_current_liabilities_value
            or "current portion of operating lease liability"
            not in self.current_row_text.casefold()
            or "total current liabilities"
            not in self.gross_current_liabilities_row_text.casefold()
        ):
            raise ValueError(
                "lease overlap evidence must bind its source line to the gross current-liability parent"
            )
        return self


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
    working_capital_overlap_evidence: (
        QuarterlyLeaseWorkingCapitalOverlapEvidenceV1 | None
    ) = None
    mappings: tuple[CanonicalMappingV1, ...] = ()
    finance_lease_absence_mappings: tuple[CanonicalMappingV1, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyOperatingLeaseMappingDecisionV1":
        if self.status == "approved":
            if (
                self.reason_codes
                or len(self.mappings) != 2
                or self.working_capital_overlap_evidence is None
            ):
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
            if self.finance_lease_absence_mappings and (
                tuple(
                    item.normalized_field
                    for item in self.finance_lease_absence_mappings
                )
                != (
                    "current_finance_lease_liabilities",
                    "long_term_finance_lease_liabilities",
                )
                or any(
                    item.status != "approved" or item.accounting_rules is None
                    for item in self.finance_lease_absence_mappings
                )
                or any(
                    not set(item.evidence_refs) <= set(self.evidence_refs)
                    for item in self.finance_lease_absence_mappings
                )
            ):
                raise ValueError(
                    "finance-lease absence requires both source-bound role mappings"
                )
            if len(self.eligible_observation_digests) < 3 or not self.evidence_refs:
                raise ValueError("approved lease decision requires source observations")
            overlap = self.working_capital_overlap_evidence
            if (
                overlap.current_fact_digest not in self.eligible_observation_digests
                or overlap.gross_current_liabilities_fact_digest
                not in self.evidence_refs
                or overlap.current_value != self.current_value
            ):
                raise ValueError(
                    "lease overlap evidence must identify the mapped current component and its parent"
                )
        elif (
            self.mappings
            or self.finance_lease_absence_mappings
            or self.working_capital_overlap_evidence is not None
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


def _working_capital_overlap_evidence(
    report: ArelleParseReportV1,
    *,
    current_fact: ParsedXbrlFactV1,
    current_value: Decimal,
    raw_content_hash: str,
    parser_input_hash: str,
) -> tuple[QuarterlyLeaseWorkingCapitalOverlapEvidenceV1 | None, str | None]:
    structure = report.statement_structure
    if structure is None or structure.parser_input_hash != parser_input_hash:
        return None, "MAPPING_Q3_OPERATING_LEASE_OVERLAP_EVIDENCE_MISSING"
    parents = tuple(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:LiabilitiesCurrent"
        and fact.namespace_uri == "http://fasb.org/us-gaap/2026"
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier == Q3_LEASE_CIK
        and fact.instant == Q3_LEASE_PERIOD_END
        and fact.period_start is None
        and fact.period_end is None
        and fact.unit == "iso4217:USD"
        and fact.is_numeric
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope == "unspecified"
    )
    if not parents:
        return None, "MAPPING_Q3_OPERATING_LEASE_GROSS_CURRENT_LIABILITIES_MISSING"
    if len(parents) != 1:
        return None, "MAPPING_Q3_OPERATING_LEASE_GROSS_CURRENT_LIABILITIES_CONFLICT"
    parent = parents[0]

    def source_occurrences(
        fact: ParsedXbrlFactV1,
    ) -> tuple[XbrlFactOccurrenceV1, ...]:
        digest = sha256_digest(fact)
        return tuple(
            occurrence
            for occurrence in structure.occurrences
            if occurrence.fact_digest == digest
            and occurrence.concept == fact.concept
            and occurrence.context_id == fact.context_id
            and occurrence.document_hash == parser_input_hash
            and occurrence.table_index is not None
            and occurrence.row_index is not None
            and occurrence.row_path is not None
        )

    current_occurrences = source_occurrences(current_fact)
    parent_occurrences = source_occurrences(parent)
    if len(current_occurrences) != 1 or len(parent_occurrences) != 1:
        return None, "MAPPING_Q3_OPERATING_LEASE_OVERLAP_EVIDENCE_AMBIGUOUS"
    current_row = current_occurrences[0]
    parent_row = parent_occurrences[0]
    current_table_index = current_row.table_index
    current_row_index = current_row.row_index
    current_row_path = current_row.row_path
    parent_table_index = parent_row.table_index
    parent_row_index = parent_row.row_index
    parent_row_path = parent_row.row_path
    if (
        current_table_index is None
        or current_row_index is None
        or current_row_path is None
        or parent_table_index is None
        or parent_row_index is None
        or parent_row_path is None
        or current_table_index != parent_table_index
        or current_row_index >= parent_row_index
        or "current portion of operating lease liability"
        not in current_row.row_text.casefold()
        or "total current liabilities" not in parent_row.row_text.casefold()
    ):
        return None, "MAPPING_Q3_OPERATING_LEASE_OVERLAP_EVIDENCE_MISMATCH"
    try:
        parent_value = Decimal(parent.value)
    except InvalidOperation:
        return None, "MAPPING_Q3_OPERATING_LEASE_OVERLAP_AMOUNT_INVALID"
    if not parent_value.is_finite() or parent_value < current_value:
        return None, "MAPPING_Q3_OPERATING_LEASE_OVERLAP_AMOUNT_INVALID"

    return (
        QuarterlyLeaseWorkingCapitalOverlapEvidenceV1(
            issuer_id=Q3_LEASE_CIK,
            accession_number=Q3_LEASE_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            period_end=Q3_LEASE_PERIOD_END,
            current_fact_digest=sha256_digest(current_fact),
            gross_current_liabilities_fact_digest=sha256_digest(parent),
            current_value=current_value,
            gross_current_liabilities_value=parent_value,
            unit="iso4217:USD",
            document_hash=parser_input_hash,
            table_index=current_table_index,
            current_row_index=current_row_index,
            gross_current_liabilities_row_index=parent_row_index,
            current_row_path=current_row_path,
            gross_current_liabilities_row_path=parent_row_path,
            current_row_text=current_row.row_text,
            gross_current_liabilities_row_text=parent_row.row_text,
        ),
        None,
    )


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
    if len(current_facts) != 1:
        return abstain("MAPPING_Q3_OPERATING_LEASE_CURRENT_COMPONENT_AMBIGUOUS")
    overlap_evidence, overlap_reason = _working_capital_overlap_evidence(
        report,
        current_fact=current_facts[0],
        current_value=current_value,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
    )
    if overlap_reason is not None or overlap_evidence is None:
        return abstain(
            overlap_reason or "MAPPING_Q3_OPERATING_LEASE_OVERLAP_EVIDENCE_MISSING"
        )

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
        sorted(
            set(evidence_refs)
            | set(observation_digests)
            | {
                overlap_evidence.gross_current_liabilities_fact_digest,
                sha256_digest(overlap_evidence),
            }
        )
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
    finance_roles = (
        "current_finance_lease_liabilities",
        "long_term_finance_lease_liabilities",
    )
    finance_selections = tuple(
        select_registered_finance_lease_absence_from_report(
            cik=Q3_LEASE_CIK,
            accession_number=Q3_LEASE_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            report_period_end=Q3_LEASE_PERIOD_END,
            report=report,
            normalized_field=role,
        )
        for role in finance_roles
    )
    if any(item.rules is None for item in finance_selections):
        reason_codes = tuple(
            sorted(
                {reason for item in finance_selections for reason in item.reason_codes}
            )
        )
        return abstain(reason_codes[0])
    finance_note_digests = tuple(
        sorted(
            {
                sha256_digest(fact)
                for selection in finance_selections
                for fact in selection.selected
            }
        )
    )
    complete_evidence_refs = tuple(
        sorted(set(complete_evidence_refs) | set(finance_note_digests))
    )
    finance_mappings = tuple(
        CanonicalMappingV1(
            contract_version="fundamental.v1",
            decision_id="quarterly-finance-lease-absence-"
            + sha256_digest((request_digest, role, finance_note_digests)),
            source_concept=f"computed:{role}",
            normalized_field=role,
            mapping_version="registered-cvr-finance-lease-absence-v1",
            anchor_concept="us-gaap:LesseeOperatingLeasesTextBlock",
            confidence="high",
            evidence_refs=complete_evidence_refs,
            reviewer=f"automatic:{evaluator_id}",
            status="approved",
            security_scope="issuer",
            accounting_rules=selection.rules,
        )
        for role, selection in zip(finance_roles, finance_selections, strict=True)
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
        working_capital_overlap_evidence=overlap_evidence,
        mappings=mappings,
        finance_lease_absence_mappings=finance_mappings,
    )
