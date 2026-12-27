import json
import hashlib
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from fundamental_service import current_debt_mapping
from fundamental_service.accounting_roles import (
    AccountingRoleError,
    evaluate_period_rule,
)
from fundamental_service.serialization import sha256_digest

EVIDENCE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "issue500-cvr-current-debt-source-evidence.json"
)


def _sources():
    fixture = json.loads(EVIDENCE_PATH.read_text())
    source_type = current_debt_mapping.CurrentDebtParserSourceV1
    q3 = source_type.model_validate_json(json.dumps(fixture["sources"]["Q3"]))
    q2 = source_type.model_validate_json(json.dumps(fixture["sources"]["Q2"]))
    return q3, q2


def _fact(source, concept, *, instant=None, dimension_member=None, dimensionless=False):
    matches = tuple(
        fact
        for fact in source.facts
        if fact.concept == concept
        and (instant is None or fact.instant == instant)
        and (
            dimension_member is None
            or any(member == dimension_member for _, member in fact.dimensions)
        )
        and (not dimensionless or not fact.dimensions)
    )
    assert len(matches) == 1
    return matches[0]


def test_registered_cvr_current_debt_selects_one_balance_sheet_fact():
    q3, q2 = _sources()

    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)

    assert selection.rules is not None, selection.reason_codes
    assert selection.reason_codes == ()
    assert selection.rules.normalized_field == "current_interest_bearing_debt"
    assert selection.rules.accession_number == "0000019871-26-000025"
    assert selection.rules.raw_content_hash == (
        "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
    )
    assert selection.rules.parser_fact_digest == (
        "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
    )

    period_rule = selection.rules.periods[0]
    assert period_rule.disposition == "classified"
    assert len(period_rule.components) == 1
    assert len(period_rule.source_references()) == len(selection.selected)
    base_fact = _fact(
        q3,
        "us-gaap:OtherLiabilitiesCurrent",
        instant=date(2026, 9, 30),
    )
    component = period_rule.components[0]
    assert component.parsed_fact_digest == sha256_digest(base_fact)
    assert base_fact.context_id == "C_4b135620-fb04-4b6e-9306-6dcd7cbea6b7"
    assert base_fact.unit == "iso4217:USD"
    assert base_fact.decimals == "-3"
    assert Decimal(base_fact.value) == Decimal("1500000")
    assert evaluate_period_rule(
        selection.rules, period_rule, selection.selected
    ) == Decimal("1500000")

    classification = component.current_debt_classification
    assert classification is not None
    assert classification.parser_report_artifact_hash == (
        "780112571aa7372083dc1dfcb93648c0c5788992007f9bbe59d81d2a2e1c930a"
    )
    assert classification.source_available_at.isoformat() == "2026-11-06T16:31:34+00:00"
    assert classification.source_captured_at > classification.cutoff_at
    assert classification.source_available_at <= classification.cutoff_at
    assert classification.prior_instrument.accession_number == "0000019871-26-000022"
    assert classification.prior_instrument.measurement_period_end == date(2026, 6, 30)
    assert classification.prior_instrument.paid_off_at == date(2026, 7, 31)

    component_digest = component.parsed_fact_digest
    corroborated_or_excluded = {
        observation.parsed_fact_digest: observation.disposition
        for observation in classification.reference_observations
    }
    expected_reference_dispositions = {
        sha256_digest(
            _fact(
                q3,
                "us-gaap:OtherLiabilityCurrentRelatedPartyTypeExtensibleEnumeration",
                instant=date(2026, 9, 30),
            )
        ): "corroboration",
        sha256_digest(
            _fact(
                q3,
                "us-gaap:DebtInstrumentCarryingAmount",
                instant=date(2026, 9, 30),
                dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
            )
        ): "corroboration",
        sha256_digest(
            _fact(
                q3,
                "us-gaap:DebtInstrumentCarryingAmount",
                instant=date(2026, 9, 30),
                dimension_member="cvr:CRMFundingLLCMember",
            )
        ): "corroboration",
        sha256_digest(
            _fact(
                q3,
                "us-gaap:LinesOfCreditCurrent",
                instant=date(2026, 9, 30),
                dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
            )
        ): "corroboration",
        sha256_digest(
            _fact(
                q3,
                "us-gaap:DebtInstrumentFaceAmount",
                instant=date(2026, 7, 31),
            )
        ): "excluded",
        sha256_digest(
            _fact(
                q3,
                "us-gaap:LinesOfCreditCurrent",
                instant=date(2026, 9, 30),
                dimensionless=True,
            )
        ): "excluded",
    }
    narrative_digests = {
        passage.parsed_fact_digest for passage in classification.narrative_passages
    }
    assert len(corroborated_or_excluded) == len(classification.reference_observations)
    assert corroborated_or_excluded == expected_reference_dispositions
    assert component_digest not in corroborated_or_excluded
    assert len(narrative_digests) == 2
    assert {
        (passage.reason_code, passage.disposition)
        for passage in classification.narrative_passages
    } == {
        ("identifies_single_term_loan", "supporting"),
        ("states_period_end_outstanding_amount", "supporting"),
        ("stale_fair_value_note_label", "excluded"),
        ("identifies_related_party_lender", "supporting"),
        ("states_related_party_period_end_outstanding_amount", "supporting"),
    }
    assert set(period_rule.source_references()) == {
        sha256_digest(fact) for fact in selection.selected
    }
    assert set(classification.source_reference_digests()) == (
        {sha256_digest(fact) for fact in selection.selected} - {component_digest}
    )

    carrying = _fact(
        q3,
        "us-gaap:DebtInstrumentCarryingAmount",
        instant=date(2026, 9, 30),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    face = _fact(
        q3,
        "us-gaap:DebtInstrumentFaceAmount",
        instant=date(2026, 7, 31),
    )
    assert carrying.value == base_fact.value
    assert face.value == base_fact.value
    assert corroborated_or_excluded[sha256_digest(carrying)] == "corroboration"
    assert corroborated_or_excluded[sha256_digest(face)] == "excluded"
    assert sha256_digest(carrying) != component_digest
    assert sha256_digest(face) != component_digest
    assert all(
        passage.disposition == "supporting"
        for passage in classification.narrative_passages
        if passage.parsed_fact_digest in narrative_digests
        and passage.reason_code != "stale_fair_value_note_label"
    )


@pytest.mark.parametrize(
    "mutate, expected_reason",
    (
        (
            lambda source: source.model_copy(update={"raw_content_hash": "0" * 64}),
            "MAPPING_CVR_CURRENT_DEBT_SOURCE_IDENTITY_MISMATCH",
        ),
        (
            lambda source: source.model_copy(
                update={
                    "facts": tuple(
                        fact.model_copy(update={"value": "1500001"})
                        if fact.concept == "us-gaap:DebtInstrumentFaceAmount"
                        else fact
                        for fact in source.facts
                    )
                }
            ),
            "MAPPING_CVR_CURRENT_DEBT_OVERLAP_UNRESOLVED",
        ),
        (
            lambda source: source.model_copy(
                update={
                    "facts": tuple(
                        fact.model_copy(update={"unit": "iso4217:CAD"})
                        if fact.concept == "us-gaap:OtherLiabilitiesCurrent"
                        else fact
                        for fact in source.facts
                    )
                }
            ),
            "MAPPING_CVR_CURRENT_DEBT_FACT_IDENTITY_MISMATCH",
        ),
        (
            lambda source: source.model_copy(
                update={
                    "facts": tuple(
                        fact.model_copy(update={"instant": date(2026, 10, 1)})
                        if fact.concept == "us-gaap:OtherLiabilitiesCurrent"
                        else fact
                        for fact in source.facts
                    )
                }
            ),
            "MAPPING_CVR_CURRENT_DEBT_FACT_IDENTITY_MISMATCH",
        ),
        (
            lambda source: source.model_copy(
                update={
                    "facts": tuple(
                        fact
                        for fact in source.facts
                        if fact.concept
                        != "us-gaap:RelatedPartyTransactionsDisclosureTextBlock"
                    )
                }
            ),
            "MAPPING_CVR_CURRENT_DEBT_NARRATIVE_MISMATCH",
        ),
        (
            lambda source: source.model_copy(
                update={
                    "facts": tuple(
                        fact.model_copy(
                            update={
                                "value": fact.value.replace(
                                    "July 2026 Related Party Note", "unidentified note"
                                )
                            }
                        )
                        if fact.concept
                        in {
                            "us-gaap:DebtDisclosureTextBlock",
                            "us-gaap:RelatedPartyTransactionsDisclosureTextBlock",
                        }
                        else fact
                        for fact in source.facts
                    )
                }
            ),
            "MAPPING_CVR_CURRENT_DEBT_NARRATIVE_MISMATCH",
        ),
    ),
)
def test_changed_or_incomplete_evidence_never_approves(mutate, expected_reason):
    q3, q2 = _sources()

    selection = current_debt_mapping.select_cvr_current_debt(mutate(q3), q2)

    assert selection.rules is None
    assert expected_reason in selection.reason_codes


def test_changed_complete_debt_inventory_never_approves_long_term_debt_absence():
    q3, q2 = _sources()
    changed_inventory = q3.model_copy(
        update={
            "facts": tuple(
                fact.model_copy(
                    update={
                        "value": fact.value.replace(
                            "The Company's debt consists of",
                            "The Company reports debt of",
                        )
                    }
                )
                if fact.concept == "us-gaap:SubstantialDoubtAboutGoingConcernTextBlock"
                else fact
                for fact in q3.facts
            )
        }
    )

    selection = current_debt_mapping.select_cvr_current_debt(changed_inventory, q2)

    assert selection.rules is None
    assert selection.long_term_rules is None
    assert "MAPPING_CVR_CURRENT_DEBT_EVIDENCE_CHANGED" in selection.reason_codes


def test_equal_amount_dimensioned_facts_cannot_replace_balance_sheet_claim():
    q3, q2 = _sources()
    base = _fact(
        q3,
        "us-gaap:OtherLiabilitiesCurrent",
        instant=date(2026, 9, 30),
    )
    carrying = _fact(
        q3,
        "us-gaap:DebtInstrumentCarryingAmount",
        instant=date(2026, 9, 30),
        dimension_member="cvr:JulyTwoThousandTwentySixRelatedParyNoteMember",
    )
    assert carrying.value == base.value == "1500000"

    no_balance_sheet_fact = q3.model_copy(
        update={"facts": tuple(fact for fact in q3.facts if fact != base)}
    )
    selection = current_debt_mapping.select_cvr_current_debt(no_balance_sheet_fact, q2)

    assert selection.rules is None
    assert "MAPPING_CVR_CURRENT_DEBT_FACT_IDENTITY_MISMATCH" in selection.reason_codes


def test_second_current_liability_claim_refuses_with_overlap_reason():
    q3, q2 = _sources()
    base = _fact(
        q3,
        "us-gaap:OtherLiabilitiesCurrent",
        instant=date(2026, 9, 30),
    )
    competing = base.model_copy(
        update={"context_id": "C_competing_current_liability", "value": "750000"}
    )
    q3_with_competing_claim = q3.model_copy(
        update={"facts": tuple((*q3.facts, competing))}
    )

    selection = current_debt_mapping.select_cvr_current_debt(
        q3_with_competing_claim, q2
    )

    assert selection.rules is None
    assert "MAPPING_CVR_CURRENT_DEBT_OVERLAP_UNRESOLVED" in selection.reason_codes


def test_additional_current_debt_concept_refuses_with_overlap_reason():
    q3, q2 = _sources()
    base = _fact(
        q3,
        "us-gaap:OtherLiabilitiesCurrent",
        instant=date(2026, 9, 30),
    )
    competing = base.model_copy(
        update={
            "concept": "us-gaap:ShortTermBorrowings",
            "context_id": "C_competing_short_term_borrowing",
        }
    )
    q3_with_competing_debt = q3.model_copy(
        update={"facts": tuple((*q3.facts, competing))}
    )

    selection = current_debt_mapping.select_cvr_current_debt(q3_with_competing_debt, q2)

    assert selection.rules is None
    assert "MAPPING_CVR_CURRENT_DEBT_OVERLAP_UNRESOLVED" in selection.reason_codes


def test_q2_march_facility_is_prior_paid_off_evidence_not_a_q3_component():
    q3, q2 = _sources()

    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)

    assert selection.rules is not None, selection.reason_codes
    period_rule = selection.rules.periods[0]
    assert len(period_rule.components) == 1
    classification = period_rule.components[0].current_debt_classification
    assert classification is not None
    assert classification.prior_instrument.accession_number == q2.accession_number
    assert classification.prior_instrument.measurement_period_end == date(2026, 6, 30)
    assert classification.prior_instrument.paid_off_at == date(2026, 7, 31)
    assert classification.prior_instrument.old_facility_fact_digests == (
        "303664883b260e4fd904176065ba79be78021b88dd8b2c0fe640a7570c146b1e",
        "d5c042973c2a99a8841bd8f95029789ff6eb76a1ca3727fb01f045d31564d30d",
    )
    assert classification.prior_instrument.new_note_face_amount_fact_digest == (
        "bae6130bcbe9dcf42ce591e2f04193dd9bc6e6278ad06741a751215af5ca3f08"
    )
    assert classification.prior_instrument.measurement_period_end < date(2026, 9, 30)
    assert classification.prior_instrument.paid_off_at < date(2026, 9, 30)
    assert classification.prior_instrument.old_facility_fact_digests
    assert all(
        component.parsed_fact_digest
        not in classification.prior_instrument.old_facility_fact_digests
        for component in period_rule.components
    )


