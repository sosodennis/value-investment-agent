from decimal import Decimal

from datetime import date

import pytest

from fundamental_service.automatic_mapping import automatic_mapping_proposal
from fundamental_service.composite_debt_mapping import select_composite_debt
from fundamental_service.original_issuer import evaluate_original_issuer

from test_automatic_mapping import case


def composite_case(
    tmp_path,
    *,
    lease_value="398",
    total_value="2373",
    role="current_interest_bearing_debt",
    changes=None,
):
    request, _, _, _ = case(tmp_path)
    base = next(
        fact
        for fact in request.original.report.facts
        if fact.instant is not None and fact.is_numeric and fact.unit == "iso4217:USD"
    )
    total_local = (
        "LongTermDebtAndFinanceLeasesCurrent"
        if role == "current_interest_bearing_debt"
        else "LongTermDebtAndFinanceLeasesNoncurrent"
    )
    total = base.model_copy(
        update={
            "concept": f"tsla:{total_local}",
            "value": total_value,
            "decimals": "-6",
            "context_id": "composite-current",
            **(changes or {}),
        }
    )
    lease_local = (
        "FinanceLeaseLiabilityCurrent"
        if role == "current_interest_bearing_debt"
        else "FinanceLeaseLiabilityNoncurrent"
    )
    lease = base.model_copy(
        update={
            "concept": f"us-gaap:{lease_local}",
            "value": lease_value,
            "decimals": "-6",
            "context_id": "finance-lease-current",
        }
    )
    report = request.original.report.model_copy(
        update={"facts": (*request.original.report.facts, total, lease)}
    )
    original = evaluate_original_issuer(
        report,
        source=request.original.source,
        decision_at=request.original.decision_at,
    )
    return original


def test_composite_debt_subtracts_finance_lease_once(tmp_path):
    original = composite_case(tmp_path)

    selection = select_composite_debt(
        original, "current_interest_bearing_debt", security_id="TSLA"
    )

    assert selection.rules is not None
    assert len(selection.selected) == 2
    assert Decimal(selection.selected[0].value) + Decimal(
        selection.selected[1].value
    ) * -1 == Decimal("1975")


def test_composite_noncurrent_debt_subtracts_finance_lease_once(tmp_path):
    original = composite_case(
        tmp_path,
        role="long_term_interest_bearing_debt",
        lease_value="175",
        total_value="2857",
    )

    selection = select_composite_debt(
        original, "long_term_interest_bearing_debt", security_id="TSLA"
    )

    assert selection.rules is not None
    assert Decimal(selection.selected[0].value) - Decimal(
        selection.selected[1].value
    ) == Decimal("2682")


def test_composite_shape_is_selected_by_automatic_mapping_owner(tmp_path):
    original = composite_case(tmp_path)

    proposal = automatic_mapping_proposal(
        "current_interest_bearing_debt",
        original=original,
        mapping_version="synthetic-composite-v1",
    )

    assert proposal is not None
    assert proposal.source_concept == (
        "components:current_interest_bearing_debt:composite-debt-minus-finance-lease"
    )


def test_composite_debt_refuses_finance_lease_larger_than_total(tmp_path):
    original = composite_case(tmp_path, lease_value="2400")

    selection = select_composite_debt(original, "current_interest_bearing_debt")

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_COMPOSITE_DEBT_RESIDUAL_INVALID",)


def test_composite_debt_refuses_conflicting_duplicate_total(tmp_path):
    original = composite_case(tmp_path)
    base = next(
        fact
        for fact in original.report.facts
        if fact.concept == "tsla:LongTermDebtAndFinanceLeasesCurrent"
    )
    conflict = base.model_copy(update={"value": "2374", "context_id": "conflict"})
    report = original.report.model_copy(
        update={"facts": (*original.report.facts, conflict)}
    )
    changed = evaluate_original_issuer(
        report,
        source=original.source,
        decision_at=original.decision_at,
    )

    selection = select_composite_debt(changed, "current_interest_bearing_debt")

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_COMPOSITE_DEBT_CONFLICT",)


@pytest.mark.parametrize(
    "changes, reason",
    (
        (
            {"entity_identifier": "not-a-cik"},
            "MAPPING_COMPOSITE_DEBT_COMPONENT_INVALID",
        ),
        ({"instant": date(2026, 12, 31)}, "MAPPING_PERIOD_AFTER_ORIGINAL"),
    ),
)
def test_composite_debt_refuses_invalid_identity_and_future_period(
    tmp_path, changes, reason
):
    original = composite_case(tmp_path, changes=changes)

    selection = select_composite_debt(original, "current_interest_bearing_debt")

    assert selection.rules is None
    assert selection.reason_codes == (reason,)


@pytest.mark.parametrize(
    "changes",
    (
        {"value": "-1"},
        {"unit": "iso4217:EUR"},
        {"security_scope": "segmented"},
        {"consolidation_scope": "segmented"},
        {"decimals": "not-an-integer"},
    ),
)
def test_composite_debt_refuses_invalid_accounting_shape(tmp_path, changes):
    original = composite_case(tmp_path, changes=changes)

    selection = select_composite_debt(original, "current_interest_bearing_debt")

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_COMPOSITE_DEBT_COMPONENT_INVALID",)
