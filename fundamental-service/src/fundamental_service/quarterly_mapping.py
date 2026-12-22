"""Source-bound quarterly mapping handoff for one retained CVR debt role.

This module stops at a typed mapping proposal.  It does not publish canonical
facts, releases, or valuation inputs.  The existing CVR selector remains the
owner of accounting semantics and refusal reasons.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import Field, model_validator

from .current_debt_mapping import (
    CurrentDebtParserSourceV1,
    select_cvr_current_debt,
)
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1
from .parser_action_contracts import ParserBuildIdentityV1
from .serialization import sha256_digest

ROLE = "current_interest_bearing_debt"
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


class QuarterlyCurrentDebtMappingRequestV1(ReleaseModel):
    """The exact two parser packages needed by the CVR current-debt selector."""

    protocol: Literal["fundamental.quarterly-current-debt-input.v1"] = (
        "fundamental.quarterly-current-debt-input.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: CurrentDebtParserSourceV1
    prior: CurrentDebtParserSourceV1

    @model_validator(mode="after")
    def current_package_is_bound(self) -> "QuarterlyCurrentDebtMappingRequestV1":
        if self.cutoff_at.tzinfo is None or self.cutoff_at.utcoffset() is None:
            raise ValueError("quarterly mapping cutoff must include a timezone")
        current = self.current
        if (
            current.accession_number != Q3_ACCESSION
            or current.period_end != Q3_PERIOD_END
            or current.raw_content_hash != Q3_RAW_CONTENT_HASH
            or current.parser_input_hash != Q3_PARSER_INPUT_HASH
            or current.parser_fact_digest != Q3_PARSER_FACT_DIGEST
            or current.validation_profile_digest
            != self.expected_validation_profile_digest
            or current.parser_build != self.expected_build
            or current.cutoff_at != self.cutoff_at
            or current.available_at > self.cutoff_at
            or current.parser_action_delivery_artifact_id
            == current.parser_result_artifact_id
            or not current.parser_action_delivery_artifact_id.startswith(
                "sec-parser-action-delivery-v2:"
            )
            or not current.parser_result_artifact_id.startswith(
                "sec-parser-action-result-v2:"
            )
            or not current.parser_action_use_artifact_id.startswith(
                "sec-parser-action-use-v2:"
            )
        ):
            raise ValueError("quarterly mapping parser package is not source-bound")
        if (
            self.prior.cik != current.cik
            or self.prior.cutoff_at != self.cutoff_at
            or self.prior.available_at > self.cutoff_at
            or self.prior.accession_number == current.accession_number
        ):
            raise ValueError("quarterly mapping prior package is not source-bound")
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
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyCurrentDebtMappingDecisionV1":
        if self.status == "approved":
            if self.reason_codes or self.mapping is None:
                raise ValueError("approved quarterly decisions require one mapping")
            if self.mapping.status != "approved" or self.mapping.confidence != "high":
                raise ValueError("approved quarterly mapping must be high confidence")
            if not self.eligible_observation_digests or not self.evidence_refs:
                raise ValueError("approved quarterly decisions require evidence")
        elif self.mapping is not None or not self.reason_codes:
            raise ValueError("abstained quarterly decisions retain reasons only")
        if self.eligible_observation_digests != tuple(
            sorted(set(self.eligible_observation_digests))
        ):
            raise ValueError("quarterly observation digests must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-current-debt-decision-v1:{sha256_digest(self)}"


def map_quarterly_current_debt(
    request: QuarterlyCurrentDebtMappingRequestV1,
) -> QuarterlyCurrentDebtMappingDecisionV1:
    """Invoke the existing source owner and wrap its typed result."""

    request_digest = sha256_digest(request)
    current = request.current
    if (
        current.accession_number != Q3_ACCESSION
        or current.period_end != Q3_PERIOD_END
        or current.raw_content_hash != Q3_RAW_CONTENT_HASH
        or current.parser_input_hash != Q3_PARSER_INPUT_HASH
        or current.parser_fact_digest != Q3_PARSER_FACT_DIGEST
        or current.validation_profile_digest
        != request.expected_validation_profile_digest
        or current.parser_build != request.expected_build
        or current.cutoff_at != request.cutoff_at
        or current.available_at > request.cutoff_at
    ):
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=request_digest,
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",),
        )
    selection = select_cvr_current_debt(request.current, request.prior)
    if selection.rules is None:
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=request_digest,
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=tuple(sorted(set(selection.reason_codes))),
        )

    selected = tuple(sorted(selection.selected, key=sha256_digest))
    if not selected:
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=request_digest,
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_EVIDENCE_MISSING",),
        )
    evidence_refs = tuple(
        sorted(
            {
                request.current.raw_content_hash,
                request.current.parser_input_hash,
                request.current.parser_report_artifact_hash,
                request.current.parser_fact_digest,
                request.current.parser_action_delivery_artifact_id,
                request.current.parser_result_artifact_id,
                request.current.parser_action_use_artifact_id,
            }
        )
    )
    mapping_evidence = (*evidence_refs, request.source_revision)
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-current-debt-" + sha256_digest(mapping_evidence),
        source_concept="computed:current_interest_bearing_debt",
        normalized_field=ROLE,
        mapping_version="quarterly-cvr-current-debt-v1",
        anchor_concept="us-gaap:OtherLiabilitiesCurrent",
        confidence="high",
        evidence_refs=mapping_evidence,
        reviewer=f"automatic:{request.evaluator_id}",
        status="approved",
        security_scope="issuer",
        accounting_rules=selection.rules,
    )
    return QuarterlyCurrentDebtMappingDecisionV1(
        request_digest=request_digest,
        source_revision=request.source_revision,
        status="approved",
        eligible_observation_digests=tuple(
            sorted(sha256_digest(fact) for fact in selected)
        ),
        evidence_refs=evidence_refs,
        mapping=mapping,
    )
