from decimal import Decimal

import pytest

from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_equity import prove_balance_sheet_equity
from fundamental_service.statement_equity_contracts import StatementEquityProvedV1
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementConceptV1,
    XbrlStatementRelationshipV1,
    XbrlStatementRoleV1,
    XbrlStatementRowV1,
    XbrlStatementStructureV1,
    XbrlStatementSurfaceV1,
)
from test_automatic_mapping import case
from test_annual_statements import request_for, ref
from fundamental_service.statement_contracts import (
    StatementAnnualColumnV1,
    DurationStatementPeriodV1,
    StatementAvailableSourceV1,
    StatementFactEvidenceV1,
    StatementProjectionInputV1,
    StatementScopeV1,
)
from fundamental_service.statement_profiles import (
    annual_statement_profile,
    statement_executable_digest,
)
from fundamental_service.facts import MappingObservationScopeV1
from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.contracts import PeriodType

PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
CALCULATION = "http://www.xbrl.org/2003/arcrole/summation-item"
ROLE = "https://example.org/role/ConsolidatedBalanceSheets"
A = "us-gaap:Assets"
L = "us-gaap:Liabilities"
P = "us-gaap:StockholdersEquity"
N = "us-gaap:MinorityInterest"
T = "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount"
C = "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
G = "us-gaap:LiabilitiesAndStockholdersEquity"
D = "us-gaap:CommitmentsAndContingencies"


def original_for(
    tmp_path,
    *,
    inclusive=False,
    parent_only=False,
    mutation=None,
    precision="0",
    disclosure="",
):
    original = case(tmp_path)[0].original
    template = next(
        fact for fact in original.report.facts if fact.concept == "us-gaap:Revenues"
    ).model_copy(update={"namespace_uri": "http://fasb.org/us-gaap/2024"})
    instant = original.report_period_end
    amounts = {A: "100", L: "40", P: "55", N: "3", T: "2", G: "100", D: disclosure}
    if inclusive:
        amounts[C] = "58"
    if parent_only:
        amounts = {A: "95", L: "40", P: "55", G: "95", D: disclosure}
    concepts = [
        A,
        L,
        D,
        *([T] if T in amounts else []),
        P,
        *([N] if N in amounts else []),
        *([C] if C in amounts else []),
        G,
    ]
    observed = {
        concept: template.model_copy(
            update={
                "concept": concept,
                "value": amounts[concept],
                "period_start": None,
                "period_end": None,
                "instant": instant,
                "decimals": precision,
            }
        )
        for concept in concepts
    }
    root = [
        L,
        C if inclusive else P,
        *([] if parent_only or inclusive else [N]),
        *([] if parent_only else [T]),
        D,
    ]
    if mutation == "overlap":
        root.append(N)
    if mutation == "omitted_edge":
        root.remove(T)
    if mutation in {"imbalance", "material_imbalance"}:
        observed[A] = observed[A].model_copy(
            update={"value": "101" if mutation == "imbalance" else "110"}
        )
    changes = {
        "wrong_unit": {"unit": "iso4217:EUR"},
        "wrong_issuer": {"entity_identifier": "9999999999"},
        "foreign_namespace": {"namespace_uri": "https://foreign.example/gaap"},
        "dimension": {
            "dimensions": (("example:SegmentAxis", "example:SegmentMember"),)
        },
        "wrong_instant": {"instant": instant.replace(year=instant.year - 1)},
        "missing_precision": {"decimals": None},
        "nil_component": {"value": ""},
    }
    if mutation in changes:
        observed[T] = observed[T].model_copy(update=changes[mutation])
    remaining = tuple(fact for fact in original.report.facts if not fact.is_numeric)
    facts = (*remaining, *observed.values())
    namespace = template.namespace_uri

    def edge(parent, child, arcrole=PRESENTATION):
        return XbrlStatementRelationshipV1(
            arcrole=arcrole,
            role_uri=ROLE,
            from_concept=parent,
            from_namespace=namespace,
            to_concept=child,
            to_namespace=namespace,
            order=Decimal(1),
            weight=Decimal(1) if arcrole == CALCULATION else None,
            preferred_label=None,
            target_role=None,
            document_name="source.xml",
            document_hash="1" * 64,
        )

    relations = [
        edge("us-gaap:StatementOfFinancialPositionAbstract", concept)
        for concept in concepts
    ]
    relations.extend(edge(G, child, CALCULATION) for child in root)
    if inclusive:
        relations.extend((edge(C, P, CALCULATION), edge(C, N, CALCULATION)))
    occurrences = []
    rows = []
    for index, concept in enumerate(concepts):
        fact = observed[concept]
        digest = sha256_digest(fact)
        cell_digests = () if mutation == "missing_fact" and concept == T else (digest,)
        nils = (
            (digest,)
            if concept == D
            and not disclosure
            and mutation != "blank_disclosure"
            or concept == T
            and mutation == "nil_component"
            else ()
        )
        value = fact.value
        rows.append(
            XbrlStatementRowV1(
                document_name="source.htm",
                document_hash="2" * 64,
                table_path="/table",
                row_path=f"/table/tr[{index}]",
                row_index=index,
                cells=(
                    XbrlStatementCellV1(
                        cell_path=f"/table/tr[{index}]/td",
                        column_index=1,
                        colspan=1,
                        rowspan=1,
                        text=value,
                        unmapped_text=((f"/table/tr[{index}]/td/text()", value),)
                        if not cell_digests
                        else (),
                        fact_digests=cell_digests,
                        nil_fact_digests=nils,
                        hidden=False,
                        nested_table=False,
                    ),
                ),
            )
        )
        occurrences.append(
            XbrlFactOccurrenceV1(
                fact_digest=digest,
                concept=concept,
                context_id=fact.context_id,
                document_name="source.htm",
                document_hash="2" * 64,
                element_path=f"/table/tr[{index}]/td/fact",
                element_id=None,
                table_path="/table",
                row_path=f"/table/tr[{index}]",
                table_index=0,
                row_index=index,
                row_text=concept,
                hidden=False,
            )
        )
    occurrences.extend(
        XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name="source.htm",
            document_hash="2" * 64,
            element_path=f"/other/{index}",
            element_id=None,
            table_path=None,
            row_path=None,
            table_index=None,
            row_index=None,
            row_text="",
            hidden=False,
        )
        for index, fact in enumerate(remaining)
    )
    structure = XbrlStatementStructureV1(
        parser_input_hash=original.source.parser_input_hash,
        relationships=tuple(relations),
        roles=(
            XbrlStatementRoleV1(
                role_uri=ROLE, definitions=("Statement - Consolidated Balance Sheets",)
            ),
        ),
        concepts=tuple(
            XbrlStatementConceptV1(
                concept=concept,
                namespace=namespace,
                local_name=concept.split(":")[1],
                period_type="instant",
                balance="debit" if concept == A else "credit",
                is_abstract=False,
                is_monetary=True,
                type_qname="xbrli:monetaryItemType",
            )
            for concept in concepts
        ),
        occurrences=tuple(occurrences),
        surface_evidence=XbrlStatementSurfaceV1(
            parser_input_hash=original.source.parser_input_hash, rows=tuple(rows)
        ),
    )
    return evaluate_original_issuer(
        original.report.model_copy(
            update={"facts": facts, "statement_structure": structure}
        ),
        source=original.source,
        decision_at=original.decision_at,
    )


