"""Cash observations and source-declared relations, independent of amounts fitting."""

from datetime import timedelta
from decimal import Decimal

import pytest

from fundamental_service.statement_cash import cash_concept_scope
from fundamental_service.statement_cash import bind_cash_fact
from fundamental_service.automatic_mapping import (
    automatic_mapping_proposal,
    automatic_mapping_proposals,
)
from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.contracts import PeriodType, MissingValueV1, QualityStatus
from fundamental_service.statement_contracts import (
    DurationStatementPeriodV1,
    StatementAnnualColumnV1,
    StatementAvailableSourceV1,
    StatementFactEvidenceV1,
    StatementProjectionInputV1,
    StatementScopeV1,
    StatementMissingEvidenceV1,
    statement_period_id,
)
from fundamental_service.statement_profiles import (
    annual_statement_profile,
    statement_executable_digest,
)
from test_annual_statements import request_for, ref
from test_automatic_mapping import case, evaluate
from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_cash_contracts import (
    CashActivitiesOnlyOperandsV1,
    CashActivitiesWithFxOperandsV1,
    StatementCashMeasureScopeV1,
    StatementCashProvedV1,
    StatementCashSupportedRelationV1,
    StatementCashUnresolvedRelationV1,
)
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementConceptV1,
    XbrlStatementRelationshipV1,
    XbrlStatementRoleV1,
    XbrlStatementRowV1,
    XbrlStatementSurfaceV1,
)
from test_primary_statement_scope import structured_original

NAMESPACE = "http://fasb.org/us-gaap/2024"
ROLE = "https://example.org/role/ConsolidatedCashFlows"
PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
CALCULATION = "https://xbrl.org/2023/arcrole/summation-item"
BALANCE = "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
INCLUSIVE = BALANCE + "IncludingDisposalGroupAndDiscontinuedOperations"
CHANGE = BALANCE + "PeriodIncreaseDecreaseIncludingExchangeRateEffect"
FX = "us-gaap:EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations"
ACTIVITIES = (
    "us-gaap:NetCashProvidedByUsedInOperatingActivities",
    "us-gaap:NetCashProvidedByUsedInInvestingActivities",
    "us-gaap:NetCashProvidedByUsedInFinancingActivities",
)
CASH_ROWS = (
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
    "effect_of_exchange_rates_on_cash",
    "net_change_in_cash",
    "cash_flow_beginning_balance",
    "cash_flow_ending_balance",
)


