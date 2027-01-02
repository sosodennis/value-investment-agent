"""Deterministic primary-statement selection from source-bound parser observations."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Literal

from pydantic import Field

from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest
from .statement_cash import prove_cash_period
from .statement_cash_contracts import (
    CASH_ROW_IDS,
    StatementCashEvidence,
    StatementCashProvedV2,
    StatementCashRefusedV1,
    StatementCashRefusedV2,
    is_cash_proved,
)
from .statement_profiles import statement_row_definitions
from .xbrl_precision import numeric_duplicate_issue, reported_sum_issue
from .xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementRelationshipV1,
    XbrlStatementRowV1,
    XbrlStatementStructureV1,
    statement_cell_columns,
    statement_period_header,
)

_PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
_CALCULATION = frozenset(
    {
        "http://www.xbrl.org/2003/arcrole/summation-item",
        "https://xbrl.org/2023/arcrole/summation-item",
    }
)
_SEGMENT_REPORTING = "us-gaap:SegmentReportingAbstract"
_SEGMENT_TEXT_BLOCKS = frozenset(
    {
        "us-gaap:SegmentReportingDisclosureTextBlock",
        "us-gaap:ScheduleOfSegmentReportingInformationBySegmentTextBlock",
    }
)
_STANDARD_TEXT_BLOCK_TYPES = frozenset(
    {
        "http://www.xbrl.org/dtr/type/non-numeric",
        "http://www.xbrl.org/dtr/type/2020-01-21",
        "http://www.xbrl.org/dtr/type/2022-03-31",
        "http://www.xbrl.org/dtr/type/2024-01-31",
    }
)
_GAAP = re.compile(r"http://(?:fasb\.org|xbrl\.us)/us-gaap/20[0-9]{2}(?:-01-31)?")
_STATEMENTS = {
    "income_statement": (
        "us-gaap:IncomeStatementAbstract",
        frozenset({"us-gaap:OperatingIncomeLoss", "us-gaap:NetIncomeLoss"}),
    ),
    "balance_sheet": (
        "us-gaap:StatementOfFinancialPositionAbstract",
        frozenset({"us-gaap:Assets", "us-gaap:LiabilitiesAndStockholdersEquity"}),
    ),
    "cash_flow": (
        "us-gaap:StatementOfCashFlowsAbstract",
        frozenset(
            {
                "us-gaap:NetCashProvidedByUsedInOperatingActivities",
                "us-gaap:NetCashProvidedByUsedInInvestingActivities",
                "us-gaap:NetCashProvidedByUsedInFinancingActivities",
            }
        ),
    ),
}
_CASH_BOUNDARIES = frozenset(
    {
        "cash_flow_beginning_balance",
        "cash_flow_ending_balance",
        "net_change_in_cash",
        "effect_of_exchange_rates_on_cash",
    }
)


class PrimaryPurposeExclusionV1(ReleaseModel):
    fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    owner_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    purpose: Literal["segment-disclosure-table"]
    role_uri: str = Field(min_length=1)
    document_name: str = Field(min_length=1)
    document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    table_path: str = Field(min_length=1)
    occurrence_path: str = Field(min_length=1)
    owner_document_name: str = Field(min_length=1)
    owner_document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    owner_occurrence_path: str = Field(min_length=1)


class PrimaryRowDecisionV1(ReleaseModel):
    row_id: str
    category: Literal[
        "selected", "missing", "unsupported", "semantic_conflict", "invalid"
    ]
    reason_codes: tuple[str, ...]
    source_concept: str | None = None
    role_uri: str | None = None
    table_index: int | None = None
    row_index: int | None = None
    selected_observation_digests: tuple[str, ...] = ()
    rejected_observations: tuple[tuple[str, str], ...] = ()
    context_ids: tuple[str, ...] = ()


class PrimaryStatementScopeDecisionV1(ReleaseModel):
    selection_policy: Literal[
        "source-structural-primary-rows-v1",
        "source-structural-primary-rows-v2",
    ] = "source-structural-primary-rows-v2"
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    structure_digest: str | None
    annual_periods: tuple[tuple[date, date], ...]
    us_gaap_namespace: str | None
    rows: tuple[PrimaryRowDecisionV1, ...]
    purpose_exclusions: tuple[PrimaryPurposeExclusionV1, ...] = ()
    cash_evidence: tuple[StatementCashEvidence, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )

    def row(self, row_id: str) -> PrimaryRowDecisionV1:
        return next(row for row in self.rows if row.row_id == row_id)


def _descendants(
    structure: XbrlStatementStructureV1, role: str, root: str, namespace: str
) -> set[str]:
    children: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for edge in structure.relationships:
        if edge.arcrole == _PRESENTATION and edge.role_uri == role:
            children.setdefault((edge.from_namespace, edge.from_concept), set()).add(
                (edge.to_namespace, edge.to_concept)
            )
    found: set[tuple[str, str]] = set()
    pending = [(namespace, root)]
    while pending:
        parent = pending.pop()
        if parent in found:
            continue
        found.add(parent)
        pending.extend(children.get(parent, ()))
    return {concept for uri, concept in found if uri == namespace}


def _segment_disclosure_roles(
    structure: XbrlStatementStructureV1, namespace: str
) -> frozenset[str]:
    roles = {item.role_uri: item for item in structure.roles}
    eligible: set[str] = set()
    for edge in structure.relationships:
        role = roles.get(edge.role_uri)
        if (
            edge.arcrole != _PRESENTATION
            or edge.from_namespace != namespace
            or edge.from_concept != _SEGMENT_REPORTING
            or edge.to_concept not in _SEGMENT_TEXT_BLOCKS
            or role is None
            or not any(
                "disclosure" in definition.lower() for definition in role.definitions
            )
        ):
            continue
        concept = next(
            (
                item
                for item in structure.concepts
                if item.namespace == edge.to_namespace
                and item.concept == edge.to_concept
            ),
            None,
        )
        if (
            concept is None
            or concept.type_namespace not in _STANDARD_TEXT_BLOCK_TYPES
            or concept.type_local_name != "textBlockItemType"
        ):
            continue
        eligible.add(edge.role_uri)
    return frozenset(eligible)


def _segment_note_owners(
    structure: XbrlStatementStructureV1,
    original: OriginalIssuerEvidenceV1,
    namespace: str,
    current_period: tuple[date, date],
    facts: dict[str, ParsedXbrlFactV1],
) -> tuple[PrimaryPurposeExclusionV1, ...]:
    root, anchors = _STATEMENTS["income_statement"]
    roles = _segment_disclosure_roles(structure, namespace)
    if not roles:
        return ()
    presentations: dict[str, set[str]] = {}
    for edge in structure.relationships:
        if (
            edge.arcrole == _PRESENTATION
            and edge.to_namespace == namespace
            and edge.to_concept in _SEGMENT_TEXT_BLOCKS
        ):
            presentations.setdefault(edge.to_concept, set()).add(edge.role_uri)
    owner_roles = {
        concept: role_set
        for concept, role_set in presentations.items()
        if role_set and role_set <= roles
    }
    owner_facts = {
        (
            item.document_name,
            item.document_hash,
            item.element_path,
            item.fact_digest,
        ): facts[item.fact_digest]
        for item in structure.occurrences
        if item.concept in _SEGMENT_TEXT_BLOCKS
    }
    owner_locations = {
        (item.document_name, item.document_hash, item.element_path): item
        for item in structure.occurrences
        if item.concept in _SEGMENT_TEXT_BLOCKS
    }
    candidates: dict[tuple[str, str, str], list[XbrlFactOccurrenceV1]] = {}
    for occurrence in structure.occurrences:
        source_fact = facts[occurrence.fact_digest]
        if (
            source_fact.concept not in anchors
            or occurrence.table_path is None
            or (source_fact.period_start, source_fact.period_end) != current_period
            or primary_monetary_fact_issue(source_fact, original, namespace) is not None
        ):
            continue
        candidates.setdefault(
            (
                occurrence.document_name,
                occurrence.document_hash,
                occurrence.table_path,
            ),
            [],
        ).append(occurrence)

    exclusions: dict[tuple[str, str, str], tuple[PrimaryPurposeExclusionV1, ...]] = {}
    for (document, document_hash, table_path), occurrences in candidates.items():
        if {facts[item.fact_digest].concept for item in occurrences} != anchors:
            continue
        table_evidence: dict[
            tuple[str, str, str], tuple[PrimaryPurposeExclusionV1, ...]
        ] = {}
        for occurrence in occurrences:
            assert occurrence.table_path is not None
            source_fact = facts[occurrence.fact_digest]
            owners = occurrence.logical_text_block_owners
            if occurrence.hidden or not owners:
                table_evidence = {}
                break
            evidence: list[PrimaryPurposeExclusionV1] = []
            for owner in owners:
                owner_fact = owner_facts.get(
                    (
                        owner.document_name,
                        owner.document_hash,
                        owner.element_path,
                        owner.fact_digest,
                    )
                )
                owner_location = owner_locations.get(
                    (owner.document_name, owner.document_hash, owner.element_path)
                )
                compatible_roles = owner_roles.get(owner.concept)
                if (
                    owner_fact is None
                    or owner_location is None
                    or owner_location.hidden
                    or not compatible_roles
                    or owner.namespace != namespace
                    or owner.type_namespace not in _STANDARD_TEXT_BLOCK_TYPES
                    or owner.type_local_name != "textBlockItemType"
                    or not owner.continuation_complete
                    or owner.context_id != source_fact.context_id
                    or owner_fact.concept != owner.concept
                    or owner_fact.namespace_uri != owner.namespace
                    or owner_fact.context_id != owner.context_id
                    or owner_fact.unit is not None
                    or owner_fact.is_numeric
                    or owner_fact.dimensions
                    or owner_fact.period_start != current_period[0]
                    or owner_fact.period_end != current_period[1]
                    or owner_fact.entity_scheme != source_fact.entity_scheme
                    or owner_fact.entity_identifier != source_fact.entity_identifier
                ):
                    evidence = []
                    break
                evidence.extend(
                    PrimaryPurposeExclusionV1(
                        fact_digest=occurrence.fact_digest,
                        owner_fact_digest=owner.fact_digest,
                        purpose="segment-disclosure-table",
                        role_uri=role_uri,
                        document_name=occurrence.document_name,
                        document_hash=occurrence.document_hash,
                        table_path=occurrence.table_path,
                        occurrence_path=occurrence.element_path,
                        owner_document_name=owner.document_name,
                        owner_document_hash=owner.document_hash,
                        owner_occurrence_path=owner.element_path,
                    )
                    for role_uri in sorted(compatible_roles)
                )
            if not evidence:
                table_evidence = {}
                break
            table_evidence[
                (
                    occurrence.document_name,
                    occurrence.document_hash,
                    occurrence.element_path,
                )
            ] = tuple(evidence)
        if len(table_evidence) == len(occurrences):
            exclusions.update(table_evidence)
    return tuple(proof for key in sorted(exclusions) for proof in exclusions[key])


def primary_monetary_fact_issue(
    fact: ParsedXbrlFactV1, original: OriginalIssuerEvidenceV1, namespace: str | None
) -> str | None:
    if namespace is not None and fact.namespace_uri != namespace:
        return "MAPPING_NAMESPACE_UNSUPPORTED"
    if fact.entity_scheme != "http://www.sec.gov/CIK" or (
        fact.entity_identifier or ""
    ).lstrip("0") != original.source.cik.lstrip("0"):
        return "MAPPING_ISSUER_MISMATCH"
    if fact.dimensions or fact.consolidation_scope != "consolidated":
        return "MAPPING_SCOPE_UNSUPPORTED"
    return _monetary_amount_issue(fact)


def _monetary_amount_issue(fact: ParsedXbrlFactV1) -> str | None:
    if not fact.is_numeric or fact.unit != "iso4217:USD":
        return "MAPPING_UNIT_UNSUPPORTED"
    try:
        if not Decimal(fact.value).is_finite():
            return "MAPPING_VALUE_INVALID"
    except InvalidOperation:
        return "MAPPING_VALUE_INVALID"
    if (
        fact.decimals != "INF"
        and re.fullmatch(r"-?[0-9]+", fact.decimals or "") is None
    ):
        return "MAPPING_PRECISION_UNAVAILABLE"
    return None


def primary_statement_table(
    structure: XbrlStatementStructureV1,
    facts: dict[str, ParsedXbrlFactV1],
    original: OriginalIssuerEvidenceV1,
    namespace: str,
    statement: str,
    current_period: tuple[date, date],
    purpose_exclusions: tuple[PrimaryPurposeExclusionV1, ...] = (),
) -> tuple[str, str, str, set[str]] | None:
    root, anchors = _STATEMENTS[statement]
    choices: dict[tuple[str, str, str], set[str]] = {}
    excluded_note_occurrences = (
        {
            (item.document_name, item.document_hash, item.occurrence_path)
            for item in purpose_exclusions
        }
        if statement == "income_statement"
        else set()
    )
    for role in structure.roles:
        definitions = " ".join(role.definitions).lower()
        if (
            "statement" not in definitions
            or re.search(
                r"\b(parent|separate|standalone|unconsolidated)\b|\b(company|registrant)[ -]only\b",
                definitions,
            )
            or any(
                word in definitions
                for word in ("detail", "parenthetical", "schedule", "note")
            )
        ):
            continue
        descendants = _descendants(structure, role.role_uri, root, namespace)
        if not anchors <= descendants:
            continue
        tables: dict[tuple[str, str], set[str]] = {}
        for occurrence in structure.occurrences:
            fact = facts[occurrence.fact_digest]
            if (
                occurrence.hidden
                or occurrence.table_path is None
                or fact.concept not in anchors
                or (
                    occurrence.document_name,
                    occurrence.document_hash,
                    occurrence.element_path,
                )
                in excluded_note_occurrences
            ):
                continue
            if primary_monetary_fact_issue(fact, original, namespace) is not None:
                continue
            if statement == "balance_sheet":
                matches = fact.instant == current_period[1]
            else:
                matches = (fact.period_start, fact.period_end) == current_period
            if matches:
                tables.setdefault(
                    (occurrence.document_name, occurrence.table_path), set()
                ).add(fact.concept)
        for (document, table), observed in tables.items():
            if anchors <= observed:
                choices[(role.role_uri, document, table)] = descendants
    if len(choices) != 1:
        return None
    (role_uri, document, table), descendants = next(iter(choices.items()))
    return role_uri, document, table, descendants


_Concept = tuple[str, str]
_OPERATING = "us-gaap:OperatingIncomeLoss"
_GROSS = "us-gaap:GrossProfit"
_COSTS = "us-gaap:CostsAndExpenses"
_REVENUE_NAMESPACES = frozenset(
    [f"http://fasb.org/us-gaap/{year}" for year in range(2022, 2027)]
    + [f"http://fasb.org/us-gaap/{year}-01-31" for year in (2020, 2021)]
)


class _RevenueSpecification(Enum):
    GROSS_PROFIT = "gross-profit-bridge"
    DIRECT_COSTS = "direct-costs-and-expenses"


class _RevenueUnproved(ValueError):
    def __init__(
        self,
        code: str,
        *,
        category: Literal[
            "unsupported", "semantic_conflict", "invalid"
        ] = "unsupported",
        observation: str | None = None,
    ) -> None:
        self.code, self.category = code, category
        self.rejected = ((observation, code),) if observation is not None else ()


@dataclass(frozen=True)
class _RevenueNetwork:
    specification: _RevenueSpecification
    children: Mapping[_Concept, tuple[tuple[_Concept, Decimal], ...]]
    covered: frozenset[_Concept]


@dataclass(frozen=True)
class _RevenueSource:
    original: OriginalIssuerEvidenceV1
    structure: XbrlStatementStructureV1
    namespace: str
    role: str
    facts: Mapping[str, ParsedXbrlFactV1]
    occurrences: tuple[XbrlFactOccurrenceV1, ...]
    rows: tuple[XbrlStatementRowV1, ...]
    columns: Mapping[str, int]
    presentation: tuple[XbrlStatementRelationshipV1, ...]


def _source_path(
    edges: tuple[XbrlStatementRelationshipV1, ...],
    root: _Concept,
    target: _Concept,
) -> bool:
    pending, seen = [root], set()
    children: dict[_Concept, set[_Concept]] = {}
    for edge in edges:
        if edge.target_role is None:
            children.setdefault((edge.from_namespace, edge.from_concept), set()).add(
                (edge.to_namespace, edge.to_concept)
            )
    while pending:
        item = pending.pop()
        if item == target:
            return True
        if item not in seen:
            seen.add(item)
            pending.extend(children.get(item, ()))
    return False


def _revenue_networks(
    source: _RevenueSource, revenue: str
) -> tuple[_RevenueNetwork, ...]:
    namespace, structure = source.namespace, source.structure
    operating, gross, costs, selected = (
        (namespace, concept) for concept in (_OPERATING, _GROSS, _COSTS, revenue)
    )
    metadata = {(item.namespace, item.concept): item for item in structure.concepts}
    calculations = tuple(
        edge
        for edge in structure.relationships
        if edge.role_uri == source.role and edge.arcrole in _CALCULATION
    )
    networks = []
    for arcrole in sorted({edge.arcrole for edge in calculations}):
        graph: dict[_Concept, list[tuple[_Concept, Decimal]]] = {}
        for edge in calculations:
            if edge.arcrole != arcrole:
                continue
            if edge.weight is None or edge.target_role is not None:
                raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED")
            graph.setdefault((edge.from_namespace, edge.from_concept), []).append(
                ((edge.to_namespace, edge.to_concept), edge.weight)
            )
        operating_children = graph.get(operating, [])
        claims = tuple(
            specification
            for specification, applicable in (
                (
                    _RevenueSpecification.GROSS_PROFIT,
                    gross in graph or any(k == gross for k, _ in operating_children),
                ),
                (
                    _RevenueSpecification.DIRECT_COSTS,
                    any(k in {selected, costs} for k, _ in operating_children),
                ),
            )
            if applicable
        )
        if len(claims) > 1:
            raise _RevenueUnproved(
                "MAPPING_PRIMARY_REVENUE_REPRESENTATION_CONFLICT",
                category="semantic_conflict",
            )
        if not claims:
            raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED")
        specification = claims[0]
        if specification is _RevenueSpecification.DIRECT_COSTS:
            valid = len(operating_children) == 2 and set(operating_children) == {
                (selected, Decimal(1)),
                (costs, Decimal(-1)),
            }
        else:
            gross_children = graph.get(gross, [])
            valid = (
                len(gross_children) == 2
                and (selected, Decimal(1)) in gross_children
                and any(
                    key[0] == namespace
                    and key[1]
                    in {"us-gaap:CostOfRevenue", "us-gaap:CostOfGoodsAndServicesSold"}
                    and weight == -1
                    for key, weight in gross_children
                )
                and len(operating_children) >= 2
                and [item for item in operating_children if item[1] > 0]
                == [(gross, Decimal(1))]
                and all(
                    weight in {Decimal(-1), Decimal(1)}
                    for _, weight in operating_children
                )
            )
        if not valid:
            raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED")
        covered: set[_Concept] = set()

        def visit(key: _Concept, *, expense: bool) -> None:
            if key in covered:
                raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_DUPLICATE_CONTRIBUTOR")
            covered.add(key)
            concept = metadata.get(key)
            if (
                concept is None
                or not concept.is_monetary
                or concept.period_type != "duration"
            ):
                raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_CONCEPT_UNRESOLVED")
            if key not in {operating, gross} and (
                concept.balance != ("debit" if expense else "credit")
                or not expense
                and key[0] != namespace
            ):
                raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_CONCEPT_UNRESOLVED")
            if not _source_path(
                source.presentation, (namespace, "us-gaap:IncomeStatementAbstract"), key
            ):
                raise _RevenueUnproved(
                    "MAPPING_PRIMARY_REVENUE_PRESENTATION_UNRESOLVED"
                )
            children = graph.get(key, [])
            if len({child for child, _ in children}) != len(children):
                raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_DUPLICATE_CONTRIBUTOR")
            for child, weight in children:
                if key not in {operating, gross} and weight != 1:
                    raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED")
                visit(
                    child, expense=weight < 0 if key in {operating, gross} else expense
                )

        visit(operating, expense=False)
        networks.append(
            _RevenueNetwork(
                specification,
                {key: tuple(value) for key, value in graph.items() if key in covered},
                frozenset(covered),
            )
        )
    if not networks:
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED")
    if len({(network.specification, network.covered) for network in networks}) != 1:
        raise _RevenueUnproved(
            "MAPPING_PRIMARY_REVENUE_REPRESENTATION_CONFLICT",
            category="semantic_conflict",
        )
    return tuple(networks)


def _revenue_dimension_detail(
    source: _RevenueSource,
    fact: ParsedXbrlFactV1,
    occurrence: XbrlFactOccurrenceV1,
    totals: Mapping[_Concept, tuple[XbrlFactOccurrenceV1, ...]],
) -> bool:
    key = (fact.namespace_uri or "", fact.concept)
    matches = totals.get(key, ())
    if (
        len(fact.dimensions) != 1
        or not matches
        or occurrence.row_index is None
        or any(
            item.row_index is None or item.row_index <= occurrence.row_index
            for item in matches
        )
    ):
        return False
    axis, member = fact.dimensions[0]
    if axis != "srt:ProductOrServiceAxis":
        return False
    names = {
        name: {
            (item.namespace, item.concept)
            for item in source.structure.concepts
            if item.concept == name
        }
        for name in (axis, member)
    }
    if any(len(keys) != 1 for keys in names.values()):
        return False
    axis_key, member_key = next(iter(names[axis])), next(iter(names[member]))
    if fact.dimension_namespace_uris != ((axis, axis_key[0], member_key[0]),):
        return False
    if axis_key[0] != source.namespace.replace("/us-gaap/", "/srt/"):
        return False
    if not _source_path(
        source.presentation,
        (source.namespace, "us-gaap:IncomeStatementAbstract"),
        axis_key,
    ):
        return False
    domain_edges = tuple(
        edge
        for edge in source.structure.relationships
        if edge.role_uri == source.role
        and edge.arcrole == "http://xbrl.org/int/dim/arcrole/dimension-domain"
    )
    member_edges = tuple(
        edge
        for edge in source.structure.relationships
        if edge.role_uri == source.role
        and edge.arcrole == "http://xbrl.org/int/dim/arcrole/domain-member"
    )
    return any(
        (edge.from_namespace, edge.from_concept) == axis_key
        and edge.target_role is None
        and _source_path(member_edges, (edge.to_namespace, edge.to_concept), member_key)
        and _source_path(
            source.presentation, axis_key, (edge.to_namespace, edge.to_concept)
        )
        and _source_path(
            source.presentation, (edge.to_namespace, edge.to_concept), member_key
        )
        for edge in domain_edges
    )


def _check_revenue_period(
    source: _RevenueSource,
    revenue: str,
    period: tuple[date, date],
    networks: tuple[_RevenueNetwork, ...],
) -> None:
    current = tuple(
        item
        for item in source.occurrences
        if (
            source.facts[item.fact_digest].period_start,
            source.facts[item.fact_digest].period_end,
        )
        == period
    )
    operating_rows = {item.row_index for item in current if item.concept == _OPERATING}
    if len(operating_rows) != 1 or None in operating_rows:
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_OPERATING_ROW_UNRESOLVED")
    operating_row = next(iter(operating_rows))
    assert operating_row is not None
    cells: dict[
        tuple[str, str | None], tuple[XbrlStatementRowV1, XbrlStatementCellV1]
    ] = {
        (digest, row.row_path): (row, cell)
        for row in source.rows
        for cell in row.cells
        if not cell.hidden
        for digest in cell.fact_digests
    }
    if any(
        (item.fact_digest, item.row_path) not in cells
        or cells[item.fact_digest, item.row_path][0].row_index != item.row_index
        or cells[item.fact_digest, item.row_path][0].document_hash != item.document_hash
        for item in source.occurrences
    ):
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_PARSER_OMISSION")
    anchors = [
        cells[item.fact_digest, item.row_path][1]
        for item in current
        if item.concept in {revenue, _OPERATING}
        and not source.facts[item.fact_digest].dimensions
    ]
    if not anchors:
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_AMOUNT_COLUMN_UNRESOLVED")
    lower = max(source.columns[cell.cell_path] for cell in anchors)
    upper = min(source.columns[cell.cell_path] + cell.colspan for cell in anchors)
    if lower >= upper:
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_AMOUNT_COLUMN_UNRESOLVED")
    totals: dict[_Concept, tuple[XbrlFactOccurrenceV1, ...]] = {}
    for item in current:
        candidate = source.facts[item.fact_digest]
        if not candidate.dimensions:
            key = (candidate.namespace_uri or "", candidate.concept)
            totals[key] = (*totals.get(key, ()), item)
    first_amount = min(item.row_index for item in current if item.row_index is not None)
    period_ends = {
        fact.period_end
        for fact in source.facts.values()
        if fact.concept == revenue and fact.period_end is not None
    }
    covered = networks[0].covered
    observed: dict[_Concept, dict[str, ParsedXbrlFactV1]] = {}
    occurrences = {
        (item.fact_digest, item.row_path): item for item in source.occurrences
    }
    for row in source.rows:
        if row.row_index > operating_row:
            continue
        for cell in row.cells:
            if (
                cell.hidden
                or source.columns[cell.cell_path] >= upper
                or source.columns[cell.cell_path] + cell.colspan <= lower
            ):
                continue
            untagged = any(
                re.search(r"\d|[—–−-]", text) for _, text in cell.unmapped_text
            )
            if (
                not cell.fact_digests
                and row.row_index < first_amount
                and statement_period_header(cell, row, period_ends)
            ):
                continue
            if cell.nested_table or cell.nil_fact_digests or untagged:
                raise _RevenueUnproved(
                    "MAPPING_PRIMARY_REVENUE_UNCOVERED_MONETARY_CELL"
                )
            for digest in cell.fact_digests:
                fact = source.facts.get(digest)
                occurrence = occurrences.get((digest, row.row_path))
                if fact is None or occurrence is None:
                    raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_PARSER_OMISSION")
                key = (fact.namespace_uri or "", fact.concept)
                issue = primary_monetary_fact_issue(
                    fact,
                    source.original,
                    source.namespace if fact.concept.startswith("us-gaap:") else None,
                )
                detail = (
                    issue == "MAPPING_SCOPE_UNSUPPORTED"
                    and _revenue_dimension_detail(source, fact, occurrence, totals)
                )
                if detail:
                    issue = _monetary_amount_issue(fact)
                if (
                    issue is not None
                    or (fact.period_start, fact.period_end) != period
                    or fact.instant is not None
                ):
                    raise _RevenueUnproved(
                        issue or "MAPPING_PERIOD_UNSUPPORTED",
                        category="invalid",
                        observation=digest,
                    )
                if key not in covered:
                    raise _RevenueUnproved(
                        "MAPPING_PRIMARY_REVENUE_UNCOVERED_MONETARY_ROW",
                        observation=digest,
                    )
                if not detail:
                    observed.setdefault(key, {})[digest] = fact
    if set(observed) != covered:
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_CONTRIBUTOR_UNAVAILABLE")
    chosen: dict[_Concept, ParsedXbrlFactV1] = {}
    for key, values in observed.items():
        issue = numeric_duplicate_issue(
            (
                Decimal(fact.value),
                None if fact.decimals == "INF" else int(fact.decimals or "0"),
            )
            for fact in values.values()
        )
        if issue is not None:
            raise _RevenueUnproved(issue, category="semantic_conflict")
        chosen[key] = max(
            values.values(),
            key=lambda fact: (
                Decimal("Infinity")
                if fact.decimals == "INF"
                else Decimal(fact.decimals or "0"),
                sha256_digest(fact),
            ),
        )
    for network in networks:
        for parent, children in network.children.items():
            if not children:
                continue
            terms = [
                (chosen[parent], Decimal(1)),
                *((chosen[child], -weight) for child, weight in children),
            ]
            issue = reported_sum_issue(
                (Decimal(fact.value), fact.decimals or "", weight)
                for fact, weight in terms
            )
            if issue is not None:
                raise _RevenueUnproved(issue, category="invalid")


def _prove_primary_revenue(
    original: OriginalIssuerEvidenceV1,
    choice: tuple[str, str, str, set[str]],
    concept: str,
    occurrences: tuple[XbrlFactOccurrenceV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
    namespace: str,
    eligible: tuple[XbrlFactOccurrenceV1, ...],
) -> None:
    structure = original.report.statement_structure
    assert structure is not None
    surface = structure.surface_evidence
    if (
        namespace not in _REVENUE_NAMESPACES
        or concept == "us-gaap:SalesRevenueNet"
        and not namespace.endswith("2020-01-31")
    ):
        raise _RevenueUnproved("MAPPING_NAMESPACE_UNSUPPORTED")
    if (
        surface is None
        or surface.parser_input_hash != original.source.parser_input_hash
    ):
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_SURFACE_UNAVAILABLE")
    role, document, table, _ = choice
    rows = tuple(
        row
        for row in surface.rows
        if row.document_name == document and row.table_path == table
    )
    if (
        not rows
        or len({row.row_path for row in rows}) != len(rows)
        or len({row.row_index for row in rows}) != len(rows)
        or any(row.document_hash != original.source.parser_input_hash for row in rows)
    ):
        raise _RevenueUnproved("MAPPING_PRIMARY_REVENUE_SURFACE_UNAVAILABLE")
    source = _RevenueSource(
        original,
        structure,
        namespace,
        role,
        facts,
        occurrences,
        rows,
        statement_cell_columns(rows),
        tuple(
            edge
            for edge in structure.relationships
            if edge.role_uri == role and edge.arcrole == _PRESENTATION
        ),
    )
    networks = _revenue_networks(source, concept)
    periods = {
        (facts[item.fact_digest].period_start, facts[item.fact_digest].period_end)
        for item in eligible
    }
    for start, end in sorted(periods):
        assert start is not None and end is not None
        _check_revenue_period(source, concept, (start, end), networks)


def _cash_primary_row(
    row_id: str,
    cash_evidence: tuple[StatementCashEvidence, ...],
    facts: dict[str, ParsedXbrlFactV1],
    structure: XbrlStatementStructureV1,
    choice: tuple[str, str, str, set[str]] | None,
) -> PrimaryRowDecisionV1:
    roles = {proof.role_uri for proof in cash_evidence if is_cash_proved(proof)}
    role = (
        choice[0]
        if choice is not None
        else next(iter(roles))
        if len(roles) == 1
        else None
    )
    selected_ordinals = {
        binding.structure_ordinal
        for proof in cash_evidence
        if isinstance(proof, StatementCashProvedV2)
        for placement in proof.placements
        if placement.cash_row_id == row_id
        for binding in placement.occurrence_bindings
        if binding.observation_digest is not None
    }
    occurrences = tuple(
        item
        for ordinal, item in enumerate(structure.occurrences)
        if ordinal in selected_ordinals
        or (
            not selected_ordinals
            and choice is not None
            and not item.hidden
            and item.document_name == choice[1]
            and item.table_path == choice[2]
        )
    )
    decisions = [proof for proof in cash_evidence if is_cash_proved(proof)]
    selected = {
        digest
        for proof in decisions
        for row in proof.rows
        if row.row_id == row_id
        for digest in row.selected_observation_digests
    }
    dispositions = [
        row for proof in decisions for row in proof.rows if row.row_id == row_id
    ]
    reasons = tuple(
        sorted(
            {
                code
                for proof in cash_evidence
                if isinstance(proof, (StatementCashRefusedV1, StatementCashRefusedV2))
                for code in proof.issue_codes
            }
            | {code for row in dispositions for code in row.reason_codes}
        )
    )
    concepts = {facts[digest].concept for digest in selected}
    cash_category: Literal[
        "selected", "missing", "unsupported", "semantic_conflict", "invalid"
    ] = (
        "selected"
        if selected
        else (
            "missing"
            if dispositions and all(row.category == "missing" for row in dispositions)
            else "unsupported"
        )
    )
    locations = [item for item in occurrences if item.fact_digest in selected]
    return PrimaryRowDecisionV1(
        row_id=row_id,
        category=cash_category,
        reason_codes=()
        if selected
        else reasons or ("MAPPING_PRIMARY_CASH_SCOPE_UNRESOLVED",),
        source_concept=next(iter(concepts)) if len(concepts) == 1 else None,
        role_uri=role,
        table_index=locations[0].table_index if locations else None,
        row_index=locations[0].row_index if locations else None,
        selected_observation_digests=tuple(sorted(selected)),
        rejected_observations=tuple(
            sorted(
                {
                    (item.observation_digest, item.reason_code)
                    for row in dispositions
                    for item in row.rejected
                    if item.observation_digest is not None
                }
            )
        ),
        context_ids=tuple(sorted({facts[digest].context_id for digest in selected})),
    )


def select_primary_statement_scope(
    original: OriginalIssuerEvidenceV1,
    *,
    cash_relations: bool = False,
    cash_policy: Literal[
        "source-primary-cash-relations-v1", "source-primary-cash-relations-v2"
    ] = "source-primary-cash-relations-v1",
) -> PrimaryStatementScopeDecisionV1:
    structure = original.report.statement_structure
    definitions = statement_row_definitions()
    namespaces = {
        fact.namespace_uri
        for fact in original.report.facts
        if _GAAP.fullmatch(fact.namespace_uri or "")
    }
    periods = {
        (fact.period_start, fact.period_end)
        for fact in original.report.facts
        if fact.concept == "dei:DocumentPeriodEndDate"
        and fact.period_start is not None
        and fact.period_end is not None
    }
    namespace = next(iter(namespaces)) if len(namespaces) == 1 else None
    current_period = next(iter(periods)) if len(periods) == 1 else None
    facts = {sha256_digest(fact): fact for fact in original.report.facts}
    invalid = (
        original.status != "matched"
        or structure is None
        or namespace is None
        or current_period is None
        or original.source.parser_input_hash != original.report.source_content_hash
        or structure.parser_input_hash != original.source.parser_input_hash
        or Counter(occurrence.fact_digest for occurrence in structure.occurrences)
        != Counter(sha256_digest(fact) for fact in original.report.facts)
        or any(
            (
                edge.from_concept.startswith("us-gaap:")
                and edge.from_namespace != namespace
            )
            or (
                edge.to_concept.startswith("us-gaap:")
                and edge.to_namespace != namespace
            )
            for edge in structure.relationships
        )
    )
    table_choices: dict[str, tuple[str, str, str, set[str]] | None] = {}
    purpose_exclusions: tuple[PrimaryPurposeExclusionV1, ...] = ()
    if not invalid:
        assert (
            structure is not None
            and namespace is not None
            and current_period is not None
        )
        purpose_exclusions = _segment_note_owners(
            structure, original, namespace, current_period, facts
        )
        table_choices = {
            statement: primary_statement_table(
                structure,
                facts,
                original,
                namespace,
                statement,
                current_period,
                purpose_exclusions,
            )
            for statement in _STATEMENTS
        }
    cash_evidence: tuple[StatementCashEvidence, ...] = ()
    cash_choice = table_choices.get("cash_flow")
    if (
        cash_relations
        and not invalid
        and namespace is not None
        and (
            cash_choice is not None or cash_policy == "source-primary-cash-relations-v2"
        )
    ):
        activity_periods = [
            {
                (fact.period_start, fact.period_end)
                for fact in facts.values()
                if fact.concept == concept
                and fact.period_start is not None
                and fact.period_end is not None
                and 300 <= (fact.period_end - fact.period_start).days <= 380
                and primary_monetary_fact_issue(fact, original, namespace) is None
            }
            for concept in _STATEMENTS["cash_flow"][1]
        ]
        issues = {
            digest: primary_monetary_fact_issue(fact, original, namespace)
            for digest, fact in facts.items()
        }
        detail_issues = {
            digest: primary_monetary_fact_issue(fact, original, None)
            for digest, fact in facts.items()
        }
        cash_periods = set.intersection(*activity_periods)
        if cash_policy == "source-primary-cash-relations-v2":
            assert current_period is not None
            cash_periods.add(current_period)
        cash_evidence = tuple(
            prove_cash_period(
                original,
                primary_table=cash_choice,
                period=period,
                namespace=namespace,
                observation_issues=issues,
                detail_observation_issues=detail_issues,
                cutoff_at=original.decision_at,
                cash_policy=cash_policy,
            )
            for period in sorted(cash_periods)
        )
    rows = []
    for definition in definitions:
        choice = table_choices.get(definition.statement)
        if (
            cash_relations
            and definition.row_id in CASH_ROW_IDS
            and (cash_evidence or choice is not None)
        ):
            assert structure is not None
            rows.append(
                _cash_primary_row(
                    definition.row_id, cash_evidence, facts, structure, choice
                )
            )
            continue
        if choice is None:
            rows.append(
                PrimaryRowDecisionV1(
                    row_id=definition.row_id,
                    category="unsupported",
                    reason_codes=("MAPPING_PRIMARY_STATEMENT_UNPROVEN",),
                )
            )
            continue
        role, document, table, descendants = choice
        assert (
            structure is not None
            and namespace is not None
            and current_period is not None
        )
        occurrences = tuple(
            item
            for item in structure.occurrences
            if not item.hidden
            and item.document_name == document
            and item.table_path == table
        )
        if definition.row_id in _CASH_BOUNDARIES:
            rows.append(
                PrimaryRowDecisionV1(
                    row_id=definition.row_id,
                    category="unsupported",
                    reason_codes=("MAPPING_PRIMARY_CASH_BASIS_UNSUPPORTED",),
                    role_uri=role,
                )
            )
            continue
        candidates = {
            item.fact_digest: item
            for item in occurrences
            if item.concept in definition.concepts and item.concept in descendants
        }
        eligible, rejected = [], []
        for digest, occurrence in sorted(candidates.items()):
            fact = facts[digest]
            reason = primary_monetary_fact_issue(fact, original, namespace)
            if reason is None:
                if definition.value_period_role == "duration":
                    if (
                        fact.period_start is None
                        or fact.period_end is None
                        or fact.instant is not None
                        or not 300 <= (fact.period_end - fact.period_start).days <= 380
                        or fact.period_end > current_period[1]
                    ):
                        reason = "MAPPING_PERIOD_UNSUPPORTED"
                elif fact.instant is None or fact.instant > current_period[1]:
                    reason = "MAPPING_PERIOD_UNSUPPORTED"
            if reason is not None:
                rejected.append((digest, reason))
            else:
                eligible.append(occurrence)
        concepts = {item.concept for item in eligible}
        reason_codes: tuple[str, ...] = ()
        category: Literal[
            "selected", "missing", "unsupported", "semantic_conflict", "invalid"
        ] = "selected"
        concept = next(iter(concepts)) if len(concepts) == 1 else None
        if not eligible:
            reason_codes = tuple(sorted({reason for _, reason in rejected})) or (
                "MAPPING_STATEMENT_ROW_NOT_PRESENTED",
            )
            category = "invalid" if rejected else "missing"
        elif len(concepts) != 1:
            reason_codes, category = (
                ("MAPPING_PRIMARY_ROW_CONFLICT",),
                "semantic_conflict",
            )
        elif definition.row_id == "revenue":
            try:
                _prove_primary_revenue(
                    original,
                    choice,
                    concept or "",
                    occurrences,
                    facts,
                    namespace,
                    tuple(eligible),
                )
            except _RevenueUnproved as error:
                reason_codes = (
                    "MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN",
                    error.code,
                )
                category = error.category
                rejected.extend(error.rejected)
        values: dict[tuple[date | None, date | None, date | None], set[Decimal]] = {}
        for item in eligible:
            fact = facts[item.fact_digest]
            values.setdefault(
                (fact.period_start, fact.period_end, fact.instant), set()
            ).add(Decimal(fact.value))
        if any(len(amounts) != 1 for amounts in values.values()):
            reason_codes, category = (
                ("MAPPING_OBSERVATION_CONFLICT",),
                "semantic_conflict",
            )
        location = eligible[0] if eligible else None
        rows.append(
            PrimaryRowDecisionV1(
                row_id=definition.row_id,
                category=category,
                reason_codes=reason_codes,
                source_concept=concept,
                role_uri=role,
                table_index=location.table_index if location is not None else None,
                row_index=location.row_index if location is not None else None,
                selected_observation_digests=tuple(
                    sorted({item.fact_digest for item in eligible})
                )
                if category == "selected"
                else (),
                rejected_observations=tuple(rejected),
                context_ids=tuple(sorted({item.context_id for item in eligible})),
            )
        )
    revenue = next(row for row in rows if row.row_id == "revenue")
    annual_periods = tuple(
        sorted(
            {
                (fact.period_start, fact.period_end)
                for digest in revenue.selected_observation_digests
                if (fact := facts[digest]).period_start is not None
                and fact.period_end is not None
            }
        )
    )
    return PrimaryStatementScopeDecisionV1(
        cash_evidence=cash_evidence,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        structure_digest=structure.digest if structure is not None else None,
        us_gaap_namespace=namespace,
        annual_periods=annual_periods,
        rows=tuple(rows),
        purpose_exclusions=purpose_exclusions,
    )
