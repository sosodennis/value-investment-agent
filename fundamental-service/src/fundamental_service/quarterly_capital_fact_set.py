"""Build a source-bound, partial capital candidate set from Q3 mapping owners."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal, TypeAlias
from urllib.parse import urlsplit

from pydantic import Field, model_validator

from .accounting_roles import (
    AccountingComponentV1,
    AccountingRoleError,
    AccountingRoleEvidenceV1,
    IssuerAccountingRoleRuleSetV1,
    accounting_reported_decimals,
    evaluate_period_rule,
)
from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .contracts import (
    PeriodType,
    SourceProvenanceV1,
    SourceRecordV1,
    SourceRole,
    StrictModel,
)
from .facts import CanonicalMappingV1, FactCandidateV1
from .q3_preferred_stock_mapping import Q3_PREFERRED_PERIOD_END
from .q3_asset_perimeter_mapping import QuarterlyAssetPerimeterDecisionV1
from .q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
)
from .quarterly_mapping import (
    QuarterlyCashMappingDecisionV1,
    QuarterlyCommonSharesMappingDecisionV1,
    QuarterlyCurrentDebtMappingDecisionV1,
    QuarterlyHeldForSaleAssetMappingDecisionV1,
    QuarterlyOperatingLeaseMappingDecisionV1,
    QuarterlyPreferredStockMappingDecisionV1,
)
from .sec_rebuild import parsed_facts_to_candidates
from .serialization import sha256_digest
from .snapshots import SnapshotError
from .valuation_requirements import valuation_requirements_profile


QuarterlyMappingDecisionV1: TypeAlias = (
    QuarterlyCashMappingDecisionV1
    | QuarterlyCommonSharesMappingDecisionV1
    | QuarterlyCurrentDebtMappingDecisionV1
    | QuarterlyHeldForSaleAssetMappingDecisionV1
    | QuarterlyOperatingLeaseMappingDecisionV1
    | QuarterlyNoncontrollingInterestMappingDecisionV1
    | QuarterlyPreferredStockMappingDecisionV1
)


class QuarterlyCapitalFactSetError(ValueError):
    """A source or owner decision cannot produce a quarterly fact set."""

    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


class QuarterlyCapitalFactSetV1(StrictModel):
    """One filing's source-bound candidate observations with missing roles."""

    protocol: Literal["fundamental.quarterly-capital-fact-set.v1"] = (
        "fundamental.quarterly-capital-fact-set.v1"
    )
    status: Literal["partial"] = "partial"
    issuer_id: str = Field(min_length=1)
    security_id: str = Field(min_length=1)
    currency: str = Field(min_length=1)
    valuation_timestamp: datetime
    accession_number: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_artifact_id: str = Field(min_length=1)
    parser_report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_replay_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    decision_artifact_ids: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    facts: tuple[FactCandidateV1, ...] = ()
    present_roles: tuple[str, ...] = ()
    eligible_roles: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    unsupported_evidence: tuple[str, ...] = ()
    non_operating_asset_perimeter_status: Literal[
        "unresolved",
        "bounded",
    ] = Field(default="unresolved", exclude_if=lambda value: value == "unresolved")
    non_operating_assets_carrying_amount_lower_bound: Decimal | None = Field(
        default=None, ge=0, exclude_if=lambda value: value is None
    )
    non_operating_assets_carrying_amount_upper_bound: Decimal | None = Field(
        default=None, ge=0, exclude_if=lambda value: value is None
    )
    asset_perimeter_decision_artifact_id: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    formal_release_authority: Literal[False] = False
    complete_capital_claims: Literal[False] = False
    complete_award_inventory: Literal[False] = False

    @model_validator(mode="after")
    def asset_perimeter_bounds_are_coherent(self) -> "QuarterlyCapitalFactSetV1":
        if self.non_operating_asset_perimeter_status == "bounded":
            if (
                self.non_operating_assets_carrying_amount_lower_bound is None
                or self.non_operating_assets_carrying_amount_upper_bound is None
                or self.asset_perimeter_decision_artifact_id is None
                or self.non_operating_assets_carrying_amount_lower_bound
                > self.non_operating_assets_carrying_amount_upper_bound
            ):
                raise ValueError(
                    "bounded asset perimeters require exact decision bounds"
                )
        elif any(
            value is not None
            for value in (
                self.non_operating_assets_carrying_amount_lower_bound,
                self.non_operating_assets_carrying_amount_upper_bound,
                self.asset_perimeter_decision_artifact_id,
            )
        ):
            raise ValueError("unresolved asset perimeters cannot retain numeric bounds")
        return self