def cash_original(tmp_path, *, inclusive=True, reported_fx=True):
    original = structured_original(tmp_path)
    structure = original.report.statement_structure
    assert structure is not None
    replacements = {
        sha256_digest(fact): fact.model_copy(update={"namespace_uri": NAMESPACE})
        if fact.concept.startswith("us-gaap:")
        else fact
        for fact in original.report.facts
    }
    template = next(
        f for f in replacements.values() if f.concept == "us-gaap:GrossProfit"
    )
    start, end = template.period_start, template.period_end
    assert start is not None and end is not None
    balance = INCLUSIVE if inclusive else BALANCE
    # Independent literal statement. No production calculation produces expected values.
    fields = [
        (ACTIVITIES[0], "120", start, end, None),
        (ACTIVITIES[1], "-30", start, end, None),
        (ACTIVITIES[2], "-70", start, end, None),
        *([(FX, "4", start, end, None)] if reported_fx else []),
        (CHANGE, "24" if reported_fx else "20", start, end, None),
        (balance, "100", None, None, start - timedelta(days=1)),
        (balance, "124" if reported_fx else "120", None, None, end),
    ]
    facts = tuple(
        template.model_copy(
            update={
                "concept": concept,
                "context_id": f"cash-context-{index}",
                "value": value,
                "period_start": period_start,
                "period_end": period_end,
                "instant": instant,
                "decimals": "INF",
            }
        )
        for index, (concept, value, period_start, period_end, instant) in enumerate(
            fields
        )
    )
    document, table = "issuer.htm", "/html/body/table[2]"

    def caption(fact):
        if fact.instant == start - timedelta(days=1):
            return "Cash, cash equivalents and restricted cash, beginning of period"
        if fact.instant == end:
            return "Cash, cash equivalents and restricted cash, end of period"
        return fact.concept

    occurrences = tuple(
        XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name=document,
            document_hash=original.source.parser_input_hash,
            element_path=f"{table}/tr[{index + 1}]/td[2]/fact",
            element_id=None,
            table_path=table,
            row_path=f"{table}/tr[{index + 1}]",
            table_index=1,
            row_index=index,
            row_text=caption(fact),
            hidden=False,
        )
        for index, fact in enumerate(facts)
    )
    rows = tuple(
        XbrlStatementRowV1(
            document_name=document,
            document_hash=original.source.parser_input_hash,
            table_path=table,
            row_path=occurrence.row_path,
            row_index=index,
            cells=(
                XbrlStatementCellV1(
                    cell_path=f"{occurrence.row_path}/td[1]",
                    column_index=0,
                    colspan=1,
                    rowspan=1,
                    text=caption(fact),
                    unmapped_text=(
                        (f"{occurrence.row_path}/td[1]/text()", caption(fact)),
                    ),
                    fact_digests=(),
                    nil_fact_digests=(),
                    hidden=False,
                    nested_table=False,
                ),
                XbrlStatementCellV1(
                    cell_path=f"{occurrence.row_path}/td[2]",
                    column_index=1,
                    colspan=1,
                    rowspan=1,
                    text=fact.value,
                    unmapped_text=(),
                    fact_digests=(sha256_digest(fact),),
                    nil_fact_digests=(),
                    hidden=False,
                    nested_table=False,
                ),
            ),
        )
        for index, (fact, occurrence) in enumerate(zip(facts, occurrences, strict=True))
    )

    def edge(parent, child, *, calculation=False, preferred_label=None):
        return XbrlStatementRelationshipV1(
            arcrole=CALCULATION if calculation else PRESENTATION,
            role_uri=ROLE,
            from_concept=parent,
            from_namespace=NAMESPACE,
            to_concept=child,
            to_namespace=NAMESPACE,
            order=Decimal(1),
            weight=Decimal(1) if calculation else None,
            preferred_label=preferred_label,
            target_role=None,
            document_name="issuer.xsd",
            document_hash="a" * 64,
        )

    relationships = [
        edge("us-gaap:StatementOfCashFlowsAbstract", concept)
        for concept in (*ACTIVITIES, *([FX] if reported_fx else []))
    ]
    relationships.extend(
        edge(
            "us-gaap:StatementOfCashFlowsAbstract",
            concept,
            preferred_label="http://www.xbrl.org/2003/role/" + label,
        )
        for concept, label in (
            (CHANGE, "totalLabel"),
            (balance, "periodStartLabel"),
            (balance, "periodEndLabel"),
        )
    )
    relationships.extend(
        edge(CHANGE, concept, calculation=True)
        for concept in (*ACTIVITIES, *([FX] if reported_fx else []))
    )
    combined = structure.model_copy(
        update={
            "relationships": (
                *tuple(
                    item.model_copy(
                        update={"from_namespace": NAMESPACE, "to_namespace": NAMESPACE}
                    )
                    for item in structure.relationships
                ),
                *relationships,
            ),
            "roles": (
                *structure.roles,
                XbrlStatementRoleV1(
                    role_uri=ROLE,
                    definitions=("Statement - Consolidated Statements of Cash Flows",),
                ),
            ),
            "concepts": (
                *tuple(
                    item.model_copy(update={"namespace": NAMESPACE})
                    for item in structure.concepts
                ),
                *tuple(
                    XbrlStatementConceptV1(
                        concept=concept,
                        namespace=NAMESPACE,
                        local_name=concept.split(":")[1],
                        period_type="instant" if concept == balance else "duration",
                        balance="debit",
                        is_abstract=False,
                        is_monetary=True,
                        type_qname="xbrli:monetaryItemType",
                    )
                    for concept in sorted({fact.concept for fact in facts})
                ),
            ),
            "occurrences": (
                *tuple(
                    item.model_copy(
                        update={
                            "fact_digest": sha256_digest(replacements[item.fact_digest])
                        }
                    )
                    for item in structure.occurrences
                ),
                *occurrences,
            ),
            "surface_evidence": XbrlStatementSurfaceV1(
                parser_input_hash=original.source.parser_input_hash, rows=rows
            ),
        }
    )
    return evaluate_original_issuer(
        original.report.model_copy(
            update={
                "facts": (*replacements.values(), *facts),
                "statement_structure": combined,
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


def test_automatic_cash_rows_preserve_inclusive_balance_and_reported_fx(tmp_path):
    original = cash_original(tmp_path)
    selected = select_primary_statement_scope(original, cash_relations=True)
    actual = {name: selected.row(name).category for name in CASH_ROWS}
    assert actual == {name: "selected" for name in CASH_ROWS}
    for role in ("cash_flow_beginning_balance", "cash_flow_ending_balance"):
        assert selected.row(role).source_concept == INCLUSIVE
        assert len(selected.row(role).selected_observation_digests) == 1


def test_source_without_separate_fx_keeps_missing_and_other_cash_rows(tmp_path):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    selected = select_primary_statement_scope(original, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category == "missing"
    assert {
        name: selected.row(name).category
        for name in CASH_ROWS
        if name != "effect_of_exchange_rates_on_cash"
    } == {
        name: "selected"
        for name in CASH_ROWS
        if name != "effect_of_exchange_rates_on_cash"
    }


def test_reported_fx_is_preserved_when_its_scope_differs_from_endpoints(tmp_path):
    selected = select_primary_statement_scope(
        cash_original(tmp_path, inclusive=False), cash_relations=True
    )
    assert {name: selected.row(name).category for name in CASH_ROWS} == {
        name: "selected" for name in CASH_ROWS
    }
    assert selected.row("effect_of_exchange_rates_on_cash").source_concept == FX
    assert selected.row("cash_flow_ending_balance").source_concept == BALANCE


def test_split_cash_definitions_admit_only_the_direct_duration_subtotal(tmp_path):
    selected = select_primary_statement_scope(
        cash_original(tmp_path, inclusive=False), cash_relations=True
    )
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashProvedV1)
    relations = {relation.check_id: relation for relation in proof.relations}
    subtotal = relations["cash_categories_to_reported_change"]
    assert isinstance(subtotal, StatementCashSupportedRelationV1)
    assert isinstance(subtotal.operands, CashActivitiesWithFxOperandsV1)
    assert isinstance(
        relations["reported_cash_change"], StatementCashUnresolvedRelationV1
    )
    assert isinstance(
        relations["cash_rollforward_with_fx"], StatementCashUnresolvedRelationV1
    )
    change = next(item for item in proof.observations if item.concept == CHANGE)
    assert isinstance(change.scope, StatementCashMeasureScopeV1)
    assert change.scope.disposal_group == "not_specified"
    assert change.scope.discontinued_operations == "not_specified"


def test_missing_fx_supports_a_three_term_subtotal_without_a_full_fx_relation(tmp_path):
    selected = select_primary_statement_scope(
        cash_original(tmp_path, inclusive=False, reported_fx=False), cash_relations=True
    )
    proof = selected.cash_evidence[0]
    assert isinstance(proof, StatementCashProvedV1)
    relations = {relation.check_id: relation for relation in proof.relations}
    assert isinstance(
        relations["cash_categories_to_reported_change"].operands,
        CashActivitiesOnlyOperandsV1,
    )
    assert isinstance(
        relations["reported_cash_change"], StatementCashSupportedRelationV1
    )
    assert isinstance(
        relations["cash_rollforward_with_fx"], StatementCashUnresolvedRelationV1
    )


def test_cash_relation_support_does_not_depend_on_an_equation_balancing(tmp_path):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    old = next(fact for fact in original.report.facts if fact.concept == CHANGE)
    new = old.model_copy(update={"value": "999"})
    old_digest, new_digest = sha256_digest(old), sha256_digest(new)
    surface = structure.surface_evidence.model_copy(
        update={
            "rows": tuple(
                row.model_copy(
                    update={
                        "cells": tuple(
                            cell.model_copy(
                                update={"text": "999", "fact_digests": (new_digest,)}
                            )
                            if old_digest in cell.fact_digests
                            else cell
                            for cell in row.cells
                        )
                    }
                )
                for row in structure.surface_evidence.rows
            )
        }
    )
    changed = evaluate_original_issuer(
        original.report.model_copy(
            update={
                "facts": tuple(
                    new if fact == old else fact for fact in original.report.facts
                ),
                "statement_structure": structure.model_copy(
                    update={
                        "surface_evidence": surface,
                        "occurrences": tuple(
                            item.model_copy(update={"fact_digest": new_digest})
                            if item.fact_digest == old_digest
                            else item
                            for item in structure.occurrences
                        ),
                    }
                ),
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )
    proof = select_primary_statement_scope(changed, cash_relations=True).cash_evidence[
        0
    ]
    assert isinstance(proof, StatementCashProvedV1)
    assert all(
        isinstance(item, StatementCashSupportedRelationV1)
        for item in proof.relations[:3]
    )
    assert next(
        item.value for item in proof.observations if item.concept == CHANGE
    ) == Decimal(999)


@pytest.mark.parametrize(
    "year,disposal,discontinued",
    [
        (2023, "not_specified", "not_specified"),
        (2024, "not_specified", "not_specified"),
        (2025, "not_specified", "including"),
        (2026, "not_specified", "including"),
    ],
)
def test_reported_change_keeps_its_exact_taxonomy_edition_meaning(
    year, disposal, discontinued
):
    scope = cash_concept_scope(f"http://fasb.org/us-gaap/{year}", CHANGE)
    assert isinstance(scope, StatementCashMeasureScopeV1)
    assert (scope.disposal_group, scope.discontinued_operations) == (
        disposal,
        discontinued,
    )


def test_old_qname_spelling_does_not_restore_removed_disposal_definition():
    older = cash_concept_scope(NAMESPACE, INCLUSIVE)
    newer = cash_concept_scope("http://fasb.org/us-gaap/2025", INCLUSIVE)
    assert isinstance(older, StatementCashMeasureScopeV1)
    assert isinstance(newer, StatementCashMeasureScopeV1)
    assert older.disposal_group == "including"
    assert newer.disposal_group == "not_specified"
    assert newer.discontinued_operations == "including"
    assert cash_concept_scope("http://fasb.org/us-gaap/2021", INCLUSIVE) is None
    assert cash_concept_scope("https://foreign.example/us-gaap/2024", INCLUSIVE) is None


@pytest.mark.parametrize("amount", ["25", "0"])
def test_an_untagged_monetary_row_cannot_be_used_as_missing_disclosure(
    tmp_path, amount
):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    last = surface.rows[-1]
    extra = last.model_copy(
        update={
            "row_index": last.row_index + 1,
            "row_path": last.row_path + "-extra",
            "cells": (
                last.cells[-1].model_copy(
                    update={
                        "cell_path": last.row_path + "-extra/td",
                        "text": amount,
                        "fact_digests": (),
                        "unmapped_text": (
                            (last.row_path + "-extra/td/text()", amount),
                        ),
                    }
                ),
            ),
        }
    )
    label = last.cells[0].model_copy(update={"cell_path": extra.row_path + "/label"})
    extra = extra.model_copy(update={"cells": (label, *extra.cells)})
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "surface_evidence": surface.model_copy(
                                update={"rows": (*surface.rows, extra)}
                            )
                        }
                    )
                }
            )
        }
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert all(selected.row(role).category != "selected" for role in CASH_ROWS)
    assert (
        "STATEMENT_CASH_UNTAGGED_MONETARY_CELL"
        in selected.row("net_change_in_cash").reason_codes
    )


