from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from types import SimpleNamespace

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
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementStructureV1,
)
import fundamental_service.q3_lease_mapping as lease_mapping
import fundamental_service.lease_liability_mapping as lease_liability_policy
from fundamental_service.q3_lease_mapping import map_q3_operating_leases

CIK = "0000019871"
PERIOD_END = date(2026, 9, 30)
CUTOFF = datetime(2026, 12, 26, 8, 30, tzinfo=UTC)
AVAILABLE_AT = datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC)
CURRENT_LOCATION = (
    ("us-gaap:BalanceSheetLocationAxis", "us-gaap:OtherCurrentLiabilitiesMember"),
)


def _fact(
    concept: str,
    value: str,
    *,
    context_id: str,
    dimensions: tuple[tuple[str, str], ...] = (),
    consolidation_scope: str = "consolidated",
    security_scope: str = "unspecified",
    change: dict[str, object] | None = None,
) -> ParsedXbrlFactV1:
    fact = ParsedXbrlFactV1(
        concept=concept,
        namespace_uri="http://fasb.org/us-gaap/2026",
        value=value,
        context_id=context_id,
        unit="iso4217:USD",
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        instant=PERIOD_END,
        decimals="0",
        is_numeric=True,
        dimensions=dimensions,
        consolidation_scope=consolidation_scope,
        security_scope=security_scope,
    )
    return fact.model_copy(update=change or {})


def _report(
    *,
    current_value: str = "106158",
    noncurrent_value: str = "262787",
    total_value: str = "368945",
    direct_current: bool = False,
    gross_current_liabilities_value: str = "5085246",
    include_gross_current_liabilities: bool = True,
    parent_table_index: int = 5,
    extra: tuple[ParsedXbrlFactV1, ...] = (),
) -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-dqc-v31.0.3")
    current = _fact(
        "us-gaap:OperatingLeaseLiability",
        current_value,
        context_id="lease-current",
        dimensions=CURRENT_LOCATION,
        consolidation_scope="segmented",
        security_scope="segmented",
    )
    if direct_current:
        current = _fact(
            "us-gaap:OperatingLeaseLiabilityCurrent",
            current_value,
            context_id="lease-current-direct",
        )
    facts = (
        _fact(
            "us-gaap:OperatingLeaseLiability",
            total_value,
            context_id="lease-total",
        ),
        current,
        _fact(
            "us-gaap:OperatingLeaseLiabilityNoncurrent",
            noncurrent_value,
            context_id="lease-noncurrent",
        ),
        *extra,
        *(
            (
                _fact(
                    "us-gaap:LiabilitiesCurrent",
                    gross_current_liabilities_value,
                    context_id="gross-current-liabilities",
                ),
            )
            if include_gross_current_liabilities
            else ()
        ),
    )
    lease_note = _fact(
        "us-gaap:LesseeOperatingLeasesTextBlock",
        "<div>Note 7. The Company classified <span>the agreement</span> as "
        "an operating lease under ASC 842 Leases. <p>As of September 30, "
        "2026, the expected annual minimum lease payments of the Company’s "
        "operating lease liability were as follows:</p></div>",
        context_id="lease-note",
    ).model_copy(
        update={
            "unit": None,
            "instant": None,
            "is_numeric": False,
            "period_start": date(2026, 1, 1),
            "period_end": PERIOD_END,
        }
    )
    facts = (*facts, lease_note)
    occurrences = tuple(
        XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name="cvr-20260930.htm",
            document_hash="b" * 64,
            element_path=f"/synthetic/table/row-{index}/fact",
            element_id=None,
            table_path=(
                "/synthetic/table"
                if fact.concept
                in {
                    "us-gaap:OperatingLeaseLiability",
                    "us-gaap:OperatingLeaseLiabilityCurrent",
                    "us-gaap:OperatingLeaseLiabilityNoncurrent",
                    "us-gaap:LiabilitiesCurrent",
                }
                else None
            ),
            row_path=(
                f"/synthetic/table/row-{index}"
                if fact.concept
                in {
                    "us-gaap:OperatingLeaseLiability",
                    "us-gaap:OperatingLeaseLiabilityCurrent",
                    "us-gaap:OperatingLeaseLiabilityNoncurrent",
                    "us-gaap:LiabilitiesCurrent",
                }
                else None
            ),
            table_index=(
                parent_table_index
                if fact.concept == "us-gaap:LiabilitiesCurrent"
                else 5
                if fact.concept
                in {
                    "us-gaap:OperatingLeaseLiability",
                    "us-gaap:OperatingLeaseLiabilityCurrent",
                    "us-gaap:OperatingLeaseLiabilityNoncurrent",
                }
                else None
            ),
            row_index=(
                26
                if fact.concept == "us-gaap:LiabilitiesCurrent"
                else 23
                if fact.concept
                in {
                    "us-gaap:OperatingLeaseLiability",
                    "us-gaap:OperatingLeaseLiabilityCurrent",
                }
                and fact.dimensions in {(), CURRENT_LOCATION}
                else 27
                if fact.concept == "us-gaap:OperatingLeaseLiabilityNoncurrent"
                else index
            ),
            row_text=(
                "Total current liabilities 5,085,246 2,349,006"
                if fact.concept == "us-gaap:LiabilitiesCurrent"
                else "Current portion of operating lease liability 106,158 103,420"
                if fact.concept
                in {
                    "us-gaap:OperatingLeaseLiability",
                    "us-gaap:OperatingLeaseLiabilityCurrent",
                }
                else "Operating lease liability - noncurrent 262,787 317,543"
                if fact.concept == "us-gaap:OperatingLeaseLiabilityNoncurrent"
                else fact.concept
            ),
            hidden=False,
        )
        for index, fact in enumerate(facts)
    )
    statement_structure = XbrlStatementStructureV1(
        parser_input_hash="b" * 64,
        relationships=(),
        roles=(),
        concepts=(),
        occurrences=occurrences,
    )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash="b" * 64,
        facts=facts,
        statement_structure=statement_structure,
    )


