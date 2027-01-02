"""Conditional EV sensitivity keeps exact rates and signed terminal amounts."""

from decimal import Decimal

import pytest
from fundamental_service.capabilities.valuation.api import (
    EnterpriseResearchReportV1,
    research_enterprise_value,
)
from fundamental_service.capabilities.valuation.enterprise_sensitivity import (
    terminal_dependence,
)
from pydantic import ValidationError
from test_enterprise_research import request, scenario


def test_discount_boundary_keeps_coordinates_and_refuses_value():
    baseline = scenario(
        risk_free_rate=Decimal("0.1"),
        beta=Decimal("0"),
        debt_weight=Decimal("0"),
        equity_weight=Decimal("1"),
        terminal_growth=Decimal("0.09"),
    )
    researched = research_enterprise_value(
        request(scenarios=(baseline,), sensitivity_scenario_id=baseline.scenario_id)
    )
    assert researched.sensitivity is not None
    cells = {
        (cell.coordinate.wacc_shock_bp, cell.coordinate.terminal_growth_shock_bp): cell
        for cell in researched.sensitivity.cells
    }
    assert cells[-100, -50].status == "computed"
    assert cells[0, 0].status == "computed"
    for growth_shock in (0, 50):
        cell = cells[-100, growth_shock]
        assert cell.status == "refused"
        assert cell.reason == "DISCOUNT_RATE_INVALID"
        assert "enterprise_value" not in cell.model_dump()
        assert cell.coordinate.wacc == Decimal("0.09")
        assert cell.coordinate.terminal_growth == (
            Decimal("0.09") + Decimal(growth_shock).scaleb(-4)
        )
    assert len(cells) == 9


@pytest.mark.parametrize(
    ("enterprise_value", "terminal_pv", "ratio", "reason"),
    (
        ("10", "0", "0", None),
        ("10", "15", "1.5", None),
        ("0", "15", None, "nonpositive_enterprise_value"),
        ("-10", "-3", None, "nonpositive_enterprise_value"),
        ("10", "-3", None, "negative_discounted_terminal_value"),
    ),
)
def test_terminal_dependence_follows_sign_policy(
    enterprise_value, terminal_pv, ratio, reason
):
    dependence = terminal_dependence(Decimal(enterprise_value), Decimal(terminal_pv))
    if ratio is None:
        assert dependence.status == "unavailable"
        assert dependence.reason == reason
    else:
        assert dependence.status == "computed"
        assert dependence.ratio == Decimal(ratio)


def test_sensitivity_report_rejects_duplicate_cells_and_mismatched_parent():
    report = research_enterprise_value(request(sensitivity_scenario_id="baseline"))
    payload = report.model_dump()
    assert report.sensitivity is not None
    payload["sensitivity"]["cells"] = (
        *payload["sensitivity"]["cells"][:-1],
        payload["sensitivity"]["cells"][0],
    )
    with pytest.raises(ValidationError, match="ordered policy coordinates"):
        EnterpriseResearchReportV1.model_validate(payload)

    payload = report.model_dump()
    payload["sensitivity"]["input_digest"] = "0" * 64
    with pytest.raises(ValidationError, match="must bind the report and scenario"):
        EnterpriseResearchReportV1.model_validate(payload)
