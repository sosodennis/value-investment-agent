"""Source-bound debt totals that include finance leases.

Some issuers report debt and finance leases as one current or noncurrent
subtotal. Keep the subtotal and the finance-lease component as separate source
facts, then derive the debt residual once.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re

from .accounting_roles import (
    AccountingComponentV1,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleError,
    AccountingRoleRules,
    AccountingRoleRuleSetV1,
    IssuerAccountingRoleRuleSetV1,
    evaluate_period_rule,
)
from .arelle_parser import fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import sha256_digest


ROLE_CURRENT = "current_interest_bearing_debt"
ROLE_NONCURRENT = "long_term_interest_bearing_debt"
_COMPOSITE_LOCAL = {
    ROLE_CURRENT: "LongTermDebtAndFinanceLeasesCurrent",
    ROLE_NONCURRENT: "LongTermDebtAndFinanceLeasesNoncurrent",
}
_LEASE_CONCEPT = {
    ROLE_CURRENT: "us-gaap:FinanceLeaseLiabilityCurrent",
    ROLE_NONCURRENT: "us-gaap:FinanceLeaseLiabilityNoncurrent",
}
_POLICY = "composite-debt-minus-finance-lease-v1"
_NAMESPACE = re.compile(r"http://(?:fasb\.org|xbrl\.us)/us-gaap/\d{4}(?:-\d{2}-\d{2})?")


@dataclass(frozen=True)
class CompositeDebtSelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    reason_codes: tuple[str, ...] = ()


def composite_debt_present(original: OriginalIssuerEvidenceV1, role: str) -> bool:
    local = _COMPOSITE_LOCAL.get(role)
    return local is not None and any(
        fact.concept.rsplit(":", 1)[-1] == local and not fact.dimensions
        for fact in original.report.facts
    )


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
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"issuer", "consolidated", "unspecified"}
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and fact.entity_identifier is not None
        and re.fullmatch(r"[0-9]{1,10}", fact.entity_identifier or "") is not None
        and int(fact.entity_identifier or "0") == int(cik)
        and fact.instant is not None
        and fact.period_start is None
        and fact.period_end is None
        and (
            _NAMESPACE.fullmatch(fact.namespace_uri or "") is not None
            or fact.concept.rsplit(":", 1)[-1] in _COMPOSITE_LOCAL.values()
        )
        and (
            fact.decimals == "INF"
            or re.fullmatch(r"-?[0-9]+", fact.decimals or "") is not None
        )
    )


def select_composite_debt(
    original: OriginalIssuerEvidenceV1,
    role: str,
    *,
    security_id: str | None = None,
) -> CompositeDebtSelection:
    composite_local = _COMPOSITE_LOCAL.get(role)
    lease_concept = _LEASE_CONCEPT.get(role)
    if composite_local is None or lease_concept is None:
        return CompositeDebtSelection(
            reason_codes=("MAPPING_COMPOSITE_DEBT_ROLE_UNSUPPORTED",)
        )
    composites = tuple(
        sorted(
            (
                f
                for f in original.report.facts
                if f.concept.rsplit(":", 1)[-1] == composite_local and not f.dimensions
            ),
            key=sha256_digest,
        )
    )
    leases = tuple(
        sorted(
            (
                f
                for f in original.report.facts
                if f.concept == lease_concept and not f.dimensions
            ),
            key=sha256_digest,
        )
    )
    if not composites or not leases:
        return CompositeDebtSelection(
            reason_codes=("MAPPING_COMPOSITE_DEBT_COMPONENT_MISSING",)
        )
    if any(not _eligible(f, original.source.cik) for f in (*composites, *leases)):
        return CompositeDebtSelection(
            reason_codes=("MAPPING_COMPOSITE_DEBT_COMPONENT_INVALID",)
        )
    selected: list[ParsedXbrlFactV1] = []
    periods: list[AccountingPeriodRuleV1] = []
    for instant in sorted({f.instant for f in composites if f.instant is not None}):
        if original.report_period_end is None or instant > original.report_period_end:
            return CompositeDebtSelection(
                reason_codes=("MAPPING_PERIOD_AFTER_ORIGINAL",)
            )
        totals = tuple(f for f in composites if f.instant == instant)
        lease_values = tuple(f for f in leases if f.instant == instant)
        if (
            len({(Decimal(f.value), f.decimals) for f in totals}) != 1
            or len({(Decimal(f.value), f.decimals) for f in lease_values}) != 1
        ):
            return CompositeDebtSelection(
                reason_codes=("MAPPING_COMPOSITE_DEBT_CONFLICT",)
            )
        if not lease_values:
            return CompositeDebtSelection(
                reason_codes=("MAPPING_COMPOSITE_DEBT_COMPONENT_MISSING",)
            )
        total, lease = min(totals, key=sha256_digest), lease_values[0]
        if Decimal(lease.value) > Decimal(total.value):
            return CompositeDebtSelection(
                reason_codes=("MAPPING_COMPOSITE_DEBT_RESIDUAL_INVALID",)
            )
        selected.extend((total, lease))
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=instant, instant=True),
                disposition="derived",
                components=(
                    AccountingComponentV1(
                        parsed_fact_digest=sha256_digest(total), sign=1
                    ),
                    AccountingComponentV1(
                        parsed_fact_digest=sha256_digest(lease), sign=-1
                    ),
                ),
                rationale=_POLICY,
            )
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=_POLICY,
        normalized_field=role,
        issuer_id=original.source.cik,
        accession_number=original.source.accession_number,
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        parser_fact_digest=fact_semantic_digest(original.report),
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(periods),
    )
    for period in periods:
        refs = set(period.source_references())
        try:
            evaluate_period_rule(
                rules, period, tuple(f for f in selected if sha256_digest(f) in refs)
            )
        except AccountingRoleError as error:
            return CompositeDebtSelection(reason_codes=(error.code,))
    if security_id is not None:
        rules = AccountingRoleRuleSetV1.model_validate(
            {
                **rules.model_dump(exclude={"protocol", "security_id"}),
                "security_id": security_id,
            }
        )
    return CompositeDebtSelection(rules=rules, selected=tuple(selected))