def test_source_fact_omitted_from_surface_is_a_parser_failure(tmp_path):
    original = cash_original(tmp_path)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    fx_digest = next(
        sha256_digest(fact) for fact in original.report.facts if fact.concept == FX
    )
    changed_rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(update={"fact_digests": (), "unmapped_text": ()})
                    if fx_digest in cell.fact_digests
                    else cell
                    for cell in row.cells
                )
            }
        )
        for row in surface.rows
    )
    changed = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "statement_structure": structure.model_copy(
                        update={
                            "surface_evidence": surface.model_copy(
                                update={"rows": changed_rows}
                            )
                        }
                    )
                }
            )
        }
    )
    selected = select_primary_statement_scope(changed, cash_relations=True)
    assert selected.row("effect_of_exchange_rates_on_cash").category == "unsupported"
    assert (
        "STATEMENT_CASH_PARSER_OMISSION"
        in selected.row("effect_of_exchange_rates_on_cash").reason_codes
    )


def cash_projection(original, proof):
    template = request_for().facts[0]
    source = template.source.model_copy(
        update={
            "uri": original.source.uri,
            "content_hash": original.source.content_hash,
            "accession_number": original.source.accession_number,
            "available_at": original.source.available_at,
        }
    )
    observations = {item.observation_digest: item for item in proof.observations}
    evidence = []
    for row in proof.rows:
        if row.category != "selected":
            continue
        item = observations[row.selected_observation_digests[0]]
        identifier = "cash-test:" + row.row_id
        mapping = template.mapping.model_copy(
            update={
                "decision_id": "mapping:" + identifier,
                "source_concept": item.concept,
                "normalized_field": row.row_id,
            }
        )
        context = template.fact.context.model_copy(
            update={
                "concept_qname": item.concept,
                "context_id": item.context_id,
                "entity_scope": original.source.cik,
                "period_type": PeriodType.INSTANT
                if item.instant
                else PeriodType.DURATION,
                "start_date": item.period_start,
                "end_date": item.period_end,
                "instant": item.instant,
            }
        )
        fact = template.fact.model_copy(
            update={
                "fact_id": identifier,
                "issuer_id": original.source.cik,
                "concept": item.concept,
                "normalized_field": row.row_id,
                "value": item.value,
                "period_start": item.period_start,
                "period_end": item.period_end or item.instant,
                "instant": item.instant,
                "context": context,
                "available_at": source.available_at,
                "accession_number": source.accession_number,
                "mapping_decision_id": mapping.decision_id,
                "decimals": None if item.decimals == "INF" else int(item.decimals),
                "source": template.fact.source.model_copy(
                    update={
                        "source_url": source.uri,
                        "content_hash": source.content_hash,
                        "accession_number": source.accession_number,
                    }
                ),
            }
        )
        binding = bind_cash_fact((proof,), fact)
        assert binding is not None
        scope, reference = binding
        evidence.append(
            StatementFactEvidenceV1(
                fact=fact,
                mapping=mapping,
                source=source,
                snapshot_id="cash-snapshot",
                snapshot_manifest_digest="1" * 64,
                mapping_evidence_refs=(
                    ref("cash-parser-input").model_copy(
                        update={
                            "role": "sec-parser-input-v1",
                            "content_hash": original.source.parser_input_hash,
                        }
                    ),
                ),
                cash_scope=scope,
                cash_proof_ref=reference,
            )
        )
    scope = StatementScopeV1(
        issuer_id=original.source.cik,
        security_id=None,
        security_scope="issuer",
        entity_scope=original.source.cik,
        currency="USD",
        unit="iso4217:USD",
    )
    period = DurationStatementPeriodV1(
        period_start=proof.source.period_start, period_end=proof.source.period_end
    )
    return StatementProjectionInputV1(
        scope=scope,
        cutoff_at=original.decision_at,
        coverage_cutoff_at=original.decision_at,
        profile=annual_statement_profile(
            executable_digest=statement_executable_digest(),
            profile_id="us-gaap-nonfinancial-annual-v3",
        ),
        discovery_ref=ref("cash-discovery"),
        columns=(
            StatementAnnualColumnV1(
                fiscal_label="FY2025",
                period=period,
                original_accession=source.accession_number,
            ),
        ),
        source_outcomes=(
            StatementAvailableSourceV1(
                accession_number=source.accession_number,
                available_at=source.available_at,
                report_period_end=proof.source.period_end,
                outcome_ref=ref("cash-original"),
                fact_ids=tuple(item.fact.fact_id for item in evidence),
            ),
        ),
        facts=tuple(evidence),
        missing_evidence=tuple(
            StatementMissingEvidenceV1(
                row_id=row.row_id,
                period_id=statement_period_id(scope, period),
                missing=MissingValueV1(
                    status="missing",
                    reason="Not separately reported in the complete primary statement.",
                ),
                quality_status=QualityStatus.PROVISIONAL,
                issue_codes=row.reason_codes,
                evidence_refs=(ref("cash-original"),),
            )
            for row in proof.rows
            if row.category == "missing"
        ),
        cash_evidence=(proof,),
    )