def prove(original):
    instant = next(
        fact.period_end
        for fact in original.report.facts
        if fact.concept == "dei:DocumentPeriodEndDate"
    )
    return prove_balance_sheet_equity(
        original, instant=instant, cutoff_at=original.decision_at
    )


@pytest.mark.parametrize("inclusive", [False, True])
def test_complete_disjoint_partition_retains_parent_and_temporary_definition(
    tmp_path, inclusive
):
    proof = prove(original_for(tmp_path, inclusive=inclusive))
    assert isinstance(proof, StatementEquityProvedV1), proof
    by_digest = {item.observation_digest: item for item in proof.observations}
    assert [
        (by_digest[term.observation_digest].concept, term.scopes)
        for term in proof.components
    ] == [
        (L, ("liabilities",)),
        (P, ("parent_permanent",)),
        (N, ("nci_permanent",)),
        (T, ("nci_temporary",)),
    ]
    assert next(
        item.value for item in proof.observations if item.concept == P
    ) == Decimal(55)
    assert proof.absent_reported_scopes == ("parent_temporary",)
    assert len(proof.excluded_nil_disclosures) == 1


def test_parent_only_control_records_reported_absence_without_numeric_zeros(tmp_path):
    proof = prove(original_for(tmp_path, parent_only=True))
    assert proof.status == "proved", proof
    assert set(proof.absent_reported_scopes) == {
        "nci_permanent",
        "parent_temporary",
        "nci_temporary",
    }
    assert {item.concept for item in proof.observations} == {A, L, P, G}


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong_unit",
        "wrong_issuer",
        "foreign_namespace",
        "wrong_instant",
        "dimension",
        "missing_precision",
        "nil_component",
        "missing_fact",
        "blank_disclosure",
        "omitted_edge",
    ],
)
def test_incomplete_or_wrong_source_evidence_refuses(tmp_path, mutation):
    proof = prove(original_for(tmp_path, mutation=mutation))
    assert proof.status == "refused", mutation
    assert proof.issue_codes


