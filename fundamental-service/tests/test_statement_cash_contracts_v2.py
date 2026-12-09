"""Strict versioned cash evidence DTO boundary tests."""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from pydantic import TypeAdapter, ValidationError

from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.statement_cash_contracts import (
    StatementCashCandidateDiagnosticV2,
    StatementCashCellWitnessV1,
    StatementCashEvidence,
    StatementCashMemberHeaderWitnessesV2,
    StatementCashMemberV2,
    StatementCashOccurrenceBindingV2,
    StatementCashOccurrenceDiagnosticV2,
    StatementCashObservationV1,
    StatementCashPlacementV2,
    StatementCashComponentScopeV1,
    StatementCashMeasureScopeV1,
    CashCompositionOperandsV1,
    StatementCashSupportedRelationV1,
    StatementCashProvedV1,
    StatementCashProvedV2,
    StatementCashRefusedV1,
    StatementCashRefusedV2,
    is_cash_proved,
    statement_cash_member_digest,
)
from test_statement_cash import CASH_ROWS, cash_original


def _cell(
    document: str,
    document_hash: str,
    table: str,
    row_index: int,
    column_index: int,
) -> StatementCashCellWitnessV1:
    row_path = f"{table}/tr[{row_index + 1}]"
    cell_path = f"{row_path}/td[{column_index + 1}]"
    digest = hashlib.sha256(cell_path.encode()).hexdigest()
    return StatementCashCellWitnessV1(
        document_name=document,
        document_hash=document_hash,
        table_path=table,
        row_path=row_path,
        cell_path=cell_path,
        cell_digest=digest,
    )


def _member(
    document: str,
    document_hash: str,
    table: str,
    table_index: int,
    covered_rows: tuple[str, ...],
    occurrence_ordinals: tuple[int, ...],
) -> StatementCashMemberV2:
    header_cells = tuple(
        _cell(document, document_hash, table, index, 0) for index in range(4)
    )
    model = StatementCashMemberV2(
        member_digest=statement_cash_member_digest(document, document_hash, table),
        document_name=document,
        document_hash=document_hash,
        table_path=table,
        table_index=table_index,
        amount_column=1,
        amount_column_end=2,
        header_witnesses=StatementCashMemberHeaderWitnessesV2(
            issuer_cells=(header_cells[0],),
            title_cells=(header_cells[1],),
            unit_cells=(header_cells[2],),
            annual_period_cells=(header_cells[3],),
        ),
        covered_row_digests=covered_rows,
        occurrence_ordinals=occurrence_ordinals,
    )
    return model


def _v1_proof(tmp_path: Path) -> StatementCashProvedV1:
    original = cash_original(tmp_path)
    evidence = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    assert isinstance(evidence, StatementCashProvedV1)
    return evidence


