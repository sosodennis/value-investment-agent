"""Generated Fundamental health-metrics.v1 consumer; contains no financial formulas.

Regenerate with scripts/generate-health-wire-contract.py in the service environment.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from src.shared.artifacts.annual_statement_contracts import (
    StatementNumericFactV1 as CanonicalFactV1,
)
from src.shared.artifacts.annual_statement_contracts import StatementScopeV1
from src.shared.artifacts.fiscal_statement_contracts import (
    ArtifactRefV1,
    FiscalDisplayGraphV1,
    FiscalValueNodeV1,
    QualityStatus,
)
from src.shared.artifacts.fiscal_statement_contracts import (
    fiscal_digest as sha256_digest,
)


class HealthTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ParsedXbrlFactV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    concept: str = Field(min_length=1)
    namespace_uri: str | None = None
    value: str
    context_id: str = Field(min_length=1)
    unit: str | None = None
    decimals: str | None = None
    entity_scheme: str | None = None
    entity_identifier: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    instant: date | None = None
    dimensions: tuple[tuple[str, str], ...] = ()
    dimension_namespace_uris: tuple[tuple[str, str | None, str | None], ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    is_numeric: bool = False
    scale: int = 0
    consolidation_scope: str = "unknown"
    security_scope: str = "unknown"

    @model_validator(mode="after")
    def dimension_namespaces_match_context(self) -> ParsedXbrlFactV1:
        if self.dimension_namespace_uris and (
            tuple(item[0] for item in self.dimension_namespace_uris)
            != tuple(sorted(axis for axis, _ in self.dimensions))
            or len({item[0] for item in self.dimension_namespace_uris})
            != len(self.dimension_namespace_uris)
        ):
            raise ValueError("dimension namespaces must cover the exact context axes")
        return self


Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

HealthFrequency = Literal["annual", "quarter", "ttm"]

MetricId = Literal[
    "revenue_yoy_growth",
    "operating_margin",
    "cfo_to_net_income",
    "cfo_minus_cash_capex",
    "roic_reported_tax_ex_leases",
    "sbc_cash_flow_addback_to_revenue",
    "period_end_common_shares_yoy",
    "diluted_weighted_average_shares_yoy",
    "net_debt_ex_leases",
    "ebit_to_gross_interest_expense",
    "current_ratio",
]

UnavailableStatus = Literal[
    "missing_input",
    "source_failure",
    "purpose_unconfirmed",
    "conflict",
    "incomparable",
    "not_applicable",
    "unsupported",
    "invalid_denominator",
    "invalid_input",
]


class HealthPeriodV1(HealthTransportModel):
    period_id: str = Field(min_length=1)
    frequency: HealthFrequency
    start: date | None
    end: date
    fiscal_label: str
    fiscal_year: int | None = None
    fiscal_slot: Literal["Q1", "Q2", "Q3", "FY", "TTM"] | None = None

    @model_validator(mode="after")
    def ordered(self) -> HealthPeriodV1:
        if self.start is not None and self.start > self.end:
            raise ValueError("health duration is reversed")
        return self


class HealthBindingV1(HealthTransportModel):
    source_kind: Literal["annual_statement", "fiscal_statement"]
    manifest_digest: Digest
    source_result_digest: Digest
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    frequency: HealthFrequency


class HealthCanonicalEvidenceV1(HealthTransportModel):
    kind: Literal["canonical_fact"] = "canonical_fact"
    fact: CanonicalFactV1
    snapshot_id: str
    snapshot_manifest_digest: Digest
    mapping_digest: Digest


class HealthFiscalEvidenceV1(HealthTransportModel):
    kind: Literal["fiscal_node"] = "fiscal_node"
    node: FiscalValueNodeV1
    source_result_digest: Digest


class HealthMappedEvidenceV1(HealthTransportModel):
    kind: Literal["health_source_mapping"] = "health_source_mapping"
    fact: ParsedXbrlFactV1
    original_ref: ArtifactRefV1
    source_url: str
    source_content_hash: Digest
    accession_number: str
    available_at: AwareDatetime
    parser_version: str
    taxonomy_version: str
    mapping_policy_digest: Digest
    candidate_facts: tuple[ParsedXbrlFactV1, ...] = ()
    selection_reason: str = (
        "latest eligible disclosure; greatest consistent reported precision"
    )
    selection_policy: Literal["reviewed-original-exact-context-pit-v1"] = (
        "reviewed-original-exact-context-pit-v1"
    )


HealthEvidenceV1 = Annotated[
    HealthCanonicalEvidenceV1 | HealthFiscalEvidenceV1 | HealthMappedEvidenceV1,
    Field(discriminator="kind"),
]


class HealthReviewedOriginalV1(HealthTransportModel):
    original_ref: ArtifactRefV1
    source_url: str
    source_content_hash: Digest
    accession_number: str
    available_at: AwareDatetime
    parser_version: str
    taxonomy_version: str


class HealthSourceReviewV1(HealthTransportModel):
    kind: Literal["health_source_review"] = "health_source_review"
    concept: str
    period_start: date | None
    period_end: date
    unit: str
    mapping_policy_digest: Digest
    originals: tuple[HealthReviewedOriginalV1, ...] = Field(min_length=1)
    conclusion: Literal["not_separately_disclosed_in_reviewed_originals"] = (
        "not_separately_disclosed_in_reviewed_originals"
    )


class HealthAvailableInputV1(HealthTransportModel):
    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("health wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("health wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

    status: Literal["available"] = "available"
    input_id: Digest
    role: str
    period_id: str
    period_start: date | None
    period_end: date
    value: Decimal
    unit: str
    quality: QualityStatus
    evidence: HealthEvidenceV1

    @model_validator(mode="after")
    def finite_decimal(self) -> HealthAvailableInputV1:
        if not self.value.is_finite():
            raise ValueError("health operands must be finite")
        evidence = self.evidence
        original_value: object
        original_end: date | None
        if isinstance(evidence, HealthFiscalEvidenceV1):
            original_value = evidence.node.value
            node_period = evidence.node.period
            original_start = (
                node_period.start if node_period.kind == "duration" else None
            )
            original_end = (
                node_period.end
                if node_period.kind == "duration"
                else node_period.instant
            )
            original_unit = (
                evidence.node.reporting_basis.unit
                if evidence.node.reporting_basis
                else None
            )
        else:
            original_value = evidence.fact.value
            original_start = evidence.fact.period_start
            original_end = evidence.fact.instant or evidence.fact.period_end
            original_unit = evidence.fact.unit
        if isinstance(original_value, bool) or self.value != Decimal(
            str(original_value)
        ):
            raise ValueError("health operand differs from its evidence")
        if (self.period_start, self.period_end, self.unit) != (
            original_start,
            original_end,
            original_unit,
        ):
            raise ValueError("health operand period or unit differs from its evidence")
        return self


class HealthUnavailableInputV1(HealthTransportModel):
    status: UnavailableStatus
    input_id: Digest
    role: str
    period_id: str
    reason_code: str = Field(min_length=1)
    evidence_refs: tuple[ArtifactRefV1, ...] = ()
    evidence: HealthEvidenceV1 | HealthSourceReviewV1 | None = None
    quality: QualityStatus = QualityStatus.ABSTAIN

    @model_validator(mode="after")
    def reviewed_absence(self) -> HealthUnavailableInputV1:
        if isinstance(self.evidence, HealthSourceReviewV1) and (
            self.status != "missing_input"
            or self.reason_code != "HEALTH_INPUT_NOT_SEPARATELY_DISCLOSED"
            or self.evidence_refs
            != tuple(original.original_ref for original in self.evidence.originals)
        ):
            raise ValueError("health absence review differs from its refusal")
        return self


HealthInputV1 = Annotated[
    HealthAvailableInputV1 | HealthUnavailableInputV1, Field(discriminator="status")
]


class HealthMetricDefinitionV1(HealthTransportModel):
    metric_id: MetricId
    formula_version: Literal["1"] = "1"
    expression: str
    roles: tuple[str, ...]
    frequencies: tuple[HealthFrequency, ...]
    representation: Literal["decimal_ratio", "currency_amount"]
    denominator_policy: str
    accounting_policy: str


class HealthPolicyV1(HealthTransportModel):
    policy_id: Literal["us-gaap-nonfinancial-health-v1"] = (
        "us-gaap-nonfinancial-health-v1"
    )
    mapping_policy_digest: Digest
    executable_digest: Digest
    decimal_precision: Literal[28] = 28
    rounding: Literal["ROUND_HALF_EVEN"] = "ROUND_HALF_EVEN"
    definitions: tuple[HealthMetricDefinitionV1, ...]
    supported_history_threshold: None = None

    @property
    def digest(self) -> str:
        return sha256_digest(self)


class HealthMetricBaseV1(HealthTransportModel):
    metric_id: MetricId
    period_id: str
    comparison_period_id: str | None
    formula_version: Literal["1"] = "1"
    expression: str
    input_ids: tuple[Digest, ...]


class HealthAvailableMetricV1(HealthMetricBaseV1):
    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("health wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("health wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

    status: Literal["available"] = "available"
    value: Decimal
    unit: str
    representation: Literal["decimal_ratio", "currency_amount"]
    quality: QualityStatus


class HealthUnavailableMetricV1(HealthMetricBaseV1):
    status: UnavailableStatus
    reason_codes: tuple[str, ...] = Field(min_length=1)
    required_inputs: tuple[str, ...]
    quality: QualityStatus


HealthMetricV1 = Annotated[
    HealthAvailableMetricV1 | HealthUnavailableMetricV1, Field(discriminator="status")
]


class HealthComparisonIssueV1(HealthTransportModel):
    earlier_period_id: str
    later_period_id: str
    roles: tuple[str, ...]
    reason_codes: tuple[str, ...]


class HealthInputBundleV1(HealthTransportModel):
    protocol: Literal["fundamental.health-inputs.v1"] = "fundamental.health-inputs.v1"
    binding: HealthBindingV1
    periods: tuple[HealthPeriodV1, ...]
    inputs: tuple[HealthInputV1, ...]
    source_refs: tuple[ArtifactRefV1, ...]
    applicability: Literal["nonfinancial", "financial"] = "nonfinancial"
    policy: HealthPolicyV1
    comparison_issues: tuple[HealthComparisonIssueV1, ...] = ()
    fiscal_evidence: FiscalDisplayGraphV1 | None = None

    @model_validator(mode="after")
    def exact_inputs(self) -> HealthInputBundleV1:
        periods = {period.period_id for period in self.periods}
        keys = [(item.period_id, item.role) for item in self.inputs]
        if len(periods) != len(self.periods) or len(keys) != len(set(keys)):
            raise ValueError("health input identities must be unique")
        if any(item.period_id not in periods for item in self.inputs):
            raise ValueError("health operand belongs to an unknown period")
        for item in self.inputs:
            if not isinstance(item, HealthAvailableInputV1):
                continue
            period = next(
                period for period in self.periods if period.period_id == item.period_id
            )
            if period.start is None:
                raise ValueError("available health operand has an unresolved duration")
            expected_end = (
                period.start - timedelta(days=1)
                if item.role.startswith("opening_")
                else period.end
            )
            if (
                item.period_end != expected_end
                or item.period_start is not None
                and item.period_start != period.start
            ):
                raise ValueError(
                    "health operand does not match the actual metric period"
                )
            expected_unit = (
                "xbrli:shares"
                if item.role in {"common_shares", "diluted_weighted_average_shares"}
                else "xbrli:pure"
                if item.role == "reported_effective_tax_rate"
                else self.binding.scope.unit
            )
            if item.unit != expected_unit:
                raise ValueError("health operand currency or share unit differs")
        return self


class HealthMetricsV1(HealthTransportModel):
    contract_version: Literal["fundamental.health-metrics.v1"] = (
        "fundamental.health-metrics.v1"
    )
    result_id: Digest
    input_digest: Digest
    binding: HealthBindingV1
    periods: tuple[HealthPeriodV1, ...]
    policy: HealthPolicyV1
    inputs: tuple[HealthInputV1, ...]
    source_refs: tuple[ArtifactRefV1, ...]
    fiscal_evidence: FiscalDisplayGraphV1 | None = None
    metrics: tuple[HealthMetricV1, ...]
    valuation_eligibility: Literal["not_evaluated"] = "not_evaluated"

    @model_validator(mode="after")
    def valid_result(self) -> HealthMetricsV1:
        if self.result_id != sha256_digest(self.model_dump(exclude={"result_id"})):
            raise ValueError("HEALTH_RESULT_DIGEST_MISMATCH")
        ids = {item.input_id for item in self.inputs}
        if len(ids) != len(self.inputs) or any(
            identity not in ids
            for metric in self.metrics
            for identity in metric.input_ids
        ):
            raise ValueError("health metric has unresolved operands")
        periods = {period.period_id: period for period in self.periods}
        for item in self.inputs:
            if not isinstance(item.evidence, HealthSourceReviewV1):
                continue
            review = item.evidence
            period = periods.get(item.period_id)
            if period is None or period.start is None:
                raise ValueError("health absence review period is unresolved")
            expected_end = (
                period.start - timedelta(days=1)
                if item.role.startswith("opening_")
                else period.end
            )
            if (
                review.period_end != expected_end
                or review.period_start not in {None, period.start}
                or review.unit != self.binding.scope.unit
                or review.mapping_policy_digest != self.policy.mapping_policy_digest
                or any(
                    original.original_ref not in self.source_refs
                    or original.available_at > self.binding.cutoff_at
                    for original in review.originals
                )
            ):
                raise ValueError("health absence review differs from its publication")
        return self


class HealthPrepareRequestV1(HealthTransportModel):
    contract_version: Literal["fundamental.health-metrics.v1"] = (
        "fundamental.health-metrics.v1"
    )
    manifest_digest: Digest
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    frequency: HealthFrequency
    policy_id: Literal["us-gaap-nonfinancial-health-v1"] = (
        "us-gaap-nonfinancial-health-v1"
    )


class HealthReadRequestV1(HealthTransportModel):
    contract_version: Literal["fundamental.health-metrics.v1"] = (
        "fundamental.health-metrics.v1"
    )
    result_id: Digest
    binding: HealthBindingV1
