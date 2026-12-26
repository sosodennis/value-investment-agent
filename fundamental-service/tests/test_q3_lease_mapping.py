from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    ParsedXbrlFactV1,
    fact_semantic_digest,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementStructureV1,
)
import fundamental_service.q3_lease_mapping as lease_mapping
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


def test_q3_operating_lease_owner_accepts_direct_current_tag_with_matching_total(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = _report(direct_current=True)
    monkeypatch.setattr(
        lease_mapping, "Q3_LEASE_PARSER_FACT_DIGEST", fact_semantic_digest(report)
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
