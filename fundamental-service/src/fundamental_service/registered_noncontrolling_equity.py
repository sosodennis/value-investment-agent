"""Original-bound noncontrolling equity from reported total and parent equity."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import re

from .accounting_roles import (
    AbsencePassageV1,
    AccountingComponentV1,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleRules,
    AccountingRoleRuleSetV1,
    IssuerAccountingRoleRuleSetV1,
    visible_accounting_text,
)
from .arelle_parser import ArelleParseReportV1, fact_semantic_digest, ParsedXbrlFactV1
from .original_issuer import (
    OriginalIssuerEvidenceV1,
    parser_input_matches_registered_original,
)
from .serialization import sha256_digest

NONCONTROLLING_EQUITY = "registered:NoncontrollingEquityFromReportedEquity"
POLICY = "original-bound-noncontrolling-equity-v1"
TOTAL_EQUITY = (
    "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
)
PARENT_EQUITY = "us-gaap:StockholdersEquity"


@dataclass(frozen=True)
class OriginalClassification:
    parser_input_hash: str
    fact_digest: str
    instants: tuple[date, ...]


@dataclass(frozen=True)
class WhollyOwnedNciAbsenceRegistrationV1:
    raw_content_hash: str
    parser_input_hash: str
    parser_fact_digest: str
    consolidation_note_digest: str
    report_period_end: date
    consolidation_quote: str
    parent_equity_value: Decimal
    total_liabilities_value: Decimal
    total_assets_value: Decimal
    liabilities_and_equity_value: Decimal


# These complete statements have no temporary-equity claims outside this pair.
# The classification and taxonomy definitions are in accounting-role-evidence.md.
_ORIGINALS = {
    ("0000724910", "0001376474-23-000283"): OriginalClassification(
        "fbab4403625d475d594960fc11a39ef1be6dd079a854647c11243dba9bdb3469",
        "1ce5d69c3a2b560110b3cfffba644b15125475ce3531a99bdc5a5f5fd35ef90e",
        (date(2022, 3, 31), date(2023, 3, 31)),
    ),
    ("0000724910", "0001376474-24-000214"): OriginalClassification(
        "9b08f22245c6dbe458fdc90ff1484e87af5e8900b41774be6f4d0d7d7bd8ae57",
        "21c4ebca39e56c934edded6065b4ac78a0f451de96a540afe5d49726c53b01c1",
        (date(2023, 3, 31), date(2024, 3, 31)),
    ),
}

_Q3_WHOLELY_OWNED_NCI_ABSENCE = {
    ("0000019871", "0000019871-26-000025"): WhollyOwnedNciAbsenceRegistrationV1(
        raw_content_hash=(
            "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
        ),
        parser_input_hash=(
            "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
        ),
        parser_fact_digest=(
            "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
        ),
        consolidation_note_digest=(
            "46f44fefc2d64db4fb84207c1885a79673a25bde373da33a54359219b56ac3b2"
        ),
        report_period_end=date(2026, 9, 30),
        consolidation_quote=(
            "The consolidated financial statements include the accounts of the "
            "Company and its wholly-owned subsidiary, H & L Tool Company, Inc. "
            "(“H & L Tool”)."
        ),
        parent_equity_value=Decimal("16536798"),
        total_liabilities_value=Decimal("6929621"),
        total_assets_value=Decimal("23466419"),
        liabilities_and_equity_value=Decimal("23466419"),
    ),
}


@dataclass(frozen=True)
class NoncontrollingEquitySelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    reason_codes: tuple[str, ...] = ()
    supporting_fact_digests: tuple[str, ...] = ()


def select_registered_wholly_owned_nci_absence_from_report(
    *,
    cik: str,
    accession_number: str,
    raw_content_hash: str,
    parser_input_hash: str,
    report_period_end: date,
    report: ArelleParseReportV1,
) -> NoncontrollingEquitySelection:
    """Register Q3 NCI absence only from its exact wholly-owned statement."""
    registration = _Q3_WHOLELY_OWNED_NCI_ABSENCE.get((cik, accession_number))
    if (
        registration is None
        or raw_content_hash != registration.raw_content_hash
        or parser_input_hash != registration.parser_input_hash
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_SCOPE_UNREVIEWED",)
        )
    if (
        report_period_end != registration.report_period_end
        or report.source_content_hash != registration.parser_input_hash
        or fact_semantic_digest(report) != registration.parser_fact_digest
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_SOURCE_MISMATCH",)
        )

    note_facts = tuple(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:ConsolidationPolicyTextBlock"
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier == cik
        and fact.period_end == registration.report_period_end
        and not fact.dimensions
        and not fact.is_numeric
    )
    note_digests = {sha256_digest(fact): fact for fact in note_facts}
    note = note_digests.get(registration.consolidation_note_digest)
    if (
        len(note_digests) != 1
        or note is None
        or registration.consolidation_quote not in visible_accounting_text(note.value)
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_CONSOLIDATION_WITNESS_MISMATCH",)
        )

    nci_concepts = {
        "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "us-gaap:NonredeemableNoncontrollingInterest",
        "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount",
        "us-gaap:TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterests",
        "us-gaap:MinorityInterest",
    }
    if any(
        fact.concept in nci_concepts
        and fact.instant == registration.report_period_end
        and not fact.dimensions
        for fact in report.facts
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_OBSERVATION_PRESENT",)
        )

    expected_values = {
        PARENT_EQUITY: registration.parent_equity_value,
        "us-gaap:Liabilities": registration.total_liabilities_value,
        "us-gaap:Assets": registration.total_assets_value,
        "us-gaap:LiabilitiesAndStockholdersEquity": (
            registration.liabilities_and_equity_value
        ),
    }
    selected_by_digest: dict[str, ParsedXbrlFactV1] = {}
    for concept, expected in expected_values.items():
        observations = {
            sha256_digest(fact): fact
            for fact in report.facts
            if fact.concept == concept
            and fact.instant == registration.report_period_end
            and not fact.dimensions
        }
        if len(observations) != 1:
            return NoncontrollingEquitySelection(
                reason_codes=("MAPPING_NONCONTROLLING_EQUITY_SURFACE_INCOMPLETE",)
            )
        fact = next(iter(observations.values()))
        if (
            not _eligible(fact, cik)
            or fact.decimals != "0"
            or Decimal(fact.value) != expected
        ):
            return NoncontrollingEquitySelection(
                reason_codes=("MAPPING_NONCONTROLLING_EQUITY_SURFACE_CONFLICT",)
            )
        selected_by_digest[sha256_digest(fact)] = fact

    parent_equity = expected_values[PARENT_EQUITY]
    if (
        registration.total_liabilities_value + parent_equity
        != registration.total_assets_value
        or registration.total_assets_value != registration.liabilities_and_equity_value
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_EQUITY_RECONCILIATION_FAILED",)
        )

    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version="registered-cvr-wholly-owned-nci-absence-v1",
        normalized_field="noncontrolling_interests",
        issuer_id=cik,
        accession_number=accession_number,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        parser_fact_digest=registration.parser_fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(
                    period_end=registration.report_period_end,
                    instant=True,
                ),
                disposition="confirmed_absent",
                absence_passages=(
                    AbsencePassageV1(
                        parsed_fact_digest=registration.consolidation_note_digest,
                        exact_quote=registration.consolidation_quote,
                    ),
                ),
                rationale="registered-cvr-wholly-owned-nci-absence-v1",
            ),
        ),
    )
    supporting_digests = tuple(sorted(selected_by_digest))
    return NoncontrollingEquitySelection(
        rules=rules,
        selected=(note,),
        supporting_fact_digests=supporting_digests,
    )


def select_registered_noncontrolling_equity(
    original: OriginalIssuerEvidenceV1, *, security_id: str | None = None
) -> NoncontrollingEquitySelection:
    source = original.source
    entry = _ORIGINALS.get((source.cik, source.accession_number))
    if entry is None or not parser_input_matches_registered_original(
        original, entry.parser_input_hash
    ):
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_SCOPE_UNREVIEWED",)
        )
    if fact_semantic_digest(original.report) != entry.fact_digest:
        return NoncontrollingEquitySelection(
            reason_codes=("MAPPING_NONCONTROLLING_SOURCE_MISMATCH",)
        )
    selected = []
    periods = []
    for instant in entry.instants:
        if original.report_period_end is None or instant > original.report_period_end:
            return NoncontrollingEquitySelection(
                reason_codes=("MAPPING_PERIOD_AFTER_ORIGINAL",)
            )
        pair = []
        for concept in (TOTAL_EQUITY, PARENT_EQUITY):
            matches = tuple(
                f
                for f in sorted(original.report.facts, key=sha256_digest)
                if f.concept == concept and f.instant == instant and not f.dimensions
            )
            if not matches:
                return NoncontrollingEquitySelection(
                    reason_codes=("MAPPING_NONCONTROLLING_COMPONENT_MISSING",)
                )
            if any(not _eligible(f, source.cik) for f in matches):
                return NoncontrollingEquitySelection(
                    reason_codes=("MAPPING_NONCONTROLLING_COMPONENT_INVALID",)
                )
            if len({(Decimal(f.value), f.decimals) for f in matches}) != 1:
                return NoncontrollingEquitySelection(
                    reason_codes=("MAPPING_OBSERVATION_CONFLICT",)
                )
            pair.append(matches[0])
        total, parent = pair
        if total.namespace_uri != parent.namespace_uri or Decimal(
            total.value
        ) < Decimal(parent.value):
            return NoncontrollingEquitySelection(
                reason_codes=("MAPPING_NONCONTROLLING_EQUITY_INCONSISTENT",)
            )
        selected.extend(pair)
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=instant, instant=True),
                disposition="derived",
                components=(
                    AccountingComponentV1(parsed_fact_digest=sha256_digest(total)),
                    AccountingComponentV1(
                        parsed_fact_digest=sha256_digest(parent), sign=-1
                    ),
                ),
                rationale=POLICY,
            )
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=POLICY,
        normalized_field="noncontrolling_interests",
        issuer_id=source.cik,
        accession_number=source.accession_number,
        raw_content_hash=source.content_hash,
        parser_input_hash=source.parser_input_hash,
        parser_fact_digest=entry.fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(periods),
    )
    if security_id is not None:
        rules = AccountingRoleRuleSetV1.model_validate(
            {
                **rules.model_dump(exclude={"protocol", "security_id"}),
                "security_id": security_id,
            }
        )
    return NoncontrollingEquitySelection(rules=rules, selected=tuple(selected))


def _eligible(fact: ParsedXbrlFactV1, cik: str) -> bool:
    try:
        amount = Decimal(fact.value)
    except InvalidOperation:
        return False
    return (
        fact.is_numeric
        and amount.is_finite()
        and amount >= 0
        and fact.unit == "iso4217:USD"
        and fact.period_start is None
        and fact.period_end is None
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"issuer", "consolidated", "unspecified"}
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