def test_inclusive_equity_and_its_nci_child_cannot_both_be_summands(tmp_path):
    proof = prove(original_for(tmp_path, inclusive=True, mutation="overlap"))
    assert proof.status == "refused"
    assert proof.issue_codes == ("STATEMENT_EQUITY_COMPONENT_OVERLAP",)


def test_scope_proof_does_not_invent_a_component_to_repair_imbalance(tmp_path):
    proof = prove(original_for(tmp_path, mutation="imbalance"))
    assert proof.status == "proved", proof
    values = {item.concept: item.value for item in proof.observations}
    assert values[A] - values[L] - values[P] - values[N] - values[T] == Decimal(1)


def projection_for(original, proof):
    template = request_for().facts[0]
    instant = proof.source.instant
    start = instant.replace(month=1, day=1)
    source = template.source.model_copy(
        update={
            "uri": original.source.uri,
            "content_hash": original.source.content_hash,
            "accession_number": original.source.accession_number,
            "available_at": original.source.available_at,
            "filed_at": original.source.available_at,
            "captured_at": original.source.captured_at,
            "publication_at": original.source.available_at,
        }
    )
    evidence = []
    for role, concept in (
        ("total_assets", A),
        ("total_liabilities", L),
        ("total_equity", P),
        ("liabilities_and_equity", G),
    ):
        item = next(item for item in proof.observations if item.concept == concept)
        identifier = "synthetic-equity:" + role
        mapping = template.mapping.model_copy(
            update={
                "decision_id": "mapping:" + identifier,
                "source_concept": concept,
                "normalized_field": role,
                "observation_scope": MappingObservationScopeV1(
                    issuer_id=proof.source.issuer_id,
                    accession_number=proof.source.accession_number,
                    raw_content_hash=proof.source.raw_content_hash,
                    parser_input_hash=proof.source.parser_input_hash,
                    parser_replay_digest=proof.source.parser_report_digest,
                    observation_digests=(item.observation_digest,),
                ),
            }
        )
        context = template.fact.context.model_copy(
            update={
                "concept_qname": concept,
                "period_type": PeriodType.INSTANT,
                "start_date": None,
                "end_date": None,
                "instant": instant,
                "context_id": item.context_id,
                "entity_scope": proof.source.issuer_id,
            }
        )
        fact = template.fact.model_copy(
            update={
                "fact_id": identifier,
                "issuer_id": proof.source.issuer_id,
                "concept": concept,
                "normalized_field": role,
                "value": item.value,
                "period_start": None,
                "period_end": instant,
                "instant": instant,
                "context": context,
                "source": template.fact.source.model_copy(
                    update={
                        "source_url": source.uri,
                        "content_hash": source.content_hash,
                        "accession_number": source.accession_number,
                        "available_at": source.available_at,
                    }
                ),
                "accession_number": source.accession_number,
                "available_at": source.available_at,
                "mapping_decision_id": mapping.decision_id,
                "decimals": None if item.decimals == "INF" else int(item.decimals),
            }
        )
        evidence.append(
            StatementFactEvidenceV1(
                fact=fact,
                mapping=mapping,
                source=source,
                snapshot_id="snapshot",
                snapshot_manifest_digest="1" * 64,
            )
        )
    return StatementProjectionInputV1(
        scope=StatementScopeV1(
            issuer_id=proof.source.issuer_id,
            security_id=None,
            security_scope="issuer",
            entity_scope=proof.source.issuer_id,
            currency="USD",
            unit="iso4217:USD",
        ),
        cutoff_at=original.decision_at,
        coverage_cutoff_at=original.decision_at,
        profile=annual_statement_profile(
            executable_digest=statement_executable_digest(),
            profile_id="us-gaap-nonfinancial-annual-v2",
        ),
        discovery_ref=ref("equity-discovery"),
        columns=(
            StatementAnnualColumnV1(
                fiscal_label="FY2025",
                period=DurationStatementPeriodV1(
                    period_start=start, period_end=instant
                ),
                original_accession=source.accession_number,
            ),
        ),
        source_outcomes=(
            StatementAvailableSourceV1(
                accession_number=source.accession_number,
                available_at=source.available_at,
                report_period_end=instant,
                outcome_ref=ref("equity-original"),
                fact_ids=tuple(item.fact.fact_id for item in evidence),
            ),
        ),
        facts=tuple(evidence),
        equity_evidence=(proof,),
    )


