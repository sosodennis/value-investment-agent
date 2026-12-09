"""A logical cash statement preserves every physical member's source identity."""

import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_cash_contracts import (
    StatementCashProvedV2,
    StatementCashRefusedV2,
)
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
    selected = select_primary_statement_scope(
        original,
        cash_relations=True,
        cash_policy="source-primary-cash-relations-v2",
    )
    outcomes = {row_id: selected.row(row_id).category for row_id in CASH_ROWS}
    assert outcomes == dict.fromkeys(CASH_ROWS, "selected"), outcomes
    assert selected.cash_evidence
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashProvedV2)
    assert len(proof.members) == 2
    assert tuple(item.logical_ordinal for item in proof.placements) == tuple(
        range(len(proof.placements))
    )
    assert {
        cell.table_path for item in proof.observations for cell in item.source_cells
    } == {
        "/html/body/table[2]",
        "/html/body/table[3]",
    }


@pytest.mark.parametrize("visible_section", (True, False))
def test_supplemental_detail_requires_network_and_visible_section(
    tmp_path, visible_section
):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    template = next(
        fact
        for fact in original.report.facts
        if fact.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    fact = template.model_copy(
        update={"concept": "us-gaap:InterestPaidNet", "value": "2"}
    )
    digest = sha256_digest(fact)
    last_row = structure.surface_evidence.rows[-1]

    def row(index, text, amount=False):
        path = f"{last_row.table_path}/tr[{index + 1}]"
        return last_row.model_copy(
            update={
                "row_path": path,
                "row_index": index,
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "cell_path": f"{path}/td[{number + 1}]",
                            "text": "2"
                            if number and amount
                            else text
                            if not number
                            else "",
                            "fact_digests": (digest,) if number and amount else (),
                            "unmapped_text": (),
                        }
                    )
                    for number, cell in enumerate(last_row.cells)
                ),
            }
        )

    heading = row(
        last_row.row_index + 1,
        "Supplemental disclosures of cash flow information"
        if visible_section
        else "Details",
    )
    detail = row(last_row.row_index + 2, "Interest paid", amount=True)
    occurrence = next(
        item for item in structure.occurrences if item.row_path == last_row.row_path
    ).model_copy(
        update={
            "fact_digest": digest,
            "concept": fact.concept,
            "context_id": fact.context_id,
            "row_path": detail.row_path,
            "row_index": detail.row_index,
            "element_id": "supplemental-interest",
            "element_path": detail.cells[-1].cell_path + "/ix:nonFraction",
        }
    )
    edge = next(
        edge
        for edge in structure.relationships
        if edge.arcrole == PRESENTATION and edge.role_uri == ROLE
    )
    supplemental = "us-gaap:SupplementalCashFlowInformationAbstract"
    structure = structure.model_copy(
        update={
            "occurrences": (*structure.occurrences, occurrence),
            "relationships": (
                *structure.relationships,
                edge.model_copy(
                    update={
                        "from_concept": "us-gaap:StatementOfCashFlowsAbstract",
                        "to_concept": supplemental,
                        "order": Decimal(100),
                        "preferred_label": None,
                    }
                ),
                edge.model_copy(
                    update={
                        "from_concept": supplemental,
                        "to_concept": fact.concept,
                        "order": Decimal(1),
                        "preferred_label": None,
                    }
                ),
            ),
            "surface_evidence": structure.surface_evidence.model_copy(
                update={"rows": (*structure.surface_evidence.rows, heading, detail)}
            ),
        }
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "facts": (*original.report.facts, fact),
                    "statement_structure": structure,
                }
            )
        }
    )
    selected = select_primary_statement_scope(
        original, cash_relations=True, cash_policy="source-primary-cash-relations-v2"
    )
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashProvedV2), getattr(proof, "issue_codes", ())
    fx = next(
        row for row in proof.rows if row.row_id == "effect_of_exchange_rates_on_cash"
    )
    assert fx.category == ("selected" if visible_section else "unsupported")
    if not visible_section:
        assert fx.reason_codes == ("STATEMENT_CASH_UNCLASSIFIED_MONETARY_CELL",)


def test_cash_proof_is_identical_across_python_process_hash_seeds(tmp_path):
    script = """
import hashlib
import sys
from pathlib import Path
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.serialization import canonical_bytes
from test_statement_cash import BALANCE, INCLUSIVE
from test_statement_cash_continuations import continued_cash_original
from test_statement_cash_refusals import append_amount
original = continued_cash_original(Path(sys.argv[1]), split_at=2)
for index, concept in enumerate((BALANCE, INCLUSIVE, BALANCE, INCLUSIVE), start=4):
    original = append_amount(original, concept=concept, value="1",
        role="https://example.org/role/SeparateCashNote",
        table=f"/html/body/table[{index}]")
result = select_primary_statement_scope(original, cash_relations=True,
    cash_policy="source-primary-cash-relations-v2")
assert result.cash_evidence[0].status == "proved"
assert len(result.cash_evidence[0].candidate_diagnostics) >= 4
sys.stdout.buffer.write(canonical_bytes({
    "report": hashlib.sha256(original.report.model_dump_json().encode()).hexdigest(),
    "scope": result.model_dump(mode="json")}))
"""
    executions = [
        subprocess.run(
            [sys.executable, "-c", script, str(tmp_path)],
            capture_output=True,
            check=False,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join(
                    (
                        str(Path(__file__).parents[1] / "src"),
                        str(Path(__file__).parent),
                        str(Path(__file__).parents[2] / "finance-agent-core"),
                    )
                ),
                "PYTHONHASHSEED": str(seed),
            },
        )
        for seed in (1, 2, 3)
    ]
    assert all(result.returncode == 0 for result in executions), [
        result.stderr.decode() for result in executions
    ]
    outputs = [result.stdout for result in executions]
    assert outputs[0] == outputs[1] == outputs[2]


@pytest.mark.parametrize(
    "changes",
    (
        {"unit": "iso4217:EUR"},
        {"entity_identifier": "0000000002"},
        {"dimensions": (("us-gaap:StatementBusinessSegmentsAxis", "issuer:Segment"),)},
    ),
)
def test_invalid_current_activity_still_emits_source_backed_refusal(tmp_path, changes):
    from test_cash_statement_membership import _replace_fact

    original = continued_cash_original(tmp_path, split_at=2)
    changed = _replace_fact(
        original,
        lambda fact: fact.concept
        == "us-gaap:NetCashProvidedByUsedInFinancingActivities",
        **changes,
    )
    selected = select_primary_statement_scope(
        changed, cash_relations=True, cash_policy="source-primary-cash-relations-v2"
    )
    assert len(selected.cash_evidence) == 1
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashRefusedV2)
    assert "STATEMENT_CASH_DISCLOSED_NOT_ADMITTED" in proof.issue_codes
    assert "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED" in proof.issue_codes
    assert any(item.occurrences for item in proof.candidate_diagnostics)
    assert all(selected.row(row_id).category == "unsupported" for row_id in CASH_ROWS)
