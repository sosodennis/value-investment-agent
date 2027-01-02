"""Source-bound, disjoint balance-sheet claims. No amounts are inferred."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal

from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import OriginalIssuerEvidenceV1
from .primary_statement_scope import (
    primary_monetary_fact_issue,
    primary_statement_table,
)
from .serialization import sha256_digest
from .statement_equity_contracts import (
    EquityScope,
    StatementEquityEvidenceV1,
    StatementEquityEquationV1,
    StatementEquityObservationV1,
    StatementEquityProvedV1,
    StatementEquityRefusedV1,
    StatementEquitySourceV1,
    StatementEquityTermV1,
)

_CALC = frozenset(
    {
        "http://www.xbrl.org/2003/arcrole/summation-item",
        "https://xbrl.org/2023/arcrole/summation-item",
    }
)
_NAMESPACES = frozenset(
    [f"http://fasb.org/us-gaap/{year}" for year in range(2022, 2027)]
    + [f"http://fasb.org/us-gaap/{year}-01-31" for year in range(2020, 2022)]
)
_SCOPES: dict[str, tuple[EquityScope, ...]] = {
    "us-gaap:Liabilities": ("liabilities",),
    "us-gaap:StockholdersEquity": ("parent_permanent",),
    "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": (
        "parent_permanent",
        "nci_permanent",
    ),
    "us-gaap:MinorityInterest": ("nci_permanent",),
    "us-gaap:NonredeemableNoncontrollingInterest": ("nci_permanent",),
    "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount": ("nci_temporary",),
    "us-gaap:TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests": (
        "parent_temporary",
        "nci_temporary",
    ),
    "us-gaap:TemporaryEquityCarryingAmountAttributableToParent": ("parent_temporary",),
}
_ASSETS = "us-gaap:Assets"
_LIABILITIES = "us-gaap:Liabilities"
_PARENT = "us-gaap:StockholdersEquity"
_TOTAL = "us-gaap:LiabilitiesAndStockholdersEquity"
_DISCLOSURE = "us-gaap:CommitmentsAndContingencies"
_ALL_SCOPES: frozenset[EquityScope] = frozenset(
    {
        "liabilities",
        "parent_permanent",
        "nci_permanent",
        "parent_temporary",
        "nci_temporary",
    }
)


class _Unproved(ValueError):
    def __init__(self, code: str, *witnesses: str) -> None:
        self.code, self.witnesses = code, tuple(sorted(set(witnesses)))


def prove_balance_sheet_equity(
    original: OriginalIssuerEvidenceV1, *, instant: date, cutoff_at: datetime
) -> StatementEquityEvidenceV1:
    structure = original.report.statement_structure
    surface = structure.surface_evidence if structure is not None else None
    source = StatementEquitySourceV1(
        issuer_id=original.source.cik,
        accession_number=original.source.accession_number,
        source_url=original.source.uri,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        parser_report_digest=original.report.replay_digest(),
        instant=instant,
        cutoff_at=cutoff_at,
        available_at=original.source.available_at,
        structure_digest=structure.digest if structure is not None else None,
        surface_digest=sha256_digest(surface) if surface is not None else None,
    )
    try:
        if (
            original.status != "matched"
            or original.report_period_end is None
            or original.source.available_at > cutoff_at
            or instant > original.report_period_end
        ):
            raise _Unproved("STATEMENT_EQUITY_SOURCE_IDENTITY_MISMATCH")
        if (
            structure is None
            or surface is None
            or (surface.parser_input_hash != original.source.parser_input_hash)
        ):
            raise _Unproved("STATEMENT_EQUITY_SOURCE_EVIDENCE_UNAVAILABLE")
        facts = {sha256_digest(fact): fact for fact in original.report.facts}
        namespaces = {
            fact.namespace_uri for fact in facts.values() if fact.concept == _ASSETS
        }
        if len(namespaces) != 1 or not namespaces <= _NAMESPACES:
            raise _Unproved("STATEMENT_EQUITY_NAMESPACE_UNSUPPORTED")
        namespace = next(iter(namespaces))
        assert namespace is not None
        periods = {
            (fact.period_start, fact.period_end)
            for fact in facts.values()
            if fact.concept == "dei:DocumentPeriodEndDate"
            and fact.period_start is not None
            and fact.period_end is not None
        }
        if len(periods) != 1:
            raise _Unproved("STATEMENT_EQUITY_PRIMARY_SCOPE_UNRESOLVED")
        choice = primary_statement_table(
            structure,
            facts,
            original,
            namespace,
            "balance_sheet",
            next(iter(periods)),
        )
        if choice is None:
            raise _Unproved("STATEMENT_EQUITY_PRIMARY_SCOPE_UNRESOLVED")
        role, document, table, presented = choice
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
            raise _Unproved("STATEMENT_EQUITY_SURFACE_COVERAGE_UNRESOLVED")
        cells = {
            digest: (row, cell)
            for row in rows
            for cell in row.cells
            for digest in cell.fact_digests
        }
        if not {item.fact_digest for item in occurrences} <= set(cells):
            raise _Unproved("STATEMENT_EQUITY_PARSER_OMISSION")
        nils = {
            digest
            for row in rows
            for cell in row.cells
            for digest in cell.nil_fact_digests
        }
        nils.update(surface.nil_fact_digests)
        edges = tuple(
            edge
            for edge in structure.relationships
            if edge.arcrole in _CALC and edge.role_uri == role
        )
        graph: dict[str, list[tuple[str, Decimal | None]]] = {}
        for edge in edges:
            if edge.target_role is not None or (
                edge.from_concept.startswith("us-gaap:")
                and edge.from_namespace != namespace
                or edge.to_concept.startswith("us-gaap:")
                and edge.to_namespace != namespace
            ):
                raise _Unproved(
                    "STATEMENT_EQUITY_NETWORK_CONFLICT", sha256_digest(edge)
                )
            pair = (edge.to_concept, edge.weight)
            if pair not in graph.setdefault(edge.from_concept, []):
                graph[edge.from_concept].append(pair)

        def descendants(concept: str, path: frozenset[str] = frozenset()) -> set[str]:
            if concept in path:
                raise _Unproved("STATEMENT_EQUITY_NETWORK_CONFLICT")
            result = {concept}
            for child, _ in graph.get(concept, ()):
                result.update(descendants(child, path | {concept}))
            return result

        all_nodes = descendants(_TOTAL)
        if not {_TOTAL, _LIABILITIES, _PARENT} <= all_nodes:
            raise _Unproved("STATEMENT_EQUITY_NETWORK_INCOMPLETE")
        selected: dict[str, StatementEquityObservationV1] = {}

        def observation(
            concept: str, *, primary: bool = True
        ) -> StatementEquityObservationV1:
            candidates: list[tuple[str, ParsedXbrlFactV1]] = []
            for digest, fact in facts.items():
                if (
                    fact.concept != concept
                    or fact.instant != instant
                    or fact.dimensions
                ):
                    continue
                if primary and digest not in cells:
                    continue
                reason = primary_monetary_fact_issue(fact, original, namespace)
                if reason is not None or digest in nils or not fact.value.strip():
                    raise _Unproved("STATEMENT_EQUITY_COMPONENT_UNAVAILABLE", digest)
                candidates.append((digest, fact))
            if not candidates:
                raise _Unproved("STATEMENT_EQUITY_COMPONENT_UNAVAILABLE")
            if len({Decimal(fact.value) for _, fact in candidates}) != 1:
                raise _Unproved(
                    "STATEMENT_EQUITY_COMPONENT_CONFLICT",
                    *(digest for digest, _ in candidates),
                )
            if concept in selected:
                if selected[concept].value != Decimal(candidates[0][1].value):
                    raise _Unproved("STATEMENT_EQUITY_COMPONENT_CONFLICT")
                return selected[concept]
            digest, fact = min(
                candidates,
                key=lambda pair: (
                    -int(pair[1].decimals or "")
                    if pair[1].decimals != "INF"
                    else -1_000_000,
                    pair[0],
                ),
            )
            locations = tuple(
                item
                for item in structure.occurrences
                if item.fact_digest == digest and not item.hidden
            )
            if not locations or primary and concept not in presented:
                raise _Unproved("STATEMENT_EQUITY_PRIMARY_SCOPE_UNRESOLVED", digest)
            item = StatementEquityObservationV1(
                observation_digest=digest,
                concept=concept,
                namespace=namespace,
                context_id=fact.context_id,
                instant=instant,
                unit="iso4217:USD",
                value=Decimal(fact.value),
                decimals=fact.decimals or "",
                element_paths=tuple(sorted({item.element_path for item in locations})),
                document_hashes=tuple(
                    sorted({item.document_hash for item in locations})
                ),
            )
            selected[concept] = item
            return item

        for concept in (_ASSETS, _LIABILITIES, _PARENT, _TOTAL):
            observation(concept)
        components: list[StatementEquityTermV1] = []
        excluded: list[str] = []
        reported_zero_disclosures: list[str] = []
        corroborations: list[StatementEquityEquationV1] = []

        def expand(concept: str, path: frozenset[str] = frozenset()) -> None:
            if concept in path:
                raise _Unproved("STATEMENT_EQUITY_NETWORK_CONFLICT")
            if concept == _DISCLOSURE:
                matches = [
                    digest
                    for digest, fact in facts.items()
                    if fact.concept == concept and fact.instant == instant
                ]
                if matches and all(digest not in nils for digest in matches):
                    if any(
                        digest not in cells
                        or digest not in {item.fact_digest for item in occurrences}
                        or cells[digest][1].hidden
                        or cells[digest][1].nested_table
                        or not (
                            cells[selected[_ASSETS].observation_digest][0].row_index
                            < cells[digest][0].row_index
                            < cells[selected[_TOTAL].observation_digest][0].row_index
                        )
                        or primary_monetary_fact_issue(
                            facts[digest], original, namespace
                        )
                        is not None
                        or cells[digest][1].column_index + cells[digest][1].colspan
                        != cells[selected[_ASSETS].observation_digest][1].column_index
                        + cells[selected[_ASSETS].observation_digest][1].colspan
                        for digest in matches
                    ):
                        raise _Unproved(
                            "STATEMENT_EQUITY_NIL_DISCLOSURE_UNPROVEN", *matches
                        )
                    item = observation(concept)
                    if item.value != 0:
                        raise _Unproved(
                            "STATEMENT_EQUITY_NIL_DISCLOSURE_UNPROVEN", *matches
                        )
                    reported_zero_disclosures.append(item.observation_digest)
                    return
                hidden_nil_note = any(
                    row.cells
                    and re.fullmatch(
                        r"commitments and contingencies(?:\s*\(note\s+[0-9]+\))?",
                        row.cells[0].text,
                        re.IGNORECASE,
                    )
                    and all(
                        not cell.text.strip() and not cell.fact_digests
                        for cell in row.cells[1:]
                    )
                    for row in rows
                )
                if not matches or any(
                    digest not in nils
                    or facts[digest].value.strip()
                    or facts[digest].namespace_uri != namespace
                    or facts[digest].entity_scheme != "http://www.sec.gov/CIK"
                    or (facts[digest].entity_identifier or "").lstrip("0")
                    != original.source.cik.lstrip("0")
                    or facts[digest].unit != "iso4217:USD"
                    or facts[digest].dimensions
                    or facts[digest].consolidation_scope != "consolidated"
                    or (
                        cells[digest][1].text.strip()
                        if digest in cells
                        else not hidden_nil_note
                    )
                    for digest in matches
                ):
                    raise _Unproved(
                        "STATEMENT_EQUITY_NIL_DISCLOSURE_UNPROVEN", *matches
                    )
                excluded.extend(matches)
                return
            scopes = _SCOPES.get(concept)
            if scopes is None:
                raise _Unproved("STATEMENT_EQUITY_SCOPE_UNSUPPORTED")
            item = observation(concept)
            if len(scopes) > 1 and graph.get(concept):
                start = len(components)
                children = graph.get(concept, ())
                if not children:
                    raise _Unproved("STATEMENT_EQUITY_NETWORK_INCOMPLETE")
                for child, weight in children:
                    if weight != 1:
                        raise _Unproved("STATEMENT_EQUITY_NETWORK_CONFLICT")
                    expand(child, path | {concept})
                if {
                    scope for term in components[start:] for scope in term.scopes
                } != set(scopes):
                    raise _Unproved("STATEMENT_EQUITY_NETWORK_CONFLICT")
                corroborations.append(
                    StatementEquityEquationV1(
                        check_id="permanent_equity_inclusion",
                        terms=(
                            (item.observation_digest, 1),
                            *(
                                (term.observation_digest, -1)
                                for term in components[start:]
                            ),
                        ),
                    )
                )
            else:
                for child in descendants(concept) & set(_SCOPES):
                    if not set(_SCOPES[child]) <= set(scopes):
                        raise _Unproved("STATEMENT_EQUITY_COMPONENT_OVERLAP")
                components.append(
                    StatementEquityTermV1(
                        observation_digest=item.observation_digest, scopes=scopes
                    )
                )

        root = graph.get(_TOTAL, ())
        if not root:
            raise _Unproved("STATEMENT_EQUITY_NETWORK_INCOMPLETE")
        for concept, weight in root:
            if weight != 1:
                raise _Unproved("STATEMENT_EQUITY_NETWORK_CONFLICT")
            expand(concept)
        scopes = [scope for term in components for scope in term.scopes]
        if len(set(scopes)) != len(scopes) or not {
            "liabilities",
            "parent_permanent",
        } <= set(scopes):
            raise _Unproved("STATEMENT_EQUITY_COMPONENT_OVERLAP")
        columns = {
            cells[item.observation_digest][1].column_index
            + cells[item.observation_digest][1].colspan
            - 1
            for concept, item in selected.items()
            if concept in {_ASSETS, _LIABILITIES, _PARENT, _TOTAL}
        }
        if len(columns) != 1:
            raise _Unproved("STATEMENT_EQUITY_AMOUNT_COLUMN_UNRESOLVED")
        column = next(iter(columns))
        for term in components:
            cell = cells[term.observation_digest][1]
            if not cell.column_index <= column < cell.column_index + cell.colspan:
                raise _Unproved(
                    "STATEMENT_EQUITY_COMPONENT_COLUMN_MISMATCH",
                    term.observation_digest,
                )
        component_nodes = set().union(
            *(
                descendants(selected_by_digest.concept)
                for term in components
                for selected_by_digest in selected.values()
                if selected_by_digest.observation_digest == term.observation_digest
            )
        )
        first = cells[selected[_ASSETS].observation_digest][0].row_index + 1
        last = cells[selected[_TOTAL].observation_digest][0].row_index
        presentation_edges = tuple(
            edge
            for edge in structure.relationships
            if edge.role_uri == role
            and edge.arcrole == "http://www.xbrl.org/2003/arcrole/parent-child"
        )
        presented_full = {edge.to_concept for edge in presentation_edges}
        covered_nodes = {
            term.observation_digest: descendants(
                next(
                    item.concept
                    for item in selected.values()
                    if item.observation_digest == term.observation_digest
                )
            )
            for term in components
        }
        covered = []
        for row in rows:
            if not first <= row.row_index <= last:
                continue
            matching = [
                cell
                for cell in row.cells
                if cell.column_index <= column < cell.column_index + cell.colspan
            ]
            if any(cell.rowspan != 1 for cell in row.cells) or len(matching) > 1:
                raise _Unproved("STATEMENT_EQUITY_SURFACE_COVERAGE_UNRESOLVED")
            if not matching and any(
                re.search(r"[0-9]", cell.text) or cell.fact_digests
                for cell in row.cells
            ):
                raise _Unproved(
                    "STATEMENT_EQUITY_AMOUNT_COLUMN_UNRESOLVED", sha256_digest(row)
                )
            for cell in matching:
                if cell.hidden and not cell.text and not cell.fact_digests:
                    continue
                if cell.rowspan != 1 or cell.nested_table or cell.hidden:
                    raise _Unproved("STATEMENT_EQUITY_SURFACE_COVERAGE_UNRESOLVED")
                if any(re.search(r"[0-9]", text) for _, text in cell.unmapped_text):
                    raise _Unproved(
                        "STATEMENT_EQUITY_UNTAGGED_MONETARY_ROW", sha256_digest(row)
                    )
                if (
                    cell.text.strip()
                    and not cell.fact_digests
                    and cell.text.strip() not in {"$", "(", ")"}
                    and cell.column_index != 0
                ):
                    raise _Unproved(
                        "STATEMENT_EQUITY_PARSER_OMISSION", sha256_digest(row)
                    )
                for digest in cell.fact_digests:
                    fact = facts.get(digest)
                    if fact is None:
                        raise _Unproved("STATEMENT_EQUITY_PARSER_OMISSION", digest)
                    if fact.instant != instant:
                        raise _Unproved(
                            "STATEMENT_EQUITY_COMPONENT_IDENTITY_MISMATCH", digest
                        )
                    covering = [
                        term
                        for term in components
                        if fact.concept in covered_nodes[term.observation_digest]
                        and row.row_index <= cells[term.observation_digest][0].row_index
                    ]
                    issue = primary_monetary_fact_issue(fact, original, namespace)
                    if (
                        issue == "MAPPING_NAMESPACE_UNSUPPORTED"
                        and not fact.concept.startswith("us-gaap:")
                        and fact.namespace_uri
                    ):
                        issue = primary_monetary_fact_issue(
                            fact, original, fact.namespace_uri
                        )
                    if digest not in {*excluded, *reported_zero_disclosures} and (
                        fact.concept not in component_nodes | set(selected) | {_TOTAL}
                        or fact.concept not in presented_full
                        or issue is not None
                        or fact.concept not in set(selected) | {_TOTAL}
                        and len(covering) != 1
                    ):
                        raise _Unproved(
                            "STATEMENT_EQUITY_UNCOVERED_MONETARY_ROW", digest
                        )
            covered.append(sha256_digest(row))
        if not covered or first > last:
            raise _Unproved("STATEMENT_EQUITY_SURFACE_COVERAGE_UNRESOLVED")
        absent = tuple(sorted(_ALL_SCOPES - set(scopes)))
        census = tuple(
            sorted(
                digest
                for digest, fact in facts.items()
                if fact.concept in _SCOPES
                and fact.instant == instant
                and not fact.dimensions
            )
        )
        for concept, concept_scopes in _SCOPES.items():
            matches = [
                facts[digest] for digest in census if facts[digest].concept == concept
            ]
            if not matches:
                continue
            item = observation(concept, primary=False)
            active_scopes = set(concept_scopes) - set(absent)
            terms = tuple(
                term for term in components if set(term.scopes) <= active_scopes
            )
            if (
                not active_scopes
                or set().union(*(set(term.scopes) for term in terms)) != active_scopes
            ):
                raise _Unproved(
                    "STATEMENT_EQUITY_UNCOVERED_COMPONENT", item.observation_digest
                )
            if not any(
                term.observation_digest == item.observation_digest for term in terms
            ):
                corroborations.append(
                    StatementEquityEquationV1(
                        check_id="reported_equity_subtotal",
                        terms=(
                            (item.observation_digest, 1),
                            *((term.observation_digest, -1) for term in terms),
                        ),
                    )
                )
        if (
            namespace
            in {
                "http://fasb.org/us-gaap/2020-01-31",
                "http://fasb.org/us-gaap/2021-01-31",
                "http://fasb.org/us-gaap/2022",
            }
            and "us-gaap:MinorityInterest" in selected
        ):
            inclusive = "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
            if inclusive not in selected or not any(
                edge.from_concept == inclusive
                and edge.to_concept == "us-gaap:MinorityInterest"
                and edge.from_namespace == namespace
                and edge.to_namespace == namespace
                and edge.arcrole in _CALC
                and edge.weight == 1
                for edge in structure.relationships
            ):
                raise _Unproved("STATEMENT_EQUITY_PERMANENT_NCI_SCOPE_UNPROVEN")
        return StatementEquityProvedV1(
            source=source,
            role_uri=role,
            document_name=document,
            table_path=table,
            amount_column=column,
            observations=tuple(
                sorted(selected.values(), key=lambda item: item.observation_digest)
            ),
            components=tuple(components),
            corroborations=tuple(corroborations),
            covered_row_digests=tuple(covered),
            relationship_digests=tuple(
                sorted(sha256_digest(edge) for edge in (*edges, *presentation_edges))
            ),
            excluded_nil_disclosures=tuple(sorted(excluded)),
            reported_zero_disclosures=tuple(sorted(reported_zero_disclosures)),
            absent_reported_scopes=absent,
            component_census_digest=sha256_digest(census),
        )
    except _Unproved as failure:
        return StatementEquityRefusedV1(
            source=source,
            issue_codes=(failure.code,),
            witness_digests=failure.witnesses,
        )