@pytest.mark.parametrize("imbalance", [False, True])
@pytest.mark.parametrize(
    "profile_id", ["us-gaap-nonfinancial-annual-v2", "us-gaap-nonfinancial-annual-v3"]
)
def test_projection_uses_complete_source_components_and_retains_parent_row(
    tmp_path, imbalance, profile_id
):
    original = original_for(tmp_path, mutation="imbalance" if imbalance else None)
    proof = prove(original)
    request = projection_for(original, proof)
    request = request.model_copy(
        update={
            "profile": annual_statement_profile(
                executable_digest=statement_executable_digest(), profile_id=profile_id
            )
        }
    )
    result = project_annual_statements(
        request, executable_digest=statement_executable_digest()
    )
    checks = [
        check
        for check in result.reconciliations
        if check.check_id == "assets_liabilities_equity"
    ]
    assert len(checks) == 1
    assert checks[0].difference == Decimal(1 if imbalance else 0)
    assert checks[0].status == ("rounding" if imbalance else "passed")
    parent = next(
        cell
        for table in result.tables
        for row in table.rows
        if row.definition.row_id == "total_equity"
        for cell in row.cells
    )
    assert parent.fact.value == Decimal(55)
    assert sum(len(table.rows) for table in result.tables) == 25
    assert result.quality_status != "verified"


def test_materially_wrong_complete_relation_remains_failed(tmp_path):
    original = original_for(tmp_path, mutation="material_imbalance")
    request = projection_for(original, prove(original))
    result = project_annual_statements(
        request, executable_digest=statement_executable_digest()
    )
    check = next(
        check
        for check in result.reconciliations
        if check.check_id == "assets_liabilities_equity"
    )
    assert check.status == "failed"
    assert check.difference == Decimal(10)
    assert check.tolerance == Decimal("2.5")
    assert check.issue_codes == ("STATEMENT_RECONCILIATION_DIFFERENCE",)
    assert result.quality_status == "abstain"


def test_current_profile_cannot_pass_with_only_the_old_equal_totals(tmp_path):
    original = original_for(tmp_path, parent_only=True)
    request = projection_for(original, prove(original)).model_copy(
        update={"equity_evidence": ()}
    )
    result = project_annual_statements(
        request, executable_digest=statement_executable_digest()
    )
    check = next(
        check
        for check in result.reconciliations
        if check.check_id == "assets_liabilities_equity"
    )
    assert check.status == "unresolved"
    assert check.issue_codes == ("STATEMENT_EQUITY_SOURCE_EVIDENCE_UNAVAILABLE",)
    assert result.quality_status == "abstain"


def test_external_component_in_a_different_amount_column_refuses(tmp_path):
    original = original_for(tmp_path)
    structure = original.report.statement_structure
    digest = next(
        sha256_digest(fact) for fact in original.report.facts if fact.concept == T
    )
    surface = structure.surface_evidence
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(update={"column_index": 2})
                    if digest in cell.fact_digests
                    else cell
                    for cell in row.cells
                )
            }
        )
        for row in surface.rows
    )
    changed = structure.model_copy(
        update={"surface_evidence": surface.model_copy(update={"rows": rows})}
    )
    proof = prove(
        evaluate_original_issuer(
            original.report.model_copy(update={"statement_structure": changed}),
            source=original.source,
            decision_at=original.decision_at,
        )
    )
    assert proof.status == "refused"
    assert proof.issue_codes == ("STATEMENT_EQUITY_COMPONENT_COLUMN_MISMATCH",)


@pytest.mark.parametrize("imbalance", [False, True])
def test_exact_source_anchor_precision_survives_canonical_inf_representation(
    tmp_path, imbalance
):
    original = original_for(
        tmp_path, precision="INF", mutation="material_imbalance" if imbalance else None
    )
    request = projection_for(original, prove(original))
    assert all(item.fact.decimals is None for item in request.facts)
    result = project_annual_statements(
        request, executable_digest=statement_executable_digest()
    )
    check = next(
        check
        for check in result.reconciliations
        if check.check_id == "assets_liabilities_equity"
    )
    assert check.difference == Decimal(10 if imbalance else 0)
    assert check.tolerance == Decimal(0)
    assert check.status == ("failed" if imbalance else "passed")
    if imbalance:
        assert result.quality_status == "abstain"