@pytest.fixture
def source_report(monkeypatch) -> ArelleParseReportV1:
    report = _report()
    monkeypatch.setattr(lease_mapping, "Q3_LEASE_RAW_CONTENT_HASH", "a" * 64)
    monkeypatch.setattr(lease_mapping, "Q3_LEASE_PARSER_INPUT_HASH", "b" * 64)
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    monkeypatch.setattr(
        lease_mapping,
        "Q3_LEASE_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    note = next(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:LesseeOperatingLeasesTextBlock"
    )
    note_quote = (
        "As of September 30, 2026, the expected annual minimum lease payments "
        "of the Company’s operating lease liability were as follows:"
    )
    monkeypatch.setattr(
        lease_liability_policy,
        "_FINANCE_LEASE_ABSENCE_ORIGINALS",
        {
            (CIK, lease_mapping.Q3_LEASE_ACCESSION): SimpleNamespace(
                raw_content_hash=lease_mapping.Q3_LEASE_RAW_CONTENT_HASH,
                parser_input_hash=lease_mapping.Q3_LEASE_PARSER_INPUT_HASH,
                fact_digest=fact_semantic_digest(report),
                lease_note_digest=sha256_digest(note),
                report_period_end=PERIOD_END,
                exact_quotes=(
                    "The Company classified the agreement as an operating lease under ASC 842 Leases.",
                    note_quote,
                ),
                date_quote=note_quote,
                comparative_periods=(),
            )
        },
    )
    return report


def _map(report: ArelleParseReportV1):
    return map_q3_operating_leases(
        report,
        source_revision="a" * 40,
        evaluator_id="quarterly-operating-lease-owner-v1",
        raw_content_hash=lease_mapping.Q3_LEASE_RAW_CONTENT_HASH,
        parser_input_hash=report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="c" * 64,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "e" * 64,),
    )


def test_q3_lease_owner_admits_finance_lease_absence_from_dated_note(
    source_report: ArelleParseReportV1, monkeypatch
):
    decision = _map(source_report)

    assert decision.status == "approved", decision.reason_codes
    assert tuple(
        mapping.normalized_field for mapping in decision.finance_lease_absence_mappings
    ) == ("current_finance_lease_liabilities", "long_term_finance_lease_liabilities")
    assert all(
        mapping.accounting_rules.periods[0].disposition == "confirmed_absent"
        for mapping in decision.finance_lease_absence_mappings
    )
    passages = tuple(
        passage
        for mapping in decision.finance_lease_absence_mappings
        for passage in mapping.accounting_rules.periods[0].absence_passages
    )
    assert sum(passage.period_witness is not None for passage in passages) == 2