def test_registered_sources_can_replay_same_filings_at_a_later_cutoff():
    q3, q2 = _sources()
    cutoff = datetime.fromisoformat("2026-12-26T08:30:40.918930+00:00")
    current_q3 = q3.model_copy(
        update={
            "cutoff_at": cutoff,
            "parser_report_artifact_hash": "f" * 64,
            "parser_action_delivery_artifact_id": (
                "sec-parser-action-delivery-v2:" + "1" * 64
            ),
            "parser_result_artifact_id": (
                "sec-parser-action-result-v2:" + "2" * 64 + ":" + "3" * 64
            ),
            "parser_action_use_artifact_id": ("sec-parser-action-use-v2:" + "4" * 64),
        }
    )
    prior_q2 = q2.model_copy(
        update={
            "cutoff_at": cutoff,
            "parser_report_artifact_hash": "e" * 64,
            "parser_action_delivery_artifact_id": (
                "sec-parser-action-delivery-v2:" + "5" * 64
            ),
            "parser_result_artifact_id": (
                "sec-parser-action-result-v2:" + "6" * 64 + ":" + "7" * 64
            ),
            "parser_action_use_artifact_id": ("sec-parser-action-use-v2:" + "8" * 64),
        }
    )

    registered_q3 = type(q3).model_validate_json(current_q3.model_dump_json())
    registered_q2 = type(q2).model_validate_json(prior_q2.model_dump_json())
    selection = current_debt_mapping.select_cvr_current_debt(
        registered_q3, registered_q2
    )

    assert selection.rules is not None, selection.reason_codes
    assert selection.rules.periods[0].period.period_end == date(2026, 9, 30)
    assert (
        selection.rules.periods[0].components[0].current_debt_classification.cutoff_at
        == cutoff
    )