def _source_matches_report(
    source: SourceRecordV1,
    report: ArelleParseReportV1,
    *,
    issuer_id: str,
    valuation_timestamp: datetime,
) -> None:
    if source.role is not SourceRole.FILING or source.form != "10-Q":
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_SOURCE_FORM_UNSUPPORTED",
            "quarterly capital candidates require one original SEC 10-Q source",
        )
    if source.is_amendment or source.filing_version != "original":
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_AMENDMENT_UNSUPPORTED",
            "quarterly capital candidates require the retained original filing",
        )
    if source.accession_number is None:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCESSION_MISSING",
            "the filing source requires an accession number",
        )
    uri = urlsplit(source.uri)
    cik_path = issuer_id.lstrip("0") or "0"
    accession_path = source.accession_number.replace("-", "")
    expected_prefix = f"/Archives/edgar/data/{cik_path}/{accession_path}/"
    if uri.scheme != "https" or uri.hostname not in {"www.sec.gov", "sec.gov"}:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_SOURCE_URI_UNSUPPORTED",
            "the source must be the retained SEC filing URL",
        )
    if not uri.path.startswith(expected_prefix) or not uri.path[len(expected_prefix) :]:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_SOURCE_IDENTITY_MISMATCH",
            "the SEC filing URI does not match the issuer and accession",
        )
    if (
        report.source_content_hash != (source.parser_input_hash or source.content_hash)
        or source.parser_version != report.parser_version
        and source.parser_version != f"arelle-release=={report.parser_version}"
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_PARSER_INPUT_MISMATCH",
            "the parser report does not match the retained source input",
        )
    if source.available_at > valuation_timestamp:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_SOURCE_AFTER_CUTOFF",
            "the filing was unavailable at the fact-set cutoff",
        )
    if not report.offline or report.blocking_finding_codes():
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_PARSER_REPORT_BLOCKED",
            "the parser report must be offline and free of blocking findings",
        )


def _decision_mappings(
    decision: QuarterlyMappingDecisionV1,
) -> tuple[CanonicalMappingV1, ...]:
    if isinstance(decision, QuarterlyOperatingLeaseMappingDecisionV1):
        return (*decision.mappings, *decision.finance_lease_absence_mappings)
    if isinstance(decision, QuarterlyNoncontrollingInterestMappingDecisionV1):
        return (decision.mapping,) if decision.mapping is not None else ()
    if (
        isinstance(decision, QuarterlyCurrentDebtMappingDecisionV1)
        and decision.mapping is not None
        and decision.long_term_mapping is not None
    ):
        return (decision.mapping, decision.long_term_mapping)
    if (
        isinstance(decision, QuarterlyPreferredStockMappingDecisionV1)
        and decision.mapping is not None
        and decision.preferred_claims_mapping is not None
    ):
        return (decision.mapping, decision.preferred_claims_mapping)
    return (decision.mapping,) if decision.mapping is not None else ()


def _decision_role_fields(
    decision: QuarterlyMappingDecisionV1,
) -> tuple[str, ...]:
    if isinstance(decision, QuarterlyOperatingLeaseMappingDecisionV1):
        return (
            "current_operating_lease_liabilities",
            "long_term_operating_lease_liabilities",
            *(
                item.normalized_field
                for item in decision.finance_lease_absence_mappings
            ),
        )
    if isinstance(decision, QuarterlyNoncontrollingInterestMappingDecisionV1):
        return ("noncontrolling_interests",)
    if (
        isinstance(decision, QuarterlyCurrentDebtMappingDecisionV1)
        and decision.long_term_mapping is not None
    ):
        return (
            "current_interest_bearing_debt",
            "long_term_interest_bearing_debt",
        )
    if (
        isinstance(decision, QuarterlyPreferredStockMappingDecisionV1)
        and decision.preferred_claims_mapping is not None
    ):
        return ("preferred_shares_outstanding", "preferred_claims")
    return (decision.normalized_field,)