@pytest.mark.parametrize(
    "value,accepted", [("0", True), ("0.000", True), ("1", False), ("-1", False)]
)
def test_reported_numeric_disclosure_zero_is_retained_without_equity_scope(
    tmp_path, value, accepted
):
    proof = prove(original_for(tmp_path, disclosure=value))
    assert (proof.status == "proved") is accepted
    if accepted:
        assert not proof.excluded_nil_disclosures
        assert len(proof.reported_zero_disclosures) == 1
        witness = next(
            item
            for item in proof.observations
            if item.observation_digest == proof.reported_zero_disclosures[0]
        )
        assert witness.concept == D and witness.value == Decimal(0)
        assert witness.observation_digest not in {
            term.observation_digest for term in proof.components
        }
    else:
        assert proof.issue_codes == ("STATEMENT_EQUITY_NIL_DISCLOSURE_UNPROVEN",)


@pytest.mark.parametrize(
    "mutation",
    ["foreign", "unit", "dimension", "column", "conflict", "outside", "hidden"],
)
def test_numeric_zero_disclosure_requires_exact_primary_source_scope(
    tmp_path, mutation
):
    original = original_for(tmp_path, disclosure="0")
    structure = original.report.statement_structure
    surface = structure.surface_evidence
    fact = next(fact for fact in original.report.facts if fact.concept == D)
    before = sha256_digest(fact)
    changes = {
        "foreign": {"namespace_uri": "https://foreign.example/gaap"},
        "unit": {"unit": "iso4217:EUR"},
        "dimension": {"dimensions": (("example:Axis", "example:Member"),)},
        "conflict": {"value": "1"},
        "column": {},
        "outside": {},
        "hidden": {},
    }
    changed = fact.model_copy(update=changes[mutation])
    after = sha256_digest(changed)
    facts = tuple(changed if item is fact else item for item in original.report.facts)
    occurrences = tuple(
        item.model_copy(update={"fact_digest": after})
        if item.fact_digest == before
        else item
        for item in structure.occurrences
    )
    if mutation == "conflict":
        facts = (*original.report.facts, changed)
        occurrences = (
            *occurrences,
            next(item for item in structure.occurrences if item.fact_digest == before),
        )
    rows = tuple(
        row.model_copy(
            update={
                "row_index": 999
                if mutation == "outside"
                and any(before in cell.fact_digests for cell in row.cells)
                else row.row_index,
                "cells": tuple(
                    cell.model_copy(
                        update={
                            "hidden": mutation == "hidden"
                            and before in cell.fact_digests
                            or cell.hidden,
                            "column_index": 99
                            if mutation == "column" and before in cell.fact_digests
                            else cell.column_index,
                            "fact_digests": tuple(
                                after if digest == before else digest
                                for digest in cell.fact_digests
                            )
                            + (
                                (before,)
                                if mutation == "conflict"
                                and before in cell.fact_digests
                                else ()
                            ),
                        }
                    )
                    for cell in row.cells
                ),
            }
        )
        for row in surface.rows
    )
    structure = structure.model_copy(
        update={
            "occurrences": occurrences,
            "surface_evidence": surface.model_copy(update={"rows": rows}),
        }
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"facts": facts, "statement_structure": structure}
            )
        }
    )
    assert prove(original).status == "refused"


def test_equal_duplicate_reported_zero_disclosures_keep_one_source_witness(tmp_path):
    original = original_for(tmp_path, disclosure="0")
    structure = original.report.statement_structure
    fact = next(fact for fact in original.report.facts if fact.concept == D)
    duplicate = fact.model_copy(update={"context_id": fact.context_id + "-duplicate"})
    before, after = sha256_digest(fact), sha256_digest(duplicate)
    occurrence = next(
        item for item in structure.occurrences if item.fact_digest == before
    )
    surface = structure.surface_evidence
    rows = tuple(
        row.model_copy(
            update={
                "cells": tuple(
                    cell.model_copy(
                        update={"fact_digests": (*cell.fact_digests, after)}
                    )
                    if before in cell.fact_digests
                    else cell
                    for cell in row.cells
                )
            }
        )
        for row in surface.rows
    )
    structure = structure.model_copy(
        update={
            "occurrences": (
                *structure.occurrences,
                occurrence.model_copy(
                    update={"fact_digest": after, "context_id": duplicate.context_id}
                ),
            ),
            "surface_evidence": surface.model_copy(update={"rows": rows}),
        }
    )
    original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={
                    "facts": (*original.report.facts, duplicate),
                    "statement_structure": structure,
                }
            )
        }
    )
    proof = prove(original)
    assert proof.status == "proved"
    assert len(proof.reported_zero_disclosures) == 1
    assert proof.reported_zero_disclosures[0] in {before, after}
