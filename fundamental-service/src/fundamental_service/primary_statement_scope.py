"""Deterministic primary-statement selection from source-bound parser observations."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field

from .arelle_parser import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest
from .statement_profiles import statement_row_definitions
from .xbrl_statement_structure import XbrlFactOccurrenceV1, XbrlStatementStructureV1
from .statement_cash import prove_cash_period
from .statement_cash_contracts import (
    CASH_ROW_IDS,
    StatementCashEvidenceV1,
    StatementCashProvedV1,
)

_PRESENTATION = "http://www.xbrl.org/2003/arcrole/parent-child"
_CALCULATION = frozenset(
    {
        "http://www.xbrl.org/2003/arcrole/summation-item",
        "https://xbrl.org/2023/arcrole/summation-item",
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
    selection_policy: Literal["source-structural-primary-rows-v1"] = (
        "source-structural-primary-rows-v1"
    )
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    structure_digest: str | None
    annual_periods: tuple[tuple[date, date], ...]
    us_gaap_namespace: str | None
    rows: tuple[PrimaryRowDecisionV1, ...]
    cash_evidence: tuple[StatementCashEvidenceV1, ...] = Field(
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
) -> tuple[str, str, str, set[str]] | None:
    root, anchors = _STATEMENTS[statement]
    choices: dict[tuple[str, str, str], set[str]] = {}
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


def _total_revenue_proven(
    structure: XbrlStatementStructureV1,
    role: str,
    concept: str,
    occurrences: tuple[XbrlFactOccurrenceV1, ...],
    facts: dict[str, ParsedXbrlFactV1],
) -> bool:
    calculation = tuple(
        edge
        for edge in structure.relationships
        if edge.arcrole in _CALCULATION and edge.role_uri == role
    )
    gross = tuple(
        edge for edge in calculation if edge.from_concept == "us-gaap:GrossProfit"
    )
    if {edge.to_concept for edge in gross if edge.weight == Decimal(1)} != {concept}:
        return False
    if not any(
        edge.weight == Decimal(-1)
        and edge.to_concept
        in {"us-gaap:CostOfRevenue", "us-gaap:CostOfGoodsAndServicesSold"}
        for edge in gross
    ):
        return False
    # Every positive path into operating profit must resolve through the selected
    # revenue or gross-profit subtotal. An extra revenue below gross profit still
    # contributes to operating revenue, including when its reported amount is zero.
    operating = tuple(
        edge
        for edge in calculation
        if edge.from_concept == "us-gaap:OperatingIncomeLoss"
    )
    if any(
        edge.weight is None
        or (edge.weight > 0 and edge.to_concept != "us-gaap:GrossProfit")
        for edge in operating
    ):
        return False
    if not any(edge.weight is not None and edge.weight < 0 for edge in operating):
        return False
    if not any(
        edge.from_concept == "us-gaap:OperatingIncomeLoss"
        and edge.to_concept == "us-gaap:GrossProfit"
        and edge.weight == Decimal(1)
        for edge in calculation
    ):
        return False
    operating_rows = {
        item.row_index
        for item in occurrences
        if item.concept == "us-gaap:OperatingIncomeLoss" and item.row_index is not None
    }
    if len(operating_rows) != 1:
        return False
    operating_row = next(iter(operating_rows))
    semantics = {(item.namespace, item.concept): item for item in structure.concepts}
    for occurrence in occurrences:
        if (
            occurrence.row_index is None
            or occurrence.row_index >= operating_row
            or occurrence.concept in {concept, "us-gaap:GrossProfit"}
        ):
            continue
        fact = facts[occurrence.fact_digest]
        metadata = semantics.get((fact.namespace_uri or "", fact.concept))
        if metadata is None or metadata.is_monetary and metadata.balance != "debit":
            return False
    return True


def select_primary_statement_scope(
    original: OriginalIssuerEvidenceV1,
    *,
    cash_relations: bool = False,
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
        or {occurrence.fact_digest for occurrence in structure.occurrences}
        != set(facts)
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
    if not invalid:
        assert (
            structure is not None
            and namespace is not None
            and current_period is not None
        )
        table_choices = {
            statement: primary_statement_table(
                structure, facts, original, namespace, statement, current_period
            )
            for statement in _STATEMENTS
        }
    cash_evidence: tuple[StatementCashEvidenceV1, ...] = ()
    cash_choice = table_choices.get("cash_flow")
    if cash_relations and cash_choice is not None and namespace is not None:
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
        cash_evidence = tuple(
            prove_cash_period(
                original,
                primary_table=cash_choice,
                period=period,
                namespace=namespace,
                observation_issues=issues,
                detail_observation_issues=detail_issues,
                cutoff_at=original.decision_at,
            )
            for period in sorted(set.intersection(*activity_periods))
        )
    rows = []
    for definition in definitions:
        choice = table_choices.get(definition.statement)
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
        if cash_relations and definition.row_id in CASH_ROW_IDS:
            decisions = [
                proof
                for proof in cash_evidence
                if isinstance(proof, StatementCashProvedV1)
            ]
            selected = {
                digest
                for proof in decisions
                for row in proof.rows
                if row.row_id == definition.row_id
                for digest in row.selected_observation_digests
            }
            dispositions = [
                row
                for proof in decisions
                for row in proof.rows
                if row.row_id == definition.row_id
            ]
            reasons = tuple(
                sorted(
                    {
                        code
                        for proof in cash_evidence
                        if not isinstance(proof, StatementCashProvedV1)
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
                    if dispositions
                    and all(row.category == "missing" for row in dispositions)
                    else "unsupported"
                )
            )
            locations = [item for item in occurrences if item.fact_digest in selected]
            rows.append(
                PrimaryRowDecisionV1(
                    row_id=definition.row_id,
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
                    context_ids=tuple(
                        sorted({facts[digest].context_id for digest in selected})
                    ),
                )
            )
            continue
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
        elif definition.row_id == "revenue" and not _total_revenue_proven(
            structure, role, concept or "", occurrences, facts
        ):
            reason_codes, category = (
                ("MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN",),
                "unsupported",
            )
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
    )