def _decision_order(
    decision: QuarterlyMappingDecisionV1,
    required_fields: tuple[str, ...],
) -> tuple[int, str]:
    field_positions = {field: index for index, field in enumerate(required_fields)}
    position = min(
        (
            field_positions.get(field, len(field_positions))
            for field in _decision_role_fields(decision)
        ),
        default=len(field_positions),
    )
    return position, decision.artifact_id


def _decision_expected_values(
    decision: QuarterlyMappingDecisionV1,
) -> dict[str, Decimal]:
    if isinstance(decision, QuarterlyOperatingLeaseMappingDecisionV1):
        values: dict[str, Decimal] = {}
        if decision.current_value is not None:
            values["current_operating_lease_liabilities"] = decision.current_value
        if decision.noncurrent_value is not None:
            values["long_term_operating_lease_liabilities"] = decision.noncurrent_value
        values.update(
            {
                item.normalized_field: Decimal(0)
                for item in decision.finance_lease_absence_mappings
            }
        )
        return values
    if isinstance(decision, QuarterlyNoncontrollingInterestMappingDecisionV1):
        return (
            {"noncontrolling_interests": decision.value}
            if decision.value is not None
            else {}
        )
    if isinstance(decision, QuarterlyCurrentDebtMappingDecisionV1):
        values = {}
        if (
            decision.mapping is not None
            and decision.mapping.accounting_rules is not None
        ):
            current_classifications = tuple(
                component.current_debt_classification
                for period in decision.mapping.accounting_rules.periods
                for component in period.components
                if isinstance(component, AccountingComponentV1)
                and component.current_debt_classification is not None
            )
            if len(current_classifications) == 1:
                values["current_interest_bearing_debt"] = Decimal(
                    current_classifications[0].selected_value
                )
        if (
            decision.long_term_mapping is not None
            and decision.long_term_debt_value is not None
        ):
            values["long_term_interest_bearing_debt"] = decision.long_term_debt_value
        return values
    if (
        isinstance(decision, QuarterlyPreferredStockMappingDecisionV1)
        and decision.preferred_claims_mapping is not None
    ):
        values = {}
        if decision.value is not None:
            values["preferred_shares_outstanding"] = decision.value
        if decision.preferred_claims_value is not None:
            values["preferred_claims"] = decision.preferred_claims_value
        return values
    value = decision.value
    mapping = decision.mapping
    if value is None or mapping is None:
        return {}
    return {mapping.normalized_field: value}


