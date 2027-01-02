"""Test-only fixed-target characterization over an existing forward evaluator.

This module does not acquire quotes or publish a market-priced valuation. It
only records a caller-supplied target and solves one declared parameter against
an evaluator that is already bound to the selected model.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, localcontext
from typing import Callable, Literal

from pydantic import Field, model_validator

from .contracts import StrictModel
from .numerical_policy import VALUATION_NUMERICAL_POLICY
from .serialization import sha256_digest


class FixedTargetRoleV1(StrictModel):
    role: str = Field(min_length=1)
    status: Literal["supported", "missing", "conflict", "unsupported"]
    evidence_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class FixedTargetSolverInputV1(StrictModel):
    protocol: Literal["fixed-target-solver-input-v1"] = "fixed-target-solver-input-v1"
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    target_value: Decimal
    parameter_id: str = Field(min_length=1)
    lower: Decimal
    upper: Decimal
    tolerance: Decimal = Field(gt=0)
    cutoff_at: datetime
    measurement_date: datetime
    numerical_policy: str = VALUATION_NUMERICAL_POLICY
    assumptions: tuple[str, ...] = Field(min_length=1)
    provenance_digests: tuple[str, ...] = Field(min_length=1)
    roles: tuple[FixedTargetRoleV1, ...] = ()
    monotonic_direction: Literal["increasing", "decreasing"] = "increasing"
    max_iterations: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def valid_bounds(self) -> FixedTargetSolverInputV1:
        if self.lower >= self.upper:
            raise ValueError("fixed-target bounds must be ordered")
        if self.cutoff_at < self.measurement_date:
            raise ValueError("cutoff must be on or after measurement date")
        if any(
            role.status == "supported" and role.evidence_digest is None
            for role in self.roles
        ):
            raise ValueError("supported roles require evidence digests")
        return self


class FixedTargetEvaluationV1(StrictModel):
    parameter: Decimal
    value: Decimal
    residual: Decimal


class FixedTargetSolverArtifactV1(StrictModel):
    protocol: Literal["fixed-target-solver-artifact-v1"] = (
        "fixed-target-solver-artifact-v1"
    )
    status: Literal["solved", "refused", "no_solution"]
    input_digest: str
    model_id: str
    model_version: str
    target_id: str
    parameter_id: str
    target_value: Decimal
    parameter_value: Decimal | None
    residual: Decimal | None
    evaluations: tuple[FixedTargetEvaluationV1, ...]
    blocked_roles: tuple[str, ...] = ()
    assumptions: tuple[str, ...]
    provenance_digests: tuple[str, ...]
    issue_codes: tuple[str, ...]
    numerical_policy: str
    cutoff_at: datetime
    measurement_date: datetime

    @property
    def output_digest(self) -> str:
        return sha256_digest(self)


def solve_fixed_target(
    request: FixedTargetSolverInputV1,
    evaluate: Callable[[Decimal], Decimal],
) -> FixedTargetSolverArtifactV1:
    """Solve one parameter with deterministic Decimal bisection.

    The evaluator is caller-owned and must already be bound to the existing
    forward model. No market provider or quote source is consulted here.
    """
    request = FixedTargetSolverInputV1.model_validate(request)
    blocked = tuple(role.role for role in request.roles if role.status != "supported")
    if blocked:
        return _artifact(
            request,
            "refused",
            (),
            None,
            None,
            ("FIXED_TARGET_ROLE_UNAVAILABLE", *blocked),
            blocked_roles=blocked,
        )
    with localcontext() as context:
        context.prec = 50
        low, high = request.lower, request.upper
        evaluations: list[FixedTargetEvaluationV1] = []

        def observe(parameter: Decimal) -> Decimal:
            value = Decimal(evaluate(parameter))
            residual = value - request.target_value
            evaluations.append(
                FixedTargetEvaluationV1(
                    parameter=parameter, value=value, residual=residual
                )
            )
            return residual

        low_residual = observe(low)
        high_residual = observe(high)
        if request.monotonic_direction == "decreasing":
            low_residual, high_residual = -low_residual, -high_residual
        if low_residual > 0 or high_residual < 0:
            return _artifact(
                request,
                "no_solution",
                tuple(evaluations),
                None,
                None,
                ("FIXED_TARGET_OUTSIDE_BOUNDS",),
            )
        best = (
            evaluations[0]
            if abs(evaluations[0].residual) <= abs(evaluations[1].residual)
            else evaluations[1]
        )
        for _ in range(request.max_iterations):
            midpoint = (low + high) / Decimal(2)
            residual = observe(midpoint)
            candidate = evaluations[-1]
            if abs(residual) <= request.tolerance:
                return _artifact(
                    request,
                    "solved",
                    tuple(evaluations),
                    candidate.parameter,
                    residual,
                    (),
                )
            signed = (
                -residual if request.monotonic_direction == "decreasing" else residual
            )
            if abs(residual) < abs(best.residual):
                best = candidate
            if signed < 0:
                low = midpoint
            else:
                high = midpoint
        if abs(best.residual) <= request.tolerance:
            return _artifact(
                request, "solved", tuple(evaluations), best.parameter, best.residual, ()
            )
        return _artifact(
            request,
            "no_solution",
            tuple(evaluations),
            None,
            None,
            ("FIXED_TARGET_RESIDUAL_EXCEEDS_TOLERANCE",),
        )


def _artifact(
    request,
    status,
    evaluations,
    parameter,
    residual,
    issue_codes,
    *,
    blocked_roles=(),
):
    return FixedTargetSolverArtifactV1(
        status=status,
        input_digest=sha256_digest(request),
        model_id=request.model_id,
        model_version=request.model_version,
        target_id=request.target_id,
        parameter_id=request.parameter_id,
        target_value=request.target_value,
        parameter_value=parameter,
        residual=residual,
        evaluations=evaluations,
        blocked_roles=tuple(blocked_roles),
        assumptions=request.assumptions,
        provenance_digests=request.provenance_digests,
        issue_codes=tuple(issue_codes),
        numerical_policy=request.numerical_policy,
        cutoff_at=request.cutoff_at,
        measurement_date=request.measurement_date,
    )