def test_persisted_classification_rejects_parser_artifact_substitution():
    q3, q2 = _sources()
    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)
    assert selection.rules is not None, selection.reason_codes
    classification = (
        selection.rules.periods[0].components[0].current_debt_classification
    )
    assert classification is not None
    changed = classification.model_dump(mode="json")
    changed["parser_action_use_artifact_id"] = (
        "sec-parser-action-delivery-v2:" + "0" * 64
    )

    with pytest.raises(ValidationError):
        type(classification).model_validate(changed)


def test_persisted_classification_rejects_prior_source_fact_substitution():
    q3, q2 = _sources()
    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)
    assert selection.rules is not None, selection.reason_codes
    classification = (
        selection.rules.periods[0].components[0].current_debt_classification
    )
    assert classification is not None
    changed = classification.prior_instrument.model_dump(mode="json")
    changed["old_facility_fact_digests"] = ["a" * 64, "b" * 64]

    with pytest.raises(ValidationError):
        type(classification.prior_instrument).model_validate(changed)


def test_narrative_reason_must_bind_its_exact_source_passage():
    q3, q2 = _sources()
    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)
    assert selection.rules is not None, selection.reason_codes
    classification = (
        selection.rules.periods[0].components[0].current_debt_classification
    )
    assert classification is not None
    passage = classification.narrative_passages[0]
    changed = passage.model_dump(mode="json")
    changed["exact_quote"] = (
        "This unrelated sentence cannot identify the debt instrument."
    )
    changed["quote_sha256"] = hashlib.sha256(
        changed["exact_quote"].encode("utf-8")
    ).hexdigest()

    with pytest.raises(ValidationError):
        type(passage).model_validate(changed)


