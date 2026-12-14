"""Retain point-in-time SEC CompanyFacts observations without XBRL context claims."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .contracts import (
    IdentityV1,
    InitialModelId,
    SourceRecordV1,
    SourceSnapshotV1,
    StrictModel,
    ValuationEvidenceReadRequestV1,
)
from .serialization import canonical_bytes, sha256_digest
from .valuation_requirements import valuation_requirements_profile


COMPANYFACTS_ROLE_MAP_VERSION = "sec-companyfacts-role-candidates-v1"


class CompanyFactsCaptureV1(StrictModel):
    source_id: Literal["sec-companyfacts"] = "sec-companyfacts"
    source_uri: str = Field(min_length=1, max_length=2048)
    terms_reference: str = Field(min_length=1, max_length=2048)
    source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    http_status: int = Field(ge=100, le=599)
    media_type: str = Field(min_length=1)
    byte_count: int = Field(ge=0)
    captured_at: datetime
    response_available_at: datetime

    @model_validator(mode="after")
    def timestamps_are_aware(self) -> CompanyFactsCaptureV1:
        for name, value in (
            ("captured_at", self.captured_at),
            ("response_available_at", self.response_available_at),
        ):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must include a timezone")
        return self


class CompanyFactsFilingWitnessV1(StrictModel):
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: str = Field(min_length=1)
    source_uri: str = Field(min_length=1, max_length=2048)
    source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    filed_at: datetime
    available_at: datetime
    filing_date: date | None
    periods: tuple[tuple[date | None, date], ...] = ()

    @model_validator(mode="after")
    def timestamps_are_aware_and_ordered(self) -> CompanyFactsFilingWitnessV1:
        for name, value in (
            ("filed_at", self.filed_at),
            ("available_at", self.available_at),
        ):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must include a timezone")
        if self.available_at > self.filed_at:
            raise ValueError("filing availability cannot follow its accepted time")
        if self.filing_date is not None and self.filed_at.date() != self.filing_date:
            raise ValueError("filing date differs from the retained filing timestamp")
        if self.periods != tuple(
            sorted(set(self.periods), key=lambda item: (item[1], item[0] or date.min))
        ):
            raise ValueError("filing witness periods must be sorted and unique")
        return self


class CompanyFactsObservationV1(StrictModel):
    observation_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_occurrence_index: int = Field(ge=0)
    role: str = Field(min_length=1)
    mapping_identity: str = Field(min_length=1)
    concept: str = Field(min_length=1)
    label: str | None = None
    value: Decimal | None
    unit: str = Field(min_length=1)
    currency: str | None = None
    period_start: date | None = None
    period_end: date
    instant: date | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    frame: str | None = None
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: str = Field(min_length=1)
    filing_date: date
    filed_at: datetime | None
    available_at: datetime | None
    captured_at: datetime
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    filing_source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    cutoff_at: datetime
    context_status: Literal["not_provided_by_companyfacts"] = (
        "not_provided_by_companyfacts"
    )
    dimensions_status: Literal["not_provided_by_companyfacts"] = (
        "not_provided_by_companyfacts"
    )
    observation_status: Literal["candidate", "nil", "rejected"]
    issue_codes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def candidate_is_bound_and_explicit(self) -> CompanyFactsObservationV1:
        for name, value in (
            ("filed_at", self.filed_at),
            ("available_at", self.available_at),
            ("captured_at", self.captured_at),
            ("cutoff_at", self.cutoff_at),
        ):
            if value is not None and (
                value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{name} must include a timezone")
        if (self.filed_at is None) != (self.available_at is None):
            raise ValueError(
                "filing and availability timestamps must be bound together"
            )
        if self.available_at is None:
            if self.observation_status != "rejected" or (
                "COMPANYFACTS_AVAILABILITY_UNBOUND" not in self.issue_codes
            ):
                raise ValueError("unbound availability must remain explicitly rejected")
        elif self.available_at > self.cutoff_at:
            raise ValueError("candidate source was unavailable at the cutoff")
        if self.filed_at is not None and self.filing_date != self.filed_at.date():
            raise ValueError("filing date differs from its retained source witness")
        if self.instant is not None and self.instant != self.period_end:
            raise ValueError("instant must match period_end")
        if self.period_start is not None and self.period_start > self.period_end:
            raise ValueError("period_start must not follow period_end")
        if self.value is None and self.observation_status not in {"nil", "rejected"}:
            raise ValueError("an empty CompanyFacts value must remain nil or rejected")
        if self.value is not None and self.observation_status == "nil":
            raise ValueError("a numeric CompanyFacts value cannot be marked nil")
        if self.issue_codes != tuple(sorted(set(self.issue_codes))):
            raise ValueError("observation issue codes must be sorted and unique")
        return self


class CompanyFactsRoleResultV1(StrictModel):
    role: str = Field(min_length=1)
    status: Literal["candidate", "partial", "missing", "conflict", "unsupported"]
    observation_ids: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def role_result_is_explicit(self) -> CompanyFactsRoleResultV1:
        if self.observation_ids != tuple(sorted(set(self.observation_ids))):
            raise ValueError("role observation IDs must be sorted and unique")
        if self.issue_codes != tuple(sorted(set(self.issue_codes))):
            raise ValueError("role issue codes must be sorted and unique")
        if self.status == "missing" and self.observation_ids:
            raise ValueError("a missing role cannot include source observations")
        if self.status not in {"missing", "unsupported"} and not self.observation_ids:
            raise ValueError("a non-missing role requires source observations")
        if (
            self.status == "unsupported"
            and not self.observation_ids
            and not self.issue_codes
        ):
            raise ValueError("unsupported roles require an explicit reason")
        return self


class CompanyFactsRoleEvidenceV1(StrictModel):
    protocol: Literal["fundamental.sec-companyfacts-role-evidence.v1"] = (
        "fundamental.sec-companyfacts-role-evidence.v1"
    )
    identity: IdentityV1
    model_id: InitialModelId
    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_id: str = Field(min_length=1)
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    valuation_timestamp: datetime
    role_map_version: str = COMPANYFACTS_ROLE_MAP_VERSION
    role_map_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    capture: CompanyFactsCaptureV1 | None
    filing_witnesses: tuple[CompanyFactsFilingWitnessV1, ...] = ()
    observations: tuple[CompanyFactsObservationV1, ...] = ()
    roles: tuple[CompanyFactsRoleResultV1, ...]
    status: Literal["partial", "refused"]
    eligibility: Literal["not_evaluated"] = "not_evaluated"
    issue_codes: tuple[str, ...] = ()
    artifact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def artifact_is_bound_and_cannot_claim_eligibility(
        self,
    ) -> CompanyFactsRoleEvidenceV1:
        if (
            self.valuation_timestamp.tzinfo is None
            or self.valuation_timestamp.utcoffset() is None
        ):
            raise ValueError("valuation_timestamp must include a timezone")
        if self.status == "refused" and not self.issue_codes:
            raise ValueError("a refused CompanyFacts artifact requires issue codes")
        if self.roles != tuple(sorted(self.roles, key=lambda item: item.role)):
            raise ValueError("CompanyFacts roles must be sorted")
        if self.observations != tuple(
            sorted(
                self.observations,
                key=lambda item: (
                    item.role,
                    item.concept,
                    item.period_start or date.min,
                    item.period_end,
                    item.observation_id,
                ),
            )
        ):
            raise ValueError("CompanyFacts observations must be sorted")
        if self.capture is None and self.observations:
            raise ValueError("observations require a retained CompanyFacts capture")
        expected_digest = sha256_digest(self.model_dump(exclude={"artifact_digest"}))
        if self.artifact_digest != expected_digest:
            raise ValueError("CompanyFacts evidence digest does not match content")
        return self


class CompanyFactsRoleEvidenceRequestV1(ValuationEvidenceReadRequestV1):
    """Route-scoped opt-in for supplemental CompanyFacts candidate evidence."""

    include_companyfacts_candidates: bool = False


_ROLE_CONCEPTS: dict[str, tuple[str, ...]] = {
    "revenue": ("us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",),
    "operating_income": ("us-gaap:OperatingIncomeLoss",),
    "income_before_tax": (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    ),
    "income_tax_expense": ("us-gaap:IncomeTaxExpenseBenefit",),
    "depreciation_and_amortization": ("us-gaap:DepreciationDepletionAndAmortization",),
    "capital_expenditure": ("us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",),
    "operating_current_receivables": ("us-gaap:AccountsReceivableNetCurrent",),
    "inventory": ("us-gaap:InventoryNet",),
    "contract_assets": ("us-gaap:ContractAssets",),
    "operating_current_payables": ("us-gaap:AccountsPayableCurrent",),
    "accrued_operating_liabilities": ("us-gaap:AccruedLiabilitiesCurrent",),
    "deferred_revenue": ("us-gaap:ContractWithCustomerLiabilityCurrent",),
    "cash_and_equivalents": ("us-gaap:CashAndCashEquivalentsAtCarryingValue",),
    "non_operating_assets": ("us-gaap:ShortTermInvestments",),
    "current_interest_bearing_debt": ("us-gaap:DebtCurrent",),
    "long_term_interest_bearing_debt": ("us-gaap:LongTermDebt",),
    "current_operating_lease_liabilities": ("us-gaap:OperatingLeaseLiabilityCurrent",),
    "long_term_operating_lease_liabilities": (
        "us-gaap:OperatingLeaseLiabilityNoncurrent",
    ),
    "current_finance_lease_liabilities": ("us-gaap:FinanceLeaseLiabilityCurrent",),
    "long_term_finance_lease_liabilities": ("us-gaap:FinanceLeaseLiabilityNoncurrent",),
    "preferred_claims": ("us-gaap:PreferredStockValue",),
    "noncontrolling_interests": (
        "us-gaap:MinorityInterest",
        "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount",
    ),
    "convertible_instruments": (
        "us-gaap:ConvertibleDebtCurrent",
        "us-gaap:ConvertibleDebtNoncurrent",
    ),
    "common_shares_outstanding": ("us-gaap:CommonStockSharesOutstanding",),
    "other_share_classes": ("us-gaap:PreferredStockSharesOutstanding",),
}

_SUPPORTED_UNITS: dict[str, frozenset[str]] = {
    "revenue": frozenset({"USD"}),
    "operating_income": frozenset({"USD"}),
    "income_before_tax": frozenset({"USD"}),
    "income_tax_expense": frozenset({"USD"}),
    "depreciation_and_amortization": frozenset({"USD"}),
    "capital_expenditure": frozenset({"USD"}),
    "operating_current_receivables": frozenset({"USD"}),
    "inventory": frozenset({"USD"}),
    "contract_assets": frozenset({"USD"}),
    "operating_current_payables": frozenset({"USD"}),
    "accrued_operating_liabilities": frozenset({"USD"}),
    "deferred_revenue": frozenset({"USD"}),
    "cash_and_equivalents": frozenset({"USD"}),
    "non_operating_assets": frozenset({"USD"}),
    "current_interest_bearing_debt": frozenset({"USD"}),
    "long_term_interest_bearing_debt": frozenset({"USD"}),
    "current_operating_lease_liabilities": frozenset({"USD"}),
    "long_term_operating_lease_liabilities": frozenset({"USD"}),
    "current_finance_lease_liabilities": frozenset({"USD"}),
    "long_term_finance_lease_liabilities": frozenset({"USD"}),
    "preferred_claims": frozenset({"USD"}),
    "noncontrolling_interests": frozenset({"USD"}),
    "convertible_instruments": frozenset({"USD"}),
    "common_shares_outstanding": frozenset({"shares"}),
    "other_share_classes": frozenset({"shares"}),
}


def companyfacts_role_map_digest() -> str:
    return sha256_digest(
        {
            "version": COMPANYFACTS_ROLE_MAP_VERSION,
            "roles": {key: _ROLE_CONCEPTS[key] for key in sorted(_ROLE_CONCEPTS)},
            "units": {
                key: sorted(_SUPPORTED_UNITS[key]) for key in sorted(_SUPPORTED_UNITS)
            },
            "context_policy": "companyfacts-context-and-dimensions-unavailable-v1",
            "selection_policy": "exact-cik-accession-form-period-unit-cutoff-v1",
        }
    )


def _filing_witness(
    record: SourceRecordV1,
    periods: tuple[tuple[date | None, date], ...],
) -> CompanyFactsFilingWitnessV1:
    accession_number = record.accession_number
    form = record.form
    filed_at = record.filed_at
    filing_date = record.filing_date
    if accession_number is None or form is None or filed_at is None:
        raise ValueError("SEC filing source record omits its filing identity")
    return CompanyFactsFilingWitnessV1(
        accession_number=accession_number,
        form=form,
        source_uri=record.uri,
        source_hash=record.content_hash,
        filed_at=filed_at,
        available_at=record.available_at,
        filing_date=filing_date,
        periods=periods,
    )


def refused_companyfacts_role_evidence(
    *,
    identity: IdentityV1,
    snapshot: SourceSnapshotV1,
    data_release_manifest_digest: str,
    model_id: InitialModelId,
    issue_code: str,
) -> CompanyFactsRoleEvidenceV1:
    """Retain a typed refusal when source acquisition cannot produce bytes."""
    profile = valuation_requirements_profile(model_id)
    periods = tuple(
        sorted(
            {
                item
                for period in snapshot.resolved_fiscal_periods
                for item in (
                    (period.period_start, period.period_end),
                    (None, period.period_end),
                )
            },
            key=lambda item: (item[1], item[0] or date.min),
        )
    )
    witnesses = tuple(
        _filing_witness(record, periods)
        for record in sorted(
            (
                item
                for item in snapshot.source_records
                if item.source_id == "sec-filing"
                and item.accession_number
                and item.filed_at is not None
                and item.form is not None
                and item.available_at <= snapshot.valuation_timestamp
            ),
            key=lambda item: item.accession_number or "",
        )
    )
    return _build_artifact(
        {
            "identity": identity,
            "model_id": model_id,
            "profile_id": profile.profile_id,
            "profile_digest": profile.digest,
            "snapshot_id": snapshot.snapshot_id,
            "snapshot_manifest_digest": snapshot.manifest_digest,
            "data_release_manifest_digest": data_release_manifest_digest,
            "valuation_timestamp": snapshot.valuation_timestamp,
            "role_map_version": COMPANYFACTS_ROLE_MAP_VERSION,
            "role_map_digest": companyfacts_role_map_digest(),
            "filing_witnesses": witnesses,
            "capture": None,
            "observations": (),
        },
        status="refused",
        issue_codes=(issue_code,),
        roles=tuple(
            CompanyFactsRoleResultV1(
                role=role,
                status="unsupported",
                issue_codes=(issue_code,),
            )
            for role in profile.required_fact_fields
        ),
    )


def _decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("CompanyFacts values must be decimal-compatible scalars")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("CompanyFacts value is not a decimal") from error
    if not result.is_finite():
        raise ValueError("CompanyFacts value must be finite")
    return result


def _parse_date(value: object, *, field: str) -> date:
    if not isinstance(value, str):
        raise ValueError(f"CompanyFacts {field} must be a date string")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"CompanyFacts {field} is not an ISO date") from error


def parse_companyfacts_role_evidence(
    body: bytes,
    *,
    source_uri: str,
    source_hash: str,
    http_status: int,
    media_type: str,
    captured_at: datetime,
    response_available_at: datetime,
    terms_reference: str,
    identity: IdentityV1,
    snapshot: SourceSnapshotV1,
    data_release_manifest_digest: str,
    model_id: InitialModelId,
) -> CompanyFactsRoleEvidenceV1:
    """Map exact CompanyFacts rows to inspectable candidates, never canonical facts."""

    profile = valuation_requirements_profile(model_id)
    permitted_periods = tuple(
        sorted(
            {
                item
                for period in snapshot.resolved_fiscal_periods
                for item in (
                    (period.period_start, period.period_end),
                    (None, period.period_end),
                )
            },
            key=lambda item: (item[1], item[0] or date.min),
        )
    )
    filing_records = tuple(
        record
        for record in snapshot.source_records
        if record.source_id == "sec-filing"
        and record.accession_number
        and record.filed_at is not None
        and record.form is not None
        and record.available_at <= snapshot.valuation_timestamp
    )
    witnesses = tuple(
        _filing_witness(record, permitted_periods)
        for record in sorted(
            filing_records, key=lambda item: item.accession_number or ""
        )
    )

    common: dict[str, object] = {
        "identity": identity,
        "model_id": model_id,
        "profile_id": profile.profile_id,
        "profile_digest": profile.digest,
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_manifest_digest": snapshot.manifest_digest,
        "data_release_manifest_digest": data_release_manifest_digest,
        "valuation_timestamp": snapshot.valuation_timestamp,
        "role_map_version": COMPANYFACTS_ROLE_MAP_VERSION,
        "role_map_digest": companyfacts_role_map_digest(),
        "filing_witnesses": witnesses,
        "capture": CompanyFactsCaptureV1(
            source_uri=source_uri,
            terms_reference=terms_reference,
            source_hash=source_hash,
            http_status=http_status,
            media_type=media_type.split(";", maxsplit=1)[0].strip().lower(),
            byte_count=len(body),
            captured_at=captured_at,
            response_available_at=response_available_at,
        ),
        "observations": (),
        "roles": (),
    }
    expected_companyfacts_uri = (
        "https://data.sec.gov/api/xbrl/companyfacts/CIK"
        f"{int(identity.issuer_id):010d}.json"
        if identity.issuer_id.isdigit()
        else ""
    )
    if (
        identity != snapshot.identity
        or source_uri != expected_companyfacts_uri
        or http_status != 200
        or media_type.split(";", maxsplit=1)[0].strip().lower() != "application/json"
        or hashlib.sha256(body).hexdigest() != source_hash
        or not filing_records
    ):
        refusal_codes = []
        if identity != snapshot.identity:
            refusal_codes.append("COMPANYFACTS_ISSUER_MISMATCH")
        if source_uri != expected_companyfacts_uri:
            refusal_codes.append("COMPANYFACTS_SOURCE_URI_MISMATCH")
        if http_status != 200:
            refusal_codes.append("COMPANYFACTS_HTTP_STATUS_INVALID")
        if media_type.split(";", maxsplit=1)[0].strip().lower() != "application/json":
            refusal_codes.append("COMPANYFACTS_MEDIA_TYPE_INVALID")
        if hashlib.sha256(body).hexdigest() != source_hash:
            refusal_codes.append("COMPANYFACTS_SOURCE_HASH_MISMATCH")
        if not filing_records:
            refusal_codes.append("COMPANYFACTS_FILING_WITNESS_UNAVAILABLE")
        return _build_artifact(
            common,
            status="refused",
            issue_codes=tuple(sorted(set(refusal_codes))),
            roles=tuple(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_FILING_WITNESS_UNAVAILABLE",),
                )
                for role in profile.required_fact_fields
            ),
        )

    capture = common["capture"]
    try:
        payload = json.loads(body, parse_float=Decimal, parse_int=Decimal)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return _build_artifact(
            {**common, "capture": capture},
            status="refused",
            issue_codes=("COMPANYFACTS_PAYLOAD_INVALID",),
            roles=tuple(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_PAYLOAD_INVALID",),
                )
                for role in profile.required_fact_fields
            ),
        )
    if not isinstance(payload, dict):
        return _build_artifact(
            {**common, "capture": capture},
            status="refused",
            issue_codes=("COMPANYFACTS_PAYLOAD_INVALID",),
            roles=tuple(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_PAYLOAD_INVALID",),
                )
                for role in profile.required_fact_fields
            ),
        )

    expected_cik = identity.issuer_id.zfill(10)
    if str(payload.get("cik", "")).zfill(10) != expected_cik:
        return _build_artifact(
            {**common, "capture": capture},
            status="refused",
            issue_codes=("COMPANYFACTS_ISSUER_MISMATCH",),
            roles=tuple(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_ISSUER_MISMATCH",),
                )
                for role in profile.required_fact_fields
            ),
        )

    namespace = payload.get("facts")
    us_gaap = namespace.get("us-gaap") if isinstance(namespace, dict) else None
    if not isinstance(us_gaap, dict):
        return _build_artifact(
            {**common, "capture": capture},
            status="refused",
            issue_codes=("COMPANYFACTS_US_GAAP_UNAVAILABLE",),
            roles=tuple(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_US_GAAP_UNAVAILABLE",),
                )
                for role in profile.required_fact_fields
            ),
        )

    records_by_accession = {item.accession_number: item for item in witnesses}
    observations: list[CompanyFactsObservationV1] = []
    roles: list[CompanyFactsRoleResultV1] = []
    for role in sorted(profile.required_fact_fields):
        candidates: list[CompanyFactsObservationV1] = []
        role_issue_codes: set[str] = {"COMPANYFACTS_CONTEXT_UNAVAILABLE"}
        if not permitted_periods:
            role_issue_codes.add("COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE")
        concepts = _ROLE_CONCEPTS.get(role)
        if concepts is None:
            roles.append(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="unsupported",
                    issue_codes=("COMPANYFACTS_ROLE_UNMAPPED",),
                )
            )
            continue
        for concept in concepts:
            namespace_name, tag = concept.split(":", maxsplit=1)
            fact = (us_gaap if namespace_name == "us-gaap" else {}).get(tag)
            if not isinstance(fact, dict):
                continue
            units = fact.get("units")
            if not isinstance(units, dict):
                continue
            for unit, records in units.items():
                if not isinstance(records, list):
                    continue
                for occurrence_index, raw in enumerate(records):
                    if not isinstance(raw, dict):
                        continue
                    accession = raw.get("accn")
                    if not isinstance(accession, str):
                        continue
                    witness = records_by_accession.get(accession)
                    if witness is None:
                        continue
                    if raw.get("form") != witness.form:
                        continue
                    raw_filing_date = raw.get("filed")
                    if not isinstance(raw_filing_date, str):
                        continue
                    try:
                        filing_date = _parse_date(raw_filing_date, field="filed")
                    except ValueError:
                        continue
                    if witness.available_at > snapshot.valuation_timestamp:
                        continue
                    try:
                        end = _parse_date(raw.get("end"), field="end")
                        start = (
                            _parse_date(raw.get("start"), field="start")
                            if raw.get("start") is not None
                            else None
                        )
                        value = _decimal(raw.get("val"))
                    except ValueError:
                        continue
                    issue_codes: set[str] = set()
                    if witness.filing_date is None:
                        issue_codes.add("COMPANYFACTS_FILING_DATE_UNBOUND")
                    elif filing_date != witness.filing_date:
                        issue_codes.add("COMPANYFACTS_FILING_DATE_MISMATCH")
                    availability_bound = witness.filing_date == filing_date
                    if not availability_bound:
                        issue_codes.add("COMPANYFACTS_AVAILABILITY_UNBOUND")
                    supported_units = _SUPPORTED_UNITS.get(role, frozenset())
                    if unit not in supported_units:
                        issue_codes.add("COMPANYFACTS_UNIT_UNSUPPORTED")
                    role_is_duration = role in profile.annual_duration_fields
                    period_shape_fits = role_is_duration == (start is not None)
                    if not period_shape_fits:
                        issue_codes.add("COMPANYFACTS_PERIOD_MISMATCH")
                    elif witness.periods and (start, end) not in witness.periods:
                        issue_codes.add("COMPANYFACTS_PERIOD_MISMATCH")
                    elif not witness.periods:
                        issue_codes.add("COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE")
                    if witness.available_at > snapshot.valuation_timestamp:
                        issue_codes.add("COMPANYFACTS_NOT_AVAILABLE_AT_CUTOFF")
                    observation_status: Literal["candidate", "nil", "rejected"] = (
                        "nil" if value is None else "candidate"
                    )
                    if issue_codes.intersection(
                        {
                            "COMPANYFACTS_UNIT_UNSUPPORTED",
                            "COMPANYFACTS_PERIOD_MISMATCH",
                            "COMPANYFACTS_NOT_AVAILABLE_AT_CUTOFF",
                            "COMPANYFACTS_FILING_DATE_MISMATCH",
                            "COMPANYFACTS_AVAILABILITY_UNBOUND",
                        }
                    ):
                        observation_status = "rejected"
                    raw_fy = raw.get("fy")
                    raw_fp = raw.get("fp")
                    raw_frame = raw.get("frame")
                    payload_identity = {
                        "role": role,
                        "mapping_identity": f"{COMPANYFACTS_ROLE_MAP_VERSION}:{role}:{concept}",
                        "concept": concept,
                        "value": value,
                        "unit": unit,
                        "period_start": start,
                        "period_end": end,
                        "accession_number": witness.accession_number,
                        "source_hash": source_hash,
                        "filing_source_hash": witness.source_hash,
                        "source_occurrence_index": occurrence_index,
                    }
                    observation_id = sha256_digest(payload_identity)
                    candidate = CompanyFactsObservationV1(
                        observation_id=observation_id,
                        source_occurrence_index=occurrence_index,
                        role=role,
                        mapping_identity=f"{COMPANYFACTS_ROLE_MAP_VERSION}:{role}:{concept}",
                        concept=concept,
                        label=fact.get("label")
                        if isinstance(fact.get("label"), str)
                        else None,
                        value=value,
                        unit=str(unit),
                        currency="USD" if unit == "USD" else None,
                        period_start=start,
                        period_end=end,
                        instant=end if start is None else None,
                        fiscal_year=(
                            int(raw_fy)
                            if isinstance(raw_fy, (int, Decimal))
                            and Decimal(raw_fy) == Decimal(raw_fy).to_integral_value()
                            else None
                        ),
                        fiscal_period=raw_fp if isinstance(raw_fp, str) else None,
                        frame=raw_frame if isinstance(raw_frame, str) else None,
                        accession_number=witness.accession_number,
                        form=witness.form,
                        filing_date=filing_date,
                        filed_at=witness.filed_at if availability_bound else None,
                        available_at=witness.available_at
                        if availability_bound
                        else None,
                        captured_at=captured_at,
                        content_hash=source_hash,
                        filing_source_hash=witness.source_hash,
                        cutoff_at=snapshot.valuation_timestamp,
                        observation_status=observation_status,
                        issue_codes=tuple(sorted(issue_codes)),
                    )
                    candidates.append(candidate)
                    role_issue_codes.update(issue_codes)

        if not candidates:
            roles.append(
                CompanyFactsRoleResultV1(
                    role=role,
                    status="missing",
                    issue_codes=(
                        "COMPANYFACTS_CONTEXT_UNAVAILABLE",
                        "COMPANYFACTS_OBSERVATION_NOT_FOUND",
                    ),
                )
            )
            continue
        candidates.sort(
            key=lambda item: (
                item.concept,
                item.period_start or date.min,
                item.period_end,
                item.observation_id,
            )
        )
        if role in profile.point_in_time_fact_fields and candidates:
            latest_instant = max(item.period_end for item in candidates)
            candidates = [
                item.model_copy(
                    update={
                        "observation_status": "rejected",
                        "issue_codes": tuple(
                            sorted(
                                set(
                                    (
                                        *item.issue_codes,
                                        "COMPANYFACTS_SUPERSEDED_PERIOD",
                                    )
                                )
                            )
                        ),
                    }
                )
                if item.period_end < latest_instant
                else item
                for item in candidates
            ]
        if role == "common_shares_outstanding":
            candidates = [
                item.model_copy(
                    update={
                        "observation_status": "rejected",
                        "issue_codes": tuple(
                            sorted(
                                set(
                                    (
                                        *item.issue_codes,
                                        "COMPANYFACTS_SHARE_COUNT_NOT_AT_VALUATION_DATE",
                                    )
                                )
                            )
                        ),
                    }
                )
                if item.period_end < snapshot.valuation_timestamp.date()
                else item
                for item in candidates
            ]
        observations.extend(candidates)
        usable = tuple(
            item for item in candidates if item.observation_status == "candidate"
        )
        candidate_keys = tuple(
            (
                item.concept,
                item.accession_number,
                item.period_start,
                item.period_end,
                item.unit,
            )
            for item in candidates
        )
        duplicate_candidate = len(candidate_keys) != len(set(candidate_keys))
        if duplicate_candidate or len({item.concept for item in candidates}) > 1:
            role_status: Literal[
                "candidate", "partial", "missing", "conflict", "unsupported"
            ] = "conflict"
            role_issue_codes.add("COMPANYFACTS_MULTIPLE_CANDIDATES")
        elif not usable:
            role_status = "partial"
            role_issue_codes.add("COMPANYFACTS_CANDIDATE_NOT_NUMERIC_OR_SUPPORTED")
        else:
            role_status = "partial"
        roles.append(
            CompanyFactsRoleResultV1(
                role=role,
                status=role_status,
                observation_ids=tuple(
                    sorted(item.observation_id for item in candidates)
                ),
                issue_codes=tuple(sorted(role_issue_codes)),
            )
        )

    observations.sort(
        key=lambda item: (
            item.role,
            item.concept,
            item.period_start or date.min,
            item.period_end,
            item.observation_id,
        )
    )
    return _build_artifact(
        {**common, "capture": capture},
        status="partial",
        issue_codes=tuple(
            sorted(
                {
                    "COMPANYFACTS_NOT_CANONICAL_FACTS",
                    "COMPANYFACTS_CONTEXT_UNAVAILABLE",
                    *(
                        ("COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE",)
                        if not permitted_periods
                        else ()
                    ),
                }
            )
        ),
        observations=tuple(observations),
        roles=tuple(roles),
    )


def _build_artifact(
    common: dict[str, object],
    *,
    status: Literal["partial", "refused"],
    issue_codes: tuple[str, ...],
    observations: tuple[CompanyFactsObservationV1, ...] = (),
    roles: tuple[CompanyFactsRoleResultV1, ...],
) -> CompanyFactsRoleEvidenceV1:
    payload = {
        **common,
        "protocol": "fundamental.sec-companyfacts-role-evidence.v1",
        "observations": observations,
        "roles": tuple(sorted(roles, key=lambda item: item.role)),
        "status": status,
        "eligibility": "not_evaluated",
        "issue_codes": tuple(sorted(set(issue_codes))),
    }
    return CompanyFactsRoleEvidenceV1.model_validate_json(
        canonical_bytes(
            {
                **payload,
                "artifact_digest": sha256_digest(payload),
            }
        )
    )
