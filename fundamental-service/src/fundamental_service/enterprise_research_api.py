"""Authenticated Service contracts for conditional enterprise research."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator, model_validator

from .contracts import StrictModel
from .enterprise_research import (
    EnterpriseDiscountScenarioV1,
    EnterpriseResearchReportV1,
)
from .serialization import sha256_digest
from .working_capital import (
    CompositeWorkingCapitalInputV1,
    canonical_working_capital_inputs,
)


class EnterpriseResearchServiceRequestV1(StrictModel):
    """Select Service-owned operating facts and conditional discount scenarios."""

    contract_version: Literal["fundamental.v1"]
    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")
    snapshot_id: str = Field(min_length=1)
    data_release_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    mapping_version: str = Field(min_length=1)
    history_window_years: Literal[3, 4, 5] | None = None
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = ()
    scenarios: tuple[EnterpriseDiscountScenarioV1, ...] = Field(
        min_length=1, max_length=100
    )

    @field_validator("working_capital_inputs")
    @classmethod
    def working_capital_is_canonical(
        cls, values: tuple[CompositeWorkingCapitalInputV1, ...]
    ) -> tuple[CompositeWorkingCapitalInputV1, ...]:
        return canonical_working_capital_inputs(values)

    @field_validator("scenarios")
    @classmethod
    def scenarios_are_unique_and_canonical(
        cls, values: tuple[EnterpriseDiscountScenarioV1, ...]
    ) -> tuple[EnterpriseDiscountScenarioV1, ...]:
        if len({scenario.scenario_id for scenario in values}) != len(values):
            raise ValueError("scenario identities must be unique")
        return tuple(sorted(values, key=lambda scenario: scenario.scenario_id))

    @property
    def input_digest(self) -> str:
        return sha256_digest(self)


class EnterpriseResearchServiceResultV1(StrictModel):
    """Conditional EV report bound to its serialized output digest."""

    contract_version: Literal["fundamental.v1"]
    report: EnterpriseResearchReportV1
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def output_digest_matches_report(self) -> EnterpriseResearchServiceResultV1:
        if self.output_digest != self.report.output_digest:
            raise ValueError("output digest must match the conditional EV report")
        return self
