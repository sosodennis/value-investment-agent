import pytest
from decimal import Decimal


from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.registered_statement_rows import (
    select_primary_statement_observations,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementConceptV1,
    XbrlStatementRelationshipV1,
    XbrlStatementRoleV1,
    XbrlStatementStructureV1,
    XbrlStatementCellV1,
    XbrlStatementRowV1,
    XbrlStatementSurfaceV1,
)
from test_automatic_mapping import case
from test_automatic_mapping import evaluate
from fundamental_service.statement_profiles import (
    annual_statement_profile,
    statement_executable_digest,
)

PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
CALCULATION = "http://www.xbrl.org/2003/arcrole/summation-item"
REVENUE = "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"
ROLE = "https://example.org/role/PrimaryOperations"


def structured_original(
    tmp_path, *, partial=False, graph=True, context_suffix="", table_index=0
):
    request, *_ = case(tmp_path, observation_changes={"concept": REVENUE})
    original = request.original
    revenue = next(f for f in original.report.facts if f.concept == REVENUE).model_copy(
        update={"namespace_uri": "http://fasb.org/us-gaap/2024"}
    )
    amounts = {
        REVENUE: "140",
        "us-gaap:CostOfRevenue": "20",
        "us-gaap:GrossProfit": "120",
        "us-gaap:OperatingExpenses": "20",
        "us-gaap:OperatingIncomeLoss": "100",
        "us-gaap:NetIncomeLoss": "80",
    }
    if partial:
        amounts["example:OtherOperatingRevenue"] = "0"
    facts = tuple(
        f.model_copy(update={"namespace_uri": revenue.namespace_uri})
        if f.concept.startswith("us-gaap:")
        else f
        for f in original.report.facts
        if f.concept != REVENUE
    ) + tuple(
        revenue.model_copy(
            update={
                "concept": concept,
                "value": value,
                "namespace_uri": "https://example.org/taxonomy"
                if concept.startswith("example:")
                else revenue.namespace_uri,
                "context_id": revenue.context_id + context_suffix,
            }
        )
        for concept, value in amounts.items()
    )

    def relation(parent, child, arcrole=PRESENTATION, weight=None):
        return XbrlStatementRelationshipV1(
            arcrole=arcrole,
            role_uri=ROLE,
            from_concept=parent,
            from_namespace=revenue.namespace_uri,
            to_concept=child,
            to_namespace="https://example.org/taxonomy"
            if child.startswith("example:")
            else revenue.namespace_uri,
            order=Decimal(1),
            weight=Decimal(weight) if weight is not None else None,
            preferred_label=None,
            target_role=None,
            document_name="issuer_pre.xml",
            document_hash="a" * 64,
        )

    relationships = [
        relation("us-gaap:IncomeStatementAbstract", "us-gaap:StatementLineItems"),
        relation("us-gaap:StatementLineItems", "us-gaap:RevenuesAbstract"),
        relation("us-gaap:RevenuesAbstract", REVENUE),
    ]
    relationships.extend(
        relation("us-gaap:StatementLineItems", concept)
        for concept in amounts
        if concept != REVENUE
    )
    relationships.extend(
        [
            relation("us-gaap:GrossProfit", REVENUE, CALCULATION, "1"),
            relation("us-gaap:GrossProfit", "us-gaap:CostOfRevenue", CALCULATION, "-1"),
            relation(
                "us-gaap:OperatingIncomeLoss", "us-gaap:GrossProfit", CALCULATION, "1"
            ),
            relation(
                "us-gaap:OperatingIncomeLoss",
                "us-gaap:OperatingExpenses",
                CALCULATION,
                "-1",
            ),
        ]
    )
    if partial:
        relationships.append(
            relation(
                "us-gaap:GrossProfit", "example:OtherOperatingRevenue", CALCULATION, "1"
            )
        )
    concepts = tuple(
        XbrlStatementConceptV1(
            concept=concept,
            namespace=revenue.namespace_uri,
            local_name=concept.split(":")[1],
            period_type="duration",
            balance="credit"
            if concept not in {"us-gaap:CostOfRevenue", "us-gaap:OperatingExpenses"}
            else "debit",
            is_abstract=False,
            is_monetary=True,
            type_qname="xbrli:monetaryItemType",
        )
        for concept in amounts
    )
    occurrences = tuple(
        XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name="issuer.htm",
            document_hash=original.source.parser_input_hash,
            element_path=f"/html/body/table[{table_index + 1}]/tr[{i + 1}]/td/fact",
            element_id=None,
            table_path=f"/html/body/table[{table_index + 1}]"
            if fact.concept in amounts
            else None,
            row_path=f"/html/body/table[{table_index + 1}]/tr[{i + 1}]"
            if fact.concept in amounts
            else None,
            table_index=table_index if fact.concept in amounts else None,
            row_index=i if fact.concept in amounts else None,
            row_text="Total revenue" if fact.concept == REVENUE else fact.concept,
            hidden=False,
        )
        for i, fact in enumerate(facts)
    )
    structure = XbrlStatementStructureV1(
        parser_input_hash=original.source.parser_input_hash,
        relationships=tuple(relationships) if graph else (),
        roles=(
            XbrlStatementRoleV1(
                role_uri=ROLE,
                definitions=(
                    "100 - Statement - Consolidated Statements of Operations",
                ),
            ),
        ),
        concepts=concepts,
        occurrences=occurrences,
        surface_evidence=XbrlStatementSurfaceV1(
            parser_input_hash=original.source.parser_input_hash,
            rows=tuple(
                XbrlStatementRowV1(
                    document_name=item.document_name,
                    document_hash=item.document_hash,
                    table_path=item.table_path,
                    row_path=item.row_path,
                    row_index=item.row_index,
                    cells=(
                        XbrlStatementCellV1(
                            cell_path=item.row_path + "/td",
                            column_index=0,
                            colspan=1,
                            rowspan=1,
                            text=next(
                                f.value
                                for f in facts
                                if sha256_digest(f) == item.fact_digest
                            ),
                            unmapped_text=(),
                            fact_digests=(item.fact_digest,),
                            nil_fact_digests=(),
                            hidden=item.hidden,
                            nested_table=False,
                        ),
                    ),
                )
                for item in occurrences
                if item.table_path is not None
            ),
        ),
    )
    return evaluate_original_issuer(
        original.report.model_copy(
            update={"facts": facts, "statement_structure": structure}
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


def test_unregistered_original_selects_total_revenue_with_combined_primary_evidence(
    tmp_path,
):
    original = structured_original(tmp_path)
    result = select_primary_statement_observations(original, "revenue", structural=True)
    assert [f.value for f in result.selected] == ["140"], result.reason_codes
    assert not result.reason_codes


def test_partial_contract_revenue_refuses_even_when_other_revenue_is_zero(tmp_path):
    original = structured_original(tmp_path, partial=True)
    result = select_primary_statement_observations(original, "revenue", structural=True)
    assert not result.selected
    assert "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN" in result.reason_codes


def structural_revenue_mapping_case(tmp_path, *, partial=False):
    original = structured_original(tmp_path / "source", partial=partial)
    request, store, *_ = case(
        tmp_path / "mapping",
        report_changes={
            "facts": original.report.facts,
            "statement_structure": original.report.statement_structure,
        },
        proposal_changes={"source_concept": REVENUE},
    )
    return request.model_copy(
        update={
            "statement_profile": annual_statement_profile(
                executable_digest=statement_executable_digest()
            )
        }
    ), store


def test_statement_mapping_admits_source_proved_total_contract_revenue(tmp_path):
    request, store = structural_revenue_mapping_case(tmp_path)
    decision = evaluate(request, store)
    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.source_concept == REVENUE
    assert len(decision.eligible_observation_digests) == 1


@pytest.mark.parametrize("refusal", ("partial", "generic", "other_concept"))
def test_statement_revenue_admission_keeps_purpose_and_total_scope_guards(
    tmp_path, refusal
):
    request, store = structural_revenue_mapping_case(
        tmp_path, partial=refusal == "partial"
    )
    if refusal == "generic":
        request = request.model_copy(update={"statement_profile": None})
    elif refusal == "other_concept":
        request = request.model_copy(
            update={
                "proposal": request.proposal.model_copy(
                    update={"source_concept": "us-gaap:Revenues"}
                )
            }
        )
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    if refusal == "partial":
        assert "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN" in decision.reason_codes
    elif refusal == "other_concept":
        assert "MAPPING_STATEMENT_ROW_CONCEPT_MISMATCH" in decision.reason_codes


def test_primary_label_and_dimensionless_facts_without_graph_do_not_establish_total(
    tmp_path,
):
    original = structured_original(tmp_path, graph=False)
    result = select_primary_statement_observations(original, "revenue", structural=True)
    assert not result.selected
    assert "MAPPING_PRIMARY_STATEMENT_UNPROVEN" in result.reason_codes


def test_context_names_and_table_order_are_generated_provenance_not_policy_inputs(
    tmp_path,
):
    first = structured_original(tmp_path / "first")
    second = structured_original(
        tmp_path / "second", context_suffix="-changed", table_index=7
    )
    selections = [
        select_primary_statement_observations(o, "revenue", structural=True)
        for o in (first, second)
    ]
    assert [[f.value for f in result.selected] for result in selections] == [
        ["140"],
        ["140"],
    ]
    assert selections[0].selected[0].context_id != selections[1].selected[0].context_id


def test_other_operating_revenue_after_gross_profit_cannot_be_ignored(tmp_path):
    original = structured_original(tmp_path, partial=True)
    structure = original.report.statement_structure
    extra = "example:OtherOperatingRevenue"
    structure = structure.model_copy(
        update={
            "relationships": tuple(
                edge.model_copy(update={"from_concept": "us-gaap:OperatingIncomeLoss"})
                if edge.arcrole == CALCULATION and edge.to_concept == extra
                else edge
                for edge in structure.relationships
            ),
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    result = select_primary_statement_scope(changed).row("revenue")
    assert result.category != "selected"
    assert "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN" in result.reason_codes


def test_lexical_standard_names_in_foreign_namespaces_do_not_authorize_selection(
    tmp_path,
):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure
    structure = structure.model_copy(
        update={
            "relationships": tuple(
                edge.model_copy(
                    update={
                        "from_namespace": edge.from_namespace
                        if edge.from_concept == "us-gaap:IncomeStatementAbstract"
                        else "https://example.org/foreign",
                        "to_namespace": "https://example.org/foreign",
                    }
                )
                for edge in structure.relationships
            )
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").category != "selected"


def test_unclassified_other_revenue_without_calculation_edges_is_not_silent_absence(
    tmp_path,
):
    original = structured_original(tmp_path, partial=True)
    structure = original.report.statement_structure
    extra = "example:OtherOperatingRevenue"
    structure = structure.model_copy(
        update={
            "relationships": tuple(
                edge
                for edge in structure.relationships
                if not (edge.arcrole == CALCULATION and edge.to_concept == extra)
            ),
            "concepts": tuple(
                concept.model_copy(update={"balance": None})
                if concept.concept == extra
                else concept
                for concept in structure.concepts
            ),
            "occurrences": tuple(
                occurrence.model_copy(
                    update={
                        "row_index": next(
                            item.row_index
                            for item in structure.occurrences
                            if item.concept == "us-gaap:OperatingIncomeLoss"
                        )
                        - 1
                    }
                )
                if occurrence.concept == extra
                else occurrence
                for occurrence in structure.occurrences
            ),
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").category != "selected"


def test_generic_mapping_keeps_its_policy_when_parser_adds_nonannual_structure(
    tmp_path,
):
    request, store, *_ = case(tmp_path)
    original = request.original
    occurrences = tuple(
        XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name="issuer.xml",
            document_hash=original.source.parser_input_hash,
            element_path=f"/xbrl/fact[{index + 1}]",
            element_id=None,
            table_path=None,
            row_path=None,
            table_index=None,
            row_index=None,
            row_text="",
            hidden=False,
        )
        for index, fact in enumerate(original.report.facts)
    )
    structure = XbrlStatementStructureV1(
        parser_input_hash=original.source.parser_input_hash,
        relationships=(),
        roles=(),
        concepts=(),
        occurrences=occurrences,
    )
    structured = evaluate_original_issuer(
        original.report.model_copy(update={"statement_structure": structure}),
        source=original.source,
        decision_at=original.decision_at,
    )
    legacy = evaluate(request.model_copy(update={"original": structured}), store)
    annual = evaluate(
        request.model_copy(
            update={
                "original": structured,
                "statement_profile": annual_statement_profile(
                    executable_digest=statement_executable_digest()
                ),
            }
        ),
        store,
    )
    assert legacy.status == "approved", legacy.reason_codes
    assert annual.status == "abstain"
    assert "MAPPING_PRIMARY_STATEMENT_UNPROVEN" in annual.reason_codes


def test_extension_bridge_nodes_keep_expanded_namespace_identity(tmp_path):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure

    def change(edge):
        if edge.from_concept == "us-gaap:IncomeStatementAbstract":
            return edge.model_copy(
                update={
                    "to_concept": "ext:Bridge",
                    "to_namespace": "https://example.org/a",
                }
            )
        if edge.from_concept == "us-gaap:StatementLineItems":
            return edge.model_copy(
                update={
                    "from_concept": "ext:Bridge",
                    "from_namespace": "https://example.org/b",
                }
            )
        return edge

    structure = structure.model_copy(
        update={
            "relationships": tuple(change(edge) for edge in structure.relationships)
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").category != "selected"


def test_explicit_structural_annual_batch_cannot_fall_back_when_structure_is_missing(
    tmp_path,
):
    from test_automatic_mapping_batch import statement_batch_case, run_batch
    from fundamental_service.automatic_mapping import AutomaticMappingDecisionV1

    request, store, roots = statement_batch_case(tmp_path)
    assert request.original.report.statement_structure is None
    request = request.model_copy(
        update={"primary_selection_policy": "source-structural-primary-rows-v1"}
    )
    receipt = run_batch(request, store, roots)
    from fundamental_service.automatic_mapping_batch import (
        StatementMappingBatchDecisionV1,
    )

    batch = StatementMappingBatchDecisionV1.model_validate_json(
        store.read(receipt.decision_publication.artifact.artifact_id)
    )
    role = next(item for item in batch.roles if item.normalized_field == "revenue")
    assert role.status == "abstain"
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(role.decision.artifact_id)
    )
    assert "MAPPING_PRIMARY_STATEMENT_UNPROVEN" in decision.reason_codes


def test_scope_unit_period_and_conflicting_amounts_refuse_independently(tmp_path):
    from datetime import date

    cases = (
        (
            {
                "dimensions": (
                    ("us-gaap:StatementBusinessSegmentsAxis", "example:SegmentMember"),
                )
            },
            "MAPPING_SCOPE_UNSUPPORTED",
        ),
        ({"unit": "iso4217:EUR"}, "MAPPING_UNIT_UNSUPPORTED"),
        ({"period_end": date(2025, 3, 31)}, "MAPPING_PERIOD_UNSUPPORTED"),
    )
    for index, (changes, reason) in enumerate(cases):
        original = structured_original(tmp_path / str(index))
        facts = tuple(
            f.model_copy(update=changes) if f.concept == REVENUE else f
            for f in original.report.facts
        )
        replacements = {
            sha256_digest(old): new
            for old, new in zip(original.report.facts, facts, strict=True)
        }
        structure = original.report.statement_structure.model_copy(
            update={
                "occurrences": tuple(
                    occurrence.model_copy(
                        update={
                            "fact_digest": sha256_digest(
                                replacements[occurrence.fact_digest]
                            )
                        }
                    )
                    for occurrence in original.report.statement_structure.occurrences
                )
            }
        )
        changed = original.model_copy(
            update={
                "report": original.report.model_copy(
                    update={"facts": facts, "statement_structure": structure}
                )
            }
        )
        decision = select_primary_statement_scope(changed).row("revenue")
        assert decision.category != "selected"
        assert reason in decision.reason_codes
    original = structured_original(tmp_path / "conflict")
    fact = next(f for f in original.report.facts if f.concept == REVENUE)
    conflicting = fact.model_copy(update={"value": "141"})
    occurrence = next(
        o
        for o in original.report.statement_structure.occurrences
        if o.fact_digest == sha256_digest(fact)
    )
    structure = original.report.statement_structure.model_copy(
        update={
            "occurrences": (
                *original.report.statement_structure.occurrences,
                occurrence.model_copy(
                    update={
                        "fact_digest": sha256_digest(conflicting),
                        "element_path": occurrence.element_path + "[duplicate]",
                    }
                ),
            )
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "facts": (*original.report.facts, conflicting),
                    "statement_structure": structure,
                }
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").reason_codes == (
        "MAPPING_OBSERVATION_CONFLICT",
    )


def test_hidden_revenue_cannot_supply_the_primary_total(tmp_path):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure.model_copy(
        update={
            "occurrences": tuple(
                o.model_copy(update={"hidden": True}) if o.concept == REVENUE else o
                for o in original.report.statement_structure.occurrences
            )
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").category != "selected"


def test_foreign_namespace_metadata_cannot_hide_other_operating_revenue(tmp_path):
    original = structured_original(tmp_path, partial=True)
    structure = original.report.statement_structure
    extra = "example:OtherOperatingRevenue"
    operating_row = next(
        o.row_index
        for o in structure.occurrences
        if o.concept == "us-gaap:OperatingIncomeLoss"
    )
    actual = next(item for item in structure.concepts if item.concept == extra)
    structure = structure.model_copy(
        update={
            "relationships": tuple(
                edge
                for edge in structure.relationships
                if not (edge.arcrole == CALCULATION and edge.to_concept == extra)
            ),
            "occurrences": tuple(
                o.model_copy(update={"row_index": operating_row - 1})
                if o.concept == extra
                else o
                for o in structure.occurrences
            ),
            "concepts": tuple(
                item.model_copy(update={"namespace": "https://example.org/taxonomy"})
                if item.concept == extra
                else item
                for item in structure.concepts
            )
            + (
                actual.model_copy(
                    update={
                        "namespace": "https://zz.example.org/other",
                        "balance": "debit",
                    }
                ),
            ),
        }
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"statement_structure": structure}
            )
        }
    )
    assert select_primary_statement_scope(changed).row("revenue").reason_codes == (
        "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN",
        "MAPPING_PRIMARY_REVENUE_PARSER_OMISSION",
    )


def test_disclosed_occurrence_cannot_be_downgraded_to_missing_parser_fact(tmp_path):
    import pytest
    from pydantic import ValidationError
    from fundamental_service.arelle_parser import ArelleParseReportV1

    original = structured_original(tmp_path)
    payload = original.report.model_dump(mode="json")
    payload["facts"] = [f for f in payload["facts"] if f["concept"] != REVENUE]
    with pytest.raises(ValidationError, match="every observation"):
        ArelleParseReportV1.model_validate(payload)
    # A forged in-memory model also fails selection at the evidence boundary.
    report = original.report.model_copy(
        update={
            "facts": tuple(f for f in original.report.facts if f.concept != REVENUE)
        }
    )
    changed = original.model_copy(update={"report": report})
    assert select_primary_statement_scope(changed).row("revenue").reason_codes == (
        "MAPPING_PRIMARY_STATEMENT_UNPROVEN",
    )


@pytest.mark.parametrize(
    "title,selected",
    [
        ("100 - Statement - INCOME STATEMENTS", True),
        ("100 - Statement - Parent Company Income Statements", False),
        ("100 - Statement - Separate Income Statements", False),
        ("100 - Statement - Standalone Income Statements", False),
        ("100 - Statement - Company-only Income Statements", False),
        ("100 - Statement - Registrant-only Income Statements", False),
        ("100 - Statement - Unconsolidated Income Statements", False),
        ("100 - Statement - INCOME STATEMENTS (Parenthetical)", False),
        ("100 - Disclosure - INCOME STATEMENTS (Detail)", False),
    ],
)
def test_primary_scope_uses_combined_evidence_without_title_consolidation_claim(
    tmp_path, title, selected
):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "roles": (
                                structure.roles[0].model_copy(
                                    update={"definitions": (title,)}
                                ),
                            )
                        }
                    )
                }
            )
        }
    )
    result = select_primary_statement_observations(original, "revenue", structural=True)
    assert bool(result.selected) is selected
    if selected:
        assert [fact.value for fact in result.selected] == ["140"]
    else:
        assert result.reason_codes == ("MAPPING_PRIMARY_STATEMENT_UNPROVEN",)


def test_multiple_primary_tables_refuse_without_guessing_by_title(tmp_path):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure
    occurrences = tuple(
        item.model_copy(
            update={
                "table_path": "/html/body/table[99]",
                "element_path": item.element_path.replace("table[1]", "table[99]"),
                "table_index": 98,
            }
        )
        for item in structure.occurrences
        if item.table_path is not None
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={"occurrences": (*structure.occurrences, *occurrences)}
                    )
                }
            )
        }
    )
    result = select_primary_statement_observations(changed, "revenue", structural=True)
    assert not result.selected
    assert result.reason_codes == ("MAPPING_PRIMARY_STATEMENT_UNPROVEN",)


@pytest.mark.parametrize("partial", [False, True])
def test_calculation_11_primary_revenue_uses_same_completeness_checks(
    tmp_path, partial
):
    original = structured_original(tmp_path, partial=partial)
    structure = original.report.statement_structure
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "relationships": tuple(
                                edge.model_copy(
                                    update={
                                        "arcrole": "https://xbrl.org/2023/arcrole/summation-item"
                                    }
                                )
                                if edge.arcrole == CALCULATION
                                else edge
                                for edge in structure.relationships
                            )
                        }
                    )
                }
            )
        }
    )
    result = select_primary_statement_observations(changed, "revenue", structural=True)
    assert bool(result.selected) is not partial
    if partial:
        assert result.reason_codes == (
            "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN",
            "MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED",
        )
