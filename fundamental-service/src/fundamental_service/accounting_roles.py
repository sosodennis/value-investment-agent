"""Source-bound accounting classifications; no valuation or approval policy."""

from __future__ import annotations

import hashlib
from datetime import date, datetime, timedelta
from decimal import (
    Context,
    Decimal,
    DecimalException,
    InvalidOperation,
    localcontext,
    ROUND_HALF_EVEN,
)
from html.parser import HTMLParser
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .parser_output_contracts import ParsedXbrlFactV1
from .parser_action_contracts import ParserBuildIdentityV1
from .award_disclosures import (
    AWARD_DISCLOSURE_ROLES,
    AWARD_DISCLOSURE_SCOPE,
    matches_award_disclosure,
)
from .serialization import sha256_digest


class AccountingRoleError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class RoleModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _VisibleAccountingText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def visible_accounting_text(value: str) -> str:
    """Project a parser text-block value to its visible disclosure text."""
    parser = _VisibleAccountingText()
    parser.feed(value)
    return " ".join("".join(parser.parts).split())


class AccountingPeriodV1(RoleModel):
    period_start: date | None = None
    period_end: date
    instant: bool = False

    @model_validator(mode="after")
    def period_shape(self) -> AccountingPeriodV1:
        if self.instant == (self.period_start is not None):
            raise ValueError("accounting period must be one instant or one duration")
        if self.period_start is not None and self.period_start > self.period_end:
            raise ValueError("accounting duration is reversed")
        return self


class DerivativeClassificationPassageV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    exact_quote: str = Field(min_length=16, max_length=65536)


class AccruedInterestSwapExclusionV1(RoleModel):
    dimensions: tuple[tuple[str, str], ...] = Field(min_length=2, max_length=3)
    accrued_base_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    noncurrent_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    classification_passage: DerivativeClassificationPassageV1

    @model_validator(mode="after")
    def supported_dimensions(self) -> AccruedInterestSwapExclusionV1:
        axes = dict(self.dimensions)
        required = {
            "us-gaap:BalanceSheetLocationAxis",
            "us-gaap:DerivativeInstrumentRiskAxis",
        }
        if (
            len(axes) != len(self.dimensions)
            or self.dimensions != tuple(sorted(self.dimensions))
            or not required <= axes.keys()
            or axes.keys() - required - {"us-gaap:DerivativeByNatureAxis"}
            or axes["us-gaap:DerivativeInstrumentRiskAxis"]
            != "us-gaap:InterestRateSwapMember"
            or any(not member.strip() for member in axes.values())
        ):
            raise ValueError(
                "swap exclusion requires exact supported source dimensions"
            )
        return self


class DiscontinuedDepreciationPassageV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    exact_quote: str = Field(min_length=16, max_length=65536)


class DiscontinuedDepreciationExclusionV1(RoleModel):
    dimensions: tuple[tuple[str, str], ...] = Field(min_length=1, max_length=2)
    consolidated_base_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    classification_passage: DiscontinuedDepreciationPassageV1

    @model_validator(mode="after")
    def supported_dimensions(self) -> DiscontinuedDepreciationExclusionV1:
        axes = dict(self.dimensions)
        location = axes.get("us-gaap:IncomeStatementLocationAxis", "")
        if (
            len(axes) != len(self.dimensions)
            or self.dimensions != tuple(sorted(self.dimensions))
            or axes.keys()
            - {
                "us-gaap:IncomeStatementLocationAxis",
                "us-gaap:StatementBusinessSegmentsAxis",
            }
            or location.rsplit(":", 1)[-1]
            not in {
                "IncomeLossFromOperationsOfDiscontinuedBusinessNetOfTaxMember",
                "IncomeLossFromDiscontinuedOperationsNetOfTaxMember",
            }
            or any(not member.strip() for member in axes.values())
        ):
            raise ValueError(
                "depreciation exclusion requires exact discontinued-income dimensions"
            )
        return self


class CurrentDebtReferenceObservationV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    disposition: Literal["corroboration", "excluded"]
    reason_code: Literal[
        "related_party_same_context",
        "same_note_arrangement_dimension",
        "same_note_counterparty_dimension",
        "same_note_lines_of_credit_representation",
        "face_amount_is_not_period_end_carrying_value",
        "zero_lines_of_credit_is_not_the_term_loan",
    ]

    @model_validator(mode="after")
    def disposition_matches_reason(self) -> "CurrentDebtReferenceObservationV1":
        excluded = self.reason_code in {
            "face_amount_is_not_period_end_carrying_value",
            "zero_lines_of_credit_is_not_the_term_loan",
        }
        if (self.disposition == "excluded") != excluded:
            raise ValueError("current debt observation disposition differs from reason")
        return self


class CurrentDebtNarrativePassageV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    exact_quote: str = Field(min_length=40, max_length=2048)
    quote_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    disposition: Literal["supporting", "excluded"]
    reason_code: Literal[
        "identifies_single_term_loan",
        "states_period_end_outstanding_amount",
        "identifies_related_party_lender",
        "states_related_party_period_end_outstanding_amount",
        "stale_fair_value_note_label",
        "prior_facility_paid_off_before_current_measurement",
    ]

    _EXPECTED_QUOTES = {
        "identifies_single_term_loan": 'On July 31, 2026, the Company entered into a one-year loan and security agreement with a related party (the "July 2026 Related Party Note"), renewable annually, and consisting of one term loan in the amount of $1,500,000.',
        "states_period_end_outstanding_amount": "As of September 30, 2026 there were $1,500,000 in borrowings outstanding under the July 2026 Related Party Note.",
        "identifies_related_party_lender": "As described in Note 10. Debt above, on July 31, 2026, the Company entered into a one-year loan and security agreement with CRM Funding, LLC",
        "states_related_party_period_end_outstanding_amount": "As of September 30, 2026 there were $1,500,000 in borrowings outstanding under the loan.",
        "stale_fair_value_note_label": "The carrying amounts reported in the Condensed Consolidated Balance Sheets for borrowings outstanding under the March 2025 Credit Agreement and June 2026 Related Party Note approximate their fair value due to their short-term nature and being subject to variable interest rates.",
        "prior_facility_paid_off_before_current_measurement": "On July 31, 2026, the Company paid off the amounts outstanding under the March 2025 Credit Agreement and terminated this agreement.",
    }

    @model_validator(mode="after")
    def quote_hash_matches(self) -> "CurrentDebtNarrativePassageV1":
        if (
            hashlib.sha256(self.exact_quote.encode("utf-8")).hexdigest()
            != self.quote_sha256
            or self.exact_quote != self._EXPECTED_QUOTES[self.reason_code]
        ):
            raise ValueError("current debt narrative quote hash differs")
        if (self.disposition == "excluded") != (
            self.reason_code == "stale_fair_value_note_label"
        ):
            raise ValueError("current debt narrative disposition and reason differ")
        return self


