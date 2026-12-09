"""Source-bound tests for logical cash statement membership."""

from decimal import Decimal

import pytest
from test_statement_cash_continuations import (
    CASH_ROWS,
    PRESENTATION,
    continued_cash_original,
)

from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_cash_membership import (
    CashContinuationRefusal,
    LogicalCashStatement,
    select_cash_continuation,
)
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementRowV1,
)


@pytest.mark.parametrize("split_at", (2, 5), ids=("split-anchors", "split-endpoints"))
@pytest.mark.parametrize("shifted_column", (False, True), ids=("aligned", "shifted"))
def test_selector_proves_exact_graph_partition(tmp_path, split_at, shifted_column):
    original = continued_cash_original(
        tmp_path, split_at=split_at, shifted_column=shifted_column
    )
    activity = next(
        fact
        for fact in original.report.facts
        if fact.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    assert activity.period_end is not None
    assert activity.period_start is not None and activity.period_end is not None

    selected = select_cash_continuation(
        original,
        namespace=activity.namespace_uri,
        period=(activity.period_start, activity.period_end),
    )

    assert isinstance(selected, LogicalCashStatement)
    assert [
        [placement.graph.logical_ordinal for placement in member.placements]
        for member in selected.members
    ] == [list(range(split_at)), list(range(split_at, len(CASH_ROWS)))]
    assert [member.table_index for member in selected.members] == [1, 2]
    assert all(member.header_witnesses.issuer_cells for member in selected.members)
    assert all(member.header_witnesses.title_cells for member in selected.members)
    assert all(member.header_witnesses.unit_cells for member in selected.members)
    assert all(
        member.header_witnesses.annual_period_cells for member in selected.members
    )
    assert len(
        {
            placement.occurrence_ordinal
            for member in selected.members
            for placement in member.placements
        }
    ) == len(CASH_ROWS)


def _change_member_header(original, *, table_path, old_text, new_text, hidden=False):
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(update={"text": new_text, "hidden": hidden})
                    if row.table_path == table_path and old_text in cell.text
                    else cell
                    for cell in row.cells
                )
            }
        )
        for row in structure.surface_evidence.rows
    )
    return original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "surface_evidence": structure.surface_evidence.model_copy(
                                update={"rows": rows}
                            )
                        }
                    )
                }
            )
        }
    )


def _selection(original):
    activity = next(
        fact
        for fact in original.report.facts
        if fact.concept == "us-gaap:NetCashProvidedByUsedInInvestingActivities"
    )
    assert activity.period_start is not None and activity.period_end is not None
    return select_cash_continuation(
        original,
        namespace=activity.namespace_uri,
        period=(activity.period_start, activity.period_end),
    )


def _replace_fact(original, predicate, **updates):
    report = original.report
    structure = report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    facts = list(report.facts)
    target_index = next(index for index, fact in enumerate(facts) if predicate(fact))
    old_fact = facts[target_index]
    new_fact = old_fact.model_copy(update=updates)
    old_digest = sha256_digest(old_fact)
    new_digest = sha256_digest(new_fact)
    facts[target_index] = new_fact
    occurrences = tuple(
        occurrence.model_copy(
            update={
                "fact_digest": new_digest,
                "concept": new_fact.concept,
                "context_id": new_fact.context_id,
            }
        )
        if occurrence.fact_digest == old_digest
        else occurrence
        for occurrence in structure.occurrences
    )
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "fact_digests": tuple(
                                new_digest if digest == old_digest else digest
                                for digest in cell.fact_digests
                            ),
                            "nil_fact_digests": tuple(
                                new_digest if digest == old_digest else digest
                                for digest in cell.nil_fact_digests
                            ),
                        }
                    )
                    for cell in row.cells
                )
            }
        )
        for row in structure.surface_evidence.rows
    )
    return original.model_copy(
        update={
            "report": report.model_copy(
                update={
                    "facts": tuple(facts),
                    "statement_structure": structure.model_copy(
                        update={
                            "occurrences": occurrences,
                            "surface_evidence": structure.surface_evidence.model_copy(
                                update={"rows": rows}
                            ),
                        }
                    ),
                }
            )
        }
    )


