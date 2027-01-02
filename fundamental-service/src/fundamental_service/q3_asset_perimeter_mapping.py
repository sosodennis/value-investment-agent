"""Source-bound CVR Q3 asset dispositions and carrying-amount bounds."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .serialization import sha256_digest
from .xbrl_statement_structure import XbrlStatementRowV1

Q3_ASSET_CIK = "0000019871"
Q3_ASSET_ACCESSION = "0000019871-26-000025"
Q3_ASSET_PERIOD_END = date(2026, 9, 30)
Q3_ASSET_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_ASSET_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_ASSET_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_ASSET_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)

_BALANCE_SHEET_ROWS: dict[int, tuple[str, str]] = {
    4: ("cash and cash equivalents", "us-gaap:CashAndCashEquivalentsAtCarryingValue"),
    5: ("accounts receivable", "us-gaap:AccountsReceivableNetCurrent"),
    6: ("contract assets", "us-gaap:ContractWithCustomerAssetNetCurrent"),
    7: ("inventories, net", "us-gaap:InventoryNet"),
    8: (
        "assets held for sale",
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroupCurrent",
    ),
    9: ("income taxes receivable", "us-gaap:PrepaidTaxes"),
    10: ("other current assets", "us-gaap:OtherAssetsCurrent"),
    11: ("total current assets", "us-gaap:AssetsCurrent"),
    12: ("property, plant and equipment, net", "us-gaap:PropertyPlantAndEquipmentNet"),
    13: ("deferred income taxes, net", "us-gaap:DeferredIncomeTaxAssetsNet"),
    14: (
        "operating lease right-of-use asset, net",
        "us-gaap:OperatingLeaseRightOfUseAsset",
    ),
    15: ("deposits with vendors", "cvr:DepositsWithVendorsNoncurrent"),
    16: ("total assets", "us-gaap:Assets"),
}
_AR_ALLOWANCE_CONCEPT = "us-gaap:AllowanceForDoubtfulAccountsReceivableCurrent"
_HELD_FOR_SALE_ALIAS = "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup"
_OTHER_ASSETS_CONCEPT = "us-gaap:OtherAssets"
_SEGMENT_AXIS = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENT_MEMBERS = (
    "cvr:AssemblyEquipmentMember",
    "cvr:FastenerMember",
)


AssetDisposition = Literal[
    "cash_and_equivalents",
    "operating_working_capital",
    "held_for_sale_bounded",
    "bounded_unresolved",
    "subtotal",
    "operating_fixed_asset",
    "lease_asset",
    "total_assets",
]


class QuarterlyAssetRowV1(ReleaseModel):
    """One observed top-level balance-sheet asset line and its owner treatment."""

    row_index: int = Field(ge=4, le=16)
    source_row_label: str = Field(min_length=1)
    source_concept: str = Field(min_length=1)
    amount: Decimal = Field(ge=0)
    unit: Literal["iso4217:USD"] = "iso4217:USD"
    instant: date
    reported_decimals: tuple[str | None, ...]
    source_fact_digests: tuple[str, ...] = Field(min_length=1)
    supporting_fact_digests: tuple[str, ...] = ()
    parent_row_index: int | None = Field(ge=11, le=16)
    disposition: AssetDisposition
    non_operating_carrying_amount_lower_bound: Decimal = Field(ge=0)
    non_operating_carrying_amount_upper_bound: Decimal = Field(ge=0)
    overlap_roles: tuple[str, ...] = ()
    qualitative_triggers: tuple[str, ...] = ()

    @model_validator(mode="after")
    def row_evidence_is_coherent(self) -> "QuarterlyAssetRowV1":
        if self.instant != Q3_ASSET_PERIOD_END:
            raise ValueError("asset rows must use the Q3 balance-sheet instant")
        if (
            self.non_operating_carrying_amount_lower_bound
            > self.non_operating_carrying_amount_upper_bound
        ):
            raise ValueError("asset row lower bound cannot exceed its upper bound")
        if not self.source_fact_digests or self.source_fact_digests != tuple(
            sorted(set(self.source_fact_digests))
        ):
            raise ValueError("asset row source fact digests must be sorted and unique")
        if self.supporting_fact_digests != tuple(
            sorted(set(self.supporting_fact_digests))
        ):
            raise ValueError(
                "asset row supporting fact digests must be sorted and unique"
            )
        if self.overlap_roles != tuple(sorted(set(self.overlap_roles))):
            raise ValueError("asset row overlap roles must be sorted and unique")
        if self.qualitative_triggers != tuple(sorted(set(self.qualitative_triggers))):
            raise ValueError("asset row qualitative triggers must be sorted and unique")
        return self


class QuarterlyAssetAliasV1(ReleaseModel):
    """A statement subtotal or segment residual linked to its source components."""

    concept: str = Field(min_length=1)
    amount: Decimal = Field(ge=0)
    unit: Literal["iso4217:USD"] = "iso4217:USD"
    instant: date
    dimensions: tuple[tuple[str, str], ...] = ()
    source_fact_digests: tuple[str, ...] = Field(min_length=1)
    component_row_indices: tuple[int, ...] = Field(min_length=1)
    disposition: Literal["subtotal_alias"] = "subtotal_alias"
    overlap_roles: tuple[str, ...] = ()

    @model_validator(mode="after")
    def alias_is_coherent(self) -> "QuarterlyAssetAliasV1":
        if self.instant != Q3_ASSET_PERIOD_END:
            raise ValueError("asset aliases must use the Q3 balance-sheet instant")
        if self.source_fact_digests != tuple(sorted(set(self.source_fact_digests))):
            raise ValueError(
                "asset alias source fact digests must be sorted and unique"
            )
        if self.component_row_indices != tuple(sorted(set(self.component_row_indices))):
            raise ValueError("asset alias component rows must be sorted and unique")
        if self.overlap_roles != tuple(sorted(set(self.overlap_roles))):
            raise ValueError("asset alias overlap roles must be sorted and unique")
        return self


class QuarterlyAssetPerimeterDecisionV1(ReleaseModel):
    """Source population and bounds on unclassified carrying amounts."""

    protocol: Literal["fundamental.quarterly-asset-perimeter-decision.v1"] = (
        "fundamental.quarterly-asset-perimeter-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    perimeter_status: Literal["source_population_reconciled_bounded", "unresolved"]
    issuer_id: str = Field(pattern=r"^\d{10}$")
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    cutoff_at: datetime
    period_end: date
    unit: Literal["iso4217:USD"] = "iso4217:USD"
    rows: tuple[QuarterlyAssetRowV1, ...] = ()
    segment_other_assets_residual: QuarterlyAssetAliasV1 | None = None
    held_for_sale_segment_alias: QuarterlyAssetAliasV1 | None = None
    non_operating_assets_carrying_amount_lower_bound: Decimal | None = Field(
        default=None, ge=0
    )
    non_operating_assets_carrying_amount_upper_bound: Decimal | None = Field(
        default=None, ge=0
    )
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyAssetPerimeterDecisionV1":
        if self.cutoff_at.tzinfo is None or self.cutoff_at.utcoffset() is None:
            raise ValueError("asset perimeter cutoffs must be timezone-aware")
        if self.period_end != Q3_ASSET_PERIOD_END:
            raise ValueError("asset perimeter period must match the Q3 filing")
        if self.reason_codes != tuple(sorted(set(self.reason_codes))):
            raise ValueError("asset perimeter reason codes must be sorted and unique")
        if self.evidence_refs != tuple(sorted(set(self.evidence_refs))):
            raise ValueError("asset perimeter evidence refs must be sorted and unique")
        if self.artifact_ids != tuple(sorted(set(self.artifact_ids))):
            raise ValueError("asset perimeter artifact IDs must be sorted and unique")
        if self.status == "approved":
            if (
                self.reason_codes
                or self.perimeter_status != "source_population_reconciled_bounded"
                or tuple(row.row_index for row in self.rows) != tuple(range(4, 17))
                or self.segment_other_assets_residual is None
                or self.held_for_sale_segment_alias is None
                or not self.evidence_refs
            ):
                raise ValueError(
                    "approved asset perimeters require complete row evidence"
                )
            row_upper_bound = sum(
                (row.non_operating_carrying_amount_upper_bound for row in self.rows),
                Decimal(0),
            )
            row_lower_bound = sum(
                (row.non_operating_carrying_amount_lower_bound for row in self.rows),
                Decimal(0),
            )
            if (
                row_upper_bound != self.non_operating_assets_carrying_amount_upper_bound
                or row_lower_bound
                != self.non_operating_assets_carrying_amount_lower_bound
            ):
                raise ValueError("asset perimeter bounds must sum exact row bounds")
        elif (
            not self.reason_codes
            or self.perimeter_status != "unresolved"
            or self.rows
            or self.segment_other_assets_residual is not None
            or self.held_for_sale_segment_alias is not None
            or self.non_operating_assets_carrying_amount_lower_bound is not None
            or self.non_operating_assets_carrying_amount_upper_bound is not None
        ):
            raise ValueError("abstained asset perimeters cannot retain rows or bounds")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-asset-perimeter-decision-v1:{sha256_digest(self)}"


def map_q3_asset_perimeter(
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
) -> QuarterlyAssetPerimeterDecisionV1:
    """Reconcile all Q3 asset rows and retain non-point source uncertainty."""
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

    def abstain(reason: str) -> QuarterlyAssetPerimeterDecisionV1:
        return QuarterlyAssetPerimeterDecisionV1(
            request_digest=request_digest,
            source_revision=source_revision,
            evaluator_id=evaluator_id,
            status="abstain",
            reason_codes=(reason,),
            perimeter_status="unresolved",
            issuer_id=Q3_ASSET_CIK,
            accession_number=Q3_ASSET_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            parser_fact_digest=parser_fact_digest,
            parser_report_artifact_hash=report_artifact_hash,
            cutoff_at=cutoff_at,
            period_end=Q3_ASSET_PERIOD_END,
            evidence_refs=evidence_refs,
            artifact_ids=artifact_ids,
        )

    if any(
        value.tzinfo is None or value.utcoffset() is None
        for value in (available_at, cutoff_at)
    ):
        return abstain("MAPPING_Q3_ASSET_CUTOFF_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_ASSET_SOURCE_AFTER_CUTOFF")
    if (
        raw_content_hash != Q3_ASSET_RAW_CONTENT_HASH
        or parser_input_hash != Q3_ASSET_PARSER_INPUT_HASH
        or parser_fact_digest != Q3_ASSET_PARSER_FACT_DIGEST
        or report.source_content_hash != parser_input_hash
        or fact_semantic_digest(report) != parser_fact_digest
    ):
        return abstain("MAPPING_Q3_ASSET_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_ASSET_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_ASSET_VALIDATION_PROFILE_MISMATCH")
    if not report.offline or report.network_attempt_count != 0:
        return abstain("MAPPING_Q3_ASSET_REPORT_NOT_OFFLINE")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_ASSET_PARSER_VALIDATION_BLOCKED")
    structure = report.statement_structure
    if (
        structure is None
        or structure.parser_input_hash != parser_input_hash
        or structure.surface_evidence is None
        or structure.surface_evidence.parser_input_hash != parser_input_hash
    ):
        return abstain("MAPPING_Q3_ASSET_STATEMENT_SURFACE_MISSING")

    row_match = _balance_sheet_rows(structure.surface_evidence.rows)
    if row_match is None:
        return abstain("MAPPING_Q3_ASSET_STATEMENT_ROW_UNCLASSIFIED")
    rows_by_index = row_match

    selected: dict[int, tuple[tuple[ParsedXbrlFactV1, ...], Decimal]] = {}
    row_evidence: dict[int, tuple[set[str], tuple[ParsedXbrlFactV1, ...]]] = {}
    facts_by_digest = {sha256_digest(fact): fact for fact in report.facts}
    for row_index, (expected_label, concept) in _BALANCE_SHEET_ROWS.items():
        facts = _consolidated_observations(report, concept)
        if not facts:
            return abstain("MAPPING_Q3_ASSET_BALANCE_ROW_MISSING")
        amounts = {_fact_amount(fact) for fact in facts}
        if None in amounts or len(amounts) != 1:
            return abstain("MAPPING_Q3_ASSET_OBSERVATION_CONFLICT")
        supporting_facts = (
            _consolidated_observations(report, _AR_ALLOWANCE_CONCEPT)
            if row_index == 5
            else ()
        )
        row_digests = _visible_row_digests(rows_by_index[row_index], facts_by_digest)
        primary_digests = {sha256_digest(fact) for fact in facts}
        supporting_digests = {sha256_digest(fact) for fact in supporting_facts}
        if (
            not row_digests.intersection(primary_digests)
            or not supporting_digests.issubset(row_digests)
            or not row_digests.issubset(primary_digests | supporting_digests)
        ):
            return abstain("MAPPING_Q3_ASSET_STATEMENT_ROW_EVIDENCE_MISMATCH")
        amount = next(iter(amounts))
        assert amount is not None
        selected[row_index] = facts, amount
        row_evidence[row_index] = (
            row_digests.intersection(primary_digests),
            supporting_facts,
        )

    current_sum = sum((selected[index][1] for index in range(4, 11)), Decimal(0))
    if current_sum != selected[11][1]:
        return abstain("MAPPING_Q3_ASSET_CURRENT_ASSETS_RECONCILIATION_FAILED")
    total_sum = selected[11][1] + sum(
        (selected[index][1] for index in range(12, 16)), Decimal(0)
    )
    if total_sum != selected[16][1]:
        return abstain("MAPPING_Q3_ASSET_TOTAL_ASSETS_RECONCILIATION_FAILED")

    held_for_sale_alias = _alias_observations(report, _HELD_FOR_SALE_ALIAS)
    held_for_sale_alias = tuple(
        fact for fact in held_for_sale_alias if not fact.dimensions
    )
    if not _amounts_match(held_for_sale_alias, selected[8][1]):
        return abstain("MAPPING_Q3_ASSET_HELD_FOR_SALE_ALIAS_CONFLICT")
    held_for_sale_segments = _alias_observations(report, _HELD_FOR_SALE_ALIAS)
    segment_values = {
        member: tuple(
            fact
            for fact in held_for_sale_segments
            if fact.dimensions == ((_SEGMENT_AXIS, member),)
        )
        for member in _SEGMENT_MEMBERS
    }
    if any(
        len(facts) != 1 or _fact_amount(facts[0]) is None
        for facts in segment_values.values()
    ):
        return abstain("MAPPING_Q3_ASSET_HELD_FOR_SALE_SEGMENT_MISSING")
    segment_total = sum(
        (_fact_amount(facts[0]) or Decimal(0) for facts in segment_values.values()),
        Decimal(0),
    )
    if segment_total != selected[8][1]:
        return abstain("MAPPING_Q3_ASSET_HELD_FOR_SALE_SEGMENT_CONFLICT")

    other_assets = _alias_observations(report, _OTHER_ASSETS_CONCEPT)
    consolidated_other = tuple(fact for fact in other_assets if not fact.dimensions)
    unallocated_other = tuple(
        fact
        for fact in other_assets
        if fact.dimensions == ((_SEGMENT_AXIS, "cvr:UnallocatedCorporateMember"),)
    )
    if not _amounts_match(consolidated_other, Decimal("2532136")) or not _amounts_match(
        unallocated_other, Decimal("2532136")
    ):
        return abstain("MAPPING_Q3_ASSET_SEGMENT_RESIDUAL_CONFLICT")
    expected_other_assets = sum(
        (selected[index][1] for index in (4, 6, 9, 10, 13, 14, 15)),
        Decimal(0),
    )
    if expected_other_assets != Decimal("2532136"):
        return abstain("MAPPING_Q3_ASSET_SEGMENT_RESIDUAL_RECONCILIATION_FAILED")

    rows = tuple(
        _asset_row(
            index,
            label,
            concept,
            selected[index][0],
            selected[index][1],
            primary_digests=row_evidence[index][0],
            supporting_facts=row_evidence[index][1],
        )
        for index, (label, concept) in _BALANCE_SHEET_ROWS.items()
    )
    residual = QuarterlyAssetAliasV1(
        concept=_OTHER_ASSETS_CONCEPT,
        amount=Decimal("2532136"),
        instant=Q3_ASSET_PERIOD_END,
        dimensions=((_SEGMENT_AXIS, "cvr:UnallocatedCorporateMember"),),
        source_fact_digests=tuple(
            sorted(
                {
                    sha256_digest(fact)
                    for fact in (*consolidated_other, *unallocated_other)
                }
            )
        ),
        component_row_indices=(4, 6, 9, 10, 13, 14, 15),
        overlap_roles=(
            "cash_and_equivalents",
            "contract_assets",
            "current_tax_receivable",
            "deferred_tax_assets",
            "operating_lease_right_of_use_asset",
            "other_current_assets",
            "vendor_deposits",
        ),
    )
    hfs_alias = QuarterlyAssetAliasV1(
        concept=_HELD_FOR_SALE_ALIAS,
        amount=selected[8][1],
        instant=Q3_ASSET_PERIOD_END,
        dimensions=(),
        source_fact_digests=tuple(
            sorted(
                {
                    sha256_digest(fact)
                    for fact in (
                        *held_for_sale_alias,
                        *(facts[0] for facts in segment_values.values()),
                    )
                }
            )
        ),
        component_row_indices=(8,),
        overlap_roles=("held_for_sale_balance_sheet_row",),
    )
    lower_bound = sum(
        (row.non_operating_carrying_amount_lower_bound for row in rows), Decimal(0)
    )
    upper_bound = sum(
        (row.non_operating_carrying_amount_upper_bound for row in rows), Decimal(0)
    )
    return QuarterlyAssetPerimeterDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        reason_codes=(),
        perimeter_status="source_population_reconciled_bounded",
        issuer_id=Q3_ASSET_CIK,
        accession_number=Q3_ASSET_ACCESSION,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        parser_fact_digest=parser_fact_digest,
        parser_report_artifact_hash=report_artifact_hash,
        cutoff_at=cutoff_at,
        period_end=Q3_ASSET_PERIOD_END,
        rows=rows,
        segment_other_assets_residual=residual,
        held_for_sale_segment_alias=hfs_alias,
        non_operating_assets_carrying_amount_lower_bound=lower_bound,
        non_operating_assets_carrying_amount_upper_bound=upper_bound,
        evidence_refs=tuple(
            sorted(
                {
                    *evidence_refs,
                    *(
                        digest
                        for row in rows
                        for digest in (
                            *row.source_fact_digests,
                            *row.supporting_fact_digests,
                        )
                    ),
                    *residual.source_fact_digests,
                    *hfs_alias.source_fact_digests,
                }
            )
        ),
        artifact_ids=tuple(sorted(set(artifact_ids))),
    )


def _balance_sheet_rows(
    rows: tuple[XbrlStatementRowV1, ...],
) -> dict[int, XbrlStatementRowV1] | None:
    by_table: dict[tuple[str, str], dict[int, XbrlStatementRowV1]] = {}
    for row in rows:
        key = (row.document_name, row.table_path)
        table_rows = by_table.setdefault(key, {})
        if row.row_index in table_rows:
            return None
        table_rows[row.row_index] = row
    matching = [
        table_rows
        for table_rows in by_table.values()
        if all(
            row_index in table_rows
            and expected_label in _row_text(table_rows[row_index])
            for row_index, (expected_label, _) in _BALANCE_SHEET_ROWS.items()
        )
    ]
    return matching[0] if len(matching) == 1 else None


def _row_text(row: XbrlStatementRowV1) -> str:
    return " ".join(
        " ".join(cell.text for cell in row.cells if not cell.hidden).casefold().split()
    )


def _visible_row_digests(
    row: XbrlStatementRowV1,
    facts_by_digest: dict[str, ParsedXbrlFactV1],
) -> set[str]:
    digests = {
        digest for cell in row.cells if not cell.hidden for digest in cell.fact_digests
    }
    return {
        digest
        for digest in digests
        if (fact := facts_by_digest.get(digest)) is not None
        and _is_consolidated_q3_usd(fact)
    }


def _is_consolidated_q3_usd(fact: ParsedXbrlFactV1) -> bool:
    return (
        fact.instant == Q3_ASSET_PERIOD_END
        and fact.period_start is None
        and fact.period_end is None
        and fact.unit == "iso4217:USD"
        and not fact.dimensions
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier == Q3_ASSET_CIK
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"consolidated", "unspecified"}
    )


def _consolidated_observations(
    report: ArelleParseReportV1,
    concept: str,
) -> tuple[ParsedXbrlFactV1, ...]:
    facts = {
        sha256_digest(fact): fact
        for fact in report.facts
        if fact.concept == concept and _is_consolidated_q3_usd(fact)
    }
    return tuple(facts[digest] for digest in sorted(facts))


def _alias_observations(
    report: ArelleParseReportV1,
    concept: str,
) -> tuple[ParsedXbrlFactV1, ...]:
    facts = {
        sha256_digest(fact): fact
        for fact in report.facts
        if fact.concept == concept
        and fact.instant == Q3_ASSET_PERIOD_END
        and fact.period_start is None
        and fact.period_end is None
        and fact.unit == "iso4217:USD"
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier == Q3_ASSET_CIK
    }
    return tuple(facts[digest] for digest in sorted(facts))


def _fact_amount(fact: ParsedXbrlFactV1) -> Decimal | None:
    if not fact.is_numeric or fact.unit != "iso4217:USD":
        return None
    try:
        amount = Decimal(fact.value)
    except (InvalidOperation, ValueError):
        return None
    return amount if amount.is_finite() and amount >= 0 else None


def _amounts_match(facts: tuple[ParsedXbrlFactV1, ...], expected: Decimal) -> bool:
    amounts = {_fact_amount(fact) for fact in facts}
    return bool(facts) and None not in amounts and amounts == {expected}


def _asset_row(
    row_index: int,
    label: str,
    concept: str,
    facts: tuple[ParsedXbrlFactV1, ...],
    amount: Decimal,
    *,
    primary_digests: set[str],
    supporting_facts: tuple[ParsedXbrlFactV1, ...],
) -> QuarterlyAssetRowV1:
    disposition, lower_bound, upper_bound, overlap_roles, triggers = _row_disposition(
        row_index, amount
    )
    supplementary = {sha256_digest(fact) for fact in (*facts, *supporting_facts)}
    supplementary.difference_update(primary_digests)
    return QuarterlyAssetRowV1(
        row_index=row_index,
        source_row_label=label,
        source_concept=concept,
        amount=amount,
        instant=Q3_ASSET_PERIOD_END,
        reported_decimals=tuple(
            sorted({fact.decimals for fact in facts}, key=lambda item: item or "")
        ),
        source_fact_digests=tuple(sorted(primary_digests)),
        supporting_fact_digests=tuple(sorted(supplementary)),
        parent_row_index=11 if row_index < 11 else 16 if row_index < 16 else None,
        disposition=disposition,
        non_operating_carrying_amount_lower_bound=lower_bound,
        non_operating_carrying_amount_upper_bound=upper_bound,
        overlap_roles=overlap_roles,
        qualitative_triggers=triggers,
    )


def _row_disposition(
    row_index: int, amount: Decimal
) -> tuple[AssetDisposition, Decimal, Decimal, tuple[str, ...], tuple[str, ...]]:
    def bounded(
        disposition: AssetDisposition, overlap: str, trigger: str
    ) -> tuple[AssetDisposition, Decimal, Decimal, tuple[str, ...], tuple[str, ...]]:
        return disposition, Decimal(0), amount, (overlap,), (trigger,)

    if row_index == 4:
        return (
            "cash_and_equivalents",
            Decimal(0),
            Decimal(0),
            ("cash_and_equivalents",),
            (),
        )
    if row_index in (5, 6, 7):
        role = {
            5: "operating_current_receivables",
            6: "contract_assets",
            7: "inventory",
        }[row_index]
        return "operating_working_capital", Decimal(0), Decimal(0), (role,), ()
    if row_index == 8:
        return bounded(
            "held_for_sale_bounded",
            "operating_working_capital",
            "HELD_FOR_SALE_DISPOSAL_NOT_COMPLETED",
        )
    if row_index == 9:
        return bounded(
            "bounded_unresolved", "cash_taxes", "CURRENT_TAX_ASSET_CLASSIFICATION"
        )
    if row_index == 10:
        return bounded(
            "bounded_unresolved",
            "operating_working_capital",
            "OTHER_CURRENT_ASSET_COMPOSITION_UNITEMIZED",
        )
    if row_index == 11:
        return "subtotal", Decimal(0), Decimal(0), (), ()
    if row_index == 12:
        return (
            "operating_fixed_asset",
            Decimal(0),
            Decimal(0),
            ("capital_expenditure", "depreciation_and_amortization"),
            (),
        )
    if row_index == 13:
        return bounded(
            "bounded_unresolved", "cash_taxes", "DEFERRED_TAX_ASSET_REALIZABILITY"
        )
    if row_index == 14:
        return (
            "lease_asset",
            Decimal(0),
            Decimal(0),
            ("operating_lease_liabilities",),
            (),
        )
    if row_index == 15:
        return bounded(
            "bounded_unresolved",
            "operating_lease_liabilities",
            "LEASE_DEPOSIT_RECOVERY_AND_OVERLAP",
        )
    if row_index == 16:
        return "total_assets", Decimal(0), Decimal(0), (), ()
    raise ValueError("unsupported balance-sheet asset row")