class CurrentDebtPriorInstrumentEvidenceV1(RoleModel):
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: Literal["10-Q"]
    primary_document: str = Field(min_length=1)
    source_uri: str = Field(min_length=1)
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_action_delivery_artifact_id: str = Field(min_length=1)
    parser_result_artifact_id: str = Field(min_length=1)
    parser_action_use_artifact_id: str = Field(min_length=1)
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_version: str = Field(min_length=1)
    parser_build: ParserBuildIdentityV1
    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_available_at: datetime
    source_captured_at: datetime
    cutoff_at: datetime
    measurement_period_end: date
    paid_off_at: date
    old_facility_fact_digests: tuple[str, ...] = Field(min_length=2, max_length=2)
    new_note_face_amount_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    debt_disclosure_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    related_party_disclosure_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    paid_off_quote: str = Field(min_length=40, max_length=1024)
    paid_off_quote_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def prior_facility_is_bound(self) -> "CurrentDebtPriorInstrumentEvidenceV1":
        expected = {
            "issuer_id": "0000019871",
            "accession_number": "0000019871-26-000022",
            "form": "10-Q",
            "primary_document": "cvr-20260630.htm",
            "source_uri": "https://www.sec.gov/Archives/edgar/data/19871/000001987126000022/cvr-20260630.htm",
            "raw_content_hash": "39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7",
            "parser_input_hash": "0c71ed6e3b3c056783aac9d4d584882b2f70c244156f2a8c12e167359ebe7af3",
            "parser_fact_digest": "a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe",
            "parser_version": "2.47.4",
            "validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
            "source_available_at": datetime.fromisoformat("2026-08-06T21:07:25+00:00"),
            "measurement_period_end": date(2026, 6, 30),
            "paid_off_at": date(2026, 7, 31),
            "old_facility_fact_digests": (
                "303664883b260e4fd904176065ba79be78021b88dd8b2c0fe640a7570c146b1e",
                "d5c042973c2a99a8841bd8f95029789ff6eb76a1ca3727fb01f045d31564d30d",
            ),
            "new_note_face_amount_fact_digest": "bae6130bcbe9dcf42ce591e2f04193dd9bc6e6278ad06741a751215af5ca3f08",
            "debt_disclosure_fact_digest": "4181f9355343327aff21324e890bbbdd16caa4bbc45ee514ab287a38a5f18441",
            "related_party_disclosure_fact_digest": "d415f746a56fdfcc5005b0bdc8f464fe9877926eeea495d13cbdcbe7aaf23115",
            "paid_off_quote": "On July 31, 2026, the Company paid off the amounts outstanding under the March 2025 Credit Agreement and terminated this agreement.",
            "paid_off_quote_sha256": "6665857488006212d362ed96f17f46da12602064808996c3b5fd202426f58f93",
        }
        if (
            any(getattr(self, name) != value for name, value in expected.items())
            or not self.parser_action_delivery_artifact_id.startswith(
                "sec-parser-action-delivery-v2:"
            )
            or not self.parser_result_artifact_id.startswith(
                "sec-parser-action-result-v2:"
            )
            or not self.parser_action_use_artifact_id.startswith(
                "sec-parser-action-use-v2:"
            )
            or len(
                {
                    self.parser_action_delivery_artifact_id,
                    self.parser_result_artifact_id,
                    self.parser_action_use_artifact_id,
                }
            )
            != 3
            or self.parser_build.output_schema_digest
            != "2d0901c856da6b0e3ed317a445a479b47a63fdf003d5f3664f532ceed4b331a7"
            or any(
                value.tzinfo is None or value.utcoffset() is None
                for value in (
                    self.source_available_at,
                    self.source_captured_at,
                    self.cutoff_at,
                )
            )
            or self.source_available_at > self.cutoff_at
            or self.source_available_at > self.source_captured_at
            or hashlib.sha256(self.paid_off_quote.encode("utf-8")).hexdigest()
            != self.paid_off_quote_sha256
        ):
            raise ValueError("prior CVR facility evidence identity differs")
        return self


class CurrentDebtClassificationV1(RoleModel):
    protocol: Literal["sec-current-debt-classification-v1"] = (
        "sec-current-debt-classification-v1"
    )
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: Literal["10-Q"]
    primary_document: str = Field(min_length=1)
    source_uri: str = Field(min_length=1)
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_report_artifact_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_action_delivery_artifact_id: str = Field(min_length=1)
    parser_result_artifact_id: str = Field(min_length=1)
    parser_action_use_artifact_id: str = Field(min_length=1)
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_version: str = Field(min_length=1)
    parser_build: ParserBuildIdentityV1
    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_available_at: datetime
    source_captured_at: datetime
    cutoff_at: datetime
    selected_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    selected_context_id: str = Field(min_length=1)
    selected_value: str = Field(min_length=1)
    selected_unit: Literal["iso4217:USD"]
    selected_decimals: str = Field(pattern=r"^-?[0-9]+$")
    measurement_period_end: date
    note_identity: Literal["cvr:JulyTwoThousandTwentySixRelatedParyNoteMember"]
    reference_observations: tuple[CurrentDebtReferenceObservationV1, ...] = Field(
        min_length=6, max_length=6
    )
    narrative_passages: tuple[CurrentDebtNarrativePassageV1, ...] = Field(
        min_length=5, max_length=6
    )
    prior_instrument: CurrentDebtPriorInstrumentEvidenceV1 | None = None

    @model_validator(mode="after")
    def classification_is_canonical(self) -> "CurrentDebtClassificationV1":
        reference_digests = tuple(
            item.parsed_fact_digest for item in self.reference_observations
        )
        passage_keys = tuple(
            (item.parsed_fact_digest, item.quote_sha256)
            for item in self.narrative_passages
        )
        expected_observations = {
            "0e88a2f4a8aa5702e23cb5529aa86f4e0550fb9686ddc2c9c24ef8e1ab533756": (
                "excluded",
                "face_amount_is_not_period_end_carrying_value",
            ),
            "4e205fe3dd341c95266fdfa77152d212820adabc6236e4bb327459e911f21df8": (
                "excluded",
                "zero_lines_of_credit_is_not_the_term_loan",
            ),
            "b23878ced867ebda5efa2b6db7a49cbece84f73cd075d9441e924a7f6390791c": (
                "corroboration",
                "same_note_arrangement_dimension",
            ),
            "e66e3a8c15d73bb3d94f335785c433bd16f94d56e8d6ac2dca06dffec22fe2c5": (
                "corroboration",
                "same_note_counterparty_dimension",
            ),
            "afec9ce735b7221441ef7198b7b1784bc5f0b86c26205005f4d9271800b7c37e": (
                "corroboration",
                "same_note_lines_of_credit_representation",
            ),
            "f98ada6bd30ac46fa6124ccd6e44364403def6ceeee4a6af7e1fbc6d31b1749c": (
                "corroboration",
                "related_party_same_context",
            ),
        }
        expected_passages = {
            (
                "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
                "identifies_single_term_loan",
                "supporting",
            ),
            (
                "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
                "states_period_end_outstanding_amount",
                "supporting",
            ),
            (
                "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
                "stale_fair_value_note_label",
                "excluded",
            ),
            (
                "fb2f3639b8797a4caecd5fc7679f61b62f3925636f59f0375d03ba7233f30b54",
                "identifies_related_party_lender",
                "supporting",
            ),
            (
                "fb2f3639b8797a4caecd5fc7679f61b62f3925636f59f0375d03ba7233f30b54",
                "states_related_party_period_end_outstanding_amount",
                "supporting",
            ),
        }
        current_filing_passages = expected_passages | {
            (
                "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
                "prior_facility_paid_off_before_current_measurement",
                "supporting",
            )
        }
        required_passages = (
            expected_passages
            if self.prior_instrument is not None
            else current_filing_passages
        )
        actual_observations = {
            item.parsed_fact_digest: (item.disposition, item.reason_code)
            for item in self.reference_observations
        }
        actual_passages = {
            (item.parsed_fact_digest, item.reason_code, item.disposition)
            for item in self.narrative_passages
        }
        if (
            self.issuer_id != "0000019871"
            or self.accession_number != "0000019871-26-000025"
            or self.raw_content_hash
            != "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
            or self.parser_input_hash
            != "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
            or self.parser_fact_digest
            != "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
            or self.form != "10-Q"
            or self.primary_document != "cvr-20260930.htm"
            or self.source_uri
            != "https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/cvr-20260930.htm"
            or not self.parser_action_delivery_artifact_id.startswith(
                "sec-parser-action-delivery-v2:"
            )
            or not self.parser_result_artifact_id.startswith(
                "sec-parser-action-result-v2:"
            )
            or not self.parser_action_use_artifact_id.startswith(
                "sec-parser-action-use-v2:"
            )
            or len(
                {
                    self.parser_action_delivery_artifact_id,
                    self.parser_result_artifact_id,
                    self.parser_action_use_artifact_id,
                }
            )
            != 3
            or self.parser_version != "2.47.4"
            or self.parser_build.output_schema_digest
            != "2d0901c856da6b0e3ed317a445a479b47a63fdf003d5f3664f532ceed4b331a7"
            or self.validation_profile_digest
            != "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
            or self.source_available_at
            != datetime.fromisoformat("2026-11-06T16:31:34+00:00")
            or self.selected_fact_digest
            != "e014ff111c5151975a4bc50c057fdd308b9d5ad658bb46dfb7322d6779cd6e0e"
            or self.selected_context_id != "C_4b135620-fb04-4b6e-9306-6dcd7cbea6b7"
            or self.selected_unit != "iso4217:USD"
            or self.note_identity != "cvr:JulyTwoThousandTwentySixRelatedParyNoteMember"
            or self.measurement_period_end != date(2026, 9, 30)
            or self.selected_value != "1500000"
            or self.selected_decimals != "-3"
            or any(
                value.tzinfo is None or value.utcoffset() is None
                for value in (
                    self.source_available_at,
                    self.source_captured_at,
                    self.cutoff_at,
                )
            )
            or self.source_available_at > self.cutoff_at
            or self.source_available_at > self.source_captured_at
            or (
                self.prior_instrument is not None
                and (
                    self.prior_instrument.issuer_id != self.issuer_id
                    or self.prior_instrument.cutoff_at != self.cutoff_at
                    or self.prior_instrument.measurement_period_end
                    >= self.measurement_period_end
                    or self.prior_instrument.paid_off_at >= self.measurement_period_end
                )
            )
            or len(set(reference_digests)) != len(reference_digests)
            or actual_observations != expected_observations
            or self.reference_observations
            != tuple(
                sorted(
                    self.reference_observations,
                    key=lambda item: item.parsed_fact_digest,
                )
            )
            or len(set(passage_keys)) != len(passage_keys)
            or len({item.reason_code for item in self.narrative_passages})
            != len(self.narrative_passages)
            or actual_passages != required_passages
        ):
            raise ValueError("current debt classification identity differs")
        return self

    def source_reference_digests(self) -> tuple[str, ...]:
        return tuple(
            sorted(
                {
                    *(item.parsed_fact_digest for item in self.reference_observations),
                    *(item.parsed_fact_digest for item in self.narrative_passages),
                }
            )
        )


