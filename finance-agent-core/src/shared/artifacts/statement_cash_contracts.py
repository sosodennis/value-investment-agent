"""Generated consumer of Service cash evidence; no selection or calculations.

Regenerate with scripts/generate-cash-wire-contract.py.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal, TypeGuard

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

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
        if (
            len(self.rows) != len(CASH_ROW_IDS)
            or {row.row_id for row in self.rows} != set(CASH_ROW_IDS)
            or len(self.relations) != len(CASH_CHECK_IDS)
            or {relation.check_id for relation in self.relations} != set(CASH_CHECK_IDS)
        ):
            raise ValueError("STATEMENT_CASH_PROOF_INVENTORY_INVALID")
        observations = {item.observation_digest: item for item in self.observations}
        if len(observations) != len(self.observations):
            raise ValueError("STATEMENT_CASH_OBSERVATION_DUPLICATE")
        selected = {
            digest for row in self.rows for digest in row.selected_observation_digests
        }
        relation_refs = {
            digest
            for relation in self.relations
            if isinstance(relation, StatementCashSupportedRelationV1)
            for _, digest in cash_operand_members(relation.operands)
        }
        if not (selected | relation_refs) <= observations.keys():
            raise ValueError("STATEMENT_CASH_PROOF_MEMBERSHIP_INVALID")
        if self.source.available_at > self.source.cutoff_at:
            raise ValueError("STATEMENT_CASH_PROOF_NOT_AVAILABLE_AT_CUTOFF")
        if not 300 <= (self.source.period_end - self.source.period_start).days <= 380:
            raise ValueError("STATEMENT_CASH_PROOF_PERIOD_INVALID")
        by_row: dict[str, StatementCashRowDecisionV1] = {
            row.row_id: row for row in self.rows
        }
        for row in self.rows:
            values = set()
            meanings = set()
            for digest in row.selected_observation_digests:
                item = observations[digest]
                values.add(Decimal(item.value))
                meanings.add((item.concept, sha256_digest(item.scope)))
                if row.row_id == "cash_flow_beginning_balance":
                    matches = item.instant == self.source.period_start - timedelta(
                        days=1
                    )
                elif row.row_id == "cash_flow_ending_balance":
                    matches = item.instant == self.source.period_end
                else:
                    matches = (item.period_start, item.period_end) == (
                        self.source.period_start,
                        self.source.period_end,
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
        for relation in self.relations:
            if not isinstance(relation, StatementCashSupportedRelationV1):
                continue
            for role, digest in cash_operand_members(relation.operands):
                member_row = by_row.get(role)
                if (
                    member_row is not None
                    and digest not in member_row.selected_observation_digests
                ):
                    raise ValueError("STATEMENT_CASH_RELATION_ROW_MISMATCH")
                if role.endswith("_component"):
                    observation = observations[digest]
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
                        self.source.period_start - timedelta(days=1)
                        if relation.check_id == "opening_cash_composition"
                        else self.source.period_end
                    )
                    if not valid_scope or observation.instant != instant:
                        raise ValueError("STATEMENT_CASH_COMPONENT_SCOPE_MISMATCH")
        for item in self.observations:
            if (
                item.namespace != self.source.taxonomy_namespace
                or item.period_start is not None
                and (item.period_start, item.period_end)
                != (self.source.period_start, self.source.period_end)
                or any(
                    (cell.document_name, cell.document_hash)
                    not in self.source.source_documents
                    for cell in item.source_cells
                )
            ):
                raise ValueError("STATEMENT_CASH_PROOF_SOURCE_MISMATCH")
        return self


class StatementCashRefusedV1(CashTransportModel):
    status: Literal["refused"] = "refused"
    policy_version: Literal["source-primary-cash-relations-v1"] = (
        "source-primary-cash-relations-v1"
    )
    source: StatementCashSourceV1
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witnesses: tuple[StatementCashRejectedWitnessV1, ...] = ()


StatementCashEvidenceV1 = Annotated[
    StatementCashProvedV1 | StatementCashRefusedV1, Field(discriminator="status")
]


class StatementCashProofRefV1(CashTransportModel):
    proof_digest: Digest
    observation_digest: Digest
    row_id: CashRowId