def test_reference_disposition_must_match_inclusion_or_exclusion_reason():
    q3, q2 = _sources()
    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)
    assert selection.rules is not None, selection.reason_codes
    classification = (
        selection.rules.periods[0].components[0].current_debt_classification
    )
    assert classification is not None
    observation = next(
        item
        for item in classification.reference_observations
        if item.reason_code == "same_note_arrangement_dimension"
    )
    changed = observation.model_dump(mode="json")
    changed["disposition"] = "excluded"

    with pytest.raises(ValidationError):
        type(observation).model_validate(changed)


def test_accounting_evaluator_rejects_changed_selected_fact_digest():
    q3, q2 = _sources()
    selection = current_debt_mapping.select_cvr_current_debt(q3, q2)
    assert selection.rules is not None, selection.reason_codes
    period_rule = selection.rules.periods[0]
    component = period_rule.components[0]
    classification = component.current_debt_classification
    assert classification is not None
    changed_classification = classification.model_copy(
        update={"selected_fact_digest": "0" * 64}
    )
    changed_component = component.model_copy(
        update={"current_debt_classification": changed_classification}
    )
    changed_rule = period_rule.model_copy(update={"components": (changed_component,)})

    with pytest.raises(AccountingRoleError, match="exact source-bound"):
        evaluate_period_rule(
            selection.rules,
            changed_rule,
            selection.selected,
        )