class AccountingComponentV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    sign: Literal[-1, 1] = 1
    current_debt_classification: CurrentDebtClassificationV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    equity_component: Literal["common_stock"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    award_disclosure_scope: Literal["restricted_stock_nonvested_aggregate"] | None = (
        Field(default=None, exclude_if=lambda value: value is None)
    )
    balance_sheet_location: Literal["other_current_liabilities"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    accrued_interest_swap_exclusion: AccruedInterestSwapExclusionV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    finance_lease_expense_location: (
        Literal["operating_expenses", "interest_expense"] | None
    ) = Field(default=None, exclude_if=lambda value: value is None)

    discontinued_depreciation_exclusion: DiscontinuedDepreciationExclusionV1 | None = (
        Field(default=None, exclude_if=lambda value: value is None)
    )

    @model_validator(mode="after")
    def swap_is_an_exclusion(self) -> AccountingComponentV1:
        if self.current_debt_classification is not None and (
            self.sign != 1
            or self.equity_component is not None
            or self.award_disclosure_scope is not None
            or self.balance_sheet_location is not None
            or self.accrued_interest_swap_exclusion is not None
            or self.finance_lease_expense_location is not None
            or self.discontinued_depreciation_exclusion is not None
        ):
            raise ValueError(
                "current debt classification requires one plain positive fact"
            )
        if self.award_disclosure_scope is not None and (
            self.sign != 1
            or self.equity_component is not None
            or self.balance_sheet_location is not None
            or self.finance_lease_expense_location is not None
            or self.accrued_interest_swap_exclusion is not None
            or self.discontinued_depreciation_exclusion is not None
        ):
            raise ValueError("award disclosure requires one positive classification")
        if self.equity_component is not None and (
            self.sign != 1
            or self.balance_sheet_location is not None
            or self.finance_lease_expense_location is not None
            or self.accrued_interest_swap_exclusion is not None
            or self.discontinued_depreciation_exclusion is not None
        ):
            raise ValueError("common equity scope requires one positive classification")
        if self.discontinued_depreciation_exclusion is not None and (
            self.sign != -1
            or self.balance_sheet_location is not None
            or self.finance_lease_expense_location is not None
            or self.accrued_interest_swap_exclusion is not None
        ):
            raise ValueError("discontinued depreciation requires one negative scope")
        if self.accrued_interest_swap_exclusion is not None and (
            self.sign != -1
            or self.balance_sheet_location is not None
            or self.finance_lease_expense_location is not None
        ):
            raise ValueError(
                "interest swap scope is only valid for a negative component"
            )
        if (
            self.balance_sheet_location is not None
            and self.finance_lease_expense_location is not None
        ):
            raise ValueError("a component cannot mix balance-sheet and expense scopes")
        return self


class DisclosedValueV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    quote_start: int = Field(ge=0)
    exact_quote: str = Field(min_length=16, max_length=8192)
    amount_start: int = Field(ge=0)
    amount_token: str = Field(
        pattern=r"^-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?$",
        max_length=80,
    )
    scale_start: int = Field(ge=0)
    scale_token: Literal[
        "$",
        "dollars",
        "shares",
        "thousand",
        "thousands",
        "million",
        "millions",
        "billion",
        "billions",
    ]
    scale: Literal[0, 3, 6, 9]
    unit_start: int = Field(ge=0)
    unit_quote: str = Field(min_length=1, max_length=64)
    reported_unit: str = Field(min_length=1)
    reported_decimals: int = Field(ge=-9, le=18)
    covered_classes: tuple[str, ...] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def transcription_is_consistent(self) -> DisclosedValueV1:
        scales = {
            "$": 0,
            "dollars": 0,
            "shares": 0,
            "thousand": 3,
            "thousands": 3,
            "million": 6,
            "millions": 6,
            "billion": 9,
            "billions": 9,
        }
        fractional_digits = len(self.amount_token.partition(".")[2])
        if (
            self.scale != scales[self.scale_token]
            or self.reported_decimals != fractional_digits - self.scale
            or len(self.amount_token.replace(",", "").replace(".", "").lstrip("-")) > 34
        ):
            raise ValueError(
                "disclosed scale and precision must match the source token"
            )
        end = self.amount_start + len(self.amount_token)
        if self.exact_quote[self.amount_start : end] != self.amount_token:
            raise ValueError("disclosed amount is not at its exact quote offset")
        for neighbor in (
            self.exact_quote[self.amount_start - 1 : self.amount_start]
            if self.amount_start
            else "",
            self.exact_quote[end : end + 1],
        ):
            if neighbor and neighbor in "0123456789.,-":
                raise ValueError(
                    "disclosed amount must reference a complete numeric token"
                )
        if len(set(self.covered_classes)) != len(self.covered_classes) or any(
            not item.strip() for item in self.covered_classes
        ):
            raise ValueError("disclosed covered classes must be distinct and nonempty")
        return self


class DisclosedAmountV1(DisclosedValueV1):
    complete_role: Literal[True]


class DisclosedInstantDateV1(RoleModel):
    period_end: date
    month_day_start: int = Field(ge=0)
    month_day_token: str = Field(min_length=5, max_length=12)
    year_start: int = Field(ge=0)
    year_token: str = Field(pattern=r"^[0-9]{4}$")

    @model_validator(mode="after")
    def explicit_date_matches_target(self) -> DisclosedInstantDateV1:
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
        expected = f"{months[self.period_end.month - 1]} {self.period_end.day}"
        if self.month_day_token != expected or self.year_token != str(
            self.period_end.year
        ):
            raise ValueError("disclosed date tokens must match the target instant")
        return self


def _date_token_spans_are_exact(
    exact_quote: str, disclosed_date: DisclosedInstantDateV1
) -> None:
    for start, token in (
        (disclosed_date.month_day_start, disclosed_date.month_day_token),
        (disclosed_date.year_start, disclosed_date.year_token),
    ):
        end = start + len(token)
        if (
            exact_quote[start:end] != token
            or (start and exact_quote[start - 1].isalnum())
            or (end < len(exact_quote) and exact_quote[end].isalnum())
        ):
            raise ValueError("disclosed date must reference exact complete tokens")
    if disclosed_date.year_start <= disclosed_date.month_day_start + len(
        disclosed_date.month_day_token
    ):
        raise ValueError("disclosed year must follow its month and day")


class _DatedDisclosedValueV1(DisclosedValueV1):
    date: DisclosedInstantDateV1

    @model_validator(mode="after")
    def date_spans_are_exact(self) -> _DatedDisclosedValueV1:
        _date_token_spans_are_exact(self.exact_quote, self.date)
        return self


class AbsencePassageV1(RoleModel):
    parsed_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    exact_quote: str = Field(min_length=16)
    period_witness: DisclosedInstantDateV1 | None = None

    @model_validator(mode="after")
    def period_witness_spans_are_exact(self) -> AbsencePassageV1:
        if self.period_witness is not None:
            _date_token_spans_are_exact(self.exact_quote, self.period_witness)
        return self


class DisclosedInstantAmountV1(_DatedDisclosedValueV1):
    complete_role: Literal[True]


class DatedDisclosureComponentV1(_DatedDisclosedValueV1):
    kind: Literal["dated_disclosure"]
    sign: Literal[1] = 1
    complete_component: Literal[True]


class AccountingPeriodRuleV1(RoleModel):
    period: AccountingPeriodV1
    disposition: Literal[
        "derived",
        "classified",
        "disclosed",
        "confirmed_absent",
        "unknown",
        "unsupported",
    ]
    components: tuple[AccountingComponentV1 | DatedDisclosureComponentV1, ...] = ()
    absence_passages: tuple[AbsencePassageV1, ...] = ()
    disclosed_amount: DisclosedAmountV1 | DisclosedInstantAmountV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def disposition_has_evidence(self) -> AccountingPeriodRuleV1:
        if self.disposition == "derived":
            if (
                len(self.components) < 2
                or self.absence_passages
                or self.disclosed_amount
            ):
                raise ValueError("derived roles require at least two source components")
        elif self.disposition == "classified":
            if (
                len(self.components) != 1
                or not isinstance(self.components[0], AccountingComponentV1)
                or self.components[0].sign != 1
                or (
                    self.components[0].balance_sheet_location is None
                    and self.components[0].equity_component is None
                    and self.components[0].award_disclosure_scope is None
                    and self.components[0].current_debt_classification is None
                )
                or self.absence_passages
                or self.disclosed_amount
            ):
                raise ValueError(
                    "classified roles require one scoped positive component"
                )
        elif self.disposition == "disclosed":
            if (
                self.components
                or self.absence_passages
                or self.disclosed_amount is None
            ):
                raise ValueError("disclosed roles require one exact original amount")
            if isinstance(self.disclosed_amount, DisclosedInstantAmountV1) and (
                not self.period.instant
                or self.disclosed_amount.date.period_end != self.period.period_end
            ):
                raise ValueError("disclosed amount date must match the role instant")
        elif self.disposition == "confirmed_absent":
            if self.components or not self.absence_passages or self.disclosed_amount:
                raise ValueError(
                    "confirmed absence requires original disclosure passages"
                )
            if any(
                item.period_witness is not None
                and (
                    not self.period.instant
                    or item.period_witness.period_end != self.period.period_end
                )
                for item in self.absence_passages
            ):
                raise ValueError(
                    "absence passage period witness must match the role instant"
                )
        elif self.components or self.absence_passages or self.disclosed_amount:
            raise ValueError("unresolved roles cannot carry resolved numeric evidence")
        keys = tuple(item.parsed_fact_digest for item in self.components)
        if len(set(keys)) != len(keys):
            raise ValueError("accounting components must not repeat a source fact")
        if self.components and not any(item.sign == 1 for item in self.components):
            raise ValueError(
                "accounting classification needs a positive base component"
            )
        disclosed = tuple(
            item
            for item in self.components
            if isinstance(item, DatedDisclosureComponentV1)
        )
        if disclosed and (
            self.disposition != "derived"
            or not self.period.instant
            or any(item.date.period_end != self.period.period_end for item in disclosed)
        ):
            raise ValueError(
                "dated disclosure components require their same-date instant derived role"
            )
        classes = tuple(name for item in disclosed for name in item.covered_classes)
        if len(set(classes)) != len(classes):
            raise ValueError(
                "dated disclosure components cannot repeat covered classes"
            )
        return self

    def source_references(self) -> tuple[str, ...]:
        if self.disclosed_amount is not None:
            return (self.disclosed_amount.parsed_fact_digest,)
        if self.disposition in {"derived", "classified"}:
            return tuple(
                dict.fromkeys(
                    [item.parsed_fact_digest for item in self.components]
                    + [
                        item.accrued_interest_swap_exclusion.classification_passage.parsed_fact_digest
                        for item in self.components
                        if isinstance(item, AccountingComponentV1)
                        and item.accrued_interest_swap_exclusion is not None
                    ]
                    + [
                        item.discontinued_depreciation_exclusion.classification_passage.parsed_fact_digest
                        for item in self.components
                        if isinstance(item, AccountingComponentV1)
                        and item.discontinued_depreciation_exclusion is not None
                    ]
                    + [
                        source_digest
                        for item in self.components
                        if isinstance(item, AccountingComponentV1)
                        and item.current_debt_classification is not None
                        for source_digest in item.current_debt_classification.source_reference_digests()
                    ]
                )
            )
        return tuple(
            dict.fromkeys(item.parsed_fact_digest for item in self.absence_passages)
        )


class _AccountingRoleRules(RoleModel):
    policy_version: str = Field(min_length=1)
    normalized_field: str = Field(min_length=1)
    issuer_id: str = Field(pattern=r"^\d{10}$")
    accession_number: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    unit: str = Field(min_length=1)
    currency: str | None = None
    periods: tuple[AccountingPeriodRuleV1, ...] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def periods_are_distinct_and_ordered(self) -> _AccountingRoleRules:
        periods = tuple(sha256_digest(rule.period) for rule in self.periods)
        if len(set(periods)) != len(periods):
            raise ValueError("role rules must have distinct periods")
        if self.periods != tuple(
            sorted(self.periods, key=lambda rule: rule.period.period_end)
        ):
            raise ValueError("role rules must be chronological")
        expected_currency = (
            self.unit.rsplit(":", 1)[-1] if self.unit.startswith("iso4217:") else None
        )
        if self.currency != expected_currency:
            raise ValueError("role currency must match its XBRL unit")
        return self


class AccountingRoleRuleSetV1(_AccountingRoleRules):
    protocol: Literal["sec-accounting-role-v1"] = "sec-accounting-role-v1"
    security_id: str = Field(min_length=1)


class IssuerAccountingRoleRuleSetV1(_AccountingRoleRules):
    protocol: Literal["sec-accounting-role-issuer-v1"] = "sec-accounting-role-issuer-v1"
    security_id: None = None


AccountingRoleRules = AccountingRoleRuleSetV1 | IssuerAccountingRoleRuleSetV1


class AccountingRoleEvidenceV1(RoleModel):
    """A computed accounting value retains the exact observations it consumes."""

    rule_set: AccountingRoleRules
    period_rule: AccountingPeriodRuleV1
    source_facts: tuple[ParsedXbrlFactV1, ...] = ()
    value: Decimal | None = None

    @model_validator(mode="after")
    def resolved_value_matches_sources(self) -> AccountingRoleEvidenceV1:
        if self.period_rule not in self.rule_set.periods:
            raise ValueError("accounting evidence period is not in its rule set")
        expected = evaluate_period_rule(
            self.rule_set, self.period_rule, self.source_facts
        )
        if self.value != expected:
            raise ValueError("accounting value differs from its exact source evidence")
        if self.source_facts != tuple(sorted(self.source_facts, key=sha256_digest)):
            raise ValueError("accounting source evidence must be canonical")
        return self


def _validate_common_equity_classification(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    component: AccountingComponentV1,
    fact: ParsedXbrlFactV1,
) -> None:
    if (
        rules.normalized_field != "common_shares_outstanding"
        or rules.unit != "xbrli:shares"
        or rules.currency is not None
        or rule.disposition != "classified"
        or not rule.period.instant
        or len(rule.components) != 1
        or component.sign != 1
        or fact.concept != "us-gaap:CommonStockSharesOutstanding"
        or fact.namespace_uri
        not in {f"http://fasb.org/us-gaap/{year}" for year in range(2023, 2027)}
        or fact.entity_scheme != "http://www.sec.gov/CIK"
        or not (
            (
                fact.dimensions
                == (
                    (
                        "us-gaap:StatementEquityComponentsAxis",
                        "us-gaap:CommonStockMember",
                    ),
                )
                and fact.consolidation_scope == "segmented"
                and fact.security_scope == "segmented"
            )
            or (
                not fact.dimensions
                and fact.consolidation_scope == "consolidated"
                and fact.security_scope in {"issuer", "unspecified"}
            )
        )
    ):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "common shares require their exact standard common equity component",
        )


def _validate_award_disclosure_classification(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    component: AccountingComponentV1,
    fact: ParsedXbrlFactV1,
) -> None:
    definition = AWARD_DISCLOSURE_ROLES.get(rules.normalized_field)
    if (
        definition is None
        or component.award_disclosure_scope != AWARD_DISCLOSURE_SCOPE
        or rule.disposition != "classified"
        or not rule.period.instant
        or len(rule.components) != 1
        or component.sign != 1
        or (rules.unit, rules.currency) != (definition.unit, definition.currency)
        or not matches_award_disclosure(
            fact, role=rules.normalized_field, issuer_id=rules.issuer_id
        )
    ):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "aggregate award evidence requires its exact standard disclosure scope",
        )


