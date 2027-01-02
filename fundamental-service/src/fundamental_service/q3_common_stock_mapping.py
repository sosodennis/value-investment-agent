"""Source-bound CVR Q3 common shares mapped to its listed common security."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1, fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ReleaseModel
from .facts import CanonicalMappingV1, MappingObservationScopeV1
from .serialization import sha256_digest

Q3_COMMON_SHARES_ACCESSION = "0000019871-26-000025"
Q3_COMMON_SHARES_CIK = "0000019871"
Q3_COMMON_SHARES_PERIOD_END = date(2026, 9, 30)
Q3_COMMON_SHARES_MEASUREMENT_DATE = date(2026, 11, 4)
Q3_COMMON_SHARES_RAW_CONTENT_HASH = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
Q3_COMMON_SHARES_PARSER_INPUT_HASH = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
Q3_COMMON_SHARES_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
Q3_COMMON_SHARES_VALIDATION_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
Q3_COMMON_SHARES_CONCEPT = "dei:EntityCommonStockSharesOutstanding"
Q3_COMMON_SHARES_FIELD: Literal["common_shares_outstanding"] = (
    "common_shares_outstanding"
)
_DEI_NAMESPACE = "http://xbrl.sec.gov/dei/2026"
_SECURITY_TITLE = "dei:Security12bTitle"
_TRADING_SYMBOL = "dei:TradingSymbol"
_SECURITY_EXCHANGE = "dei:SecurityExchangeName"
_GAAP_COMMON_SHARES = "us-gaap:CommonStockSharesOutstanding"
_GAAP_ISSUED_SHARES = "us-gaap:CommonStockSharesIssued"
_GAAP_TREASURY_SHARES = "us-gaap:TreasuryStockCommonShares"
_GAAP_NAMESPACES = frozenset(
    f"http://fasb.org/us-gaap/{year}" for year in range(2023, 2027)
)


class QuarterlyCommonSharesMappingDecisionV1(ReleaseModel):
    """A Q3 common-share mapping decision without release authority."""

    protocol: Literal["fundamental.quarterly-common-shares-decision.v1"] = (
        "fundamental.quarterly-common-shares-decision.v1"
    )
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    normalized_field: Literal["common_shares_outstanding"] = Q3_COMMON_SHARES_FIELD
    status: Literal["approved", "abstain"]
    reason_codes: tuple[str, ...] = ()
    value: Decimal | None = None
    unit: str | None = None
    instant: date | None = None
    security_id: str | None = None
    security_title: str | None = None
    security_exchange: str | None = None
    eligible_observation_digests: tuple[str, ...] = ()
    rejected_observation_digests: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    artifact_ids: tuple[str, ...] = ()
    mapping: CanonicalMappingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def decision_is_coherent(self) -> "QuarterlyCommonSharesMappingDecisionV1":
        if self.status == "approved":
            if self.reason_codes or self.mapping is None:
                raise ValueError("approved common-share decisions require one mapping")
            if (
                self.value is None
                or self.unit != "xbrli:shares"
                or self.instant is None
                or not self.security_id
                or not self.security_title
                or not self.security_exchange
            ):
                raise ValueError("approved common-share decisions require share scope")
            if not self.eligible_observation_digests or not self.evidence_refs:
                raise ValueError("approved common-share decisions require evidence")
        elif self.mapping is not None or not self.reason_codes:
            raise ValueError("abstained common-share decisions retain reasons only")
        for values, label in (
            (self.eligible_observation_digests, "eligible observation digests"),
            (self.rejected_observation_digests, "rejected observation digests"),
            (self.evidence_refs, "evidence refs"),
            (self.artifact_ids, "artifact IDs"),
        ):
            if values != tuple(sorted(set(values))):
                raise ValueError(f"common-share {label} must be ordered and unique")
        return self

    @property
    def artifact_id(self) -> str:
        return f"quarterly-common-shares-decision-v1:{sha256_digest(self)}"


def _facts_for(
    report: ArelleParseReportV1, concept: str
) -> tuple[ParsedXbrlFactV1, ...]:
    return tuple(fact for fact in report.facts if fact.concept == concept)


def _identity_value(
    report: ArelleParseReportV1,
    concept: str,
    *,
    cik: str,
    period_end: date,
) -> tuple[str | None, tuple[str, ...]]:
    facts = _facts_for(report, concept)
    if not facts:
        return None, ("MAPPING_Q3_COMMON_SHARES_SECURITY_IDENTITY_MISSING",)
    if any(
        fact.namespace_uri != _DEI_NAMESPACE
        or fact.entity_scheme != "http://www.sec.gov/CIK"
        or fact.entity_identifier != cik
        or fact.dimensions
        or fact.consolidation_scope != "consolidated"
        or fact.security_scope != "unspecified"
        or fact.is_numeric
        or fact.unit is not None
        or fact.instant is not None
        or fact.period_start != date(2026, 1, 1)
        or fact.period_end != period_end
        for fact in facts
    ):
        return None, ("MAPPING_Q3_COMMON_SHARES_SECURITY_IDENTITY_INVALID",)
    values = {" ".join(fact.value.split()) for fact in facts}
    if len(values) != 1 or not next(iter(values)):
        return None, ("MAPPING_Q3_COMMON_SHARES_SECURITY_IDENTITY_CONFLICT",)
    return next(iter(values)), ()


def _share_value(fact: ParsedXbrlFactV1) -> Decimal | None:
    try:
        value = Decimal(fact.value)
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite() or value < 0:
        return None
    return value


def _statement_share_observation_is_eligible(
    fact: ParsedXbrlFactV1,
    *,
    cik: str,
    available_at: datetime,
    cutoff_at: datetime,
) -> str | None:
    if (
        fact.namespace_uri not in _GAAP_NAMESPACES
        or fact.entity_scheme != "http://www.sec.gov/CIK"
        or fact.entity_identifier != cik
        or not fact.is_numeric
        or fact.unit != "xbrli:shares"
        or fact.dimensions
        or fact.consolidation_scope != "consolidated"
        or fact.security_scope != "unspecified"
        or fact.instant != Q3_COMMON_SHARES_PERIOD_END
        or fact.period_start is not None
        or fact.period_end is not None
        or (
            fact.decimals != "INF"
            and re.fullmatch(r"-?[0-9]+", fact.decimals or "") is None
        )
    ):
        return "MAPPING_Q3_COMMON_SHARES_STATEMENT_SCOPE_INVALID"
    if fact.instant > cutoff_at.date():
        return "MAPPING_Q3_COMMON_SHARES_PERIOD_AFTER_CUTOFF"
    if fact.instant > available_at.date():
        return "MAPPING_Q3_COMMON_SHARES_OBSERVATION_AFTER_AVAILABILITY"
    if _share_value(fact) is None:
        return "MAPPING_Q3_COMMON_SHARES_VALUE_INVALID"
    return None


def _statement_share_component_value(
    report: ArelleParseReportV1,
    concept: str,
    *,
    available_at: datetime,
    cutoff_at: datetime,
) -> tuple[Decimal | None, str | None]:
    facts = tuple(
        fact
        for fact in _facts_for(report, concept)
        if fact.instant == Q3_COMMON_SHARES_PERIOD_END and not fact.dimensions
    )
    if not facts:
        return None, "MAPPING_Q3_COMMON_SHARES_STATEMENT_COMPONENT_MISSING"
    for fact in facts:
        reason = _statement_share_observation_is_eligible(
            fact,
            cik=Q3_COMMON_SHARES_CIK,
            available_at=available_at,
            cutoff_at=cutoff_at,
        )
        if reason is not None:
            return None, reason
    values = {_share_value(fact) for fact in facts}
    if None in values:
        return None, "MAPPING_Q3_COMMON_SHARES_VALUE_INVALID"
    if len(values) != 1:
        return None, "MAPPING_Q3_COMMON_SHARES_STATEMENT_CONFLICT"
    value = next(iter(values))
    assert value is not None
    return value, None


def _share_observation_is_eligible(
    fact: ParsedXbrlFactV1,
    *,
    cik: str,
    available_at: datetime,
    cutoff_at: datetime,
) -> str | None:
    if (
        fact.namespace_uri != _DEI_NAMESPACE
        or fact.entity_scheme != "http://www.sec.gov/CIK"
        or fact.entity_identifier != cik
    ):
        return "MAPPING_Q3_COMMON_SHARES_IDENTITY_MISMATCH"
    if (
        not fact.is_numeric
        or fact.unit != "xbrli:shares"
        or fact.dimensions
        or fact.consolidation_scope != "consolidated"
        or fact.security_scope != "unspecified"
        or fact.period_start is not None
        or fact.period_end is not None
        or fact.instant is None
        or (
            fact.decimals != "INF"
            and re.fullmatch(r"-?[0-9]+", fact.decimals or "") is None
        )
    ):
        return "MAPPING_Q3_COMMON_SHARES_SCOPE_INVALID"
    if fact.instant > cutoff_at.date():
        return "MAPPING_Q3_COMMON_SHARES_PERIOD_AFTER_CUTOFF"
    if fact.instant > available_at.date():
        return "MAPPING_Q3_COMMON_SHARES_OBSERVATION_AFTER_AVAILABILITY"
    if _share_value(fact) is None:
        return "MAPPING_Q3_COMMON_SHARES_VALUE_INVALID"
    return None


def map_q3_common_shares(
    report: ArelleParseReportV1,
    *,
    source_revision: str,
    evaluator_id: str,
    expected_security_id: str,
    raw_content_hash: str = Q3_COMMON_SHARES_RAW_CONTENT_HASH,
    parser_input_hash: str = Q3_COMMON_SHARES_PARSER_INPUT_HASH,
    parser_fact_digest: str = Q3_COMMON_SHARES_PARSER_FACT_DIGEST,
    report_artifact_hash: str,
    available_at: datetime,
    cutoff_at: datetime,
    artifact_ids: tuple[str, ...] = (),
) -> QuarterlyCommonSharesMappingDecisionV1:
    """Select the CVR period-end common-share count and listed security identity."""
    request_digest = sha256_digest(
        {
            "source_revision": source_revision,
            "evaluator_id": evaluator_id,
            "expected_security_id": expected_security_id,
            "raw_content_hash": raw_content_hash,
            "parser_input_hash": parser_input_hash,
            "parser_fact_digest": parser_fact_digest,
            "report_artifact_hash": report_artifact_hash,
            "available_at": available_at,
            "cutoff_at": cutoff_at,
        }
    )
    evidence_refs = tuple(
        sorted(
            {
                raw_content_hash,
                parser_input_hash,
                parser_fact_digest,
                report_artifact_hash,
            }
        )
    )

    def abstain(code: str) -> QuarterlyCommonSharesMappingDecisionV1:
        return QuarterlyCommonSharesMappingDecisionV1(
            request_digest=request_digest,
            source_revision=source_revision,
            evaluator_id=evaluator_id,
            status="abstain",
            reason_codes=(code,),
            evidence_refs=evidence_refs,
            artifact_ids=artifact_ids,
        )

    if cutoff_at.tzinfo is None or cutoff_at.utcoffset() is None:
        return abstain("MAPPING_Q3_COMMON_SHARES_CUTOFF_UNAWARE")
    if available_at.tzinfo is None or available_at.utcoffset() is None:
        return abstain("MAPPING_Q3_COMMON_SHARES_AVAILABILITY_UNAWARE")
    if available_at > cutoff_at:
        return abstain("MAPPING_Q3_COMMON_SHARES_SOURCE_AFTER_CUTOFF")
    if (
        raw_content_hash != Q3_COMMON_SHARES_RAW_CONTENT_HASH
        or parser_input_hash != Q3_COMMON_SHARES_PARSER_INPUT_HASH
        or parser_fact_digest != Q3_COMMON_SHARES_PARSER_FACT_DIGEST
    ):
        return abstain("MAPPING_Q3_COMMON_SHARES_SOURCE_IDENTITY_MISMATCH")
    if report.validation_profile_digest != Q3_COMMON_SHARES_VALIDATION_PROFILE_DIGEST:
        return abstain("MAPPING_Q3_COMMON_SHARES_VALIDATION_PROFILE_MISMATCH")
    if not report.offline:
        return abstain("MAPPING_Q3_COMMON_SHARES_REPORT_NOT_OFFLINE")
    if report.source_content_hash != parser_input_hash:
        return abstain("MAPPING_Q3_COMMON_SHARES_PARSER_INPUT_MISMATCH")
    if fact_semantic_digest(report) != parser_fact_digest:
        return abstain("MAPPING_Q3_COMMON_SHARES_FACT_DIGEST_MISMATCH")
    if report.blocking_finding_codes():
        return abstain("MAPPING_Q3_COMMON_SHARES_PARSER_VALIDATION_BLOCKED")
    if Q3_COMMON_SHARES_PERIOD_END > cutoff_at.date():
        return abstain("MAPPING_Q3_COMMON_SHARES_PERIOD_AFTER_CUTOFF")

    identity_values = tuple(
        _identity_value(
            report,
            concept,
            cik=Q3_COMMON_SHARES_CIK,
            period_end=Q3_COMMON_SHARES_PERIOD_END,
        )
        for concept in (_SECURITY_TITLE, _TRADING_SYMBOL, _SECURITY_EXCHANGE)
    )
    for _, reasons in identity_values:
        if reasons:
            return abstain(reasons[0])
    security_title = identity_values[0][0]
    security_id = identity_values[1][0]
    security_exchange = identity_values[2][0]
    assert security_title is not None
    assert security_id is not None
    assert security_exchange is not None
    if security_id != expected_security_id:
        return abstain("MAPPING_Q3_COMMON_SHARES_SECURITY_MISMATCH")
    if "common stock" not in security_title.lower():
        return abstain("MAPPING_Q3_COMMON_SHARES_SECURITY_TYPE_UNSUPPORTED")

    statement_shares = tuple(
        fact
        for fact in _facts_for(report, _GAAP_COMMON_SHARES)
        if fact.instant == Q3_COMMON_SHARES_PERIOD_END and not fact.dimensions
    )
    selected_concept = Q3_COMMON_SHARES_CONCEPT
    if statement_shares:
        for fact in statement_shares:
            reason = _statement_share_observation_is_eligible(
                fact,
                cik=Q3_COMMON_SHARES_CIK,
                available_at=available_at,
                cutoff_at=cutoff_at,
            )
            if reason is not None:
                return abstain(reason)
        selected = statement_shares
        measurement_date = Q3_COMMON_SHARES_PERIOD_END
        selected_concept = _GAAP_COMMON_SHARES
    else:
        shares = _facts_for(report, Q3_COMMON_SHARES_CONCEPT)
        if not shares:
            return abstain("MAPPING_Q3_COMMON_SHARES_EVIDENCE_MISSING")
        latest_instant = max(
            (fact.instant for fact in shares if fact.instant is not None),
            default=None,
        )
        if latest_instant is None:
            return abstain("MAPPING_Q3_COMMON_SHARES_SCOPE_INVALID")
        measurement_date = latest_instant
        selected = tuple(fact for fact in shares if fact.instant == latest_instant)
        for fact in selected:
            reason = _share_observation_is_eligible(
                fact,
                cik=Q3_COMMON_SHARES_CIK,
                available_at=available_at,
                cutoff_at=cutoff_at,
            )
            if reason is not None:
                return abstain(reason)
        if measurement_date != Q3_COMMON_SHARES_MEASUREMENT_DATE:
            return abstain("MAPPING_Q3_COMMON_SHARES_MEASUREMENT_DATE_MISMATCH")
    values = {_share_value(fact) for fact in selected}
    if None in values:
        return abstain("MAPPING_Q3_COMMON_SHARES_VALUE_INVALID")
    if len(values) != 1:
        return abstain(
            "MAPPING_Q3_COMMON_SHARES_STATEMENT_CONFLICT"
            if selected_concept == _GAAP_COMMON_SHARES
            else "MAPPING_Q3_COMMON_SHARES_CONFLICT"
        )
    value = next(iter(values))
    assert value is not None
    if selected_concept == _GAAP_COMMON_SHARES:
        issued_shares, reason = _statement_share_component_value(
            report,
            _GAAP_ISSUED_SHARES,
            available_at=available_at,
            cutoff_at=cutoff_at,
        )
        if reason is not None:
            return abstain(reason)
        treasury_shares, reason = _statement_share_component_value(
            report,
            _GAAP_TREASURY_SHARES,
            available_at=available_at,
            cutoff_at=cutoff_at,
        )
        if reason is not None:
            return abstain(reason)
        assert issued_shares is not None and treasury_shares is not None
        if issued_shares - treasury_shares != value:
            return abstain("MAPPING_Q3_COMMON_SHARES_STATEMENT_CONFLICT")
    eligible = tuple(sorted({sha256_digest(fact) for fact in selected}))
    identity_digests = tuple(
        sha256_digest(fact)
        for concept in (_SECURITY_TITLE, _TRADING_SYMBOL, _SECURITY_EXCHANGE)
        for fact in _facts_for(report, concept)
    )
    evidence = tuple(sorted(set(evidence_refs) | set(identity_digests)))
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="quarterly-common-shares-" + request_digest,
        source_concept=selected_concept,
        normalized_field=Q3_COMMON_SHARES_FIELD,
        mapping_version="quarterly-cvr-common-shares-v1",
        anchor_concept=_GAAP_COMMON_SHARES,
        confidence="high",
        evidence_refs=evidence,
        reviewer=f"automatic:{evaluator_id}",
        status="approved",
        security_scope="issuer",
        observation_scope=MappingObservationScopeV1(
            issuer_id=Q3_COMMON_SHARES_CIK,
            accession_number=Q3_COMMON_SHARES_ACCESSION,
            raw_content_hash=raw_content_hash,
            parser_input_hash=parser_input_hash,
            parser_replay_digest=report.replay_digest(),
            observation_digests=eligible,
        ),
    )
    return QuarterlyCommonSharesMappingDecisionV1(
        request_digest=request_digest,
        source_revision=source_revision,
        evaluator_id=evaluator_id,
        status="approved",
        value=value,
        unit="xbrli:shares",
        instant=measurement_date,
        security_id=security_id,
        security_title=security_title,
        security_exchange=security_exchange,
        eligible_observation_digests=eligible,
        evidence_refs=evidence,
        artifact_ids=artifact_ids,
        mapping=mapping,
    )
