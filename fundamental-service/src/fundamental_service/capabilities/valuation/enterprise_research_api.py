"""Authenticated Service contracts for conditional enterprise research."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator, model_validator

from ...conditional_share_scenario import ConditionalShareScenarioInputV1
from ...contracts import StrictModel
from ...serialization import sha256_digest
from ...working_capital import (
    CompositeWorkingCapitalInputV1,
    canonical_working_capital_inputs,
)
from .enterprise_research import (
    EnterpriseDiscountScenarioV1,
    EnterpriseResearchReportV1,
)


class EnterpriseResearchServiceRequestV1(StrictModel):
    """Select Service-owned operating facts and conditional discount scenarios."""

    contract_version: Literal["fundamental.v1"]
    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")
    snapshot_id: str = Field(min_length=1)
    data_release_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    issuer_operating_release_artifact_id: str | None = Field(default=None, min_length=1)
    issuer_operating_source_snapshot_id: str | None = Field(default=None, min_length=1)
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    mapping_version: str = Field(min_length=1)
    history_window_years: Literal[3, 4, 5] | None = None
    capital_scenario: ConditionalShareScenarioInputV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = ()
    scenarios: tuple[EnterpriseDiscountScenarioV1, ...] = Field(
        min_length=1, max_length=100
    )
    sensitivity_scenario_id: str | None = Field(
        default=None, exclude_if=lambda value: value is None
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

    @model_validator(mode="after")
    def issuer_release_pins_are_complete(
        self,
    ) -> EnterpriseResearchServiceRequestV1:
        has_artifact = self.issuer_operating_release_artifact_id is not None
        has_source = self.issuer_operating_source_snapshot_id is not None
        if has_artifact != has_source:
            raise ValueError(
                "issuer release requires artifact and source snapshot pins"
            )
        if (
            self.sensitivity_scenario_id is not None
            and self.sensitivity_scenario_id
            not in {scenario.scenario_id for scenario in self.scenarios}
        ):
            raise ValueError("sensitivity requires a named request scenario")
        if has_artifact and self.data_release_manifest_digest is None:
            raise ValueError("issuer release requires its manifest digest")
        return self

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
        if (
            self.report.identity_binding_snapshot_id is None
            or self.report.identity_binding_snapshot_manifest_digest is None
        ):
            raise ValueError("Service reports require a pinned identity snapshot")
        return self