def _validate_current_debt_classification(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    component: AccountingComponentV1,
    fact: ParsedXbrlFactV1,
) -> None:
    classification = component.current_debt_classification
    if (
        classification is None
        or rules.normalized_field != "current_interest_bearing_debt"
        or rules.unit != "iso4217:USD"
        or rules.currency != "USD"
        or rules.policy_version != "cvr-current-debt-source-bound-v1"
        or rules.issuer_id != classification.issuer_id
        or rules.accession_number != classification.accession_number
        or rules.raw_content_hash != classification.raw_content_hash
        or rules.parser_input_hash != classification.parser_input_hash
        or rules.parser_fact_digest != classification.parser_fact_digest
        or rule.disposition != "classified"
        or not rule.period.instant
        or len(rule.components) != 1
        or component.sign != 1
        or fact.concept != "us-gaap:OtherLiabilitiesCurrent"
        or fact.namespace_uri != "http://fasb.org/us-gaap/2026"
        or fact.consolidation_scope != "consolidated"
        or fact.security_scope != "unspecified"
        or fact.entity_scheme != "http://www.sec.gov/CIK"
        or fact.dimensions
        or fact.instant != classification.measurement_period_end
        or fact.unit != classification.selected_unit
        or fact.decimals != classification.selected_decimals
        or fact.value != classification.selected_value
        or fact.entity_identifier != classification.issuer_id
        or classification.selected_context_id != fact.context_id
        or classification.selected_fact_digest != sha256_digest(fact)
    ):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "current debt requires the exact source-bound other-current-liability fact",
        )


