"""Original-bound CVR accrued operating liability components."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import re

from .accounting_roles import (
    AccountingComponentV1,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleError,
    AccountingRoleRules,
    IssuerAccountingRoleRuleSetV1,
    evaluate_period_rule,
)
from .arelle_parser import fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import (
    OriginalIssuerEvidenceV1,
    parser_input_matches_registered_original,
)
from .serialization import sha256_digest

ACCRUED_OPERATING_LIABILITIES = "registered:CVRAccruedOperatingLiabilities"
POLICY = "cvr-issuer-accrued-operating-liabilities-v1"
ACCRUED_COMPONENTS = (
    "us-gaap:AccruedLiabilitiesCurrent",
    "us-gaap:EmployeeRelatedLiabilitiesCurrent",
)
OVERLAPPING_COMPONENTS = frozenset(
    {
        "us-gaap:OtherAccruedLiabilitiesCurrent",
        "us-gaap:SettlementLiabilitiesCurrent",
    }
)


@dataclass(frozen=True)
class OriginalAccruedOperatingLiabilitiesScope:
    raw_content_hash: str
    parser_input_hash: str
    fact_digest: str
    instants: tuple[date, ...]


_ORIGINALS = {
    ("0000019871", "0000950170-25-046656"): OriginalAccruedOperatingLiabilitiesScope(
        "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503",
        "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226",
        "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405",
        (date(2023, 12, 31),),
    ),
    ("0000019871", "0000019871-26-000004"): OriginalAccruedOperatingLiabilitiesScope(
        "570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1",
        "59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d",
        "650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1",
        (date(2024, 12, 31), date(2025, 12, 31)),
    ),
}


@dataclass(frozen=True)
class AccruedOperatingLiabilitiesSelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    rejected: tuple[tuple[ParsedXbrlFactV1, str], ...] = ()
    reason_codes: tuple[str, ...] = ()


def registered_accrued_operating_liabilities_concept(
    original: OriginalIssuerEvidenceV1,
) -> str | None:
    entry = _registered_original(original)
    return ACCRUED_OPERATING_LIABILITIES if entry is not None else None


def select_registered_accrued_operating_liabilities(
    original: OriginalIssuerEvidenceV1,
    *,
    source_concept: str,
) -> AccruedOperatingLiabilitiesSelection:
    source = original.source
    entry = _registered_original(original)
    if entry is None:
        return AccruedOperatingLiabilitiesSelection(
            reason_codes=("MAPPING_ACCRUED_LIABILITIES_SCOPE_UNREVIEWED",)
        )
    if source_concept != ACCRUED_OPERATING_LIABILITIES:
        return AccruedOperatingLiabilitiesSelection(
            reason_codes=("MAPPING_ACCRUED_LIABILITIES_CONCEPT_UNREVIEWED",)
        )

    components: dict[tuple[date, str], dict[str, ParsedXbrlFactV1]] = {}
    rejected: dict[tuple[str, str], tuple[ParsedXbrlFactV1, str]] = {}
    for fact in sorted(original.report.facts, key=sha256_digest):
        if fact.concept in OVERLAPPING_COMPONENTS:
            if fact.instant in entry.instants:
                rejected[
                    (sha256_digest(fact), "MAPPING_ACCRUED_LIABILITIES_OVERLAP")
                ] = (
                    fact,
                    "MAPPING_ACCRUED_LIABILITIES_OVERLAP",
                )
            continue
        if fact.concept not in ACCRUED_COMPONENTS:
            continue
        if (
            fact.instant not in entry.instants
            or fact.period_start is not None
            or fact.period_end is not None
        ):
            rejected[
                (sha256_digest(fact), "MAPPING_ACCRUED_LIABILITIES_PERIOD_SCOPE")
            ] = (
                fact,
                "MAPPING_ACCRUED_LIABILITIES_PERIOD_SCOPE",
            )
            continue
        if not _eligible_component(fact, source.cik):
            rejected[
                (
                    sha256_digest(fact),
                    "MAPPING_ACCRUED_LIABILITIES_COMPONENT_UNSUPPORTED",
                )
            ] = (
                fact,
                "MAPPING_ACCRUED_LIABILITIES_COMPONENT_UNSUPPORTED",
            )
            continue
        assert fact.instant is not None
        components.setdefault((fact.instant, fact.concept), {})[sha256_digest(fact)] = (
            fact
        )

    selected: list[ParsedXbrlFactV1] = []
    periods: list[AccountingPeriodRuleV1] = []
    reasons: set[str] = set()
    for instant in entry.instants:
        period_components: list[ParsedXbrlFactV1] = []
        for concept in ACCRUED_COMPONENTS:
            matches = tuple(components.get((instant, concept), {}).values())
            if len(matches) != 1:
                reasons.add(
                    "MAPPING_ACCRUED_LIABILITIES_COMPONENTS_INCOMPLETE"
                    if not matches
                    else "MAPPING_ACCRUED_LIABILITIES_COMPONENT_CONFLICT"
                )
                continue
            period_components.append(matches[0])
        if len(period_components) != len(ACCRUED_COMPONENTS):
            continue
        selected.extend(period_components)
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=instant, instant=True),
                disposition="derived",
                components=tuple(
                    AccountingComponentV1(parsed_fact_digest=sha256_digest(fact))
                    for fact in period_components
                ),
                rationale=POLICY
                + ": sum the separate accrued wages and other accrued expenses rows",
            )
        )

    if reasons:
        return AccruedOperatingLiabilitiesSelection(
            selected=tuple(sorted(selected, key=sha256_digest)),
            rejected=tuple(rejected.values()),
            reason_codes=tuple(sorted(reasons)),
        )

    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=POLICY,
        normalized_field="accrued_operating_liabilities",
        issuer_id=source.cik,
        accession_number=source.accession_number,
        raw_content_hash=source.content_hash,
        parser_input_hash=source.parser_input_hash,
        parser_fact_digest=entry.fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(periods),
    )
    by_digest = {sha256_digest(fact): fact for fact in original.report.facts}
    try:
        for rule in rules.periods:
            evaluate_period_rule(
                rules,
                rule,
                tuple(by_digest[digest] for digest in rule.source_references()),
            )
    except AccountingRoleError as error:
        return AccruedOperatingLiabilitiesSelection(
            rejected=tuple(rejected.values()), reason_codes=(error.code,)
        )
    return AccruedOperatingLiabilitiesSelection(
        rules=rules,
        selected=tuple(sorted(selected, key=sha256_digest)),
        rejected=tuple(rejected.values()),
    )


def _registered_original(
    original: OriginalIssuerEvidenceV1,
) -> OriginalAccruedOperatingLiabilitiesScope | None:
    source = original.source
    entry = _ORIGINALS.get((source.cik, source.accession_number))
    if (
        entry is None
        or source.content_hash != entry.raw_content_hash
        or not parser_input_matches_registered_original(
            original, entry.parser_input_hash
        )
        or fact_semantic_digest(original.report) != entry.fact_digest
    ):
        return None
    return entry


def _eligible_component(fact: ParsedXbrlFactV1, cik: str) -> bool:
    try:
        amount = Decimal(fact.value)
    except InvalidOperation:
        return False
    return (
        fact.is_numeric
        and amount.is_finite()
        and amount >= 0
        and fact.unit == "iso4217:USD"
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"issuer", "consolidated", "unspecified"}
        and not fact.dimensions
        and fact.instant is not None
        and fact.period_start is None
        and fact.period_end is None
        and re.fullmatch(
            r"http://(?:fasb\.org|xbrl\.us)/us-gaap/\d{4}(?:-\d{2}-\d{2})?",
            fact.namespace_uri or "",
        )
        is not None
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and (fact.entity_identifier or "").lstrip("0") == cik.lstrip("0")
        and (
            fact.decimals == "INF"
            or re.fullmatch(r"[0-9]+", fact.decimals or "") is not None
        )
    )
