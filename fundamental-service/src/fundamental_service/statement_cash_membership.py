"""Select a source-proved partition of a cash-flow presentation role."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from itertools import pairwise
from typing import Literal

from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest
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
_CASH_ROOT = "us-gaap:StatementOfCashFlowsAbstract"
_CASH_ANCHORS = frozenset(
    {
        "us-gaap:NetCashProvidedByUsedInOperatingActivities",
        "us-gaap:NetCashProvidedByUsedInInvestingActivities",
        "us-gaap:NetCashProvidedByUsedInFinancingActivities",
    }
)
_NON_PRIMARY_ROLE = re.compile(
    r"\b(parent|separate|standalone|unconsolidated)\b|"
    r"\b(company|registrant)[ -]only\b|"
    r"\b(details?|parenthetical|schedules?|notes?|segments?)\b",
)
_CASH_TITLE = re.compile(
    r"\bconsolidated\s+statements?\s+of\s+cash\s+flows\b", re.IGNORECASE
)
_CASH_ROLE_QUALIFIER = re.compile(
    r"\b(parent|separate|standalone|unconsolidated|company\s+only|"
    r"registrant\s+only|notes?|segments?|schedules?|supplemental|details?)\b",
    re.IGNORECASE,
)
_UNIT = re.compile(r"\bin\s+(millions?|thousands?|billions?|dollars?)\b", re.IGNORECASE)
_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_DECIMALS = re.compile(r"-?[0-9]+")
_MONEY = re.compile(
    r"(?<![A-Za-z0-9])(?:[$€£]?[\s(−-]*\d[\d,]*(?:\.\d+)?\)?)(?![A-Za-z0-9])"
)
_UNIT_SCALE = {
    "million": 6,
    "millions": 6,
    "thousand": 3,
    "thousands": 3,
    "billion": 9,
    "billions": 9,
    "dollar": 0,
    "dollars": 0,
}
_PERIOD_START_LABEL = "http://www.xbrl.org/2003/role/periodStartLabel"
_PERIOD_END_LABEL = "http://www.xbrl.org/2003/role/periodEndLabel"
_CASH_RELATED_CONCEPTS = frozenset(
    {
        "us-gaap:ProfitLoss",
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations",
        "us-gaap:CashAndCashEquivalentsAtCarryingValue",
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect",
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffectContinuingOperations",
        "us-gaap:EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "us-gaap:EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations",
        "us-gaap:EffectOfExchangeRateOnCashAndCashEquivalents",
        "us-gaap:RestrictedCashCurrent",
        "us-gaap:RestrictedCashNoncurrent",
    }
)

_TableKey = tuple[str, str, str]


class _MembershipFailure(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class CashGraphPlacement:
    logical_ordinal: int
    concept: str
    namespace: str
    preferred_label: str | None
    edge_path: tuple[XbrlStatementRelationshipV1, ...]


@dataclass(frozen=True)
class CashContinuationPlacement:
    graph: CashGraphPlacement
    row: XbrlStatementRowV1
    cell: XbrlStatementCellV1
    source_column: int
    fact: ParsedXbrlFactV1
    occurrence: XbrlFactOccurrenceV1
    occurrence_ordinal: int


@dataclass(frozen=True)
class CashSourceCell:
    row: XbrlStatementRowV1
    cell: XbrlStatementCellV1
    source_column: int


@dataclass(frozen=True)
class CashMemberHeaderWitnesses:
    issuer_cells: tuple[CashSourceCell, ...]
    title_cells: tuple[CashSourceCell, ...]
    unit_cells: tuple[CashSourceCell, ...]
    annual_period_cells: tuple[CashSourceCell, ...]


@dataclass(frozen=True)
class CashCandidateOccurrence:
    structure_ordinal: int
    occurrence_digest: str
    fact_digest: str
    source_cell: CashSourceCell | None


@dataclass(frozen=True)
class CashCandidateDiagnostic:
    document_name: str
    document_hash: str
    table_path: str
    table_index: int | None
    disposition: Literal["excluded", "conflict", "unclassified"]
    reason_codes: tuple[str, ...]
    occurrences: tuple[CashCandidateOccurrence, ...]
    witnesses: tuple[CashSourceCell, ...]


@dataclass(frozen=True)
class CashContinuationMember:
    document_name: str
    document_hash: str
    table_path: str
    table_index: int
    amount_column: int
    amount_column_end: int
    header_witnesses: CashMemberHeaderWitnesses
    rows: tuple[XbrlStatementRowV1, ...]
    occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...]
    placements: tuple[CashContinuationPlacement, ...]


@dataclass(frozen=True)
class LogicalCashStatement:
    role_uri: str
    namespace: str
    period: tuple[date, date]
    graph_placements: tuple[CashGraphPlacement, ...]
    members: tuple[CashContinuationMember, ...]
    candidate_diagnostics: tuple[CashCandidateDiagnostic, ...]


@dataclass(frozen=True)
class CashContinuationRefusal:
    issue_codes: tuple[str, ...]
    candidate_diagnostics: tuple[CashCandidateDiagnostic, ...]


CashMembershipResult = LogicalCashStatement | CashContinuationRefusal | None


def _normalize(value: str) -> str:
    return "".join(
        character
        for character in unicodedata.normalize("NFKC", value).casefold()
        if character.isalnum()
    )


def _current_fact(fact: ParsedXbrlFactV1, period: tuple[date, date]) -> bool:
    return (fact.period_start, fact.period_end) == period or fact.instant in {
        period[0] - timedelta(days=1),
        period[1],
    }


def _current_monetary_fact(fact: ParsedXbrlFactV1, period: tuple[date, date]) -> bool:
    return fact.is_numeric and _current_fact(fact, period)


def _ordered_graph(
    structure: XbrlStatementStructureV1,
    role_uri: str,
    namespace: str,
) -> tuple[CashGraphPlacement, ...]:
    children: dict[tuple[str, str], list[XbrlStatementRelationshipV1]] = defaultdict(
        list
    )
    for edge in structure.relationships:
        if edge.role_uri != role_uri or edge.arcrole != _PRESENTATION:
            continue
        if edge.target_role is not None or (
            edge.from_concept.startswith("us-gaap:")
            and edge.from_namespace != namespace
            or edge.to_concept.startswith("us-gaap:")
            and edge.to_namespace != namespace
        ):
            raise _MembershipFailure("STATEMENT_CASH_NETWORK_CONFLICT")
        children[(edge.from_namespace, edge.from_concept)].append(edge)

    ordered_children: dict[
        tuple[str, str], tuple[XbrlStatementRelationshipV1, ...]
    ] = {}
    for concept, child_edges in children.items():
        orders = [edge.order for edge in child_edges]
        if any(not order.is_finite() for order in orders) or len(set(orders)) != len(
            orders
        ):
            raise _MembershipFailure("STATEMENT_CASH_NETWORK_ORDER_AMBIGUOUS")
        ordered_children[concept] = tuple(
            sorted(child_edges, key=lambda item: item.order)
        )

    root = (namespace, _CASH_ROOT)
    if not ordered_children.get(root):
        raise _MembershipFailure("STATEMENT_CASH_NETWORK_UNRESOLVED")
    placements: list[CashGraphPlacement] = []
    visiting = {root}
    edge_path: list[XbrlStatementRelationshipV1] = []
    stack: list[
        tuple[
            tuple[str, str],
            tuple[XbrlStatementRelationshipV1, ...],
            int,
            XbrlStatementRelationshipV1 | None,
        ]
    ] = [(root, ordered_children[root], 0, None)]
    path_reference_count = 0
    while stack:
        concept, edges, next_edge, incoming_edge = stack[-1]
        if not edges:
            path_reference_count += len(edge_path)
            if path_reference_count > 500_000:
                raise _MembershipFailure("STATEMENT_CASH_NETWORK_TOO_COMPLEX")
            placements.append(
                CashGraphPlacement(
                    logical_ordinal=len(placements),
                    concept=concept[1],
                    namespace=concept[0],
                    preferred_label=edge_path[-1].preferred_label,
                    edge_path=tuple(edge_path),
                )
            )
            stack.pop()
            visiting.remove(concept)
            if incoming_edge is not None:
                edge_path.pop()
            continue
        if next_edge == len(edges):
            stack.pop()
            visiting.remove(concept)
            if incoming_edge is not None:
                edge_path.pop()
            continue
        edge = edges[next_edge]
        stack[-1] = (concept, edges, next_edge + 1, incoming_edge)
        child = (edge.to_namespace, edge.to_concept)
        if child in visiting:
            raise _MembershipFailure("STATEMENT_CASH_NETWORK_CYCLE")
        visiting.add(child)
        edge_path.append(edge)
        stack.append((child, ordered_children.get(child, ()), 0, edge))
    if not placements:
        raise _MembershipFailure("STATEMENT_CASH_NETWORK_UNRESOLVED")
    return tuple(placements)


def _cash_statement_role(
    structure: XbrlStatementStructureV1, namespace: str
) -> tuple[str, tuple[CashGraphPlacement, ...]] | None:
    candidates: list[tuple[str, tuple[CashGraphPlacement, ...]]] = []
    for role in structure.roles:
        definition = " ".join(role.definitions).lower()
        if "statement" not in definition or _NON_PRIMARY_ROLE.search(definition):
            continue
        if not any(
            edge.role_uri == role.role_uri
            and edge.arcrole == _PRESENTATION
            and edge.from_namespace == namespace
            and edge.from_concept == _CASH_ROOT
            for edge in structure.relationships
        ):
            continue
        graph = _ordered_graph(structure, role.role_uri, namespace)
        graph_concepts = {
            (placement.namespace, placement.concept) for placement in graph
        }
        graph_concepts.update(
            (edge.to_namespace, edge.to_concept)
            for placement in graph
            for edge in placement.edge_path
        )
        if (
            _CASH_ANCHORS
            <= {
                concept
                for graph_namespace, concept in graph_concepts
                if graph_namespace == namespace
            }
            or graph
        ):
            candidates.append((role.role_uri, graph))
    if len(candidates) > 1:
        raise _MembershipFailure("STATEMENT_CASH_PRIMARY_ROLE_AMBIGUOUS")
    return candidates[0] if candidates else None


def _table_index(occurrences: tuple[XbrlFactOccurrenceV1, ...]) -> int:
    values = {item.table_index for item in occurrences}
    if len(values) != 1:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_IDENTITY_UNRESOLVED")
    value = next(iter(values))
    if value is None:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_IDENTITY_UNRESOLVED")
    return value


def _member_rows(
    rows: tuple[XbrlStatementRowV1, ...], key: _TableKey
) -> tuple[XbrlStatementRowV1, ...]:
    selected = tuple(
        row
        for row in rows
        if (row.document_name, row.document_hash, row.table_path) == key
    )
    if not selected or len({row.row_path for row in selected}) != len(selected):
        raise _MembershipFailure("STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED")
    if len({row.row_index for row in selected}) != len(selected):
        raise _MembershipFailure("STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED")
    if len({cell.cell_path for row in selected for cell in row.cells}) != sum(
        len(row.cells) for row in selected
    ):
        raise _MembershipFailure("STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED")
    return tuple(sorted(selected, key=lambda item: item.row_index))


def _bind_occurrence(
    occurrence: XbrlFactOccurrenceV1,
    occurrence_ordinal: int,
    *,
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
    columns: dict[str, int],
    allow_hidden: bool = False,
) -> tuple[ParsedXbrlFactV1, XbrlStatementRowV1, XbrlStatementCellV1, int]:
    fact = facts.get(occurrence.fact_digest)
    row_key = (
        occurrence.document_name,
        occurrence.document_hash,
        occurrence.table_path or "",
        occurrence.row_path or "",
    )
    row = rows_by_key.get(row_key)
    if (
        fact is None
        or row is None
        or (occurrence.hidden and not allow_hidden)
        or fact.context_id != occurrence.context_id
        or fact.concept != occurrence.concept
        or occurrence.element_path is None
    ):
        raise _MembershipFailure("STATEMENT_CASH_PARSER_OMISSION")
    cells = tuple(
        cell for cell in row.cells if occurrence.fact_digest in cell.fact_digests
    )
    if (
        len(cells) != 1
        or (cells[0].hidden and not allow_hidden)
        or not occurrence.element_path.startswith(cells[0].cell_path)
    ):
        raise _MembershipFailure("STATEMENT_CASH_SOURCE_CELL_UNRESOLVED")
    return fact, row, cells[0], columns[cells[0].cell_path]


def _candidate_header(
    rows: tuple[XbrlStatementRowV1, ...],
    *,
    registrant: str,
    period: tuple[date, date],
    facts: dict[str, ParsedXbrlFactV1],
    columns: dict[str, int],
) -> tuple[CashMemberHeaderWitnesses, int, int]:
    row_facts = {
        row.row_path: tuple(
            fact
            for cell in row.cells
            for digest in cell.fact_digests
            if (fact := facts.get(digest)) is not None
        )
        for row in rows
    }
    first_data_row = min(
        (
            row.row_index
            for row in rows
            if any(fact.is_numeric for fact in row_facts[row.row_path])
        ),
        default=min(row.row_index for row in rows),
    )
    header_cells = tuple(
        CashSourceCell(row=row, cell=cell, source_column=columns[cell.cell_path])
        for row in rows
        if row.row_index < first_data_row
        for cell in row.cells
        if cell.text.strip()
    )
    title_cells = tuple(
        witness for witness in header_cells if _CASH_TITLE.search(witness.cell.text)
    )
    if not any(not item.cell.hidden for item in title_cells):
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_TITLE_HIDDEN")
    if any(_CASH_ROLE_QUALIFIER.search(witness.cell.text) for witness in header_cells):
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_ROLE_QUALIFIER_CONFLICT")
    normalized_registrant = _normalize(registrant)
    issuer_cells = tuple(
        witness
        for witness in header_cells
        if not witness.cell.hidden
        and normalized_registrant
        and normalized_registrant in _normalize(witness.cell.text)
    )
    if not issuer_cells:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_ISSUER_UNRESOLVED")
    unit_cells = tuple(
        witness
        for witness in header_cells
        if not witness.cell.hidden and _UNIT.search(witness.cell.text)
    )
    unit_scales = {
        _UNIT_SCALE[match.group(1).casefold()]
        for witness in unit_cells
        for match in _UNIT.finditer(witness.cell.text)
    }
    if len(unit_scales) != 1:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_UNIT_UNRESOLVED")
    period_cells = tuple(
        witness
        for witness in header_cells
        if witness.cell.text.strip() == str(period[1].year)
    )
    if len(period_cells) != 1 or period_cells[0].cell.hidden:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_PERIOD_UNRESOLVED")
    witnesses = CashMemberHeaderWitnesses(
        issuer_cells=issuer_cells,
        title_cells=title_cells,
        unit_cells=unit_cells,
        annual_period_cells=period_cells,
    )
    amount_column = period_cells[0].source_column
    amount_column_end = amount_column + period_cells[0].cell.colspan
    return witnesses, amount_column, amount_column_end


def _source_cell_for_occurrence(
    occurrence: XbrlFactOccurrenceV1,
    *,
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
    columns: dict[str, int],
) -> CashSourceCell | None:
    try:
        _, row, cell, source_column = _bind_occurrence(
            occurrence,
            0,
            facts=facts,
            rows_by_key=rows_by_key,
            columns=columns,
            allow_hidden=True,
        )
    except _MembershipFailure:
        return None
    return CashSourceCell(row=row, cell=cell, source_column=source_column)


def _candidate_diagnostic(
    key: _TableKey,
    *,
    occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...],
    reason_code: str,
    disposition: Literal["excluded", "conflict", "unclassified"],
    rows: tuple[XbrlStatementRowV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
) -> CashCandidateDiagnostic:
    columns = statement_cell_columns(rows) if rows else {}
    occurrence_evidence = tuple(
        CashCandidateOccurrence(
            structure_ordinal=ordinal,
            occurrence_digest=sha256_digest(occurrence),
            fact_digest=occurrence.fact_digest,
            source_cell=_source_cell_for_occurrence(
                occurrence,
                facts=facts,
                rows_by_key=rows_by_key,
                columns=columns,
            ),
        )
        for ordinal, occurrence in occurrences
    )
    first_data_row = min(
        (
            row.row_index
            for row in rows
            if any(
                facts[digest].is_numeric
                for cell in row.cells
                for digest in cell.fact_digests
                if digest in facts
            )
        ),
        default=max((row.row_index for row in rows), default=-1) + 1,
    )
    header_witnesses = tuple(
        CashSourceCell(row=row, cell=cell, source_column=columns[cell.cell_path])
        for row in rows
        for cell in row.cells
        if cell.text.strip()
        and (
            row.row_index < first_data_row
            or any(
                fact.is_numeric
                for digest in cell.fact_digests
                if (fact := facts.get(digest)) is not None
            )
            or any(_MONEY.search(text) for _, text in cell.unmapped_text)
        )
    )
    try:
        table_index = _table_index(tuple(item for _, item in occurrences))
    except _MembershipFailure:
        table_index = None
    return CashCandidateDiagnostic(
        document_name=key[0],
        document_hash=key[1],
        table_path=key[2],
        table_index=table_index,
        disposition=disposition,
        reason_codes=(reason_code,),
        occurrences=occurrence_evidence,
        witnesses=header_witnesses,
    )


def _is_period_header_row(row: XbrlStatementRowV1, period_ends: set[date]) -> bool:
    visible_cells = tuple(
        cell for cell in row.cells if not cell.hidden and cell.text.strip()
    )
    return bool(visible_cells) and all(
        statement_period_header(cell, row, period_ends) for cell in visible_cells
    )


def _row_has_monetary_data(
    row: XbrlStatementRowV1,
    facts: dict[str, ParsedXbrlFactV1],
    period_ends: set[date],
) -> bool:
    if any(
        fact.is_numeric
        for cell in row.cells
        for digest in cell.fact_digests
        if (fact := facts.get(digest)) is not None
    ):
        return True
    return not _is_period_header_row(row, period_ends) and any(
        _MONEY.search(text)
        for cell in row.cells
        if not cell.hidden
        for _, text in cell.unmapped_text
    )


def _has_titled_header_claim(
    rows: tuple[XbrlStatementRowV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
    period_ends: set[date],
) -> bool:
    amount_rows = [
        row.row_index for row in rows if _row_has_monetary_data(row, facts, period_ends)
    ]
    if not amount_rows:
        return False
    first_amount_row = min(amount_rows)
    return any(
        _CASH_TITLE.search(cell.text)
        for row in rows
        if row.row_index < first_amount_row
        for cell in row.cells
    )


def _table_has_monetary_surface(
    rows: tuple[XbrlStatementRowV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
    period_ends: set[date],
) -> bool:
    return any(_row_has_monetary_data(row, facts, period_ends) for row in rows)


def _placement_for_fact(
    fact: ParsedXbrlFactV1,
    placements_by_concept: dict[tuple[str | None, str], tuple[CashGraphPlacement, ...]],
    period: tuple[date, date],
) -> CashGraphPlacement:
    candidates = placements_by_concept.get((fact.namespace_uri, fact.concept), ())
    if fact.instant == period[0] - timedelta(days=1):
        candidates = tuple(
            item for item in candidates if item.preferred_label == _PERIOD_START_LABEL
        )
    elif fact.instant == period[1]:
        candidates = tuple(
            item for item in candidates if item.preferred_label == _PERIOD_END_LABEL
        )
    if len(candidates) != 1:
        raise _MembershipFailure("STATEMENT_CASH_PLACEMENT_UNRESOLVED")
    return candidates[0]


def _boundary_caption(
    row: XbrlStatementRowV1, columns: dict[str, int], end: int
) -> str:
    return " ".join(
        cell.text
        for cell in row.cells
        if not cell.hidden and columns[cell.cell_path] + cell.colspan <= end
    )


def _build_member(
    original: OriginalIssuerEvidenceV1,
    key: _TableKey,
    *,
    table_occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...],
    current_role_occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...],
    rows: tuple[XbrlStatementRowV1, ...],
    registrant: str,
    period: tuple[date, date],
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
    placements_by_concept: dict[tuple[str | None, str], tuple[CashGraphPlacement, ...]],
) -> CashContinuationMember:
    member_rows = _member_rows(rows, key)
    _verify_table_occurrence_surface(
        member_rows,
        table_occurrences,
        facts=facts,
        rows_by_key=rows_by_key,
    )
    if not current_role_occurrences:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_ROLE_PLACEMENT_UNRESOLVED")
    columns = statement_cell_columns(member_rows)
    header_witnesses, amount_column, amount_column_end = _candidate_header(
        member_rows,
        registrant=registrant,
        period=period,
        facts=facts,
        columns=columns,
    )
    located: list[CashContinuationPlacement] = []
    for ordinal, occurrence in current_role_occurrences:
        fact, row, cell, source_column = _bind_occurrence(
            occurrence,
            ordinal,
            facts=facts,
            rows_by_key=rows_by_key,
            columns=columns,
            allow_hidden=True,
        )
        if (
            source_column < amount_column
            or source_column + cell.colspan > amount_column_end
        ):
            continue
        if occurrence.hidden or cell.hidden:
            raise _MembershipFailure("STATEMENT_CASH_MEMBER_SELECTED_CELL_HIDDEN")
        if (
            fact.entity_scheme != "http://www.sec.gov/CIK"
            or (fact.entity_identifier or "").lstrip("0")
            != original.source.cik.lstrip("0")
            or fact.dimensions
            or fact.consolidation_scope != "consolidated"
            or fact.unit != "iso4217:USD"
            or not fact.is_numeric
        ):
            raise _MembershipFailure("STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED")
        try:
            finite_value = Decimal(fact.value).is_finite()
        except InvalidOperation:
            finite_value = False
        if not finite_value or (
            fact.decimals != "INF" and _DECIMALS.fullmatch(fact.decimals or "") is None
        ):
            raise _MembershipFailure("STATEMENT_CASH_MEMBER_PRECISION_UNRESOLVED")
        graph_placement = _placement_for_fact(fact, placements_by_concept, period)
        if fact.instant in {period[0] - timedelta(days=1), period[1]}:
            caption = _boundary_caption(row, columns, amount_column)
            opening = fact.instant == period[0] - timedelta(days=1)
            beginning = re.search(r"\b(beginning|start)\b", caption.lower()) is not None
            ending = re.search(r"\b(end|ending)\b", caption.lower()) is not None
            if (opening and (not beginning or ending)) or (
                not opening and (not ending or beginning)
            ):
                raise _MembershipFailure(
                    "STATEMENT_CASH_MEMBER_BOUNDARY_CAPTION_UNRESOLVED"
                )
        located.append(
            CashContinuationPlacement(
                graph=graph_placement,
                row=row,
                cell=cell,
                source_column=source_column,
                fact=fact,
                occurrence=occurrence,
                occurrence_ordinal=ordinal,
            )
        )
    if not located:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_PERIOD_COLUMN_CONFLICT")

    located.sort(key=lambda item: item.graph.logical_ordinal)
    ordinals = [item.graph.logical_ordinal for item in located]
    if ordinals != list(range(ordinals[0], ordinals[-1] + 1)):
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_GRAPH_SLICE_UNRESOLVED")
    if len(set(ordinals)) != len(ordinals):
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_PLACEMENT_DUPLICATE")
    row_order = [
        item.graph.logical_ordinal
        for item in sorted(located, key=lambda item: item.row.row_index)
    ]
    if row_order != ordinals:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_ROW_ORDER_CONFLICT")

    unit_scales = {
        _UNIT_SCALE[match.group(1).casefold()]
        for witness in header_witnesses.unit_cells
        for match in _UNIT.finditer(witness.cell.text)
    }
    if unit_scales != {item.fact.scale for item in located} or {
        item.fact.unit for item in located
    } != {"iso4217:USD"}:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_UNIT_UNRESOLVED")
    table_index = _table_index(tuple(item for _, item in table_occurrences))
    return CashContinuationMember(
        document_name=key[0],
        document_hash=key[1],
        table_path=key[2],
        table_index=table_index,
        amount_column=amount_column,
        amount_column_end=amount_column_end,
        header_witnesses=header_witnesses,
        rows=member_rows,
        occurrences=table_occurrences,
        placements=tuple(located),
    )


def _position_for_observation(
    occurrence: XbrlFactOccurrenceV1,
    *,
    period: tuple[date, date],
    facts: dict[str, ParsedXbrlFactV1],
    placements_by_concept: dict[tuple[str | None, str], tuple[CashGraphPlacement, ...]],
) -> int | None:
    fact = facts.get(occurrence.fact_digest)
    if fact is None or not _current_fact(fact, period):
        return None
    try:
        return _placement_for_fact(fact, placements_by_concept, period).logical_ordinal
    except _MembershipFailure:
        return None


def _verify_table_occurrence_surface(
    rows: tuple[XbrlStatementRowV1, ...],
    occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...],
    *,
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
) -> None:
    surface_counts: Counter[tuple[str, str]] = Counter(
        (row.row_path, digest)
        for row in rows
        for cell in row.cells
        for digest in (*cell.fact_digests, *cell.nil_fact_digests)
    )
    occurrence_counts: Counter[tuple[str, str]] = Counter(
        (occurrence.row_path or "", occurrence.fact_digest)
        for _, occurrence in occurrences
    )
    if surface_counts != occurrence_counts:
        raise _MembershipFailure("STATEMENT_CASH_MEMBER_OCCURRENCE_CENSUS_UNRESOLVED")
    columns = statement_cell_columns(rows)
    for ordinal, occurrence in occurrences:
        _bind_occurrence(
            occurrence,
            ordinal,
            facts=facts,
            rows_by_key=rows_by_key,
            columns=columns,
            allow_hidden=True,
        )


def _diagnostic_for_key(
    key: _TableKey,
    *,
    all_occurrences: tuple[tuple[int, XbrlFactOccurrenceV1], ...],
    relevant_concepts: set[tuple[str | None, str]],
    reason: str,
    disposition: Literal["excluded", "conflict", "unclassified"],
    rows: tuple[XbrlStatementRowV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
    rows_by_key: dict[tuple[str, str, str, str], XbrlStatementRowV1],
    include_all_occurrences: bool = False,
) -> CashCandidateDiagnostic:
    relevant = tuple(
        (ordinal, occurrence)
        for ordinal, occurrence in all_occurrences
        if include_all_occurrences
        or (
            occurrence.fact_digest in facts
            and (
                facts[occurrence.fact_digest].namespace_uri,
                facts[occurrence.fact_digest].concept,
            )
            in relevant_concepts
        )
    )
    return _candidate_diagnostic(
        key,
        occurrences=relevant,
        reason_code=reason,
        disposition=disposition,
        rows=rows,
        facts=facts,
        rows_by_key=rows_by_key,
    )


def select_cash_continuation(
    original: OriginalIssuerEvidenceV1,
    *,
    namespace: str,
    period: tuple[date, date],
) -> LogicalCashStatement | CashContinuationRefusal | None:
    """Return a logical statement, a source-backed refusal, or no continuation.

    The caller owns original-source integrity, issuer/period selection and role
    eligibility. This function binds only retained typed graph, occurrence and
    table-surface evidence. It never parses filing bytes or joins tables by
    adjacency, QName, or value.
    """
    structure = original.report.statement_structure
    if structure is None or structure.surface_evidence is None:
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_SOURCE_EVIDENCE_UNAVAILABLE",),
            candidate_diagnostics=(),
        )
    if (
        structure.parser_input_hash != original.source.parser_input_hash
        or structure.surface_evidence.parser_input_hash
        != original.source.parser_input_hash
    ):
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_SOURCE_IDENTITY_MISMATCH",),
            candidate_diagnostics=(),
        )
    facts = {sha256_digest(fact): fact for fact in original.report.facts}
    if {item.fact_digest for item in structure.occurrences} != set(facts):
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_PARSER_OMISSION",),
            candidate_diagnostics=(),
        )
    try:
        selected_role = _cash_statement_role(structure, namespace)
    except _MembershipFailure as error:
        return CashContinuationRefusal(
            issue_codes=(error.code,), candidate_diagnostics=()
        )
    if selected_role is None:
        if any(
            "statement" in " ".join(role.definitions).lower()
            and any(
                edge.role_uri == role.role_uri
                and edge.arcrole == _PRESENTATION
                and edge.from_namespace == namespace
                and edge.from_concept == _CASH_ROOT
                for edge in structure.relationships
            )
            for role in structure.roles
        ):
            return CashContinuationRefusal(
                issue_codes=("STATEMENT_CASH_PRIMARY_ROLE_INCOMPLETE",),
                candidate_diagnostics=(),
            )
        return None
    role_uri, graph = selected_role
    if not _CASH_ANCHORS <= {item.concept for item in graph}:
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_PRIMARY_ROLE_INCOMPLETE",),
            candidate_diagnostics=(),
        )
    graph_concepts = {(item.namespace, item.concept) for item in graph}
    placements_by_concept: dict[
        tuple[str | None, str], tuple[CashGraphPlacement, ...]
    ] = {}
    for placement in graph:
        placement_key = (placement.namespace, placement.concept)
        placements_by_concept[placement_key] = (
            *placements_by_concept.get(placement_key, ()),
            placement,
        )

    registrants = {
        fact.value
        for fact in facts.values()
        if fact.concept == "dei:EntityRegistrantName"
    }
    report_periods = {
        (fact.period_start, fact.period_end)
        for fact in facts.values()
        if fact.concept == "dei:DocumentPeriodEndDate"
        and fact.period_start is not None
        and fact.period_end is not None
    }
    if len(registrants) != 1 or len(report_periods) != 1:
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_SOURCE_IDENTITY_MISMATCH",),
            candidate_diagnostics=(),
        )
    report_period = next(iter(report_periods))
    report_end = report_period[1]
    observed_annual_periods = {
        (fact.period_start, fact.period_end)
        for fact in facts.values()
        if (fact.namespace_uri, fact.concept) in graph_concepts
        and fact.is_numeric
        and fact.period_start is not None
        and fact.period_end is not None
        and 300 <= (fact.period_end - fact.period_start).days <= 380
        and fact.period_end <= report_end
    }
    if (
        period[1] > report_end
        or not 300 <= (period[1] - period[0]).days <= 380
        or period not in observed_annual_periods
    ):
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_PERIOD_UNSUPPORTED",),
            candidate_diagnostics=(),
        )
    registrant = next(iter(registrants))

    all_rows = structure.surface_evidence.rows
    rows_by_key = {
        (row.document_name, row.document_hash, row.table_path, row.row_path): row
        for row in all_rows
    }
    occurrences_by_table: dict[_TableKey, list[tuple[int, XbrlFactOccurrenceV1]]] = (
        defaultdict(list)
    )
    for ordinal, occurrence in enumerate(structure.occurrences):
        if occurrence.table_path is None:
            continue
        table_key = (
            occurrence.document_name,
            occurrence.document_hash,
            occurrence.table_path,
        )
        occurrences_by_table[table_key].append((ordinal, occurrence))

    rows_by_table: dict[_TableKey, tuple[XbrlStatementRowV1, ...]] = {}
    for row in all_rows:
        table_key = (row.document_name, row.document_hash, row.table_path)
        rows_by_table.setdefault(table_key, ())
        rows_by_table[table_key] += (row,)

    relevant_concepts = graph_concepts | {
        (fact.namespace_uri, fact.concept)
        for fact in facts.values()
        if fact.concept in _CASH_RELATED_CONCEPTS
    }
    period_ends = {
        fact.period_end
        for fact in facts.values()
        if (fact.namespace_uri, fact.concept) in graph_concepts
        and fact.period_end is not None
    }
    candidate_members: list[CashContinuationMember] = []
    candidate_keys: list[_TableKey] = []
    failed: list[tuple[_TableKey, str, CashCandidateDiagnostic]] = []
    excluded: list[CashCandidateDiagnostic] = []
    unavailable: list[CashCandidateDiagnostic] = []
    role_observations_by_table: dict[
        _TableKey, tuple[tuple[int, XbrlFactOccurrenceV1], ...]
    ] = {}

    for key in sorted(occurrences_by_table.keys() | rows_by_table.keys()):
        table_occurrences = tuple(occurrences_by_table.get(key, ()))
        rows = rows_by_table.get(key, ())
        role_observations = tuple(
            (ordinal, occurrence)
            for ordinal, occurrence in table_occurrences
            if occurrence.fact_digest in facts
            and (
                facts[occurrence.fact_digest].namespace_uri,
                facts[occurrence.fact_digest].concept,
            )
            in graph_concepts
            and _current_fact(facts[occurrence.fact_digest], period)
        )
        role_observations_by_table[key] = role_observations
        monetary_observations = tuple(
            (ordinal, occurrence)
            for ordinal, occurrence in table_occurrences
            if occurrence.fact_digest in facts
            and _current_monetary_fact(facts[occurrence.fact_digest], period)
        )
        malformed_monetary_observations = tuple(
            (ordinal, occurrence)
            for ordinal, occurrence in monetary_observations
            if (
                facts[occurrence.fact_digest].namespace_uri,
                facts[occurrence.fact_digest].concept,
            )
            not in graph_concepts
            or facts[occurrence.fact_digest].unit != "iso4217:USD"
            or facts[occurrence.fact_digest].dimensions
            or facts[occurrence.fact_digest].consolidation_scope != "consolidated"
        )
        title_claim = bool(rows) and _has_titled_header_claim(rows, facts, period_ends)
        monetary_surface = bool(rows) and _table_has_monetary_surface(
            rows, facts, period_ends
        )

        relevant = any(
            occurrence.fact_digest in facts
            and (
                facts[occurrence.fact_digest].namespace_uri,
                facts[occurrence.fact_digest].concept,
            )
            in relevant_concepts
            for _, occurrence in table_occurrences
        )
        if not relevant and not title_claim:
            continue

        if title_claim and (monetary_observations or monetary_surface):
            candidate_keys.append(key)
            if malformed_monetary_observations:
                failed.append(
                    (
                        key,
                        "STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED",
                        _diagnostic_for_key(
                            key,
                            all_occurrences=table_occurrences,
                            relevant_concepts=relevant_concepts,
                            reason="STATEMENT_CASH_MEMBER_SCOPE_UNRESOLVED",
                            disposition="conflict",
                            rows=rows,
                            facts=facts,
                            rows_by_key=rows_by_key,
                            include_all_occurrences=True,
                        ),
                    )
                )
                continue
            try:
                member = _build_member(
                    original,
                    key,
                    table_occurrences=table_occurrences,
                    current_role_occurrences=role_observations,
                    rows=rows,
                    registrant=registrant,
                    period=period,
                    facts=facts,
                    rows_by_key=rows_by_key,
                    placements_by_concept=placements_by_concept,
                )
            except _MembershipFailure as error:
                failed.append(
                    (
                        key,
                        error.code,
                        _diagnostic_for_key(
                            key,
                            all_occurrences=table_occurrences,
                            relevant_concepts=relevant_concepts,
                            reason=error.code,
                            disposition="conflict",
                            rows=rows,
                            facts=facts,
                            rows_by_key=rows_by_key,
                            include_all_occurrences=True,
                        ),
                    )
                )
            else:
                candidate_members.append(member)
            continue

        if monetary_observations and not rows:
            unavailable.append(
                _diagnostic_for_key(
                    key,
                    all_occurrences=table_occurrences,
                    relevant_concepts=relevant_concepts,
                    reason="STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED",
                    disposition="unclassified",
                    rows=rows,
                    facts=facts,
                    rows_by_key=rows_by_key,
                )
            )
            continue
        reason = (
            "STATEMENT_CASH_MEMBER_NO_CURRENT_MONETARY_DATA"
            if title_claim
            else "STATEMENT_CASH_MEMBER_TITLE_NOT_PRESENT"
            if role_observations
            else "STATEMENT_CASH_CANDIDATE_OUTSIDE_PRIMARY_ROLE"
        )
        excluded.append(
            _diagnostic_for_key(
                key,
                all_occurrences=table_occurrences,
                relevant_concepts=relevant_concepts,
                reason=reason,
                disposition="excluded",
                rows=rows,
                facts=facts,
                rows_by_key=rows_by_key,
            )
        )

    if unavailable:
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED",),
            candidate_diagnostics=(*unavailable, *excluded),
        )

    if len(candidate_keys) < 2:
        if not candidate_keys:
            return None
        candidate_key = candidate_keys[0]
        candidate = next(
            (
                member
                for member in candidate_members
                if (member.document_name, member.document_hash, member.table_path)
                == candidate_key
            ),
            None,
        )
        if candidate is None:
            failure_code = next(code for key, code, _ in failed if key == candidate_key)
            outside_positions = {
                position
                for key, observations in role_observations_by_table.items()
                if key != candidate_key
                for _, occurrence in observations
                if (
                    position := _position_for_observation(
                        occurrence,
                        period=period,
                        facts=facts,
                        placements_by_concept=placements_by_concept,
                    )
                )
                is not None
            }
            return CashContinuationRefusal(
                issue_codes=(failure_code,),
                candidate_diagnostics=(*[diag for _, _, diag in failed], *excluded),
            )

        covered = {item.graph.logical_ordinal for item in candidate.placements}
        if covered == set(range(len(graph))):
            return None
        missing = set(range(len(graph))) - covered
        outside_positions = {
            position
            for key, observations in role_observations_by_table.items()
            if key != candidate_key
            for _, occurrence in observations
            if (
                position := _position_for_observation(
                    occurrence,
                    period=period,
                    facts=facts,
                    placements_by_concept=placements_by_concept,
                )
            )
            is not None
        }
        if not (missing & outside_positions):
            return None
        failed_candidate = _diagnostic_for_key(
            candidate_key,
            all_occurrences=tuple(occurrences_by_table.get(candidate_key, ())),
            relevant_concepts=relevant_concepts,
            reason="STATEMENT_CASH_CONTINUATION_COVERAGE_UNRESOLVED",
            disposition="conflict",
            rows=rows_by_table.get(candidate_key, ()),
            facts=facts,
            rows_by_key=rows_by_key,
        )
        return CashContinuationRefusal(
            issue_codes=("STATEMENT_CASH_CONTINUATION_COVERAGE_UNRESOLVED",),
            candidate_diagnostics=(failed_candidate, *excluded),
        )

    if failed:
        return CashContinuationRefusal(
            issue_codes=tuple(sorted({code for _, code, _ in failed})),
            candidate_diagnostics=(
                *[diag for _, _, diag in failed],
                *[
                    _diagnostic_for_key(
                        (member.document_name, member.document_hash, member.table_path),
                        all_occurrences=tuple(
                            occurrences_by_table[
                                (
                                    member.document_name,
                                    member.document_hash,
                                    member.table_path,
                                )
                            ]
                        ),
                        relevant_concepts=relevant_concepts,
                        reason="STATEMENT_CASH_CONTINUATION_MEMBER_UNRESOLVED",
                        disposition="conflict",
                        rows=rows_by_table.get(
                            (
                                member.document_name,
                                member.document_hash,
                                member.table_path,
                            ),
                            (),
                        ),
                        facts=facts,
                        rows_by_key=rows_by_key,
                    )
                    for member in candidate_members
                ],
                *excluded,
            ),
        )

    candidate_members.sort(key=lambda item: item.placements[0].graph.logical_ordinal)
    issue_code: str | None
    if (
        len({(item.document_name, item.document_hash) for item in candidate_members})
        != 1
    ):
        issue_code = "STATEMENT_CASH_CROSS_DOCUMENT_CONTINUATION_UNSUPPORTED"
    elif any(
        left.table_index >= right.table_index
        for left, right in pairwise(candidate_members)
    ):
        issue_code = "STATEMENT_CASH_MEMBER_SOURCE_ORDER_CONFLICT"
    else:
        covered_ordinals = tuple(
            placement.graph.logical_ordinal
            for member in candidate_members
            for placement in member.placements
        )
        issue_code = (
            None
            if covered_ordinals == tuple(range(len(graph)))
            else "STATEMENT_CASH_CONTINUATION_COVERAGE_UNRESOLVED"
        )
    if issue_code is not None:
        conflicted = tuple(
            _diagnostic_for_key(
                key,
                all_occurrences=tuple(occurrences_by_table[key]),
                relevant_concepts=relevant_concepts,
                reason=issue_code,
                disposition="conflict",
                rows=rows_by_table.get(key, ()),
                facts=facts,
                rows_by_key=rows_by_key,
            )
            for key in candidate_keys
        )
        return CashContinuationRefusal(
            issue_codes=(issue_code,),
            candidate_diagnostics=(*conflicted, *excluded),
        )
    return LogicalCashStatement(
        role_uri=role_uri,
        namespace=namespace,
        period=period,
        graph_placements=graph,
        members=tuple(candidate_members),
        candidate_diagnostics=tuple(excluded),
    )