def _validate_current_debt_reference(
    classification: CurrentDebtClassificationV1,
    fact: ParsedXbrlFactV1,
) -> None:
    digest = sha256_digest(fact)
    observation = next(
        (
            item
            for item in classification.reference_observations
            if item.parsed_fact_digest == digest
        ),
        None,
    )
    passages = tuple(
        item
        for item in classification.narrative_passages
        if item.parsed_fact_digest == digest
    )
    if fact.entity_identifier != classification.issuer_id:
        raise AccountingRoleError(
            "ACCOUNTING_CURRENT_DEBT_SOURCE_MISMATCH",
            "current debt references must retain the same issuer",
        )
    if observation is not None:
        expected = {
            "related_party_same_context": (
                fact.concept
                == "us-gaap:OtherLiabilityCurrentRelatedPartyTypeExtensibleEnumeration"
                and fact.context_id == classification.selected_context_id
                and not fact.is_numeric
                and fact.value.endswith("#RelatedPartyMember")
            ),
            "same_note_arrangement_dimension": (
                fact.concept == "us-gaap:DebtInstrumentCarryingAmount"
                and fact.instant == classification.measurement_period_end
                and ("us-gaap:TypeOfArrangementAxis", classification.note_identity)
                in fact.dimensions
                and fact.value == classification.selected_value
                and fact.unit == classification.selected_unit
            ),
            "same_note_counterparty_dimension": (
                fact.concept == "us-gaap:DebtInstrumentCarryingAmount"
                and fact.instant == classification.measurement_period_end
                and (
                    "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis",
                    "cvr:CRMFundingLLCMember",
                )
                in fact.dimensions
                and fact.value == classification.selected_value
                and fact.unit == classification.selected_unit
            ),
            "same_note_lines_of_credit_representation": (
                fact.concept == "us-gaap:LinesOfCreditCurrent"
                and fact.instant == classification.measurement_period_end
                and ("us-gaap:DebtInstrumentAxis", classification.note_identity)
                in fact.dimensions
                and fact.value == classification.selected_value
                and fact.unit == classification.selected_unit
            ),
            "face_amount_is_not_period_end_carrying_value": (
                fact.concept == "us-gaap:DebtInstrumentFaceAmount"
                and fact.instant == date(2026, 7, 31)
                and ("us-gaap:TypeOfArrangementAxis", classification.note_identity)
                in fact.dimensions
                and fact.value == classification.selected_value
                and fact.unit == classification.selected_unit
            ),
            "zero_lines_of_credit_is_not_the_term_loan": (
                fact.concept == "us-gaap:LinesOfCreditCurrent"
                and fact.instant == classification.measurement_period_end
                and not fact.dimensions
                and fact.value == "0"
                and fact.unit == classification.selected_unit
            ),
        }
        if not expected[observation.reason_code]:
            raise AccountingRoleError(
                "ACCOUNTING_CURRENT_DEBT_REFERENCE_MISMATCH",
                "current debt reference does not match its declared role",
            )
        return
    if not passages:
        raise AccountingRoleError(
            "ACCOUNTING_CURRENT_DEBT_SOURCE_MISMATCH",
            "current debt source reference has no declared accounting purpose",
        )
    if (
        fact.is_numeric
        or fact.unit is not None
        or fact.dimensions
        or fact.period_end != classification.measurement_period_end
        or fact.period_start is None
        or fact.period_start > classification.measurement_period_end
        or fact.instant is not None
        or fact.concept
        not in {
            "us-gaap:DebtDisclosureTextBlock",
            "us-gaap:RelatedPartyTransactionsDisclosureTextBlock",
        }
    ):
        raise AccountingRoleError(
            "ACCOUNTING_CURRENT_DEBT_NARRATIVE_SCOPE_MISMATCH",
            "current debt narrative must be a same-period issuer text block",
        )
    visible = visible_accounting_text(fact.value)
    if any(passage.exact_quote not in visible for passage in passages):
        raise AccountingRoleError(
            "ACCOUNTING_CURRENT_DEBT_NARRATIVE_MISMATCH",
            "current debt passage is not present in its exact source text block",
        )