def _v2_proof(tmp_path: Path) -> StatementCashProvedV2:
    v1 = _v1_proof(tmp_path)
    first_observation = v1.observations[0]
    first_cell = first_observation.source_cells[0]
    document = first_cell.document_name
    document_hash = first_cell.document_hash
    first_table = v1.table_path
    second_table = f"{first_table}/continuation"
    partitions = (CASH_ROWS[:5], CASH_ROWS[5:])
    table_paths = (first_table, second_table)
    members: list[StatementCashMemberV2] = []
    member_by_row = {}
    row_digests: list[str] = []
    next_occurrence_ordinal = 0
    for table_index, (table_path, row_ids) in enumerate(
        zip(table_paths, partitions, strict=True), start=1
    ):
        table_row_digests = [
            hashlib.sha256(f"{table_path}/tr[{index + 1}]".encode()).hexdigest()
            for index in range(4)
        ]
        member = _member(
            document,
            document_hash,
            table_path,
            table_index,
            tuple(table_row_digests),
            (
                *range(next_occurrence_ordinal, next_occurrence_ordinal + len(row_ids)),
                1000 + table_index,
            ),
        )
        next_occurrence_ordinal += len(row_ids)
        members.append(member)
        row_digests.extend(table_row_digests)
        for row_id in row_ids:
            member_by_row[row_id] = member

    observations_by_digest = {
        observation.observation_digest: observation for observation in v1.observations
    }
    row_to_digest = {
        row.row_id: row.selected_observation_digests[0]
        for row in v1.rows
        if row.selected_observation_digests
    }
    observations = []
    placements = []
    ordinal = 0
    next_row_index = {member.member_digest: 4 for member in members}
    for row_id in CASH_ROWS:
        observation = observations_by_digest[row_to_digest[row_id]]
        member = member_by_row[row_id]
        row_index = next_row_index[member.member_digest]
        next_row_index[member.member_digest] += 1
        row_path = f"{member.table_path}/tr[{row_index + 1}]"
        source_cell = _cell(document, document_hash, member.table_path, row_index, 1)
        row_digest = hashlib.sha256(row_path.encode()).hexdigest()
        row_digests.append(row_digest)
        observation = observation.model_copy(update={"source_cells": (source_cell,)})
        observations.append(observation)
        binding = StatementCashOccurrenceBindingV2(
            structure_ordinal=ordinal,
            occurrence_digest=observation.occurrence_digests[0],
            fact_digest=observation.observation_digest,
            member_digest=member.member_digest,
            source_cell=source_cell,
            source_column=1,
            observation_digest=observation.observation_digest,
        )
        placements.append(
            StatementCashPlacementV2(
                member_digest=member.member_digest,
                logical_ordinal=ordinal,
                row_index=row_index,
                row_path=row_path,
                row_digest=row_digest,
                cash_row_id=row_id,
                concept=observation.concept,
                namespace=observation.namespace,
                preferred_label=(
                    "http://www.xbrl.org/2003/role/periodStartLabel"
                    if row_id == "cash_flow_beginning_balance"
                    else "http://www.xbrl.org/2003/role/periodEndLabel"
                    if row_id == "cash_flow_ending_balance"
                    else None
                ),
                presentation_edge_digests=(
                    hashlib.sha256(row_id.encode()).hexdigest(),
                ),
                occurrence_bindings=(binding,),
            )
        )
        ordinal += 1
    members = [
        member.model_copy(
            update={
                "covered_row_digests": tuple(
                    sorted(
                        (
                            *member.covered_row_digests,
                            *(
                                placement.row_digest
                                for placement in placements
                                if placement.member_digest == member.member_digest
                            ),
                        )
                    )
                )
            }
        )
        for member in members
    ]
    return StatementCashProvedV2(
        source=v1.source,
        role_uri=v1.role_uri,
        members=tuple(members),
        placements=tuple(placements),
        observations=tuple(observations),
        rows=v1.rows,
        relations=v1.relations,
        covered_row_digests=tuple(sorted(row_digests)),
    )


def test_v1_cash_evidence_round_trips_and_rejects_v2_fields(tmp_path):
    from src.shared.artifacts.statement_cash_contracts import (
        StatementCashEvidence as CoreStatementCashEvidence,
        is_cash_proved as core_is_cash_proved,
    )

    proof = _v1_proof(tmp_path)
    payload = proof.model_dump(mode="json")
    adapter = TypeAdapter(StatementCashEvidence)
    assert set(StatementCashProvedV1.model_fields) == {
        "status",
        "policy_version",
        "source",
        "role_uri",
        "document_name",
        "table_path",
        "amount_column",
        "observations",
        "rows",
        "relations",
        "covered_row_digests",
    }
    assert set(StatementCashSupportedRelationV1.model_fields) == {
        "status",
        "check_id",
        "operands",
        "presentation_edge_digests",
        "calculation_edge_digests",
        "covered_row_digests",
    }
    assert set(StatementCashRefusedV1.model_fields) == {
        "status",
        "policy_version",
        "source",
        "issue_codes",
        "witnesses",
    }

    restored = adapter.validate_json(json.dumps(payload))
    core_restored = TypeAdapter(CoreStatementCashEvidence).validate_json(
        json.dumps(payload)
    )

    assert isinstance(restored, StatementCashProvedV1)
    assert restored.model_dump(mode="json") == payload
    assert core_restored.model_dump(mode="json") == payload
    assert core_is_cash_proved(core_restored)
    assert is_cash_proved(restored)
    legacy_payload = {
        key: value for key, value in payload.items() if key != "policy_version"
    }
    assert isinstance(
        adapter.validate_json(json.dumps(legacy_payload)), StatementCashProvedV1
    )
    with pytest.raises(ValidationError):
        StatementCashProvedV1.model_validate_json(
            json.dumps({**payload, "members": []})
        )
    with pytest.raises(ValidationError):
        adapter.validate_json(
            json.dumps(
                {**payload, "policy_version": "source-primary-cash-relations-v3"}
            )
        )


