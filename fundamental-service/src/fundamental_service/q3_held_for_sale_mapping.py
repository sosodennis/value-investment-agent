"""Source-bound observation of CVR's Q3 held-for-sale current asset."""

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
from .xbrl_statement_structure import XbrlFactOccurrenceV1

Q3_HELD_FOR_SALE_ACCESSION = "0000019871-26-000025"
Q3_HELD_FOR_SALE_CIK = "0000019871"
Q3_HELD_FOR_SALE_PERIOD_END = date(2026, 9, 30)
Q3_HELD_FOR_SALE_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_HELD_FOR_SALE_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_HELD_FOR_SALE_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_HELD_FOR_SALE_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_HELD_FOR_SALE_CONCEPT = "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroupCurrent"
Q3_HELD_FOR_SALE_ALIAS_CONCEPT = "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup"
Q3_HELD_FOR_SALE_PARENT_CONCEPT = "us-gaap:AssetsCurrent"
Q3_HELD_FOR_SALE_FIELD = "held_for_sale_assets"
_SEGMENT_AXIS = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENT_MEMBERS = ("cvr:AssemblyEquipmentMember", "cvr:FastenerMember")


class QuarterlyHeldForSaleRowEvidenceV1(ReleaseModel):
    """One observed row bound to its consolidated parent and segment aliases."""

    protocol: Literal["fundamental.quarterly-held-for-sale-row-evidence.v1"] = (
        "fundamental.quarterly-held-for-sale-row-evidence.v1"
    )
    accession_number: str
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    period_end: date
    value: Decimal = Field(ge=0)
    alias_value: Decimal = Field(ge=0)
    alias_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    segment_values: dict[str, Decimal]
    segment_fact_digests: tuple[str, ...]
    parent_value: Decimal = Field(ge=0)
    parent_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    unit: Literal["iso4217:USD"]
    document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    table_index: int = Field(ge=0)
    row_index: int = Field(ge=0)
    alias_table_index: int = Field(ge=0)
    alias_row_index: int = Field(ge=0)
    parent_row_index: int = Field(ge=0)
    row_path: str = Field(min_length=1)
    alias_row_path: str = Field(min_length=1)
    parent_row_path: str = Field(min_length=1)
    row_text: str = Field(min_length=1)
    alias_row_text: str = Field(min_length=1)
    parent_row_text: str = Field(min_length=1)

    @model_validator(mode="after")
    def row_evidence_is_coherent(self) -> "QuarterlyHeldForSaleRowEvidenceV1":
        if (
            self.accession_number != Q3_HELD_FOR_SALE_ACCESSION
            or self.raw_content_hash != Q3_HELD_FOR_SALE_RAW_CONTENT_HASH
            or self.parser_input_hash != Q3_HELD_FOR_SALE_PARSER_INPUT_HASH
            or self.period_end != Q3_HELD_FOR_SALE_PERIOD_END
            or self.document_hash != Q3_HELD_FOR_SALE_PARSER_INPUT_HASH
            or self.table_index != 5
            or self.row_index != 8
            or self.alias_table_index != 13
            or self.alias_row_index != 37
            or self.parent_row_index != 11
            or self.row_index >= self.parent_row_index
            or self.value != self.alias_value
            or self.value > self.parent_value
            or set(self.segment_values) != set(_SEGMENT_MEMBERS)
            or sum(self.segment_values.values(), Decimal(0)) != self.value
            or len(self.segment_fact_digests) != len(_SEGMENT_MEMBERS)
            or self.row_text.casefold().find("assets held for sale") < 0
            or format(self.value.quantize(Decimal("1")), ",") not in self.row_text
            or self.alias_row_text.casefold().find("assets held for sale") < 0
            or format(self.alias_value.quantize(Decimal("1")), ",")
            not in self.alias_row_text
            or self.parent_row_text.casefold().find("total current assets") < 0
            or format(self.parent_value.quantize(Decimal("1")), ",")
            not in self.parent_row_text
        ):
            raise ValueError(
                "held-for-sale evidence must bind one row to its current-assets parent"
            )
        if self.segment_fact_digests != tuple(sorted(set(self.segment_fact_digests))):
            raise ValueError("held-for-sale segment digests must be canonical")
        return self


