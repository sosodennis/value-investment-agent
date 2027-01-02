from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
import fundamental_service.q3_cash_mapping as cash_mapping
from fundamental_service.q3_cash_mapping import (
    Q3_CASH_CONCEPT,
    Q3_CASH_PERIOD_END,
    map_q3_cash,
)


def _report(*values: str, offline: bool = True) -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-gaap-v1")
    facts = tuple(
        ParsedXbrlFactV1(
            concept=Q3_CASH_CONCEPT,
            value=value,
            context_id="cash-context",
            unit="iso4217:USD",
            entity_identifier="0000019871",
            instant=Q3_CASH_PERIOD_END,
            is_numeric=True,
            consolidation_scope="consolidated",
        )
        for value in values
    )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=offline,
        source_content_hash="b" * 64,
        facts=facts,
    )


@pytest.fixture
def source_report(monkeypatch) -> ArelleParseReportV1:
    report = _report("633933")
    monkeypatch.setattr(cash_mapping, "Q3_CASH_RAW_CONTENT_HASH", "a" * 64)
    monkeypatch.setattr(cash_mapping, "Q3_CASH_PARSER_INPUT_HASH", "b" * 64)
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    monkeypatch.setattr(
        cash_mapping,
        "Q3_CASH_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    return report


def _map(report: ArelleParseReportV1):
    return map_q3_cash(
        report,
        source_revision="a" * 40,
        evaluator_id="quarterly-cash-owner-v1",
        raw_content_hash=cash_mapping.Q3_CASH_RAW_CONTENT_HASH,
        parser_input_hash=report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="c" * 64,
        cutoff_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        artifact_ids=("sec-parser-action-report-v1:" + "e" * 64,),
    )


def test_q3_cash_owner_collapses_equivalent_inline_observations(
    monkeypatch, source_report: ArelleParseReportV1
):
    report = source_report.model_copy(
        update={"facts": (*source_report.facts, source_report.facts[0])}
    )
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == Decimal("633933")
    assert decision.unit == "iso4217:USD"
    assert decision.instant == date(2026, 9, 30)
    assert len(decision.eligible_observation_digests) == 1
    assert decision.rejected_observation_digests == ()
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "cash_and_equivalents"
    assert decision.mapping.reviewer == "automatic:quarterly-cash-owner-v1"
    assert decision.mapping.observation_scope is not None
    assert decision.mapping.observation_scope.issuer_id == "0000019871"
    assert decision.mapping.observation_scope.accession_number == "0000019871-26-000025"
    assert (
        decision.mapping.observation_scope.raw_content_hash
        == cash_mapping.Q3_CASH_RAW_CONTENT_HASH
    )
    assert (
        decision.mapping.observation_scope.parser_input_hash
        == cash_mapping.Q3_CASH_PARSER_INPUT_HASH
    )
    assert (
        decision.mapping.observation_scope.observation_digests
        == decision.eligible_observation_digests
    )
    assert decision.artifact_ids == ("sec-parser-action-report-v1:" + "e" * 64,)


def test_q3_cash_owner_retains_distinct_equivalent_observations_as_eligible(
    monkeypatch, source_report: ArelleParseReportV1
):
    equivalent = source_report.facts[0].model_copy(
        update={"context_id": "second-cash-context"}
    )
    report = source_report.model_copy(
        update={"facts": (*source_report.facts, equivalent)}
    )
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == Decimal("633933")
    assert decision.eligible_observation_digests == tuple(
        sorted(
            {
                cash_mapping.sha256_digest(source_report.facts[0]),
                cash_mapping.sha256_digest(equivalent),
            }
        )
    )
    assert decision.rejected_observation_digests == ()


def test_q3_cash_owner_abstains_on_conflicting_values(
    monkeypatch, source_report: ArelleParseReportV1
):
    conflict = source_report.facts[0].model_copy(update={"value": "633934"})
    report = source_report.model_copy(
        update={"facts": (source_report.facts[0], conflict)}
    )
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_CASH_CONFLICT",)
    assert decision.mapping is None


def test_q3_cash_owner_abstains_when_parser_input_changes(
    source_report: ArelleParseReportV1,
):
    decision = map_q3_cash(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-cash-owner-v1",
        raw_content_hash=cash_mapping.Q3_CASH_RAW_CONTENT_HASH,
        parser_input_hash="d" * 64,
        parser_fact_digest=cash_mapping.Q3_CASH_PARSER_FACT_DIGEST,
        report_artifact_hash="c" * 64,
        cutoff_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_CASH_SOURCE_IDENTITY_MISMATCH",)


def test_q3_cash_owner_refuses_non_offline_parser_report(
    source_report: ArelleParseReportV1,
):
    report = source_report.model_copy(update={"offline": False})
    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_CASH_REPORT_NOT_OFFLINE",)


def test_q3_cash_owner_refuses_changed_validation_profile(
    source_report: ArelleParseReportV1,
):
    report = source_report.model_copy(update={"validation_profile_digest": "d" * 64})

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_CASH_VALIDATION_PROFILE_MISMATCH",)


def test_q3_cash_owner_refuses_measurement_period_after_cutoff(
    source_report: ArelleParseReportV1,
):
    decision = map_q3_cash(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-cash-owner-v1",
        raw_content_hash=cash_mapping.Q3_CASH_RAW_CONTENT_HASH,
        parser_input_hash=source_report.source_content_hash,
        parser_fact_digest=cash_mapping.Q3_CASH_PARSER_FACT_DIGEST,
        report_artifact_hash="c" * 64,
        cutoff_at=datetime(2026, 9, 29, 23, 59, tzinfo=UTC),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_CASH_PERIOD_AFTER_CUTOFF",)