def test_v2_cash_evidence_round_trips_through_service_and_core(tmp_path):
    from src.shared.artifacts.statement_cash_contracts import (
        StatementCashEvidence as CoreStatementCashEvidence,
        is_cash_proved as core_is_cash_proved,
        statement_cash_member_digest as core_member_digest,
    )

    proof = _v2_proof(tmp_path)
    payload = proof.model_dump(mode="json")
    service_restored = TypeAdapter(StatementCashEvidence).validate_json(
        json.dumps(payload)
    )
    core_restored = TypeAdapter(CoreStatementCashEvidence).validate_json(
        json.dumps(payload)
    )

    assert isinstance(service_restored, StatementCashProvedV2)
    assert service_restored.model_dump(mode="json") == payload
    assert core_restored.model_dump(mode="json") == payload
    assert core_is_cash_proved(core_restored)
    assert is_cash_proved(service_restored)
    member = proof.members[0]
    assert (
        core_member_digest(
            member.document_name, member.document_hash, member.table_path
        )
        == member.member_digest
    )


def test_v2_requires_two_members_and_contiguous_logical_placements(tmp_path):
    proof = _v2_proof(tmp_path)
    payload = proof.model_dump(mode="json")

    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "members": payload["members"][:1]})
        )

    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "placements": payload["placements"][:5]})
        )

    placements = [*payload["placements"]]
    placements[0] = {**placements[0], "logical_ordinal": 1}
    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "placements": placements})
        )

    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "rows": payload["rows"][:-1]})
        )

    members = [*payload["members"]]
    first_member = {
        **members[0],
        "occurrence_ordinals": members[0]["occurrence_ordinals"][1:],
    }
    members[0] = first_member
    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "members": members})
        )

    members = [*payload["members"]]
    second_member = {
        **members[1],
        "occurrence_ordinals": sorted([*members[1]["occurrence_ordinals"], 0]),
    }
    members[1] = second_member
    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "members": members})
        )

    document, document_hash = proof.source.source_documents[0]
    competing_candidate = {
        "document_name": document,
        "document_hash": document_hash,
        "table_path": "/html/body/table[99]",
        "table_index": 98,
        "disposition": "conflict",
        "reason_codes": ["STATEMENT_CASH_MEMBER_CONFLICT"],
        "occurrences": [],
        "witnesses": [],
    }
    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "candidate_diagnostics": [competing_candidate]})
        )


def test_v2_rejects_foreign_cells_and_duplicate_selected_occurrences(tmp_path):
    proof = _v2_proof(tmp_path)
    payload = proof.model_dump(mode="json")
    placements = [*payload["placements"]]
    first = dict(placements[0])
    bindings = [*first["occurrence_bindings"]]
    foreign_cell = {**bindings[0]["source_cell"], "document_name": "other.htm"}
    bindings[0] = {**bindings[0], "source_cell": foreign_cell}
    first["occurrence_bindings"] = bindings
    placements[0] = first

    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "placements": placements})
        )

    placements = [*payload["placements"]]
    first = dict(placements[0])
    bindings = [*first["occurrence_bindings"]]
    duplicate = {**bindings[0], "structure_ordinal": 99}
    bindings.append(duplicate)
    first["occurrence_bindings"] = bindings
    placements[0] = first
    members = [*payload["members"]]
    members[0] = {
        **members[0],
        "occurrence_ordinals": sorted([*members[0]["occurrence_ordinals"], 99]),
    }

    with pytest.raises(ValidationError):
        StatementCashProvedV2.model_validate_json(
            json.dumps({**payload, "placements": placements, "members": members})
        )


def test_v2_refusal_round_trips_with_source_bound_candidate_diagnostic(tmp_path):
    proof = _v1_proof(tmp_path)
    document, document_hash = proof.source.source_documents[0]
    table_path = "/html/body/table[99]"
    source_cell = _cell(document, document_hash, table_path, 0, 1)
    refused = StatementCashRefusedV2(
        source=proof.source,
        issue_codes=("STATEMENT_CASH_MEMBER_UNPROVEN",),
        candidate_diagnostics=(
            StatementCashCandidateDiagnosticV2(
                document_name=document,
                document_hash=document_hash,
                table_path=table_path,
                table_index=98,
                disposition="conflict",
                reason_codes=("STATEMENT_CASH_MEMBER_HEADER_MISMATCH",),
                occurrences=(
                    StatementCashOccurrenceDiagnosticV2(
                        structure_ordinal=999,
                        occurrence_digest="a" * 64,
                        fact_digest="b" * 64,
                        source_cell=source_cell,
                    ),
                ),
            ),
        ),
    )
    payload = refused.model_dump(mode="json")

    restored = TypeAdapter(StatementCashEvidence).validate_json(json.dumps(payload))

    assert isinstance(restored, StatementCashRefusedV2)
    assert restored.model_dump(mode="json") == payload
    assert not is_cash_proved(restored)


