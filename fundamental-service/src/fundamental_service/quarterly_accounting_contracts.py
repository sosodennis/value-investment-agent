"""Source and decision contracts shared by the quarterly accounting owners."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal, TypeAlias

from pydantic import Field, model_validator

from .accounting_roles import IssuerAccountingRoleRuleSetV1
from .current_debt_mapping import (
    CVR_Q3_MATURITY_DATE,
    CVR_Q3_MATURITY_FACT_DIGEST,
    CVR_Q3_TOTAL_DEBT_FACT_DIGEST,
)
from .data_releases import ArtifactRefV1, ReleaseModel
from .facts import CanonicalMappingV1
from .parser_action_contracts import (
    ParserActionArtifactReferenceV1,
    ParserBuildIdentityV1,
)
from .q3_cash_mapping import QuarterlyCashMappingDecisionV1
from .q3_common_stock_mapping import QuarterlyCommonSharesMappingDecisionV1
from .q3_held_for_sale_mapping import QuarterlyHeldForSaleAssetMappingDecisionV1
from .q3_lease_mapping import QuarterlyOperatingLeaseMappingDecisionV1
from .q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
)
from .q3_preferred_stock_mapping import QuarterlyPreferredStockMappingDecisionV1
from .serialization import sha256_digest

Q3_ACCESSION = "0000019871-26-000025"
Q3_PERIOD_END = date(2026, 9, 30)
Q3_RAW_CONTENT_HASH = "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
Q3_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)

_SOURCE_RECEIPT_ROLE = "sec-response-receipt-v1"
_ACTION_ROLES = frozenset(
    {
        "sec-parser-action-delivery-v2",
        "sec-parser-action-report-v1",
        "sec-parser-action-result-v2",
        "sec-parser-action-use-v2",
    }
)


class QuarterlySourceReceiptRefV1(ReleaseModel):
    """A source role backed by one retained SEC receipt artifact.

    Taxonomy is a member of the retained XBRL archive.  Its receipt therefore
    points to the archive receipt while ``source_content_hash`` identifies the
    member bytes that the verifier extracts from that archive.
    """

    source_id: Literal[
        "sec-filing-index",
        "sec-filing-submission",
        "sec-filing",
        "sec-filing-archive",
        "sec-taxonomy",
    ]
    receipt_ref: ArtifactRefV1
    source_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    member_name: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def role_shape_is_exact(self) -> QuarterlySourceReceiptRefV1:
        if self.receipt_ref.role != _SOURCE_RECEIPT_ROLE:
            raise ValueError("quarterly source refs require SEC receipt artifacts")
        if self.source_id == "sec-taxonomy" and not self.member_name:
            raise ValueError("taxonomy source refs require an archive member")
        if self.source_id != "sec-taxonomy" and self.member_name is not None:
            raise ValueError("only taxonomy source refs may name an archive member")
        return self


class QuarterlyParserEvidencePackageV1(ReleaseModel):
    """One Service-owned, accession-bound parser package for this debt owner.

    ``captured_at`` identifies the exact retained full-submission response. Its
    receipt and bytes are checked against the filing identity and SEC header.
    """

    protocol: Literal["fundamental.quarterly-parser-evidence-package.v1"] = (
        "fundamental.quarterly-parser-evidence-package.v1"
    )
    cik: str = Field(pattern=r"^\d{10}$")
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: Literal["10-Q"]
    primary_document: str = Field(min_length=1)
    period_end: date
    accepted_at: datetime
    available_at: datetime
    captured_at: datetime
    cutoff_at: datetime
    source_profile: str = Field(min_length=1)
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_version: str = Field(min_length=1)
    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_build: ParserBuildIdentityV1
    source_receipt_refs: tuple[QuarterlySourceReceiptRefV1, ...] = Field(min_length=5)
    parser_action_refs: tuple[ParserActionArtifactReferenceV1, ...] = Field(
        min_length=4
    )

    @model_validator(mode="after")
    def package_shape_is_exact(self) -> QuarterlyParserEvidencePackageV1:
        if any(
            value.tzinfo is None or value.utcoffset() is None
            for value in (
                self.accepted_at,
                self.available_at,
                self.captured_at,
                self.cutoff_at,
            )
        ):
            raise ValueError("quarterly parser package timestamps must be aware")
        if not (self.accepted_at <= self.available_at <= self.captured_at):
            raise ValueError("quarterly parser package timestamps are out of order")
        if self.available_at > self.cutoff_at:
            raise ValueError("quarterly parser package is after the cutoff")
        source_roles = tuple(ref.source_id for ref in self.source_receipt_refs)
        if (
            set(source_roles)
            != {
                "sec-filing-index",
                "sec-filing-submission",
                "sec-filing",
                "sec-filing-archive",
                "sec-taxonomy",
            }
            or len(source_roles) != 5
        ):
            raise ValueError(
                "quarterly source refs must contain one index/submission/primary/archive/taxonomy witness"
            )
        action_roles = tuple(ref.role for ref in self.parser_action_refs)
        if set(action_roles) != _ACTION_ROLES or len(action_roles) != len(
            _ACTION_ROLES
        ):
            raise ValueError(
                "quarterly parser refs must contain one result/report/delivery/use"
            )
        if self.source_profile != "sec-pit-v1":
            raise ValueError("quarterly SEC source profile is unsupported")
        if self.accession_number == Q3_ACCESSION:
            expected = (
                "cvr-20260930.htm",
                date(2026, 9, 30),
                Q3_RAW_CONTENT_HASH,
                Q3_PARSER_INPUT_HASH,
                Q3_PARSER_FACT_DIGEST,
                Q3_VALIDATION_PROFILE_DIGEST,
            )
        elif self.accession_number == "0000019871-26-000022":
            expected = (
                "cvr-20260630.htm",
                date(2026, 6, 30),
                "39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7",
                "0c71ed6e3b3c056783aac9d4d584882b2f70c244156f2a8c12e167359ebe7af3",
                "a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe",
                Q3_VALIDATION_PROFILE_DIGEST,
            )
        else:
            raise ValueError("quarterly parser package issuer/accession is unsupported")
        if (
            self.cik != "0000019871"
            or self.form != "10-Q"
            or (
                self.primary_document,
                self.period_end,
                self.raw_content_hash,
                self.parser_input_hash,
                self.parser_fact_digest,
                self.validation_profile_digest,
            )
            != expected
        ):
            raise ValueError("quarterly parser package identity differs")
        if self.captured_at < self.accepted_at:
            raise ValueError("quarterly parser package capture predates acceptance")
        return self


class QuarterlyCurrentDebtMappingDecisionV1(ReleaseModel):
    """A proposal/decision receipt that has no release or fact authority."""

    protocol: Literal["fundamental.quarterly-current-debt-decision.v1"] = (
        "fundamental.quarterly-current-debt-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    normalized_field: Literal["current_interest_bearing_debt"] = (
        "current_interest_bearing_debt"
    )
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    eligible_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    source_evidence: tuple[QuarterlyParserEvidencePackageV1, ...] = ()
    source_evidence_status: Literal["verified", "declared"] | None = None
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    long_term_mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    long_term_debt_value: Decimal | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    long_term_debt_maturity_date: date | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    long_term_debt_maturity_fact_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> QuarterlyCurrentDebtMappingDecisionV1:
        source_accessions = tuple(
            package.accession_number for package in self.source_evidence
        )
        if self.source_evidence and source_accessions not in {
            (Q3_ACCESSION,),
            ("0000019871-26-000022", Q3_ACCESSION),
        }:
            raise ValueError(
                "quarterly source evidence does not bind the current Q3 filing"
            )
        if self.status == "approved":
            if (
                self.reason_codes
                or self.mapping is None
                or self.long_term_mapping is None
            ):
                raise ValueError("approved quarterly decisions require both debt roles")
            if self.mapping.status != "approved" or self.mapping.confidence != "high":
                raise ValueError("approved quarterly mapping must be high confidence")
            current_rules = self.mapping.accounting_rules
            long_term_rules = self.long_term_mapping.accounting_rules
            if (
                current_rules is None
                or not isinstance(long_term_rules, IssuerAccountingRoleRuleSetV1)
                or long_term_rules.issuer_id != current_rules.issuer_id
                or long_term_rules.accession_number != current_rules.accession_number
                or long_term_rules.raw_content_hash != current_rules.raw_content_hash
                or long_term_rules.parser_input_hash != current_rules.parser_input_hash
                or long_term_rules.parser_fact_digest
                != current_rules.parser_fact_digest
                or long_term_rules.policy_version
                != "cvr-q3-long-term-debt-inventory-and-maturity-v1"
                or long_term_rules.unit != "iso4217:USD"
                or long_term_rules.currency != "USD"
                or len(current_rules.periods) != 1
                or current_rules.periods[0].period.period_end != date(2026, 9, 30)
                or not current_rules.periods[0].period.instant
                or current_rules.periods[0].disposition != "classified"
                or len(long_term_rules.periods) != 1
                or long_term_rules.periods[0].period.period_end != date(2026, 9, 30)
                or not long_term_rules.periods[0].period.instant
                or long_term_rules.periods[0].disposition != "confirmed_absent"
                or len(long_term_rules.periods[0].absence_passages) != 1
                or long_term_rules.periods[0].absence_passages[0].parsed_fact_digest
                != CVR_Q3_TOTAL_DEBT_FACT_DIGEST
                or self.long_term_debt_maturity_date != CVR_Q3_MATURITY_DATE
                or self.long_term_debt_maturity_fact_digest
                != CVR_Q3_MATURITY_FACT_DIGEST
                or self.long_term_debt_maturity_fact_digest
                not in self.long_term_mapping.evidence_refs
                or self.long_term_debt_maturity_fact_digest not in self.evidence_refs
                or CVR_Q3_TOTAL_DEBT_FACT_DIGEST
                not in self.long_term_mapping.evidence_refs
                or CVR_Q3_TOTAL_DEBT_FACT_DIGEST not in self.evidence_refs
            ):
                raise ValueError(
                    "approved long-term debt witness must bind the current filing, maturity, and complete debt inventory"
                )
            if (
                self.mapping.normalized_field != "current_interest_bearing_debt"
                or self.long_term_mapping.status != "approved"
                or self.long_term_mapping.confidence != "high"
                or self.long_term_mapping.normalized_field
                != "long_term_interest_bearing_debt"
                or self.long_term_debt_value != 0
                or CVR_Q3_MATURITY_DATE != date(2027, 7, 31)
            ):
                raise ValueError(
                    "approved long-term debt requires a bound zero witness"
                )
            if not self.eligible_observation_digests or not self.evidence_refs:
                raise ValueError("approved quarterly decisions require evidence")
            if not self.artifact_ids:
                raise ValueError(
                    "approved quarterly decisions require source artifacts"
                )
            if self.source_evidence and self.source_evidence_status != "verified":
                raise ValueError("approved quarterly evidence must be verified")
        elif (
            any(
                value is not None
                for value in (
                    self.mapping,
                    self.long_term_mapping,
                    self.long_term_debt_value,
                    self.long_term_debt_maturity_date,
                    self.long_term_debt_maturity_fact_digest,
                )
            )
            or not self.reason_codes
        ):
            raise ValueError("abstained quarterly decisions retain reasons only")
        elif self.source_evidence and self.source_evidence_status not in {
            "declared",
            "verified",
        }:
            raise ValueError(
                "abstained quarterly evidence must be declared or verified"
            )
        if self.evidence_refs != tuple(sorted(set(self.evidence_refs))) or any(
            len(value) != 64 or any(char not in "0123456789abcdef" for char in value)
            for value in self.evidence_refs
        ):
            raise ValueError("quarterly evidence refs must be unique SHA-256 hashes")
        if self.artifact_ids != tuple(sorted(set(self.artifact_ids))):
            raise ValueError("quarterly artifact ids must be ordered and unique")
        if self.eligible_observation_digests != tuple(
            sorted(set(self.eligible_observation_digests))
        ):
            raise ValueError("quarterly observation digests must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-current-debt-decision-v1:{sha256_digest(self)}"


QuarterlyMappingDecisionV1: TypeAlias = (
    QuarterlyCashMappingDecisionV1
    | QuarterlyCommonSharesMappingDecisionV1
    | QuarterlyCurrentDebtMappingDecisionV1
    | QuarterlyHeldForSaleAssetMappingDecisionV1
    | QuarterlyOperatingLeaseMappingDecisionV1
    | QuarterlyNoncontrollingInterestMappingDecisionV1
    | QuarterlyPreferredStockMappingDecisionV1
)