class QuarterlyHeldForSaleAssetMappingDecisionV1(ReleaseModel):
    """One held-for-sale observation, without capital-perimeter authority."""

    protocol: Literal["fundamental.quarterly-held-for-sale-asset-decision.v1"] = (
        "fundamental.quarterly-held-for-sale-asset-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    normalized_field: Literal["held_for_sale_assets"] = "held_for_sale_assets"
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    value: Decimal | None = None
    unit: str | None = None
    instant: date | None = None
    perimeter_status: Literal["single_observed_asset"] = "single_observed_asset"
    eligible_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    row_evidence: QuarterlyHeldForSaleRowEvidenceV1 | None = None
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyHeldForSaleAssetMappingDecisionV1":
        if self.status == "approved":
            if (
                self.reason_codes
                or self.mapping is None
                or self.row_evidence is None
                or self.value is None
                or self.unit != "iso4217:USD"
                or self.instant != Q3_HELD_FOR_SALE_PERIOD_END
                or self.row_evidence.value != self.value
                or not self.eligible_observation_digests
                or not self.evidence_refs
            ):
                raise ValueError(
                    "approved held-for-sale decisions require exact source evidence"
                )
            if self.mapping.normalized_field != Q3_HELD_FOR_SALE_FIELD:
                raise ValueError(
                    "held-for-sale mapping must retain its observation role"
                )
        elif (
            self.mapping is not None
            or self.row_evidence is not None
            or any(item is not None for item in (self.value, self.unit, self.instant))
            or not self.reason_codes
        ):
            raise ValueError("abstained held-for-sale decisions retain reasons only")
        for values, label in (
            (self.reason_codes, "reason codes"),
            (self.eligible_observation_digests, "observation digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"held-for-sale {label} must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-held-for-sale-asset-decision-v1:{sha256_digest(self)}"


def _decimal_value(fact: ParsedXbrlFactV1) -> Decimal | None:
    try:
        value = Decimal(fact.value)
    except (InvalidOperation, ValueError):
        return None
    return value if value.is_finite() else None


def _eligible_fact(fact: ParsedXbrlFactV1, *, consolidated: bool) -> bool:
    return (
        fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier == Q3_HELD_FOR_SALE_CIK
        and fact.instant == Q3_HELD_FOR_SALE_PERIOD_END
        and fact.period_start is None
        and fact.period_end is None
        and fact.unit == "iso4217:USD"
        and fact.is_numeric
        and fact.decimals == "0"
        and (
            fact.consolidation_scope == "consolidated"
            if consolidated
            else fact.consolidation_scope == "segmented"
        )
        and (
            fact.security_scope in {"consolidated", "unspecified"}
            if consolidated
            else fact.security_scope == "segmented"
        )
    )


def _one_observation(
    report: ArelleParseReportV1,
    *,
    concept: str,
    dimensions: tuple[tuple[str, str], ...],
    consolidated: bool,
) -> ParsedXbrlFactV1 | None:
    matches = {
        sha256_digest(fact): fact
        for fact in report.facts
        if fact.concept == concept
        and fact.dimensions == dimensions
        and fact.instant == Q3_HELD_FOR_SALE_PERIOD_END
        and fact.period_start is None
        and fact.period_end is None
    }
    if len(matches) != 1:
        return None
    (fact,) = tuple(matches.values())
    return fact if _eligible_fact(fact, consolidated=consolidated) else None


def _occurrence(
    report: ArelleParseReportV1,
    fact: ParsedXbrlFactV1,
    *,
    parser_input_hash: str,
) -> XbrlFactOccurrenceV1 | None:
    structure = report.statement_structure
    if structure is None or structure.parser_input_hash != parser_input_hash:
        return None
    matches = tuple(
        occurrence
        for occurrence in structure.occurrences
        if occurrence.fact_digest == sha256_digest(fact)
        and occurrence.concept == fact.concept
        and occurrence.context_id == fact.context_id
        and occurrence.document_hash == parser_input_hash
        and occurrence.table_index is not None
        and occurrence.row_index is not None
        and occurrence.row_path is not None
    )
    return matches[0] if len(matches) == 1 else None


def map_q3_held_for_sale_assets(
    report: ArelleParseReportV1,
    *,
    source_revision: str,
    evaluator_id: str,
    raw_content_hash: str = Q3_HELD_FOR_SALE_RAW_CONTENT_HASH,
    parser_input_hash: str = Q3_HELD_FOR_SALE_PARSER_INPUT_HASH,
    parser_fact_digest: str = Q3_HELD_FOR_SALE_PARSER_FACT_DIGEST,
    report_artifact_hash: str,
    available_at: datetime,
    cutoff_at: datetime,
    artifact_ids: tuple[str, ...] = (),
) -> QuarterlyHeldForSaleAssetMappingDecisionV1:
    """Map one current held-for-sale row while retaining its non-complete perimeter."""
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

    def abstain(reason: str) -> QuarterlyHeldForSaleAssetMappingDecisionV1:
        return QuarterlyHeldForSaleAssetMappingDecisionV1(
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
        return abstain("MAPPING_Q3_HELD_FOR_SALE_CUTOFF_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_SOURCE_AFTER_CUTOFF")
    if (
        raw_content_hash != Q3_HELD_FOR_SALE_RAW_CONTENT_HASH
        or parser_input_hash != Q3_HELD_FOR_SALE_PARSER_INPUT_HASH
        or parser_fact_digest != Q3_HELD_FOR_SALE_PARSER_FACT_DIGEST
        or report.source_content_hash != parser_input_hash
        or fact_semantic_digest(report) != parser_fact_digest
    ):
        return abstain("MAPPING_Q3_HELD_FOR_SALE_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_HELD_FOR_SALE_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_VALIDATION_PROFILE_MISMATCH")
    if not report.offline:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_REPORT_NOT_OFFLINE")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_HELD_FOR_SALE_PARSER_VALIDATION_BLOCKED")

    current = _one_observation(
        report,
        concept=Q3_HELD_FOR_SALE_CONCEPT,
        dimensions=(),
        consolidated=True,
    )
    alias = _one_observation(
        report,
        concept=Q3_HELD_FOR_SALE_ALIAS_CONCEPT,
        dimensions=(),
        consolidated=True,
    )
    parent = _one_observation(
        report,
        concept=Q3_HELD_FOR_SALE_PARENT_CONCEPT,
        dimensions=(),
        consolidated=True,
    )
    if current is None or alias is None:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_EVIDENCE_MISSING")
    current_value = _decimal_value(current)
    alias_value = _decimal_value(alias)
    if (
        current_value is None
        or alias_value is None
        or current_value < 0
        or alias_value < 0
    ):
        return abstain("MAPPING_Q3_HELD_FOR_SALE_VALUE_INVALID")
    if current_value != alias_value:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_ALIAS_CONFLICT")

    segment_facts = tuple(
        fact
        for fact in report.facts
        if fact.concept == Q3_HELD_FOR_SALE_ALIAS_CONCEPT
        and len(fact.dimensions) == 1
        and fact.dimensions[0][0] == _SEGMENT_AXIS
    )
    segment_values: dict[str, Decimal] = {}
    segment_digests: list[str] = []
    for member in _SEGMENT_MEMBERS:
        matches = tuple(
            fact
            for fact in segment_facts
            if fact.dimensions == ((_SEGMENT_AXIS, member),)
        )
        if len(matches) != 1 or not _eligible_fact(matches[0], consolidated=False):
            return abstain("MAPPING_Q3_HELD_FOR_SALE_SEGMENT_EVIDENCE_INVALID")
        amount = _decimal_value(matches[0])
        if amount is None or amount < 0:
            return abstain("MAPPING_Q3_HELD_FOR_SALE_SEGMENT_EVIDENCE_INVALID")
        segment_values[member] = amount
        segment_digests.append(sha256_digest(matches[0]))
    if len(segment_facts) != len(_SEGMENT_MEMBERS):
        return abstain("MAPPING_Q3_HELD_FOR_SALE_SEGMENT_EVIDENCE_INVALID")
    if sum(segment_values.values(), Decimal(0)) != current_value:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_SEGMENT_CONFLICT")
    if parent is None:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_CURRENT_ASSETS_PARENT_MISSING")
    parent_value = _decimal_value(parent)
    if parent_value is None or parent_value < current_value:
        return abstain("MAPPING_Q3_HELD_FOR_SALE_CURRENT_ASSETS_PARENT_INVALID")

    current_occurrence = _occurrence(
        report, current, parser_input_hash=parser_input_hash
    )
    alias_occurrence = _occurrence(report, alias, parser_input_hash=parser_input_hash)
    parent_occurrence = _occurrence(report, parent, parser_input_hash=parser_input_hash)
    if (
        current_occurrence is None
        or alias_occurrence is None
        or parent_occurrence is None
    ):
        return abstain("MAPPING_Q3_HELD_FOR_SALE_ROW_EVIDENCE_MISSING")
    if (
        current_occurrence.table_index != 5
        or current_occurrence.row_index != 8
        or current_occurrence.row_path != "/*/*[2]/*[11]/*[8]/*[9]"
        or alias_occurrence.table_index != 13
        or alias_occurrence.row_index != 37
        or alias_occurrence.row_path
        != "/*/*[2]/*[47]/*/ix:nonNumeric/*[6]/ix:continuation/*[1]/*[38]"
        or parent_occurrence.table_index != current_occurrence.table_index
        or parent_occurrence.row_index != 11
        or parent_occurrence.row_path != "/*/*[2]/*[11]/*[8]/*[12]"
        or current_occurrence.row_index >= parent_occurrence.row_index
        or "assets held for sale" not in current_occurrence.row_text.casefold()
        or format(current_value.quantize(Decimal("1")), ",")
        not in current_occurrence.row_text
        or "assets held for sale" not in alias_occurrence.row_text.casefold()
        or format(alias_value.quantize(Decimal("1")), ",")
        not in alias_occurrence.row_text
        or "total current assets" not in parent_occurrence.row_text.casefold()
        or format(parent_value.quantize(Decimal("1")), ",")
        not in parent_occurrence.row_text
    ):
        return abstain("MAPPING_Q3_HELD_FOR_SALE_ROW_EVIDENCE_AMBIGUOUS")

    eligible_digests = tuple(
        sorted(
            {
                sha256_digest(current),
                sha256_digest(alias),
                *segment_digests,
            }
        )
    )
    row_evidence = QuarterlyHeldForSaleRowEvidenceV1(
        accession_number=Q3_HELD_FOR_SALE_ACCESSION,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        period_end=Q3_HELD_FOR_SALE_PERIOD_END,
        value=current_value,
        alias_value=alias_value,
        alias_fact_digest=sha256_digest(alias),
        segment_values=segment_values,
        segment_fact_digests=tuple(sorted(segment_digests)),
        parent_value=parent_value,
        parent_fact_digest=sha256_digest(parent),
        unit="iso4217:USD",
        document_hash=current_occurrence.document_hash,
        table_index=current_occurrence.table_index,
        row_index=current_occurrence.row_index,
        alias_table_index=alias_occurrence.table_index,
        alias_row_index=alias_occurrence.row_index,
        parent_row_index=parent_occurrence.row_index,
        row_path=current_occurrence.row_path,
        alias_row_path=alias_occurrence.row_path,
        parent_row_path=parent_occurrence.row_path,
        row_text=current_occurrence.row_text,
        alias_row_text=alias_occurrence.row_text,
        parent_row_text=parent_occurrence.row_text,
    )
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-held-for-sale-" + request_digest,
        source_concept=Q3_HELD_FOR_SALE_CONCEPT,
        normalized_field=Q3_HELD_FOR_SALE_FIELD,
        mapping_version="quarterly-cvr-held-for-sale-observation-v1",
        anchor_concept=Q3_HELD_FOR_SALE_CONCEPT,
        confidence="high",
        evidence_refs=evidence_refs,
        reviewer=f"automatic:{evaluator_id}",
        status="approved",
        security_scope="issuer",
        observation_scope=MappingObservationScopeV1(
            issuer_id=Q3_HELD_FOR_SALE_CIK,
            accession_number=Q3_HELD_FOR_SALE_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            parser_replay_digest=report.replay_digest(),
            observation_digests=eligible_digests,
        ),
    )
    return QuarterlyHeldForSaleAssetMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        value=current_value,
        unit="iso4217:USD",
        instant=Q3_HELD_FOR_SALE_PERIOD_END,
        eligible_observation_digests=eligible_digests,
        evidence_refs=evidence_refs,
        artifact_ids=artifact_ids,
        row_evidence=row_evidence,
        mapping=mapping,
    )
