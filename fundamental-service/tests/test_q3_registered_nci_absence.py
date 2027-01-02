from datetime import date, datetime, UTC
from decimal import Decimal

from fundamental_service.contracts import SourceRecordV1, SourceRole
from fundamental_service.accounting_roles import evaluate_period_rule
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.quarterly_capital_fact_set import (
    build_quarterly_capital_fact_set,
)
from fundamental_service.sec_source import SEC_TERMS
from fundamental_service.serialization import sha256_digest
import fundamental_service.q3_noncontrolling_interest_mapping as q3_nci_mapping
import fundamental_service.registered_noncontrolling_equity as nci_policy


CIK = "0000019871"
ACCESSION = "0000019871-26-000025"
PERIOD_END = date(2026, 9, 30)
RAW_HASH = "a" * 64
PARSER_HASH = "b" * 64
CONSOLIDATION_QUOTE = (
    "The consolidated financial statements include the accounts of the Company "
    "and its wholly-owned subsidiary, H & L Tool Company, Inc. (“H & L Tool”)."
)


def _report(
    *, include_nci: bool = False, include_dimensional_nci: bool = False
) -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-dqc-v31.0.3")

    def numeric(concept: str, value: str, context: str) -> ParsedXbrlFactV1:
        return ParsedXbrlFactV1(
            concept=concept,
            namespace_uri="http://fasb.org/us-gaap/2026",
            value=value,
            context_id=context,
            unit="iso4217:USD",
            decimals="0",
            entity_scheme="http://www.sec.gov/CIK",
            entity_identifier=CIK,
            instant=PERIOD_END,
            is_numeric=True,
            consolidation_scope="consolidated",
            security_scope="unspecified",
        )

    note = ParsedXbrlFactV1(
        concept="us-gaap:ConsolidationPolicyTextBlock",
        namespace_uri="http://fasb.org/us-gaap/2026",
        value=(
            "<div>Principles of Consolidation and Presentation. "
            "The consolidated financial statements include the accounts of "
            "the Company and its wholly-owned subsidiary, H & L Tool Company, "
            "Inc. (“H & L Tool”).</div>"
        ),
        context_id="consolidation-policy-q3",
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        period_start=date(2026, 1, 1),
        period_end=PERIOD_END,
        is_numeric=False,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )
    facts = [
        note,
        numeric("us-gaap:StockholdersEquity", "16536798", "q3-equity"),
        numeric("us-gaap:Liabilities", "6929621", "q3-liabilities"),
        numeric("us-gaap:Assets", "23466419", "q3-assets"),
        numeric(
            "us-gaap:LiabilitiesAndStockholdersEquity",
            "23466419",
            "q3-liabilities-equity",
        ),
    ]
    if include_nci or include_dimensional_nci:
        facts.append(
            numeric(
                "us-gaap:NonredeemableNoncontrollingInterest",
                "1",
                "q3-nci",
            ).model_copy(
                update=(
                    {
                        "dimensions": (
                            (
                                "us-gaap:StatementEquityComponentsAxis",
                                "test:NoncontrollingInterestMember",
                            ),
                        ),
                        "consolidation_scope": "segmented",
                        "security_scope": "segmented",
                    }
                    if include_dimensional_nci
                    else {}
                )
            )
        )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-q3.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash=PARSER_HASH,
        facts=tuple(facts),
    )


def _registration(report: ArelleParseReportV1):
    note = next(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:ConsolidationPolicyTextBlock"
    )
    return nci_policy.WhollyOwnedNciAbsenceRegistrationV1(
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        consolidation_note_digest=sha256_digest(note),
        report_period_end=PERIOD_END,
        consolidation_quote=CONSOLIDATION_QUOTE,
        parent_equity_value=Decimal("16536798"),
        total_liabilities_value=Decimal("6929621"),
        total_assets_value=Decimal("23466419"),
        liabilities_and_equity_value=Decimal("23466419"),
    )


def test_q3_wholly_owned_consolidation_and_equity_reconcile_to_zero_nci(
    monkeypatch,
):
    report = _report()
    registration = _registration(report)
    monkeypatch.setattr(
        nci_policy,
        "_Q3_WHOLELY_OWNED_NCI_ABSENCE",
        {(CIK, ACCESSION): registration},
    )

    selection = nci_policy.select_registered_wholly_owned_nci_absence_from_report(
        cik=CIK,
        accession_number=ACCESSION,
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        report_period_end=PERIOD_END,
        report=report,
    )

    assert selection.rules is not None
    assert selection.rules.normalized_field == "noncontrolling_interests"
    assert selection.rules.periods[0].disposition == "confirmed_absent"
    assert evaluate_period_rule(
        selection.rules,
        selection.rules.periods[0],
        selection.selected,
    ) == Decimal(0)
    assert selection.supporting_fact_digests == tuple(
        sorted(
            sha256_digest(fact)
            for fact in report.facts
            if fact.concept
            in {
                "us-gaap:StockholdersEquity",
                "us-gaap:Liabilities",
                "us-gaap:Assets",
                "us-gaap:LiabilitiesAndStockholdersEquity",
            }
        )
    )


