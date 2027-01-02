"""Select standard current-location lease facts without discarding their scope."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from typing import TYPE_CHECKING, Literal

from .accounting_roles import (
    AbsencePassageV1,
    AccountingComponentV1,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleError,
    AccountingRoleRules,
    AccountingRoleRuleSetV1,
    DisclosedInstantDateV1,
    IssuerAccountingRoleRuleSetV1,
    evaluate_period_rule,
    visible_accounting_text,
)
from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest

if TYPE_CHECKING:
    from .mapping_input_identity import MappingInputDigests

_CURRENT_LOCATION = (
    ("us-gaap:BalanceSheetLocationAxis", "us-gaap:OtherCurrentLiabilitiesMember"),
)
_NONCURRENT_LOCATION = (
    ("us-gaap:BalanceSheetLocationAxis", "us-gaap:OtherNoncurrentLiabilitiesMember"),
)
_LOCATIONS = {
    None: (),
    "current": _CURRENT_LOCATION,
    "noncurrent": _NONCURRENT_LOCATION,
}
_CONCEPTS = {
    "current_finance_lease_liabilities": "us-gaap:FinanceLeaseLiability",
    "long_term_finance_lease_liabilities": "us-gaap:FinanceLeaseLiability",
    "current_operating_lease_liabilities": "us-gaap:OperatingLeaseLiability",
    "long_term_operating_lease_liabilities": "us-gaap:OperatingLeaseLiability",
}
_POLICY = "standard-current-location-lease-liabilities-v1"
FINANCE_LEASE_ABSENCE = "registered:OriginalFinanceLeaseAbsence"


@dataclass(frozen=True)
class OriginalFinanceLeaseAbsencePeriod:
    period_end: date
    exact_quotes: tuple[str, ...]
    date_quote: str | None = None


@dataclass(frozen=True)
class OriginalFinanceLeaseAbsence:
    raw_content_hash: str
    parser_input_hash: str
    fact_digest: str
    lease_note_digest: str
    report_period_end: date
    exact_quotes: tuple[str, ...]
    date_quote: str | None = None
    comparative_periods: tuple[OriginalFinanceLeaseAbsencePeriod, ...] = ()


_FINANCE_LEASE_ABSENCE_ORIGINALS = {
    ("0000019871", "0000950170-25-046656"): OriginalFinanceLeaseAbsence(
        raw_content_hash=(
            "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503"
        ),
        parser_input_hash=(
            "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226"
        ),
        fact_digest=(
            "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405"
        ),
        lease_note_digest=(
            "791f20850b8de655f23d24bebbddfef9c6b74beda7c0b89b57b49c564e8cc729"
        ),
        report_period_end=date(2024, 12, 31),
        exact_quotes=(
            "The Company adopted the practical expedient for short-term leases under ASC 842",
            "The Company classified the agreement as an operating lease under ASC 842 Leases.",
        ),
        comparative_periods=(
            OriginalFinanceLeaseAbsencePeriod(
                period_end=date(2023, 12, 31),
                exact_quotes=(
                    "For the period from July 1, 2023 through December 31, 2023 the lease was extended on a month to month basis",
                    "The Company adopted the practical expedient for short-term leases under ASC 842",
                ),
                date_quote=(
                    "For the period from July 1, 2023 through December 31, 2023 "
                    "the lease was extended on a month to month basis"
                ),
            ),
        ),
    ),
    ("0000019871", "0000019871-26-000004"): OriginalFinanceLeaseAbsence(
        raw_content_hash=(
            "570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1"
        ),
        parser_input_hash=(
            "59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d"
        ),
        fact_digest=(
            "650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1"
        ),
        lease_note_digest=(
            "c73dbdb0986707ff726dc29ad89ef38c65c6bc237fe3434899982ac2b03f9801"
        ),
        report_period_end=date(2025, 12, 31),
        exact_quotes=(
            "The Company classified the agreement as an operating lease under ASC 842.",
            "This exemption applied to the month-to-month lease agreement for the Company’s former headquarters located in Naperville, Illinois.",
        ),
    ),
    ("0000019871", "0000019871-26-000025"): OriginalFinanceLeaseAbsence(
        raw_content_hash=(
            "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
        ),
        parser_input_hash=(
            "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
        ),
        fact_digest=(
            "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
        ),
        lease_note_digest=(
            "c99f2af18eff79a546bb8a9f489a4b39320f7bf16fd320a92a58df30f48501cb"
        ),
        report_period_end=date(2026, 9, 30),
        exact_quotes=(
            "The Company classified the agreement as an operating lease under ASC 842 Leases.",
            "As of September 30, 2026, the expected annual minimum lease payments of the Company’s operating lease liability were as follows:",
        ),
        date_quote=(
            "As of September 30, 2026, the expected annual minimum lease payments of the Company’s operating lease liability were as follows:"
        ),
    ),
}


def _period_date_witness(
    period_end: date, exact_quote: str
) -> DisclosedInstantDateV1 | None:
    months = (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    )
    month_day_token = f"{months[period_end.month - 1]} {period_end.day}"
    month_day_start = exact_quote.find(month_day_token)
    if month_day_start < 0:
        return None
    year_token = str(period_end.year)
    year_start = exact_quote.find(year_token, month_day_start + len(month_day_token))
    if year_start < 0:
        return None
    try:
        return DisclosedInstantDateV1(
            period_end=period_end,
            month_day_start=month_day_start,
            month_day_token=month_day_token,
            year_start=year_start,
            year_token=year_token,
        )
    except ValueError:
        return None


def lease_liability_concept(
    original: OriginalIssuerEvidenceV1, normalized_field: str
) -> str | None:
    concept = _CONCEPTS.get(normalized_field)
    operating_lease = normalized_field in {
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
    }
    if concept is not None and any(
        fact.concept == concept and fact.dimensions == _CURRENT_LOCATION
        for fact in original.report.facts
    ):
        return "classified:" + normalized_field
    direct_current = concept + "Current" if concept is not None else None
    if operating_lease and any(
        fact.concept == direct_current and not fact.dimensions
        for fact in original.report.facts
    ):
        return "classified:" + normalized_field
    return None


@dataclass(frozen=True)
class LeaseLiabilitySelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    reason_codes: tuple[str, ...] = ()


def registered_finance_lease_absence_concept(
    original: OriginalIssuerEvidenceV1, normalized_field: str
) -> str | None:
    if (
        select_registered_finance_lease_absence(original, normalized_field).rules
        is None
    ):
        return None
    return FINANCE_LEASE_ABSENCE


def select_registered_finance_lease_absence(
    original: OriginalIssuerEvidenceV1, normalized_field: str
) -> LeaseLiabilitySelection:
    if original.report_period_end is None:
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_PERIOD_MISSING",)
        )
    return select_registered_finance_lease_absence_from_report(
        cik=original.source.cik,
        accession_number=original.source.accession_number,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        report_period_end=original.report_period_end,
        report=original.report,
        normalized_field=normalized_field,
    )


def select_registered_finance_lease_absence_from_report(
    *,
    cik: str,
    accession_number: str,
    raw_content_hash: str,
    parser_input_hash: str,
    report_period_end: date,
    report: ArelleParseReportV1,
    normalized_field: str,
) -> LeaseLiabilitySelection:
    if normalized_field not in {
        "current_finance_lease_liabilities",
        "long_term_finance_lease_liabilities",
    }:
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_ROLE_UNSUPPORTED",)
        )
    entry = _FINANCE_LEASE_ABSENCE_ORIGINALS.get((cik, accession_number))
    if (
        entry is None
        or raw_content_hash != entry.raw_content_hash
        or parser_input_hash != entry.parser_input_hash
    ):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_SCOPE_UNREVIEWED",)
        )
    if (
        fact_semantic_digest(report) != entry.fact_digest
        or report_period_end != entry.report_period_end
    ):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_SOURCE_MISMATCH",)
        )
    finance_lease_concepts = {
        "us-gaap:FinanceLeaseLiability",
        "us-gaap:FinanceLeaseLiabilityCurrent",
        "us-gaap:FinanceLeaseLiabilityNoncurrent",
    }
    if any(fact.concept in finance_lease_concepts for fact in report.facts):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_OBSERVATION_PRESENT",)
        )
    lease_notes = tuple(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:LesseeOperatingLeasesTextBlock"
        and not fact.is_numeric
    )
    if (
        len(lease_notes) != 1
        or sha256_digest(lease_notes[0]) != entry.lease_note_digest
    ):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_WITNESS_MISMATCH",)
        )
    note = lease_notes[0]
    visible_note = visible_accounting_text(note.value)
    periods = (
        OriginalFinanceLeaseAbsencePeriod(
            period_end=entry.report_period_end,
            exact_quotes=entry.exact_quotes,
            date_quote=entry.date_quote,
        ),
        *entry.comparative_periods,
    )
    if len({item.period_end for item in periods}) != len(periods) or any(
        item.period_end > entry.report_period_end
        or not item.exact_quotes
        or any(quote not in visible_note for quote in item.exact_quotes)
        or (
            item.period_end < entry.report_period_end
            and (
                item.date_quote is None
                or item.date_quote not in item.exact_quotes
                or _period_date_witness(item.period_end, item.date_quote) is None
            )
        )
        or (
            item.period_end == entry.report_period_end
            and item.date_quote is not None
            and (
                item.date_quote not in item.exact_quotes
                or _period_date_witness(item.period_end, item.date_quote) is None
            )
        )
        for item in periods
    ):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_FINANCE_LEASE_ABSENCE_WITNESS_MISMATCH",)
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version="registered-cvr-finance-lease-absence-v1",
        normalized_field=normalized_field,
        issuer_id=cik,
        accession_number=accession_number,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        parser_fact_digest=entry.fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=item.period_end, instant=True),
                disposition="confirmed_absent",
                absence_passages=tuple(
                    AbsencePassageV1(
                        parsed_fact_digest=sha256_digest(note),
                        exact_quote=quote,
                        period_witness=(
                            _period_date_witness(item.period_end, quote)
                            if quote == item.date_quote
                            else None
                        ),
                    )
                    for quote in item.exact_quotes
                ),
                rationale="registered-cvr-finance-lease-absence-v1",
            )
            for item in sorted(periods, key=lambda value: value.period_end)
        ),
    )
    return LeaseLiabilitySelection(rules=rules, selected=(note,))


def _eligible(
    fact: ParsedXbrlFactV1,
    cik: str,
    *,
    location: Literal["current", "noncurrent"] | None,
) -> bool:
    try:
        amount = Decimal(fact.value)
    except InvalidOperation:
        return False
    return (
        fact.is_numeric
        and amount.is_finite()
        and amount >= 0
        and fact.unit == "iso4217:USD"
        and fact.instant is not None
        and fact.period_start is None
        and fact.period_end is None
        and fact.dimensions == _LOCATIONS[location]
        and fact.consolidation_scope == ("segmented" if location else "consolidated")
        and fact.security_scope
        in ({"segmented"} if location else {"issuer", "consolidated", "unspecified"})
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and re.fullmatch(r"[0-9]{1,10}", fact.entity_identifier or "") is not None
        and (fact.entity_identifier or "").lstrip("0") == cik.lstrip("0")
        and re.fullmatch(
            r"http://(?:fasb\.org|xbrl\.us)/us-gaap/\d{4}(?:-\d{2}-\d{2})?",
            fact.namespace_uri or "",
        )
        is not None
        and (
            fact.decimals == "INF"
            or re.fullmatch(r"-?[0-9]+", fact.decimals or "") is not None
        )
    )


def _one(
    matches: tuple[ParsedXbrlFactV1, ...],
    cik: str,
    *,
    location: Literal["current", "noncurrent"] | None = None,
) -> tuple[ParsedXbrlFactV1 | None, str | None]:
    if not matches:
        return None, "MAPPING_LEASE_COMPONENT_MISSING"
    if any(not _eligible(fact, cik, location=location) for fact in matches):
        return None, "MAPPING_LEASE_COMPONENT_INVALID"
    if len({(Decimal(f.value), f.decimals, f.namespace_uri) for f in matches}) != 1:
        return None, "MAPPING_OBSERVATION_CONFLICT"
    return min(matches, key=sha256_digest), None


def select_lease_liability(
    original: OriginalIssuerEvidenceV1,
    normalized_field: str,
    *,
    security_id: str | None = None,
    input_digests: MappingInputDigests | None = None,
) -> LeaseLiabilitySelection:
    return select_lease_liability_from_report(
        original.report,
        issuer_id=original.source.cik,
        accession_number=original.source.accession_number,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        report_period_end=original.report_period_end,
        normalized_field=normalized_field,
        security_id=security_id,
        input_digests=input_digests,
    )


def select_lease_liability_from_report(
    report: ArelleParseReportV1,
    *,
    issuer_id: str,
    accession_number: str,
    raw_content_hash: str,
    parser_input_hash: str,
    report_period_end: date | None,
    normalized_field: str,
    security_id: str | None = None,
    target_instant: date | None = None,
    input_digests: MappingInputDigests | None = None,
) -> LeaseLiabilitySelection:
    """Select lease facts from an already verified parser report.

    Source-package and filing-policy validation belong to the caller. This
    function owns only lease role selection, arithmetic, and overlap metadata.
    """
    concept = _CONCEPTS.get(normalized_field)
    direct_current_concept = concept + "Current" if concept is not None else None
    dimensional_current_evidence = tuple(
        fact
        for fact in report.facts
        if fact.concept == concept
        and fact.dimensions == _CURRENT_LOCATION
        and (target_instant is None or fact.instant == target_instant)
    )
    direct_current_evidence = tuple(
        fact
        for fact in report.facts
        if fact.concept == direct_current_concept
        and not fact.dimensions
        and (target_instant is None or fact.instant == target_instant)
    )
    if concept is None or not (dimensional_current_evidence or direct_current_evidence):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_LEASE_SCOPE_UNSUPPORTED",)
        )
    noncurrent = normalized_field.startswith("long_term_")
    direct_concept = concept + ("Noncurrent" if noncurrent else "Current")
    facts = tuple(
        sorted(
            (
                fact
                for fact in report.facts
                if fact.concept in {concept, direct_concept, direct_current_concept}
            ),
            key=sha256_digest,
        )
    )
    dimensional_current_facts = dimensional_current_evidence
    dimensional_instants = {fact.instant for fact in dimensional_current_facts}
    direct_current_facts = tuple(
        fact
        for fact in direct_current_evidence
        if not dimensional_current_facts or fact.instant in dimensional_instants
    )
    if any(
        not _eligible(fact, issuer_id, location="current")
        for fact in dimensional_current_facts
    ) or any(
        not _eligible(fact, issuer_id, location=None) for fact in direct_current_facts
    ):
        return LeaseLiabilitySelection(
            reason_codes=("MAPPING_LEASE_COMPONENT_INVALID",)
        )
    selected: list[ParsedXbrlFactV1] = []
    periods: list[AccountingPeriodRuleV1] = []
    current_instants = {
        fact.instant
        for fact in (*dimensional_current_facts, *direct_current_facts)
        if fact.instant is not None
    }
    for instant in sorted(current_instants):
        if report_period_end is None or instant > report_period_end:
            return LeaseLiabilitySelection(
                reason_codes=("MAPPING_PERIOD_AFTER_ORIGINAL",)
            )
        dimensional_current, reason = (
            _one(
                tuple(
                    fact
                    for fact in dimensional_current_facts
                    if fact.instant == instant
                ),
                issuer_id,
                location="current",
            )
            if any(fact.instant == instant for fact in dimensional_current_facts)
            else (None, None)
        )
        if reason is not None:
            return LeaseLiabilitySelection(reason_codes=(reason,))
        direct_current, reason = (
            _one(
                tuple(fact for fact in direct_current_facts if fact.instant == instant),
                issuer_id,
            )
            if any(fact.instant == instant for fact in direct_current_facts)
            else (None, None)
        )
        if reason is not None:
            return LeaseLiabilitySelection(reason_codes=(reason,))
        if (
            dimensional_current is not None
            and direct_current is not None
            and (
                dimensional_current.namespace_uri != direct_current.namespace_uri
                or Decimal(dimensional_current.value) != Decimal(direct_current.value)
            )
        ):
            return LeaseLiabilitySelection(
                reason_codes=("MAPPING_OBSERVATION_CONFLICT",)
            )
        current = dimensional_current or direct_current
        if current is None:
            continue
        components = [
            AccountingComponentV1(
                parsed_fact_digest=sha256_digest(current),
                sign=-1 if noncurrent else 1,
                balance_sheet_location="other_current_liabilities",
            )
        ]
        observations = [current]
        totals = tuple(
            f
            for f in facts
            if f.concept == concept and f.instant == instant and not f.dimensions
        )
        if noncurrent or totals:
            total, reason = _one(
                totals,
                issuer_id,
            )
            if reason is not None:
                return LeaseLiabilitySelection(reason_codes=(reason,))
            assert total is not None
            if total.namespace_uri != current.namespace_uri:
                return LeaseLiabilitySelection(
                    reason_codes=("MAPPING_LEASE_COMPONENT_INVALID",)
                )
            if Decimal(current.value) > Decimal(total.value):
                return LeaseLiabilitySelection(
                    reason_codes=("MAPPING_LEASE_RESIDUAL_INVALID",)
                )
        if noncurrent:
            assert total is not None
            components.insert(
                0, AccountingComponentV1(parsed_fact_digest=sha256_digest(total))
            )
            observations.insert(0, total)
        selected.extend(observations)
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=instant, instant=True),
                disposition="derived" if noncurrent else "classified",
                components=tuple(components),
                rationale=_POLICY,
            )
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=_POLICY,
        normalized_field=normalized_field,
        issuer_id=issuer_id,
        accession_number=accession_number,
        raw_content_hash=raw_content_hash,
        parser_input_hash=parser_input_hash,
        parser_fact_digest=(
            input_digests.report_fact_digest(report)
            if input_digests is not None
            else fact_semantic_digest(report)
        ),
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(periods),
    )
    for period in periods:
        refs = set(period.source_references())
        observations_for_period = tuple(f for f in selected if sha256_digest(f) in refs)
        try:
            value = evaluate_period_rule(rules, period, observations_for_period)
        except AccountingRoleError as error:
            return LeaseLiabilitySelection(reason_codes=(error.code,))
        if value is None or value < 0:
            return LeaseLiabilitySelection(
                reason_codes=("MAPPING_LEASE_RESIDUAL_INVALID",)
            )
        alternatives: tuple[tuple[str, Literal["noncurrent"] | None], ...] = (
            ((direct_concept, None), (concept, "noncurrent"))
            if noncurrent
            else ((direct_concept, None),)
        )
        for alternate_concept, location in alternatives:
            matches = tuple(
                f
                for f in facts
                if f.concept == alternate_concept
                and f.instant == period.period.period_end
                and f.dimensions == _LOCATIONS[location]
            )
            if not matches:
                continue
            observation, reason = _one(matches, issuer_id, location=location)
            if reason is not None:
                return LeaseLiabilitySelection(reason_codes=(reason,))
            assert observation is not None
            if observation.namespace_uri != observations_for_period[0].namespace_uri:
                return LeaseLiabilitySelection(
                    reason_codes=("MAPPING_LEASE_COMPONENT_INVALID",)
                )
            if Decimal(observation.value) != value:
                return LeaseLiabilitySelection(
                    reason_codes=("MAPPING_OBSERVATION_CONFLICT",)
                )
    if security_id is not None:
        rules = AccountingRoleRuleSetV1.model_validate(
            {
                **rules.model_dump(exclude={"protocol", "security_id"}),
                "security_id": security_id,
            }
        )
    return LeaseLiabilitySelection(rules=rules, selected=tuple(selected))