@pytest.mark.parametrize(
    "inclusive,reported_fx,expected",
    [
        (True, True, ("passed", "passed", "passed")),
        (False, False, ("passed", "passed", "unresolved")),
        (False, True, ("passed", "unresolved", "unresolved")),
    ],
)
def test_v3_projection_preserves_applicable_relations_and_exact_precision(
    tmp_path, inclusive, reported_fx, expected
):
    original = cash_original(tmp_path, inclusive=inclusive, reported_fx=reported_fx)
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    request = cash_projection(original, proof)
    result = project_annual_statements(
        request, executable_digest=statement_executable_digest()
    )
    checks = [item for item in result.reconciliations if item.statement == "cash_flow"]
    assert tuple(check.status for check in checks[:3]) == expected
    assert all(
        check.tolerance == Decimal(0)
        for check in checks[:3]
        if check.status == "passed"
    )
    assert result.cash_evidence == (proof,)


@pytest.mark.parametrize(
    "row_id",
    [
        "cash_flow_beginning_balance",
        "cash_flow_ending_balance",
        "net_change_in_cash",
        "effect_of_exchange_rates_on_cash",
    ],
)
def test_current_mapping_authority_admits_exact_cash_observations(tmp_path, row_id):
    original = cash_original(tmp_path / "source")
    request, store, *_ = case(
        tmp_path / "mapping",
        report_changes={
            "facts": original.report.facts,
            "statement_structure": original.report.statement_structure,
        },
    )
    original = request.original
    profile = annual_statement_profile(
        executable_digest=statement_executable_digest(),
        profile_id="us-gaap-nonfinancial-annual-v3",
    )
    proposal = automatic_mapping_proposal(
        row_id,
        mapping_version=request.proposal.mapping_version,
        original=original,
        statement_profile=profile,
    )
    assert proposal is not None
    decision = evaluate(
        request.model_copy(
            update={
                "original": original,
                "proposal": proposal,
                "statement_profile": profile,
            }
        ),
        store,
    )
    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping.source_concept == proposal.source_concept
    assert len(decision.eligible_observation_digests) == 1


