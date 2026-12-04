from decimal import Decimal


from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.registered_statement_rows import (
    select_primary_statement_observations,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementConceptV1,
    XbrlStatementRelationshipV1,
    XbrlStatementRoleV1,
    XbrlStatementStructureV1,
)
from test_automatic_mapping import case

PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
CALCULATION = "http://www.xbrl.org/2003/arcrole/summation-item"
REVENUE = "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"
ROLE = "https://example.org/role/PrimaryOperations"


def structured_original(
    tmp_path, *, partial=False, graph=True, context_suffix="", table_index=0
):
    request, *_ = case(tmp_path, observation_changes={"concept": REVENUE})
    original = request.original
    revenue = next(f for f in original.report.facts if f.concept == REVENUE)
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
    facts = tuple(f for f in original.report.facts if f.concept != REVENUE) + tuple(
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
    result = select_primary_statement_observations(original, "revenue")
    assert [f.value for f in result.selected] == ["140"], result.reason_codes
    assert not result.reason_codes


def test_partial_contract_revenue_refuses_even_when_other_revenue_is_zero(tmp_path):
    original = structured_original(tmp_path, partial=True)
    result = select_primary_statement_observations(original, "revenue")
    assert not result.selected
    assert "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN" in result.reason_codes


def test_primary_label_and_dimensionless_facts_without_graph_do_not_establish_total(
    tmp_path,
):
    original = structured_original(tmp_path, graph=False)
    result = select_primary_statement_observations(original, "revenue")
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
        select_primary_statement_observations(o, "revenue") for o in (first, second)
    ]
    assert [[f.value for f in result.selected] for result in selections] == [
        ["140"],
        ["140"],
    ]
    assert selections[0].selected[0].context_id != selections[1].selected[0].context_id