def evaluate_period_rule(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    source_facts: tuple[ParsedXbrlFactV1, ...],
) -> Decimal | None:
    """Evaluate only a predeclared rule; semantic review stays a release gate."""
    if rule.disposition in {"unknown", "unsupported"}:
        if source_facts:
            raise AccountingRoleError(
                "ACCOUNTING_ROLE_UNRESOLVED", "unresolved role has numeric evidence"
            )
        return None
    by_digest = {sha256_digest(fact): fact for fact in source_facts}
    references = rule.source_references()
    if len(by_digest) != len(source_facts) or set(by_digest) != set(references):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SOURCE_MISMATCH",
            "role evidence does not match its exact source references",
        )
    components = {item.parsed_fact_digest: item for item in rule.components}
    current_debt_classifications = tuple(
        item.current_debt_classification
        for item in rule.components
        if isinstance(item, AccountingComponentV1)
        and item.current_debt_classification is not None
    )
    if len(current_debt_classifications) > 1:
        raise AccountingRoleError(
            "ACCOUNTING_CURRENT_DEBT_COMPONENT_OVERLAP",
            "one period can classify one current debt base fact",
        )
    current_debt_classification = (
        current_debt_classifications[0] if current_debt_classifications else None
    )
    current_debt_reference_digests = (
        set(current_debt_classification.source_reference_digests())
        if current_debt_classification is not None
        else set()
    )
    for fact in source_facts:
        digest = sha256_digest(fact)
        component = components.get(digest)
        current_debt_reference = digest in current_debt_reference_digests
        if current_debt_reference:
            assert current_debt_classification is not None
            _validate_current_debt_reference(current_debt_classification, fact)
        exclusion = (
            (
                component.accrued_interest_swap_exclusion
                or component.discontinued_depreciation_exclusion
            )
            if isinstance(component, AccountingComponentV1)
            else None
        )
        derivative_scope = (
            exclusion is not None
            and fact.dimensions == exclusion.dimensions
            and fact.consolidation_scope == "segmented"
            and fact.security_scope == "segmented"
        )
        classified_location = (
            isinstance(component, AccountingComponentV1)
            and component.balance_sheet_location is not None
        )
        classified_expense = (
            isinstance(component, AccountingComponentV1)
            and component.finance_lease_expense_location is not None
        )
        classified_equity = (
            isinstance(component, AccountingComponentV1)
            and component.equity_component is not None
        )
        classified_award = (
            isinstance(component, AccountingComponentV1)
            and component.award_disclosure_scope is not None
        )
        classified_current_debt = (
            isinstance(component, AccountingComponentV1)
            and component.current_debt_classification is not None
        )
        if classified_award:
            assert isinstance(component, AccountingComponentV1)
            _validate_award_disclosure_classification(rules, rule, component, fact)
        if classified_current_debt:
            assert isinstance(component, AccountingComponentV1)
            _validate_current_debt_classification(rules, rule, component, fact)
        if classified_equity:
            assert isinstance(component, AccountingComponentV1)
            _validate_common_equity_classification(rules, rule, component, fact)
        if classified_expense:
            assert isinstance(component, AccountingComponentV1)
            _validate_finance_lease_expense_classification(rules, rule, component, fact)
        if classified_location:
            assert isinstance(component, AccountingComponentV1)
            _validate_current_lease_classification(rules, rule, component, fact)
            if rules.normalized_field.startswith("long_term_") and (
                len(rule.components) != 2
                or not any(
                    other.concept
                    == (
                        "us-gaap:OperatingLeaseLiability"
                        if rules.normalized_field
                        == "long_term_operating_lease_liabilities"
                        else "us-gaap:FinanceLeaseLiability"
                    )
                    and not other.dimensions
                    and isinstance(
                        other_component := components[sha256_digest(other)],
                        AccountingComponentV1,
                    )
                    and other_component.sign == 1
                    and other_component.balance_sheet_location is None
                    for other in source_facts
                )
            ):
                raise AccountingRoleError(
                    "ACCOUNTING_ROLE_SCOPE_MISMATCH",
                    "noncurrent lease classification requires the same lease total minus current",
                )
        if (
            fact.entity_identifier is None
            or fact.entity_identifier.lstrip("0") != rules.issuer_id.lstrip("0")
            or (
                not classified_location
                and not classified_expense
                and not classified_equity
                and not classified_award
                and not classified_current_debt
                and not current_debt_reference
                and not derivative_scope
                and (fact.dimensions or fact.consolidation_scope != "consolidated")
            )
            or (
                isinstance(rules, IssuerAccountingRoleRuleSetV1)
                and not derivative_scope
                and not classified_location
                and not classified_expense
                and not classified_equity
                and not classified_award
                and not classified_current_debt
                and not current_debt_reference
                and fact.security_scope not in {"issuer", "consolidated", "unspecified"}
            )
        ):
            raise AccountingRoleError(
                "ACCOUNTING_ROLE_SCOPE_MISMATCH",
                "role source must match the consolidated issuer scope",
            )
    if rule.disposition == "disclosed":
        transcription = rule.disclosed_amount
        assert transcription is not None
        if isinstance(transcription, DisclosedInstantAmountV1):
            _require_disclosed_instant(
                transcription,
                fact=by_digest[transcription.parsed_fact_digest],
                period=rule.period,
            )
            return _transcribe_amount(
                transcription, by_digest[transcription.parsed_fact_digest], rules.unit
            )
        fact = by_digest[transcription.parsed_fact_digest]
        if (
            fact.is_numeric
            or rule.period.instant
            or fact.period_start != rule.period.period_start
            or fact.period_end != rule.period.period_end
            or fact.instant is not None
        ):
            raise AccountingRoleError(
                "ACCOUNTING_DISCLOSED_AMOUNT_MISMATCH",
                "disclosed transcription requires its exact original period, unit and spans",
            )
        return _transcribe_amount(transcription, fact, rules.unit)
    if rule.disposition == "confirmed_absent":
        passages: list[AbsencePassageV1] = []
        for original_passage in rule.absence_passages:
            try:
                passage = AbsencePassageV1.model_validate(
                    original_passage.model_dump(mode="json")
                )
            except ValueError as error:
                raise AccountingRoleError(
                    "ACCOUNTING_ABSENCE_PASSAGE_MISMATCH",
                    "absence assertion requires exact original date tokens",
                ) from error
            passages.append(passage)

        witnessed_fact_digests: set[str] = set()
        for passage in passages:
            fact = by_digest[passage.parsed_fact_digest]
            if fact.is_numeric or (
                passage.exact_quote not in fact.value
                and passage.exact_quote not in visible_accounting_text(fact.value)
            ):
                raise AccountingRoleError(
                    "ACCOUNTING_ABSENCE_PASSAGE_MISMATCH",
                    "absence assertion requires its exact original passage",
                )
            if passage.period_witness is None:
                continue
            witness_matches_source_period = (
                fact.instant is None
                and fact.period_start is not None
                and fact.period_end is not None
                and 330 <= (fact.period_end - fact.period_start).days <= 371
                and fact.period_start - timedelta(days=1)
                <= rule.period.period_end
                <= fact.period_end
            )
            if (
                not rule.period.instant
                or passage.period_witness.period_end != rule.period.period_end
                or not (
                    fact.instant == rule.period.period_end
                    or fact.period_end == rule.period.period_end
                    or witness_matches_source_period
                )
            ):
                raise AccountingRoleError(
                    "ACCOUNTING_ABSENCE_PASSAGE_MISMATCH",
                    "absence date witness must match an annual original period",
                )
            witnessed_fact_digests.add(passage.parsed_fact_digest)

        for passage in passages:
            fact = by_digest[passage.parsed_fact_digest]
            if rule.period.instant:
                context_matches = fact.instant == rule.period.period_end or (
                    fact.instant is None and fact.period_end == rule.period.period_end
                )
            else:
                context_matches = (
                    fact.instant is None
                    and fact.period_start == rule.period.period_start
                    and fact.period_end == rule.period.period_end
                )
            if (
                not context_matches
                and passage.parsed_fact_digest not in witnessed_fact_digests
            ):
                raise AccountingRoleError(
                    "ACCOUNTING_ABSENCE_PASSAGE_MISMATCH",
                    "absence assertion requires its exact original passage and a same-period passage or exact annual date witness",
                )
        return Decimal("0")
    concepts = tuple(
        (
            by_digest[item.parsed_fact_digest].concept,
            by_digest[item.parsed_fact_digest].dimensions,
        )
        for item in rule.components
    )
    if len(set(concepts)) != len(concepts):
        raise AccountingRoleError(
            "ACCOUNTING_COMPONENT_OVERLAP",
            "a role cannot count equivalent source concepts twice",
        )
    for component in rule.components:
        fact = by_digest[component.parsed_fact_digest]
        if not fact.dimensions:
            continue
        if any(
            other.concept == fact.concept
            and not other.dimensions
            and (component.sign != -1 or components[sha256_digest(other)].sign != 1)
            for other in source_facts
        ):
            raise AccountingRoleError(
                "ACCOUNTING_COMPONENT_OVERLAP",
                "a total and its classified current portion require total minus current",
            )
    amounts: list[Decimal] = []
    unsigned: dict[str, Decimal] = {}
    for component in rule.components:
        fact = by_digest[component.parsed_fact_digest]
        if isinstance(component, DatedDisclosureComponentV1):
            _require_disclosed_instant(component, fact=fact, period=rule.period)
            amount = _transcribe_amount(component, fact, rules.unit)
            unsigned[component.parsed_fact_digest] = amount
            amounts.append(amount)
            continue
        if (
            not fact.is_numeric
            or fact.unit != rules.unit
            or fact.period_start != rule.period.period_start
            or (fact.instant if rule.period.instant else fact.period_end)
            != rule.period.period_end
            or (fact.instant is not None) != rule.period.instant
        ):
            raise AccountingRoleError(
                "ACCOUNTING_COMPONENT_PERIOD_UNIT_MISMATCH",
                "accounting components must have one aligned period and unit",
            )
        try:
            amount = Decimal(fact.value)
        except InvalidOperation as error:
            raise AccountingRoleError(
                "ACCOUNTING_COMPONENT_NON_NUMERIC",
                "accounting component is not a finite amount",
            ) from error
        if not amount.is_finite():
            raise AccountingRoleError(
                "ACCOUNTING_COMPONENT_NON_NUMERIC",
                "accounting component is not a finite amount",
            )
        unsigned[component.parsed_fact_digest] = amount
        amounts.append(amount.copy_negate() if component.sign == -1 else amount)
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        _validate_swap_exclusion(rules, rule, by_digest, unsigned)
        _validate_discontinued_depreciation(rules, rule, by_digest, unsigned)
        result = sum(amounts, Decimal("0"))
        _validate_lease_expense_components(rules, rule, by_digest, unsigned, result)
        return result


