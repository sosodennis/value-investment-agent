"""Generated consumer of Service cash evidence; no selection or calculations.

Regenerate with scripts/generate-cash-wire-contract.py.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal, TypeGuard

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    model_validator,
)

from .fundamental_contracts import CanonicalDecimal


class CashTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def sha256_digest(value: BaseModel) -> str:
    return hashlib.sha256(
        json.dumps(
            value.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()


Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

CashInclusion = Literal["including", "excluding", "not_specified"]

CashMeasure = Literal["balance", "reported_change", "exchange_effect"]

CashRowCategory = Literal[
    "selected", "missing", "unsupported", "semantic_conflict", "invalid"
]

CashRowId = Literal[
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
    "cash_flow_beginning_balance",
    "cash_flow_ending_balance",
    "net_change_in_cash",
    "effect_of_exchange_rates_on_cash",
]

CashCheckId = Literal[
    "reported_cash_change",
    "cash_categories_to_reported_change",
    "cash_rollforward_with_fx",
    "opening_cash_composition",
    "closing_cash_composition",
]

CASH_ROW_IDS: tuple[CashRowId, ...] = (
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
    "effect_of_exchange_rates_on_cash",
    "net_change_in_cash",
    "cash_flow_beginning_balance",
    "cash_flow_ending_balance",
)

CASH_CHECK_IDS: tuple[CashCheckId, ...] = (
    "cash_categories_to_reported_change",
    "reported_cash_change",
    "cash_rollforward_with_fx",
    "opening_cash_composition",
    "closing_cash_composition",
)


class StatementCashMeasureScopeV1(CashTransportModel):
    kind: Literal["cash_measure"] = "cash_measure"
    measure: CashMeasure
    restricted_cash: CashInclusion
    disposal_group: CashInclusion
    discontinued_operations: CashInclusion


class StatementCashActivityScopeV1(CashTransportModel):
    kind: Literal["activity"] = "activity"
    activity: Literal["operating", "investing", "financing"]
    discontinued_operations: Literal["including", "excluding", "not_specified"]


class StatementCashComponentScopeV1(CashTransportModel):
    kind: Literal["component"] = "component"
    component: Literal["restricted_cash_current", "restricted_cash_noncurrent"]


StatementCashScopeV1 = Annotated[
    StatementCashMeasureScopeV1
    | StatementCashActivityScopeV1
    | StatementCashComponentScopeV1,
    Field(discriminator="kind"),
]


class StatementCashSourceV1(CashTransportModel):
    issuer_id: str
    accession_number: str
    source_url: str
    raw_content_hash: Digest
    parser_input_hash: Digest
    parser_report_digest: Digest
    structure_digest: Digest | None
    surface_digest: Digest | None
    taxonomy_namespace: str | None
    taxonomy_documentation_digest: Digest | None
    source_documents: tuple[tuple[str, Digest], ...]
    period_start: date
    period_end: date
    cutoff_at: AwareDatetime
    available_at: AwareDatetime

    @model_validator(mode="after")
    def period_is_ordered(self) -> StatementCashSourceV1:
        if self.period_start > self.period_end:
            raise ValueError("STATEMENT_CASH_PERIOD_INVALID")
        return self


class StatementCashCellWitnessV1(CashTransportModel):
    document_name: str
    document_hash: Digest
    table_path: str
    row_path: str
    cell_path: str
    cell_digest: Digest


class StatementCashRejectedWitnessV1(CashTransportModel):
    reason_code: str
    observation_digest: Digest | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    source_cell: StatementCashCellWitnessV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def rejection_has_a_source_witness(self) -> StatementCashRejectedWitnessV1:
        if self.observation_digest is None and self.source_cell is None:
            raise ValueError("STATEMENT_CASH_REJECTION_WITNESS_MISSING")
        return self


class StatementCashObservationV1(CashTransportModel):
    observation_digest: Digest
    concept: str
    namespace: str
    context_id: str
    period_start: date | None
    period_end: date | None
    instant: date | None
    unit: Literal["iso4217:USD"]
    value: CanonicalDecimal
    decimals: str = Field(pattern=r"^(?:INF|-?[0-9]+)$")
    scope: StatementCashScopeV1
    occurrence_digests: tuple[Digest, ...] = Field(min_length=1)
    source_cells: tuple[StatementCashCellWitnessV1, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def observation_is_exact(self) -> StatementCashObservationV1:
        instant = self.instant is not None
        duration = self.period_start is not None and self.period_end is not None
        if (
            instant == duration
            or instant
            and (self.period_start is not None or self.period_end is not None)
            or not Decimal(self.value).is_finite()
            or len(set(self.occurrence_digests)) != len(self.occurrence_digests)
            or len({sha256_digest(cell) for cell in self.source_cells})
            != len(self.source_cells)
        ):
            raise ValueError("STATEMENT_CASH_OBSERVATION_INVALID")
        if isinstance(self.scope, StatementCashMeasureScopeV1):
            if (self.scope.measure == "balance") != instant:
                raise ValueError("STATEMENT_CASH_OBSERVATION_PERIOD_MISMATCH")
        elif isinstance(self.scope, StatementCashActivityScopeV1) and not duration:
            raise ValueError("STATEMENT_CASH_OBSERVATION_PERIOD_MISMATCH")
        elif isinstance(self.scope, StatementCashComponentScopeV1) and not instant:
            raise ValueError("STATEMENT_CASH_OBSERVATION_PERIOD_MISMATCH")
        return self


class StatementCashRowDecisionV1(CashTransportModel):
    row_id: CashRowId
    category: CashRowCategory
    selected_observation_digests: tuple[Digest, ...] = ()
    reason_codes: tuple[str, ...] = ()
    rejected: tuple[StatementCashRejectedWitnessV1, ...] = ()

    @model_validator(mode="after")
    def decision_has_exact_membership(self) -> StatementCashRowDecisionV1:
        if (
            (self.category == "selected") != bool(self.selected_observation_digests)
            or len(set(self.selected_observation_digests))
            != len(self.selected_observation_digests)
            or self.category != "selected"
            and not self.reason_codes
        ):
            raise ValueError("STATEMENT_CASH_ROW_DECISION_INVALID")
        return self


class CashEndpointOperandsV1(CashTransportModel):
    kind: Literal["reported_cash_change"] = "reported_cash_change"
    opening: Digest
    reported_change: Digest
    closing: Digest


class CashActivitiesOnlyOperandsV1(CashTransportModel):
    kind: Literal["activities_only"] = "activities_only"
    operating: Digest
    investing: Digest
    financing: Digest
    reported_change: Digest


class CashActivitiesWithFxOperandsV1(CashTransportModel):
    kind: Literal["activities_with_fx"] = "activities_with_fx"
    operating: Digest
    investing: Digest
    financing: Digest
    reported_fx: Digest
    reported_change: Digest


class CashRollforwardOperandsV1(CashTransportModel):
    kind: Literal["cash_rollforward_with_fx"] = "cash_rollforward_with_fx"
    opening: Digest
    operating: Digest
    investing: Digest
    financing: Digest
    reported_fx: Digest
    closing: Digest


class CashCompositionOperandsV1(CashTransportModel):
    kind: Literal["opening_cash_composition", "closing_cash_composition"]
    cash_and_equivalents: Digest
    restricted_current: Digest
    restricted_noncurrent: Digest
    reported_total: Digest


StatementCashOperandsV1 = Annotated[
    CashEndpointOperandsV1
    | CashActivitiesOnlyOperandsV1
    | CashActivitiesWithFxOperandsV1
    | CashRollforwardOperandsV1
    | CashCompositionOperandsV1,
    Field(discriminator="kind"),
]


def cash_operand_members(
    operands: StatementCashOperandsV1,
) -> tuple[tuple[str, str], ...]:
    if isinstance(operands, CashEndpointOperandsV1):
        return (
            ("cash_flow_beginning_balance", operands.opening),
            ("net_change_in_cash", operands.reported_change),
            ("cash_flow_ending_balance", operands.closing),
        )
    if isinstance(operands, CashCompositionOperandsV1):
        return (
            ("cash_and_equivalents_component", operands.cash_and_equivalents),
            ("restricted_current_component", operands.restricted_current),
            ("restricted_noncurrent_component", operands.restricted_noncurrent),
            (
                "cash_flow_beginning_balance"
                if operands.kind == "opening_cash_composition"
                else "cash_flow_ending_balance",
                operands.reported_total,
            ),
        )
    activities = (
        ("operating_cash_flow", operands.operating),
        ("investing_cash_flow", operands.investing),
        ("financing_cash_flow", operands.financing),
    )
    if isinstance(operands, CashActivitiesOnlyOperandsV1):
        return (*activities, ("net_change_in_cash", operands.reported_change))
    if isinstance(operands, CashActivitiesWithFxOperandsV1):
        return (
            *activities,
            ("effect_of_exchange_rates_on_cash", operands.reported_fx),
            ("net_change_in_cash", operands.reported_change),
        )
    return (
        ("cash_flow_beginning_balance", operands.opening),
        *activities,
        ("effect_of_exchange_rates_on_cash", operands.reported_fx),
        ("cash_flow_ending_balance", operands.closing),
    )


def is_cash_row(value: str) -> TypeGuard[CashRowId]:
    return value in CASH_ROW_IDS


class StatementCashSupportedRelationV1(CashTransportModel):
    status: Literal["supported"] = "supported"
    check_id: CashCheckId
    operands: StatementCashOperandsV1
    presentation_edge_digests: tuple[Digest, ...] = Field(min_length=1)
    calculation_edge_digests: tuple[Digest, ...]
    covered_row_digests: tuple[Digest, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def fixed_check_has_distinct_operands(self) -> StatementCashSupportedRelationV1:
        expected = (
            "cash_categories_to_reported_change"
            if isinstance(
                self.operands,
                CashActivitiesOnlyOperandsV1 | CashActivitiesWithFxOperandsV1,
            )
            else self.operands.kind
        )
        refs = tuple(digest for _, digest in cash_operand_members(self.operands))
        if self.check_id != expected or len(set(refs)) != len(refs):
            raise ValueError("STATEMENT_CASH_RELATION_OPERANDS_INVALID")
        if (
            not isinstance(self.operands, CashEndpointOperandsV1)
            and not self.calculation_edge_digests
        ):
            raise ValueError("STATEMENT_CASH_RELATION_NETWORK_REQUIRED")
        return self


class StatementCashUnresolvedRelationV1(CashTransportModel):
    status: Literal["unresolved"] = "unresolved"
    check_id: CashCheckId
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witness_digests: tuple[Digest, ...] = ()


StatementCashRelationV1 = Annotated[
    StatementCashSupportedRelationV1 | StatementCashUnresolvedRelationV1,
    Field(discriminator="status"),
]


def _validate_cash_proof_body(
    source: StatementCashSourceV1,
    observations: tuple[StatementCashObservationV1, ...],
    rows: tuple[StatementCashRowDecisionV1, ...],
    relations: tuple[StatementCashRelationV1, ...],
) -> None:
    if (
        len(rows) != len(CASH_ROW_IDS)
        or {row.row_id for row in rows} != set(CASH_ROW_IDS)
        or len(relations) != len(CASH_CHECK_IDS)
        or {relation.check_id for relation in relations} != set(CASH_CHECK_IDS)
    ):
        raise ValueError("STATEMENT_CASH_PROOF_INVENTORY_INVALID")
    observations_by_digest = {item.observation_digest: item for item in observations}
    if len(observations_by_digest) != len(observations):
        raise ValueError("STATEMENT_CASH_OBSERVATION_DUPLICATE")
    selected = {digest for row in rows for digest in row.selected_observation_digests}
    relation_refs = {
        digest
        for relation in relations
        if isinstance(relation, StatementCashSupportedRelationV1)
        for _, digest in cash_operand_members(relation.operands)
    }
    if not (selected | relation_refs) <= observations_by_digest.keys():
        raise ValueError("STATEMENT_CASH_PROOF_MEMBERSHIP_INVALID")
    if source.available_at > source.cutoff_at:
        raise ValueError("STATEMENT_CASH_PROOF_NOT_AVAILABLE_AT_CUTOFF")
    if not 300 <= (source.period_end - source.period_start).days <= 380:
        raise ValueError("STATEMENT_CASH_PROOF_PERIOD_INVALID")
    rows_by_id: dict[str, StatementCashRowDecisionV1] = {
        row.row_id: row for row in rows
    }
    for row in rows:
        values = set()
        meanings = set()
        for digest in row.selected_observation_digests:
            item = observations_by_digest[digest]
            values.add(Decimal(item.value))
            meanings.add((item.concept, sha256_digest(item.scope)))
            if row.row_id == "cash_flow_beginning_balance":
                matches = item.instant == source.period_start - timedelta(days=1)
            elif row.row_id == "cash_flow_ending_balance":
                matches = item.instant == source.period_end
            else:
                matches = (item.period_start, item.period_end) == (
                    source.period_start,
                    source.period_end,
                ) and item.instant is None
            if not matches:
                raise ValueError("STATEMENT_CASH_ROW_PERIOD_MISMATCH")
            if row.row_id.endswith("_cash_flow"):
                if not isinstance(item.scope, StatementCashActivityScopeV1) or (
                    row.row_id != item.scope.activity + "_cash_flow"
                ):
                    raise ValueError("STATEMENT_CASH_ROW_SCOPE_MISMATCH")
            elif not isinstance(item.scope, StatementCashMeasureScopeV1) or (
                item.scope.measure
                != {
                    "cash_flow_beginning_balance": "balance",
                    "cash_flow_ending_balance": "balance",
                    "net_change_in_cash": "reported_change",
                    "effect_of_exchange_rates_on_cash": "exchange_effect",
                }[row.row_id]
            ):
                raise ValueError("STATEMENT_CASH_ROW_SCOPE_MISMATCH")
        if len(values) > 1 or len(meanings) > 1:
            raise ValueError("STATEMENT_CASH_ROW_CONFLICT")
    for relation in relations:
        if not isinstance(relation, StatementCashSupportedRelationV1):
            continue
        for role, digest in cash_operand_members(relation.operands):
            member_row = rows_by_id.get(role)
            if (
                member_row is not None
                and digest not in member_row.selected_observation_digests
            ):
                raise ValueError("STATEMENT_CASH_RELATION_ROW_MISMATCH")
            if role.endswith("_component"):
                observation = observations_by_digest[digest]
                scope = observation.scope
                if role == "cash_and_equivalents_component":
                    valid_scope = (
                        isinstance(scope, StatementCashMeasureScopeV1)
                        and scope.measure == "balance"
                        and observation.concept
                        == "us-gaap:CashAndCashEquivalentsAtCarryingValue"
                    )
                else:
                    valid_scope = isinstance(
                        scope, StatementCashComponentScopeV1
                    ) and scope.component == (
                        "restricted_cash_current"
                        if role == "restricted_current_component"
                        else "restricted_cash_noncurrent"
                    )
                instant = (
                    source.period_start - timedelta(days=1)
                    if relation.check_id == "opening_cash_composition"
                    else source.period_end
                )
                if not valid_scope or observation.instant != instant:
                    raise ValueError("STATEMENT_CASH_COMPONENT_SCOPE_MISMATCH")
    for item in observations:
        if (
            item.namespace != source.taxonomy_namespace
            or item.period_start is not None
            and (item.period_start, item.period_end)
            != (source.period_start, source.period_end)
            or any(
                (cell.document_name, cell.document_hash) not in source.source_documents
                for cell in item.source_cells
            )
        ):
            raise ValueError("STATEMENT_CASH_PROOF_SOURCE_MISMATCH")


class StatementCashProvedV1(CashTransportModel):
    status: Literal["proved"] = "proved"
    policy_version: Literal["source-primary-cash-relations-v1"] = (
        "source-primary-cash-relations-v1"
    )
    source: StatementCashSourceV1
    role_uri: str
    document_name: str
    table_path: str
    amount_column: int = Field(ge=0)
    observations: tuple[StatementCashObservationV1, ...]
    rows: tuple[StatementCashRowDecisionV1, ...]
    relations: tuple[StatementCashRelationV1, ...]
    covered_row_digests: tuple[Digest, ...]

    @model_validator(mode="after")
    def proof_has_complete_role_and_check_inventory(self) -> StatementCashProvedV1:
        _validate_cash_proof_body(
            self.source, self.observations, self.rows, self.relations
        )
        return self


class StatementCashRefusedV1(CashTransportModel):
    status: Literal["refused"] = "refused"
    policy_version: Literal["source-primary-cash-relations-v1"] = (
        "source-primary-cash-relations-v1"
    )
    source: StatementCashSourceV1
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witnesses: tuple[StatementCashRejectedWitnessV1, ...] = ()


class _StatementCashMemberIdentityV2(CashTransportModel):
    document_name: str
    document_hash: Digest
    table_path: str


def statement_cash_member_digest(
    document_name: str, document_hash: str, table_path: str
) -> Digest:
    return sha256_digest(
        _StatementCashMemberIdentityV2(
            document_name=document_name,
            document_hash=document_hash,
            table_path=table_path,
        )
    )


class StatementCashMemberHeaderWitnessesV2(CashTransportModel):
    issuer_cells: tuple[StatementCashCellWitnessV1, ...] = Field(min_length=1)
    title_cells: tuple[StatementCashCellWitnessV1, ...] = Field(min_length=1)
    unit_cells: tuple[StatementCashCellWitnessV1, ...] = Field(min_length=1)
    annual_period_cells: tuple[StatementCashCellWitnessV1, ...] = Field(min_length=1)


class StatementCashMemberV2(CashTransportModel):
    member_digest: Digest
    document_name: str
    document_hash: Digest
    table_path: str
    table_index: int = Field(ge=0)
    amount_column: int = Field(ge=0)
    amount_column_end: int = Field(gt=0)
    header_witnesses: StatementCashMemberHeaderWitnessesV2
    covered_row_digests: tuple[Digest, ...] = Field(min_length=1)
    occurrence_ordinals: tuple[Annotated[int, Field(ge=0)], ...] = Field(min_length=1)

    @model_validator(mode="after")
    def member_identity_and_columns_are_exact(self) -> StatementCashMemberV2:
        if (
            self.member_digest
            != statement_cash_member_digest(
                self.document_name, self.document_hash, self.table_path
            )
            or self.amount_column >= self.amount_column_end
        ):
            raise ValueError("STATEMENT_CASH_MEMBER_INVALID")
        return self


class StatementCashOccurrenceBindingV2(CashTransportModel):
    structure_ordinal: int = Field(ge=0)
    occurrence_digest: Digest
    fact_digest: Digest
    member_digest: Digest
    source_cell: StatementCashCellWitnessV1
    source_column: int = Field(ge=0)
    observation_digest: Digest | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class StatementCashPlacementV2(CashTransportModel):
    member_digest: Digest
    logical_ordinal: int = Field(ge=0)
    row_index: int = Field(ge=0)
    row_path: str
    row_digest: Digest
    cash_row_id: CashRowId | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    concept: str
    namespace: str
    preferred_label: str | None
    presentation_edge_digests: tuple[Digest, ...] = Field(min_length=1)
    occurrence_bindings: tuple[StatementCashOccurrenceBindingV2, ...] = Field(
        min_length=1
    )


class StatementCashOccurrenceDiagnosticV2(CashTransportModel):
    structure_ordinal: int = Field(ge=0)
    occurrence_digest: Digest
    fact_digest: Digest
    source_cell: StatementCashCellWitnessV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class StatementCashCandidateDiagnosticV2(CashTransportModel):
    document_name: str
    document_hash: Digest
    table_path: str
    table_index: int | None = Field(default=None, ge=0)
    disposition: Literal["excluded", "conflict", "unclassified"]
    reason_codes: tuple[str, ...] = Field(min_length=1)
    occurrences: tuple[StatementCashOccurrenceDiagnosticV2, ...] = ()
    witnesses: tuple[StatementCashRejectedWitnessV1, ...] = ()


class StatementCashProvedV2(CashTransportModel):
    status: Literal["proved"] = "proved"
    policy_version: Literal["source-primary-cash-relations-v2"] = (
        "source-primary-cash-relations-v2"
    )
    source: StatementCashSourceV1
    role_uri: str
    members: tuple[StatementCashMemberV2, ...] = Field(min_length=2)
    placements: tuple[StatementCashPlacementV2, ...] = Field(min_length=1)
    observations: tuple[StatementCashObservationV1, ...]
    rows: tuple[StatementCashRowDecisionV1, ...]
    relations: tuple[StatementCashRelationV1, ...]
    covered_row_digests: tuple[Digest, ...]
    candidate_diagnostics: tuple[StatementCashCandidateDiagnosticV2, ...] = ()

    @model_validator(mode="after")
    def proof_has_complete_member_placements(self) -> StatementCashProvedV2:
        _validate_cash_proof_body(
            self.source, self.observations, self.rows, self.relations
        )
        _validate_cash_member_placements(self)
        return self


class StatementCashRefusedV2(CashTransportModel):
    status: Literal["refused"] = "refused"
    policy_version: Literal["source-primary-cash-relations-v2"] = (
        "source-primary-cash-relations-v2"
    )
    source: StatementCashSourceV1
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witnesses: tuple[StatementCashRejectedWitnessV1, ...] = ()
    candidate_diagnostics: tuple[StatementCashCandidateDiagnosticV2, ...] = ()

    @model_validator(mode="after")
    def refusal_has_source_bound_candidates(self) -> StatementCashRefusedV2:
        _validate_cash_candidate_diagnostics(
            self.source, self.candidate_diagnostics, frozenset()
        )
        if any(
            witness.source_cell is not None
            and (
                witness.source_cell.document_name,
                witness.source_cell.document_hash,
            )
            not in self.source.source_documents
            for witness in self.witnesses
        ):
            raise ValueError("STATEMENT_CASH_REFUSAL_WITNESS_SOURCE_MISMATCH")
        return self


def _validate_cash_member_placements(proof: StatementCashProvedV2) -> None:
    members = {member.member_digest: member for member in proof.members}
    if len(members) != len(proof.members):
        raise ValueError("STATEMENT_CASH_MEMBER_DUPLICATE")
    member_paths = {
        (member.document_name, member.document_hash, member.table_path)
        for member in proof.members
    }
    if len(member_paths) != len(proof.members):
        raise ValueError("STATEMENT_CASH_MEMBER_DUPLICATE")
    member_rows: set[Digest] = set()
    member_occurrence_ordinals: set[int] = set()
    for member in proof.members:
        if (
            member.document_name,
            member.document_hash,
        ) not in proof.source.source_documents or len(
            set(member.covered_row_digests)
        ) != len(member.covered_row_digests):
            raise ValueError("STATEMENT_CASH_MEMBER_SOURCE_MISMATCH")
        header_cells = (
            *member.header_witnesses.issuer_cells,
            *member.header_witnesses.title_cells,
            *member.header_witnesses.unit_cells,
            *member.header_witnesses.annual_period_cells,
        )
        if any(
            (cell.document_name, cell.document_hash, cell.table_path)
            != (member.document_name, member.document_hash, member.table_path)
            for cell in header_cells
        ):
            raise ValueError("STATEMENT_CASH_MEMBER_HEADER_MISMATCH")
        if member_rows.intersection(member.covered_row_digests):
            raise ValueError("STATEMENT_CASH_MEMBER_ROW_DUPLICATE")
        member_rows.update(member.covered_row_digests)
        if (
            tuple(sorted(member.occurrence_ordinals)) != member.occurrence_ordinals
            or len(set(member.occurrence_ordinals)) != len(member.occurrence_ordinals)
            or member_occurrence_ordinals.intersection(member.occurrence_ordinals)
        ):
            raise ValueError("STATEMENT_CASH_MEMBER_OCCURRENCE_DUPLICATE")
        member_occurrence_ordinals.update(member.occurrence_ordinals)
    if tuple(sorted(member_rows)) != tuple(sorted(proof.covered_row_digests)):
        raise ValueError("STATEMENT_CASH_MEMBER_ROW_COVERAGE_MISMATCH")
    if len(set(proof.covered_row_digests)) != len(proof.covered_row_digests):
        raise ValueError("STATEMENT_CASH_MEMBER_ROW_DUPLICATE")
    if tuple(item.logical_ordinal for item in proof.placements) != tuple(
        range(len(proof.placements))
    ):
        raise ValueError("STATEMENT_CASH_PLACEMENT_ORDER_INVALID")
    placements_by_member: dict[str, list[int]] = {
        member_digest: [] for member_digest in members
    }
    seen_rows: set[tuple[str, int, str]] = set()
    seen_structure_ordinals: set[int] = set()
    selected_bindings: dict[Digest, list[StatementCashOccurrenceBindingV2]] = {}
    placement_members: list[str] = []
    for placement in proof.placements:
        placement_member = members.get(placement.member_digest)
        if placement_member is None:
            raise ValueError("STATEMENT_CASH_PLACEMENT_MEMBER_MISSING")
        if (
            placement.row_digest not in placement_member.covered_row_digests
            or (placement.member_digest, placement.row_index, placement.row_path)
            in seen_rows
        ):
            raise ValueError("STATEMENT_CASH_PLACEMENT_ROW_MISMATCH")
        seen_rows.add(
            (placement.member_digest, placement.row_index, placement.row_path)
        )
        placements_by_member[placement.member_digest].append(placement.logical_ordinal)
        if not placement_members or placement_members[-1] != placement.member_digest:
            placement_members.append(placement.member_digest)
        for binding in placement.occurrence_bindings:
            if binding.structure_ordinal in seen_structure_ordinals:
                raise ValueError("STATEMENT_CASH_OCCURRENCE_ORDINAL_DUPLICATE")
            if binding.structure_ordinal not in placement_member.occurrence_ordinals:
                raise ValueError("STATEMENT_CASH_OCCURRENCE_OUTSIDE_MEMBER")
            seen_structure_ordinals.add(binding.structure_ordinal)
            cell = binding.source_cell
            if (
                binding.member_digest != placement_member.member_digest
                or (
                    cell.document_name,
                    cell.document_hash,
                    cell.table_path,
                    cell.row_path,
                )
                != (
                    placement_member.document_name,
                    placement_member.document_hash,
                    placement_member.table_path,
                    placement.row_path,
                )
                or binding.observation_digest is not None
                and not placement_member.amount_column
                <= binding.source_column
                < placement_member.amount_column_end
                or binding.fact_digest != binding.observation_digest
                and binding.observation_digest is not None
            ):
                raise ValueError("STATEMENT_CASH_OCCURRENCE_SOURCE_MISMATCH")
            if binding.observation_digest is not None:
                selected_bindings.setdefault(binding.observation_digest, []).append(
                    binding
                )
    if tuple(placement_members) != tuple(
        member.member_digest for member in proof.members
    ):
        raise ValueError("STATEMENT_CASH_MEMBER_ORDER_INVALID")
    for _member_digest, ordinals in placements_by_member.items():
        if not ordinals or ordinals != list(range(ordinals[0], ordinals[-1] + 1)):
            raise ValueError("STATEMENT_CASH_MEMBER_PLACEMENT_GAP")
    observations = {
        observation.observation_digest: observation
        for observation in proof.observations
    }
    selected_rows = {
        (row.row_id, digest)
        for row in proof.rows
        for digest in row.selected_observation_digests
    }
    for row_id, observation_digest in selected_rows:
        bindings = selected_bindings.get(observation_digest, [])
        observation = observations[observation_digest]
        if (
            len(bindings) != 1
            or not any(
                placement.cash_row_id == row_id
                and placement.concept == observation.concept
                and placement.namespace == observation.namespace
                and any(
                    binding.observation_digest == observation_digest
                    for binding in placement.occurrence_bindings
                )
                for placement in proof.placements
            )
            or bindings[0].occurrence_digest not in observation.occurrence_digests
            or bindings[0].source_cell not in observation.source_cells
        ):
            raise ValueError("STATEMENT_CASH_SELECTED_PLACEMENT_MISMATCH")
    for observation_digest, bindings in selected_bindings.items():
        if (
            observation_digest not in observations
            or len(bindings) != 1
            or not any(digest == observation_digest for _, digest in selected_rows)
        ):
            raise ValueError("STATEMENT_CASH_SELECTED_OCCURRENCE_CONFLICT")
    candidate_ordinals = _validate_cash_candidate_diagnostics(
        proof.source,
        proof.candidate_diagnostics,
        frozenset(members),
        proved=True,
    )
    if member_occurrence_ordinals.intersection(candidate_ordinals):
        raise ValueError("STATEMENT_CASH_CANDIDATE_OCCURRENCE_OVERLAP")


def _validate_cash_candidate_diagnostics(
    source: StatementCashSourceV1,
    candidates: tuple[StatementCashCandidateDiagnosticV2, ...],
    admitted_member_digests: frozenset[str],
    *,
    proved: bool = False,
) -> set[int]:
    if proved and any(candidate.disposition != "excluded" for candidate in candidates):
        raise ValueError("STATEMENT_CASH_PROVED_CANDIDATE_NOT_EXCLUDED")
    candidate_identities: set[tuple[str, str, str]] = set()
    candidate_ordinals: set[int] = set()
    for candidate in candidates:
        identity = (
            candidate.document_name,
            candidate.document_hash,
            candidate.table_path,
        )
        if identity in candidate_identities:
            raise ValueError("STATEMENT_CASH_CANDIDATE_DUPLICATE")
        candidate_identities.add(identity)
        if (identity[0], identity[1]) not in source.source_documents:
            raise ValueError("STATEMENT_CASH_CANDIDATE_SOURCE_MISMATCH")
        if statement_cash_member_digest(*identity) in admitted_member_digests:
            raise ValueError("STATEMENT_CASH_CANDIDATE_MEMBER_OVERLAP")
        candidate_occurrence_ordinals = tuple(
            occurrence.structure_ordinal for occurrence in candidate.occurrences
        )
        if (
            tuple(sorted(candidate_occurrence_ordinals))
            != candidate_occurrence_ordinals
        ):
            raise ValueError("STATEMENT_CASH_CANDIDATE_OCCURRENCE_ORDER_INVALID")
        for occurrence in candidate.occurrences:
            if occurrence.structure_ordinal in candidate_ordinals:
                raise ValueError("STATEMENT_CASH_CANDIDATE_OCCURRENCE_DUPLICATE")
            candidate_ordinals.add(occurrence.structure_ordinal)
            cell = occurrence.source_cell
            if (
                cell is not None
                and (
                    cell.document_name,
                    cell.document_hash,
                    cell.table_path,
                )
                != identity
            ):
                raise ValueError("STATEMENT_CASH_CANDIDATE_CELL_MISMATCH")
        if any(
            witness.source_cell is not None
            and (
                witness.source_cell.document_name,
                witness.source_cell.document_hash,
                witness.source_cell.table_path,
            )
            != identity
            for witness in candidate.witnesses
        ):
            raise ValueError("STATEMENT_CASH_CANDIDATE_WITNESS_MISMATCH")
    return candidate_ordinals


def _cash_evidence_tag(value: object) -> str | None:
    if isinstance(value, StatementCashProvedV1):
        return "proved-v1"
    if isinstance(value, StatementCashRefusedV1):
        return "refused-v1"
    if isinstance(value, StatementCashProvedV2):
        return "proved-v2"
    if isinstance(value, StatementCashRefusedV2):
        return "refused-v2"
    if not isinstance(value, Mapping):
        return None
    status: object = value.get("status")
    policy_version: object = value.get("policy_version")
    if not isinstance(status, str) or (
        policy_version is not None and not isinstance(policy_version, str)
    ):
        return None
    if status == "proved":
        if (
            policy_version is None
            or policy_version == "source-primary-cash-relations-v1"
        ):
            return "proved-v1"
        if policy_version == "source-primary-cash-relations-v2":
            return "proved-v2"
    if status == "refused":
        if (
            policy_version is None
            or policy_version == "source-primary-cash-relations-v1"
        ):
            return "refused-v1"
        if policy_version == "source-primary-cash-relations-v2":
            return "refused-v2"
    return None


StatementCashEvidence = Annotated[
    Annotated[StatementCashProvedV1, Tag("proved-v1")]
    | Annotated[StatementCashRefusedV1, Tag("refused-v1")]
    | Annotated[StatementCashProvedV2, Tag("proved-v2")]
    | Annotated[StatementCashRefusedV2, Tag("refused-v2")],
    Discriminator(_cash_evidence_tag),
]


def is_cash_proved(
    evidence: StatementCashEvidence,
) -> TypeGuard[StatementCashProvedV1 | StatementCashProvedV2]:
    return isinstance(evidence, StatementCashProvedV1 | StatementCashProvedV2)


StatementCashEvidenceV1 = Annotated[
    StatementCashProvedV1 | StatementCashRefusedV1, Field(discriminator="status")
]


class StatementCashProofRefV1(CashTransportModel):
    proof_digest: Digest
    observation_digest: Digest
    row_id: CashRowId