def test_v2_keeps_relation_only_composition_cells_outside_primary_members(tmp_path):
    proof = _v2_proof(tmp_path)
    document, document_hash = proof.source.source_documents[0]
    note_table = "/html/body/table[99]"

    def note_observation(
        digest: str,
        concept: str,
        value: str,
        scope: StatementCashMeasureScopeV1 | StatementCashComponentScopeV1,
    ) -> StatementCashObservationV1:
        cell = _cell(document, document_hash, note_table, ord(digest[0]) - 99, 1)
        return StatementCashObservationV1(
            observation_digest=digest,
            concept=concept,
            namespace=proof.source.taxonomy_namespace,
            context_id=f"note-{digest[:8]}",
            period_start=None,
            period_end=None,
            instant=proof.source.period_end,
            unit="iso4217:USD",
            value=Decimal(value),
            decimals="-6",
            scope=scope,
            occurrence_digests=(hashlib.sha256(digest.encode()).hexdigest(),),
            source_cells=(cell,),
        )

    cash_component = note_observation(
        "c" * 64,
        "us-gaap:CashAndCashEquivalentsAtCarryingValue",
        "100",
        StatementCashMeasureScopeV1(
            measure="balance",
            restricted_cash="including",
            disposal_group="not_specified",
            discontinued_operations="not_specified",
        ),
    )
    restricted_current = note_observation(
        "d" * 64,
        "us-gaap:RestrictedCashCurrent",
        "10",
        StatementCashComponentScopeV1(component="restricted_cash_current"),
    )
    restricted_noncurrent = note_observation(
        "e" * 64,
        "us-gaap:RestrictedCashNoncurrent",
        "14",
        StatementCashComponentScopeV1(component="restricted_cash_noncurrent"),
    )
    closing = next(
        observation
        for observation in proof.observations
        if observation.observation_digest
        == next(
            row.selected_observation_digests[0]
            for row in proof.rows
            if row.row_id == "cash_flow_ending_balance"
        )
    )
    composition = StatementCashSupportedRelationV1(
        check_id="closing_cash_composition",
        operands=CashCompositionOperandsV1(
            kind="closing_cash_composition",
            cash_and_equivalents=cash_component.observation_digest,
            restricted_current=restricted_current.observation_digest,
            restricted_noncurrent=restricted_noncurrent.observation_digest,
            reported_total=closing.observation_digest,
        ),
        presentation_edge_digests=("f" * 64,),
        calculation_edge_digests=("a" * 64,),
        covered_row_digests=("b" * 64,),
    )
    relations = tuple(
        composition if relation.check_id == "closing_cash_composition" else relation
        for relation in proof.relations
    )
    payload = proof.model_copy(
        update={
            "observations": (
                *proof.observations,
                cash_component,
                restricted_current,
                restricted_noncurrent,
            ),
            "relations": relations,
        }
    ).model_dump(mode="json")

    restored = StatementCashProvedV2.model_validate_json(json.dumps(payload))

    assert len(restored.members) == 2
    assert all(
        cell.table_path == note_table
        for observation in (
            cash_component,
            restricted_current,
            restricted_noncurrent,
        )
        for cell in observation.source_cells
    )
    assert note_table not in {member.table_path for member in restored.members}


def test_cash_evidence_union_exports_four_variants_through_fastapi_openapi():
    app = FastAPI()

    @app.get("/cash", response_model=StatementCashEvidence)
    def get_cash_evidence() -> None:
        raise NotImplementedError

    schema = app.openapi()
    response = schema["paths"]["/cash"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    variants = {
        reference["$ref"].rsplit("/", 1)[-1]
        for reference in response["oneOf"]
        if "$ref" in reference
    }

    assert variants == {
        "StatementCashProvedV1",
        "StatementCashRefusedV1",
        "StatementCashProvedV2",
        "StatementCashRefusedV2",
    }