def test_distinct_annual_cash_definitions_use_disjoint_concept_bound_proposals(
    tmp_path,
):
    current = cash_original(tmp_path / "current")
    comparative = cash_original(tmp_path / "comparative", inclusive=False)
    structure = current.report.statement_structure
    previous_structure = comparative.report.statement_structure
    previous_digests = {
        sha256_digest(fact): fact.model_copy(
            update={
                "context_id": fact.context_id + "-prior",
                "period_start": fact.period_start.replace(
                    year=fact.period_start.year - 1
                )
                if fact.period_start
                else None,
                "period_end": fact.period_end.replace(year=fact.period_end.year - 1)
                if fact.period_end
                else None,
                "instant": fact.instant.replace(year=fact.instant.year - 1)
                if fact.instant
                else None,
            }
        )
        for fact in comparative.report.facts
        if fact.concept in {BALANCE, CHANGE, FX, *ACTIVITIES}
    }
    digest_map = {old: sha256_digest(new) for old, new in previous_digests.items()}
    offset = len(structure.surface_evidence.rows)
    previous_rows = tuple(
        row.model_copy(
            update={
                "row_path": row.row_path + "-prior",
                "row_index": row.row_index + offset,
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "cell_path": cell.cell_path + "-prior",
                            "colspan": 2 if not cell.fact_digests else 1,
                            "column_index": 0 if not cell.fact_digests else 2,
                            "fact_digests": tuple(
                                digest_map[digest] for digest in cell.fact_digests
                            ),
                        }
                    )
                    for cell in row.cells
                ),
            }
        )
        for row in previous_structure.surface_evidence.rows
    )
    previous_occurrences = tuple(
        item.model_copy(
            update={
                "fact_digest": digest_map[item.fact_digest],
                "context_id": previous_digests[item.fact_digest].context_id,
                "row_path": item.row_path + "-prior",
                "row_index": item.row_index + offset,
                "element_path": item.element_path + "-prior",
            }
        )
        for item in previous_structure.occurrences
        if item.fact_digest in digest_map
    )
    edges = {
        sha256_digest(edge): edge
        for edge in (*structure.relationships, *previous_structure.relationships)
    }
    combined = evaluate_original_issuer(
        current.report.model_copy(
            update={
                "facts": (*current.report.facts, *previous_digests.values()),
                "statement_structure": structure.model_copy(
                    update={
                        "relationships": tuple(edges.values()),
                        "concepts": (*structure.concepts, *previous_structure.concepts),
                        "occurrences": (*structure.occurrences, *previous_occurrences),
                        "surface_evidence": structure.surface_evidence.model_copy(
                            update={
                                "rows": (
                                    *structure.surface_evidence.rows,
                                    *previous_rows,
                                )
                            }
                        ),
                    }
                ),
            }
        ),
        source=current.source,
        decision_at=current.decision_at,
    )
    request, store, *_ = case(
        tmp_path / "authority",
        report_changes={
            "facts": combined.report.facts,
            "statement_structure": combined.report.statement_structure,
        },
    )
    profile = annual_statement_profile(
        executable_digest=statement_executable_digest(),
        profile_id="us-gaap-nonfinancial-annual-v3",
    )
    proposals = automatic_mapping_proposals(
        "cash_flow_ending_balance",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
        observed_only=True,
        statement_profile=profile,
    )
    assert {proposal.source_concept for proposal in proposals} == {BALANCE, INCLUSIVE}
    decisions = [
        evaluate(
            request.model_copy(
                update={"proposal": proposal, "statement_profile": profile}
            ),
            store,
        )
        for proposal in proposals
    ]
    assert [decision.status for decision in decisions] == ["approved", "approved"], [
        decision.reason_codes for decision in decisions
    ]
    scopes = [set(decision.eligible_observation_digests) for decision in decisions]
    assert all(len(scope) == 1 for scope in scopes)
    assert not scopes[0] & scopes[1]


