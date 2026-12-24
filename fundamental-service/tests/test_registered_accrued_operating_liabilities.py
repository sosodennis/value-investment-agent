from datetime import date
from decimal import Decimal

import pytest

import fundamental_service.registered_accrued_operating_liabilities as accrued
from fundamental_service.accounting_roles import evaluate_period_rule
from fundamental_service.arelle_parser import fact_semantic_digest
from test_automatic_mapping import case

INSTANT = date(2023, 12, 31)


def _registered_case(tmp_path, monkeypatch, *, extra):
    request, _, _, _ = case(
        tmp_path / "actual",
        extra=extra,
        proposal_changes={"normalized_field": "accrued_operating_liabilities"},
    )
    source = request.original.source
    monkeypatch.setattr(
        accrued,
        "_ORIGINALS",
        {
            (source.cik, source.accession_number): (
                accrued.OriginalAccruedOperatingLiabilitiesScope(
                    source.content_hash,
                    source.parser_input_hash,
                    fact_semantic_digest(request.original.report),
                    (INSTANT,),
                )
            )
        },
    )
    return request


def _fact(template, concept, context_id, value, *, dimensions=()):
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    return base.model_copy(
        update={
            "concept": concept,
            "context_id": context_id,
            "value": str(value),
            "period_start": None,
            "period_end": None,
            "instant": INSTANT,
            "dimensions": dimensions,
            "consolidation_scope": "consolidated",
        }
    )


def test_registered_accrued_operating_liabilities_sums_separate_statement_rows(
    tmp_path, monkeypatch
):
    template, _, _, _ = case(tmp_path / "template")
    accrued_total = _fact(
        template,
        "us-gaap:AccruedLiabilitiesCurrent",
        "other-accrued-2023",
        129963,
    )
    employee_accrual = _fact(
        template,
        "us-gaap:EmployeeRelatedLiabilitiesCurrent",
        "wages-accrued-2023",
        514900,
    )
    other_accrual_component = _fact(
        template,
        "us-gaap:OtherAccruedLiabilitiesCurrent",
        "other-accrued-component-2023",
        109621,
    )
    settlement_component = _fact(
        template,
        "us-gaap:SettlementLiabilitiesCurrent",
        "settlement-component-2023",
        0,
    )
    segment_employee_accrual = _fact(
        template,
        "us-gaap:EmployeeRelatedLiabilitiesCurrent",
        "segment-wages-accrued-2023",
        514900,
        dimensions=(
            ("us-gaap:StatementBusinessSegmentsAxis", "cvr:AssemblyEquipmentMember"),
        ),
    )
    request = _registered_case(
        tmp_path,
        monkeypatch,
        extra=(
            accrued_total,
            accrued_total,
            employee_accrual,
            other_accrual_component,
            settlement_component,
            segment_employee_accrual,
        ),
    )

    selection = accrued.select_registered_accrued_operating_liabilities(
        request.original,
        source_concept=accrued.ACCRUED_OPERATING_LIABILITIES,
    )

    assert selection.reason_codes == ()
    assert selection.rules is not None
    assert len(selection.selected) == 2
    assert {(fact.concept, Decimal(fact.value)) for fact in selection.selected} == {
        ("us-gaap:AccruedLiabilitiesCurrent", Decimal("129963")),
        ("us-gaap:EmployeeRelatedLiabilitiesCurrent", Decimal("514900")),
    }
    assert {reason for _, reason in selection.rejected} == {
        "MAPPING_ACCRUED_LIABILITIES_COMPONENT_UNSUPPORTED",
        "MAPPING_ACCRUED_LIABILITIES_OVERLAP",
    }
    assert evaluate_period_rule(
        selection.rules,
        selection.rules.periods[0],
        selection.selected,
    ) == Decimal("644863")


def test_registered_accrued_operating_liabilities_abstains_if_a_component_is_missing(
    tmp_path, monkeypatch
):
    template, _, _, _ = case(tmp_path / "template")
    accrued_total = _fact(
        template,
        "us-gaap:AccruedLiabilitiesCurrent",
        "other-accrued-2023",
        129963,
    )
    request = _registered_case(tmp_path, monkeypatch, extra=(accrued_total,))

    selection = accrued.select_registered_accrued_operating_liabilities(
        request.original,
        source_concept=accrued.ACCRUED_OPERATING_LIABILITIES,
    )

    assert selection.rules is None
    assert selection.reason_codes == (
        "MAPPING_ACCRUED_LIABILITIES_COMPONENTS_INCOMPLETE",
    )


def test_registered_accrued_operating_liabilities_abstains_on_component_conflict(
    tmp_path, monkeypatch
):
    template, _, _, _ = case(tmp_path / "template")
    accrued_total = _fact(
        template,
        "us-gaap:AccruedLiabilitiesCurrent",
        "other-accrued-2023-a",
        129963,
    )
    conflicting_total = _fact(
        template,
        "us-gaap:AccruedLiabilitiesCurrent",
        "other-accrued-2023-b",
        129964,
    )
    employee_accrual = _fact(
        template,
        "us-gaap:EmployeeRelatedLiabilitiesCurrent",
        "wages-accrued-2023",
        514900,
    )
    request = _registered_case(
        tmp_path,
        monkeypatch,
        extra=(accrued_total, conflicting_total, employee_accrual),
    )

    selection = accrued.select_registered_accrued_operating_liabilities(
        request.original,
        source_concept=accrued.ACCRUED_OPERATING_LIABILITIES,
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_ACCRUED_LIABILITIES_COMPONENT_CONFLICT",)


@pytest.mark.parametrize("source_concept", ("registered:unsupported", ""))
def test_registered_accrued_operating_liabilities_rejects_an_unreviewed_concept(
    tmp_path, monkeypatch, source_concept
):
    template, _, _, _ = case(tmp_path / "template")
    request = _registered_case(tmp_path, monkeypatch, extra=())

    selection = accrued.select_registered_accrued_operating_liabilities(
        request.original,
        source_concept=source_concept,
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_ACCRUED_LIABILITIES_CONCEPT_UNREVIEWED",)
