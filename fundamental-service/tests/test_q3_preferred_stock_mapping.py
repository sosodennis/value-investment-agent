from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.q3_preferred_stock_mapping import (
    map_q3_preferred_stock,
)
import fundamental_service.q3_preferred_stock_mapping as preferred_mapping


PERIOD_END = date(2026, 9, 30)
CUTOFF = datetime(2026, 12, 26, 8, 30, tzinfo=UTC)
AVAILABLE_AT = datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC)


def _report(value: str = "0") -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-gaap-v1")
    fact = ParsedXbrlFactV1(
        concept="us-gaap:PreferredStockSharesOutstanding",
        namespace_uri="http://fasb.org/us-gaap/2026",
        value=value,
        context_id="preferred-stock-balance",
        unit="xbrli:shares",
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier="0000019871",
        instant=PERIOD_END,
        decimals="INF",
        is_numeric=True,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )
    authorized = fact.model_copy(
        update={
            "concept": "us-gaap:PreferredStockSharesAuthorized",
            "value": "500000",
        }
    )
    reported_value = fact.model_copy(
        update={
            "concept": "us-gaap:PreferredStockValue",
            "value": "",
            "unit": "iso4217:USD",
        }
    )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=CUTOFF,
        offline=True,
        source_content_hash="b" * 64,
        facts=(fact, authorized, reported_value),
    )


def _map(report: ArelleParseReportV1):
    preferred_mapping.Q3_PREFERRED_RAW_CONTENT_HASH = "a" * 64
    preferred_mapping.Q3_PREFERRED_PARSER_INPUT_HASH = report.source_content_hash
    preferred_mapping.Q3_PREFERRED_PARSER_FACT_DIGEST = fact_semantic_digest(report)
    preferred_mapping.Q3_PREFERRED_VALIDATION_PROFILE_DIGEST = (
        report.validation_profile_digest
    )
    return map_q3_preferred_stock(
        report,
        source_revision="c" * 40,
        evaluator_id="quarterly-preferred-stock-owner-v1",
        raw_content_hash=preferred_mapping.Q3_PREFERRED_RAW_CONTENT_HASH,
        parser_input_hash=preferred_mapping.Q3_PREFERRED_PARSER_INPUT_HASH,
        parser_fact_digest=preferred_mapping.Q3_PREFERRED_PARSER_FACT_DIGEST,
        report_artifact_hash="d" * 64,
        available_at=AVAILABLE_AT,
        cutoff_at=CUTOFF,
    )


def test_zero_preferred_shares_is_a_source_bound_zero_claim_witness():
    decision = _map(_report())

    assert decision.status == "approved"
    assert decision.value == 0
    assert decision.unit == "xbrli:shares"
    assert decision.perimeter_status == "none_outstanding_witness"
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "preferred_shares_outstanding"
    assert decision.preferred_claims_value == 0
    assert getattr(decision, "preferred_claims_unit", None) == "iso4217:USD"
    claims_mapping = decision.preferred_claims_mapping
    assert claims_mapping is not None
    assert claims_mapping.normalized_field == "preferred_claims"
    assert decision.preferred_claims_witness is not None
    assert claims_mapping.mapping_version == (
        "quarterly-cvr-preferred-claims-zero-outstanding-v1"
    )
    assert claims_mapping.observation_scope is not None
    assert (
        decision.preferred_claims_witness.reported_value_fact_digest
        in claims_mapping.observation_scope.observation_digests
    )


def test_nonzero_preferred_shares_do_not_admit_zero_dollar_claims():
    decision = _map(_report("10"))

    assert decision.status == "approved"
    assert decision.value == 10
    assert decision.preferred_claims_mapping is None
    assert decision.preferred_claims_value is None
    assert decision.preferred_claims_reason_codes == (
        "MAPPING_Q3_PREFERRED_CLAIMS_SHARES_OUTSTANDING",
    )


def test_blank_preferred_value_is_never_transcribed_as_a_dollar_zero():
    report = _report().model_copy(
        update={
            "facts": tuple(
                fact.model_copy(update={"value": "0"})
                if fact.concept == "us-gaap:PreferredStockValue"
                else fact
                for fact in _report().facts
            )
        }
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == 0
    assert decision.preferred_claims_mapping is None
    assert decision.preferred_claims_value is None
    assert decision.preferred_claims_reason_codes == (
        "MAPPING_Q3_PREFERRED_CLAIMS_WITNESS_INCOMPLETE",
    )


def test_changed_authorized_share_inventory_abstains_from_claim_zero():
    report = _report().model_copy(
        update={
            "facts": tuple(
                fact.model_copy(update={"value": "500001"})
                if fact.concept == "us-gaap:PreferredStockSharesAuthorized"
                else fact
                for fact in _report().facts
            )
        }
    )

    decision = _map(report)

    assert decision.status == "approved"
    assert decision.value == 0
    assert decision.preferred_claims_mapping is None
    assert decision.preferred_claims_reason_codes == (
        "MAPPING_Q3_PREFERRED_CLAIMS_WITNESS_INCOMPLETE",
    )


def test_persisted_claim_mapping_rejects_changed_witness_digest():
    decision = _map(_report())
    assert decision.preferred_claims_witness is not None

    changed_witness = decision.preferred_claims_witness.model_copy(
        update={"outstanding_shares_fact_digest": "0" * 64}
    )
    changed = decision.model_copy(update={"preferred_claims_witness": changed_witness})

    with pytest.raises(ValidationError):
        type(decision).model_validate_json(changed.model_dump_json())


def test_nonzero_preferred_shares_remains_observed_shares_only():
    decision = _map(_report("10"))

    assert decision.status == "approved"
    assert decision.value == 10
    assert decision.perimeter_status == "observed_outstanding"


def test_conflicting_preferred_share_facts_abstain():
    report = _report("0").model_copy(
        update={"facts": _report("10").facts + _report("0").facts}
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_PREFERRED_CONFLICT",)


def test_future_preferred_observation_abstains():
    report = _report("0").model_copy(
        update={
            "facts": (
                _report("0")
                .facts[0]
                .model_copy(update={"instant": date(2026, 12, 31)}),
            )
        }
    )

    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_PREFERRED_EVIDENCE_MISSING",)
