"""Source-bound quarterly mapping handoff for one retained CVR debt role.

This module stops at a typed mapping proposal.  It does not publish canonical
facts, releases, or valuation inputs.  The existing CVR selector remains the
owner of accounting semantics and refusal reasons.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Literal
from zipfile import BadZipFile, ZipFile
from zoneinfo import ZoneInfo

from pydantic import Field, TypeAdapter, model_validator

from .accounting_roles import IssuerAccountingRoleRuleSetV1
from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .artifact_evidence import read_retained_artifact, require_retained_artifact
from .contracts import SourceRecordV1, SourceRole
from .current_debt_mapping import (
    CVR_Q3_MATURITY_DATE,
    CVR_Q3_MATURITY_FACT_DIGEST,
    CVR_Q3_TOTAL_DEBT_FACT_DIGEST,
    CurrentDebtParserSourceV1,
    cvr_current_debt_parser_facts,
    select_cvr_current_debt,
)
from .q3_cash_mapping import QuarterlyCashMappingDecisionV1, map_q3_cash
from .q3_common_stock_mapping import (
    QuarterlyCommonSharesMappingDecisionV1,
    map_q3_common_shares,
)
from .q3_held_for_sale_mapping import (
    QuarterlyHeldForSaleAssetMappingDecisionV1,
    map_q3_held_for_sale_assets,
)
from .q3_asset_perimeter_mapping import (
    QuarterlyAssetPerimeterDecisionV1,
    map_q3_asset_perimeter,
)
from .q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
    map_q3_noncontrolling_interest_absence,
)
from .q3_lease_mapping import (
    Q3_LEASE_ACCESSION,
    Q3_LEASE_PERIOD_END,
    QuarterlyOperatingLeaseMappingDecisionV1,
    map_q3_operating_leases,
)
from .q3_preferred_stock_mapping import (
    Q3_PREFERRED_ACCESSION,
    Q3_PREFERRED_PERIOD_END,
    QuarterlyPreferredStockMappingDecisionV1,
    map_q3_preferred_stock,
)
from .data_releases import ArtifactRefV1, DataReleaseError, ReleaseModel
from .facts import CanonicalMappingV1
from .mapping_input_storage import MappingInputReader
from .parser_action_contracts import (
    ParserActionArtifactReferenceV1,
    ParserActionDeliveryV2,
    ParserActionInputV4,
    ParserActionUseV2,
    ParserBuildIdentityV1,
)
from .parser_action_evidence import (
    read_parser_action_result,
    require_current_parser_action_refs,
)
from .parser_action_identity import IncompleteParserClosure, ParserBuildChecks
from .replay import ArtifactRecordV1
from .sec_capture import (
    SecCaptureScopeV1,
    SecResponseReceiptV1,
    sec_response_artifact_id,
)
from .sec_source import SEC_TERMS
from .serialization import canonical_bytes, sha256_digest
from .snapshots import SnapshotError

if TYPE_CHECKING:
    from .quarterly_capital_fact_set import QuarterlyCapitalFactSetV1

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

_SOURCE_RECEIPT_ROLE = "sec-response-receipt-v1"
_SEC_EASTERN = ZoneInfo("America/New_York")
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


class QuarterlyCurrentDebtMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-current-debt-preparation.v1"] = (
        "fundamental.quarterly-current-debt-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1
    prior: QuarterlyParserEvidencePackageV1 | None = None

    @model_validator(mode="after")
    def request_is_bound(self) -> QuarterlyCurrentDebtMappingPreparationRequestV1:
        if self.current.cutoff_at != self.cutoff_at or (
            self.prior is not None and self.prior.cutoff_at != self.cutoff_at
        ):
            raise ValueError("quarterly parser package cutoff differs")
        if self.current.accession_number != Q3_ACCESSION:
            raise ValueError("quarterly parser package differs")
        if (
            self.prior is not None
            and self.prior.accession_number != "0000019871-26-000022"
        ):
            raise ValueError("quarterly prior parser package differs")
        if (
            self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly parser package build/profile differs")
        if self.prior is not None and (
            self.prior.validation_profile_digest
            != self.expected_validation_profile_digest
        ):
            raise ValueError("quarterly prior parser profile differs")
        return self


class QuarterlyCashMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-cash-preparation.v1"] = (
        "fundamental.quarterly-cash-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(self) -> QuarterlyCashMappingPreparationRequestV1:
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly cash parser package cutoff differs")
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly cash parser package build/profile differs")
        return self


class QuarterlyPreferredStockMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-preferred-stock-preparation.v1"] = (
        "fundamental.quarterly-preferred-stock-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(self) -> "QuarterlyPreferredStockMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly preferred-stock parser package cutoff differs")
        if (
            self.current.accession_number != Q3_PREFERRED_ACCESSION
            or self.current.period_end != Q3_PREFERRED_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError(
                "quarterly preferred-stock parser package build/profile differs"
            )
        return self


class QuarterlyCommonSharesMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-common-shares-preparation.v1"] = (
        "fundamental.quarterly-common-shares-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    expected_security_id: str = Field(pattern=r"^[A-Z0-9.\-]{1,32}$")
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(
        self,
    ) -> "QuarterlyCommonSharesMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly common-share parser package cutoff differs")
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError(
                "quarterly common-share parser package build/profile differs"
            )
        return self


class QuarterlyOperatingLeaseMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-operating-lease-preparation.v1"] = (
        "fundamental.quarterly-operating-lease-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(self) -> "QuarterlyOperatingLeaseMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly lease parser package cutoff differs")
        if (
            self.current.accession_number != Q3_LEASE_ACCESSION
            or self.current.period_end != Q3_LEASE_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly lease parser package build/profile differs")
        return self


class QuarterlyHeldForSaleAssetMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-held-for-sale-preparation.v1"] = (
        "fundamental.quarterly-held-for-sale-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(
        self,
    ) -> "QuarterlyHeldForSaleAssetMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly held-for-sale parser package cutoff differs")
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError(
                "quarterly held-for-sale parser package build/profile differs"
            )
        return self


class QuarterlyAssetPerimeterMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-asset-perimeter-preparation.v1"] = (
        "fundamental.quarterly-asset-perimeter-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(self) -> "QuarterlyAssetPerimeterMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly asset-perimeter parser package cutoff differs")
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly asset-perimeter parser package differs")
        return self


class QuarterlyNoncontrollingInterestMappingPreparationRequestV1(ReleaseModel):
    protocol: Literal["fundamental.quarterly-nci-preparation.v1"] = (
        "fundamental.quarterly-nci-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1

    @model_validator(mode="after")
    def request_is_bound(
        self,
    ) -> "QuarterlyNoncontrollingInterestMappingPreparationRequestV1":
        if self.current.cutoff_at != self.cutoff_at:
            raise ValueError("quarterly NCI parser package cutoff differs")
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly NCI parser package build/profile differs")
        return self


class QuarterlyCurrentDebtMappingRequestV1(ReleaseModel):
    """The current CVR parser package and optional prior-period context."""

    protocol: Literal["fundamental.quarterly-current-debt-input.v1"] = (
        "fundamental.quarterly-current-debt-input.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    cutoff_at: datetime
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: CurrentDebtParserSourceV1
    prior: CurrentDebtParserSourceV1 | None = None

    @model_validator(mode="after")
    def current_package_is_bound(self) -> QuarterlyCurrentDebtMappingRequestV1:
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
        if self.prior is not None and (
            self.prior.cik != current.cik
            or self.prior.cutoff_at != self.cutoff_at
            or self.prior.available_at > self.cutoff_at
            or self.prior.accession_number == current.accession_number
        ):
            raise ValueError("quarterly mapping prior package is not source-bound")
        return self


def _read_content(
    content_hash: str, *, media_type: str, artifacts: MappingInputReader
) -> bytes:
    reader = getattr(artifacts, "read_content", None)
    if not callable(reader):
        raise SnapshotError(
            "SOURCE_CONTENT_STORE_UNAVAILABLE",
            "the Service source content store is unavailable",
        )
    raw = reader(content_hash, media_type=media_type)
    if hashlib.sha256(raw).hexdigest() != content_hash:
        raise ValueError("SOURCE_CONTENT_HASH_MISMATCH")
    return raw


def _read_receipt(
    ref: QuarterlySourceReceiptRefV1, *, artifacts: MappingInputReader
) -> tuple[SecResponseReceiptV1, bytes]:
    record = require_retained_artifact(artifacts, ref.receipt_ref)
    raw = read_retained_artifact(artifacts, ref.receipt_ref)
    if hashlib.sha256(raw).hexdigest() != ref.receipt_ref.content_hash:
        raise ValueError("quarterly SEC receipt bytes changed")
    receipt = SecResponseReceiptV1.model_validate_json(raw)
    content = _read_content(
        receipt.content_hash, media_type=receipt.media_type, artifacts=artifacts
    )
    if (
        record.content_hash != ref.receipt_ref.content_hash
        or record.dependency_hashes != (receipt.content_hash,)
        or not isinstance(receipt.scope, SecCaptureScopeV1)
        or receipt.http_status != 200
        or raw != canonical_bytes(receipt)
        or len(content) != receipt.received_size
    ):
        raise ValueError("quarterly SEC receipt record changed")
    if ref.receipt_ref.artifact_id != sec_response_artifact_id(
        receipt.scope, receipt.uri
    ):
        raise ValueError("quarterly SEC receipt identity differs")
    return receipt, content


def _single_submission_header_value(header: str, label: str) -> str:
    matches = re.findall(r"(?m)^\s*" + re.escape(label) + r":[ \t]*([^\r\n]+)$", header)
    if len(matches) != 1:
        raise ValueError("quarterly submission header is ambiguous")
    return matches[0].strip()


def _accepted_at_from_submission(
    submission: bytes, *, package: QuarterlyParserEvidencePackageV1
) -> datetime:
    prefix = submission[: 256 * 1024].decode("latin-1")
    match = re.match(
        r"<SEC-DOCUMENT>([0-9]{10}-[0-9]{2}-[0-9]{6})\.txt : [0-9]{8}\r?\n"
        r"<SEC-HEADER>\1\.hdr\.sgml : [0-9]{8}\r?\n"
        r"(.*?)</SEC-HEADER>",
        prefix,
        re.DOTALL,
    )
    if match is None:
        raise ValueError("quarterly SEC submission header is unavailable")
    header = match.group(2)
    if (
        match.group(1) != package.accession_number
        or _single_submission_header_value(header, "ACCESSION NUMBER")
        != package.accession_number
        or _single_submission_header_value(header, "CONFORMED SUBMISSION TYPE")
        != package.form
        or _single_submission_header_value(header, "CONFORMED PERIOD OF REPORT")
        != package.period_end.strftime("%Y%m%d")
    ):
        raise ValueError("quarterly SEC submission identity differs")
    values = re.findall(r"(?m)^<ACCEPTANCE-DATETIME>([0-9]{14})\r?$", header)
    if len(values) != 1:
        raise ValueError("quarterly SEC acceptance timestamp is ambiguous")
    local = datetime.strptime(values[0], "%Y%m%d%H%M%S")
    accepted = local.replace(tzinfo=_SEC_EASTERN)
    if (
        accepted.utcoffset() != accepted.replace(fold=1).utcoffset()
        or accepted.astimezone(UTC).astimezone(_SEC_EASTERN).replace(tzinfo=None)
        != local
    ):
        raise ValueError("quarterly SEC acceptance time is ambiguous")
    return accepted.astimezone(UTC)


def _verify_source_receipts(
    package: QuarterlyParserEvidencePackageV1,
    *,
    request: ParserActionInputV4,
    artifacts: MappingInputReader,
) -> dict[str, SecResponseReceiptV1]:
    pairs = {
        ref.source_id: _read_receipt(ref, artifacts=artifacts)
        for ref in package.source_receipt_refs
    }
    receipts: dict[str, SecResponseReceiptV1] = {
        source_id: pair[0] for source_id, pair in pairs.items()
    }
    source_bytes = {source_id: pair[1] for source_id, pair in pairs.items()}
    scope = SecCaptureScopeV1(
        cik=package.cik,
        accession_number=package.accession_number,
        valuation_timestamp=package.cutoff_at,
        source_profile=package.source_profile,
    )
    accession_path = package.accession_number.replace("-", "")
    base_uri = (
        f"https://www.sec.gov/Archives/edgar/data/{int(package.cik)}/{accession_path}/"
    )
    expected_uris = {
        "sec-filing-index": base_uri + "index.json",
        "sec-filing-submission": base_uri + package.accession_number + ".txt",
        "sec-filing": base_uri + package.primary_document,
        "sec-filing-archive": base_uri + package.accession_number + "-xbrl.zip",
    }
    for source_id, receipt in receipts.items():
        if receipt.scope != scope:
            raise ValueError("quarterly source receipt scope differs")
        if source_id == "sec-taxonomy":
            if receipt.uri != expected_uris["sec-filing-archive"]:
                raise ValueError("quarterly taxonomy receipt must bind its archive")
            continue
        if receipt.uri != expected_uris[source_id]:
            raise ValueError("quarterly source receipt URI differs")
        source_ref = next(
            ref for ref in package.source_receipt_refs if ref.source_id == source_id
        )
        if source_ref.source_content_hash != receipt.content_hash:
            raise ValueError("quarterly source content hash differs")

    primary = receipts["sec-filing"]
    submission = receipts["sec-filing-submission"]
    archive = receipts["sec-filing-archive"]
    taxonomy_ref = next(
        ref for ref in package.source_receipt_refs if ref.source_id == "sec-taxonomy"
    )
    if (
        primary.content_hash != package.raw_content_hash
        or package.captured_at != submission.captured_at
        or package.captured_at < primary.captured_at
        or taxonomy_ref.member_name != package.primary_document.replace(".htm", ".xsd")
    ):
        raise ValueError("quarterly primary/archive receipt identity differs")

    index = json.loads(source_bytes["sec-filing-index"])
    items = index.get("directory", {}).get("item") if isinstance(index, dict) else None
    if (
        not isinstance(items, list)
        or sum(
            item.get("name") == package.primary_document
            for item in items
            if isinstance(item, dict)
        )
        != 1
    ):
        raise ValueError("quarterly filing index does not uniquely bind primary")

    accepted_at = _accepted_at_from_submission(
        source_bytes["sec-filing-submission"], package=package
    )
    if (
        accepted_at != package.accepted_at
        or package.available_at != accepted_at
        or submission.captured_at < accepted_at
    ):
        raise ValueError("quarterly SEC accepted/available timestamps differ")

    try:
        with ZipFile(io.BytesIO(source_bytes["sec-filing-archive"])) as archive_zip:
            normalized_primary = archive_zip.read(package.primary_document)
            taxonomy_bytes = archive_zip.read(taxonomy_ref.member_name or "")
    except (BadZipFile, KeyError, OSError) as error:
        raise ValueError("quarterly archive member is unavailable") from error
    if (
        hashlib.sha256(normalized_primary).hexdigest() != package.parser_input_hash
        or hashlib.sha256(taxonomy_bytes).hexdigest()
        != taxonomy_ref.source_content_hash
        or hashlib.sha256(source_bytes["sec-filing"]).hexdigest()
        != package.raw_content_hash
    ):
        raise ValueError("quarterly source bytes differ from parser identity")

    filing = request.filing
    if (
        filing.cik != package.cik
        or filing.accession_number != package.accession_number
        or filing.form != package.form
        or filing.primary_document != package.primary_document
    ):
        raise ValueError("quarterly parser filing identity differs")
    source_bindings = {source.source_id: source for source in filing.sources}
    for source_id, receipt in receipts.items():
        if source_id == "sec-taxonomy":
            continue
        binding = source_bindings.get(source_id)
        if (
            binding is None
            or binding.accession_number != package.accession_number
            or binding.uri != receipt.uri
            or binding.content_hash != receipt.content_hash
        ):
            raise ValueError("quarterly parser source binding differs")
    taxonomy_binding = source_bindings.get("sec-taxonomy")
    if (
        taxonomy_binding is None
        or taxonomy_binding.accession_number != package.accession_number
        or taxonomy_binding.uri
        != archive.uri + "#member=" + (taxonomy_ref.member_name or "")
        or taxonomy_binding.content_hash != taxonomy_ref.source_content_hash
    ):
        raise ValueError("quarterly parser taxonomy binding differs")
    files = dict(request.files)
    if (
        files.get(package.primary_document) != package.parser_input_hash
        or files.get(taxonomy_ref.member_name or "") != taxonomy_ref.source_content_hash
    ):
        raise ValueError("quarterly parser file bytes differ")
    return receipts


def _read_action_artifact(
    ref: ParserActionArtifactReferenceV1, *, artifacts: MappingInputReader
) -> tuple[ArtifactRecordV1, bytes]:
    retained_ref = ArtifactRefV1(
        artifact_id=ref.artifact_id,
        content_hash=ref.content_hash,
        media_type=ref.media_type,
        role=ref.role,
    )
    record = require_retained_artifact(artifacts, retained_ref)
    raw = read_retained_artifact(artifacts, retained_ref)
    if hashlib.sha256(raw).hexdigest() != ref.content_hash:
        raise ValueError("quarterly parser action bytes changed")
    return record, raw


@dataclass(frozen=True)
class _QuarterlyPackageRead:
    report: ArelleParseReportV1
    result_ref: ParserActionArtifactReferenceV1
    delivery_ref: ParserActionArtifactReferenceV1
    use_ref: ParserActionArtifactReferenceV1
    receipts: dict[str, SecResponseReceiptV1]


def _package_artifact_ids(package: QuarterlyParserEvidencePackageV1) -> tuple[str, ...]:
    return tuple(
        sorted(
            {ref.receipt_ref.artifact_id for ref in package.source_receipt_refs}
            | {ref.artifact_id for ref in package.parser_action_refs}
        )
    )


def _package_content_hashes(
    package: QuarterlyParserEvidencePackageV1,
) -> tuple[str, ...]:
    return tuple(
        sorted(
            {
                digest
                for ref in package.source_receipt_refs
                for digest in (ref.receipt_ref.content_hash, ref.source_content_hash)
            }
            | {ref.content_hash for ref in package.parser_action_refs}
        )
    )


def _read_quarterly_package(
    package: QuarterlyParserEvidencePackageV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks,
) -> _QuarterlyPackageRead:
    action_refs = tuple(package.parser_action_refs)
    result_ref = next(
        ref for ref in action_refs if ref.role == "sec-parser-action-result-v2"
    )
    report_ref = next(
        ref for ref in action_refs if ref.role == "sec-parser-action-report-v1"
    )
    delivery_ref = next(
        ref for ref in action_refs if ref.role == "sec-parser-action-delivery-v2"
    )
    use_ref = next(ref for ref in action_refs if ref.role == "sec-parser-action-use-v2")
    if package.accession_number == Q3_ACCESSION:
        require_current_parser_action_refs(
            tuple(
                ArtifactRefV1(
                    artifact_id=ref.artifact_id,
                    content_hash=ref.content_hash,
                    media_type=ref.media_type,
                    role=ref.role,
                )
                for ref in action_refs
            ),
            artifacts=artifacts,
            build_checks=build_checks,
        )
    report, result, result_record = read_parser_action_result(
        result_ref.artifact_id, artifacts=artifacts
    )
    if (
        not isinstance(result.request, ParserActionInputV4)
        or result.artifact_id != result_ref.artifact_id
        or result_record.content_hash != result_ref.content_hash
        or result.report_content_hash != package.parser_report_artifact_hash
        or report_ref.content_hash != package.parser_report_artifact_hash
        or report_ref.artifact_id
        != f"sec-parser-action-report-v1:{package.parser_report_artifact_hash}"
    ):
        raise ValueError("quarterly parser report identity differs")
    _, report_raw = _read_action_artifact(report_ref, artifacts=artifacts)
    if hashlib.sha256(report_raw).hexdigest() != package.parser_report_artifact_hash:
        raise ValueError("quarterly parser report bytes changed")
    if (
        report.validation_profile_digest != package.validation_profile_digest
        or report.parser_version != package.parser_version
        or fact_semantic_digest(report) != package.parser_fact_digest
    ):
        raise ValueError("quarterly parser report profile/facts differ")
    request = result.request
    if (
        request.source_content_hash != package.parser_input_hash
        or request.build != package.parser_build
        or result_record.dependency_hashes
        != tuple(sorted({request.digest, result.report_content_hash}))
    ):
        raise ValueError("quarterly parser action build/input differs")
    _, delivery_raw = _read_action_artifact(delivery_ref, artifacts=artifacts)
    _, use_raw = _read_action_artifact(use_ref, artifacts=artifacts)
    delivery = ParserActionDeliveryV2.model_validate_json(delivery_raw)
    use = ParserActionUseV2.model_validate_json(use_raw)
    if delivery_raw != canonical_bytes(delivery) or use_raw != canonical_bytes(use):
        raise ValueError("quarterly parser delivery/use bytes are not canonical")
    delivery_digest = sha256_digest(delivery)
    delivery_dependencies = tuple(
        sorted({request.digest, result.report_content_hash, sha256_digest(result)})
    )
    use_dependencies = tuple(
        sorted(
            {
                request.digest,
                result.report_content_hash,
                sha256_digest(result),
                delivery_digest,
            }
        )
    )
    delivery_record = artifacts.get(delivery_ref.artifact_id)
    use_record = artifacts.get(use_ref.artifact_id)
    if (
        delivery_ref.artifact_id != f"sec-parser-action-delivery-v2:{delivery_digest}"
        or delivery_record.dependency_hashes != delivery_dependencies
        or delivery.action_key != request.digest
        or delivery.result_artifact_id != result_ref.artifact_id
        or delivery.report_content_hash != result.report_content_hash
        or delivery.build != package.parser_build
        or use_ref.artifact_id != f"sec-parser-action-use-v2:{sha256_digest(use)}"
        or use_record.dependency_hashes != use_dependencies
        or use.action_key != request.digest
        or use.result_artifact_id != result_ref.artifact_id
        or use.report_content_hash != result.report_content_hash
        or use.delivery_revision != delivery.delivery_revision
        or use.delivery_binding_digest != delivery_digest
        or use.build != package.parser_build
    ):
        raise ValueError("quarterly parser delivery/use differs")
    receipts = _verify_source_receipts(package, request=request, artifacts=artifacts)
    return _QuarterlyPackageRead(
        report=report,
        result_ref=result_ref,
        delivery_ref=delivery_ref,
        use_ref=use_ref,
        receipts=receipts,
    )


def _quarterly_package_failure_code(error: Exception) -> str:
    code = getattr(error, "code", None)
    if isinstance(error, IncompleteParserClosure):
        return "PARSER_BUILD_IDENTITY_UNAVAILABLE"
    if code in {None, "ARTIFACT_NOT_FOUND", "ARTIFACT_BYTES_UNAVAILABLE"}:
        return "PARSER_ACTION_EVIDENCE_INVALID"
    return code if isinstance(code, str) else "PARSER_ACTION_EVIDENCE_INVALID"


def _package_to_source(
    package: QuarterlyParserEvidencePackageV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks,
) -> CurrentDebtParserSourceV1:
    checked = _read_quarterly_package(
        package, artifacts=artifacts, build_checks=build_checks
    )
    primary = checked.receipts["sec-filing"]
    return CurrentDebtParserSourceV1(
        cik=package.cik,
        accession_number=package.accession_number,
        form=package.form,
        primary_document=package.primary_document,
        uri=primary.uri,
        raw_content_hash=package.raw_content_hash,
        parser_input_hash=package.parser_input_hash,
        parser_report_artifact_hash=package.parser_report_artifact_hash,
        parser_action_delivery_artifact_id=checked.delivery_ref.artifact_id,
        parser_result_artifact_id=checked.result_ref.artifact_id,
        parser_action_use_artifact_id=checked.use_ref.artifact_id,
        parser_fact_digest=package.parser_fact_digest,
        parser_version=package.parser_version,
        parser_build=package.parser_build,
        validation_profile_digest=package.validation_profile_digest,
        available_at=package.available_at,
        captured_at=package.captured_at,
        cutoff_at=package.cutoff_at,
        period_end=package.period_end,
        facts=cvr_current_debt_parser_facts(
            package.accession_number, checked.report.facts
        ),
    )


def prepare_quarterly_current_debt(
    request: QuarterlyCurrentDebtMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyCurrentDebtMappingDecisionV1:
    """Resolve persisted parser evidence before invoking the accounting owner."""
    packages = tuple(
        package for package in (request.prior, request.current) if package is not None
    )
    declared_artifact_ids = tuple(
        sorted(
            {
                ref.receipt_ref.artifact_id
                for package in packages
                for ref in package.source_receipt_refs
            }
            | {
                ref.artifact_id
                for package in packages
                for ref in package.parser_action_refs
            }
        )
    )
    declared_content_hashes = tuple(
        sorted(
            {
                digest
                for package in packages
                for ref in package.source_receipt_refs
                for digest in (ref.receipt_ref.content_hash, ref.source_content_hash)
            }
            | {
                ref.content_hash
                for package in packages
                for ref in package.parser_action_refs
            }
        )
    )
    try:
        checks = build_checks or ParserBuildChecks()
        current = _package_to_source(
            request.current, artifacts=artifacts, build_checks=checks
        )
        prior = (
            _package_to_source(request.prior, artifacts=artifacts, build_checks=checks)
            if request.prior is not None
            else None
        )
        source_artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for package in packages
                    for ref in package.source_receipt_refs
                }
                | {
                    ref.artifact_id
                    for package in packages
                    for ref in package.parser_action_refs
                }
            )
        )
        source_content_hashes = tuple(
            sorted(
                {
                    digest
                    for package in packages
                    for ref in package.source_receipt_refs
                    for digest in (
                        ref.receipt_ref.content_hash,
                        ref.source_content_hash,
                    )
                }
            )
        )
        decision = map_quarterly_current_debt(
            QuarterlyCurrentDebtMappingRequestV1(
                source_revision=request.source_revision,
                evaluator_id=request.evaluator_id,
                cutoff_at=request.cutoff_at,
                expected_build=request.expected_build,
                expected_validation_profile_digest=request.expected_validation_profile_digest,
                current=current,
                prior=prior,
            ),
            source_artifact_ids=source_artifact_ids,
            source_content_hashes=source_content_hashes,
        )
        return decision.model_copy(
            update={
                "source_evidence": packages,
                "source_evidence_status": "verified",
                "artifact_ids": tuple(
                    sorted(set(decision.artifact_ids) | set(declared_artifact_ids))
                ),
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
            source_evidence=packages,
            source_evidence_status="declared",
        )


def prepare_quarterly_cash(
    request: QuarterlyCashMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyCashMappingDecisionV1:
    """Resolve one persisted parser package before invoking the cash owner."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        return map_q3_cash(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyCashMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_preferred_stock(
    request: QuarterlyPreferredStockMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyPreferredStockMappingDecisionV1:
    """Resolve one persisted parser package before invoking the preferred-share owner."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        return map_q3_preferred_stock(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyPreferredStockMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_noncontrolling_interest(
    request: QuarterlyNoncontrollingInterestMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyNoncontrollingInterestMappingDecisionV1:
    """Resolve retained Q3 inputs before invoking the registered NCI owner."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        decision = map_q3_noncontrolling_interest_absence(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
        return decision.model_copy(
            update={
                "artifact_ids": tuple(
                    sorted(set(decision.artifact_ids) | set(declared_artifact_ids))
                ),
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyNoncontrollingInterestMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_common_shares(
    request: QuarterlyCommonSharesMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyCommonSharesMappingDecisionV1:
    """Resolve the current parser package before invoking the share owner."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        decision = map_q3_common_shares(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            expected_security_id=request.expected_security_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
        return decision.model_copy(
            update={
                "artifact_ids": declared_artifact_ids,
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyCommonSharesMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_operating_leases(
    request: QuarterlyOperatingLeaseMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyOperatingLeaseMappingDecisionV1:
    """Resolve the pinned parser package before invoking the lease owner."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        decision = map_q3_operating_leases(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
        return decision.model_copy(
            update={
                "artifact_ids": tuple(
                    sorted(set(decision.artifact_ids) | set(declared_artifact_ids))
                ),
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyOperatingLeaseMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_held_for_sale_assets(
    request: QuarterlyHeldForSaleAssetMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyHeldForSaleAssetMappingDecisionV1:
    """Resolve the pinned parser package before mapping one held-for-sale row."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        decision = map_q3_held_for_sale_assets(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
        return decision.model_copy(
            update={
                "artifact_ids": tuple(
                    sorted(set(decision.artifact_ids) | set(declared_artifact_ids))
                ),
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyHeldForSaleAssetMappingDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


def prepare_quarterly_asset_perimeter(
    request: QuarterlyAssetPerimeterMappingPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyAssetPerimeterDecisionV1:
    """Resolve the pinned parser package before classifying Q3 asset rows."""
    package = request.current
    declared_artifact_ids = _package_artifact_ids(package)
    declared_content_hashes = _package_content_hashes(package)
    try:
        checked = _read_quarterly_package(
            package,
            artifacts=artifacts,
            build_checks=build_checks or ParserBuildChecks(),
        )
        decision = map_q3_asset_perimeter(
            checked.report,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            report_artifact_hash=package.parser_report_artifact_hash,
            available_at=package.available_at,
            cutoff_at=request.cutoff_at,
            artifact_ids=declared_artifact_ids,
        )
        return decision.model_copy(
            update={
                "artifact_ids": tuple(
                    sorted(set(decision.artifact_ids) | set(declared_artifact_ids))
                ),
                "evidence_refs": tuple(
                    sorted(set(decision.evidence_refs) | set(declared_content_hashes))
                ),
            }
        )
    except (ValueError, DataReleaseError, SnapshotError, OSError) as error:
        return QuarterlyAssetPerimeterDecisionV1(
            request_digest=sha256_digest(request),
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=(_quarterly_package_failure_code(error),),
            perimeter_status="unresolved",
            issuer_id=package.cik,
            accession_number=package.accession_number,
            raw_content_hash=package.raw_content_hash,
            parser_input_hash=package.parser_input_hash,
            parser_fact_digest=package.parser_fact_digest,
            parser_report_artifact_hash=package.parser_report_artifact_hash,
            cutoff_at=request.cutoff_at,
            period_end=package.period_end,
            evidence_refs=declared_content_hashes,
            artifact_ids=declared_artifact_ids,
        )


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


def map_quarterly_current_debt(
    request: QuarterlyCurrentDebtMappingRequestV1,
    *,
    source_artifact_ids: tuple[str, ...] = (),
    source_content_hashes: tuple[str, ...] = (),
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
    if (
        selection.long_term_rules is None
        or selection.maturity_date is None
        or selection.maturity_fact_digest is None
    ):
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=request_digest,
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_EVIDENCE_MISSING",),
        )

    selected = tuple(sorted(selection.selected, key=sha256_digest))
    if not selected:
        return QuarterlyCurrentDebtMappingDecisionV1(
            request_digest=request_digest,
            source_revision=request.source_revision,
            status="abstain",
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_EVIDENCE_MISSING",),
        )
    source_packages = (
        (request.current,)
        if request.prior is None
        else (request.prior, request.current)
    )
    evidence_ref_set = {
        digest
        for package in source_packages
        for digest in (
            package.raw_content_hash,
            package.parser_input_hash,
            package.parser_report_artifact_hash,
            package.parser_fact_digest,
        )
    } | set(source_content_hashes)
    evidence_ref_set.update(selection.rules.periods[0].source_references())
    evidence_ref_set.update(selection.long_term_rules.periods[0].source_references())
    evidence_ref_set.add(selection.maturity_fact_digest)
    evidence_refs = tuple(sorted(evidence_ref_set))
    artifact_ids = tuple(
        sorted(
            {
                artifact_id
                for package in source_packages
                for artifact_id in (
                    package.parser_action_delivery_artifact_id,
                    package.parser_result_artifact_id,
                    package.parser_action_use_artifact_id,
                )
            }
            | {
                *source_artifact_ids,
            }
        )
    )
    mapping_evidence = (*evidence_refs, *artifact_ids, request.source_revision)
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
    long_term_mapping_evidence = tuple(
        sorted(
            {
                *evidence_refs,
                *artifact_ids,
                request.source_revision,
                selection.maturity_fact_digest,
            }
        )
    )
    long_term_mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-cvr-long-term-debt-"
        + sha256_digest(long_term_mapping_evidence),
        source_concept="computed:long_term_interest_bearing_debt",
        normalized_field="long_term_interest_bearing_debt",
        mapping_version="quarterly-cvr-long-term-debt-absence-v1",
        anchor_concept="us-gaap:DebtInstrumentMaturityDate",
        confidence="high",
        evidence_refs=long_term_mapping_evidence,
        reviewer=f"automatic:{request.evaluator_id}",
        status="approved",
        security_scope="issuer",
        accounting_rules=selection.long_term_rules,
    )
    return QuarterlyCurrentDebtMappingDecisionV1(
        request_digest=request_digest,
        source_revision=request.source_revision,
        status="approved",
        eligible_observation_digests=tuple(
            sorted(sha256_digest(fact) for fact in selected)
        ),
        evidence_refs=evidence_refs,
        artifact_ids=artifact_ids,
        mapping=mapping,
        long_term_mapping=long_term_mapping,
        long_term_debt_value=Decimal(0),
        long_term_debt_maturity_date=selection.maturity_date,
        long_term_debt_maturity_fact_digest=selection.maturity_fact_digest,
    )


class QuarterlyCapitalFactSetPreparationRequestV1(ReleaseModel):
    """A retained Q3 parser package and its persisted owner decisions."""

    protocol: Literal["fundamental.quarterly-capital-fact-set-preparation.v1"] = (
        "fundamental.quarterly-capital-fact-set-preparation.v1"
    )
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    expected_security_id: str = Field(pattern=r"^[A-Z0-9.\-]{1,32}$")
    expected_build: ParserBuildIdentityV1
    expected_validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    current: QuarterlyParserEvidencePackageV1
    mapping_decision_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    asset_perimeter_decision_ref: ArtifactRefV1 | None = None

    @model_validator(mode="after")
    def request_is_bound(self) -> "QuarterlyCapitalFactSetPreparationRequestV1":
        if (
            self.current.accession_number != Q3_ACCESSION
            or self.current.period_end != Q3_PERIOD_END
            or self.current.validation_profile_digest
            != self.expected_validation_profile_digest
            or self.current.parser_build != self.expected_build
        ):
            raise ValueError("quarterly capital fact-set source package differs")
        refs = self.mapping_decision_refs
        if any(ref.role != "quarterly-mapping-decision-v1" for ref in refs) or len(
            {ref.artifact_id for ref in refs}
        ) != len(refs):
            raise ValueError(
                "quarterly fact-set refs must identify unique mapping decisions"
            )
        if self.asset_perimeter_decision_ref is not None and (
            self.asset_perimeter_decision_ref.role != "quarterly-mapping-decision-v1"
            or self.asset_perimeter_decision_ref.artifact_id
            in {ref.artifact_id for ref in refs}
        ):
            raise ValueError(
                "asset-perimeter ref must identify a distinct mapping decision"
            )
        return self


QuarterlyMappingDecisionArtifactV1 = (
    QuarterlyCashMappingDecisionV1
    | QuarterlyCommonSharesMappingDecisionV1
    | QuarterlyCurrentDebtMappingDecisionV1
    | QuarterlyHeldForSaleAssetMappingDecisionV1
    | QuarterlyOperatingLeaseMappingDecisionV1
    | QuarterlyNoncontrollingInterestMappingDecisionV1
    | QuarterlyPreferredStockMappingDecisionV1
)


def prepare_quarterly_capital_fact_set(
    request: QuarterlyCapitalFactSetPreparationRequestV1,
    *,
    artifacts: MappingInputReader,
    build_checks: ParserBuildChecks | None = None,
) -> QuarterlyCapitalFactSetV1:
    """Verify retained package/decision artifacts before rebuilding candidates."""
    from .quarterly_capital_fact_set import (
        build_quarterly_capital_fact_set,
    )

    checked = _read_quarterly_package(
        request.current,
        artifacts=artifacts,
        build_checks=build_checks or ParserBuildChecks(),
    )
    adapter = TypeAdapter(QuarterlyMappingDecisionArtifactV1)
    decisions: list[QuarterlyMappingDecisionArtifactV1] = []
    for ref in request.mapping_decision_refs:
        record = require_retained_artifact(artifacts, ref)
        raw = read_retained_artifact(artifacts, ref)
        decision = adapter.validate_json(raw)
        if (
            record.content_hash != ref.content_hash
            or canonical_bytes(decision) != raw
            or decision.artifact_id != ref.artifact_id
            or decision.source_revision != request.source_revision
        ):
            raise SnapshotError(
                "QUARTERLY_MAPPING_DECISION_IDENTITY_MISMATCH",
                "retained quarterly mapping decision does not match its artifact reference",
            )
        decisions.append(decision)

    asset_perimeter = None
    asset_perimeter_ref = request.asset_perimeter_decision_ref
    if asset_perimeter_ref is not None:
        record = require_retained_artifact(artifacts, asset_perimeter_ref)
        raw = read_retained_artifact(artifacts, asset_perimeter_ref)
        asset_perimeter = QuarterlyAssetPerimeterDecisionV1.model_validate_json(raw)
        if (
            record.content_hash != asset_perimeter_ref.content_hash
            or canonical_bytes(asset_perimeter) != raw
            or asset_perimeter.artifact_id != asset_perimeter_ref.artifact_id
            or asset_perimeter.source_revision != request.source_revision
        ):
            raise SnapshotError(
                "QUARTERLY_ASSET_PERIMETER_DECISION_IDENTITY_MISMATCH",
                "retained asset-perimeter decision does not match its artifact reference",
            )

    primary = checked.receipts["sec-filing"]
    source = SourceRecordV1(
        source_id="sec-filing",
        uri=primary.uri,
        role=SourceRole.FILING,
        available_at=request.current.available_at,
        captured_at=primary.captured_at,
        publication_at=request.current.accepted_at,
        http_status=primary.http_status,
        media_type=primary.media_type,
        terms_reference=SEC_TERMS,
        content_hash=primary.content_hash,
        parser_input_hash=request.current.parser_input_hash,
        parser_version=request.current.parser_version,
        accession_number=request.current.accession_number,
        form=request.current.form,
        filing_date=request.current.accepted_at.date(),
        filed_at=request.current.accepted_at,
        filing_version="original",
        declared_size=primary.declared_size,
        received_size=primary.received_size,
        response_headers=primary.response_headers,
    )
    return build_quarterly_capital_fact_set(
        issuer_id=request.current.cik,
        security_id=request.expected_security_id,
        currency="USD",
        source=source,
        report=checked.report,
        parser_report_artifact_hash=request.current.parser_report_artifact_hash,
        decisions=tuple(decisions),
        valuation_timestamp=request.current.cutoff_at,
        asset_perimeter=asset_perimeter,
    )
