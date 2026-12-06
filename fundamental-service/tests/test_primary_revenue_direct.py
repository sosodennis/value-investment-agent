"""A complete primary revenue total does not require a gross-profit subtotal."""

from decimal import Decimal

import pytest

from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.registered_statement_rows import (
    select_primary_statement_observations,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_profiles import (
    annual_statement_profile,
    statement_executable_digest,
)
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementConceptV1,
    XbrlStatementRowV1,
    XbrlStatementSurfaceV1,
)
from test_primary_statement_scope import (
    CALCULATION,
    PRESENTATION,
    REVENUE,
    structured_original,
)
from test_automatic_mapping import case, evaluate


def product_detail(original, mutation=None):
    structure = original.report.statement_structure
    fact = next(f for f in original.report.facts if f.concept == REVENUE)
    axis, domain, member = (
        "srt:ProductOrServiceAxis",
        "srt:ProductsAndServicesDomain",
        "us-gaap:ProductMember",
    )
    namespace, srt = (
        fact.namespace_uri,
        fact.namespace_uri.replace("/us-gaap/", "/srt/"),
    )
    dimension_namespaces = ((axis, srt, namespace),)
    if mutation == "foreign_axis":
        dimension_namespaces = ((axis, "https://foreign.example/axis", namespace),)
    elif mutation == "foreign_member":
        dimension_namespaces = ((axis, srt, "https://foreign.example/member"),)
    elif mutation == "missing_namespaces":
        dimension_namespaces = ()
    detail = fact.model_copy(
        update={
            "value": "50",
            "context_id": fact.context_id + "-product",
            "dimensions": ((axis, member),),
            "dimension_namespace_uris": dimension_namespaces,
        }
    )
    template = next(o for o in structure.occurrences if o.concept == REVENUE)
    occurrence = template.model_copy(
        update={
            "fact_digest": sha256_digest(detail),
            "context_id": detail.context_id,
            "row_index": -1,
            "row_path": "/income/detail",
            "element_path": "/income/detail/td/fact",
        }
    )
    row = structure.surface_evidence.rows[0].model_copy(
        update={
            "row_path": occurrence.row_path,
            "row_index": -1,
            "cells": (
                structure.surface_evidence.rows[0]
                .cells[0]
                .model_copy(
                    update={
                        "cell_path": "/income/detail/td",
                        "text": "50",
                        "fact_digests": (sha256_digest(detail),),
                    }
                ),
            ),
        }
    )
    template_edge = structure.relationships[0]
    paths = (
        ("us-gaap:IncomeStatementAbstract", namespace, axis, srt, PRESENTATION),
        (axis, srt, domain, srt, PRESENTATION),
        (domain, srt, member, namespace, PRESENTATION),
        (axis, srt, domain, srt, "http://xbrl.org/int/dim/arcrole/dimension-domain"),
        (
            domain,
            srt,
            member,
            namespace,
            "http://xbrl.org/int/dim/arcrole/domain-member",
        ),
    )
    edges = tuple(
        template_edge.model_copy(
            update={
                "from_concept": parent,
                "from_namespace": parent_namespace,
                "to_concept": child,
                "to_namespace": child_namespace,
                "arcrole": arcrole,
            }
        )
        for parent, parent_namespace, child, child_namespace, arcrole in paths
    )
    concept_template = structure.concepts[0]
    concepts = tuple(
        concept_template.model_copy(
            update={
                "concept": name,
                "namespace": uri,
                "local_name": name.split(":")[1],
                "is_monetary": False,
                "is_abstract": True,
            }
        )
        for name, uri in ((axis, srt), (domain, srt), (member, namespace))
    )
    return evaluate_original_issuer(
        original.report.model_copy(
            update={
                "facts": (*original.report.facts, detail),
                "statement_structure": structure.model_copy(
                    update={
                        "occurrences": (*structure.occurrences, occurrence),
                        "relationships": (*structure.relationships, *edges),
                        "concepts": (*structure.concepts, *concepts),
                        "surface_evidence": structure.surface_evidence.model_copy(
                            update={
                                "rows": (row, *structure.surface_evidence.rows),
                            }
                        ),
                    }
                ),
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


@pytest.mark.parametrize(
    "mutation", (None, "foreign_axis", "foreign_member", "missing_namespaces")
)
def test_primary_detail_binds_actual_expanded_context_dimensions(tmp_path, mutation):
    original = product_detail(direct_original(tmp_path), mutation)
    result = select_primary_statement_scope(original).row("revenue")
    assert (result.category == "selected") is (mutation is None), result.reason_codes


COSTS = "us-gaap:CostsAndExpenses"
OPERATING = "us-gaap:OperatingIncomeLoss"
GROSS = "us-gaap:GrossProfit"


def direct_original(tmp_path, *, mutation=None, context_suffix="", table_index=0):
    original = structured_original(
        tmp_path, context_suffix=context_suffix, table_index=table_index
    )
    structure = original.report.statement_structure
    template = next(f for f in original.report.facts if f.concept == REVENUE)
    namespace = template.namespace_uri
    cost = (
        "us-gaap:CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"
        if mutation == "qualified_cost"
        else "us-gaap:CostOfRevenue"
    )
    amounts = {
        REVENUE: "140",
        cost: "20",
        "us-gaap:OperatingExpenses": "20",
        COSTS: "40",
        OPERATING: "100",
        "us-gaap:NetIncomeLoss": "80",
    }
    extra = "example:OtherOperatingRevenue"
    contender = mutation in {
        "other_positive",
        "other_zero",
        "unlinked_credit",
        "unlinked_debit",
        "untagged_contender",
        "dash_contender",
        "nil_contender",
        "invalid_contender",
    }
    if contender:
        amounts = {
            key: value
            for concept, value in amounts.items()
            for key, value in (
                ((extra, "0" if mutation == "other_zero" else "5"), (concept, value))
                if concept == OPERATING
                else ((concept, value),)
            )
        }
    facts = {
        concept: template.model_copy(
            update={
                "concept": concept,
                "value": value,
                "namespace_uri": "https://example.org/taxonomy"
                if concept.startswith("example:")
                else namespace,
            }
        )
        for concept, value in amounts.items()
    }
    changes = {
        "unit": {"unit": "iso4217:EUR"},
        "issuer": {"entity_identifier": "9999999999"},
        "namespace": {"namespace_uri": "https://example.org/foreign"},
        "precision": {"decimals": None},
        "period": {"period_start": template.period_start.replace(month=2)},
        "segment": {
            "dimensions": (("example:SegmentAxis", "example:SegmentMember"),),
            "consolidation_scope": "segment",
        },
        "nil": {"value": ""},
        "imbalance": {"value": "50"},
        "rounding": {"value": "41", "decimals": "0"},
    }
    if mutation in changes:
        facts[COSTS] = facts[COSTS].model_copy(update=changes[mutation])
    if mutation == "nil_contender":
        facts[extra] = facts[extra].model_copy(update={"value": ""})
    elif mutation == "invalid_contender":
        facts[extra] = facts[extra].model_copy(update={"decimals": None})
    relation_template = structure.relationships[0]

    def edge(parent, child, arcrole=PRESENTATION, weight=None):
        return relation_template.model_copy(
            update={
                "from_concept": parent,
                "to_concept": child,
                "arcrole": arcrole,
                "from_namespace": namespace,
                "to_namespace": "https://example.org/taxonomy"
                if child.startswith("example:")
                else namespace,
                "weight": None if weight is None else Decimal(weight),
            }
        )

    edges = [edge("us-gaap:IncomeStatementAbstract", concept) for concept in facts]
    edges.extend(
        (
            edge(OPERATING, REVENUE, CALCULATION, "1"),
            edge(OPERATING, COSTS, CALCULATION, "-1"),
            edge(COSTS, cost, CALCULATION, "1"),
            edge(COSTS, "us-gaap:OperatingExpenses", CALCULATION, "1"),
        )
    )
    if mutation in {"other_positive", "other_zero"}:
        edges.append(edge(OPERATING, extra, CALCULATION, "1"))
    if mutation == "duplicate":
        edges.append(edge(OPERATING, REVENUE, CALCULATION, "1"))
    if mutation == "weight":
        edges = [
            e.model_copy(update={"weight": Decimal("-2")})
            if e.arcrole == CALCULATION and e.to_concept == COSTS
            else e
            for e in edges
        ]
    if mutation == "incomplete_graph":
        edges = [
            e for e in edges if not (e.arcrole == CALCULATION and e.to_concept == COSTS)
        ]
    if mutation == "conflicting_bridge":
        edges.extend(
            (
                edge(OPERATING, GROSS, CALCULATION, "1"),
                edge(GROSS, REVENUE, CALCULATION, "1"),
            )
        )
    occurrences, rows = [], []
    concepts = []
    for index, (concept, fact) in enumerate(facts.items()):
        row_index = index
        row_path = f"/income/tr[{index + 1}]"
        digest = sha256_digest(fact)
        occurrences.append(
            XbrlFactOccurrenceV1(
                fact_digest=digest,
                concept=concept,
                context_id=fact.context_id,
                document_name="issuer.htm",
                document_hash=original.source.parser_input_hash,
                element_path=row_path + "/td/fact",
                element_id=None,
                table_path="/income",
                row_path=row_path,
                table_index=table_index,
                row_index=row_index,
                row_text=concept,
                hidden=mutation == "hidden" and concept == COSTS,
            )
        )
        missing_tag = (
            mutation in {"untagged", "dash", "parser_omission"}
            and concept == COSTS
            or mutation in {"untagged_contender", "dash_contender"}
            and concept == extra
        )
        text = (
            "—"
            if missing_tag and mutation in {"dash", "dash_contender"}
            else fact.value
        )
        rows.append(
            XbrlStatementRowV1(
                document_name="issuer.htm",
                document_hash=original.source.parser_input_hash,
                table_path="/income",
                row_path=row_path,
                row_index=row_index,
                cells=(
                    XbrlStatementCellV1(
                        cell_path=row_path + "/td",
                        column_index=1,
                        colspan=1,
                        rowspan=1,
                        text=text,
                        unmapped_text=((row_path + "/td/text()", text),)
                        if missing_tag
                        else (),
                        fact_digests=() if missing_tag else (digest,),
                        nil_fact_digests=(digest,)
                        if mutation == "nil"
                        and concept == COSTS
                        or mutation == "nil_contender"
                        and concept == extra
                        else (),
                        hidden=False,
                        nested_table=False,
                    ),
                ),
            )
        )
        concepts.append(
            XbrlStatementConceptV1(
                concept=concept,
                namespace=fact.namespace_uri,
                local_name=concept.split(":")[1],
                period_type="duration",
                balance="debit"
                if concept in {COSTS, cost, "us-gaap:OperatingExpenses"}
                or mutation == "unlinked_debit"
                and concept == extra
                else "credit",
                is_abstract=False,
                is_monetary=True,
                type_qname="xbrli:monetaryItemType",
            )
        )
    if mutation in {"untagged_contender", "dash_contender"}:
        extra_digest = sha256_digest(facts.pop(extra))
        occurrences = [o for o in occurrences if o.fact_digest != extra_digest]
    nonnumeric = tuple(f for f in original.report.facts if not f.is_numeric)
    occurrences.extend(
        o
        for o in structure.occurrences
        if o.fact_digest in {sha256_digest(f) for f in nonnumeric}
    )
    surface = XbrlStatementSurfaceV1(
        parser_input_hash=original.source.parser_input_hash,
        rows=tuple(rows),
    )
    structure = structure.model_copy(
        update={
            "relationships": tuple(edges),
            "concepts": tuple(concepts),
            "occurrences": tuple(occurrences),
            "surface_evidence": None if mutation == "missing_surface" else surface,
        }
    )
    return evaluate_original_issuer(
        original.report.model_copy(
            update={
                "facts": (*nonnumeric, *facts.values()),
                "statement_structure": structure,
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


def test_complete_direct_revenue_selects_reported_total_without_inventing_gross_profit(
    tmp_path,
):
    original = direct_original(tmp_path)
    result = select_primary_statement_scope(original)
    revenue = select_primary_statement_observations(
        original, "revenue", structural=True
    )
    assert [f.value for f in revenue.selected] == ["140"], revenue.reason_codes
    assert result.row("operating_income").category == "selected"
    assert result.row("gross_profit").category == "missing"
    assert result.row("cost_of_revenue").source_concept == "us-gaap:CostOfRevenue"
    assert len(result.rows) == 25


@pytest.mark.parametrize(
    "mutation",
    (
        "other_positive",
        "other_zero",
        "unlinked_credit",
        "duplicate",
        "weight",
        "incomplete_graph",
        "conflicting_bridge",
        "unit",
        "issuer",
        "namespace",
        "precision",
        "period",
        "segment",
        "nil",
        "imbalance",
        "hidden",
        "untagged",
        "dash",
        "parser_omission",
        "missing_surface",
        "unlinked_debit",
        "untagged_contender",
        "dash_contender",
        "nil_contender",
        "invalid_contender",
    ),
)
def test_incomplete_or_conflicting_direct_revenue_proof_refuses(tmp_path, mutation):
    original = direct_original(tmp_path, mutation=mutation)
    result = select_primary_statement_observations(original, "revenue", structural=True)
    assert not result.selected, mutation
    assert result.reason_codes


def test_direct_proof_uses_semantics_under_context_rename_and_table_reordering(
    tmp_path,
):
    originals = (
        direct_original(tmp_path / "first"),
        direct_original(tmp_path / "second", context_suffix="-renamed", table_index=23),
    )
    assert [
        [
            f.value
            for f in select_primary_statement_observations(
                o, "revenue", structural=True
            ).selected
        ]
        for o in originals
    ] == [["140"], ["140"]]


def test_direct_expense_total_does_not_fill_qualified_cost_or_absent_gross_profit(
    tmp_path,
):
    result = select_primary_statement_scope(
        direct_original(tmp_path, mutation="qualified_cost")
    )
    assert result.row("revenue").category == "selected", result.row(
        "revenue"
    ).reason_codes
    assert result.row("operating_income").category == "selected"
    assert result.row("cost_of_revenue").category == "missing"
    assert result.row("gross_profit").category == "missing"


def test_direct_statement_mapping_preserves_generic_revenue_contract(tmp_path):
    original = direct_original(tmp_path / "source")
    request, store, *_ = case(
        tmp_path / "mapping",
        report_changes={
            "facts": original.report.facts,
            "statement_structure": original.report.statement_structure,
        },
        proposal_changes={"source_concept": REVENUE},
    )
    statement = evaluate(
        request.model_copy(
            update={
                "statement_profile": annual_statement_profile(
                    executable_digest=statement_executable_digest()
                )
            }
        ),
        store,
    )
    assert statement.status == "approved", statement.reason_codes
    assert statement.mapping.source_concept == REVENUE
    generic = evaluate(request, store)
    assert generic.status == "abstain" and generic.mapping is None


def test_direct_equations_allow_only_the_reported_half_unit_tolerance(tmp_path):
    original = direct_original(tmp_path, mutation="rounding")
    result = select_primary_statement_scope(original).row("revenue")
    assert result.category == "selected", result.reason_codes


@pytest.mark.parametrize(
    "arcrole",
    (
        "https://xbrl.org/2023/arcrole/summation-item",
        "both",
    ),
)
def test_direct_representation_uses_both_supported_calculation_networks(
    tmp_path, arcrole
):
    original = direct_original(tmp_path)
    structure = original.report.statement_structure
    alternative = tuple(
        e.model_copy(update={"arcrole": "https://xbrl.org/2023/arcrole/summation-item"})
        for e in structure.relationships
        if e.arcrole == CALCULATION
    )
    edges = (
        tuple(
            e
            for e in structure.relationships
            if arcrole == "both" or e.arcrole != CALCULATION
        )
        + alternative
    )
    changed = original.model_copy(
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
    result = select_primary_statement_scope(changed).row("revenue")
    assert result.category == "selected", result.reason_codes


@pytest.mark.parametrize(
    ("label", "selected"),
    (("Other operating revenue", False), ("", True), ("Year ended", True)),
)
def test_yearlike_untagged_amount_needs_a_complete_period_header_row(
    tmp_path, label, selected
):
    original = direct_original(tmp_path)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    rows = tuple(
        row.model_copy(
            update={
                "row_index": row.row_index + 1,
                "cells": (
                    row.cells[0].model_copy(
                        update={
                            "cell_path": row.row_path + "/label",
                            "column_index": 0,
                            "text": "Reported line label",
                            "unmapped_text": (),
                            "fact_digests": (),
                            "nil_fact_digests": (),
                        }
                    ),
                    *row.cells,
                ),
            }
        )
        for row in surface.rows
    )
    template = surface.rows[0]
    path = "/income/header-or-amount"
    contender = template.model_copy(
        update={
            "row_path": path,
            "row_index": 0,
            "cells": (
                template.cells[0].model_copy(
                    update={
                        "cell_path": path + "/label",
                        "column_index": 0,
                        "text": label,
                        "unmapped_text": (),
                        "fact_digests": (),
                        "nil_fact_digests": (),
                    }
                ),
                template.cells[0].model_copy(
                    update={
                        "cell_path": path + "/amount",
                        "column_index": 1,
                        "text": "2025",
                        "unmapped_text": ((path + "/amount/text()", "2025"),),
                        "fact_digests": (),
                        "nil_fact_digests": (),
                    }
                ),
            ),
        }
    )
    changed = evaluate_original_issuer(
        original.report.model_copy(
            update={
                "statement_structure": structure.model_copy(
                    update={
                        "occurrences": tuple(
                            item.model_copy(update={"row_index": item.row_index + 1})
                            if item.table_path == "/income"
                            and item.row_index is not None
                            else item
                            for item in structure.occurrences
                        ),
                        "surface_evidence": surface.model_copy(
                            update={"rows": (contender, *rows)}
                        ),
                    }
                )
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )
    result = select_primary_statement_scope(changed).row("revenue")
    if selected:
        assert result.category == "selected", result.reason_codes
    else:
        assert result.category == "unsupported"
        assert set(result.reason_codes) == {
            "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN",
            "MAPPING_PRIMARY_REVENUE_UNCOVERED_MONETARY_CELL",
        }