def _require_disclosed_instant(
    transcription: _DatedDisclosedValueV1,
    *,
    fact: ParsedXbrlFactV1,
    period: AccountingPeriodV1,
) -> None:
    if (
        not period.instant
        or transcription.date.period_end != period.period_end
        or fact.is_numeric
        or fact.instant is not None
        or fact.period_start is None
        or fact.period_end is None
        or not 330 <= (fact.period_end - fact.period_start).days <= 371
        or not fact.period_start - timedelta(days=1)
        <= period.period_end
        <= fact.period_end
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DISCLOSED_DATE_MISMATCH",
            "dated disclosure requires its explicit instant within the original annual or comparative period",
        )


def _transcribe_amount(
    transcription: DisclosedValueV1, fact: ParsedXbrlFactV1, unit: str
) -> Decimal:
    # Revalidate nested token/date constraints even for in-process model_copy callers.
    try:
        transcription = type(transcription).model_validate(transcription.model_dump())
    except ValueError as error:
        raise AccountingRoleError(
            "ACCOUNTING_DISCLOSED_AMOUNT_MISMATCH",
            "disclosed transcription requires its exact original period, unit and spans",
        ) from error
    scale_end = transcription.scale_start + len(transcription.scale_token)
    unit_end = transcription.unit_start + len(transcription.unit_quote)
    if (
        transcription.reported_unit != unit
        or fact.value[
            transcription.quote_start : transcription.quote_start
            + len(transcription.exact_quote)
        ]
        != transcription.exact_quote
        or fact.value[transcription.scale_start : scale_end]
        != transcription.scale_token
        or fact.value[transcription.unit_start : unit_end] != transcription.unit_quote
        or re.search(r"[A-Za-z]", fact.value[scale_end : scale_end + 1])
        or (
            transcription.scale_start
            and re.search(
                r"[A-Za-z]",
                fact.value[transcription.scale_start - 1 : transcription.scale_start],
            )
        )
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DISCLOSED_AMOUNT_MISMATCH",
            "disclosed transcription requires its exact original period, unit and spans",
        )
    with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
        value = Decimal(transcription.amount_token.replace(",", "")).scaleb(
            transcription.scale
        )
    return Decimal(format(value, "f"))


def accounting_reported_decimals(
    rule: AccountingPeriodRuleV1, source_facts: tuple[ParsedXbrlFactV1, ...]
) -> int | None:
    if rule.disclosed_amount is not None:
        return rule.disclosed_amount.reported_decimals
    if (
        rule.disposition == "classified"
        and len(rule.components) == 1
        and isinstance(component := rule.components[0], AccountingComponentV1)
        and component.current_debt_classification is not None
    ):
        matches = tuple(
            fact
            for fact in source_facts
            if sha256_digest(fact) == component.parsed_fact_digest
        )
        if len(matches) != 1:
            return None
        fact = matches[0]
        if (
            not fact.is_numeric
            or fact.decimals is None
            or not re.fullmatch(r"-?[0-9]+", fact.decimals)
        ):
            return None
        return int(fact.decimals)
    if (
        rule.disposition == "classified"
        and len(rule.components) == 1
        and isinstance(component := rule.components[0], AccountingComponentV1)
        and component.sign == 1
        and len(source_facts) == 1
        and sha256_digest(fact := source_facts[0]) == component.parsed_fact_digest
        and fact.is_numeric
        and fact.decimals is not None
        and re.fullmatch(r"-?[0-9]+", fact.decimals) is not None
    ):
        try:
            amount = Decimal(fact.value)
            with localcontext(Context(prec=34, rounding=ROUND_HALF_EVEN)):
                if amount.is_finite() and +amount == amount:
                    return int(fact.decimals)
        except DecimalException:
            return None
    disclosed = tuple(
        component
        for component in rule.components
        if isinstance(component, DatedDisclosureComponentV1)
    )
    if not disclosed and not any(
        isinstance(component, AccountingComponentV1)
        and (
            component.finance_lease_expense_location is not None
            or component.discontinued_depreciation_exclusion is not None
        )
        for component in rule.components
    ):
        return None
    precision = [item.reported_decimals for item in disclosed]
    for fact in source_facts:
        if not fact.is_numeric or fact.decimals == "INF":
            continue
        if fact.decimals is None or not re.fullmatch(r"-?[0-9]+", fact.decimals):
            return None
        precision.append(int(fact.decimals))
    return min(precision, default=None)


def _validate_finance_lease_expense_classification(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    component: AccountingComponentV1,
    fact: ParsedXbrlFactV1,
) -> None:
    locations = {
        "us-gaap:FinanceLeaseRightOfUseAssetAmortization": (
            "operating_expenses",
            "us-gaap:OperatingExpenseMember",
        ),
        "us-gaap:FinanceLeaseInterestExpense": (
            "interest_expense",
            "us-gaap:InterestExpenseMember",
        ),
    }
    location, member = locations.get(fact.concept, (None, None))
    sign = {"finance_lease_cost": 1, "operating_lease_cost": -1}.get(
        rules.normalized_field
    )
    if (
        location is None
        or component.finance_lease_expense_location != location
        or component.sign != sign
        or rule.disposition != "derived"
        or rule.period.instant
        or not rules.unit.startswith("iso4217:")
        or fact.dimensions != (("us-gaap:IncomeStatementLocationAxis", member),)
        or fact.consolidation_scope != "segmented"
        or fact.security_scope != "segmented"
    ):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "finance lease expense requires its exact statement location, role and sign",
        )


def _validate_lease_expense_components(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    by_digest: dict[str, ParsedXbrlFactV1],
    unsigned: dict[str, Decimal],
    result: Decimal,
) -> None:
    classified = tuple(
        item
        for item in rule.components
        if isinstance(item, AccountingComponentV1)
        and item.finance_lease_expense_location is not None
    )
    if not classified:
        return
    bases = tuple(item for item in rule.components if item not in classified)
    operating = rules.normalized_field == "operating_lease_cost"
    if len(classified) != 2 or len(bases) != (1 if operating else 0):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "lease expense requires paired finance components and its declared total",
        )
    if operating:
        base = bases[0]
        fact = by_digest[base.parsed_fact_digest]
        if (
            not isinstance(base, AccountingComponentV1)
            or base.sign != 1
            or base.balance_sheet_location is not None
            or base.accrued_interest_swap_exclusion is not None
            or fact.concept != "us-gaap:LeaseCost"
            or fact.dimensions
            or fact.consolidation_scope != "consolidated"
        ):
            raise AccountingRoleError(
                "ACCOUNTING_ROLE_SCOPE_MISMATCH",
                "operating lease expense requires its consolidated lease-cost total",
            )
    if result < 0 or any(value < 0 for value in unsigned.values()):
        raise AccountingRoleError(
            "ACCOUNTING_LEASE_COST_INVALID",
            "lease expense components and the resulting role must be nonnegative",
        )