def test_yearlike_untagged_cash_activity_is_not_a_period_header(tmp_path):
    original = cash_original(tmp_path, inclusive=False, reported_fx=False)
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    table = "/html/body/table[2]"
    template = next(row for row in surface.rows if row.table_path == table)
    path = table + "/other-cash-activity"
    contender = template.model_copy(
        update={
            "row_path": path,
            "row_index": 0,
            "cells": (
                template.cells[0].model_copy(
                    update={
                        "cell_path": path + "/label",
                        "column_index": 0,
                        "text": "Other cash activity",
                        "unmapped_text": (),
                        "fact_digests": (),
                        "nil_fact_digests": (),
                    }
                ),
                template.cells[1].model_copy(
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
                            if item.table_path == table and item.row_index is not None
                            else item
                            for item in structure.occurrences
                        ),
                        "surface_evidence": surface.model_copy(
                            update={
                                "rows": (
                                    contender,
                                    *(
                                        row.model_copy(
                                            update={"row_index": row.row_index + 1}
                                        )
                                        if row.table_path == table
                                        else row
                                        for row in surface.rows
                                    ),
                                )
                            }
                        ),
                    }
                )
            }
        ),
        source=original.source,
        decision_at=original.decision_at,
    )
    result = select_primary_statement_scope(changed, cash_relations=True)
    assert len(result.cash_evidence) == 1
    assert result.cash_evidence[0].status == "refused"
    assert all(result.row(row).category != "selected" for row in CASH_ROWS)