def _accounting_candidate(
    mapping: CanonicalMappingV1,
    *,
    report: ArelleParseReportV1,
    parser_report_artifact_hash: str,
    source: SourceRecordV1,
    issuer_id: str,
) -> FactCandidateV1:
    rules = mapping.accounting_rules
    if not isinstance(rules, IssuerAccountingRoleRuleSetV1):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_SCOPE_UNSUPPORTED",
            "quarterly computed candidates require an issuer accounting rule set",
            field=mapping.normalized_field,
        )
    if (
        rules.issuer_id != issuer_id
        or rules.accession_number != source.accession_number
        or rules.raw_content_hash != source.content_hash
        or rules.parser_input_hash != (source.parser_input_hash or source.content_hash)
        or rules.parser_fact_digest != fact_semantic_digest(report)
        or rules.normalized_field != mapping.normalized_field
        or source.is_amendment
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_SOURCE_MISMATCH",
            "the quarterly accounting rules do not match this retained filing",
            field=mapping.normalized_field,
        )
    periods = tuple(
        rule
        for rule in rules.periods
        if rule.period.instant and rule.period.period_end <= source.available_at.date()
    )
    if len(periods) != 1:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_PERIOD_UNSUPPORTED",
            "a quarterly capital mapping must identify one eligible instant period",
            field=mapping.normalized_field,
        )
    period_rule = periods[0]
    facts_by_digest = {sha256_digest(fact): fact for fact in report.facts}
    source_digests = period_rule.source_references()
    if not source_digests or any(
        digest not in facts_by_digest for digest in source_digests
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_SOURCE_FACT_MISSING",
            "the accounting rule references a fact absent from its exact parser report",
            field=mapping.normalized_field,
        )
    source_facts = tuple(
        sorted(
            (facts_by_digest[digest] for digest in source_digests), key=sha256_digest
        )
    )
    if any(fact.entity_identifier != issuer_id for fact in source_facts):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_FACT_SCOPE_MISMATCH",
            "computed capital roles require exact issuer-owned source facts",
            field=mapping.normalized_field,
        )
    try:
        value = evaluate_period_rule(rules, period_rule, source_facts)
    except AccountingRoleError as error:
        raise QuarterlyCapitalFactSetError(
            f"QUARTERLY_FACT_SET_{error.code}",
            str(error),
            field=mapping.normalized_field,
        ) from error
    if value is None:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ACCOUNTING_VALUE_MISSING",
            "a present accounting period must resolve to a numeric candidate value",
            field=mapping.normalized_field,
        )
    evidence = AccountingRoleEvidenceV1(
        rule_set=rules,
        period_rule=period_rule,
        source_facts=source_facts,
        value=value,
    )
    period_end = period_rule.period.period_end
    provenance = SourceProvenanceV1(
        source_url=source.uri,
        content_hash=source.content_hash,
        source_role=source.role,
        captured_at=source.captured_at,
        available_at=source.available_at,
        filed_at=source.filed_at,
        accession_number=source.accession_number,
        parser_version=report.parser_version,
        taxonomy_version=report.taxonomy_version,
        terms_reference=source.terms_reference,
    )
    candidate_identity = {
        "source": source.content_hash,
        "parser_report": parser_report_artifact_hash,
        "mapping": mapping.decision_id,
        "period": period_rule,
        "value": value,
    }
    return FactCandidateV1(
        candidate_id="quarterly-role-candidate-" + sha256_digest(candidate_identity),
        issuer_id=issuer_id,
        concept=f"computed:{mapping.normalized_field}",
        normalized_field=mapping.normalized_field,
        value=value,
        unit=rules.unit,
        scale=0,
        currency=rules.currency,
        period_type=PeriodType.INSTANT,
        instant=period_end,
        entity_scope=issuer_id,
        consolidation_scope="consolidated",
        security_scope="issuer",
        as_of=datetime.combine(period_end, datetime.min.time(), tzinfo=UTC),
        available_at=source.available_at,
        filed_at=source.filed_at,
        captured_at=source.captured_at,
        accession_number=source.accession_number,
        filing_version=source.filing_version or "original",
        is_amendment=source.is_amendment,
        amends_accession=source.amends_accession,
        supersedes_accession=source.supersedes_accession,
        amendment_scope=source.amendment_scope,
        decimals=accounting_reported_decimals(period_rule, source_facts),
        context_id=f"quarterly-accounting-role:{mapping.decision_id}",
        unit_qname=rules.unit,
        measure=rules.unit,
        source=provenance,
        taxonomy_version=report.taxonomy_version,
        mapping=mapping,
        accounting_evidence=evidence,
    )