def test_q3_operating_lease_owner_binds_current_noncurrent_and_total(
    source_report: ArelleParseReportV1,
):
    decision = _map(source_report)

    assert decision.status == "approved"
    assert decision.reason_codes == ()
    assert decision.instant == PERIOD_END
    assert decision.unit == "iso4217:USD"
    assert decision.current_value == Decimal("106158")
    assert decision.noncurrent_value == Decimal("262787")
    assert decision.total_value == Decimal("368945")
    assert decision.current_value + decision.noncurrent_value == decision.total_value
    assert tuple(mapping.normalized_field for mapping in decision.mappings) == (
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
    )
    assert len(decision.eligible_observation_digests) == 3
    assert decision.mapping_version == "quarterly-cvr-operating-lease-v1"
    assert decision.evidence_refs == tuple(sorted(set(decision.evidence_refs)))
    assert decision.artifact_ids == ("sec-parser-action-report-v1:" + "e" * 64,)
    assert decision.working_capital_overlap_evidence is not None
    overlap = decision.working_capital_overlap_evidence
    assert overlap.current_fact_digest in decision.eligible_observation_digests
    assert overlap.gross_current_liabilities_value == Decimal("5085246")
    assert overlap.table_index == 5
    assert overlap.current_row_index == 23
    assert overlap.gross_current_liabilities_row_index == 26


def test_quarterly_fact_set_rebuilds_both_approved_lease_roles(
    source_report: ArelleParseReportV1,
):
    report_hash = sha256_digest(source_report)
    report_ref = "sec-parser-action-report-v1:" + report_hash
    decision = map_q3_operating_leases(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-operating-lease-owner-v1",
        raw_content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_fact_digest=fact_semantic_digest(source_report),
        report_artifact_hash=report_hash,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
        artifact_ids=(report_ref,),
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
        content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_version="2.47.4",
        accession_number="0000019871-26-000025",
        form="10-Q",
        filing_date=AVAILABLE_AT.date(),
        filed_at=AVAILABLE_AT,
        filing_version="original",
        received_size=1,
    )

    fact_set = build_quarterly_capital_fact_set(
        issuer_id=CIK,
        security_id="CVR",
        currency="USD",
        source=source,
        report=source_report,
        parser_report_artifact_hash=report_hash,
        decisions=(decision,),
        valuation_timestamp=CUTOFF,
    )

    lease_facts = {fact.normalized_field: fact for fact in fact_set.facts}
    assert lease_facts["current_operating_lease_liabilities"].value == Decimal("106158")
    assert lease_facts["long_term_operating_lease_liabilities"].value == Decimal(
        "262787"
    )
    assert lease_facts["current_finance_lease_liabilities"].value == Decimal(0)
    assert lease_facts["long_term_finance_lease_liabilities"].value == Decimal(0)
    assert all(fact.accounting_evidence is not None for fact in lease_facts.values())
    assert "current_operating_lease_liabilities" not in fact_set.missing_evidence
    assert "long_term_operating_lease_liabilities" not in fact_set.missing_evidence
    assert "current_finance_lease_liabilities" in fact_set.eligible_roles
    assert "current_finance_lease_liabilities" not in fact_set.missing_evidence
    assert "long_term_finance_lease_liabilities" in fact_set.eligible_roles
    assert "long_term_finance_lease_liabilities" not in fact_set.missing_evidence
    assert fact_set.formal_release_authority is False


def test_quarterly_fact_set_reports_lease_abstain_as_first_owner_role(
    source_report: ArelleParseReportV1,
):
    report_hash = sha256_digest(source_report)
    decision = map_q3_operating_leases(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-operating-lease-owner-v1",
        raw_content_hash="c" * 64,
        parser_input_hash="b" * 64,
        parser_fact_digest=fact_semantic_digest(source_report),
        report_artifact_hash=report_hash,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + report_hash,),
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
        content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_version="2.47.4",
        accession_number="0000019871-26-000025",
        form="10-Q",
        filing_date=AVAILABLE_AT.date(),
        filed_at=AVAILABLE_AT,
        filing_version="original",
        received_size=1,
    )

    with pytest.raises(QuarterlyCapitalFactSetError) as error:
        build_quarterly_capital_fact_set(
            issuer_id=CIK,
            security_id="CVR",
            currency="USD",
            source=source,
            report=source_report,
            parser_report_artifact_hash=report_hash,
            decisions=(decision,),
            valuation_timestamp=CUTOFF,
        )

    assert error.value.code == "QUARTERLY_FACT_SET_MAPPING_ABSTAIN"
    assert error.value.field == "current_operating_lease_liabilities"


