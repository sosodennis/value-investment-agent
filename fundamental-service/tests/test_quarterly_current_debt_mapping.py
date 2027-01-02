"""Quarterly parser-to-mapping handoff tests for one retained CVR role."""

import json
from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from fundamental_service.accounting_roles import evaluate_period_rule
from fundamental_service.current_debt_mapping import (
    CurrentDebtParserSourceV1,
    cvr_current_debt_parser_facts,
)
from fundamental_service.parser_action_contracts import ParserBuildIdentityV1
from fundamental_service.quarterly_mapping import (
    QuarterlyCurrentDebtMappingRequestV1,
    map_quarterly_current_debt,
)
from fundamental_service.quarterly_accounting_contracts import (
    Q3_VALIDATION_PROFILE_DIGEST,
)
from fundamental_service.serialization import sha256_digest

FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "issue500-cvr-current-debt-source-evidence.json"
)
REVISION = "1cd21b1036d5d372aef42297337073659ec05792"


def _request() -> QuarterlyCurrentDebtMappingRequestV1:
    payload = json.loads(FIXTURE.read_text())
    q2 = CurrentDebtParserSourceV1.model_validate_json(
        json.dumps(payload["sources"]["Q2"])
    )
    q3 = CurrentDebtParserSourceV1.model_validate_json(
        json.dumps(payload["sources"]["Q3"])
    )
    return QuarterlyCurrentDebtMappingRequestV1(
        source_revision=REVISION,
        evaluator_id="quarterly-current-debt-owner-v1",
        cutoff_at=q3.cutoff_at,
        expected_build=q3.parser_build,
        expected_validation_profile_digest=Q3_VALIDATION_PROFILE_DIGEST,
        current=q3,
        prior=q2,
    )


def test_quarterly_handoff_approves_only_the_bound_cvr_current_debt_role():
    decision = map_quarterly_current_debt(_request())

    assert decision.status == "approved"
    assert decision.reason_codes == ()
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "current_interest_bearing_debt"
    assert decision.mapping.source_concept == "computed:current_interest_bearing_debt"
    assert decision.mapping.accounting_rules is not None
    assert decision.mapping.accounting_rules.periods[
        0
    ].period.period_end.isoformat() == ("2026-09-30")
    assert decision.long_term_mapping is not None
    assert (
        decision.long_term_mapping.normalized_field == "long_term_interest_bearing_debt"
    )
    assert decision.long_term_debt_maturity_date.isoformat() == "2027-07-31"
    assert decision.long_term_debt_maturity_fact_digest in decision.evidence_refs
    assert decision.long_term_mapping.accounting_rules is not None
    long_term_rule = decision.long_term_mapping.accounting_rules.periods[0]
    assert long_term_rule.disposition == "confirmed_absent"
    assert (
        evaluate_period_rule(
            decision.long_term_mapping.accounting_rules,
            long_term_rule,
            tuple(
                fact
                for fact in _request().current.facts
                if sha256_digest(fact) in long_term_rule.source_references()
            ),
        )
        == 0
    )
    assert len(decision.eligible_observation_digests) == 9
    assert "sec-parser-action-result-v2:" in " ".join(decision.artifact_ids)
    persisted = decision.model_validate_json(decision.model_dump_json())
    assert persisted.artifact_id == decision.artifact_id


def test_quarterly_handoff_needs_only_the_current_q3_parser_package():
    payload = json.loads(FIXTURE.read_text())
    current = CurrentDebtParserSourceV1.model_validate_json(
        json.dumps(payload["sources"]["Q3"])
    )
    request = QuarterlyCurrentDebtMappingRequestV1(
        source_revision=REVISION,
        evaluator_id="quarterly-current-debt-owner-v1",
        cutoff_at=current.cutoff_at,
        expected_build=current.parser_build,
        expected_validation_profile_digest=Q3_VALIDATION_PROFILE_DIGEST,
        current=current,
    )

    decision = map_quarterly_current_debt(request)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.long_term_mapping is not None
    classification = (
        decision.mapping.accounting_rules.periods[0]
        .components[0]
        .current_debt_classification
    )
    assert classification is not None
    assert classification.prior_instrument is None
    payoff = tuple(
        passage
        for passage in classification.narrative_passages
        if passage.reason_code == "prior_facility_paid_off_before_current_measurement"
    )
    assert len(payoff) == 1
    assert payoff[0].exact_quote == (
        "On July 31, 2026, the Company paid off the amounts outstanding under "
        "the March 2025 Credit Agreement and terminated this agreement."
    )


@pytest.mark.parametrize(
    "missing_concept",
    (
        "us-gaap:DebtInstrumentMaturityDate",
        "us-gaap:SubstantialDoubtAboutGoingConcernTextBlock",
    ),
)
def test_quarterly_handoff_refuses_incomplete_debt_perimeter_evidence(
    missing_concept,
):
    request = _request()
    incomplete = request.current.model_copy(
        update={
            "facts": tuple(
                fact
                for fact in request.current.facts
                if fact.concept != missing_concept
            )
        }
    )

    decision = map_quarterly_current_debt(
        request.model_copy(update={"current": incomplete})
    )

    assert decision.status == "abstain"
    assert decision.mapping is None
    assert decision.long_term_mapping is None
    assert "MAPPING_CVR_CURRENT_DEBT_EVIDENCE_CHANGED" in decision.reason_codes


