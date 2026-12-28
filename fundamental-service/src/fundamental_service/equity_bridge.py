"""Typed, source-bound capital evidence used by the EV-to-equity report."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import Field, model_validator

from .contracts import EligibilityReportV1, QualityStatus, StrictModel
from .serialization import sha256_digest


BridgeEvidenceStatus = Literal[
    "present", "not_applicable", "missing", "conflict", "unsupported", "refused"
]
BridgeStatus = Literal[
    "complete", "partial", "missing", "conflict", "unsupported", "refused"
]
CalculationReadiness = Literal["not_evaluated", "verified", "provisional", "refused"]

PROVISIONAL_CALCULATION_LIMITATIONS = frozenset(
    {
        "HISTORY_THRESHOLD_UNVALIDATED",
        "HISTORY_WINDOW_PARTIALLY_UNAVAILABLE",
        "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
    }
)
BridgeMovement = Literal["add", "subtract", "denominator", "memo"]
FCFF_EQUITY_BRIDGE_REQUIRED_ROLES = (
    "cash_and_equivalents",
    "non_operating_assets",
    "current_interest_bearing_debt",
    "long_term_interest_bearing_debt",
    "current_operating_lease_liabilities",
    "long_term_operating_lease_liabilities",
    "current_finance_lease_liabilities",
    "long_term_finance_lease_liabilities",
    "preferred_claims",
    "noncontrolling_interests",
    "common_shares_outstanding",
)
ISSUER_WIDE_SHARE_CLAIMS_ROLE = "issuer_wide_share_claims_inventory"


class BridgeDimensionV1(StrictModel):
    name: str = Field(min_length=1)
    member: str = Field(min_length=1)


class BridgeSourceWitnessV1(StrictModel):
    """Compact source identity for one role fact or approved market input."""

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
    dimensions: tuple[BridgeDimensionV1, ...] = ()
    available_at: datetime
    captured_at: datetime
    filed_at: datetime | None = None
    parser_version: str | None = None
    taxonomy_version: str | None = None
    source_version: str | None = None
    terms_reference: str | None = None
    value: Decimal | None = None
    candidate_status: Literal["selected", "rejected", "conflicting"] = "selected"
    rejection_reason: str | None = None

    @model_validator(mode="after")
    def timestamps_have_timezone(self) -> BridgeSourceWitnessV1:
        for field_name in ("available_at", "captured_at", "filed_at"):
            value = getattr(self, field_name)
            if value is not None and (
                value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{field_name} must include a timezone")
        if self.candidate_status == "rejected" and not self.rejection_reason:
            raise ValueError("rejected source candidates require a reason")
        return self


class BridgeAssumptionV1(StrictModel):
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

    @model_validator(mode="after")
    def validate_manual_identity(self) -> BridgeAssumptionV1:
        if self.as_of.tzinfo is None or self.as_of.utcoffset() is None:
            raise ValueError("assumption as_of must include a timezone")
        if self.method == "manual":
            if (
                not self.manual_author
                or not self.manual_reason
                or self.manual_modified_at is None
            ):
                raise ValueError(
                    "manual bridge assumptions require author, reason, and timestamp"
                )
            if (
                self.manual_modified_at.tzinfo is None
                or self.manual_modified_at.utcoffset() is None
            ):
                raise ValueError("manual_modified_at must include a timezone")
        elif any(
            value is not None
            for value in (
                self.manual_author,
                self.manual_reason,
                self.manual_modified_at,
            )
        ):
            raise ValueError(
                "automatic bridge assumptions cannot claim manual provenance"
            )
        return self


class CapitalBridgeRoleV1(StrictModel):
    role: str = Field(min_length=1)
    calculation_path: str | None = None
    movement: BridgeMovement
    status: BridgeEvidenceStatus
    value: Decimal | None = None
    unit: str | None = None
    currency: str | None = None
    fact_candidates: tuple[BridgeSourceWitnessV1, ...] = ()
    assumption: BridgeAssumptionV1 | None = None
    issue_codes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def status_matches_value(self) -> CapitalBridgeRoleV1:
        if self.status == "present" and self.value is None and self.movement != "memo":
            raise ValueError("present capital roles require a service value")
        if self.status != "present" and self.value is not None:
            raise ValueError("unavailable capital roles cannot carry a numeric value")
        if (
            self.status == "present"
            and not self.fact_candidates
            and self.assumption is None
        ):
            raise ValueError(
                "present capital roles require source or assumption provenance"
            )
        if self.status == "not_applicable" and self.assumption is None:
            raise ValueError("not-applicable capital roles require an explicit policy")
        return self


def bridge_status_for_roles(
    selected_roles: tuple[str, ...], roles: tuple[CapitalBridgeRoleV1, ...]
) -> BridgeStatus:
    states = {row.status for row in roles if row.role in selected_roles}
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


class CapitalBridgeEvidenceV1(StrictModel):
    contract_version: Literal["equity-bridge.v1"] = "equity-bridge.v1"
    status: BridgeStatus
    valuation_eligibility: Literal["eligible", "not_evaluated", "not_eligible"] = (
        "not_evaluated"
    )
    calculation_readiness: CalculationReadiness = "not_evaluated"
    calculation_limitations: tuple[str, ...] = ()
    eligibility_report: EligibilityReportV1 | None = Field(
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
    currency: str = Field(pattern=r"^[A-Z]{3}$")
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
    roles: tuple[CapitalBridgeRoleV1, ...]
    supporting_status: BridgeStatus
    supporting_issue_codes: tuple[str, ...]
    supporting_missing_evidence: tuple[str, ...]
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    evidence_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    input_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @property
    def only_missing_issuer_wide_share_claims(self) -> bool:
        row = next(
            (item for item in self.roles if item.role == ISSUER_WIDE_SHARE_CLAIMS_ROLE),
            None,
        )
        return (
            row is not None
            and row.status == "missing"
            and self.supporting_missing_evidence == (ISSUER_WIDE_SHARE_CLAIMS_ROLE,)
            and "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING"
            in self.supporting_issue_codes
            and set(self.supporting_issue_codes)
            <= {
                "AWARD_ROLE_NOT_APPLICABLE",
                "ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",
            }
        )

    @model_validator(mode="after")
    def bindings_and_completeness_match(self) -> CapitalBridgeEvidenceV1:
        if (
            self.valuation_timestamp.tzinfo is None
            or self.valuation_timestamp.utcoffset() is None
        ):
            raise ValueError("valuation_timestamp must include a timezone")
        role_names = {row.role for row in self.roles}
        required = set(self.required_roles)
        supporting = set(self.supporting_roles)
        if (
            len(required) != len(self.required_roles)
            or len(supporting) != len(self.supporting_roles)
            or required & supporting
            or required | supporting != role_names
        ):
            raise ValueError(
                "capital bridge rows must partition required and supporting roles"
            )
        if len(role_names) != len(self.roles):
            raise ValueError("capital bridge roles must be unique")
        share_claims_role = next(
            (row for row in self.roles if row.role == ISSUER_WIDE_SHARE_CLAIMS_ROLE),
            None,
        )
        if self.valuation_eligibility != "not_evaluated" and (
            share_claims_role is None
            or ISSUER_WIDE_SHARE_CLAIMS_ROLE not in self.supporting_roles
        ):
            raise ValueError(
                "evaluated capital evidence requires issuer-wide share-claims coverage"
            )
        if self.calculation_readiness == "verified" and (
            share_claims_role is None
            or share_claims_role.status not in {"present", "not_applicable"}
        ):
            raise ValueError(
                "calculation readiness requires admitted issuer-wide share-claims coverage"
            )
        if self.evidence_digest != self.digest_for(self):
            raise ValueError(
                "capital bridge evidence digest does not match its content"
            )
        if self.status != bridge_status_for_roles(self.required_roles, self.roles):
            raise ValueError("bridge status must reflect required role evidence")
        if self.supporting_status != bridge_status_for_roles(
            self.supporting_roles, self.roles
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
        else:
            if not all(
                (
                    self.eligibility_report,
                    self.eligibility_policy_id,
                    self.model_spec_digest,
                )
            ):
                raise ValueError(
                    "evaluated eligibility requires its model and policy evidence"
                )
            assert self.eligibility_report is not None
            eligible = (
                self.eligibility_report.status is QualityStatus.VERIFIED
                and self.eligibility_report.selected_model == self.model_id
            )
            if (self.valuation_eligibility == "eligible") != eligible:
                raise ValueError("eligibility must match its formal assessment")
            if eligible and (
                self.status != "complete" or self.supporting_status != "complete"
            ):
                raise ValueError(
                    "eligible valuation requires complete capital evidence"
                )
        if self.calculation_readiness == "not_evaluated":
            if self.calculation_limitations:
                raise ValueError(
                    "unevaluated calculation readiness cannot carry limitations"
                )
        else:
            if self.valuation_eligibility == "not_evaluated":
                raise ValueError(
                    "calculation readiness requires a bound eligibility assessment"
                )
            if self.calculation_readiness == "verified":
                if (
                    self.valuation_eligibility != "eligible"
                    or self.calculation_limitations
                    or self.status != "complete"
                    or self.supporting_status != "complete"
                ):
                    raise ValueError(
                        "verified calculation readiness requires eligible, limitation-free evidence"
                    )
            elif self.calculation_readiness == "provisional":
                if (
                    self.valuation_eligibility != "not_eligible"
                    or self.status != "complete"
                    or (
                        self.supporting_status != "complete"
                        and not self.only_missing_issuer_wide_share_claims
                    )
                    or self.eligibility_report is None
                    or self.eligibility_report.status is not QualityStatus.ABSTAIN
                    or self.eligibility_report.selected_model is not None
                    or self.eligibility_report.missing_fields
                    or self.eligibility_report.forbidden_conditions
                    or self.eligibility_report.issue_codes != ("INSUFFICIENT_QUALITY",)
                    or not self.calculation_limitations
                    or not set(self.calculation_limitations)
                    <= PROVISIONAL_CALCULATION_LIMITATIONS
                    or "HISTORY_THRESHOLD_UNVALIDATED"
                    not in self.calculation_limitations
                ):
                    raise ValueError(
                        "provisional calculation readiness requires only declared history limitations"
                    )
            elif self.calculation_readiness == "refused":
                if not self.calculation_limitations:
                    raise ValueError("refused calculation readiness requires a reason")
        return self

    @staticmethod
    def digest_for(value: CapitalBridgeEvidenceV1) -> str:
        payload = value.model_dump(
            mode="json", exclude={"evidence_digest", "input_digest"}
        )
        return sha256_digest(payload)

    @classmethod
    def create(cls, **payload: Any) -> CapitalBridgeEvidenceV1:
        draft = cls.model_construct(**payload, evidence_digest="0" * 64)
        return cls.model_validate(
            {
                **draft.model_dump(mode="python"),
                "evidence_digest": cls.digest_for(draft),
            }
        )

    def is_bound_to_input(
        self, input_digest: str, source_refs: tuple[str, ...]
    ) -> bool:
        return (
            self.input_digest == input_digest
            and f"equity-bridge.v1:{self.evidence_digest}" in source_refs
        )