def test_q3_operating_lease_owner_accepts_direct_current_tag_with_matching_total(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = _report(direct_current=True)
    registered = lease_liability_policy._FINANCE_LEASE_ABSENCE_ORIGINALS[
        (CIK, lease_mapping.Q3_LEASE_ACCESSION)
    ]
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    monkeypatch.setattr(
        lease_liability_policy,
        "_FINANCE_LEASE_ABSENCE_ORIGINALS",
        {
            (CIK, lease_mapping.Q3_LEASE_ACCESSION): SimpleNamespace(
                raw_content_hash=registered.raw_content_hash,
                parser_input_hash=registered.parser_input_hash,
                fact_digest=fact_semantic_digest(report),
                lease_note_digest=registered.lease_note_digest,
                report_period_end=registered.report_period_end,
                exact_quotes=registered.exact_quotes,
                date_quote=registered.date_quote,
                comparative_periods=registered.comparative_periods,
            )
        },
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.current_value == Decimal("106158")
    assert decision.noncurrent_value == Decimal("262787")
    assert decision.total_value == Decimal("368945")


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    (
        (
            "raw_content_hash",
            "0" * 64,
            "MAPPING_Q3_OPERATING_LEASE_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            "parser_input_hash",
            "0" * 64,
            "MAPPING_Q3_OPERATING_LEASE_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            "parser_fact_digest",
            "0" * 64,
            "MAPPING_Q3_OPERATING_LEASE_SOURCE_IDENTITY_MISMATCH",
        ),
    ),
)
def test_q3_operating_lease_owner_abstains_on_source_identity_changes(
    source_report: ArelleParseReportV1, field: str, value: str, reason: str
):
    kwargs = {
        "raw_content_hash": lease_mapping.Q3_LEASE_RAW_CONTENT_HASH,
        "parser_input_hash": source_report.source_content_hash,
        "parser_fact_digest": fact_semantic_digest(source_report),
    }
    kwargs[field] = value

    decision = map_q3_operating_leases(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-operating-lease-owner-v1",
        report_artifact_hash="c" * 64,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
        **kwargs,
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == (reason,)
    assert decision.mappings == ()


def test_q3_operating_lease_owner_abstains_when_direct_noncurrent_conflicts(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = _report(noncurrent_value="262788")
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_OBSERVATION_CONFLICT",)
    assert decision.mappings == ()


def test_q3_operating_lease_owner_abstains_when_current_observation_is_missing(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = source_report.model_copy(update={"facts": source_report.facts[:1]})
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_LEASE_COMPONENT_MISSING",)
    assert decision.mappings == ()


@pytest.mark.parametrize(
    ("report_options", "expected_reason"),
    (
        (
            {"include_gross_current_liabilities": False},
            "MAPPING_Q3_OPERATING_LEASE_GROSS_CURRENT_LIABILITIES_MISSING",
        ),
        (
            {"parent_table_index": 6},
            "MAPPING_Q3_OPERATING_LEASE_OVERLAP_EVIDENCE_MISMATCH",
        ),
        (
            {"gross_current_liabilities_value": "100000"},
            "MAPPING_Q3_OPERATING_LEASE_OVERLAP_AMOUNT_INVALID",
        ),
    ),
)
def test_q3_operating_lease_owner_requires_same_table_gross_parent_evidence(
    monkeypatch, source_report: ArelleParseReportV1, report_options, expected_reason
):
    report = _report(**report_options)
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (expected_reason,)
    assert decision.working_capital_overlap_evidence is None
    assert decision.mappings == ()


def test_q3_operating_lease_owner_abstains_on_a_second_conflicting_total(
    monkeypatch, source_report: ArelleParseReportV1
):
    conflict = _fact(
        "us-gaap:OperatingLeaseLiability",
        "368946",
        context_id="conflicting-lease-total",
    )
    report = source_report.model_copy(
        update={"facts": (*source_report.facts, conflict)}
    )
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_OBSERVATION_CONFLICT",)
    assert decision.mappings == ()


def test_q3_operating_lease_owner_abstains_after_cutoff(source_report):
    decision = map_q3_operating_leases(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-operating-lease-owner-v1",
        raw_content_hash=lease_mapping.Q3_LEASE_RAW_CONTENT_HASH,
        parser_input_hash=source_report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(source_report),
        report_artifact_hash="c" * 64,
        available_at=AVAILABLE_AT,
        cutoff_at=datetime(2026, 9, 29, tzinfo=UTC),
        artifact_ids=("sec-parser-action-report-v1:" + "e" * 64,),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_OPERATING_LEASE_SOURCE_AFTER_CUTOFF",)
    assert decision.mappings == ()