def _validate_current_lease_classification(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    component: AccountingComponentV1,
    fact: ParsedXbrlFactV1,
) -> None:
    allowed = {
        "current_operating_lease_liabilities": (
            ("us-gaap:OperatingLeaseLiability", 1),
            ("us-gaap:OperatingLeaseLiabilityCurrent", 1),
        ),
        "current_finance_lease_liabilities": (
            ("us-gaap:FinanceLeaseLiability", 1),
            ("us-gaap:FinanceLeaseLiabilityCurrent", 1),
        ),
        "long_term_operating_lease_liabilities": (
            ("us-gaap:OperatingLeaseLiability", -1),
            ("us-gaap:OperatingLeaseLiabilityCurrent", -1),
        ),
        "long_term_finance_lease_liabilities": (
            ("us-gaap:FinanceLeaseLiability", -1),
            ("us-gaap:FinanceLeaseLiabilityCurrent", -1),
        ),
        "accrued_operating_liabilities": (
            ("us-gaap:OperatingLeaseLiability", -1),
            ("us-gaap:FinanceLeaseLiability", -1),
        ),
    }
    dimensioned_current = (
        fact.concept
        in {
            "us-gaap:OperatingLeaseLiability",
            "us-gaap:FinanceLeaseLiability",
        }
        and fact.dimensions
        == (
            (
                "us-gaap:BalanceSheetLocationAxis",
                "us-gaap:OtherCurrentLiabilitiesMember",
            ),
        )
        and fact.consolidation_scope == "segmented"
        and fact.security_scope == "segmented"
    )
    direct_current = (
        fact.concept
        in {
            "us-gaap:OperatingLeaseLiabilityCurrent",
            "us-gaap:FinanceLeaseLiabilityCurrent",
        }
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"issuer", "consolidated", "unspecified"}
    )
    if (
        component.balance_sheet_location != "other_current_liabilities"
        or (fact.concept, component.sign) not in allowed.get(rules.normalized_field, ())
        or (
            rules.normalized_field.startswith("current_")
            and rule.disposition != "classified"
        )
        or not rule.period.instant
        or not (dimensioned_current or direct_current)
    ):
        raise AccountingRoleError(
            "ACCOUNTING_ROLE_SCOPE_MISMATCH",
            "lease classification requires its exact current-liability axis, role and sign",
        )


def _validate_discontinued_depreciation(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    sources: dict[str, ParsedXbrlFactV1],
    amounts: dict[str, Decimal],
) -> None:
    exclusions = tuple(
        item
        for item in rule.components
        if isinstance(item, AccountingComponentV1)
        and item.discontinued_depreciation_exclusion is not None
    )
    if not exclusions:
        return
    if (
        len(exclusions) != 1
        or len(rule.components) != 2
        or rules.normalized_field != "depreciation_and_amortization"
        or rule.period.instant
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DEPRECIATION_EXCLUSION_MISMATCH",
            "one discontinued depreciation exclusion requires one duration base",
        )
    component = exclusions[0]
    exclusion = component.discontinued_depreciation_exclusion
    assert exclusion is not None
    excluded = sources[component.parsed_fact_digest]
    base = sources.get(exclusion.consolidated_base_fact_digest)
    passage = sources[exclusion.classification_passage.parsed_fact_digest]
    quote = exclusion.classification_passage.exact_quote
    if (
        component.sign != -1
        or excluded.concept != "us-gaap:DepreciationDepletionAndAmortization"
        or excluded.dimensions != exclusion.dimensions
        or base is None
        or base.concept != excluded.concept
        or base.dimensions
        or base.consolidation_scope != "consolidated"
        or not any(
            isinstance(item, AccountingComponentV1)
            and item.parsed_fact_digest == exclusion.consolidated_base_fact_digest
            and item.sign == 1
            and item.discontinued_depreciation_exclusion is None
            for item in rule.components
        )
        or passage.is_numeric
        or passage.concept != "us-gaap:SegmentReportingDisclosureTextBlock"
        or passage.instant is not None
        or passage.period_start is None
        or passage.period_end is None
        or passage.period_end < rule.period.period_end
        or quote not in passage.value
        or str(rule.period.period_end.year) not in quote
        or any(
            word not in quote.lower()
            for word in ("depreciation", "amortization", "discontinued")
        )
        or amounts[component.parsed_fact_digest] < 0
        or amounts[exclusion.consolidated_base_fact_digest]
        < amounts[component.parsed_fact_digest]
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DEPRECIATION_EXCLUSION_MISMATCH",
            "depreciation exclusion requires its exact consolidated base and original discontinued classification",
        )


def _validate_swap_exclusion(
    rules: AccountingRoleRules,
    rule: AccountingPeriodRuleV1,
    sources: dict[str, ParsedXbrlFactV1],
    amounts: dict[str, Decimal],
) -> None:
    exclusions = tuple(
        item
        for item in rule.components
        if isinstance(item, AccountingComponentV1)
        and item.accrued_interest_swap_exclusion is not None
    )
    if not exclusions:
        return
    if (
        len(exclusions) != 1
        or rules.normalized_field != "accrued_operating_liabilities"
        or not rule.period.instant
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DERIVATIVE_EXCLUSION_MISMATCH",
            "one interest swap exclusion requires an instant accrued operating role",
        )
    component = exclusions[0]
    exclusion = component.accrued_interest_swap_exclusion
    assert exclusion is not None
    positive = {item.parsed_fact_digest for item in rule.components if item.sign == 1}
    total = sources[component.parsed_fact_digest]
    base = sources.get(exclusion.accrued_base_fact_digest)
    noncurrent = sources.get(exclusion.noncurrent_fact_digest)
    passage = sources[exclusion.classification_passage.parsed_fact_digest]
    quote = exclusion.classification_passage.exact_quote
    if (
        component.sign != -1
        or total.concept
        != "us-gaap:InterestRateDerivativeInstrumentsNotDesignatedAsHedgingInstrumentsLiabilityAtFairValue"
        or total.dimensions != exclusion.dimensions
        or base is None
        or base.concept != "us-gaap:AccruedLiabilitiesCurrent"
        or exclusion.accrued_base_fact_digest not in positive
        or noncurrent is None
        or noncurrent.concept
        != "us-gaap:DerivativeInstrumentsAndHedgesLiabilitiesNoncurrent"
        or exclusion.noncurrent_fact_digest not in positive
        or passage.is_numeric
        or passage.concept
        != "us-gaap:ScheduleOfDerivativeInstrumentsInStatementOfFinancialPositionFairValueTextBlock"
        or passage.instant is not None
        or passage.period_start is None
        or passage.period_end is None
        or passage.period_end < rule.period.period_end
        or quote not in passage.value
        or "Accrued expenses" not in quote
        or "Other noncurrent liabilities" not in quote
        or str(rule.period.period_end.year) not in quote
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DERIVATIVE_EXCLUSION_MISMATCH",
            "swap exclusion requires its exact accrued base, noncurrent pair and original classification passage",
        )
    current = (
        amounts[component.parsed_fact_digest]
        - amounts[exclusion.noncurrent_fact_digest]
    )
    accrued = amounts[exclusion.accrued_base_fact_digest]
    if (
        min(
            amounts[component.parsed_fact_digest],
            amounts[exclusion.noncurrent_fact_digest],
            accrued,
        )
        < 0
        or not Decimal("0") <= current <= accrued
        or sum(
            (amounts[item.parsed_fact_digest] * item.sign for item in rule.components),
            Decimal("0"),
        )
        < 0
    ):
        raise AccountingRoleError(
            "ACCOUNTING_DERIVATIVE_EXCLUSION_MISMATCH",
            "current swap exclusion must fit the original nonnegative accrued balance",
        )
