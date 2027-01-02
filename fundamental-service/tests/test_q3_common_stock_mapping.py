from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.contracts import SourceRecordV1, SourceRole
from fundamental_service.quarterly_capital_fact_set import (
    QuarterlyCapitalFactSetError,
    build_quarterly_capital_fact_set,
)
from fundamental_service.sec_source import SEC_TERMS
from fundamental_service.serialization import sha256_digest
import fundamental_service.q3_common_stock_mapping as common_stock_mapping
from fundamental_service.q3_common_stock_mapping import map_q3_common_shares

CIK = "0000019871"
ACCESSION = "0000019871-26-000025"
PERIOD_END = date(2026, 9, 30)
SHARE_DATE = date(2026, 11, 4)
SECURITY_IDENTITY_PERIOD_START = date(2026, 1, 1)
SECURITY_IDENTITY_PERIOD_END = date(2026, 9, 30)
DEI_NAMESPACE = "http://xbrl.sec.gov/dei/2026"
GAAP_SHARES_CONCEPT = "us-gaap:CommonStockSharesOutstanding"
GAAP_SHARES_NAMESPACE = "http://fasb.org/us-gaap/2026"
ISSUED_SHARES_CONCEPT = "us-gaap:CommonStockSharesIssued"
TREASURY_SHARES_CONCEPT = "us-gaap:TreasuryStockCommonShares"
SHARES_CONCEPT = "dei:EntityCommonStockSharesOutstanding"
SHARES_UNIT = "xbrli:shares"
SHARE_CLASS = "Common Stock, par value $1.00 per share"
TRADING_SYMBOL = "CVR"
EXCHANGE = "NYSEAMER"
CUTOFF = datetime(2026, 12, 26, 8, 30, tzinfo=UTC)
AVAILABLE_AT = datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC)


def _identity_fact(concept: str, value: str) -> ParsedXbrlFactV1:
    return ParsedXbrlFactV1(
        concept=concept,
        namespace_uri=DEI_NAMESPACE,
        value=value,
        context_id="filing-cover-page",
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        period_start=SECURITY_IDENTITY_PERIOD_START,
        period_end=SECURITY_IDENTITY_PERIOD_END,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )


def _share_fact(
    value: str = "966132",
    *,
    context_id: str = "share-count-cover-page",
    change: dict[str, object] | None = None,
) -> ParsedXbrlFactV1:
    fact = ParsedXbrlFactV1(
        concept=SHARES_CONCEPT,
        namespace_uri=DEI_NAMESPACE,
        value=value,
        context_id=context_id,
        unit=SHARES_UNIT,
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        instant=SHARE_DATE,
        decimals="INF",
        is_numeric=True,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )
    return fact.model_copy(update=change or {})


def _statement_share_fact(
    value: str = "966132", *, context_id: str = "balance-sheet-common-shares"
) -> ParsedXbrlFactV1:
    return ParsedXbrlFactV1(
        concept=GAAP_SHARES_CONCEPT,
        namespace_uri=GAAP_SHARES_NAMESPACE,
        value=value,
        context_id=context_id,
        unit=SHARES_UNIT,
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        instant=PERIOD_END,
        decimals="INF",
        is_numeric=True,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )


def _statement_share_components(
    issued: str = "1138096", treasury: str = "171964"
) -> tuple[ParsedXbrlFactV1, ParsedXbrlFactV1]:
    issued_fact = _statement_share_fact(
        issued, context_id="balance-sheet-issued-common-shares"
    ).model_copy(update={"concept": ISSUED_SHARES_CONCEPT})
    treasury_fact = _statement_share_fact(
        treasury, context_id="balance-sheet-treasury-common-shares"
    ).model_copy(update={"concept": TREASURY_SHARES_CONCEPT})
    return issued_fact, treasury_fact


