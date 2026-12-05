"""Pure primary cash accounting. Source definitions and reported relations stay distinct."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from .arelle_parser import ParsedXbrlFactV1
from .contracts import CanonicalFactV1
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest
from .statement_cash_contracts import (
    CASH_CHECK_IDS,
    CASH_ROW_IDS,
    CashActivitiesOnlyOperandsV1,
    CashActivitiesWithFxOperandsV1,
    CashCheckId,
    CashInclusion,
    CashMeasure,
    CashRowCategory,
    CashCompositionOperandsV1,
    CashEndpointOperandsV1,
    CashRollforwardOperandsV1,
    CashRowId,
    StatementCashActivityScopeV1,
    StatementCashCellWitnessV1,
    StatementCashComponentScopeV1,
    StatementCashEvidenceV1,
    StatementCashMeasureScopeV1,
    StatementCashObservationV1,
    StatementCashProvedV1,
    StatementCashProofRefV1,
    StatementCashRefusedV1,
    StatementCashRejectedWitnessV1,
    StatementCashRelationV1,
    StatementCashRowDecisionV1,
    StatementCashScopeV1,
    StatementCashSourceV1,
    StatementCashSupportedRelationV1,
    StatementCashUnresolvedRelationV1,
)
from .xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementRelationshipV1,
    XbrlStatementCellV1,
    XbrlStatementRowV1,
)

_PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
_CALCULATION = frozenset(
    {
        "http://www.xbrl.org/2003/arcrole/summation-item",
        "https://xbrl.org/2023/arcrole/summation-item",
    }
)
_BALANCE = "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
_INCLUSIVE = _BALANCE + "IncludingDisposalGroupAndDiscontinuedOperations"
_CHANGE = _BALANCE + "PeriodIncreaseDecreaseIncludingExchangeRateEffect"
_FX = "us-gaap:EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
_INCLUSIVE_FX = _FX + "IncludingDisposalGroupAndDiscontinuedOperations"
_CASH_ONLY = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_CASH_ONLY_FX = "us-gaap:EffectOfExchangeRateOnCashAndCashEquivalents"
_ACTIVITIES: dict[str, str] = {
    "operating_cash_flow": "us-gaap:NetCashProvidedByUsedInOperatingActivities",
    "investing_cash_flow": "us-gaap:NetCashProvidedByUsedInInvestingActivities",
    "financing_cash_flow": "us-gaap:NetCashProvidedByUsedInFinancingActivities",
}
_DOCUMENTATION = {
    "http://fasb.org/us-gaap/2020-01-31": "300a67d101da98ab37f6a2583c898d64cf4975e35cd2c1da95a7ea31a0e06fad",
    "http://fasb.org/us-gaap/2021-01-31": "b6c606d758b73a7f4b4588879abc47c8f06e44af06c85289017e16ae48823f72",
    "http://fasb.org/us-gaap/2022": "a9d515b582ddab7961cfc5283c4d5799db03b6c4fbc6875bdb0fd31de482f0d2",
    "http://fasb.org/us-gaap/2023": "288ed00809b3f84f62ee82c93db6f063d4db09bdc4ee6d1654207a1865ded5e7",
    "http://fasb.org/us-gaap/2024": "96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872",
    "http://fasb.org/us-gaap/2025": "27f1d4ba06b0dcb0c91225db2ac746d5adefc167518fa3948abbdfb944dab019",
    "http://fasb.org/us-gaap/2026": "320b4eb074533a8f939d3db104153e9870c24a20e89fb32037ac30b44d07abb2",
}
_MONEY = re.compile(
    r"(?<![A-Za-z0-9])(?:[$€£]?[\s(−-]*\d[\d,]*(?:\.\d+)?\)?)(?![A-Za-z0-9])"
)


def cash_concepts(row_id: str) -> tuple[str, ...]:
    if row_id in _ACTIVITIES:
        return (_ACTIVITIES[row_id],)
    if row_id in {"cash_flow_beginning_balance", "cash_flow_ending_balance"}:
        return (_BALANCE, _INCLUSIVE, _CASH_ONLY)
    if row_id == "net_change_in_cash":
        return (_CHANGE, _CHANGE + "ContinuingOperations")
    if row_id == "effect_of_exchange_rates_on_cash":
        return (_FX, _INCLUSIVE_FX, _CASH_ONLY_FX)
    return ()


def bind_cash_fact(
    evidence: tuple[StatementCashEvidenceV1, ...], fact: CanonicalFactV1
) -> tuple[StatementCashScopeV1, StatementCashProofRefV1] | None:
    matches = []
    for proof in evidence:
        if not isinstance(proof, StatementCashProvedV1) or (
            proof.source.issuer_id != fact.issuer_id
            or proof.source.accession_number != fact.accession_number
            or proof.source.raw_content_hash != fact.source.content_hash
        ):
            continue
        for row in proof.rows:
            if row.row_id != fact.normalized_field:
                continue
            for item in proof.observations:
                if item.observation_digest in row.selected_observation_digests and (
                    item.concept == fact.concept
                    and item.context_id == fact.context.context_id
                    and item.unit == fact.unit
                    and item.value == fact.value
                    and item.period_start == fact.period_start
                    and item.instant == fact.instant
                    and item.period_end
                    == (fact.period_end if fact.instant is None else None)
                    and (None if item.decimals == "INF" else int(item.decimals))
                    == fact.decimals
                ):
                    matches.append(
                        (
                            item.scope,
                            StatementCashProofRefV1(
                                proof_digest=sha256_digest(proof),
                                observation_digest=item.observation_digest,
                                row_id=row.row_id,
                            ),
                        )
                    )
    return matches[0] if len(matches) == 1 else None


def cash_concept_scope(namespace: str, concept: str) -> StatementCashScopeV1 | None:
    """Interpret only exact concepts in independently checked taxonomy editions."""
    if namespace not in _DOCUMENTATION:
        return None
    year = int(namespace.rsplit("/", 1)[1][:4])
    modern = year >= 2025
    for role, name in _ACTIVITIES.items():
        if concept == name:
            activity: Literal["operating", "investing", "financing"] = (
                "operating"
                if role == "operating_cash_flow"
                else "investing"
                if role == "investing_cash_flow"
                else "financing"
            )
            return StatementCashActivityScopeV1(
                activity=activity,
                discontinued_operations="including",
            )
    if concept in {"us-gaap:RestrictedCashCurrent", "us-gaap:RestrictedCashNoncurrent"}:
        return StatementCashComponentScopeV1(
            component="restricted_cash_current"
            if concept.endswith("Current") and not concept.endswith("Noncurrent")
            else "restricted_cash_noncurrent"
        )
    if concept not in {
        _BALANCE,
        _INCLUSIVE,
        _CASH_ONLY,
        _CHANGE,
        _CHANGE + "ContinuingOperations",
        _FX,
        _INCLUSIVE_FX,
        _CASH_ONLY_FX,
    }:
        return None
    if (concept == _CHANGE + "ContinuingOperations" and year < 2023) or (
        concept == _CASH_ONLY_FX and modern
    ):
        return None
    measure: CashMeasure = (
        "balance"
        if concept in {_BALANCE, _INCLUSIVE, _CASH_ONLY}
        else ("reported_change" if concept.startswith(_CHANGE) else "exchange_effect")
    )
    disposal: CashInclusion = "not_specified"
    discontinued: CashInclusion = "not_specified"
    if concept in {_BALANCE, _FX, _CHANGE + "ContinuingOperations"}:
        disposal = "not_specified" if modern else "excluding"
        discontinued = "excluding"
    elif concept in {_INCLUSIVE, _INCLUSIVE_FX}:
        disposal = "not_specified" if modern else "including"
        discontinued = "including"
    elif concept == _CASH_ONLY and not modern:
        disposal = discontinued = "excluding"
    elif concept == _CHANGE and modern:
        discontinued = "including"
    return StatementCashMeasureScopeV1(
        measure=measure,
        restricted_cash="not_specified"
        if concept in {_CASH_ONLY, _CASH_ONLY_FX}
        else "including",
        disposal_group=disposal,
        discontinued_operations=discontinued,
    )


def _cell_witness(
    row: XbrlStatementRowV1, cell: XbrlStatementCellV1
) -> StatementCashCellWitnessV1:
    return StatementCashCellWitnessV1(
        document_name=row.document_name,
        document_hash=row.document_hash,
        table_path=row.table_path,
        row_path=row.row_path,
        cell_path=cell.cell_path,
        cell_digest=sha256_digest(cell),
    )


def _cell_columns(rows: tuple[XbrlStatementRowV1, ...]) -> dict[str, int]:
    columns: dict[str, int] = {}
    occupied: dict[int, int] = {}
    for row in sorted(rows, key=lambda item: item.row_index):
        next_occupied = {
            column: remaining - 1
            for column, remaining in occupied.items()
            if remaining > 1
        }
        column = 0
        for cell in row.cells:
            while column in occupied:
                column += 1
            columns[cell.cell_path] = column
            if cell.rowspan > 1:
                for position in range(column, column + cell.colspan):
                    next_occupied[position] = cell.rowspan - 1
            column += cell.colspan
        occupied = next_occupied
    return columns


def _scope_conflicts(left: StatementCashScopeV1, right: StatementCashScopeV1) -> bool:
    if not isinstance(left, StatementCashMeasureScopeV1) or not isinstance(
        right, StatementCashMeasureScopeV1
    ):
        return True
    if {left.restricted_cash, right.restricted_cash} == {"including", "excluding"}:
        return True
    return any(
        {a, b} == {"including", "excluding"}
        for a, b in (
            (left.disposal_group, right.disposal_group),
            (left.discontinued_operations, right.discontinued_operations),
        )
    )


def _period_header(text: str, period_ends: set[date]) -> bool:
    normalized = " ".join(text.strip().split())
    if period_ends and re.fullmatch(
        r"(?:(?:for (?:the )?|the ))?years? ended,?", normalized, re.IGNORECASE
    ):
        return True
    if normalized.isdigit() and len(normalized) == 4:
        return int(normalized) in {end.year for end in period_ends}
    for end in period_ends:
        if normalized == end.strftime("%B %d, %Y").replace(" 0", " "):
            return True
        month_day = re.escape(end.strftime("%B %d").replace(" 0", " "))
        if re.fullmatch(
            rf"(?:(?:for (?:the )?|the ))?years? ended {month_day},?",
            normalized,
            re.IGNORECASE,
        ):
            return True
    return False


def _boundary_caption(text: str, *, opening: bool) -> bool:
    beginning = re.search(r"\b(beginning|start)\b", text.lower()) is not None
    ending = re.search(r"\b(end|ending)\b", text.lower()) is not None
    return beginning and not ending if opening else ending and not beginning


def _cash_composition(
    original: OriginalIssuerEvidenceV1,
    *,
    boundary: StatementCashObservationV1,
    check_id: Literal["opening_cash_composition", "closing_cash_composition"],
    observation_issues: dict[str, str | None],
    primary_table: str,
) -> tuple[StatementCashRelationV1, tuple[StatementCashObservationV1, ...]]:
    structure = original.report.statement_structure
    assert structure is not None and structure.surface_evidence is not None
    assert boundary.instant is not None
    facts = {sha256_digest(fact): fact for fact in original.report.facts}
    namespace = boundary.namespace
    components = {
        _CASH_ONLY,
        "us-gaap:RestrictedCashCurrent",
        "us-gaap:RestrictedCashNoncurrent",
    }
    options = []
    for occurrence in structure.occurrences:
        fact = facts[occurrence.fact_digest]
        if (
            occurrence.hidden
            or occurrence.table_path in {None, primary_table}
            or fact.concept != boundary.concept
            or fact.instant != boundary.instant
            or observation_issues[occurrence.fact_digest] is not None
        ):
            continue
        caption = occurrence.row_text.lower()
        if not all(
            word in caption for word in ("presented", "consolidated", "cash flows")
        ):
            continue
        roles = {
            edge.role_uri
            for edge in structure.relationships
            if edge.arcrole in _CALCULATION and edge.from_concept == boundary.concept
        }
        for role in sorted(roles):
            edges = tuple(
                edge for edge in structure.relationships if edge.role_uri == role
            )
            children = tuple(
                edge
                for edge in edges
                if edge.arcrole in _CALCULATION
                and edge.from_concept == boundary.concept
            )
            if len(children) != 3 or {
                (edge.to_namespace, edge.to_concept, edge.weight) for edge in children
            } != {(namespace, concept, Decimal(1)) for concept in components}:
                continue
            if any(
                edge.target_role is not None
                or edge.from_namespace != namespace
                or edge.to_namespace != namespace
                for edge in children
            ):
                continue
            presentation = tuple(
                edge for edge in edges if edge.arcrole == _PRESENTATION
            )
            if not {
                (namespace, concept) for concept in components | {boundary.concept}
            } <= {(edge.to_namespace, edge.to_concept) for edge in presentation}:
                continue
            options.append((role, occurrence.document_name, occurrence.table_path))
    choices = sorted(set(options))
    unresolved = StatementCashUnresolvedRelationV1(
        check_id=check_id, issue_codes=("STATEMENT_CASH_COMPOSITION_UNRESOLVED",)
    )
    if len(choices) != 1:
        return unresolved, ()
    role, document, table = choices[0]
    rows = tuple(
        row
        for row in structure.surface_evidence.rows
        if row.document_name == document and row.table_path == table
    )
    columns = _cell_columns(rows)
    selected: dict[str, StatementCashObservationV1] = {}
    source_cells: dict[
        tuple[str, str | None], tuple[XbrlStatementRowV1, XbrlStatementCellV1]
    ] = {
        (digest, row.row_path): (row, cell)
        for row in rows
        for cell in row.cells
        if not cell.hidden
        for digest in cell.fact_digests
    }
    for concept in sorted(components | {boundary.concept}):
        candidates = [
            item
            for item in structure.occurrences
            if not item.hidden
            and item.document_name == document
            and item.table_path == table
            and facts[item.fact_digest].concept == concept
            and facts[item.fact_digest].instant == boundary.instant
        ]
        if not candidates or any(
            observation_issues[item.fact_digest] is not None
            or (item.fact_digest, item.row_path) not in source_cells
            for item in candidates
        ):
            return unresolved, ()
        if len({Decimal(facts[item.fact_digest].value) for item in candidates}) != 1:
            return StatementCashUnresolvedRelationV1(
                check_id=check_id, issue_codes=("STATEMENT_CASH_COMPOSITION_CONFLICT",)
            ), ()

        def precision_key(occurrence: XbrlFactOccurrenceV1) -> tuple[Decimal, str]:
            decimals = facts[occurrence.fact_digest].decimals
            assert decimals is not None
            return (
                Decimal("Infinity") if decimals == "INF" else Decimal(decimals),
                occurrence.fact_digest,
            )

        occurrence = max(candidates, key=precision_key)
        fact = facts[occurrence.fact_digest]
        assert fact.decimals is not None
        row, cell = source_cells[(occurrence.fact_digest, occurrence.row_path)]
        scope = cash_concept_scope(namespace, concept)
        assert scope is not None
        selected[concept] = StatementCashObservationV1(
            observation_digest=occurrence.fact_digest,
            concept=concept,
            namespace=namespace,
            context_id=fact.context_id,
            period_start=None,
            period_end=None,
            instant=fact.instant,
            unit="iso4217:USD",
            value=Decimal(fact.value),
            decimals=fact.decimals,
            scope=scope,
            occurrence_digests=tuple(
                sorted({sha256_digest(item) for item in candidates})
            ),
            source_cells=(_cell_witness(row, cell),),
        )
    note_total = selected[boundary.concept]
    if note_total.value != boundary.value:
        return StatementCashUnresolvedRelationV1(
            check_id=check_id,
            issue_codes=("STATEMENT_CASH_COMPOSITION_TOTAL_CONFLICT",),
        ), ()
    amount_cells = [
        cell
        for _, cell in source_cells.values()
        if any(
            digest in {item.observation_digest for item in selected.values()}
            for digest in cell.fact_digests
        )
    ]
    lower = max(columns[cell.cell_path] for cell in amount_cells)
    upper = min(columns[cell.cell_path] + cell.colspan for cell in amount_cells)
    if lower >= upper:
        return unresolved, ()
    first_monetary_row = min(
        row.row_index
        for (digest, _), (row, _) in source_cells.items()
        if facts[digest].is_numeric
    )
    for row in rows:
        for cell in row.cells:
            if (
                cell.hidden
                or columns[cell.cell_path] >= upper
                or columns[cell.cell_path] + cell.colspan <= lower
            ):
                continue
            if cell.nested_table or any(
                _MONEY.search(text) for _, text in cell.unmapped_text
            ):
                if row.row_index < first_monetary_row and _period_header(
                    cell.text, {boundary.instant}
                ):
                    continue
                return StatementCashUnresolvedRelationV1(
                    check_id=check_id,
                    issue_codes=("STATEMENT_CASH_UNTAGGED_MONETARY_CELL",),
                    witness_digests=(sha256_digest(cell),),
                ), ()
            if any(
                facts[digest].is_numeric
                and (
                    facts[digest].unit != "iso4217:USD"
                    or facts[digest].instant != boundary.instant
                    or facts[digest].concept not in components | {boundary.concept}
                )
                for digest in cell.fact_digests
            ):
                return unresolved, ()
    edges = tuple(edge for edge in structure.relationships if edge.role_uri == role)
    return StatementCashSupportedRelationV1(
        check_id=check_id,
        operands=CashCompositionOperandsV1(
            kind=check_id,
            cash_and_equivalents=selected[_CASH_ONLY].observation_digest,
            restricted_current=selected[
                "us-gaap:RestrictedCashCurrent"
            ].observation_digest,
            restricted_noncurrent=selected[
                "us-gaap:RestrictedCashNoncurrent"
            ].observation_digest,
            reported_total=boundary.observation_digest,
        ),
        presentation_edge_digests=tuple(
            sorted(
                sha256_digest(edge) for edge in edges if edge.arcrole == _PRESENTATION
            )
        ),
        calculation_edge_digests=tuple(
            sorted(
                sha256_digest(edge)
                for edge in edges
                if edge.arcrole in _CALCULATION
                and edge.from_concept == boundary.concept
            )
        ),
        covered_row_digests=tuple(sorted(sha256_digest(row) for row in rows)),
    ), tuple(selected[concept] for concept in sorted(components))


class _Unproved(ValueError):
    def __init__(self, code: str, *witnesses: StatementCashRejectedWitnessV1) -> None:
        self.code, self.witnesses = code, tuple(witnesses)


@dataclass(frozen=True)
class _CashColumn:
    original: OriginalIssuerEvidenceV1
    period: tuple[date, date]
    namespace: str
    table: str
    presented: set[str]
    facts: dict[str, ParsedXbrlFactV1]
    observation_issues: dict[str, str | None]
    detail_observation_issues: dict[str, str | None]
    occurrences: tuple[XbrlFactOccurrenceV1, ...]
    rows: tuple[XbrlStatementRowV1, ...]
    columns: dict[str, int]
    cells: dict[tuple[str, str | None], tuple[XbrlStatementRowV1, XbrlStatementCellV1]]
    amount_column: int
    amount_end: int
    presentation: tuple[XbrlStatementRelationshipV1, ...]
    calculation: tuple[XbrlStatementRelationshipV1, ...]


def _cash_section_members(
    edges: tuple[XbrlStatementRelationshipV1, ...], root: tuple[str, str]
) -> set[tuple[str, str]]:
    children: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for edge in edges:
        if edge.arcrole in _CALCULATION and (
            edge.weight is None or not edge.weight.is_finite() or edge.weight == 0
        ):
            continue
        children.setdefault((edge.from_namespace, edge.from_concept), set()).add(
            (edge.to_namespace, edge.to_concept)
        )
    found: set[tuple[str, str]] = set()
    pending = [root]
    while pending:
        item = pending.pop()
        if item in found:
            continue
        found.add(item)
        pending.extend(children.get(item, ()))
    return found


def _cash_column_unclassified(
    column: _CashColumn,
    decisions: tuple[StatementCashRowDecisionV1, ...],
    observed: set[str],
) -> tuple[StatementCashRejectedWitnessV1, ...]:
    """Exclude details only with source network membership and a visible section."""
    all_cash_concepts = {
        concept for role in CASH_ROW_IDS for concept in cash_concepts(role)
    }
    explained = (
        observed
        | {digest for row in decisions for digest in row.selected_observation_digests}
        | {
            witness.observation_digest
            for row in decisions
            for witness in row.rejected
            if witness.observation_digest is not None
        }
    )
    rows = sorted(column.rows, key=lambda row: row.row_index)
    headers = {
        row.row_index: " ".join(
            " ".join(cell.text for cell in row.cells).lower().split()
        ).rstrip(":")
        for row in rows
        if not any(cell.fact_digests or cell.nil_fact_digests for cell in row.cells)
    }
    groups: list[tuple[int, int, set[tuple[str, str]]]] = []
    for activity, concept in _ACTIVITIES.items():
        word = activity.removesuffix("_cash_flow")
        terms = _cash_section_members(column.calculation, (column.namespace, concept))
        presented = set().union(
            *(
                _cash_section_members(
                    column.presentation,
                    (column.namespace, concept + suffix + "Abstract"),
                )
                for suffix in ("", "ContinuingOperations")
                if concept + suffix + "Abstract" in column.presented
            )
        )
        totals = {
            row.row_index
            for (digest, _), (row, cell) in column.cells.items()
            if column.facts[digest].concept == concept
            and (column.facts[digest].period_start, column.facts[digest].period_end)
            == column.period
            and column.columns[cell.cell_path] < column.amount_end
            and column.columns[cell.cell_path] + cell.colspan > column.amount_column
        }
        heading_pattern = rf"(?:cash flows? from )?{word}(?: activities)?"
        if word == "operating":
            heading_pattern += "|operations"
        matching = [
            index
            for index, text in headers.items()
            if re.fullmatch(heading_pattern, text)
        ]
        if len(totals) == 1:
            total = next(iter(totals))
            preceding = [index for index in matching if index < total]
            if len(preceding) == 1:
                groups.append((preceding[0], total, terms & presented))
    closing = next(row for row in decisions if row.row_id == "cash_flow_ending_balance")
    closing_rows = {
        row.row_index
        for (digest, _), (row, cell) in column.cells.items()
        if digest in closing.selected_observation_digests
        and column.columns[cell.cell_path] < column.amount_end
        and column.columns[cell.cell_path] + cell.colspan > column.amount_column
    }
    supplemental: list[tuple[int, int, set[tuple[str, str]]]] = []
    if len(closing_rows) == 1:
        closing_index = next(iter(closing_rows))
        for root, pattern in (
            (
                "us-gaap:SupplementalCashFlowInformationAbstract",
                r"supplemental (?:cash flow (?:information|disclosures?)|disclosures?)",
            ),
            (
                "us-gaap:NoncashInvestingAndFinancingItemsAbstract",
                r"supplemental non[ -]?cash investing and financing activities",
            ),
        ):
            if root not in column.presented:
                continue
            members = _cash_section_members(
                column.presentation, (column.namespace, root)
            )
            for index, text in headers.items():
                if index > closing_index and re.fullmatch(pattern, text):
                    following = [
                        other
                        for other in headers
                        if other > index
                        and re.search(r"\bsupplemental\b", headers[other])
                    ]
                    supplemental.append(
                        (
                            index,
                            min(
                                following,
                                default=max(row.row_index for row in rows) + 1,
                            ),
                            members,
                        )
                    )
    change_children = {
        (edge.to_namespace, edge.to_concept)
        for edge in column.calculation
        if edge.from_concept in cash_concepts("net_change_in_cash")
    }
    rejected = []
    first_numeric_row = min(
        row.row_index
        for (digest, _), (row, _) in column.cells.items()
        if column.facts[digest].is_numeric
    )
    period_ends = {
        fact.period_end
        for fact in column.facts.values()
        if fact.concept in _ACTIVITIES.values() and fact.period_end is not None
    }
    for row in rows:
        for cell in row.cells:
            if (
                cell.hidden
                or column.columns[cell.cell_path] >= column.amount_end
                or column.columns[cell.cell_path] + cell.colspan <= column.amount_column
            ):
                continue
            unknown = bool(cell.nil_fact_digests) or (
                not cell.fact_digests
                and bool(cell.text.strip())
                and column.columns[cell.cell_path] >= column.amount_column
                and cell.text.strip() not in {"$", "(", ")"}
                and not (
                    row.row_index < first_numeric_row
                    and _period_header(cell.text, period_ends)
                )
            )
            for digest in cell.fact_digests:
                fact = column.facts[digest]
                if fact.concept in all_cash_concepts:
                    if digest not in explained:
                        unknown = True
                    continue
                if not fact.is_numeric:
                    continue
                key = (fact.namespace_uri or "", fact.concept)
                memberships = sum(
                    lower < row.row_index < upper and key in members
                    for lower, upper, members in (*groups, *supplemental)
                )
                issue = column.detail_observation_issues[digest]
                if (
                    issue is not None
                    or (fact.period_start, fact.period_end) != column.period
                    or key in change_children
                    or memberships != 1
                ):
                    unknown = True
            if unknown:
                rejected.append(
                    StatementCashRejectedWitnessV1(
                        reason_code="STATEMENT_CASH_UNCLASSIFIED_MONETARY_CELL",
                        source_cell=_cell_witness(row, cell),
                    )
                )
    return tuple(rejected)


def _select_cash_rows(
    column: _CashColumn,
) -> tuple[
    dict[str, StatementCashObservationV1], tuple[StatementCashRowDecisionV1, ...]
]:
    observed: dict[str, StatementCashObservationV1] = {}
    decisions = []
    for row_id in CASH_ROW_IDS:
        concepts = set(cash_concepts(row_id))
        candidates = []
        rejected = []
        relevant_rejected = []
        for occurrence in column.occurrences:
            fact = column.facts[occurrence.fact_digest]
            if fact.concept not in concepts:
                continue
            opening = row_id == "cash_flow_beginning_balance"
            ending = row_id == "cash_flow_ending_balance"
            matches = (
                fact.instant
                == (
                    column.period[0] - timedelta(days=1)
                    if opening
                    else column.period[1]
                )
                if opening or ending
                else (fact.period_start, fact.period_end) == column.period
                and fact.instant is None
            )
            row, cell = column.cells[occurrence.fact_digest, occurrence.row_path]
            in_column = (
                column.columns[cell.cell_path] < column.amount_end
                and column.columns[cell.cell_path] + cell.colspan > column.amount_column
            )
            if not matches:
                if in_column and not (opening or ending):
                    relevant_rejected.append(
                        StatementCashRejectedWitnessV1(
                            reason_code="STATEMENT_CASH_ROW_PERIOD_MISMATCH",
                            observation_digest=occurrence.fact_digest,
                            source_cell=_cell_witness(row, cell),
                        )
                    )
                continue
            issue = column.observation_issues[occurrence.fact_digest]
            if issue is None and (
                fact.concept not in column.presented
                or column.columns[cell.cell_path] >= column.amount_end
                or column.columns[cell.cell_path] + cell.colspan <= column.amount_column
            ):
                issue = "STATEMENT_CASH_PRIMARY_MEMBERSHIP_UNRESOLVED"
            if issue is None and (opening or ending):
                label = "periodStartLabel" if opening else "periodEndLabel"
                if not any(
                    (
                        edge.to_concept == fact.concept
                        and edge.preferred_label
                        == "http://www.xbrl.org/2003/role/" + label
                        for edge in column.presentation
                    )
                ):
                    issue = "STATEMENT_CASH_BOUNDARY_ROLE_UNRESOLVED"
                caption = " ".join(
                    (
                        part.text
                        for part in row.cells
                        if column.columns[part.cell_path] + part.colspan
                        <= column.amount_column
                    )
                )
                if not _boundary_caption(caption, opening=opening):
                    issue = "STATEMENT_CASH_BOUNDARY_ROLE_UNRESOLVED"
            scope = cash_concept_scope(column.namespace, fact.concept)
            if scope is None:
                issue = "STATEMENT_CASH_CONCEPT_UNSUPPORTED"
            if occurrence.fact_digest in cell.nil_fact_digests:
                issue = "STATEMENT_CASH_NIL_INPUT"
            if issue is not None:
                rejected.append(
                    StatementCashRejectedWitnessV1(
                        reason_code=issue,
                        observation_digest=occurrence.fact_digest,
                        source_cell=_cell_witness(row, cell),
                    )
                )
                if in_column:
                    relevant_rejected.append(rejected[-1])
                continue
            assert scope is not None
            assert fact.decimals is not None
            all_occurrences = tuple(
                (
                    item
                    for item in column.occurrences
                    if item.fact_digest == occurrence.fact_digest
                )
            )
            observed[occurrence.fact_digest] = StatementCashObservationV1(
                observation_digest=occurrence.fact_digest,
                concept=fact.concept,
                namespace=column.namespace,
                context_id=fact.context_id,
                period_start=fact.period_start,
                period_end=fact.period_end,
                instant=fact.instant,
                unit="iso4217:USD",
                value=Decimal(fact.value),
                decimals=fact.decimals,
                scope=scope,
                occurrence_digests=tuple(
                    sorted({sha256_digest(item) for item in all_occurrences})
                ),
                source_cells=(_cell_witness(row, cell),),
            )
            candidates.append(occurrence.fact_digest)
        candidates = sorted(set(candidates))
        category: CashRowCategory = (
            "selected" if candidates else "invalid" if rejected else "missing"
        )
        reasons: tuple[str, ...] = ()
        if relevant_rejected:
            category = "invalid"
            rejected.extend(item for item in relevant_rejected if item not in rejected)
            reasons = tuple(sorted({item.reason_code for item in relevant_rejected}))
        elif not candidates:
            reasons = tuple(sorted({item.reason_code for item in rejected})) or (
                "MAPPING_STATEMENT_ROW_NOT_PRESENTED",
            )
        elif (
            len(
                {
                    (
                        observed[digest].concept,
                        observed[digest].value,
                        sha256_digest(observed[digest].scope),
                    )
                    for digest in candidates
                }
            )
            != 1
        ):
            category, reasons = (
                "semantic_conflict",
                ("STATEMENT_CASH_OBSERVATION_CONFLICT",),
            )
        decisions.append(
            StatementCashRowDecisionV1(
                row_id=row_id,
                category=category,
                selected_observation_digests=tuple(candidates)
                if category == "selected"
                else (),
                reason_codes=reasons,
                rejected=tuple(rejected),
            )
        )
    unclassified = _cash_column_unclassified(column, tuple(decisions), set(observed))
    if unclassified:
        decisions = [
            row.model_copy(
                update={
                    "category": "unsupported",
                    "selected_observation_digests": (),
                    "reason_codes": ("STATEMENT_CASH_UNCLASSIFIED_MONETARY_CELL",),
                    "rejected": (*row.rejected, *unclassified),
                }
            )
            if row.row_id == "effect_of_exchange_rates_on_cash"
            else row
            for row in decisions
        ]
    return observed, tuple(decisions)


def _primary_cash_relations(
    column: _CashColumn,
    observed: dict[str, StatementCashObservationV1],
    decisions: tuple[StatementCashRowDecisionV1, ...],
) -> dict[CashCheckId, StatementCashRelationV1]:
    by_row = {row.row_id: row for row in decisions}
    chosen: dict[str, str] = {
        row.row_id: row.selected_observation_digests[0]
        for row in decisions
        if row.category == "selected"
    }
    relations: dict[CashCheckId, StatementCashRelationV1] = {
        check_id: StatementCashUnresolvedRelationV1(
            check_id=check_id,
            issue_codes=("STATEMENT_CASH_RELATION_INPUT_UNAVAILABLE",),
        )
        for check_id in CASH_CHECK_IDS
    }
    edge_digests = tuple(sorted({sha256_digest(edge) for edge in column.presentation}))
    row_digests = tuple(sorted((sha256_digest(row) for row in column.rows)))
    required = {
        "operating_cash_flow",
        "investing_cash_flow",
        "financing_cash_flow",
        "net_change_in_cash",
    }
    if required <= chosen.keys():
        change = observed[chosen["net_change_in_cash"]]
        children = tuple(
            (edge for edge in column.calculation if edge.from_concept == change.concept)
        )
        expected = {_ACTIVITIES[row] for row in _ACTIVITIES}
        has_fx = "effect_of_exchange_rates_on_cash" in chosen
        if has_fx:
            expected.add(observed[chosen["effect_of_exchange_rates_on_cash"]].concept)
        absent_fx = by_row["effect_of_exchange_rates_on_cash"].category == "missing"
        change_scope = change.scope
        population_conflict = (
            isinstance(change_scope, StatementCashMeasureScopeV1)
            and change_scope.discontinued_operations == "excluding"
            and any(
                (
                    isinstance(
                        activity_scope := observed[chosen[row]].scope,
                        StatementCashActivityScopeV1,
                    )
                    and activity_scope.discontinued_operations == "including"
                    for row in _ACTIVITIES
                )
            )
        )
        pairs = {(edge.to_namespace, edge.to_concept, edge.weight) for edge in children}
        if (
            (has_fx or absent_fx)
            and (not population_conflict)
            and (
                pairs
                == {(column.namespace, concept, Decimal(1)) for concept in expected}
            )
            and (len(children) == len(pairs))
        ):
            activities = CashActivitiesOnlyOperandsV1(
                operating=chosen["operating_cash_flow"],
                investing=chosen["investing_cash_flow"],
                financing=chosen["financing_cash_flow"],
                reported_change=chosen["net_change_in_cash"],
            )
            operands = (
                CashActivitiesWithFxOperandsV1(
                    operating=activities.operating,
                    investing=activities.investing,
                    financing=activities.financing,
                    reported_change=activities.reported_change,
                    reported_fx=chosen["effect_of_exchange_rates_on_cash"],
                )
                if has_fx
                else activities
            )
            relations["cash_categories_to_reported_change"] = (
                StatementCashSupportedRelationV1(
                    check_id="cash_categories_to_reported_change",
                    operands=operands,
                    presentation_edge_digests=edge_digests,
                    calculation_edge_digests=tuple(
                        sorted((sha256_digest(edge) for edge in children))
                    ),
                    covered_row_digests=row_digests,
                )
            )
    if {
        "cash_flow_beginning_balance",
        "cash_flow_ending_balance",
        "net_change_in_cash",
    } <= chosen.keys():
        opening = observed[chosen["cash_flow_beginning_balance"]]
        closing = observed[chosen["cash_flow_ending_balance"]]
        change = observed[chosen["net_change_in_cash"]]
        conflict = opening.scope != closing.scope or _scope_conflicts(
            opening.scope, change.scope
        )
        restricted_unresolved = any(
            isinstance(item.scope, StatementCashMeasureScopeV1)
            and item.scope.restricted_cash == "not_specified"
            for item in (opening, closing, change)
        )
        if "effect_of_exchange_rates_on_cash" in chosen:
            conflict |= _scope_conflicts(
                opening.scope,
                observed[chosen["effect_of_exchange_rates_on_cash"]].scope,
            )
        if conflict:
            relations["reported_cash_change"] = StatementCashUnresolvedRelationV1(
                check_id="reported_cash_change",
                issue_codes=("STATEMENT_CASH_DISPOSAL_SCOPE_CONFLICT",),
                witness_digests=tuple(
                    sorted(
                        {
                            opening.observation_digest,
                            closing.observation_digest,
                            change.observation_digest,
                            *(
                                [chosen["effect_of_exchange_rates_on_cash"]]
                                if "effect_of_exchange_rates_on_cash" in chosen
                                else []
                            ),
                        }
                    )
                ),
            )
        elif restricted_unresolved:
            relations["reported_cash_change"] = StatementCashUnresolvedRelationV1(
                check_id="reported_cash_change",
                issue_codes=("STATEMENT_CASH_RESTRICTED_SCOPE_UNRESOLVED",),
            )
        elif isinstance(
            relations["cash_categories_to_reported_change"],
            StatementCashSupportedRelationV1,
        ) and any(
            (
                edge.to_concept == change.concept
                and edge.preferred_label == "http://www.xbrl.org/2003/role/totalLabel"
                for edge in column.presentation
            )
        ):
            relations["reported_cash_change"] = StatementCashSupportedRelationV1(
                check_id="reported_cash_change",
                operands=CashEndpointOperandsV1(
                    opening=opening.observation_digest,
                    reported_change=change.observation_digest,
                    closing=closing.observation_digest,
                ),
                presentation_edge_digests=edge_digests,
                calculation_edge_digests=(),
                covered_row_digests=row_digests,
            )
    subtotal = relations["cash_categories_to_reported_change"]
    if (
        "effect_of_exchange_rates_on_cash" in chosen
        and isinstance(
            relations["reported_cash_change"], StatementCashSupportedRelationV1
        )
        and isinstance(subtotal, StatementCashSupportedRelationV1)
    ):
        relations["cash_rollforward_with_fx"] = StatementCashSupportedRelationV1(
            check_id="cash_rollforward_with_fx",
            operands=CashRollforwardOperandsV1(
                opening=chosen["cash_flow_beginning_balance"],
                operating=chosen["operating_cash_flow"],
                investing=chosen["investing_cash_flow"],
                financing=chosen["financing_cash_flow"],
                reported_fx=chosen["effect_of_exchange_rates_on_cash"],
                closing=chosen["cash_flow_ending_balance"],
            ),
            presentation_edge_digests=edge_digests,
            calculation_edge_digests=subtotal.calculation_edge_digests,
            covered_row_digests=row_digests,
        )
    composition_roles: tuple[
        tuple[
            Literal["opening_cash_composition", "closing_cash_composition"], CashRowId
        ],
        ...,
    ] = (
        ("opening_cash_composition", "cash_flow_beginning_balance"),
        ("closing_cash_composition", "cash_flow_ending_balance"),
    )
    for check_id, row_id in composition_roles:
        if row_id in chosen:
            relation, components = _cash_composition(
                column.original,
                boundary=observed[chosen[row_id]],
                check_id=check_id,
                observation_issues=column.observation_issues,
                primary_table=column.table,
            )
            relations[check_id] = relation
            for component in components:
                observed[component.observation_digest] = component
    return relations


def prove_cash_period(
    original: OriginalIssuerEvidenceV1,
    *,
    primary_table: tuple[str, str, str, set[str]],
    period: tuple[date, date],
    namespace: str,
    observation_issues: dict[str, str | None],
    detail_observation_issues: dict[str, str | None],
    cutoff_at: datetime,
) -> StatementCashEvidenceV1:
    """Consume a selected source table and the primary boundary's fact validation."""
    structure = original.report.statement_structure
    surface = structure.surface_evidence if structure is not None else None
    source = StatementCashSourceV1(
        issuer_id=original.source.cik,
        accession_number=original.source.accession_number,
        source_url=original.source.uri,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        parser_report_digest=original.report.replay_digest(),
        structure_digest=structure.digest if structure is not None else None,
        surface_digest=sha256_digest(surface) if surface is not None else None,
        taxonomy_namespace=namespace,
        taxonomy_documentation_digest=_DOCUMENTATION.get(namespace),
        source_documents=tuple(
            sorted(
                {
                    (item.document_name, item.document_hash)
                    for item in structure.occurrences
                }
            )
        )
        if structure is not None
        else (),
        period_start=period[0],
        period_end=period[1],
        cutoff_at=cutoff_at,
        available_at=original.source.available_at,
    )
    try:
        if (
            original.status != "matched"
            or original.source.available_at > cutoff_at
            or (
                original.report.source_content_hash != original.source.parser_input_hash
            )
            or original.report_period_end is None
            or period[1] > original.report_period_end
            or not 300 <= (period[1] - period[0]).days <= 380
        ):
            raise _Unproved("STATEMENT_CASH_SOURCE_IDENTITY_MISMATCH")
        if namespace not in _DOCUMENTATION:
            raise _Unproved("STATEMENT_CASH_NAMESPACE_UNSUPPORTED")
        if (
            structure is None
            or surface is None
            or (
                surface.parser_input_hash != original.source.parser_input_hash
                or structure.parser_input_hash != original.source.parser_input_hash
            )
        ):
            raise _Unproved("STATEMENT_CASH_SOURCE_EVIDENCE_UNAVAILABLE")
        facts = {sha256_digest(fact): fact for fact in original.report.facts}
        if (
            set(observation_issues) != facts.keys()
            or {item.fact_digest for item in structure.occurrences} != facts.keys()
        ):
            raise _Unproved("STATEMENT_CASH_PARSER_OMISSION")
        role, document, table, presented = primary_table
        occurrences = tuple(
            item
            for item in structure.occurrences
            if item.document_name == document
            and item.table_path == table
            and not item.hidden
        )
        rows = tuple(
            row
            for row in surface.rows
            if row.document_name == document and row.table_path == table
        )
        if not rows or len({row.row_path for row in rows}) != len(rows):
            raise _Unproved("STATEMENT_CASH_SURFACE_COVERAGE_UNRESOLVED")
        columns = _cell_columns(rows)
        cells: dict[
            tuple[str, str | None], tuple[XbrlStatementRowV1, XbrlStatementCellV1]
        ] = {
            (digest, row.row_path): (row, cell)
            for row in rows
            for cell in row.cells
            if not cell.hidden
            for digest in cell.fact_digests
        }
        if any((item.fact_digest, item.row_path) not in cells for item in occurrences):
            raise _Unproved("STATEMENT_CASH_PARSER_OMISSION")
        current_digests = {
            digest
            for digest, fact in facts.items()
            if (fact.period_start, fact.period_end) == period
        }
        anchor_columns = {
            (columns[cell.cell_path], columns[cell.cell_path] + cell.colspan)
            for (digest, _), (row, cell) in cells.items()
            if digest in current_digests
            and facts[digest].concept in _ACTIVITIES.values()
        }
        if len(anchor_columns) != 1:
            raise _Unproved("STATEMENT_CASH_AMOUNT_COLUMN_UNRESOLVED")
        amount_column, amount_end = next(iter(anchor_columns))
        first_monetary_row = min(
            row.row_index
            for (digest, _), (row, _) in cells.items()
            if facts[digest].is_numeric and facts[digest].unit == "iso4217:USD"
        )
        period_ends = {
            fact.period_end
            for fact in facts.values()
            if fact.concept in _ACTIVITIES.values() and fact.period_end is not None
        }
        for row in rows:
            for cell in row.cells:
                if (
                    cell.hidden
                    or columns[cell.cell_path] >= amount_end
                    or columns[cell.cell_path] + cell.colspan <= amount_column
                ):
                    continue
                if cell.nested_table or any(
                    _MONEY.search(text) for _, text in cell.unmapped_text
                ):
                    if (
                        not cell.fact_digests
                        and row.row_index < first_monetary_row
                        and _period_header(cell.text, period_ends)
                    ):
                        continue
                    raise _Unproved(
                        "STATEMENT_CASH_UNTAGGED_MONETARY_CELL",
                        StatementCashRejectedWitnessV1(
                            reason_code="STATEMENT_CASH_UNTAGGED_MONETARY_CELL",
                            source_cell=_cell_witness(row, cell),
                        ),
                    )
        edges = tuple(edge for edge in structure.relationships if edge.role_uri == role)
        if any(
            edge.target_role is not None
            or (
                edge.from_concept.startswith("us-gaap:")
                and edge.from_namespace != namespace
                or edge.to_concept.startswith("us-gaap:")
                and edge.to_namespace != namespace
            )
            for edge in edges
        ):
            raise _Unproved("STATEMENT_CASH_NETWORK_CONFLICT")
        presentation = tuple(edge for edge in edges if edge.arcrole == _PRESENTATION)
        calculation = tuple(edge for edge in edges if edge.arcrole in _CALCULATION)
        column = _CashColumn(
            original=original,
            period=period,
            namespace=namespace,
            table=table,
            presented=presented,
            facts=facts,
            observation_issues=observation_issues,
            detail_observation_issues=detail_observation_issues,
            occurrences=occurrences,
            rows=rows,
            columns=columns,
            cells=cells,
            amount_column=amount_column,
            amount_end=amount_end,
            presentation=presentation,
            calculation=calculation,
        )
        observed, decisions = _select_cash_rows(column)
        relations = _primary_cash_relations(column, observed, decisions)
        row_digests = tuple(sorted(sha256_digest(row) for row in rows))
        return StatementCashProvedV1(
            source=source,
            role_uri=role,
            document_name=document,
            table_path=table,
            amount_column=amount_column,
            observations=tuple(observed[key] for key in sorted(observed)),
            rows=decisions,
            relations=tuple(relations[key] for key in CASH_CHECK_IDS),
            covered_row_digests=row_digests,
        )
    except _Unproved as error:
        return StatementCashRefusedV1(
            source=source, issue_codes=(error.code,), witnesses=error.witnesses
        )