def test_quarterly_handoff_refuses_maturity_outside_the_current_debt_horizon():
    request = _request()
    facts = tuple(
        fact.model_copy(update={"value": "2027-10-01"})
        if fact.concept == "us-gaap:DebtInstrumentMaturityDate"
        else fact
        for fact in request.current.facts
    )
    mutated = request.current.model_copy(
        update={"facts": tuple(sorted(facts, key=sha256_digest))}
    )

    decision = map_quarterly_current_debt(
        request.model_copy(update={"current": mutated})
    )

    assert decision.status == "abstain"
    assert decision.mapping is None
    assert decision.long_term_mapping is None
    assert "MAPPING_CVR_CURRENT_DEBT_EVIDENCE_CHANGED" in decision.reason_codes


def test_quarterly_decision_rejects_long_term_witness_with_changed_source_binding():
    decision = map_quarterly_current_debt(_request())

    assert decision.status == "approved"
    assert decision.long_term_mapping is not None
    assert decision.long_term_mapping.accounting_rules is not None
    changed_rules = decision.long_term_mapping.accounting_rules.model_copy(
        update={
            "accession_number": "0000019871-26-000022",
            "raw_content_hash": "0" * 64,
        }
    )
    changed_mapping = decision.long_term_mapping.model_copy(
        update={"accounting_rules": changed_rules}
    )
    changed_decision = decision.model_copy(
        update={
            "long_term_mapping": changed_mapping,
            "long_term_debt_maturity_fact_digest": "f" * 64,
        }
    )

    with pytest.raises(ValidationError):
        type(decision).model_validate_json(changed_decision.model_dump_json())


def test_quarterly_handoff_accepts_same_source_facts_from_current_parser_actions():
    request = _request()
    current_build = ParserBuildIdentityV1(
        implementation_digest="a" * 64,
        runtime_digest="b" * 64,
        output_schema_digest=request.expected_build.output_schema_digest,
    )
    current = request.current.model_copy(
        update={
            "parser_report_artifact_hash": "c" * 64,
            "parser_action_delivery_artifact_id": "sec-parser-action-delivery-v2:"
            + "d" * 64,
            "parser_result_artifact_id": "sec-parser-action-result-v2:"
            + "e" * 64
            + ":"
            + "f" * 64,
            "parser_action_use_artifact_id": "sec-parser-action-use-v2:" + "1" * 64,
            "parser_build": current_build,
        }
    )

    decision = map_quarterly_current_debt(
        request.model_copy(update={"current": current, "expected_build": current_build})
    )

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "current_interest_bearing_debt"
    assert decision.mapping.accounting_rules is not None
    assert (
        decision.mapping.accounting_rules.periods[0]
        .components[0]
        .current_debt_classification
        is not None
    )
    classification = (
        decision.mapping.accounting_rules.periods[0]
        .components[0]
        .current_debt_classification
    )
    assert classification.parser_report_artifact_hash == "c" * 64
    assert classification.parser_build == current_build


def test_cvr_current_debt_fact_projection_uses_only_persisted_report_observations():
    request = _request()
    assert (
        cvr_current_debt_parser_facts(
            request.current.accession_number, request.current.facts
        )
        == request.current.facts
    )

    with pytest.raises(ValueError, match="incomplete"):
        cvr_current_debt_parser_facts(
            request.current.accession_number, request.current.facts[:-1]
        )
    with pytest.raises(ValueError, match="repeats"):
        cvr_current_debt_parser_facts(
            request.current.accession_number,
            (*request.current.facts, request.current.facts[0]),
        )


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    (
        (
            "raw_content_hash",
            "0" * 64,
            "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            "parser_input_hash",
            "0" * 64,
            "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            "parser_fact_digest",
            "0" * 64,
            "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            "validation_profile_digest",
            "0" * 64,
            "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",
        ),
    ),
)
def test_quarterly_handoff_preserves_source_identity_refusals(field, value, reason):
    request = _request()
    mutated = request.current.model_copy(update={field: value})
    decision = map_quarterly_current_debt(
        request.model_copy(update={"current": mutated})
    )

    assert decision.status == "abstain"
    assert reason in decision.reason_codes
    assert decision.mapping is None


def test_quarterly_handoff_preserves_wrong_build_refusal():
    request = _request()
    mutated = request.current.model_copy(
        update={
            "parser_build": request.expected_build.model_copy(
                update={"runtime_digest": "0" * 64}
            )
        }
    )
    decision = map_quarterly_current_debt(
        request.model_copy(update={"current": mutated})
    )

    assert decision.status == "abstain"
    assert "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH" in decision.reason_codes


def test_quarterly_handoff_rejects_cutoff_or_accession_substitution():
    request = _request()
    with pytest.raises(ValidationError, match="source-bound|identity differs"):
        QuarterlyCurrentDebtMappingRequestV1.model_validate(
            request.model_copy(
                update={
                    "cutoff_at": datetime.fromisoformat("2026-12-22T00:00:00+00:00")
                }
            ).model_dump(mode="python")
        )

    with pytest.raises(ValidationError, match="source-bound|identity differs"):
        QuarterlyCurrentDebtMappingRequestV1.model_validate(
            request.model_copy(
                update={
                    "current": request.current.model_copy(
                        update={"accession_number": "0000019871-26-000022"}
                    )
                }
            ).model_dump(mode="python")
        )
