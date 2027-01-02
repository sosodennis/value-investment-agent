import ast
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from fundamental_service.calculator import calculate
from fundamental_service.capabilities.valuation.api import research_enterprise_value
from fundamental_service.fixed_target_solver import (
    FixedTargetSolverInputV1,
    solve_fixed_target,
)
from fundamental_service.verification import compare_artifact, independent_calculate
from test_capital_bridge_interval import _deterministic_pair
from test_enterprise_research import request as enterprise_request
from test_enterprise_research import scenario
from test_valuation_preparation import _facts, _market_policy, _prepare


def request(**changes):
    value = {
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
        "target_id": "fixed-price-test-target",
        "target_value": Decimal("100"),
        "parameter_id": "revenue-growth",
        "lower": Decimal("0"),
        "upper": Decimal("1"),
        "tolerance": Decimal("0.000000000001"),
        "cutoff_at": datetime(2026, 12, 31, tzinfo=timezone.utc),
        "measurement_date": datetime(2026, 9, 30, tzinfo=timezone.utc),
        "assumptions": ("margin and discount inputs are fixed caller assumptions",),
        "provenance_digests": ("a" * 64,),
        "roles": (
            {
                "role": "forward_model",
                "status": "supported",
                "evidence_digest": "b" * 64,
            },
        ),
    }
    value.update(changes)
    return FixedTargetSolverInputV1.model_validate(value)


def test_fixed_target_solver_returns_deterministic_numeric_artifact_with_provenance():
    req = request()

    def evaluate(parameter):
        return Decimal("50") + Decimal("100") * parameter

    first = solve_fixed_target(req, evaluate)
    second = solve_fixed_target(req, evaluate)
    assert first.status == "solved"
    assert first.parameter_value == Decimal("0.5")
    assert first.residual is not None and abs(first.residual) <= req.tolerance
    assert first.output_digest == second.output_digest
    assert first.input_digest
    assert first.model_version == "fcff_dcf-v2"
    assert first.target_id == "fixed-price-test-target"
    assert first.assumptions == req.assumptions
    assert first.provenance_digests == req.provenance_digests
    assert first.numerical_policy == "decimal-50-end-of-year-v1"


def test_missing_or_conflicting_role_refuses_without_zero_or_quote_lookup():
    req = request(roles=({"role": "capital_claims", "status": "missing"},))
    artifact = solve_fixed_target(req, lambda _: pytest.fail("evaluator must not run"))
    assert artifact.status == "refused"
    assert artifact.parameter_value is None
    assert artifact.target_value == Decimal("100")
    assert "FIXED_TARGET_ROLE_UNAVAILABLE" in artifact.issue_codes
    assert artifact.blocked_roles == ("capital_claims",)


def test_target_outside_bounds_is_explicit_no_solution():
    artifact = solve_fixed_target(
        request(target_value=Decimal("1000")), lambda p: Decimal("50") + p
    )
    assert artifact.status == "no_solution"
    assert artifact.parameter_value is None
    assert artifact.issue_codes == ("FIXED_TARGET_OUTSIDE_BOUNDS",)


def test_fixed_target_solver_uses_existing_enterprise_forward_model():
    base = enterprise_request(scenarios=(scenario(terminal_growth=Decimal("0.03")),))
    target_report = research_enterprise_value(base)
    target = target_report.results[0].enterprise_value
    assert target is not None
    req = request(
        target_value=target,
        parameter_id="terminal_growth",
        lower=Decimal("0.01"),
        upper=Decimal("0.05"),
    )

    def evaluate(parameter):
        updated = base.model_copy(
            update={"scenarios": (scenario(terminal_growth=parameter),)}
        )
        report = research_enterprise_value(updated)
        result = report.results[0]
        assert result.enterprise_value is not None
        return result.enterprise_value

    artifact = solve_fixed_target(req, evaluate)
    assert artifact.status == "solved"
    assert artifact.parameter_value == Decimal("0.03")
    assert artifact.target_value == target


def test_solver_module_has_no_quote_provider_dependency():
    path = Path(__file__).parents[1] / "src/fundamental_service/fixed_target_solver.py"
    tree = ast.parse(path.read_text())
    imported = {
        alias.name.lower()
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert not any("quote" in name or "provider" in name for name in imported)
    referenced = {
        node.id.lower() for node in ast.walk(tree) if isinstance(node, ast.Name)
    }
    assert not any("quote" in name or "provider" in name for name in referenced)


def test_test_only_decimal_whole_bridge_oracle_matches_calculator():
    preparation = _prepare(_facts(), market_policy=_market_policy())
    request, _evidence = _deterministic_pair(preparation)
    actual = calculate(request, allow_provisional=True)
    expected = independent_calculate(request, scope="conditional-arithmetic-v1")
    assert compare_artifact(expected, actual) == ()
    assert actual.intrinsic_value is not None
    assert actual.per_share_value is not None


def test_input_rejects_reversed_dates_and_bounds():
    with pytest.raises(ValueError):
        request(lower=Decimal("1"), upper=Decimal("0"))
    with pytest.raises(ValueError):
        request(measurement_date=datetime(2027, 1, 1, tzinfo=timezone.utc))
