"""A logical cash statement preserves every physical member's source identity."""

from decimal import Decimal

import pytest

from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.statement_cash_contracts import StatementCashProvedV1
from fundamental_service.xbrl_statement_structure import (
    XbrlStatementCellV1,
    XbrlStatementRowV1,
)
from test_statement_cash import CASH_ROWS, PRESENTATION, ROLE, cash_original


def continued_cash_original(tmp_path, *, split_at, shifted_column=False):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    source_rows = structure.surface_evidence.rows
    current = next(
        fact for fact in original.report.facts if fact.context_id == "cash-context-0"
    )
    assert current.period_end is not None
    row_locations = {}
    members = []
    for member_index, source_member in enumerate(
        (source_rows[:split_at], source_rows[split_at:])
    ):
        table = f"/html/body/table[{member_index + 2}]"
        amount_column = 2 if member_index and shifted_column else 1
        headers = (
            "Example Co",
            "CONSOLIDATED STATEMENTS OF CASH FLOWS",
            "(In dollars)",
            str(current.period_end.year),
        )
        for index, text in enumerate(headers):
            row_path = f"{table}/tr[{index + 1}]"
            members.append(
                XbrlStatementRowV1(
                    document_name="issuer.htm",
                    document_hash=original.source.parser_input_hash,
                    table_path=table,
                    row_path=row_path,
                    row_index=index,
                    cells=(
                        XbrlStatementCellV1(
                            cell_path=f"{row_path}/td[1]",
                            column_index=0,
                            colspan=amount_column
                            if index == len(headers) - 1
                            else amount_column + 1,
                            rowspan=1,
                            text="" if index == len(headers) - 1 else text,
                            unmapped_text=()
                            if index == len(headers) - 1
                            else ((f"{row_path}/td[1]/text()", text),),
                            fact_digests=(),
                            nil_fact_digests=(),
                            hidden=False,
                            nested_table=False,
                        ),
                    )
                    + (
                        (
                            XbrlStatementCellV1(
                                cell_path=f"{row_path}/td[2]",
                                column_index=amount_column,
                                colspan=1,
                                rowspan=1,
                                text=text,
                                unmapped_text=((f"{row_path}/td[2]/text()", text),),
                                fact_digests=(),
                                nil_fact_digests=(),
                                hidden=False,
                                nested_table=False,
                            ),
                        )
                        if index == len(headers) - 1
                        else ()
                    ),
                )
            )
        for index, row in enumerate(source_member, start=len(headers)):
            row_path = f"{table}/tr[{index + 1}]"
            row_locations[row.row_path] = (table, row_path, member_index + 1, index)
            members.append(
                row.model_copy(
                    update={
                        "table_path": table,
                        "row_path": row_path,
                        "row_index": index,
                        "cells": tuple(
                            cell.model_copy(
                                update={
                                    "cell_path": cell.cell_path.replace(
                                        row.row_path, row_path
                                    ),
                                    "column_index": amount_column
                                    if cell.fact_digests
                                    else 0,
                                    "colspan": 1
                                    if cell.fact_digests
                                    else amount_column,
                                    "unmapped_text": tuple(
                                        (path.replace(row.row_path, row_path), text)
                                        for path, text in cell.unmapped_text
                                    ),
                                }
                            )
                            for cell in row.cells
                        ),
                    }
                )
            )
    occurrences = []
    for occurrence in structure.occurrences:
        location = row_locations.get(occurrence.row_path)
        if occurrence.document_name != "issuer.htm" or location is None:
            occurrences.append(occurrence)
            continue
        table, row_path, table_index, row_index = location
        occurrences.append(
            occurrence.model_copy(
                update={
                    "table_path": table,
                    "row_path": row_path,
                    "table_index": table_index,
                    "row_index": row_index,
                    "element_path": occurrence.element_path.replace(
                        occurrence.row_path, row_path
                    ),
                }
            )
        )
    order = 0
    relationships = []
    for edge in structure.relationships:
        if edge.role_uri == ROLE and edge.arcrole == PRESENTATION:
            order += 1
            edge = edge.model_copy(update={"order": Decimal(order)})
        relationships.append(edge)
    structure = structure.model_copy(
        update={
            "relationships": tuple(relationships),
            "occurrences": tuple(occurrences),
            "surface_evidence": structure.surface_evidence.model_copy(
                update={"rows": tuple(members)}
            ),
        }
    )
    return original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )


@pytest.mark.parametrize("split_at", (2, 5), ids=("split-anchors", "split-endpoints"))
@pytest.mark.parametrize("shifted_column", (False, True), ids=("aligned", "shifted"))
def test_source_proved_cash_continuation_admits_all_seven_rows(
    tmp_path, split_at, shifted_column
):
    original = continued_cash_original(
        tmp_path, split_at=split_at, shifted_column=shifted_column
    )
    selected = select_primary_statement_scope(original, cash_relations=True)
    outcomes = {row_id: selected.row(row_id).category for row_id in CASH_ROWS}
    assert outcomes == dict.fromkeys(CASH_ROWS, "selected"), outcomes
    assert selected.cash_evidence
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashProvedV1)
    assert {
        cell.table_path for item in proof.observations for cell in item.source_cells
    } == {
        "/html/body/table[2]",
        "/html/body/table[3]",
    }