def _report(*share_facts: ParsedXbrlFactV1) -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-dqc-v31.0.3")
    facts = (
        _identity_fact("dei:Security12bTitle", SHARE_CLASS),
        _identity_fact("dei:TradingSymbol", TRADING_SYMBOL),
        _identity_fact("dei:SecurityExchangeName", EXCHANGE),
        *share_facts,
    )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        source_content_hash="b" * 64,
        facts=facts,
    )


@pytest.fixture
def source_report(monkeypatch) -> ArelleParseReportV1:
    report = _report(_share_fact())
    monkeypatch.setattr(
        common_stock_mapping, "Q3_COMMON_SHARES_RAW_CONTENT_HASH", "a" * 64
    )
    monkeypatch.setattr(
        common_stock_mapping, "Q3_COMMON_SHARES_PARSER_INPUT_HASH", "b" * 64
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    return report


def _map(
    report: ArelleParseReportV1,
    *,
    cutoff_at: datetime = CUTOFF,
    available_at: datetime = AVAILABLE_AT,
    expected_security_id: str = TRADING_SYMBOL,
):
    return map_q3_common_shares(
        report,
        source_revision="a" * 40,
        evaluator_id="quarterly-common-stock-owner-v1",
        expected_security_id=expected_security_id,
        raw_content_hash=common_stock_mapping.Q3_COMMON_SHARES_RAW_CONTENT_HASH,
        parser_input_hash=report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="c" * 64,
        available_at=available_at,
        cutoff_at=cutoff_at,
        artifact_ids=("sec-parser-action-report-v1:" + "e" * 64,),
    )


def test_q3_common_shares_bind_count_to_cutoff_and_listed_security(
    monkeypatch, source_report: ArelleParseReportV1
):
    decision = _map(source_report)

    assert decision.status == "approved"
    assert decision.value == Decimal("966132")
    assert decision.unit == SHARES_UNIT
    assert decision.instant == SHARE_DATE
    assert decision.security_id == TRADING_SYMBOL
    assert decision.security_title == SHARE_CLASS
    assert decision.security_exchange == EXCHANGE
    assert decision.eligible_observation_digests == (
        common_stock_mapping.sha256_digest(source_report.facts[-1]),
    )
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "common_shares_outstanding"
    assert decision.mapping.security_scope == "issuer"
    assert decision.mapping.observation_scope is not None
    assert decision.mapping.observation_scope.issuer_id == CIK
    assert decision.mapping.observation_scope.accession_number == ACCESSION
    assert decision.mapping.observation_scope.observation_digests == (
        decision.eligible_observation_digests
    )


def test_q3_common_shares_select_period_end_statement_fact_over_later_cover_fact(
    monkeypatch, source_report: ArelleParseReportV1
):
    statement_fact = _statement_share_fact()
    issued_fact, treasury_fact = _statement_share_components()
    report = source_report.model_copy(
        update={
            "facts": (*source_report.facts, statement_fact, issued_fact, treasury_fact)
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == Decimal("966132")
    assert decision.instant == PERIOD_END
    assert decision.eligible_observation_digests == (
        common_stock_mapping.sha256_digest(statement_fact),
    )
    assert decision.mapping is not None
    assert decision.mapping.source_concept == GAAP_SHARES_CONCEPT
    assert decision.mapping.observation_scope is not None
    assert decision.mapping.observation_scope.observation_digests == (
        decision.eligible_observation_digests
    )


def test_q3_common_shares_refuse_conflicting_period_end_statement_facts(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = source_report.model_copy(
        update={
            "facts": (
                *source_report.facts,
                _statement_share_fact(),
                _statement_share_fact(
                    "966133", context_id="competing-balance-sheet-context"
                ),
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_COMMON_SHARES_STATEMENT_CONFLICT",)


def test_q3_common_shares_refuse_statement_issued_treasury_reconciliation_error(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = source_report.model_copy(
        update={
            "facts": (
                *source_report.facts,
                _statement_share_fact(),
                *_statement_share_components(treasury="171963"),
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_COMMON_SHARES_STATEMENT_CONFLICT",)


@pytest.mark.parametrize("requested_security_id", ("CVR", "OTHER"))
def test_quarterly_fact_set_binds_common_shares_to_requested_security(
    monkeypatch,
    source_report: ArelleParseReportV1,
    requested_security_id: str,
):
    report = source_report.model_copy(
        update={
            "facts": (
                *source_report.facts,
                _statement_share_fact(),
                *_statement_share_components(),
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    report_hash = sha256_digest(report)
    decision = map_q3_common_shares(
        report,
        source_revision="a" * 40,
        evaluator_id="quarterly-common-stock-owner-v1",
        expected_security_id=TRADING_SYMBOL,
        raw_content_hash=common_stock_mapping.Q3_COMMON_SHARES_RAW_CONTENT_HASH,
        parser_input_hash=source_report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash=report_hash,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
        artifact_ids=(f"sec-parser-action-report-v1:{report_hash}",),
    )
    source = SourceRecordV1(
        source_id="sec-filing",
        uri=(
            "https://www.sec.gov/Archives/edgar/data/19871/"
            "000001987126000025/cvr-20260930.htm"
        ),
        role=SourceRole.FILING,
        available_at=AVAILABLE_AT,
        captured_at=datetime(2026, 12, 21, 15, 34, 56, tzinfo=UTC),
        publication_at=AVAILABLE_AT,
        http_status=200,
        media_type="text/html",
        terms_reference=SEC_TERMS,
        content_hash=common_stock_mapping.Q3_COMMON_SHARES_RAW_CONTENT_HASH,
        parser_input_hash=common_stock_mapping.Q3_COMMON_SHARES_PARSER_INPUT_HASH,
        parser_version="2.47.4",
        accession_number=ACCESSION,
        form="10-Q",
        filing_date=AVAILABLE_AT.date(),
        filed_at=AVAILABLE_AT,
        filing_version="original",
        received_size=1,
    )

    if requested_security_id != TRADING_SYMBOL:
        with pytest.raises(QuarterlyCapitalFactSetError) as error:
            build_quarterly_capital_fact_set(
                issuer_id=CIK,
                security_id=requested_security_id,
                currency="USD",
                source=source,
                report=report,
                parser_report_artifact_hash=report_hash,
                decisions=(decision,),
                valuation_timestamp=CUTOFF,
            )
        assert error.value.code == "QUARTERLY_FACT_SET_SECURITY_MISMATCH"
        return

    fact_set = build_quarterly_capital_fact_set(
        issuer_id=CIK,
        security_id=requested_security_id,
        currency="USD",
        source=source,
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=(decision,),
        valuation_timestamp=CUTOFF,
    )

    shares = next(
        fact
        for fact in fact_set.facts
        if fact.normalized_field == "common_shares_outstanding"
    )
    assert shares.value == Decimal("966132")
    assert shares.unit == "xbrli:shares"
    assert shares.instant == PERIOD_END
    assert shares.security_id == TRADING_SYMBOL
    assert "common_shares_outstanding" not in fact_set.missing_evidence


def test_q3_common_shares_retain_equal_duplicate_observations(
    monkeypatch, source_report: ArelleParseReportV1
):
    second = _share_fact(context_id="second-cover-page-context")
    report = _report(source_report.facts[-1], second)
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == Decimal("966132")
    assert decision.eligible_observation_digests == tuple(
        sorted(
            {
                common_stock_mapping.sha256_digest(report.facts[-2]),
                common_stock_mapping.sha256_digest(report.facts[-1]),
            }
        )
    )


def test_q3_common_shares_abstain_on_competing_totals(
    monkeypatch, source_report: ArelleParseReportV1
):
    conflict = _share_fact("966133", context_id="conflicting-cover-page-context")
    report = _report(source_report.facts[-1], conflict)
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_COMMON_SHARES_CONFLICT",)
    assert decision.mapping is None


@pytest.mark.parametrize(
    ("change", "reason"),
    (
        (
            {"entity_identifier": "0000019872"},
            "MAPPING_Q3_COMMON_SHARES_IDENTITY_MISMATCH",
        ),
        ({"unit": "iso4217:USD"}, "MAPPING_Q3_COMMON_SHARES_SCOPE_INVALID"),
        (
            {"dimensions": (("dei:ClassOfStockAxis", "dei:ClassA"),)},
            "MAPPING_Q3_COMMON_SHARES_SCOPE_INVALID",
        ),
        (
            {"instant": date(2026, 12, 27)},
            "MAPPING_Q3_COMMON_SHARES_PERIOD_AFTER_CUTOFF",
        ),
        (
            {"namespace_uri": "https://example.test/dei/2026"},
            "MAPPING_Q3_COMMON_SHARES_IDENTITY_MISMATCH",
        ),
    ),
)
def test_q3_common_shares_preserve_source_identity_refusals(
    monkeypatch,
    source_report: ArelleParseReportV1,
    change: dict[str, object],
    reason: str,
):
    report = _report(_share_fact(change=change))
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (reason,)


def test_q3_common_shares_refuse_changed_security_identity(
    source_report: ArelleParseReportV1,
):
    decision = _map(source_report, expected_security_id="OTHER")

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_COMMON_SHARES_SECURITY_MISMATCH",)


@pytest.mark.parametrize(
    "concept",
    (
        "dei:Security12bTitle",
        "dei:TradingSymbol",
        "dei:SecurityExchangeName",
    ),
)
def test_q3_common_shares_refuse_missing_security_identity_fact(
    monkeypatch,
    source_report: ArelleParseReportV1,
    concept: str,
):
    report = source_report.model_copy(
        update={
            "facts": tuple(
                fact for fact in source_report.facts if fact.concept != concept
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (
        "MAPPING_Q3_COMMON_SHARES_SECURITY_IDENTITY_MISSING",
    )


@pytest.mark.parametrize(
    ("concept", "conflicting_value"),
    (
        ("dei:Security12bTitle", "Conflicting Common Stock"),
        ("dei:TradingSymbol", "OTHER"),
        ("dei:SecurityExchangeName", "NASDAQ"),
    ),
)
def test_q3_common_shares_refuse_conflicting_security_identity_facts(
    monkeypatch,
    source_report: ArelleParseReportV1,
    concept: str,
    conflicting_value: str,
):
    report = source_report.model_copy(
        update={
            "facts": (
                *source_report.facts,
                _identity_fact(concept, conflicting_value),
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (
        "MAPPING_Q3_COMMON_SHARES_SECURITY_IDENTITY_CONFLICT",
    )


def test_q3_common_shares_refuse_source_unavailable_at_cutoff(
    source_report: ArelleParseReportV1,
):
    decision = _map(
        source_report,
        available_at=datetime(2026, 12, 27, 0, 0, tzinfo=UTC),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_COMMON_SHARES_SOURCE_AFTER_CUTOFF",)


def test_q3_common_shares_refuse_unexpected_measurement_date(
    monkeypatch,
    source_report: ArelleParseReportV1,
):
    report = _report(_share_fact(change={"instant": date(2026, 11, 3)}))
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (
        "MAPPING_Q3_COMMON_SHARES_MEASUREMENT_DATE_MISMATCH",
    )


def test_q3_common_shares_refuse_measurement_after_source_availability(
    monkeypatch,
    source_report: ArelleParseReportV1,
):
    report = source_report.model_copy(
        update={
            "facts": (
                *source_report.facts[:-1],
                _share_fact(change={"instant": date(2026, 11, 7)}),
            )
        }
    )
    monkeypatch.setattr(
        common_stock_mapping,
        "Q3_COMMON_SHARES_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (
        "MAPPING_Q3_COMMON_SHARES_OBSERVATION_AFTER_AVAILABILITY",
    )
