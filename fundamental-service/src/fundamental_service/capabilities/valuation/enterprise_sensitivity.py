"""Fixed-policy WACC and growth sensitivity for conditional enterprise value."""

from datetime import datetime
from decimal import Decimal, DecimalException
from itertools import product
from typing import Annotated, Final, Literal

from pydantic import Field, model_validator

from ...contracts import CalculationNodeV1, ForecastAssumptionsV1, StrictModel
from ...forecast_timeline_contracts import ForecastTimelineV1
from ...numerical_policy import using_valuation_context
from ...operating_forecast import OperatingForecastV2
from ...operating_projection import OperatingProjectionError
from .enterprise_projection import discount_enterprise_nodes

_GRID_COORDINATES = tuple(product((-100, 0, 100), (-50, 0, 50)))
_GRID_POLICY: Final = "conditional-ev-wacc-growth-grid-v1"


class EnterpriseSensitivityCoordinateV1(StrictModel):
    wacc_shock_bp: int
    terminal_growth_shock_bp: int
    wacc: Decimal
    terminal_growth: Decimal


class TerminalDependenceRatioV1(StrictModel):
    status: Literal["computed"] = "computed"
    ratio: Decimal = Field(ge=0)


class TerminalDependenceUnavailableV1(StrictModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal[
        "nonpositive_enterprise_value", "negative_discounted_terminal_value"
    ]


class EnterpriseSensitivityValueV1(StrictModel):
    status: Literal["computed"] = "computed"
    coordinate: EnterpriseSensitivityCoordinateV1
    enterprise_value: Decimal
    discounted_terminal_value: Decimal
    terminal_dependence: Annotated[
        TerminalDependenceRatioV1 | TerminalDependenceUnavailableV1,
        Field(discriminator="status"),
    ]


class EnterpriseSensitivityRefusalV1(StrictModel):
    status: Literal["refused"] = "refused"
    coordinate: EnterpriseSensitivityCoordinateV1
    reason: str = Field(min_length=1)


EnterpriseSensitivityCellV1 = Annotated[
    EnterpriseSensitivityValueV1 | EnterpriseSensitivityRefusalV1,
    Field(discriminator="status"),
]


class EnterpriseSensitivityGridV1(StrictModel):
    policy: Literal["conditional-ev-wacc-growth-grid-v1"] = _GRID_POLICY
    numerical_policy: str
    scenario_id: str
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    model_version: str
    valuation_timestamp: datetime
    currency: str = Field(min_length=3, max_length=3)
    rate_unit: Literal["fraction"] = "fraction"
    shock_unit: Literal["basis_points"] = "basis_points"
    terminal_dependence_policy: Literal["signed-terminal-pv-over-positive-ev-v1"] = (
        "signed-terminal-pv-over-positive-ev-v1"
    )
    status: Literal["computed", "abstained"]
    issue_codes: tuple[str, ...]
    period_ordinals: tuple[int, ...] = ()
    forecast_timeline: ForecastTimelineV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cells: tuple[EnterpriseSensitivityCellV1, ...] = ()

    @model_validator(mode="after")
    def grid_matches_policy(self) -> "EnterpriseSensitivityGridV1":
        if self.status == "abstained":
            if (
                self.cells
                or self.period_ordinals
                or self.forecast_timeline is not None
                or not self.issue_codes
            ):
                raise ValueError(
                    "an abstained sensitivity grid requires reasons and no projection"
                )
            return self
        actual = tuple(
            (cell.coordinate.wacc_shock_bp, cell.coordinate.terminal_growth_shock_bp)
            for cell in self.cells
        )
        if actual != _GRID_COORDINATES:
            raise ValueError(
                "sensitivity cells must cover the ordered policy coordinates"
            )
        if not self.period_ordinals or self.period_ordinals != tuple(
            range(1, len(self.period_ordinals) + 1)
        ):
            raise ValueError("sensitivity periods must follow the model horizon")
        if (
            self.forecast_timeline is not None
            and tuple(period.ordinal for period in self.forecast_timeline.periods)
            != self.period_ordinals
        ):
            raise ValueError("sensitivity timeline must match the forecast periods")
        return self


@using_valuation_context
def terminal_dependence(
    enterprise_value: Decimal, discounted_terminal_value: Decimal
) -> TerminalDependenceRatioV1 | TerminalDependenceUnavailableV1:
    if enterprise_value <= 0:
        return TerminalDependenceUnavailableV1(reason="nonpositive_enterprise_value")
    if discounted_terminal_value < 0:
        return TerminalDependenceUnavailableV1(
            reason="negative_discounted_terminal_value"
        )
    return TerminalDependenceRatioV1(ratio=discounted_terminal_value / enterprise_value)


def _evaluate_cell(
    forecast: ForecastAssumptionsV1,
    operating_nodes: tuple[CalculationNodeV1, ...],
    coordinate: EnterpriseSensitivityCoordinateV1,
    cost_equity: Decimal,
) -> EnterpriseSensitivityCellV1:
    growth = coordinate.terminal_growth
    if not Decimal(-1) < growth < Decimal(1):
        return EnterpriseSensitivityRefusalV1(
            coordinate=coordinate, reason="TERMINAL_GROWTH_OUT_OF_BOUNDS"
        )
    if growth >= cost_equity:
        return EnterpriseSensitivityRefusalV1(
            coordinate=coordinate, reason="TERMINAL_GROWTH_NOT_BELOW_DISCOUNT_RATE"
        )
    try:
        nodes = discount_enterprise_nodes(
            forecast,
            operating_nodes,
            wacc_value=coordinate.wacc,
            terminal_growth=growth,
        )
    except OperatingProjectionError as error:
        return EnterpriseSensitivityRefusalV1(coordinate=coordinate, reason=error.code)
    except DecimalException:
        return EnterpriseSensitivityRefusalV1(
            coordinate=coordinate, reason="ENTERPRISE_SCENARIO_NUMERICAL_INPUT_INVALID"
        )
    values = {node.node_id: node.value for node in nodes[-3:]}
    enterprise_value = values["enterprise_value"]
    discounted_terminal = values["discounted_terminal_value"]
    assert enterprise_value is not None and discounted_terminal is not None
    return EnterpriseSensitivityValueV1(
        coordinate=coordinate,
        enterprise_value=enterprise_value,
        discounted_terminal_value=discounted_terminal,
        terminal_dependence=terminal_dependence(enterprise_value, discounted_terminal),
    )


@using_valuation_context
def build_enterprise_sensitivity(
    operating: OperatingForecastV2,
    *,
    scenario_id: str,
    baseline_nodes: tuple[CalculationNodeV1, ...],
    baseline_growth: Decimal | None,
    issue_codes: tuple[str, ...],
    input_digest: str,
    currency: str,
    numerical_policy: str,
    valuation_timestamp: datetime,
) -> EnterpriseSensitivityGridV1:
    """Reprice one eligible scenario without rebuilding its cash flows."""
    cells: tuple[EnterpriseSensitivityCellV1, ...] = ()
    period_ordinals: tuple[int, ...] = ()
    timeline = None
    forecast = operating.forecast
    if baseline_nodes and forecast is not None and baseline_growth is not None:
        baseline_rates = {node.node_id: node.value for node in baseline_nodes[:3]}
        baseline_wacc = baseline_rates["wacc"]
        cost_equity = baseline_rates["cost_of_equity"]
        assert baseline_wacc is not None and cost_equity is not None
        cells = tuple(
            _evaluate_cell(
                forecast,
                operating.nodes,
                EnterpriseSensitivityCoordinateV1(
                    wacc_shock_bp=wacc_shock,
                    terminal_growth_shock_bp=growth_shock,
                    wacc=baseline_wacc + Decimal(wacc_shock).scaleb(-4),
                    terminal_growth=baseline_growth + Decimal(growth_shock).scaleb(-4),
                ),
                cost_equity,
            )
            for wacc_shock, growth_shock in _GRID_COORDINATES
        )
        period_ordinals = tuple(range(1, len(forecast.revenue_growth) + 1))
        timeline = forecast.timeline
    return EnterpriseSensitivityGridV1(
        scenario_id=scenario_id,
        input_digest=input_digest,
        model_version=operating.model_version,
        currency=currency,
        numerical_policy=numerical_policy,
        valuation_timestamp=valuation_timestamp,
        status="computed" if cells else "abstained",
        issue_codes=issue_codes,
        period_ordinals=period_ordinals,
        forecast_timeline=timeline,
        cells=cells,
    )
