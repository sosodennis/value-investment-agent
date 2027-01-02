"""Current debt from the two disjoint standard original-term carrying totals."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .accounting_roles import (
    AbsencePassageV1,
    AccountingComponentV1,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleError,
    AccountingRoleRules,
    AccountingRoleRuleSetV1,
    CurrentDebtClassificationV1,
    CurrentDebtNarrativePassageV1,
    CurrentDebtPriorInstrumentEvidenceV1,
    CurrentDebtReferenceObservationV1,
    IssuerAccountingRoleRuleSetV1,
    evaluate_period_rule,
)
from .arelle_parser import fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .facts import select_fact
from .original_issuer import OriginalIssuerEvidenceV1
from .parser_action_contracts import ParserBuildIdentityV1
from .sec_rebuild import parsed_facts_to_candidates
from .serialization import sha256_digest
from .source_errors import SnapshotError

CURRENT_DEBT = "components:CurrentDebtOriginalTermTotals"
ROLE = "current_interest_bearing_debt"
_CONCEPTS = ("us-gaap:LongTermDebtCurrent", "us-gaap:ShortTermBorrowings")
_NAMESPACES = frozenset(f"http://fasb.org/us-gaap/{year}" for year in range(2023, 2027))
_POLICY = "standard-current-debt-original-term-totals-v1"
_CVR_POLICY = "cvr-current-debt-source-bound-v1"
CVR_Q3_MATURITY_DATE = date(2027, 7, 31)
CVR_Q3_MATURITY_FACT_DIGEST = (
    "8973eab2446075d2af86ea75bfeb69b63ab44561261e6bfd3bda937f01a599c2"
)
CVR_Q3_TOTAL_DEBT_FACT_DIGEST = (
    "45fc3711a73c58bef5884f38b314fb7c0404592f1aca30fbfef8244979252514"
)
_Q2_ACCESSION = "0000019871-26-000022"
_Q3_ACCESSION = "0000019871-26-000025"
_Q2_PRIMARY = "cvr-20260630.htm"
_Q3_PRIMARY = "cvr-20260930.htm"
_Q2_RAW_HASH = "39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7"
_Q3_RAW_HASH = "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
_Q2_PARSER_HASH = "0c71ed6e3b3c056783aac9d4d584882b2f70c244156f2a8c12e167359ebe7af3"
_Q3_PARSER_HASH = "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
_Q2_FACT_DIGEST = "a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe"
_Q3_FACT_DIGEST = "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
_Q2_CURRENT_DEBT_FACTS = frozenset(
    {
        "d5c042973c2a99a8841bd8f95029789ff6eb76a1ca3727fb01f045d31564d30d",
        "303664883b260e4fd904176065ba79be78021b88dd8b2c0fe640a7570c146b1e",
        "bae6130bcbe9dcf42ce591e2f04193dd9bc6e6278ad06741a751215af5ca3f08",
        "4181f9355343327aff21324e890bbbdd16caa4bbc45ee514ab287a38a5f18441",
        "d415f746a56fdfcc5005b0bdc8f464fe9877926eeea495d13cbdcbe7aaf23115",
    }
)
_Q3_CURRENT_DEBT_FACTS = frozenset(
    {
        "e014ff111c5151975a4bc50c057fdd308b9d5ad658bb46dfb7322d6779cd6e0e",
        "4e205fe3dd341c95266fdfa77152d212820adabc6236e4bb327459e911f21df8",
        "b23878ced867ebda5efa2b6db7a49cbece84f73cd075d9441e924a7f6390791c",
        "e66e3a8c15d73bb3d94f335785c433bd16f94d56e8d6ac2dca06dffec22fe2c5",
        "afec9ce735b7221441ef7198b7b1784bc5f0b86c26205005f4d9271800b7c37e",
        "0e88a2f4a8aa5702e23cb5529aa86f4e0550fb9686ddc2c9c24ef8e1ab533756",
        "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
        "fb2f3639b8797a4caecd5fc7679f61b62f3925636f59f0375d03ba7233f30b54",
        "8973eab2446075d2af86ea75bfeb69b63ab44561261e6bfd3bda937f01a599c2",
        "45fc3711a73c58bef5884f38b314fb7c0404592f1aca30fbfef8244979252514",
        "f98ada6bd30ac46fa6124ccd6e44364403def6ceeee4a6af7e1fbc6d31b1749c",
    }
)
_Q3_BALANCE_SHEET_CURRENT_LIABILITY_FACT = (
    "e014ff111c5151975a4bc50c057fdd308b9d5ad658bb46dfb7322d6779cd6e0e"
)
_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)


class CurrentDebtParserSourceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    cik: str = Field(pattern=r"^[0-9]{10}$")
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: Literal["10-Q"]
    primary_document: str = Field(min_length=1)
    uri: str = Field(min_length=1)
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
    available_at: datetime
    captured_at: datetime
    cutoff_at: datetime
    period_end: date
    facts: tuple[ParsedXbrlFactV1, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def exact_source_binding(self) -> "CurrentDebtParserSourceV1":
        if any(
            value.tzinfo is None or value.utcoffset() is None
            for value in (self.available_at, self.captured_at, self.cutoff_at)
        ):
            raise ValueError("quarterly current debt source timestamps must be aware")
        expected = (
            (
                _Q2_ACCESSION,
                _Q2_PRIMARY,
                "https://www.sec.gov/Archives/edgar/data/19871/000001987126000022/cvr-20260630.htm",
                _Q2_RAW_HASH,
                _Q2_PARSER_HASH,
                _Q2_FACT_DIGEST,
                date(2026, 6, 30),
                datetime.fromisoformat("2026-08-06T21:07:25+00:00"),
            )
            if self.accession_number == _Q2_ACCESSION
            else (
                _Q3_ACCESSION,
                _Q3_PRIMARY,
                "https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/cvr-20260930.htm",
                _Q3_RAW_HASH,
                _Q3_PARSER_HASH,
                _Q3_FACT_DIGEST,
                date(2026, 9, 30),
                datetime.fromisoformat("2026-11-06T16:31:34+00:00"),
            )
        )
        expected_fact_digests = (
            _Q2_CURRENT_DEBT_FACTS
            if self.accession_number == _Q2_ACCESSION
            else _Q3_CURRENT_DEBT_FACTS
        )
        fact_digests = tuple(sha256_digest(fact) for fact in self.facts)
        if (
            self.cik != "0000019871"
            or self.accession_number != expected[0]
            or self.primary_document != expected[1]
            or self.uri != expected[2]
            or self.raw_content_hash != expected[3]
            or self.parser_input_hash != expected[4]
            or self.parser_fact_digest != expected[5]
            or self.period_end != expected[6]
            or self.available_at != expected[7]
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
            or self.parser_version != "2.47.4"
            or self.validation_profile_digest != _VALIDATION_PROFILE_DIGEST
            or self.available_at > self.cutoff_at
            or self.available_at > self.captured_at
            or self.captured_at < self.available_at
            or tuple(sha256_digest(fact) for fact in self.facts)
            != tuple(sorted({sha256_digest(fact) for fact in self.facts}))
            or any(fact.entity_identifier != self.cik for fact in self.facts)
            or frozenset(fact_digests) != expected_fact_digests
        ):
            raise ValueError("quarterly current debt source identity differs")
        return self


def cvr_current_debt_parser_facts(
    accession_number: str,
    report_facts: tuple[ParsedXbrlFactV1, ...],
) -> tuple[ParsedXbrlFactV1, ...]:
    """Select the exact retained observations owned by the CVR debt rule."""
    expected = (
        _Q2_CURRENT_DEBT_FACTS
        if accession_number == _Q2_ACCESSION
        else _Q3_CURRENT_DEBT_FACTS
        if accession_number == _Q3_ACCESSION
        else None
    )
    if expected is None:
        raise ValueError("unsupported CVR current-debt accession")
    selected: dict[str, ParsedXbrlFactV1] = {}
    for fact in report_facts:
        digest = sha256_digest(fact)
        if digest not in expected:
            continue
        if digest in selected:
            raise ValueError("CVR current-debt parser evidence repeats an observation")
        selected[digest] = fact
    if set(selected) != set(expected):
        raise ValueError("CVR current-debt parser evidence is incomplete")
    return tuple(selected[digest] for digest in sorted(expected))


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _visible_text(value: str) -> str:
    parser = _VisibleText()
    parser.feed(value)
    return " ".join("".join(parser.parts).split())


def _fact(
    source: CurrentDebtParserSourceV1,
    *,
    concept: str,
    instant: date | None = None,
    dimension_member: str | None = None,
    dimensionless: bool = False,
) -> ParsedXbrlFactV1 | None:
    candidates = tuple(
        fact
        for fact in source.facts
        if fact.concept == concept
        and (instant is None or fact.instant == instant)
        and (not dimensionless or not fact.dimensions)
        and (
            dimension_member is None
            or any(member == dimension_member for _, member in fact.dimensions)
        )
    )
    return candidates[0] if len(candidates) == 1 else None


def _passage(
    source: CurrentDebtParserSourceV1,
    *,
    concept: str,
    quote: str,
    disposition: Literal["supporting", "excluded"],
    reason_code: Literal[
        "identifies_single_term_loan",
        "states_period_end_outstanding_amount",
        "identifies_related_party_lender",
        "states_related_party_period_end_outstanding_amount",
        "stale_fair_value_note_label",
        "prior_facility_paid_off_before_current_measurement",
    ],
) -> CurrentDebtNarrativePassageV1 | None:
    facts = tuple(
        fact for fact in source.facts if fact.concept == concept and not fact.is_numeric
    )
    if len(facts) != 1:
        return None
    text = _visible_text(facts[0].value)
    if quote not in text:
        return None
    return CurrentDebtNarrativePassageV1(
        parsed_fact_digest=sha256_digest(facts[0]),
        exact_quote=quote,
        quote_sha256=hashlib.sha256(quote.encode("utf-8")).hexdigest(),
        disposition=disposition,
        reason_code=reason_code,
    )


def _cvr_prior_instrument(
    source: CurrentDebtParserSourceV1,
) -> CurrentDebtPriorInstrumentEvidenceV1 | None:
    old_balance = _fact(
        source,
        concept="us-gaap:LinesOfCreditCurrent",
        instant=date(2026, 6, 30),
        dimensionless=True,
    )
    old_dimension = _fact(
        source,
        concept="us-gaap:LinesOfCreditCurrent",
        instant=date(2026, 6, 30),
        dimension_member="cvr:MarchTwentyTwentyFiveCreditAgreementMember",
    )
    face = _fact(
        source,
        concept="us-gaap:DebtInstrumentFaceAmount",
        instant=date(2026, 7, 31),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    text_fact = next(
        (
            fact
            for fact in source.facts
            if fact.concept == "us-gaap:DebtDisclosureTextBlock"
        ),
        None,
    )
    related_fact = next(
        (
            fact
            for fact in source.facts
            if fact.concept == "us-gaap:RelatedPartyTransactionsDisclosureTextBlock"
        ),
        None,
    )
    quote = (
        "On July 31, 2026, the Company paid off the amounts outstanding under the "
        "March 2025 Credit Agreement and terminated this agreement."
    )
    if (
        old_balance is None
        or old_dimension is None
        or face is None
        or text_fact is None
        or related_fact is None
    ):
        return None
    text = _visible_text(text_fact.value)
    if quote not in text:
        return None
    return CurrentDebtPriorInstrumentEvidenceV1(
        issuer_id=source.cik,
        accession_number=source.accession_number,
        form=source.form,
        primary_document=source.primary_document,
        source_uri=source.uri,
        raw_content_hash=source.raw_content_hash,
        parser_input_hash=source.parser_input_hash,
        parser_report_artifact_hash=source.parser_report_artifact_hash,
        parser_action_delivery_artifact_id=source.parser_action_delivery_artifact_id,
        parser_result_artifact_id=source.parser_result_artifact_id,
        parser_action_use_artifact_id=source.parser_action_use_artifact_id,
        parser_fact_digest=source.parser_fact_digest,
        parser_version=source.parser_version,
        parser_build=source.parser_build,
        validation_profile_digest=source.validation_profile_digest,
        source_available_at=source.available_at,
        source_captured_at=source.captured_at,
        cutoff_at=source.cutoff_at,
        measurement_period_end=date(2026, 6, 30),
        paid_off_at=date(2026, 7, 31),
        old_facility_fact_digests=tuple(
            sorted((sha256_digest(old_balance), sha256_digest(old_dimension)))
        ),
        new_note_face_amount_fact_digest=sha256_digest(face),
        debt_disclosure_fact_digest=sha256_digest(text_fact),
        related_party_disclosure_fact_digest=sha256_digest(related_fact),
        paid_off_quote=quote,
        paid_off_quote_sha256=hashlib.sha256(quote.encode("utf-8")).hexdigest(),
    )


def _registered_source_refusal(
    source: CurrentDebtParserSourceV1,
    *,
    expected_accession: str,
) -> str:
    try:
        CurrentDebtParserSourceV1.model_validate_json(source.model_dump_json())
        return ""
    except ValidationError:
        if source.accession_number != expected_accession:
            return "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH"
        expected_q3 = expected_accession == _Q3_ACCESSION
        expected_metadata = (
            {
                "primary_document": _Q3_PRIMARY,
                "uri": "https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/cvr-20260930.htm",
                "raw_content_hash": _Q3_RAW_HASH,
                "parser_input_hash": _Q3_PARSER_HASH,
                "parser_fact_digest": _Q3_FACT_DIGEST,
                "period_end": date(2026, 9, 30),
            }
            if expected_q3
            else {
                "primary_document": _Q2_PRIMARY,
                "uri": "https://www.sec.gov/Archives/edgar/data/19871/000001987126000022/cvr-20260630.htm",
                "raw_content_hash": _Q2_RAW_HASH,
                "parser_input_hash": _Q2_PARSER_HASH,
                "parser_fact_digest": _Q2_FACT_DIGEST,
                "period_end": date(2026, 6, 30),
            }
        )
        if any(
            getattr(source, name) != value for name, value in expected_metadata.items()
        ):
            return "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH"
        if source.cik != "0000019871" or source.available_at > source.cutoff_at:
            return "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH"
        if expected_q3:
            bases = tuple(
                fact
                for fact in source.facts
                if fact.concept == "us-gaap:OtherLiabilitiesCurrent"
            )
            if len(bases) > 1:
                return "MAPPING_CVR_CURRENT_DEBT_OVERLAP_UNRESOLVED"
            if (
                len(bases) != 1
                or bases[0].instant != date(2026, 9, 30)
                or sha256_digest(bases[0]) != _Q3_BALANCE_SHEET_CURRENT_LIABILITY_FACT
            ):
                return "MAPPING_CVR_CURRENT_DEBT_FACT_IDENTITY_MISMATCH"
            expected_debt_text = {
                "1d1edd41ae145f7a16c2d3ca1517570479e21c9887f34ea85ab8d0f786268c8b",
                "fb2f3639b8797a4caecd5fc7679f61b62f3925636f59f0375d03ba7233f30b54",
            }
            actual_debt_text = {
                sha256_digest(fact)
                for fact in source.facts
                if fact.concept
                in {
                    "us-gaap:DebtDisclosureTextBlock",
                    "us-gaap:RelatedPartyTransactionsDisclosureTextBlock",
                }
            }
            if actual_debt_text != expected_debt_text:
                text = " ".join(
                    _visible_text(fact.value)
                    for fact in source.facts
                    if not fact.is_numeric
                )
                if "July 2026 Related Party Note" not in text:
                    return "MAPPING_CVR_CURRENT_DEBT_NOTE_IDENTITY_MISSING"
                return "MAPPING_CVR_CURRENT_DEBT_NARRATIVE_MISMATCH"
            if any(
                fact.concept
                in {
                    "us-gaap:OtherLiabilitiesCurrent",
                    "us-gaap:LongTermDebtCurrent",
                    "us-gaap:ShortTermBorrowings",
                    "us-gaap:DebtInstrumentCarryingAmount",
                    "us-gaap:DebtInstrumentFaceAmount",
                    "us-gaap:LinesOfCreditCurrent",
                }
                and fact.instant in {date(2026, 9, 30), date(2026, 7, 31)}
                and sha256_digest(fact) not in _Q3_CURRENT_DEBT_FACTS
                for fact in source.facts
            ):
                return "MAPPING_CVR_CURRENT_DEBT_OVERLAP_UNRESOLVED"
            return "MAPPING_CVR_CURRENT_DEBT_EVIDENCE_CHANGED"
        return "MAPPING_CVR_CURRENT_DEBT_PRIOR_EVIDENCE_INVALID"


def select_cvr_current_debt(
    q3: CurrentDebtParserSourceV1,
    q2: CurrentDebtParserSourceV1 | None = None,
) -> CurrentDebtSelection:
    q3_refusal = _registered_source_refusal(q3, expected_accession=_Q3_ACCESSION)
    if q3_refusal:
        return CurrentDebtSelection(reason_codes=(q3_refusal,))
    if q2 is not None:
        q2_refusal = _registered_source_refusal(q2, expected_accession=_Q2_ACCESSION)
        if q2_refusal:
            return CurrentDebtSelection(reason_codes=(q2_refusal,))

    base = _fact(
        q3,
        concept="us-gaap:OtherLiabilitiesCurrent",
        instant=date(2026, 9, 30),
        dimensionless=True,
    )
    zero_lines = _fact(
        q3,
        concept="us-gaap:LinesOfCreditCurrent",
        instant=date(2026, 9, 30),
        dimensionless=True,
    )
    related_party_scope = _fact(
        q3,
        concept="us-gaap:OtherLiabilityCurrentRelatedPartyTypeExtensibleEnumeration",
        instant=date(2026, 9, 30),
        dimensionless=True,
    )
    carrying_arrangement = _fact(
        q3,
        concept="us-gaap:DebtInstrumentCarryingAmount",
        instant=date(2026, 9, 30),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    carrying_counterparty = _fact(
        q3,
        concept="us-gaap:DebtInstrumentCarryingAmount",
        instant=date(2026, 9, 30),
        dimension_member="cvr:CRMFundingLLCMember",
    )
    lines_arrangement = _fact(
        q3,
        concept="us-gaap:LinesOfCreditCurrent",
        instant=date(2026, 9, 30),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    face = _fact(
        q3,
        concept="us-gaap:DebtInstrumentFaceAmount",
        instant=date(2026, 7, 31),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    debt_text = _fact(q3, concept="us-gaap:DebtDisclosureTextBlock")
    related_text = _fact(
        q3, concept="us-gaap:RelatedPartyTransactionsDisclosureTextBlock"
    )
    total_debt_text = _fact(
        q3, concept="us-gaap:SubstantialDoubtAboutGoingConcernTextBlock"
    )
    maturity = _fact(
        q3,
        concept="us-gaap:DebtInstrumentMaturityDate",
        dimension_member="cvr:CRMFundingLLCMember",
    )
    prior = _cvr_prior_instrument(q2) if q2 is not None else None
    evidence = (
        base,
        zero_lines,
        related_party_scope,
        carrying_arrangement,
        carrying_counterparty,
        lines_arrangement,
        face,
        debt_text,
        related_text,
        total_debt_text,
        maturity,
        *((prior,) if q2 is not None else ()),
    )
    if any(item is None for item in evidence):
        return CurrentDebtSelection(
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_EVIDENCE_MISSING",)
        )
    assert all(item is not None for item in evidence)
    assert base and zero_lines and related_party_scope and carrying_arrangement
    assert carrying_counterparty and lines_arrangement and face and debt_text
    assert total_debt_text and maturity
    assert related_text
    if q2 is not None:
        assert prior is not None
    if (
        base.unit != "iso4217:USD"
        or base.value != "1500000"
        or base.decimals != "-3"
        or base.dimensions
        or base.instant != date(2026, 9, 30)
        or any(
            fact.value != "1500000"
            for fact in (carrying_arrangement, carrying_counterparty, lines_arrangement)
        )
        or related_party_scope.value
        != "http://fasb.org/us-gaap/2026#RelatedPartyMember"
        or zero_lines.value != "0"
        or maturity.value != "2027-07-31"
        or maturity.period_start != date(2026, 7, 31)
        or maturity.period_end != date(2026, 7, 31)
        or maturity.dimensions
        != (
            (
                "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis",
                "cvr:CRMFundingLLCMember",
            ),
        )
        or date(2027, 7, 31) > date(2027, 9, 30)
        or sha256_digest(maturity) != CVR_Q3_MATURITY_FACT_DIGEST
        or sha256_digest(total_debt_text) != CVR_Q3_TOTAL_DEBT_FACT_DIGEST
    ):
        return CurrentDebtSelection(
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_FACT_IDENTITY_MISMATCH",)
        )
    quotes: tuple[CurrentDebtNarrativePassageV1 | None, ...] = (
        _passage(
            q3,
            concept="us-gaap:DebtDisclosureTextBlock",
            quote='On July 31, 2026, the Company entered into a one-year loan and security agreement with a related party (the "July 2026 Related Party Note"), renewable annually, and consisting of one term loan in the amount of $1,500,000.',
            disposition="supporting",
            reason_code="identifies_single_term_loan",
        ),
        _passage(
            q3,
            concept="us-gaap:DebtDisclosureTextBlock",
            quote="As of September 30, 2026 there were $1,500,000 in borrowings outstanding under the July 2026 Related Party Note.",
            disposition="supporting",
            reason_code="states_period_end_outstanding_amount",
        ),
        _passage(
            q3,
            concept="us-gaap:DebtDisclosureTextBlock",
            quote="The carrying amounts reported in the Condensed Consolidated Balance Sheets for borrowings outstanding under the March 2025 Credit Agreement and June 2026 Related Party Note approximate their fair value due to their short-term nature and being subject to variable interest rates.",
            disposition="excluded",
            reason_code="stale_fair_value_note_label",
        ),
        _passage(
            q3,
            concept="us-gaap:RelatedPartyTransactionsDisclosureTextBlock",
            quote="As described in Note 10. Debt above, on July 31, 2026, the Company entered into a one-year loan and security agreement with CRM Funding, LLC",
            disposition="supporting",
            reason_code="identifies_related_party_lender",
        ),
        _passage(
            q3,
            concept="us-gaap:RelatedPartyTransactionsDisclosureTextBlock",
            quote="As of September 30, 2026 there were $1,500,000 in borrowings outstanding under the loan.",
            disposition="supporting",
            reason_code="states_related_party_period_end_outstanding_amount",
        ),
    )
    if prior is None:
        payoff = _passage(
            q3,
            concept="us-gaap:DebtDisclosureTextBlock",
            quote=(
                "On July 31, 2026, the Company paid off the amounts outstanding "
                "under the March 2025 Credit Agreement and terminated this agreement."
            ),
            disposition="supporting",
            reason_code="prior_facility_paid_off_before_current_measurement",
        )
        if payoff is None:
            return CurrentDebtSelection(
                reason_codes=("MAPPING_CVR_CURRENT_DEBT_NARRATIVE_MISMATCH",)
            )
        quotes = (*quotes, payoff)
    if any(passage is None for passage in quotes):
        if not any(
            "July 2026 Related Party Note" in _visible_text(fact.value)
            for fact in (debt_text, related_text)
        ):
            return CurrentDebtSelection(
                reason_codes=("MAPPING_CVR_CURRENT_DEBT_NOTE_IDENTITY_MISSING",)
            )
        return CurrentDebtSelection(
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_NARRATIVE_MISMATCH",)
        )
    assert all(passage is not None for passage in quotes)
    references = (
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(related_party_scope),
            disposition="corroboration",
            reason_code="related_party_same_context",
        ),
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(carrying_arrangement),
            disposition="corroboration",
            reason_code="same_note_arrangement_dimension",
        ),
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(carrying_counterparty),
            disposition="corroboration",
            reason_code="same_note_counterparty_dimension",
        ),
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(lines_arrangement),
            disposition="corroboration",
            reason_code="same_note_lines_of_credit_representation",
        ),
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(face),
            disposition="excluded",
            reason_code="face_amount_is_not_period_end_carrying_value",
        ),
        CurrentDebtReferenceObservationV1(
            parsed_fact_digest=sha256_digest(zero_lines),
            disposition="excluded",
            reason_code="zero_lines_of_credit_is_not_the_term_loan",
        ),
    )
    classification = CurrentDebtClassificationV1(
        issuer_id=q3.cik,
        accession_number=q3.accession_number,
        form=q3.form,
        primary_document=q3.primary_document,
        source_uri=q3.uri,
        raw_content_hash=q3.raw_content_hash,
        parser_input_hash=q3.parser_input_hash,
        parser_report_artifact_hash=q3.parser_report_artifact_hash,
        parser_action_delivery_artifact_id=q3.parser_action_delivery_artifact_id,
        parser_result_artifact_id=q3.parser_result_artifact_id,
        parser_action_use_artifact_id=q3.parser_action_use_artifact_id,
        parser_fact_digest=q3.parser_fact_digest,
        parser_version=q3.parser_version,
        parser_build=q3.parser_build,
        validation_profile_digest=q3.validation_profile_digest,
        source_available_at=q3.available_at,
        source_captured_at=q3.captured_at,
        cutoff_at=q3.cutoff_at,
        selected_fact_digest=sha256_digest(base),
        selected_context_id=base.context_id,
        selected_value=base.value,
        selected_unit="iso4217:USD",
        selected_decimals=base.decimals,
        measurement_period_end=date(2026, 9, 30),
        note_identity="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
        reference_observations=tuple(
            sorted(references, key=lambda item: item.parsed_fact_digest)
        ),
        narrative_passages=tuple(passage for passage in quotes if passage is not None),
        prior_instrument=prior,
    )
    component = AccountingComponentV1(
        parsed_fact_digest=sha256_digest(base),
        current_debt_classification=classification,
    )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=_CVR_POLICY,
        normalized_field=ROLE,
        issuer_id=q3.cik,
        accession_number=q3.accession_number,
        raw_content_hash=q3.raw_content_hash,
        parser_input_hash=q3.parser_input_hash,
        parser_fact_digest=q3.parser_fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=date(2026, 9, 30), instant=True),
                disposition="classified",
                components=(component,),
                rationale=_CVR_POLICY,
            ),
        ),
    )
    inventory_quote = (
        "The Company's debt consists of $</span><span style=\"font-size:10pt;"
        "font-family:Arial;color:#000000;white-space:pre-wrap;font-kerning:none;"
        'min-width:fit-content;">1,500,000</span><span style="color:#000000;'
        "white-space:pre-wrap;font-size:10pt;font-family:Arial;font-kerning:none;"
        'min-width:fit-content;"> outstanding under the </span><span style="'
        "color:#000000;white-space:pre-wrap;font-size:10pt;font-family:Arial;"
        'font-kerning:none;min-width:fit-content;">July 2026 Related Party Note '
        "at September 30, 2026. "
    )
    long_term_rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version="cvr-q3-long-term-debt-inventory-and-maturity-v1",
        normalized_field="long_term_interest_bearing_debt",
        issuer_id=q3.cik,
        accession_number=q3.accession_number,
        raw_content_hash=q3.raw_content_hash,
        parser_input_hash=q3.parser_input_hash,
        parser_fact_digest=q3.parser_fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=date(2026, 9, 30), instant=True),
                disposition="confirmed_absent",
                absence_passages=(
                    AbsencePassageV1(
                        parsed_fact_digest=sha256_digest(total_debt_text),
                        exact_quote=inventory_quote,
                    ),
                ),
                rationale="cvr-q3-total-debt-inventory-and-current-maturity-v1",
            ),
        ),
    )
    if evaluate_period_rule(
        long_term_rules,
        long_term_rules.periods[0],
        (total_debt_text,),
    ) != Decimal(0):
        return CurrentDebtSelection(
            reason_codes=("MAPPING_CVR_CURRENT_DEBT_INVENTORY_MISMATCH",)
        )
    current_source_references = set(rules.periods[0].source_references())
    selected = tuple(
        fact
        for fact in sorted(q3.facts, key=sha256_digest)
        if sha256_digest(fact) in current_source_references
    )
    try:
        evaluate_period_rule(rules, rules.periods[0], selected)
    except AccountingRoleError as error:
        return CurrentDebtSelection(reason_codes=(error.code,))
    return CurrentDebtSelection(
        rules=rules,
        selected=selected,
        long_term_rules=long_term_rules,
        maturity_date=date(2027, 7, 31),
        maturity_fact_digest=sha256_digest(maturity),
    )


def current_debt_components_present(original: OriginalIssuerEvidenceV1) -> bool:
    """Partial presence must not fall back to a zero-residual classification."""
    return any(
        f.concept in _CONCEPTS and not f.dimensions for f in original.report.facts
    )


@dataclass(frozen=True)
class CurrentDebtSelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    reason_codes: tuple[str, ...] = ()
    long_term_rules: AccountingRoleRules | None = None
    maturity_date: date | None = None
    maturity_fact_digest: str | None = None


def _eligible(fact: ParsedXbrlFactV1, cik: str) -> bool:
    try:
        value = Decimal(fact.value)
    except InvalidOperation:
        return False
    return (
        fact.is_numeric
        and value.is_finite()
        and value >= 0
        and fact.namespace_uri in _NAMESPACES
        and fact.unit == "iso4217:USD"
        and not fact.dimensions
        and fact.consolidation_scope == "consolidated"
        and fact.security_scope in {"issuer", "unspecified"}
        and fact.entity_scheme == "http://www.sec.gov/CIK"
        and re.fullmatch(r"[0-9]{1,10}", fact.entity_identifier or "") is not None
        and int(fact.entity_identifier or "0") == int(cik)
        and fact.instant is not None
        and fact.period_start is None
        and fact.period_end is None
        and re.fullmatch(r"-?[0-9]+", fact.decimals or "") is not None
    )


def select_current_debt(
    original: OriginalIssuerEvidenceV1, *, security_id: str | None = None
) -> CurrentDebtSelection:
    facts = tuple(
        sorted(
            (
                f
                for f in original.report.facts
                if f.concept in _CONCEPTS and not f.dimensions
            ),
            key=sha256_digest,
        )
    )
    if not facts or any(not _eligible(f, original.source.cik) for f in facts):
        return CurrentDebtSelection(
            reason_codes=("MAPPING_CURRENT_DEBT_COMPONENT_INVALID",)
        )
    selected: list[ParsedXbrlFactV1] = []
    periods: list[AccountingPeriodRuleV1] = []
    for instant in sorted({f.instant for f in facts if f.instant is not None}):
        if original.report_period_end is None or instant > original.report_period_end:
            return CurrentDebtSelection(reason_codes=("MAPPING_PERIOD_AFTER_ORIGINAL",))
        components: list[ParsedXbrlFactV1] = []
        for concept in _CONCEPTS:
            matches = tuple(
                f for f in facts if f.concept == concept and f.instant == instant
            )
            if not matches:
                return CurrentDebtSelection(
                    reason_codes=("MAPPING_CURRENT_DEBT_COMPONENT_MISSING",)
                )
            if len({f.namespace_uri for f in matches}) != 1:
                return CurrentDebtSelection(
                    reason_codes=("MAPPING_CURRENT_DEBT_COMPONENT_INVALID",)
                )
            try:
                candidates = parsed_facts_to_candidates(
                    original.report.model_copy(update={"facts": matches}),
                    source=original.source,
                    issuer_id=original.source.cik,
                    normalized_field=concept,
                )
                selection = select_fact(candidates, original.decision_at)
            except SnapshotError as error:
                return CurrentDebtSelection(reason_codes=(error.code,))
            if selection.fact is None:
                return CurrentDebtSelection(
                    reason_codes=tuple(
                        sorted({issue.code for issue in selection.issues})
                    )
                )
            components.append(
                next(
                    f
                    for f in matches
                    if Decimal(f.value) == selection.fact.value
                    and int(f.decimals or "0") == selection.fact.decimals
                )
            )
        if len({f.namespace_uri for f in components}) != 1:
            return CurrentDebtSelection(
                reason_codes=("MAPPING_CURRENT_DEBT_COMPONENT_INVALID",)
            )
        selected.extend(components)
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(period_end=instant, instant=True),
                disposition="derived",
                components=tuple(
                    AccountingComponentV1(parsed_fact_digest=sha256_digest(f))
                    for f in components
                ),
                rationale=_POLICY,
            )
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=_POLICY,
        normalized_field=ROLE,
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
            return CurrentDebtSelection(reason_codes=(error.code,))
    if security_id is not None:
        rules = AccountingRoleRuleSetV1.model_validate(
            {
                **rules.model_dump(exclude={"protocol", "security_id"}),
                "security_id": security_id,
            }
        )
    return CurrentDebtSelection(rules=rules, selected=tuple(selected))
