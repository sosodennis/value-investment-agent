"""Lossless public Fundamental report transport contracts."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    SerializeAsAny,
    model_validator,
)
from pydantic.experimental.missing_sentinel import MISSING

CanonicalDecimal = Annotated[
    str,
    Field(
        strict=True,
        pattern=r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$",
    ),
]
FundamentalQualityStatus = Literal[
    "verified", "provisional", "degraded", "unsupported", "abstain", "error"
]
CONDITIONAL_ENTERPRISE_REQUIRED_UNESTABLISHED_CLAIMS = (
    "market_policy_authority",
    "mapping_or_release_authentication",
    "model_suitability",
    "capital_claim_completeness",
    "complete_award_inventory",
    "quote_entitlement",
    "common_equity_value",
    "per_share_value",
    "validated_history_threshold",
)


def validate_conditional_enterprise_scope(report: Mapping[str, object]) -> None:
    scope = report.get("scope")
    capital = report.get("capital_scenario")
    abstention = report.get("capital_scenario_abstention")
    if report.get(
        "protocol"
    ) != "conditional-enterprise-research-report-v1" or scope not in (
        "conditional_enterprise_value_only",
        "conditional_enterprise_value_with_share_scenario",
    ):
        raise ValueError("conditional enterprise research report scope is invalid")
    if scope == "conditional_enterprise_value_with_share_scenario" and (
        not isinstance(capital, dict)
        or not isinstance(capital.get("basic_per_share"), str)
    ):
        raise ValueError("capital scenario scope requires a basic-share value")
    if abstention is None:
        return
    if (
        capital is not None
        or not isinstance(abstention, dict)
        or abstention.get("issue_code") != "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE"
        or not isinstance(abstention.get("assumptions"), dict)
    ):
        raise ValueError(
            "conditional enterprise report has an invalid capital abstention"
        )
    scenario_id = abstention["assumptions"].get("enterprise_scenario_id")
    results = report.get("results")
    if (
        not isinstance(scenario_id, str)
        or not isinstance(results, list)
        or not any(
            isinstance(row, dict)
            and isinstance(scenario := row.get("scenario"), dict)
            and scenario.get("scenario_id") == scenario_id
            and row.get("status") == "provisional_conditional_enterprise_value"
            and isinstance(row.get("enterprise_value"), str)
            for row in results
        )
    ):
        raise ValueError("unbound capital scenario abstention")


def is_conditional_enterprise_node_id(node_id: str) -> bool:
    if node_id in {
        "after_tax_debt",
        "base_revenue",
        "cost_of_equity",
        "discounted_terminal_value",
        "enterprise_value",
        "terminal_value",
        "wacc",
    }:
        return True
    prefix, separator, ordinal = node_id.rpartition("_")
    return (
        separator == "_"
        and prefix in {"discounted_fcff", "fcff", "included_fcff", "revenue"}
        and ordinal.isdigit()
        and int(ordinal) > 0
    )


def fundamental_json_digest(value: object) -> str:
    """Hash the canonical JSON bytes used by Fundamental Service reports."""

    canonical = json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class FundamentalIdentityV1(BaseModel):
    """Identity pinned by a service-owned snapshot or resolver result."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    issuer_id: str = Field(min_length=1)
    issuer_name: str = Field(min_length=1)
    domicile: str = Field(min_length=2, max_length=2)
    reporting_basis: Literal["us-gaap", "ifrs"]
    security_id: str = Field(min_length=1)
    share_class: str = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3)


class FundamentalDimensionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    member: str = Field(min_length=1)


class FundamentalXbrlContextV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    concept_qname: str = Field(min_length=1)
    period_type: Literal["instant", "duration"]
    start_date: date | None = None
    end_date: date | None = None
    instant: date | None = None
    unit_qname: str = Field(min_length=1)
    measure: str = Field(min_length=1)
    dimensions: tuple[FundamentalDimensionV1, ...] = ()
    entity_scope: str = Field(min_length=1)
    consolidation_scope: str = Field(min_length=1)
    context_id: str = Field(min_length=1)


class FundamentalSourceProvenanceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_url: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_role: Literal[
        "filing",
        "company_facts",
        "taxonomy",
        "acquisition",
        "macro",
        "market",
        "reference",
    ]
    captured_at: datetime
    available_at: datetime
    filed_at: datetime | None = None
    accession_number: str | None = None
    parser_version: str = Field(min_length=1)
    taxonomy_version: str | None = None
    terms_reference: str | None = None


class FundamentalMissingValueV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["missing", "not_applicable", "unsupported", "unresolved"]
    reason: str = Field(min_length=1)


class FundamentalCandidateRejectionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    candidate_id: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class FundamentalCanonicalFactV1(BaseModel):
    """Typed fact projection; no browser or Agent-side SEC fallback is implied."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["fundamental.v1"]
    fact_id: str = Field(min_length=1)
    issuer_id: str = Field(min_length=1)
    security_id: str | None = None
    concept: str = Field(min_length=1)
    normalized_field: str = Field(min_length=1)
    value: str | Annotated[bool, Field(strict=True)] | FundamentalMissingValueV1
    unit: str = Field(min_length=1)
    scale: int
    currency: str | None = None
    period_start: date | None = None
    period_end: date
    instant: date | None = None
    context: FundamentalXbrlContextV1
    security_scope: str | None = None
    as_of: datetime
    available_at: datetime
    filed_at: datetime | None = None
    captured_at: datetime
    accession_number: str | None = None
    filing_version: str | None = None
    is_amendment: bool = False
    amends_accession: str | None = None
    supersedes_accession: str | None = None
    amendment_scope: Literal["valuation_relevant", "unrelated", "unknown"] | None = None
    decimals: int | None = None
    taxonomy_version: str = Field(min_length=1)
    source: FundamentalSourceProvenanceV1
    quality: Literal[
        "verified", "provisional", "degraded", "unsupported", "abstain", "error"
    ]
    issue_codes: tuple[str, ...] = ()
    mapping_decision_id: str | None = None
    mapping_confidence: Literal["high", "medium", "low", "unresolved"] | None = None
    rejected_candidates: tuple[str, ...] = ()
    rejected_candidate_reasons: tuple[FundamentalCandidateRejectionV1, ...] = ()
    point_in_time_policy: str | None = None
    selection_reason: str | None = None
    accounting_evidence: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class FundamentalFactsReadResultV1(BaseModel):
    """Immutable fact selection returned for one valuation snapshot."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["fundamental.v1"]
    snapshot_id: str = Field(min_length=1)
    data_release_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity: FundamentalIdentityV1
    valuation_timestamp: datetime
    quality_status: Literal[
        "verified", "provisional", "degraded", "unsupported", "abstain", "error"
    ]
    issue_codes: tuple[str, ...] = ()
    facts: tuple[FundamentalCanonicalFactV1, ...] = Field(min_length=1)


class FundamentalForwardReferenceProvenanceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    claim_id: str
    source_url: str
    source_content_hash: str
    citation: str
    license_reference: str


class FundamentalManualProvenanceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    author: str
    modified_at: datetime
    reason: str
    automatic_preparation_digest: str
    forward_reference: FundamentalForwardReferenceProvenanceV1 | None = None


class FundamentalAssumptionEvidenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    path: str
    value: CanonicalDecimal
    method: Literal["derived", "approved_source", "approved_policy", "manual"]
    formula: str
    fact_ids: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    policy_version: str
    as_of: datetime
    editable: bool = True
    manual_provenance: FundamentalManualProvenanceV1 | None = None


class FundamentalHistoricalMetricV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    metric_id: str
    fiscal_year: int
    value: CanonicalDecimal
    unit: str
    formula: str
    fact_ids: tuple[str, ...]
    source_refs: tuple[str, ...] = ()
    period_end: str


class FundamentalHistoricalMetricsV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    profile_id: str
    profile_digest: str
    metrics: tuple[FundamentalHistoricalMetricV1, ...] = ()
    quality_status: FundamentalQualityStatus
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    working_capital_assessments: tuple[dict[str, JsonValue], ...] = Field(
        default_factory=tuple, exclude_if=lambda value: not value
    )
    working_capital_inputs: tuple[dict[str, JsonValue], ...] = Field(
        default_factory=tuple, exclude_if=lambda value: not value
    )


class FundamentalCompanyFactsCaptureV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: Literal["sec-companyfacts"]
    source_uri: str
    terms_reference: str
    source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    http_status: int = Field(ge=100, le=599)
    media_type: str
    byte_count: int = Field(ge=0)
    captured_at: datetime
    response_available_at: datetime


class FundamentalCompanyFactsFilingWitnessV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: str
    source_uri: str
    source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    filed_at: datetime
    available_at: datetime
    filing_date: date | None
    periods: tuple[tuple[date | None, date], ...] = ()


class FundamentalCompanyFactsObservationV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    observation_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_occurrence_index: int = Field(ge=0)
    role: str
    mapping_identity: str
    concept: str
    label: str | None = None
    value: CanonicalDecimal | None
    unit: str
    currency: str | None = None
    period_start: date | None = None
    period_end: date
    instant: date | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    frame: str | None = None
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: str
    filing_date: date
    filed_at: datetime | None
    available_at: datetime | None
    captured_at: datetime
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    filing_source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    cutoff_at: datetime
    context_status: Literal["not_provided_by_companyfacts"]
    dimensions_status: Literal["not_provided_by_companyfacts"]
    observation_status: Literal["candidate", "nil", "rejected"]
    issue_codes: tuple[str, ...] = ()


class FundamentalCompanyFactsRoleV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    role: str
    status: Literal["candidate", "partial", "missing", "conflict", "unsupported"]
    observation_ids: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()


class FundamentalCompanyFactsRoleEvidenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    protocol: Literal["fundamental.sec-companyfacts-role-evidence.v1"]
    identity: FundamentalIdentityV1
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    profile_id: str
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_id: str
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    valuation_timestamp: datetime
    role_map_version: str
    role_map_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    capture: FundamentalCompanyFactsCaptureV1 | None
    filing_witnesses: tuple[FundamentalCompanyFactsFilingWitnessV1, ...] = ()
    observations: tuple[FundamentalCompanyFactsObservationV1, ...] = ()
    roles: tuple[FundamentalCompanyFactsRoleV1, ...]
    status: Literal["partial", "refused"]
    eligibility: Literal["not_evaluated"]
    issue_codes: tuple[str, ...] = ()
    artifact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class FundamentalBridgeDimensionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    member: str = Field(min_length=1)