def test_selector_refuses_a_hidden_member_title_with_candidate_evidence(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    original = _change_member_header(
        original,
        table_path="/html/body/table[3]",
        old_text="CONSOLIDATED STATEMENTS OF CASH FLOWS",
        new_text="CONSOLIDATED STATEMENTS OF CASH FLOWS",
        hidden=True,
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_TITLE_HIDDEN" in result.issue_codes
    assert any(
        diagnostic.disposition == "conflict"
        and diagnostic.reason_codes == ("STATEMENT_CASH_MEMBER_TITLE_HIDDEN",)
        and diagnostic.occurrences
        for diagnostic in result.candidate_diagnostics
    )


def test_selector_refuses_to_join_a_titleless_neighbor(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    original = _change_member_header(
        original,
        table_path="/html/body/table[3]",
        old_text="CONSOLIDATED STATEMENTS OF CASH FLOWS",
        new_text="Cash flow details",
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert result.issue_codes == ("STATEMENT_CASH_CONTINUATION_COVERAGE_UNRESOLVED",)
    assert any(
        diagnostic.disposition == "excluded"
        and diagnostic.reason_codes == ("STATEMENT_CASH_MEMBER_TITLE_NOT_PRESENT",)
        and diagnostic.occurrences
        for diagnostic in result.candidate_diagnostics
    )


def test_selector_refuses_duplicate_selected_occurrence(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None
    duplicate = next(
        item
        for item in structure.occurrences
        if item.table_path == "/html/body/table[2]"
        and item.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={"occurrences": (*structure.occurrences, duplicate)}
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_OCCURRENCE_CENSUS_UNRESOLVED" in result.issue_codes


def test_selector_refuses_graph_order_that_reverses_physical_table_order(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None
    occurrences = tuple(
        occurrence.model_copy(
            update={
                "table_index": 2
                if occurrence.table_path == "/html/body/table[2]"
                else 1
            }
        )
        if occurrence.table_path in {"/html/body/table[2]", "/html/body/table[3]"}
        else occurrence
        for occurrence in structure.occurrences
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={"occurrences": occurrences}
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_SOURCE_ORDER_CONFLICT" in result.issue_codes


@pytest.mark.parametrize(
    ("updates", "expected"),
    (
        ({"entity_identifier": "9999999999"}, "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED"),
        ({"unit": "iso4217:EUR"}, "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED"),
        (
            {"dimensions": (("example:Axis", "example:Member"),)},
            "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED",
        ),
        (
            {"namespace_uri": "http://example.org/other"},
            "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED",
        ),
        ({"context_id": "wrong-context"}, "STATEMENT_CASH_PARSER_OMISSION"),
    ),
)
def test_selector_refuses_fact_scope_or_identity_mismatch(tmp_path, updates, expected):
    original = continued_cash_original(tmp_path, split_at=2)
    original = _replace_fact(
        original,
        lambda fact: (
            fact.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
        ),
        **updates,
    )
    if "context_id" in updates:
        structure = original.report.statement_structure
        assert structure is not None
        occurrences = tuple(
            occurrence.model_copy(update={"context_id": "cash-context-0"})
            if occurrence.concept
            == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
            else occurrence
            for occurrence in structure.occurrences
        )
        original = original.model_copy(
            update={
                "report": original.report.model_copy(
                    update={
                        "statement_structure": structure.model_copy(
                            update={"occurrences": occurrences}
                        )
                    }
                )
            }
        )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert expected in result.issue_codes


def test_selector_refuses_wrong_member_annual_header_year(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    original = _change_member_header(
        original,
        table_path="/html/body/table[3]",
        old_text="2025",
        new_text="2024",
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_PERIOD_UNRESOLVED" in result.issue_codes


def test_selector_refuses_missing_member_occurrence(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    removed = next(
        occurrence
        for occurrence in structure.occurrences
        if occurrence.table_path == "/html/body/table[2]"
        and occurrence.concept == "us-gaap:NetCashProvidedByUsedInInvestingActivities"
    )
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "fact_digests": tuple(
                                digest
                                for digest in cell.fact_digests
                                if digest != removed.fact_digest
                            )
                        }
                    )
                    for cell in row.cells
                )
            }
        )
        for row in structure.surface_evidence.rows
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "surface_evidence": structure.surface_evidence.model_copy(
                                update={"rows": rows}
                            )
                        }
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_OCCURRENCE_CENSUS_UNRESOLVED" in result.issue_codes


def test_selector_refuses_incomplete_graph_partition(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None
    edges = tuple(
        edge
        for edge in structure.relationships
        if not (
            edge.role_uri == "https://example.org/role/ConsolidatedCashFlows"
            and edge.to_concept == "us-gaap:NetCashProvidedByUsedInFinancingActivities"
        )
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={"relationships": edges}
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_PRIMARY_ROLE_INCOMPLETE" in result.issue_codes


def test_selector_counts_title_bearing_unmapped_current_monetary_table(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    activity = next(
        fact
        for fact in original.report.facts
        if fact.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    unknown_fact = activity.model_copy(
        update={
            "concept": "us-gaap:UnmappedCurrentCashRow",
            "context_id": "unmapped-current-cash-context",
            "value": "7",
        }
    )
    fact_digest = sha256_digest(unknown_fact)
    table_path = "/html/body/table[4]"
    document_name = "issuer.htm"
    document_hash = original.source.parser_input_hash
    header_text = (
        "Example Co",
        "CONSOLIDATED STATEMENTS OF CASH FLOWS",
        "(In dollars)",
    )
    header_rows = []
    for index, text in enumerate(header_text):
        row_path = f"{table_path}/tr[{index + 1}]"
        cell = XbrlStatementCellV1(
            cell_path=f"{row_path}/td[1]",
            column_index=0,
            colspan=2,
            rowspan=1,
            text=text,
            unmapped_text=((f"{row_path}/td[1]/text()", text),),
            fact_digests=(),
            nil_fact_digests=(),
            hidden=False,
            nested_table=False,
        )
        header_rows.append(
            XbrlStatementRowV1(
                document_name=document_name,
                document_hash=document_hash,
                table_path=table_path,
                row_path=row_path,
                row_index=index,
                cells=(cell,),
            )
        )
    year_row_path = f"{table_path}/tr[4]"
    year_row = XbrlStatementRowV1(
        document_name=document_name,
        document_hash=document_hash,
        table_path=table_path,
        row_path=year_row_path,
        row_index=3,
        cells=(
            XbrlStatementCellV1(
                cell_path=f"{year_row_path}/td[1]",
                column_index=0,
                colspan=1,
                rowspan=1,
                text="",
                unmapped_text=(),
                fact_digests=(),
                nil_fact_digests=(),
                hidden=False,
                nested_table=False,
            ),
            XbrlStatementCellV1(
                cell_path=f"{year_row_path}/td[2]",
                column_index=1,
                colspan=1,
                rowspan=1,
                text=str(activity.period_end.year),
                unmapped_text=(
                    (f"{year_row_path}/td[2]/text()", str(activity.period_end.year)),
                ),
                fact_digests=(),
                nil_fact_digests=(),
                hidden=False,
                nested_table=False,
            ),
        ),
    )
    fact_row_path = f"{table_path}/tr[5]"
    fact_row = XbrlStatementRowV1(
        document_name=document_name,
        document_hash=document_hash,
        table_path=table_path,
        row_path=fact_row_path,
        row_index=4,
        cells=(
            XbrlStatementCellV1(
                cell_path=f"{fact_row_path}/td[1]",
                column_index=0,
                colspan=1,
                rowspan=1,
                text="Unmapped amount",
                unmapped_text=((f"{fact_row_path}/td[1]/text()", "Unmapped amount"),),
                fact_digests=(),
                nil_fact_digests=(),
                hidden=False,
                nested_table=False,
            ),
            XbrlStatementCellV1(
                cell_path=f"{fact_row_path}/td[2]",
                column_index=1,
                colspan=1,
                rowspan=1,
                text="7",
                unmapped_text=(),
                fact_digests=(fact_digest,),
                nil_fact_digests=(),
                hidden=False,
                nested_table=False,
            ),
        ),
    )
    unknown_occurrence = XbrlFactOccurrenceV1(
        fact_digest=fact_digest,
        concept=unknown_fact.concept,
        context_id=unknown_fact.context_id,
        document_name=document_name,
        document_hash=document_hash,
        element_path=f"{fact_row_path}/td[2]/fact",
        element_id=None,
        table_path=table_path,
        row_path=fact_row_path,
        table_index=3,
        row_index=4,
        row_text="Unmapped amount",
        hidden=False,
    )
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "facts": (*original.report.facts, unknown_fact),
                    "statement_structure": structure.model_copy(
                        update={
                            "occurrences": (*structure.occurrences, unknown_occurrence),
                            "surface_evidence": structure.surface_evidence.model_copy(
                                update={
                                    "rows": (
                                        *structure.surface_evidence.rows,
                                        *header_rows,
                                        year_row,
                                        fact_row,
                                    )
                                }
                            ),
                        }
                    ),
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED" in result.issue_codes
    assert any(
        diagnostic.table_path == table_path
        and any(item.fact_digest == fact_digest for item in diagnostic.occurrences)
        for diagnostic in result.candidate_diagnostics
    )


@pytest.mark.parametrize(
    "qualifier", ("Segment Note", "Notes", "Segments", "Schedules", "Details")
)
def test_selector_refuses_title_claim_qualified_as_segment_or_note(tmp_path, qualifier):
    original = continued_cash_original(tmp_path, split_at=2)
    original = _change_member_header(
        original,
        table_path="/html/body/table[3]",
        old_text="CONSOLIDATED STATEMENTS OF CASH FLOWS",
        new_text=qualifier + " - CONSOLIDATED STATEMENTS OF CASH FLOWS",
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_ROLE_QUALIFIER_CONFLICT" in result.issue_codes


@pytest.mark.parametrize("qualifier", ("Notes", "Segments", "Parent company"))
def test_primary_owner_refuses_qualifier_in_separate_member_header(tmp_path, qualifier):
    from fundamental_service.primary_statement_scope import (
        select_primary_statement_scope,
    )

    original = continued_cash_original(tmp_path, split_at=2)
    original = _change_member_header(
        original,
        table_path="/html/body/table[3]",
        old_text="Example Co",
        new_text="Example Co " + qualifier,
    )
    selected = select_primary_statement_scope(
        original, cash_relations=True, cash_policy="source-primary-cash-relations-v2"
    )
    assert selected.row("financing_cash_flow").category == "unsupported"
    proof = selected.cash_evidence[0]
    assert proof.status == "refused"
    assert "STATEMENT_CASH_MEMBER_ROLE_QUALIFIER_CONFLICT" in proof.issue_codes


@pytest.mark.parametrize(
    "qualifier",
    (
        "Note",
        "Notes",
        "Detail",
        "Details",
        "Schedule",
        "Schedules",
        "Segment",
        "Segments",
    ),
)
@pytest.mark.parametrize("split_at", (2, 5))
def test_primary_owner_cannot_fall_back_to_a_qualified_cash_role(
    tmp_path, qualifier, split_at
):
    from fundamental_service.primary_statement_scope import (
        select_primary_statement_scope,
    )
    from test_statement_cash import ROLE

    original = continued_cash_original(tmp_path, split_at=split_at)
    structure = original.report.statement_structure
    assert structure is not None
    roles = tuple(
        role.model_copy(
            update={
                "definitions": (qualifier + " - Consolidated Statements of Cash Flows",)
            }
        )
        if role.role_uri == ROLE
        else role
        for role in structure.roles
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(update={"roles": roles})
                }
            )
        }
    )
    selected = select_primary_statement_scope(
        original, cash_relations=True, cash_policy="source-primary-cash-relations-v2"
    )
    assert all(selected.row(row_id).category == "unsupported" for row_id in CASH_ROWS)
    assert selected.cash_evidence[0].status == "refused"


def test_selector_censuses_title_claim_with_missing_local_occurrence(tmp_path):
    original = continued_cash_original(tmp_path, split_at=2)
    fact = next(
        item
        for item in original.report.facts
        if item.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    fact_digest = sha256_digest(fact)
    table_path = "/html/body/table[4]"
    document_name = "issuer.htm"
    document_hash = original.source.parser_input_hash

    def row(row_index, cells):
        row_path = f"{table_path}/tr[{row_index + 1}]"
        return XbrlStatementRowV1(
            document_name=document_name,
            document_hash=document_hash,
            table_path=table_path,
            row_path=row_path,
            row_index=row_index,
            cells=tuple(
                XbrlStatementCellV1(
                    cell_path=f"{row_path}/td[{column + 1}]",
                    column_index=column,
                    colspan=1,
                    rowspan=1,
                    text=text,
                    unmapped_text=((f"{row_path}/td[{column + 1}]/text()", text),)
                    if text
                    else (),
                    fact_digests=digest,
                    nil_fact_digests=(),
                    hidden=False,
                    nested_table=False,
                )
                for column, (text, digest) in enumerate(cells)
            ),
        )

    table_rows = (
        row(0, (("Example Co", ()),)),
        row(1, (("CONSOLIDATED STATEMENTS OF CASH FLOWS", ()),)),
        row(2, (("(In dollars)", ()),)),
        row(3, ((str(fact.period_end.year), ()),)),
        row(
            4,
            (
                ("Operating cash flow", ()),
                (fact.value, (fact_digest,)),
            ),
        ),
    )
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "surface_evidence": structure.surface_evidence.model_copy(
                                update={
                                    "rows": (
                                        *structure.surface_evidence.rows,
                                        *table_rows,
                                    )
                                }
                            )
                        }
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    assert "STATEMENT_CASH_MEMBER_OCCURRENCE_CENSUS_UNRESOLVED" in result.issue_codes
    diagnostic = next(
        item for item in result.candidate_diagnostics if item.table_path == table_path
    )
    assert diagnostic.disposition == "conflict"
    assert not diagnostic.occurrences
    assert any(fact_digest in cell.cell.fact_digests for cell in diagnostic.witnesses)


@pytest.mark.parametrize("make_cycle", (False, True), ids=("deep", "cycle"))
def test_selector_returns_typed_refusal_for_deep_or_cyclic_graph(tmp_path, make_cycle):
    original = continued_cash_original(tmp_path, split_at=2)
    structure = original.report.statement_structure
    assert structure is not None
    namespace = next(
        fact.namespace_uri
        for fact in original.report.facts
        if fact.concept == "us-gaap:NetCashProvidedByUsedInOperatingActivities"
    )
    role_edge = next(
        edge
        for edge in structure.relationships
        if edge.from_concept == "us-gaap:StatementOfCashFlowsAbstract"
        and edge.arcrole == PRESENTATION
    )
    if make_cycle:
        extra_edges = (
            role_edge.model_copy(
                update={
                    "from_concept": role_edge.to_concept,
                    "to_concept": "us-gaap:StatementOfCashFlowsAbstract",
                    "from_namespace": namespace,
                    "to_namespace": namespace,
                    "order": Decimal(1),
                }
            ),
        )
    else:
        root_edge = role_edge.model_copy(
            update={
                "from_concept": "us-gaap:StatementOfCashFlowsAbstract",
                "to_concept": "example:DeepCashNode0",
                "from_namespace": namespace,
                "to_namespace": namespace,
                "order": Decimal(100),
            }
        )
        extra_edges = [root_edge]
        for index in range(1_100):
            extra_edges.append(
                role_edge.model_copy(
                    update={
                        "from_concept": f"example:DeepCashNode{index}",
                        "to_concept": f"example:DeepCashNode{index + 1}",
                        "from_namespace": namespace,
                        "to_namespace": namespace,
                        "order": Decimal(1),
                    }
                )
            )
        extra_edges = tuple(extra_edges)
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "relationships": (*structure.relationships, *extra_edges)
                        }
                    )
                }
            )
        }
    )

    result = _selection(original)

    assert isinstance(result, CashContinuationRefusal)
    expected = (
        "STATEMENT_CASH_NETWORK_CYCLE"
        if make_cycle
        else "STATEMENT_CASH_CONTINUATION_COVERAGE_UNRESOLVED"
    )
    assert expected in result.issue_codes