def _preferred_claims_candidate(
    decision: QuarterlyPreferredStockMappingDecisionV1,
    mapping: CanonicalMappingV1,
    *,
    report: ArelleParseReportV1,
    parser_report_artifact_hash: str,
    source: SourceRecordV1,
    issuer_id: str,
    valuation_timestamp: datetime,
) -> FactCandidateV1:
    witness = decision.preferred_claims_witness
    scope = mapping.observation_scope
    if (
        mapping != decision.preferred_claims_mapping
        or mapping.normalized_field != "preferred_claims"
        or witness is None
        or scope is None
        or decision.preferred_claims_value != Decimal(0)
        or decision.preferred_claims_unit != "iso4217:USD"
        or witness.issuer_id != issuer_id
        or witness.accession_number != source.accession_number
        or witness.raw_content_hash != source.content_hash
        or witness.parser_input_hash
        != (source.parser_input_hash or source.content_hash)
        or witness.parser_fact_digest != fact_semantic_digest(report)
        or witness.report_artifact_hash != parser_report_artifact_hash
        or witness.available_at != source.available_at
        or witness.cutoff_at != valuation_timestamp
        or witness.period_end != Q3_PREFERRED_PERIOD_END
        or report.source_content_hash != witness.parser_input_hash
        or scope.issuer_id != issuer_id
        or scope.accession_number != source.accession_number
        or scope.raw_content_hash != source.content_hash
        or scope.parser_input_hash != (source.parser_input_hash or source.content_hash)
        or set(scope.observation_digests) != set(witness.source_fact_digests())
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_PREFERRED_CLAIMS_WITNESS_MISMATCH",
            "the preferred-claims witness does not bind this Q3 parser report",
            field="preferred_claims",
        )

    expected_roles = {
        "us-gaap:PreferredStockSharesOutstanding": (
            witness.outstanding_shares_fact_digest,
            "0",
            "xbrli:shares",
        ),
        "us-gaap:PreferredStockSharesAuthorized": (
            witness.authorized_shares_fact_digest,
            "500000",
            "xbrli:shares",
        ),
        "us-gaap:PreferredStockValue": (
            witness.reported_value_fact_digest,
            "",
            "iso4217:USD",
        ),
    }
    facts_by_digest = {
        sha256_digest(fact): fact
        for fact in report.facts
        if sha256_digest(fact) in set(witness.source_fact_digests())
    }
    if set(facts_by_digest) != set(witness.source_fact_digests()):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_PREFERRED_CLAIMS_SOURCE_MISSING",
            "the retained report does not contain every preferred-claims witness fact",
            field="preferred_claims",
        )
    if len({fact.context_id for fact in facts_by_digest.values()}) != 1:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_PREFERRED_CLAIMS_SCOPE_MISMATCH",
            "preferred-claims witness facts must share one balance-sheet context",
            field="preferred_claims",
        )
    for concept, (
        expected_digest,
        expected_value,
        expected_unit,
    ) in expected_roles.items():
        fact = facts_by_digest[expected_digest]
        if (
            fact.concept != concept
            or fact.value != expected_value
            or fact.unit != expected_unit
            or fact.instant != witness.period_end
            or fact.dimensions
            or fact.entity_identifier != issuer_id
            or fact.consolidation_scope != "consolidated"
            or fact.security_scope != "unspecified"
        ):
            raise QuarterlyCapitalFactSetError(
                "QUARTERLY_FACT_SET_PREFERRED_CLAIMS_SOURCE_MISMATCH",
                "the preferred-claims witness facts differ from the retained report",
                field="preferred_claims",
            )
    provenance = SourceProvenanceV1(
        source_url=source.uri,
        content_hash=source.content_hash,
        source_role=source.role,
        captured_at=source.captured_at,
        available_at=source.available_at,
        filed_at=source.filed_at,
        accession_number=source.accession_number,
        parser_version=report.parser_version,
        taxonomy_version=report.taxonomy_version,
        terms_reference=source.terms_reference,
    )
    candidate_identity = {
        "source": source.content_hash,
        "parser_report": parser_report_artifact_hash,
        "mapping": mapping.decision_id,
        "witness": witness,
        "value": Decimal(0),
    }
    return FactCandidateV1(
        candidate_id="quarterly-role-candidate-" + sha256_digest(candidate_identity),
        issuer_id=issuer_id,
        concept="computed:preferred_claims",
        normalized_field="preferred_claims",
        value=Decimal(0),
        unit="iso4217:USD",
        scale=0,
        currency="USD",
        period_type=PeriodType.INSTANT,
        instant=witness.period_end,
        entity_scope=issuer_id,
        consolidation_scope="consolidated",
        security_scope="issuer",
        as_of=datetime.combine(witness.period_end, datetime.min.time(), tzinfo=UTC),
        available_at=source.available_at,
        filed_at=source.filed_at,
        captured_at=source.captured_at,
        accession_number=source.accession_number,
        filing_version=source.filing_version or "original",
        is_amendment=source.is_amendment,
        amends_accession=source.amends_accession,
        supersedes_accession=source.supersedes_accession,
        amendment_scope=source.amendment_scope,
        decimals=0,
        context_id=f"quarterly-preferred-claims:{mapping.decision_id}",
        unit_qname="iso4217:USD",
        measure="iso4217:USD",
        source=provenance,
        taxonomy_version=report.taxonomy_version,
        mapping=mapping,
    )


def _candidate_conflicts(facts: Iterable[FactCandidateV1]) -> tuple[str, ...]:
    grouped: dict[tuple[object, ...], set[Decimal | str | bool]] = defaultdict(set)
    for fact in facts:
        key = (
            fact.normalized_field,
            fact.period_start,
            fact.period_end,
            fact.instant,
            fact.unit,
            fact.security_id,
            tuple((item.name, item.member) for item in fact.dimensions),
        )
        if isinstance(fact.value, (Decimal, str, bool)):
            grouped[key].add(fact.value)
    conflicts = [
        f"{key[0]}:{key[1] or key[3]}:{key[2]}:{key[4]}"
        for key, values in grouped.items()
        if len(values) > 1
    ]
    return tuple(sorted(conflicts))