class FundamentalBridgeSourceWitnessV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_kind: Literal["filing", "market", "policy", "manual"]
    source_id: str = Field(min_length=1)
    source_uri: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    fact_id: str | None = None
    accession_number: str | None = None
    concept: str | None = None
    normalized_field: str | None = None
    mapping_decision_id: str | None = None
    mapping_confidence: Literal["high", "medium", "low", "unresolved"] | None = None
    selection_reason: str | None = None
    point_in_time_policy: str | None = None
    issuer_id: str = Field(min_length=1)
    security_id: str | None = None
    period_type: Literal["instant", "duration", "observation", "assumption"]
    period_start: date | None = None
    period_end: date | None = None
    instant: date | None = None
    unit: str = Field(min_length=1)
    currency: str | None = None
    scale: int | None = None
    dimensions: tuple[FundamentalBridgeDimensionV1, ...] = ()
    available_at: datetime
    captured_at: datetime
    filed_at: datetime | None = None
    parser_version: str | None = None
    taxonomy_version: str | None = None
    source_version: str | None = None
    terms_reference: str | None = None
    value: CanonicalDecimal | None = None
    candidate_status: Literal["selected", "rejected", "conflicting"] = "selected"
    rejection_reason: str | None = None

    @model_validator(mode="after")
    def source_timestamps_and_decisions(self) -> FundamentalBridgeSourceWitnessV1:
        for name, value in (
            ("available_at", self.available_at),
            ("captured_at", self.captured_at),
            ("filed_at", self.filed_at),
        ):
            if value is not None and (
                value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{name} must include a timezone")
        if self.candidate_status == "rejected" and not self.rejection_reason:
            raise ValueError("rejected bridge evidence requires a reason")
        return self


class FundamentalBridgeAssumptionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    assumption_path: str = Field(min_length=1)
    method: Literal["derived", "approved_source", "approved_policy", "manual"]
    transform_id: str = Field(min_length=1)
    expression: str = Field(min_length=1)
    fact_ids: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    policy_version: str = Field(min_length=1)
    as_of: datetime
    manual_author: str | None = None
    manual_reason: str | None = None
    manual_modified_at: datetime | None = None


class FundamentalCapitalBridgeRoleV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    role: str = Field(min_length=1)
    calculation_path: str | None = None
    movement: Literal["add", "subtract", "denominator", "memo"]
    status: Literal[
        "present", "not_applicable", "missing", "conflict", "unsupported", "refused"
    ]
    value: CanonicalDecimal | None = None
    unit: str | None = None
    currency: str | None = None
    fact_candidates: tuple[FundamentalBridgeSourceWitnessV1, ...] = ()
    assumption: FundamentalBridgeAssumptionV1 | None = None
    issue_codes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def role_has_evidence(self) -> FundamentalCapitalBridgeRoleV1:
        if self.status == "present" and self.value is None and self.movement != "memo":
            raise ValueError("present numeric bridge roles require a value")
        if self.status != "present" and self.value is not None:
            raise ValueError("unavailable bridge roles cannot carry a value")
        if (
            self.status == "present"
            and not self.fact_candidates
            and self.assumption is None
        ):
            raise ValueError("present bridge roles require provenance")
        if self.status == "not_applicable" and self.assumption is None:
            raise ValueError(
                "not-applicable bridge roles require explicit policy provenance"
            )
        return self


def _bridge_status_for_roles(
    roles: tuple[FundamentalCapitalBridgeRoleV1, ...], selected: tuple[str, ...]
) -> Literal["complete", "partial", "missing", "conflict", "unsupported", "refused"]:
    states = {row.status for row in roles if row.role in selected}
    if not states:
        return "complete"
    if "conflict" in states:
        return "conflict"
    if "unsupported" in states:
        return "unsupported"
    if "refused" in states:
        return "refused"
    if states == {"missing"}:
        return "missing"
    if states <= {"present", "not_applicable"}:
        return "complete"
    return "partial"


class FundamentalBridgeEligibilityReportV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["fundamental.v1"]
    status: FundamentalQualityStatus
    selected_model: str | None = None
    candidates: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    forbidden_conditions: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()
    rationale: str = Field(min_length=1)


ISSUER_WIDE_SHARE_CLAIMS_ROLE = "issuer_wide_share_claims_inventory"
ISSUER_WIDE_SHARE_CLAIMS_MISSING = "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING"


class FundamentalCapitalBridgeEvidenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["equity-bridge.v1"]
    status: Literal[
        "complete", "partial", "missing", "conflict", "unsupported", "refused"
    ]
    valuation_eligibility: Literal["eligible", "not_evaluated", "not_eligible"]
    calculation_readiness: Literal[
        "verified", "provisional", "refused", "not_evaluated"
    ]
    calculation_limitations: tuple[str, ...]
    eligibility_report: FundamentalBridgeEligibilityReportV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    eligibility_policy_id: str | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    model_spec_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )
    issuer_id: str = Field(min_length=1)
    security_id: str = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3)
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    preparation_profile_id: str = Field(min_length=1)
    preparation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_id: str = Field(min_length=1)
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    valuation_timestamp: datetime
    required_roles: tuple[str, ...] = Field(min_length=1)
    supporting_roles: tuple[str, ...]
    roles: tuple[FundamentalCapitalBridgeRoleV1, ...]
    supporting_status: Literal[
        "complete", "partial", "missing", "conflict", "unsupported", "refused"
    ]
    supporting_issue_codes: tuple[str, ...]
    supporting_missing_evidence: tuple[str, ...]
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    evidence_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    input_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="before")
    @classmethod
    def migrate_legacy_calculation_readiness(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        has_readiness = "calculation_readiness" in value
        has_limitations = "calculation_limitations" in value
        if has_readiness or has_limitations:
            return value

        # Older persisted equity-bridge.v1 artifacts predate these two fields.
        # Their readiness cannot be established from the nested bridge alone.
        migrated = dict(value)
        eligibility = migrated.get("valuation_eligibility")
        readiness = "not_evaluated" if eligibility == "not_evaluated" else "refused"
        migrated["calculation_readiness"] = readiness
        migrated["calculation_limitations"] = (
            ("CALCULATION_READINESS_UNAVAILABLE",) if readiness == "refused" else ()
        )
        return migrated

    @property
    def only_missing_issuer_wide_share_claims(self) -> bool:
        return (
            self.supporting_missing_evidence == (ISSUER_WIDE_SHARE_CLAIMS_ROLE,)
            and ISSUER_WIDE_SHARE_CLAIMS_MISSING in self.supporting_issue_codes
            and set(self.supporting_issue_codes)
            <= {"AWARD_ROLE_NOT_APPLICABLE", ISSUER_WIDE_SHARE_CLAIMS_MISSING}
            and all(
                row.status in {"present", "not_applicable"}
                for row in self.roles
                if row.role in self.supporting_roles
                and row.role != ISSUER_WIDE_SHARE_CLAIMS_ROLE
            )
            and ISSUER_WIDE_SHARE_CLAIMS_ROLE in self.supporting_roles
            and any(
                row.role == ISSUER_WIDE_SHARE_CLAIMS_ROLE and row.status == "missing"
                for row in self.roles
            )
        )

    @model_validator(mode="after")
    def identity_and_role_set(self) -> FundamentalCapitalBridgeEvidenceV1:
        if (
            self.valuation_timestamp.tzinfo is None
            or self.valuation_timestamp.utcoffset() is None
        ):
            raise ValueError("valuation_timestamp must include a timezone")
        role_ids = tuple(row.role for row in self.roles)
        required = set(self.required_roles)
        supporting = set(self.supporting_roles)
        if (
            len(set(role_ids)) != len(role_ids)
            or len(required) != len(self.required_roles)
            or len(supporting) != len(self.supporting_roles)
            or required & supporting
            or required | supporting != set(role_ids)
        ):
            raise ValueError(
                "bridge role rows must partition required and supporting roles"
            )
        if self.status != _bridge_status_for_roles(self.roles, self.required_roles):
            raise ValueError("bridge status must reflect required role evidence")
        if self.supporting_status != _bridge_status_for_roles(
            self.roles, self.supporting_roles
        ):
            raise ValueError("supporting status must reflect supporting role evidence")
        if self.valuation_eligibility == "not_evaluated":
            if any(
                (
                    self.eligibility_report,
                    self.eligibility_policy_id,
                    self.model_spec_digest,
                )
            ):
                raise ValueError("unevaluated eligibility cannot carry an assessment")
            if (
                self.calculation_readiness != "not_evaluated"
                or self.calculation_limitations
            ):
                raise ValueError(
                    "unevaluated bridge cannot carry calculation readiness"
                )
        else:
            report = self.eligibility_report
            if (
                report is None
                or not self.eligibility_policy_id
                or not self.model_spec_digest
            ):
                raise ValueError(
                    "evaluated eligibility requires model and policy evidence"
                )
            if (self.valuation_eligibility == "eligible") != (
                report.status == "verified" and report.selected_model == self.model_id
            ):
                raise ValueError("eligibility must match its formal assessment")
            if self.calculation_readiness == "verified":
                if (
                    self.valuation_eligibility != "eligible"
                    or self.calculation_limitations
                    or self.status != "complete"
                    or self.supporting_status != "complete"
                ):
                    raise ValueError(
                        "verified calculation readiness requires complete eligible evidence"
                    )
            elif self.calculation_readiness == "provisional":
                allowed_limitations = {
                    "HISTORY_THRESHOLD_UNVALIDATED",
                    "HISTORY_WINDOW_PARTIALLY_UNAVAILABLE",
                    ISSUER_WIDE_SHARE_CLAIMS_MISSING,
                }
                missing_share_claims = self.only_missing_issuer_wide_share_claims
                if (
                    self.valuation_eligibility != "not_eligible"
                    or report.status != "abstain"
                    or report.selected_model is not None
                    or report.missing_fields
                    or report.forbidden_conditions
                    or report.issue_codes != ("INSUFFICIENT_QUALITY",)
                    or self.status != "complete"
                    or (
                        self.supporting_status != "complete"
                        and not missing_share_claims
                    )
                    or (
                        ISSUER_WIDE_SHARE_CLAIMS_MISSING in self.calculation_limitations
                    )
                    != missing_share_claims
                    or not self.calculation_limitations
                    or not set(self.calculation_limitations) <= allowed_limitations
                    or "HISTORY_THRESHOLD_UNVALIDATED"
                    not in self.calculation_limitations
                ):
                    raise ValueError(
                        "provisional calculation readiness requires source roles to match the declared limitations"
                    )
            elif self.calculation_readiness == "refused":
                if not self.calculation_limitations:
                    raise ValueError(
                        "refused calculation readiness requires an explicit reason"
                    )
            else:
                raise ValueError(
                    "evaluated bridge requires a calculation-readiness decision"
                )
        return self


class FundamentalValuationPreparationResultV1(BaseModel):
    """Narrow projection of the service-owned automatic preparation result.

    Agent Core validates the boundary metadata and carries the opaque service
    input forward. It does not model formulas, mappings, or policy semantics.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["fundamental.v1"]
    status: Literal["prepared", "requires_input", "abstained", "unsupported"]
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    quality_status: Literal[
        "verified", "provisional", "degraded", "unsupported", "abstain", "error"
    ]
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    historical_metrics: FundamentalHistoricalMetricsV1
    assumptions_evidence: tuple[FundamentalAssumptionEvidenceV1, ...] = ()
    capital_bridge_evidence: FundamentalCapitalBridgeEvidenceV1 | None = None
    input: dict[str, JsonValue] | None = None
    preparation_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    equity_dilution: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_capital: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    share_claims_scenario_policy: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_quote: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_operating: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    base_preparation_digest: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{64}$",
        exclude_if=lambda value: value is None,
    )
    companyfacts_role_evidence: FundamentalCompanyFactsRoleEvidenceV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def publication_requires_share_claims(self) -> bool:
        bridge = self.capital_bridge_evidence
        return (
            self.status == "prepared"
            and bridge is not None
            and bridge.calculation_readiness == "provisional"
            and bridge.only_missing_issuer_wide_share_claims
        )

    @model_validator(mode="after")
    def status_matches_input(
        self,
    ) -> FundamentalValuationPreparationResultV1:
        if (self.status == "prepared") != (self.input is not None):
            raise ValueError("prepared status must match the presence of input")
        if (self.companyfacts_role_evidence is None) != (
            self.base_preparation_digest is None
        ):
            raise ValueError(
                "CompanyFacts evidence must retain the base preparation digest"
            )
        if self.companyfacts_role_evidence is not None and self.status == "prepared":
            raise ValueError("candidate diagnostics require a blocked preparation")

        bridge = self.capital_bridge_evidence
        if bridge is not None and self.input is not None:
            input_digest = self.input.get("input_digest")
            assumptions = self.input.get("assumptions")
            trace = assumptions.get("trace") if isinstance(assumptions, dict) else None
            source_refs = trace.get("source_refs") if isinstance(trace, dict) else None
            if (
                input_digest != bridge.input_digest
                or not isinstance(source_refs, list | tuple)
                or f"equity-bridge.v1:{bridge.evidence_digest}" not in source_refs
            ):
                raise ValueError(
                    "capital bridge evidence is not bound to the prepared input"
                )
        if (
            bridge is not None
            and self.input is None
            and bridge.input_digest is not None
        ):
            raise ValueError(
                "blocked preparation cannot bind bridge evidence to an input"
            )
        return self


class FundamentalValuationEvidenceReadResultV1(BaseModel):
    """Release-bound evidence projection used after automatic preparation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["fundamental.v1"]
    snapshot_id: str = Field(min_length=1)
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity: FundamentalIdentityV1
    valuation_timestamp: datetime
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    quality_status: Literal[
        "verified", "provisional", "degraded", "unsupported", "abstain", "error"
    ]
    issue_codes: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    rejected_fact_ids: tuple[str, ...] = ()
    mapping_version: str | None = Field(default=None, min_length=1)
    facts: tuple[FundamentalCanonicalFactV1, ...] = ()


class FundamentalTraceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    source_refs: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    source_uris: tuple[str, ...] = ()
    source_versions: tuple[str, ...] = ()
    terms_references: tuple[str, ...] = ()
    as_of: datetime | None = None
    available_at: datetime | None = None
    captured_at: datetime | None = None
    expression: str | None = None
    inputs: tuple[str, ...] = ()
    description: str | None = None


class FundamentalCalculationNodeV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    node_id: str
    formula: str
    inputs: tuple[str, ...] = ()
    value: CanonicalDecimal | None = None
    unit: str
    trace: FundamentalTraceV1


class FundamentalServiceEvidenceReferenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    artifact_id: str
    artifact_type: Literal["calculation_evidence", "uncertainty_evidence"]
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: Literal["application/json"] = "application/json"


class FundamentalFiscalPeriodV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    fiscal_year: int


class FundamentalFiscalPeriodSelectorV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    version: Literal["fundamental.fiscal-period-selector.v1"] = (
        "fundamental.fiscal-period-selector.v1"
    )
    mode: Literal["latest_complete", "explicit_periods"]
    count: int | None = None
    periods: tuple[FundamentalFiscalPeriodV1, ...] = ()


class FundamentalResolvedFiscalPeriodV1(FundamentalFiscalPeriodV1):
    period_start: date
    period_end: date
    available_at: datetime


class FundamentalCalculationTraceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    valuation_timestamp: datetime
    fiscal_period_selector: FundamentalFiscalPeriodSelectorV1
    resolved_fiscal_periods: tuple[FundamentalResolvedFiscalPeriodV1, ...] = ()
    source_selection_policy: str
    source_selection_policy_version: str
    snapshot_id: str
    snapshot_manifest_digest: str
    data_release_manifest_digest: str | None = None
    fact_ids: tuple[str, ...]
    source_content_hashes: tuple[str, ...]
    policy_id: str
    policy_version: str
    policy_digest: str
    model_id: str
    model_version: str
    assumptions_digest: str
    calculation_version: str


class FundamentalPolicyResolutionV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    contract_version: Literal["fundamental.v1"]
    policy_id: str
    policy_version: str
    policy_digest: str
    selection_mode: Literal["pinned", "exploratory_active"]
    resolved_fields: dict[str, JsonValue]
    precedence: dict[str, Literal["caller", "policy"]]
    input_digest: str


class FundamentalForecastPeriodV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ordinal: int = Field(ge=1)
    period_start: date
    period_end: date
    included_start: date
    cash_flow_date: date
    full_period_days: int = Field(ge=365, le=366)
    included_days: int = Field(ge=1, le=366)
    discount_days: int = Field(ge=1)


class FundamentalForecastTimelineV1(BaseModel):
    """Lossless display metadata supplied and validated by Fundamental Service."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_version: Literal["fcff-uniform-accrual-period-end-act365f-v1"]
    calendar_basis: Literal["source-fixed-month-day", "source-month-end"]
    label_basis: Literal["period-end-year"]
    valuation_date: date
    source_period_start: date
    source_period_end: date
    source_revenue_fact_id: str = Field(min_length=1)
    calendar_fact_ids: tuple[str, ...] = Field(min_length=3, max_length=3)
    periods: tuple[FundamentalForecastPeriodV1, ...] = Field(
        min_length=1, max_length=10
    )


class FundamentalForecastAssumptionsProjectionV1(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)
    __pydantic_extra__: dict[str, JsonValue] = Field(init=False)

    timeline: FundamentalForecastTimelineV1 | None | MISSING = MISSING


class FundamentalCalculationAssumptionsV1(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)
    __pydantic_extra__: dict[str, JsonValue] = Field(init=False)

    forecast: SerializeAsAny[
        FundamentalForecastAssumptionsProjectionV1 | None | MISSING
    ] = MISSING


class FundamentalCalculationResultV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    contract_version: Literal["fundamental.v1"]
    calculation_version: str
    calculation_status: Literal[
        "completed", "abstained", "rejected", "unavailable", "error"
    ]
    quality_status: FundamentalQualityStatus
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    result_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    intrinsic_value: CanonicalDecimal | None = None
    per_share_value: CanonicalDecimal | None = None
    nodes: tuple[FundamentalCalculationNodeV1, ...] = ()
    assumptions: FundamentalCalculationAssumptionsV1
    policy_id: str | None = None
    model_version: str
    policy_version: str | None = None
    policy_resolution: FundamentalPolicyResolutionV1 | None = None
    trace: FundamentalCalculationTraceV1 | None = None
    artifact_references: tuple[FundamentalServiceEvidenceReferenceV1, ...] = ()
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    snapshot_id: str
    valuation_timestamp: datetime
    evaluated_at: datetime
    correlation_id: str


class FundamentalConvergenceDiagnosticsV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    minimum_valid_samples: int | None = None
    invalid_ratio: CanonicalDecimal | None = None
    converged: bool | None = None


class FundamentalConditionalQuantileBasisV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conditioning: Literal["retained_base_joint_hypotheses"]
    joint_scenarios_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    conditioning_assumptions_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    policy_version: Literal["conditional-fcff-monte-carlo-policy-v1"]
    sampled_paths: tuple[
        Literal["assumptions.forecast.revenue_growth[0]"],
        Literal["assumptions.forecast.operating_margin[0]"],
        Literal["assumptions.terminal_growth"],
    ]
    hypothesis_probabilities: Literal["not_assigned"]


class FundamentalUncertaintyResultV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    status: FundamentalQualityStatus
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    result_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    base: FundamentalCalculationResultV1
    scenario_results: tuple[FundamentalCalculationResultV1, ...] = ()
    sensitivity: dict[str, tuple[CanonicalDecimal, ...]] = Field(default_factory=dict)
    requested_samples: int = 0
    valid_samples: int = 0
    invalid_samples: int = 0
    invalid_reasons: dict[str, int] = Field(default_factory=dict)
    invalid_draw_policy: str | None = None
    seed: (
        Annotated[str, Field(strict=True, pattern=r"^(?:0|-?[1-9][0-9]*)$")] | None
    ) = None
    sampler_version: str | None = None
    quantiles: dict[str, CanonicalDecimal] = Field(default_factory=dict)
    quantile_basis: FundamentalConditionalQuantileBasisV1 | None = None
    quantile_contract: dict[str, str] = Field(default_factory=dict)
    convergence_diagnostics: FundamentalConvergenceDiagnosticsV1 = Field(
        default_factory=FundamentalConvergenceDiagnosticsV1
    )
    dominant_drivers: tuple[str, ...] = ()
    artifact_references: tuple[FundamentalServiceEvidenceReferenceV1, ...] = ()


FundamentalServiceResultV1 = (
    FundamentalCalculationResultV1 | FundamentalUncertaintyResultV1
)


class FundamentalBoundFactsV1(FundamentalFactsReadResultV1):
    fact_ids: tuple[str, ...]


class FundamentalFactsQualityV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    facts_status: FundamentalQualityStatus
    issue_codes: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    rejected_fact_ids: tuple[str, ...] = ()


class FundamentalReportHashesV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    input_digest: str | None = None
    result_hash: str | None = None
    snapshot_manifest_digest: str
    data_release_manifest_digest: str | None = None
    source_content_hashes: tuple[str, ...] = ()


class FundamentalValuationEvidenceV1(FundamentalValuationEvidenceReadResultV1):
    projection_type: Literal["valuation_evidence"]
    snapshot_timestamp: datetime
    fact_ids: tuple[str, ...]
    provenance: dict[str, JsonValue]
    quality: FundamentalFactsQualityV1
    hashes: FundamentalReportHashesV1


class FundamentalValuationQualityV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    input: dict[str, JsonValue]
    validation_status: FundamentalQualityStatus
    facts_status: FundamentalQualityStatus
    calculation_status: FundamentalQualityStatus
    issue_codes: tuple[str, ...] = ()


class FundamentalValuationReportV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    projection_type: Literal["valuation"]
    contract_version: Literal["fundamental.v1"]
    calculation_version: str
    calculation_status: Literal[
        "completed", "abstained", "rejected", "unavailable", "error"
    ]
    quality_status: FundamentalQualityStatus
    input_digest: str
    result_hash: str
    service_result: FundamentalServiceResultV1
    correlation_id: str
    facts: FundamentalBoundFactsV1 | FundamentalValuationEvidenceV1
    snapshot_id: str
    snapshot_manifest_digest: str
    fact_ids: tuple[str, ...]
    valuation_trace: FundamentalCalculationTraceV1
    provenance: dict[str, JsonValue]
    quality: FundamentalValuationQualityV1
    hashes: FundamentalReportHashesV1
    valuation_input: dict[str, JsonValue]
    automatic_preparation: FundamentalValuationPreparationResultV1 | None = None


class FundamentalFactsOnlyReportV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    projection_type: Literal["facts_only"]
    contract_version: Literal["fundamental.v1"]
    valuation_status: Literal["not_requested"]
    snapshot_id: str
    snapshot_timestamp: datetime
    snapshot_manifest_digest: str
    fact_ids: tuple[str, ...]
    facts: FundamentalBoundFactsV1
    snapshot_selector: dict[str, JsonValue]
    provenance: dict[str, JsonValue]
    quality: FundamentalFactsQualityV1
    hashes: FundamentalReportHashesV1
    issue_codes: tuple[str, ...] = ()


class FundamentalPreparationOutcomeV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    projection_type: Literal["preparation_outcome"]
    contract_version: Literal["fundamental.v1"]
    valuation_status: Literal["requires_input", "abstained", "unsupported"]
    quality_status: FundamentalQualityStatus
    automatic_preparation: FundamentalValuationPreparationResultV1
    identity: FundamentalIdentityV1
    snapshot_selector: dict[str, JsonValue]
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    reason: str | None = None

    @model_validator(mode="after")
    def status_matches_preparation(self) -> FundamentalPreparationOutcomeV1:
        preparation = self.automatic_preparation
        if self.valuation_status == preparation.status:
            return self
        if (
            self.valuation_status == "abstained"
            and self.quality_status == "abstain"
            and preparation.publication_requires_share_claims
            and ISSUER_WIDE_SHARE_CLAIMS_MISSING in self.issue_codes
            and ISSUER_WIDE_SHARE_CLAIMS_ROLE in self.missing_evidence
        ):
            return self
        raise ValueError(
            "outcome status must match the preparation or its publication restriction"
        )


class FundamentalServiceFailureV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    code: str
    message: str
    retryable: bool


class FundamentalDegradedReportV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    projection_type: Literal["degraded"]
    contract_version: Literal["fundamental.v1"]
    valuation_status: Literal["service_unavailable"]
    quality_status: Literal["degraded"]
    issue_codes: tuple[str, ...]
    service_failure: FundamentalServiceFailureV1


class FundamentalConditionalEnterpriseValueReportV1(BaseModel):
    """A conditional enterprise research artifact with optional share scenarios."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    projection_type: Literal["conditional_enterprise_value"]
    contract_version: Literal["fundamental.v1"]
    service_result: dict[str, JsonValue]
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity: FundamentalIdentityV1
    valuation_timestamp: datetime
    identity_binding_snapshot_id: str = Field(min_length=1)
    identity_binding_snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_id: str = Field(min_length=1)
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_release_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    mapping_version: str = Field(min_length=1)
    source_facts: tuple[FundamentalCanonicalFactV1, ...] = ()
    quality_status: Literal["provisional", "abstain"]
    issue_codes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def report_scope_is_preserved(
        self,
    ) -> FundamentalConditionalEnterpriseValueReportV1:
        report = self.service_result.get("report")
        if not isinstance(report, dict):
            raise ValueError("conditional EV artifact requires a report object")
        validate_conditional_enterprise_scope(report)
        if fundamental_json_digest(report) != self.output_digest:
            raise ValueError("conditional EV artifact digest does not bind report")
        unestablished_claims = report.get("unestablished_claims")
        if (
            not isinstance(unestablished_claims, list | tuple)
            or not all(isinstance(claim, str) for claim in unestablished_claims)
            or len(unestablished_claims) != len(set(unestablished_claims))
            or not set(CONDITIONAL_ENTERPRISE_REQUIRED_UNESTABLISHED_CLAIMS).issubset(
                unestablished_claims
            )
        ):
            raise ValueError(
                "conditional EV artifact must preserve all unestablished claims"
            )
        if self.service_result.get("output_digest") != self.output_digest:
            raise ValueError("conditional EV artifact service digest does not match")
        if report.get("identity") != self.identity.model_dump(mode="json"):
            raise ValueError("conditional EV artifact identity differs from report")
        if (
            report.get("identity_binding_snapshot_id")
            != self.identity_binding_snapshot_id
            or report.get("identity_binding_snapshot_manifest_digest")
            != self.identity_binding_snapshot_manifest_digest
        ):
            raise ValueError("conditional EV identity binding differs from report")
        report_timestamp = report.get("valuation_timestamp")
        if not isinstance(report_timestamp, str):
            raise ValueError("conditional EV report omitted its valuation timestamp")
        try:
            parsed_timestamp = datetime.fromisoformat(
                report_timestamp.replace("Z", "+00:00")
            )
        except ValueError as error:
            raise ValueError("conditional EV report timestamp is invalid") from error
        if (
            parsed_timestamp.tzinfo is None
            or parsed_timestamp.utcoffset() is None
            or parsed_timestamp != self.valuation_timestamp
        ):
            raise ValueError("conditional EV artifact cutoff differs from report")
        operating = report.get("operating_forecast")
        if not isinstance(operating, dict):
            raise ValueError("conditional EV report omitted operating forecast")
        bindings = (
            (self.snapshot_id, operating.get("snapshot_id")),
            (
                self.data_release_manifest_digest,
                operating.get("data_release_manifest_digest"),
            ),
            (self.model_id, operating.get("model_id")),
            (self.model_version, operating.get("model_version")),
            (self.policy_id, operating.get("policy_id")),
            (self.policy_version, operating.get("policy_version")),
            (self.mapping_version, operating.get("mapping_version")),
            (self.snapshot_manifest_digest, report.get("snapshot_manifest_digest")),
        )
        if any(actual != expected for actual, expected in bindings):
            raise ValueError("conditional EV artifact bindings differ from report")
        source_facts = report.get("source_facts")
        if not isinstance(source_facts, list | tuple):
            raise ValueError("conditional EV report source facts must be a sequence")
        if fundamental_json_digest(source_facts) != fundamental_json_digest(
            [fact.model_dump(mode="json") for fact in self.source_facts]
        ):
            raise ValueError("conditional EV artifact source facts differ from report")
        fact_ids = tuple(fact.fact_id for fact in self.source_facts)
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError("conditional EV artifact source facts must be unique")
        if any(
            fact.issuer_id != self.identity.issuer_id
            or fact.security_id not in (None, self.identity.security_id)
            or fact.available_at > self.valuation_timestamp
            for fact in self.source_facts
        ):
            raise ValueError("conditional EV source facts exceed identity or cutoff")
        selected_fact_ids = operating.get("selected_fact_ids")
        if not isinstance(selected_fact_ids, list | tuple) or not set(
            selected_fact_ids
        ).issubset(fact_ids):
            raise ValueError("conditional EV forecast facts are not retained")
        results = report.get("results", ())
        if not isinstance(results, list | tuple) or not results:
            raise ValueError("conditional EV artifact results must be non-empty")
        scenario_ids: set[str] = set()
        for scenario in results:
            if not isinstance(scenario, dict):
                raise ValueError("conditional EV scenario must be an object")
            scenario_input = scenario.get("scenario")
            if not isinstance(scenario_input, dict) or not isinstance(
                scenario_input.get("scenario_id"), str
            ):
                raise ValueError("conditional EV scenario identity is required")
            scenario_id = scenario_input["scenario_id"]
            if scenario_id in scenario_ids:
                raise ValueError("conditional EV scenario identities must be unique")
            scenario_ids.add(scenario_id)
            nodes = scenario.get("nodes", ())
            if not isinstance(nodes, list | tuple):
                raise ValueError("conditional EV scenario nodes must be a sequence")
            node_ids: set[str] = set()
            for node in nodes:
                if not isinstance(node, dict) or not isinstance(
                    node.get("node_id"), str
                ):
                    raise ValueError("conditional EV calculation node is invalid")
                node_id = node["node_id"]
                if node_id in node_ids or not is_conditional_enterprise_node_id(
                    node_id
                ):
                    raise ValueError(
                        "conditional EV artifact contains an unsupported node"
                    )
                node_ids.add(node_id)
            enterprise_value = scenario.get("enterprise_value")
            enterprise_nodes = [
                node for node in nodes if node.get("node_id") == "enterprise_value"
            ]
            if scenario.get("status") == "provisional_conditional_enterprise_value":
                if (
                    not isinstance(enterprise_value, str)
                    or len(enterprise_nodes) != 1
                    or enterprise_nodes[0].get("value") != enterprise_value
                    or not selected_fact_ids
                ):
                    raise ValueError("conditional EV value is not bound to its node")
            elif scenario.get("status") == "abstained":
                if enterprise_value is not None or nodes:
                    raise ValueError("abstained conditional EV cannot carry values")
            else:
                raise ValueError("conditional EV scenario status is unsupported")
        return self


FundamentalServiceArtifactV1 = Annotated[
    FundamentalValuationReportV1
    | FundamentalFactsOnlyReportV1
    | FundamentalPreparationOutcomeV1
    | FundamentalDegradedReportV1
    | FundamentalConditionalEnterpriseValueReportV1,
    Field(discriminator="projection_type"),
]
