"""Source and transport counterexamples from independent accounting review."""

import copy
import json
from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from test_statement_cash import (
    cash_original,
    NAMESPACE,
    ROLE,
    CHANGE,
    FX,
    INCLUSIVE,
    ACTIVITIES,
    cash_projection,
)
from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.statement_profiles import statement_executable_digest
from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_cash_contracts import StatementCashProvedV1
from fundamental_service.xbrl_statement_structure import (
    XbrlStatementRowV1,
    XbrlStatementCellV1,
)


def rebuild(original, *, structure=None, facts=None):
    return evaluate_original_issuer(
        original.report.model_copy(
            update={
                "statement_structure": structure or original.report.statement_structure,
                "facts": facts or original.report.facts,
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


def change_fact(original, concept, *, only_context=None, **changes):
    structure = original.report.statement_structure
    replacements = {
        sha256_digest(fact): fact.model_copy(update=changes)
        if fact.concept == concept
        and (only_context is None or fact.context_id == only_context)
        else fact
        for fact in original.report.facts
    }
    digests = {digest: sha256_digest(fact) for digest, fact in replacements.items()}
    return rebuild(
        original,
        facts=tuple(replacements.values()),
        structure=structure.model_copy(
            update={
                "occurrences": tuple(
                    item.model_copy(
                        update={
                            "fact_digest": digests[item.fact_digest],
                            "context_id": replacements[item.fact_digest].context_id,
                        }
                    )
                    for item in structure.occurrences
                ),
                "surface_evidence": structure.surface_evidence.model_copy(
                    update={
                        "rows": tuple(
                            row.model_copy(
                                update={
                                    "cells": tuple(
                                        cell.model_copy(
                                            update={
                                                "fact_digests": tuple(
                                                    digests[digest]
                                                    for digest in cell.fact_digests
                                                ),
                                            }
                                        )
                                        for cell in row.cells
                                    )
                                }
                            )
                            for row in structure.surface_evidence.rows
                        ),
                    }
                ),
            }
        ),
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"entity_identifier": "0000000002"},
        {"unit": "iso4217:EUR"},
        {"namespace_uri": "https://foreign.example/us-gaap/2024"},
        {"period_start": date(2025, 2, 1)},
        {"period_end": date(2025, 11, 30)},
        {"decimals": None},
        {"dimensions": (("us-gaap:StatementBusinessSegmentsAxis", "issuer:Segment"),)},
    ],
)
def test_invalid_cash_observations_cannot_supply_a_numeric_input(tmp_path, changes):
    changed = change_fact(cash_original(tmp_path), FX, **changes)
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category != "selected"
    if selected.cash_evidence and isinstance(
        selected.cash_evidence[0], StatementCashProvedV1
    ):
        checks = {item.check_id: item for item in selected.cash_evidence[0].relations}
        assert checks["cash_rollforward_with_fx"].status == "unresolved"
        assert checks["cash_categories_to_reported_change"].status == "unresolved"


@pytest.mark.parametrize("boundary", ["opening", "closing"])
def test_shifted_cash_instant_cannot_join_the_annual_boundary(tmp_path, boundary):
    original = cash_original(tmp_path)
    target = next(
        fact
        for fact in original.report.facts
        if fact.concept == INCLUSIVE
        and (fact.instant == original.report_period_end) == (boundary == "closing")
    )
    changed = change_fact(
        original,
        INCLUSIVE,
        only_context=target.context_id,
        instant=target.instant + timedelta(days=1),
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    missing = (
        "cash_flow_beginning_balance"
        if boundary == "opening"
        else "cash_flow_ending_balance"
    )
    retained = (
        "cash_flow_ending_balance"
        if boundary == "opening"
        else "cash_flow_beginning_balance"
    )
    assert selected.row(missing).category != "selected"
    assert selected.row(retained).category == "selected"


@pytest.mark.parametrize("mutation", ["issuer", "accession", "cutoff", "parser_input"])
def test_cash_selection_cannot_borrow_a_different_original_identity(tmp_path, mutation):
    original = cash_original(tmp_path)
    source = original.source
    changes = {
        "issuer": {"cik": "0000000002"},
        "accession": {"accession_number": "0000000001-26-000099"},
        "parser_input": {"parser_input_hash": "f" * 64},
    }
    changed = evaluate_original_issuer(
        original.report,
        source=source.model_copy(update=changes.get(mutation, {})),
        decision_at=source.available_at - timedelta(seconds=1)
        if mutation == "cutoff"
        else original.decision_at,
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("net_change_in_cash").category != "selected"


@pytest.mark.parametrize("hidden", [False, True])
def test_fx_outside_the_visible_primary_table_cannot_replace_primary_disclosure(
    tmp_path, hidden
):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    occurrences = tuple(
        item.model_copy(
            update={"hidden": True}
            if hidden
            else {"table_path": "/html/body/other-table"}
        )
        if item.concept == FX
        else item
        for item in structure.occurrences
    )
    changed = rebuild(
        original, structure=structure.model_copy(update={"occurrences": occurrences})
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category != "selected"


@pytest.mark.parametrize("duplicate", [True, False])
def test_duplicate_or_absent_calculation_children_leave_relation_unresolved(
    tmp_path, duplicate
):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    child = next(
        e
        for e in structure.relationships
        if e.from_concept == CHANGE
        and e.to_concept == ACTIVITIES[0]
        and e.weight is not None
    )
    edges = (
        (*structure.relationships, child)
        if duplicate
        else tuple(e for e in structure.relationships if e != child)
    )
    changed = rebuild(
        original, structure=structure.model_copy(update={"relationships": edges})
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    assert all(row.category == "selected" for row in proof.rows)
    assert (
        next(
            item
            for item in proof.relations
            if item.check_id == "cash_categories_to_reported_change"
        ).status
        == "unresolved"
    )


def test_a_real_cash_imbalance_is_reported_as_failed_and_abstains(tmp_path):
    original = change_fact(cash_original(tmp_path), CHANGE, value="25")
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    result = project_annual_statements(
        cash_projection(original, proof),
        executable_digest=statement_executable_digest(),
    )
    checks = {
        check.check_id: check
        for check in result.reconciliations
        if check.statement == "cash_flow"
    }
    assert checks["cash_categories_to_reported_change"].status == "failed"
    assert checks["reported_cash_change"].status == "failed"
    assert checks["cash_categories_to_reported_change"].tolerance == 0
    assert result.quality_status == "abstain"


def test_context_renaming_and_table_reordering_preserve_cash_meaning(tmp_path):
    original = cash_original(tmp_path)
    baseline = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    changed = change_fact(
        original, FX, context_id="a-new-context-with-identical-meaning"
    )
    structure = changed.report.statement_structure
    old_table = "/html/body/table[2]"
    new_table = "/html/body/table[75]"
    occurrences = tuple(
        item.model_copy(
            update={
                "table_path": item.table_path.replace(old_table, new_table)
                if item.table_path
                else None,
                "row_path": item.row_path.replace(old_table, new_table)
                if item.row_path
                else None,
                "element_path": item.element_path.replace(old_table, new_table),
                "table_index": 74 if item.table_path == old_table else item.table_index,
            }
        )
        for item in structure.occurrences
    )
    rows = tuple(
        row.model_copy(
            update={
                "table_path": row.table_path.replace(old_table, new_table),
                "row_path": row.row_path.replace(old_table, new_table),
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "cell_path": cell.cell_path.replace(old_table, new_table)
                        }
                    )
                    for cell in row.cells
                ),
            }
        )
        for row in reversed(structure.surface_evidence.rows)
    )
    changed = rebuild(
        changed,
        structure=structure.model_copy(
            update={
                "occurrences": occurrences,
                "surface_evidence": structure.surface_evidence.model_copy(
                    update={"rows": rows}
                ),
            }
        ),
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert [(row.row_id, row.category) for row in proof.rows] == [
        (row.row_id, row.category) for row in baseline.rows
    ]
    assert [(relation.check_id, relation.status) for relation in proof.relations] == [
        (relation.check_id, relation.status) for relation in baseline.relations
    ]
    assert {
        (item.concept, item.value, str(item.scope)) for item in proof.observations
    } == {(item.concept, item.value, str(item.scope)) for item in baseline.observations}


def test_conflicting_reported_fx_candidates_remain_visible_without_first_success(
    tmp_path,
):
    original = append_amount(cash_original(tmp_path), concept=FX, value="5")
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    row = next(
        row for row in proof.rows if row.row_id == "effect_of_exchange_rates_on_cash"
    )
    assert row.category == "semantic_conflict"
    assert {item.value for item in proof.observations if item.concept == FX} == {4, 5}
    assert not row.selected_observation_digests
    assert (
        next(
            item
            for item in proof.relations
            if item.check_id == "cash_rollforward_with_fx"
        ).status
        == "unresolved"
    )


def test_cash_only_stock_cannot_be_equated_with_restricted_cash_flows(tmp_path):
    original = rename_concept(
        cash_original(tmp_path),
        INCLUSIVE,
        "us-gaap:CashAndCashEquivalentsAtCarryingValue",
    )
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    assert all(row.category == "selected" for row in proof.rows)
    assert (
        next(
            item for item in proof.relations if item.check_id == "reported_cash_change"
        ).status
        == "unresolved"
    )
    assert (
        next(
            item
            for item in proof.relations
            if item.check_id == "cash_rollforward_with_fx"
        ).status
        == "unresolved"
    )


@pytest.mark.parametrize(
    "caption,expected",
    [
        ("Year Ended December 31,", "selected"),
        ("Years ended", "selected"),
        ("For Years Ended December 31,", "selected"),
        ("For the Years Ended December 31,", "selected"),
        ("The Year Ended December 31", "selected"),
        ("For Years Ended December 30,", "unsupported"),
        ("For Years Ended December 31, adjustment 25", "unsupported"),
        ("Other cash adjustment 2024", "unsupported"),
    ],
)
def test_annual_header_grammar_requires_an_exact_source_period(
    tmp_path, caption, expected
):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    template = surface.rows[-1]
    header = template.model_copy(
        update={
            "row_index": 0,
            "row_path": template.table_path + "/header",
            "cells": (
                template.cells[0].model_copy(
                    update={
                        "cell_path": template.table_path + "/header/td",
                        "colspan": 2,
                        "text": caption,
                        "unmapped_text": (
                            (template.table_path + "/header/text()", caption),
                        ),
                        "fact_digests": (),
                    }
                ),
            ),
        }
    )
    changed = rebuild(
        original,
        structure=structure.model_copy(
            update={
                "occurrences": tuple(
                    item.model_copy(update={"row_index": item.row_index + 1})
                    if item.table_path == template.table_path
                    else item
                    for item in structure.occurrences
                ),
                "surface_evidence": surface.model_copy(
                    update={
                        "rows": (
                            header,
                            *(
                                row.model_copy(update={"row_index": row.row_index + 1})
                                if row.table_path == template.table_path
                                else row
                                for row in surface.rows
                            ),
                        )
                    }
                ),
            }
        ),
    )
    decision = select_primary_statement_scope(changed, cash_relations=True)
    assert decision.row("net_change_in_cash").category == expected


def append_amount(
    original,
    *,
    concept,
    value="4",
    unit="iso4217:USD",
    namespace=NAMESPACE,
    label="Effect of exchange rates on cash",
    table=None,
    instant=None,
    role=ROLE,
    untagged=False,
    decimals="INF",
):
    s = original.report.statement_structure
    assert s is not None and s.surface_evidence is not None
    template = next(f for f in original.report.facts if f.concept == ACTIVITIES[0])
    table = table or "/html/body/table[2]"
    index = (
        max(
            [r.row_index for r in s.surface_evidence.rows if r.table_path == table]
            or [-1]
        )
        + 1
    )
    row_path = f"{table}/tr[{index + 1}]"
    fact = template.model_copy(
        update={
            "concept": concept,
            "namespace_uri": namespace,
            "value": value,
            "unit": unit,
            "context_id": f"probe-{concept}-{index}",
            "decimals": decimals,
            **(
                {"period_start": None, "period_end": None, "instant": instant}
                if instant is not None
                else {}
            ),
        }
    )
    digest = sha256_digest(fact)
    base_occ = next(x for x in s.occurrences if x.concept == ACTIVITIES[0])
    occurrence = base_occ.model_copy(
        update={
            "fact_digest": digest,
            "concept": concept,
            "context_id": fact.context_id,
            "table_path": table,
            "row_path": row_path,
            "row_index": index,
            "element_path": row_path + "/td[2]/fact",
            "row_text": label,
        }
    )
    cells = (
        XbrlStatementCellV1(
            cell_path=row_path + "/td[1]",
            column_index=0,
            colspan=1,
            rowspan=1,
            text=label,
            unmapped_text=((row_path + "/td[1]/text()", label),),
            fact_digests=(),
            nil_fact_digests=(),
            hidden=False,
            nested_table=False,
        ),
        XbrlStatementCellV1(
            cell_path=row_path + "/td[2]",
            column_index=1,
            colspan=1,
            rowspan=1,
            text=value,
            unmapped_text=((row_path + "/td[2]/text()", value),) if untagged else (),
            fact_digests=() if untagged else (digest,),
            nil_fact_digests=(),
            hidden=False,
            nested_table=False,
        ),
    )
    row = XbrlStatementRowV1(
        document_name=base_occ.document_name,
        document_hash=base_occ.document_hash,
        table_path=table,
        row_path=row_path,
        row_index=index,
        cells=cells,
    )
    base_edge = next(e for e in s.relationships if e.role_uri == ROLE)
    edge = base_edge.model_copy(
        update={
            "role_uri": role,
            "to_concept": concept,
            "to_namespace": namespace,
            "preferred_label": None,
        }
    )
    s = s.model_copy(
        update={
            "occurrences": s.occurrences if untagged else (*s.occurrences, occurrence),
            "relationships": (*s.relationships, edge),
            "surface_evidence": s.surface_evidence.model_copy(
                update={"rows": (*s.surface_evidence.rows, row)}
            ),
        }
    )
    return rebuild(
        original,
        structure=s,
        facts=original.report.facts if untagged else (*original.report.facts, fact),
    )


def make_note(original):
    ending = next(
        f
        for f in original.report.facts
        if f.concept == INCLUSIVE and f.instant == original.report_period_end
    )
    table = "/html/body/table[3]"
    role = "https://example.org/role/CashComposition"
    parts = [
        ("us-gaap:CashAndCashEquivalentsAtCarryingValue", "100"),
        ("us-gaap:RestrictedCashCurrent", "10"),
        ("us-gaap:RestrictedCashNoncurrent", "14"),
    ]
    for concept, value in [*parts, (INCLUSIVE, "124")]:
        original = append_amount(
            original,
            concept=concept,
            value=value,
            table=table,
            instant=ending.instant,
            role=role,
            label="Total as presented in consolidated statements of cash flows"
            if concept == INCLUSIVE
            else concept,
        )
    s = original.report.statement_structure
    base = next(
        e for e in s.relationships if e.role_uri == ROLE and e.weight is not None
    )
    calc = [
        base.model_copy(
            update={
                "role_uri": role,
                "from_concept": INCLUSIVE,
                "to_concept": concept,
                "preferred_label": None,
            }
        )
        for concept, _ in parts
    ]
    return rebuild(
        original,
        structure=s.model_copy(update={"relationships": (*s.relationships, *calc)}),
    )


def rename_concept(original, old, new):
    s = original.report.statement_structure
    replacements = {
        sha256_digest(f): f.model_copy(update={"concept": new})
        if f.concept == old
        else f
        for f in original.report.facts
    }
    digests = {digest: sha256_digest(f) for digest, f in replacements.items()}
    return rebuild(
        original,
        facts=tuple(replacements.values()),
        structure=s.model_copy(
            update={
                "occurrences": tuple(
                    x.model_copy(
                        update={
                            "fact_digest": digests[x.fact_digest],
                            "concept": new if x.concept == old else x.concept,
                        }
                    )
                    for x in s.occurrences
                ),
                "relationships": tuple(
                    e.model_copy(
                        update={
                            "from_concept": new
                            if e.from_concept == old
                            else e.from_concept,
                            "to_concept": new if e.to_concept == old else e.to_concept,
                        }
                    )
                    for e in s.relationships
                ),
                "surface_evidence": s.surface_evidence.model_copy(
                    update={
                        "rows": tuple(
                            r.model_copy(
                                update={
                                    "cells": tuple(
                                        c.model_copy(
                                            update={
                                                "fact_digests": tuple(
                                                    digests[d] for d in c.fact_digests
                                                )
                                            }
                                        )
                                        for c in r.cells
                                    )
                                }
                            )
                            for r in s.surface_evidence.rows
                        )
                    }
                ),
            }
        ),
    )


@pytest.mark.parametrize(
    "concept,namespace,decimals",
    [
        ("issuer:EffectOfExchangeRatesOnCash", "https://example.org/taxonomy", "INF"),
        (FX, NAMESPACE, None),
    ],
)
def test_a_disclosed_unusable_fx_amount_is_not_nondisclosure(
    tmp_path, concept, namespace, decimals
):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    changed = append_amount(
        original, concept=concept, namespace=namespace, decimals=decimals
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category in {
        "unsupported",
        "invalid",
    }
    proof = selected.cash_evidence[0]
    checks = {item.check_id: item for item in proof.relations}
    assert checks["cash_categories_to_reported_change"].status == "unresolved"
    assert checks["reported_cash_change"].status == "unresolved"


@pytest.mark.parametrize("reported_fx", [False, True])
@pytest.mark.parametrize("position", ["before_activities", "after_closing"])
@pytest.mark.parametrize(
    "caption",
    [
        "Foreign currency translation",
        "Exchange-rate impact on cash",
        "Other changes in cash and restricted cash",
    ],
)
def test_unknown_primary_amount_cannot_prove_fx_absence_or_hide_a_conflict(
    tmp_path, reported_fx, caption, position
):
    original = append_amount(
        cash_original(tmp_path, reported_fx=reported_fx),
        concept="issuer:UnclassifiedCashAmount",
        namespace="https://example.org/taxonomy",
        label=caption,
        value="0",
    )
    if position == "before_activities":
        structure = original.report.statement_structure
        extra = structure.surface_evidence.rows[-1]
        rows = tuple(
            row.model_copy(update={"row_index": -1})
            if row.row_path == extra.row_path
            else row
            for row in structure.surface_evidence.rows
        )
        occurrences = tuple(
            item.model_copy(update={"row_index": -1})
            if item.row_path == extra.row_path
            else item
            for item in structure.occurrences
        )
        original = rebuild(
            original,
            structure=structure.model_copy(
                update={
                    "occurrences": occurrences,
                    "surface_evidence": structure.surface_evidence.model_copy(
                        update={"rows": rows}
                    ),
                }
            ),
        )
    selected = select_primary_statement_scope(original, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category not in {
        "selected",
        "missing",
    }
    proof = selected.cash_evidence[0]
    assert all(item.status == "unresolved" for item in proof.relations[:3])


def test_valid_fx_cannot_suppress_an_invalid_same_column_contender(tmp_path):
    original = append_amount(
        cash_original(tmp_path), concept=FX, value="999", decimals=None
    )
    selected = select_primary_statement_scope(original, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category != "selected"
    assert (
        next(
            row
            for row in selected.cash_evidence[0].rows
            if row.row_id == "effect_of_exchange_rates_on_cash"
        ).category
        == "invalid"
    )
    assert selected.row("effect_of_exchange_rates_on_cash").rejected_observations
    assert all(
        item.status == "unresolved" for item in selected.cash_evidence[0].relations[:3]
    )


def test_untagged_dash_in_an_unknown_cash_row_is_not_reported_fx_absence(tmp_path):
    original = append_amount(
        cash_original(tmp_path, inclusive=False, reported_fx=False),
        concept="issuer:UnrecognizedCashMovement",
        value="—",
        label="Foreign currency translation",
        untagged=True,
    )
    selected = select_primary_statement_scope(original, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category == "unsupported"


def test_an_explicit_continuing_change_cannot_sum_all_operations_without_a_bridge(
    tmp_path,
):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    changed = rename_concept(original, CHANGE, CHANGE + "ContinuingOperations")
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    assert all(
        row.category == "selected"
        for row in proof.rows
        if row.row_id != "effect_of_exchange_rates_on_cash"
    )
    checks = {item.check_id: item for item in proof.relations}
    assert checks["cash_categories_to_reported_change"].status == "unresolved"
    assert checks["reported_cash_change"].status == "unresolved"


def test_boundary_contexts_cannot_override_contradictory_visible_period_roles(tmp_path):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    balances = [fact for fact in original.report.facts if fact.concept == INCLUSIVE]
    opening, closing = sorted(balances, key=lambda fact: fact.instant)
    opening_digest, closing_digest = sha256_digest(opening), sha256_digest(closing)
    swapped = {opening_digest: closing_digest, closing_digest: opening_digest}
    occurrences = {item.fact_digest: item for item in structure.occurrences}
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "fact_digests": tuple(
                                swapped.get(digest, digest)
                                for digest in cell.fact_digests
                            )
                        }
                    )
                    for cell in row.cells
                )
            }
        )
        for row in surface.rows
    )
    changed = rebuild(
        original,
        structure=structure.model_copy(
            update={
                "occurrences": tuple(
                    item.model_copy(
                        update={
                            key: getattr(occurrences[swapped[item.fact_digest]], key)
                            for key in (
                                "row_path",
                                "row_index",
                                "element_path",
                                "row_text",
                            )
                        }
                    )
                    if item.fact_digest in swapped
                    else item
                    for item in structure.occurrences
                ),
                "surface_evidence": surface.model_copy(update={"rows": rows}),
            }
        ),
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    for row in proof.rows:
        if row.row_id in {"cash_flow_beginning_balance", "cash_flow_ending_balance"}:
            assert row.category != "selected"
    checks = {item.check_id: item for item in proof.relations}
    assert checks["reported_cash_change"].status == "unresolved"
    assert checks["cash_rollforward_with_fx"].status == "unresolved"


def test_a_nil_fx_caption_does_not_authorize_an_activities_only_equation(tmp_path):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    row = surface.rows[-1].model_copy(
        update={
            "row_path": "/html/body/table[2]/tr[80]",
            "row_index": 79,
            "cells": tuple(
                cell.model_copy(
                    update={
                        "cell_path": f"/html/body/table[2]/tr[80]/td[{index + 1}]",
                        "text": "Effect of exchange rates on cash"
                        if index == 0
                        else "—",
                        "unmapped_text": (),
                        "fact_digests": (),
                        "nil_fact_digests": () if index == 0 else ("a" * 64,),
                    }
                )
                for index, cell in enumerate(surface.rows[-1].cells)
            ),
        }
    )
    changed = rebuild(
        original,
        structure=structure.model_copy(
            update={
                "surface_evidence": surface.model_copy(
                    update={
                        "rows": (*surface.rows, row),
                        "nil_fact_digests": ("a" * 64,),
                    }
                )
            }
        ),
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category != "missing"
    proof = selected.cash_evidence[0]
    assert (
        next(
            item.status
            for item in proof.relations
            if item.check_id == "cash_categories_to_reported_change"
        )
        == "unresolved"
    )


@pytest.mark.parametrize("foreign_unit", [False, True])
def test_a_note_monetary_row_cannot_hide_as_a_year_or_another_currency(
    tmp_path, foreign_unit
):
    original = make_note(cash_original(tmp_path))
    baseline = select_primary_statement_scope(
        original, cash_relations=True
    ).cash_evidence[0]
    assert (
        next(
            item.status
            for item in baseline.relations
            if item.check_id == "closing_cash_composition"
        )
        == "supported"
    )
    changed = append_amount(
        original,
        concept="issuer:OtherCashAdjustment",
        namespace="https://example.org/taxonomy",
        value=str(original.report_period_end.year),
        table="/html/body/table[3]",
        label="Other cash adjustment",
        untagged=not foreign_unit,
        unit="iso4217:EUR" if foreign_unit else "iso4217:USD",
        instant=original.report_period_end,
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert (
        next(
            item.status
            for item in proof.relations
            if item.check_id == "closing_cash_composition"
        )
        == "unresolved"
    )


def test_same_value_candidates_with_different_scopes_cannot_decode_as_a_selected_row(
    tmp_path,
):
    proof = select_primary_statement_scope(
        cash_original(tmp_path), cash_relations=True
    ).cash_evidence[0]
    payload = proof.model_dump(mode="json")
    row = next(
        item
        for item in payload["rows"]
        if item["row_id"] == "cash_flow_beginning_balance"
    )
    other = copy.deepcopy(
        next(
            item
            for item in payload["observations"]
            if item["observation_digest"] == row["selected_observation_digests"][0]
        )
    )
    other["observation_digest"] = "e" * 64
    other["scope"]["disposal_group"] = "excluding"
    payload["observations"].append(other)
    row["selected_observation_digests"].append("e" * 64)
    with pytest.raises(ValidationError, match="STATEMENT_CASH_ROW_CONFLICT"):
        StatementCashProvedV1.model_validate_json(json.dumps(payload))


def test_duration_activities_cannot_decode_as_balance_composition_components(tmp_path):
    proof = select_primary_statement_scope(
        cash_original(tmp_path), cash_relations=True
    ).cash_evidence[0]
    payload = proof.model_dump(mode="json")
    selected = {row.row_id: row.selected_observation_digests[0] for row in proof.rows}
    payload["relations"][3] = {
        "status": "supported",
        "check_id": "opening_cash_composition",
        "operands": {
            "kind": "opening_cash_composition",
            "cash_and_equivalents": selected["operating_cash_flow"],
            "restricted_current": selected["investing_cash_flow"],
            "restricted_noncurrent": selected["financing_cash_flow"],
            "reported_total": selected["cash_flow_beginning_balance"],
        },
        "presentation_edge_digests": ["1" * 64],
        "calculation_edge_digests": ["2" * 64],
        "covered_row_digests": ["3" * 64],
    }
    with pytest.raises(
        ValidationError, match="STATEMENT_CASH_COMPONENT_SCOPE_MISMATCH"
    ):
        StatementCashProvedV1.model_validate_json(json.dumps(payload))


def exclusion_source(
    base,
    kind="activity",
    *,
    signed_path=True,
    presentation_path=True,
    direct_change=False,
):
    original = append_amount(
        base,
        concept="issuer:ExplicitActivityDetail",
        namespace="https://example.org/taxonomy",
        value="0",
        label="Unfamiliar detail",
    )
    s = original.report.statement_structure
    surface = s.surface_evidence
    extra = surface.rows[-1]
    detail_index = -1 if kind == "activity" else extra.row_index + 1
    heading_index = -2 if kind == "activity" else extra.row_index
    header_text = (
        "Operating activities"
        if kind == "activity"
        else "Supplemental cash flow information"
    )
    header = extra.model_copy(
        update={
            "row_path": extra.row_path + "-heading",
            "row_index": heading_index,
            "cells": tuple(
                c.model_copy(
                    update={
                        "cell_path": c.cell_path + "-heading",
                        "text": header_text if i == 0 else "",
                        "fact_digests": (),
                        "nil_fact_digests": (),
                        "unmapped_text": (
                            (c.cell_path + "-heading/text()", header_text),
                        )
                        if i == 0
                        else (),
                    }
                )
                for i, c in enumerate(extra.cells)
            ),
        }
    )
    rows = tuple(
        r.model_copy(update={"row_index": detail_index})
        if r.row_path == extra.row_path
        else r
        for r in surface.rows
    )
    occurrences = tuple(
        o.model_copy(update={"row_index": detail_index})
        if o.row_path == extra.row_path
        else o
        for o in s.occurrences
    )
    edge = next(e for e in s.relationships if e.role_uri == ROLE and e.weight is None)
    p = edge.model_copy(
        update={
            "from_concept": ACTIVITIES[0] + "Abstract"
            if kind == "activity"
            else "us-gaap:SupplementalCashFlowInformationAbstract",
            "to_concept": "issuer:ExplicitActivityDetail",
            "to_namespace": "https://example.org/taxonomy",
            "preferred_label": None,
        }
    )
    c = next(
        e for e in s.relationships if e.role_uri == ROLE and e.weight is not None
    ).model_copy(
        update={
            "from_concept": ACTIVITIES[0],
            "to_concept": "issuer:ExplicitActivityDetail",
            "to_namespace": "https://example.org/taxonomy",
        }
    )
    root_edge = edge.model_copy(
        update={"to_concept": p.from_concept, "preferred_label": None}
    )
    edges = (
        *s.relationships,
        root_edge,
        *([p] if presentation_path else []),
        *([c] if kind == "activity" and signed_path else []),
        *([c.model_copy(update={"from_concept": CHANGE})] if direct_change else []),
    )
    return rebuild(
        original,
        structure=s.model_copy(
            update={
                "relationships": edges,
                "occurrences": occurrences,
                "surface_evidence": surface.model_copy(
                    update={"rows": (*rows, header)}
                ),
            }
        ),
    )


@pytest.mark.parametrize("kind", ["activity", "supplemental"])
@pytest.mark.parametrize(
    "changes",
    [
        None,
        {"unit": "iso4217:EUR"},
        {"entity_identifier": "9999999999"},
        {"entity_scheme": "https://foreign.example"},
        {"dimensions": (("issuer:SegmentAxis", "issuer:ForeignMember"),)},
        {"consolidation_scope": "unknown"},
        {"decimals": None},
        {"value": "NaN"},
    ],
)
def test_source_section_exclusion_requires_full_monetary_eligibility(
    tmp_path, kind, changes
):
    original = exclusion_source(
        cash_original(tmp_path, inclusive=False, reported_fx=False), kind
    )
    if changes:
        original = change_fact(original, "issuer:ExplicitActivityDetail", **changes)
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    fx = next(
        row for row in proof.rows if row.row_id == "effect_of_exchange_rates_on_cash"
    )
    checks = {check.check_id: check for check in proof.relations}
    if changes is None:
        assert fx.category == "missing"
        assert checks["cash_categories_to_reported_change"].status == "supported"
    else:
        assert fx.category == "unsupported"
        assert checks["cash_categories_to_reported_change"].status == "unresolved"


@pytest.mark.parametrize(
    "options",
    [
        {"signed_path": False},
        {"presentation_path": False},
        {"direct_change": True},
    ],
)
def test_unknown_detail_requires_both_source_paths_and_cannot_hide_a_change_child(
    tmp_path, options
):
    original = exclusion_source(
        cash_original(tmp_path, inclusive=False, reported_fx=False), **options
    )
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    assert (
        next(
            row
            for row in proof.rows
            if row.row_id == "effect_of_exchange_rates_on_cash"
        ).category
        == "unsupported"
    )


def test_cash_only_fx_keeps_unknown_restricted_scope_under_source_bound_substitution(
    tmp_path,
):
    original = rename_concept(
        cash_original(tmp_path),
        FX,
        "us-gaap:EffectOfExchangeRateOnCashAndCashEquivalents",
    )
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    fx = next(
        item
        for item in proof.observations
        if item.concept == "us-gaap:EffectOfExchangeRateOnCashAndCashEquivalents"
    )
    assert fx.scope.restricted_cash == "not_specified"
    assert all(check.status == "supported" for check in proof.relations[:3])
    structure = original.report.statement_structure
    original = rebuild(
        original,
        structure=structure.model_copy(
            update={
                "relationships": tuple(
                    edge
                    for edge in structure.relationships
                    if not (
                        edge.from_concept == CHANGE
                        and edge.to_concept == fx.concept
                        and edge.weight is not None
                    )
                )
            }
        ),
    )
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    assert all(check.status == "unresolved" for check in proof.relations[:3])


@pytest.mark.parametrize("comparative_disclosed", [True, False])
def test_cash_note_header_uses_all_component_instants_in_its_table(
    tmp_path, comparative_disclosed
):
    original = make_note(cash_original(tmp_path))
    table = "/html/body/table[3]"
    previous = original.report_period_end.replace(
        year=original.report_period_end.year - 1
    )
    if comparative_disclosed:
        original = append_amount(
            original,
            concept="us-gaap:RestrictedCashCurrent",
            value="8",
            table=table,
            instant=previous,
            role="https://example.org/role/CashComposition",
            label="Restricted cash in the comparative period",
        )
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    if comparative_disclosed:
        comparative = surface.rows[-1]
        label, amount = comparative.cells
        surface = surface.model_copy(
            update={
                "rows": (
                    *surface.rows[:-1],
                    comparative.model_copy(
                        update={
                            "cells": (
                                label,
                                amount.model_copy(
                                    update={
                                        "cell_path": comparative.row_path + "/empty",
                                        "text": "",
                                        "unmapped_text": (),
                                        "fact_digests": (),
                                        "nil_fact_digests": (),
                                    }
                                ),
                                amount.model_copy(update={"column_index": 2}),
                            )
                        }
                    ),
                )
            }
        )
    first = next(row for row in surface.rows if row.table_path == table)
    path = table + "/period-heading"
    cells = tuple(
        first.cells[1].model_copy(
            update={
                "cell_path": path + f"/td[{index}]",
                "column_index": index,
                "text": text,
                "unmapped_text": ((path + f"/td[{index}]/text()", text),)
                if text
                else (),
                "fact_digests": (),
                "nil_fact_digests": (),
            }
        )
        for index, text in enumerate(
            ("", str(original.report_period_end.year), str(previous.year))
        )
    )
    header = first.model_copy(update={"row_path": path, "row_index": 0, "cells": cells})
    changed = rebuild(
        original,
        structure=structure.model_copy(
            update={
                "occurrences": tuple(
                    item.model_copy(update={"row_index": item.row_index + 1})
                    if item.table_path == table and item.row_index is not None
                    else item
                    for item in structure.occurrences
                ),
                "surface_evidence": surface.model_copy(
                    update={
                        "rows": (
                            header,
                            *(
                                row.model_copy(update={"row_index": row.row_index + 1})
                                if row.table_path == table
                                else row
                                for row in surface.rows
                            ),
                        )
                    }
                ),
            }
        ),
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    relation = next(
        item for item in proof.relations if item.check_id == "closing_cash_composition"
    )
    assert relation.status == ("supported" if comparative_disclosed else "unresolved")