def test_q3_wholly_owned_nci_absence_refuses_a_reported_nci_claim(monkeypatch):
    report = _report(include_nci=True)
    monkeypatch.setattr(
        nci_policy,
        "_Q3_WHOLELY_OWNED_NCI_ABSENCE",
        {(CIK, ACCESSION): _registration(report)},
    )

    selection = nci_policy.select_registered_wholly_owned_nci_absence_from_report(
        cik=CIK,
        accession_number=ACCESSION,
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        report_period_end=PERIOD_END,
        report=report,
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_NONCONTROLLING_OBSERVATION_PRESENT",)


def test_q3_wholly_owned_nci_absence_refuses_a_dimensional_nci_claim(monkeypatch):
    report = _report(include_dimensional_nci=True)
    monkeypatch.setattr(
        nci_policy,
        "_Q3_WHOLELY_OWNED_NCI_ABSENCE",
        {(CIK, ACCESSION): _registration(report)},
    )

    selection = nci_policy.select_registered_wholly_owned_nci_absence_from_report(
        cik=CIK,
        accession_number=ACCESSION,
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        report_period_end=PERIOD_END,
        report=report,
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_NONCONTROLLING_OBSERVATION_PRESENT",)


def test_q3_wholly_owned_nci_absence_refuses_changed_consolidation_note(monkeypatch):
    report = _report()
    registration = _registration(report)
    monkeypatch.setattr(
        nci_policy,
        "_Q3_WHOLELY_OWNED_NCI_ABSENCE",
        {(CIK, ACCESSION): registration},
    )
    note = next(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:ConsolidationPolicyTextBlock"
    ).model_copy(update={"value": "The issuer consolidates an entity."})
    changed_report = report.model_copy(
        update={
            "facts": tuple(
                note if fact is not report.facts[0] else fact for fact in report.facts
            )
        }
    )

    selection = nci_policy.select_registered_wholly_owned_nci_absence_from_report(
        cik=CIK,
        accession_number=ACCESSION,
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        report_period_end=PERIOD_END,
        report=changed_report,
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_NONCONTROLLING_SOURCE_MISMATCH",)


def test_public_q3_nci_mapping_binds_wholly_owned_note_and_equity_surface(
    monkeypatch,
):
    report = _report()
    registration = _registration(report)
    monkeypatch.setattr(
        nci_policy,
        "_Q3_WHOLELY_OWNED_NCI_ABSENCE",
        {(CIK, ACCESSION): registration},
    )
    monkeypatch.setattr(q3_nci_mapping, "Q3_NCI_RAW_CONTENT_HASH", RAW_HASH)
    monkeypatch.setattr(q3_nci_mapping, "Q3_NCI_PARSER_INPUT_HASH", PARSER_HASH)
    monkeypatch.setattr(
        q3_nci_mapping,
        "Q3_NCI_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        q3_nci_mapping,
        "Q3_NCI_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    report_hash = sha256_digest(report)

    decision = q3_nci_mapping.map_q3_noncontrolling_interest_absence(
        report,
        source_revision="c" * 40,
        evaluator_id="quarterly-noncontrolling-interest-owner-v1",
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash=report_hash,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        artifact_ids=("sec-parser-action-report-v1:" + report_hash,),
    )

    note = next(
        fact
        for fact in report.facts
        if fact.concept == "us-gaap:ConsolidationPolicyTextBlock"
    )
    assert decision.status == "approved", decision.reason_codes
    assert decision.value == Decimal(0)
    assert decision.instant == PERIOD_END
    assert decision.consolidation_note_digest == sha256_digest(note)
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "noncontrolling_interests"
    assert decision.mapping.accounting_rules is not None
    assert (
        decision.mapping.accounting_rules.periods[0].disposition == "confirmed_absent"
    )
    support_digests = tuple(
        sorted(
            sha256_digest(fact)
            for fact in report.facts
            if fact.concept
            in {
                "us-gaap:StockholdersEquity",
                "us-gaap:Liabilities",
                "us-gaap:Assets",
                "us-gaap:LiabilitiesAndStockholdersEquity",
            }
        )
    )
    assert decision.supporting_fact_digests == support_digests
    assert set(support_digests) <= set(decision.evidence_refs)

    source = SourceRecordV1(
        source_id="sec-filing",
        uri="https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/cvr-20260930.htm",
        role=SourceRole.FILING,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        captured_at=datetime(2026, 12, 21, 15, 34, 56, tzinfo=UTC),
        publication_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        http_status=200,
        media_type="text/html",
        terms_reference=SEC_TERMS,
        content_hash=RAW_HASH,
        parser_input_hash=PARSER_HASH,
        parser_version="2.47.4",
        accession_number=ACCESSION,
        form="10-Q",
        filing_date=date(2026, 11, 6),
        filed_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        filing_version="original",
        received_size=1,
    )
    fact_set = build_quarterly_capital_fact_set(
        issuer_id=CIK,
        security_id="CVR",
        currency="USD",
        source=source,
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=(decision,),
        valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
    )
    nci_fact = next(
        fact
        for fact in fact_set.facts
        if fact.normalized_field == "noncontrolling_interests"
    )
    assert nci_fact.value == Decimal(0)
    assert nci_fact.accounting_evidence is not None
    assert nci_fact.accounting_evidence.rule_set.policy_version == (
        "registered-cvr-wholly-owned-nci-absence-v1"
    )
    assert "noncontrolling_interests" in fact_set.eligible_roles
    assert "noncontrolling_interests" not in fact_set.missing_evidence
    assert fact_set.formal_release_authority is False