def build_quarterly_capital_fact_set(
    *,
    issuer_id: str,
    security_id: str,
    currency: str,
    source: SourceRecordV1,
    report: ArelleParseReportV1,
    parser_report_artifact_hash: str,
    decisions: tuple[QuarterlyMappingDecisionV1, ...],
    valuation_timestamp: datetime,
    asset_perimeter: QuarterlyAssetPerimeterDecisionV1 | None = None,
) -> QuarterlyCapitalFactSetV1:
    """Rebuild mapped Q3 facts without granting release or completeness claims."""
    if valuation_timestamp.tzinfo is None or valuation_timestamp.utcoffset() is None:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_CUTOFF_UNAWARE",
            "the quarterly fact-set cutoff must be timezone-aware",
        )
    if not issuer_id or not security_id or not currency:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_IDENTITY_MISSING",
            "issuer, security, and currency are required",
        )
    _source_matches_report(
        source,
        report,
        issuer_id=issuer_id,
        valuation_timestamp=valuation_timestamp,
    )
    report_hash = parser_report_artifact_hash
    if len(report_hash) != 64 or any(
        character not in "0123456789abcdef" for character in report_hash
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_REPORT_ARTIFACT_HASH_INVALID",
            "the retained parser report artifact hash must be a lowercase SHA-256",
        )
    if sha256_digest(report.model_dump(mode="json", exclude_none=False)) != report_hash:
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_REPORT_ARTIFACT_MISMATCH",
            "the parsed report does not reproduce its retained canonical artifact hash",
        )
    if asset_perimeter is not None and (
        asset_perimeter.status != "approved"
        or asset_perimeter.issuer_id != issuer_id
        or asset_perimeter.accession_number != source.accession_number
        or asset_perimeter.raw_content_hash != source.content_hash
        or asset_perimeter.parser_input_hash
        != (source.parser_input_hash or source.content_hash)
        or asset_perimeter.parser_report_artifact_hash != report_hash
        or asset_perimeter.parser_fact_digest != fact_semantic_digest(report)
        or asset_perimeter.period_end != date(2026, 9, 30)
        or asset_perimeter.cutoff_at != valuation_timestamp
    ):
        raise QuarterlyCapitalFactSetError(
            "QUARTERLY_FACT_SET_ASSET_PERIMETER_IDENTITY_MISMATCH",
            "asset bounds must match the exact Q3 filing, parser report, and cutoff",
            field="non_operating_assets",
        )
    report_artifact_id = f"sec-parser-action-report-v1:{report_hash}"
    report_fact_digest = fact_semantic_digest(report)
    candidates_by_id: dict[str, FactCandidateV1] = {}
    decision_ids: set[str] = set()
    unsupported_fields: set[str] = set()
    evidence_refs = {
        source.content_hash,
        source.parser_input_hash or source.content_hash,
        report_hash,
        report_fact_digest,
    }
    if asset_perimeter is not None:
        decision_ids.add(asset_perimeter.artifact_id)
        evidence_refs.update(asset_perimeter.evidence_refs)
        evidence_refs.add(sha256_digest(asset_perimeter))

    required_fields = valuation_requirements_profile(
        "fcff_dcf"
    ).point_in_time_fact_fields
    for decision in sorted(
        decisions, key=lambda item: _decision_order(item, required_fields)
    ):
        if decision.status != "approved":
            field = _decision_role_fields(decision)[0]
            raise QuarterlyCapitalFactSetError(
                "QUARTERLY_FACT_SET_MAPPING_ABSTAIN",
                "the first abstained required mapping stops fact-set construction",
                field=field,
            )
        mappings = _decision_mappings(decision)
        if not mappings:
            raise QuarterlyCapitalFactSetError(
                "QUARTERLY_FACT_SET_MAPPING_MISSING",
                "an approved mapping decision must retain its mapping",
            )
        if report_artifact_id not in decision.artifact_ids:
            raise QuarterlyCapitalFactSetError(
                "QUARTERLY_FACT_SET_REPORT_ARTIFACT_MISMATCH",
                "the decision does not name this exact retained parser report",
            )
        if report_hash not in decision.evidence_refs:
            raise QuarterlyCapitalFactSetError(
                "QUARTERLY_FACT_SET_REPORT_ARTIFACT_MISMATCH",
                "the decision evidence does not bind the parser report bytes",
            )
        decision_ids.add(decision.artifact_id)
        evidence_refs.update(decision.evidence_refs)
        evidence_refs.add(sha256_digest(decision))

        for mapping in mappings:
            if (
                isinstance(decision, QuarterlyPreferredStockMappingDecisionV1)
                and mapping.normalized_field == "preferred_claims"
            ):
                candidate = _preferred_claims_candidate(
                    decision,
                    mapping,
                    report=report,
                    parser_report_artifact_hash=report_hash,
                    source=source,
                    issuer_id=issuer_id,
                    valuation_timestamp=valuation_timestamp,
                )
                expected_value = _decision_expected_values(decision).get(
                    mapping.normalized_field
                )
                if expected_value is None or candidate.value != expected_value:
                    raise QuarterlyCapitalFactSetError(
                        "QUARTERLY_FACT_SET_DECISION_VALUE_MISMATCH",
                        "the preferred-claims candidate differs from its no-outstanding-share witness",
                        field=mapping.normalized_field,
                    )
                candidates_by_id[candidate.candidate_id] = candidate
                continue
            if mapping.accounting_rules is not None:
                if isinstance(
                    decision,
                    (
                        QuarterlyOperatingLeaseMappingDecisionV1,
                        QuarterlyNoncontrollingInterestMappingDecisionV1,
                    ),
                ):
                    candidate = _accounting_candidate(
                        mapping,
                        report=report,
                        parser_report_artifact_hash=report_hash,
                        source=source,
                        issuer_id=issuer_id,
                    )
                    expected_value = _decision_expected_values(decision).get(
                        mapping.normalized_field
                    )
                    if expected_value is None or candidate.value != expected_value:
                        raise QuarterlyCapitalFactSetError(
                            "QUARTERLY_FACT_SET_DECISION_VALUE_MISMATCH",
                            "the computed capital candidate differs from its approved owner value",
                            field=mapping.normalized_field,
                        )
                    candidates_by_id[candidate.candidate_id] = candidate
                    continue
                if isinstance(decision, QuarterlyCurrentDebtMappingDecisionV1):
                    rules = mapping.accounting_rules
                    if (
                        rules.issuer_id != issuer_id
                        or rules.accession_number != source.accession_number
                        or rules.raw_content_hash != source.content_hash
                        or rules.parser_input_hash
                        != (source.parser_input_hash or source.content_hash)
                    ):
                        raise QuarterlyCapitalFactSetError(
                            "QUARTERLY_FACT_SET_ACCOUNTING_SOURCE_MISMATCH",
                            "the debt decision does not match this retained filing",
                            field=mapping.normalized_field,
                        )
                    candidate = _accounting_candidate(
                        mapping,
                        report=report,
                        parser_report_artifact_hash=report_hash,
                        source=source,
                        issuer_id=issuer_id,
                    )
                    expected_value = _decision_expected_values(decision).get(
                        mapping.normalized_field
                    )
                    if (
                        expected_value is None
                        or candidate.value != expected_value
                        or (
                            mapping.normalized_field
                            == "long_term_interest_bearing_debt"
                            and (
                                decision.long_term_mapping is None
                                or decision.long_term_debt_value != Decimal(0)
                                or decision.long_term_debt_maturity_date is None
                                or decision.long_term_debt_maturity_fact_digest
                                not in decision.evidence_refs
                            )
                        )
                    ):
                        raise QuarterlyCapitalFactSetError(
                            "QUARTERLY_FACT_SET_DECISION_VALUE_MISMATCH",
                            "the rebuilt debt candidate differs from its approved instrument evidence",
                            field=mapping.normalized_field,
                        )
                    candidates_by_id[candidate.candidate_id] = candidate
                    continue
                raise QuarterlyCapitalFactSetError(
                    "QUARTERLY_FACT_SET_ACCOUNTING_OWNER_UNSUPPORTED",
                    "the approved accounting-rule owner has no quarterly candidate adapter",
                    field=mapping.normalized_field,
                )
            observation_scope = mapping.observation_scope
            if (
                mapping.status != "approved"
                or mapping.confidence != "high"
                or observation_scope is None
            ):
                raise QuarterlyCapitalFactSetError(
                    "QUARTERLY_FACT_SET_MAPPING_SCOPE_UNVERIFIED",
                    "candidate facts require a high-confidence, source-scoped mapping",
                    field=mapping.normalized_field,
                )
            if (
                isinstance(decision, QuarterlyCommonSharesMappingDecisionV1)
                and decision.security_id != security_id
            ):
                raise QuarterlyCapitalFactSetError(
                    "QUARTERLY_FACT_SET_SECURITY_MISMATCH",
                    "the common-share decision belongs to another security",
                    field=mapping.normalized_field,
                )
            try:
                candidates = parsed_facts_to_candidates(
                    report,
                    source=source,
                    issuer_id=issuer_id,
                    normalized_field=mapping.normalized_field,
                    mapping=mapping,
                    security_id=(
                        security_id
                        if mapping.security_scope == "security"
                        or isinstance(decision, QuarterlyCommonSharesMappingDecisionV1)
                        else None
                    ),
                )
            except SnapshotError as error:
                raise QuarterlyCapitalFactSetError(
                    f"QUARTERLY_FACT_SET_{error.code}",
                    str(error),
                    field=mapping.normalized_field,
                ) from error
            if not candidates:
                raise QuarterlyCapitalFactSetError(
                    "QUARTERLY_FACT_SET_MAPPING_OBSERVATION_MISSING",
                    "the approved mapping has no matching parser observation",
                    field=mapping.normalized_field,
                )
            expected_value = _decision_expected_values(decision).get(
                mapping.normalized_field
            )
            if expected_value is not None and all(
                candidate.value != expected_value for candidate in candidates
            ):
                raise QuarterlyCapitalFactSetError(
                    "QUARTERLY_FACT_SET_DECISION_VALUE_MISMATCH",
                    "the rebuilt source observation differs from the approved owner value",
                    field=mapping.normalized_field,
                )
            candidates_by_id.update(
                {candidate.candidate_id: candidate for candidate in candidates}
            )

    facts = tuple(sorted(candidates_by_id.values(), key=lambda item: item.candidate_id))
    present_fields = {fact.normalized_field for fact in facts}
    missing_evidence = tuple(sorted(set(required_fields) - present_fields))
    conflicts = _candidate_conflicts(facts)
    conflicted_fields = {item.partition(":")[0] for item in conflicts}
    return QuarterlyCapitalFactSetV1(
        issuer_id=issuer_id,
        security_id=security_id,
        currency=currency,
        valuation_timestamp=valuation_timestamp,
        accession_number=source.accession_number or "",
        source_id=source.source_id,
        source_sha256=source.content_hash,
        parser_input_sha256=source.parser_input_hash or source.content_hash,
        parser_report_artifact_id=report_artifact_id,
        parser_report_artifact_hash=report_hash,
        parser_fact_digest=report_fact_digest,
        parser_replay_digest=report.replay_digest(),
        decision_artifact_ids=tuple(sorted(decision_ids)),
        evidence_refs=tuple(sorted(evidence_refs)),
        facts=facts,
        present_roles=tuple(sorted(present_fields)),
        eligible_roles=tuple(sorted(present_fields - conflicted_fields)),
        missing_evidence=missing_evidence,
        conflicts=conflicts,
        unsupported_evidence=tuple(
            sorted(
                unsupported_fields
                | {
                    (
                        "non_operating_assets_point_value_unresolved"
                        if asset_perimeter is not None
                        else "complete_non_operating_asset_perimeter"
                    ),
                    "same_instant_all_holder_award_and_convertible_inventory",
                }
            )
        ),
        non_operating_asset_perimeter_status=(
            "bounded" if asset_perimeter is not None else "unresolved"
        ),
        non_operating_assets_carrying_amount_lower_bound=(
            asset_perimeter.non_operating_assets_carrying_amount_lower_bound
            if asset_perimeter is not None
            else None
        ),
        non_operating_assets_carrying_amount_upper_bound=(
            asset_perimeter.non_operating_assets_carrying_amount_upper_bound
            if asset_perimeter is not None
            else None
        ),
        asset_perimeter_decision_artifact_id=(
            asset_perimeter.artifact_id if asset_perimeter is not None else None
        ),
    )
