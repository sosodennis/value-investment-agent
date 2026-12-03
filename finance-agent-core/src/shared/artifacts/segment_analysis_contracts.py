"""Generated Fundamental segment-analysis.v1 consumer; contains no financial formulas.

Regenerate with scripts/generate-segment-wire-contract.py in the service environment.
"""

from __future__ import annotations

from datetime import date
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

from src.shared.artifacts.annual_statement_contracts import StatementScopeV1
from src.shared.artifacts.fiscal_statement_contracts import ArtifactRefV1
from src.shared.artifacts.fiscal_statement_contracts import (
    fiscal_digest as sha256_digest,
)
from src.shared.artifacts.health_metric_contracts import ParsedXbrlFactV1


class SegmentTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

SegmentMetricId = Literal[
    "segment_operating_margin",
    "segment_revenue_share",
    "segment_revenue_yoy_growth",
    "product_service_revenue_share",
    "revenue_reconciliation",
    "operating_income_reconciliation",
]

SegmentUnavailableStatus = Literal[
    "missing_input",
    "source_failure",
    "incomparable",
    "unsupported",
    "invalid_denominator",
    "incomplete",
]


class SegmentBindingV1(SegmentTransportModel):
    source_kind: Literal["annual_statement"] = "annual_statement"
    manifest_digest: Digest
    source_result_digest: Digest
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    frequency: Literal["annual"] = "annual"


class SegmentPeriodV1(SegmentTransportModel):
    period_id: str = Field(min_length=1)
    start: date
    end: date
    fiscal_year: int
    fiscal_label: str = Field(min_length=1)

    @model_validator(mode="after")
    def ordered(self) -> SegmentPeriodV1:
        if self.end < self.start:
            raise ValueError("segment period is reversed")
        return self


class SegmentSourceV1(SegmentTransportModel):
    source_id: Digest
    issuer_id: str
    accession_number: str
    primary_sha256: Digest
    parser_input_sha256: Digest
    source_url: str
    filed_at: AwareDatetime
    available_at: AwareDatetime
    captured_at: AwareDatetime
    parser_version: str
    taxonomy_version: str
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    original_ref: ArtifactRefV1
    disclosure_role: Literal["selected_disclosure", "separate_original"]

    @model_validator(mode="after")
    def exact_source_identity(self) -> SegmentSourceV1:
        if self.source_id != self.primary_sha256:
            raise ValueError("segment source identity differs from retained bytes")
        return self


class SegmentDefinitionBaseV1(SegmentTransportModel):
    definition_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    version: str = Field(min_length=1)
    source_id: Digest
    citation_ids: tuple[str, ...]


class SegmentDimensionDefinitionV1(SegmentDefinitionBaseV1):
    kind: Literal[
        "geographic_reportable_segment",
        "business_reportable_segment",
        "product_service",
        "reconciling_item",
    ]
    dimensions: tuple[tuple[str, str], ...] = Field(min_length=1)


class SegmentConsolidatedDefinitionV1(SegmentDefinitionBaseV1):
    kind: Literal["consolidated"] = "consolidated"


SegmentDefinitionV1 = Annotated[
    SegmentDimensionDefinitionV1 | SegmentConsolidatedDefinitionV1,
    Field(discriminator="kind"),
]


class SegmentCitationV1(SegmentTransportModel):
    citation_id: str = Field(min_length=1)
    source_id: Digest
    locator: str = Field(min_length=1)
    locator_id: str = Field(min_length=1)
    source_text_sha256: Digest
    summary: str = Field(min_length=1)


class SegmentIndustryV1(SegmentTransportModel):
    scheme: Literal["sec-sic-v1"] = "sec-sic-v1"
    code: str = Field(pattern=r"^[0-9]{4}$")
    source_value: str
    source_url: str
    source_sha256: Digest
    locator: str
    available_at: AwareDatetime
    captured_at: AwareDatetime


class SegmentAdjustmentV1(SegmentTransportModel):
    definition_id: str
    metric: Literal["research_and_development", "corporate_expense"]


class SegmentSetV1(SegmentTransportModel):
    set_id: str
    source_id: Digest
    completeness: Literal["reviewed_complete_set"] = "reviewed_complete_set"
    definition_ids: tuple[str, ...] = Field(min_length=1)
    citation_ids: tuple[str, ...] = Field(min_length=1)
    operating_adjustments: tuple[SegmentAdjustmentV1, ...]


class SegmentFactBaseV1(SegmentTransportModel):
    kind: Literal["reported_fact"] = "reported_fact"
    witness_id: str = Field(min_length=1)
    definition_id: str = Field(min_length=1)
    period_id: str = Field(min_length=1)
    metric: Literal[
        "revenue", "operating_income", "research_and_development", "corporate_expense"
    ]
    source_id: Digest
    locator_id: str
    locator: str
    disclosure_basis: Literal["original_period", "company_comparative"]


class SegmentReportedFactV1(SegmentFactBaseV1):
    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("segment wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("segment wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

    status: Literal["available"] = "available"
    value: Decimal
    unit: str
    fact: ParsedXbrlFactV1

    @model_validator(mode="after")
    def exact_fact(self) -> SegmentReportedFactV1:
        if (
            not self.value.is_finite()
            or not self.fact.is_numeric
            or self.value != Decimal(self.fact.value)
            or self.unit != self.fact.unit
        ):
            raise ValueError("segment amount differs from its parsed disclosure")
        return self


class SegmentUnavailableFactV1(SegmentFactBaseV1):
    status: Literal["source_failure", "unsupported"]
    reason_code: str = Field(min_length=1)


SegmentFactV1 = Annotated[
    SegmentReportedFactV1 | SegmentUnavailableFactV1, Field(discriminator="status")
]


class SegmentMetricBaseV1(SegmentTransportModel):
    kind: Literal["service_calculation"] = "service_calculation"
    metric_id: SegmentMetricId
    definition_id: str
    period_id: str
    input_ids: tuple[str, ...]
    formula: str
    policy_version: Literal["segment-analysis-v1"] = "segment-analysis-v1"


class SegmentAvailableMetricV1(SegmentMetricBaseV1):
    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("segment wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("segment wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

    status: Literal["available"] = "available"
    value: Decimal
    unit: str
    representation: Literal["decimal_ratio", "currency_amount"]
    interpretation: str = "descriptive_measure_only"

    @model_validator(mode="after")
    def finite(self) -> SegmentAvailableMetricV1:
        if not self.value.is_finite():
            raise ValueError("segment calculation must be finite")
        return self


class SegmentUnavailableMetricV1(SegmentMetricBaseV1):
    status: SegmentUnavailableStatus
    reason_codes: tuple[str, ...] = Field(min_length=1)


SegmentMetricV1 = Annotated[
    SegmentAvailableMetricV1 | SegmentUnavailableMetricV1, Field(discriminator="status")
]


class SegmentComparisonV1(SegmentTransportModel):
    comparison_id: str
    earlier_period_id: str
    later_period_id: str
    earlier_definition_version: str
    later_definition_version: str
    status: Literal["comparable", "incomparable"]
    reason_code: str
    explanation: str
    citation_ids: tuple[str, ...]


class SegmentClaimV1(SegmentTransportModel):
    claim_id: str
    kind: Literal["reported_explanation", "risk_disclosure", "research_judgment"]
    title: str
    text: str
    period_ids: tuple[str, ...] = Field(min_length=1)
    evidence_ids: tuple[str, ...] = Field(min_length=1)
    evidence_cutoff_at: AwareDatetime
    authored_at: AwareDatetime
    author: str = Field(min_length=1)
    limitation: str = Field(min_length=1)


class SegmentMissingKpiV1(SegmentTransportModel):
    metric_id: Literal["net_revenue_retention", "arr", "unit_economics"]
    status: Literal["missing", "unsupported", "source_failure"]
    reason_code: str
    source_ids: tuple[Digest, ...] = Field(min_length=1)
    period_ids: tuple[str, ...] = Field(min_length=1)
    reviewed_terms: tuple[str, ...]
    explanation: str


class SegmentPolicyV1(SegmentTransportModel):
    policy_id: Literal["segment-analysis-v1"] = "segment-analysis-v1"
    mapping_digest: Digest
    executable_digest: Digest
    numerical_policy: Literal["decimal-50-end-of-year-v1"] = "decimal-50-end-of-year-v1"


class SegmentInputBundleV1(SegmentTransportModel):
    protocol: Literal["fundamental.segment-inputs.v1"] = "fundamental.segment-inputs.v1"
    binding: SegmentBindingV1
    policy: SegmentPolicyV1
    periods: tuple[SegmentPeriodV1, ...]
    sources: tuple[SegmentSourceV1, ...]
    definitions: tuple[SegmentDefinitionV1, ...]
    segment_sets: tuple[SegmentSetV1, ...]
    facts: tuple[SegmentFactV1, ...]
    citations: tuple[SegmentCitationV1, ...]
    industry: SegmentIndustryV1
    disclosure_changes: tuple[SegmentComparisonV1, ...]
    claims: tuple[SegmentClaimV1, ...]
    missing_kpis: tuple[SegmentMissingKpiV1, ...]

    @model_validator(mode="after")
    def exact_bindings(self) -> SegmentInputBundleV1:
        periods = {item.period_id: item for item in self.periods}
        sources = {item.source_id: item for item in self.sources}
        definitions = {item.definition_id: item for item in self.definitions}
        witnesses = {item.witness_id: item for item in self.facts}
        citations = {item.citation_id for item in self.citations}
        if (
            len(periods) != len(self.periods)
            or len(sources) != len(self.sources)
            or len(definitions) != len(self.definitions)
            or len(witnesses) != len(self.facts)
            or len(citations) != len(self.citations)
            or len(
                {
                    (item.definition_id, item.period_id, item.metric)
                    for item in self.facts
                }
            )
            != len(self.facts)
        ):
            raise ValueError("segment evidence identities must be unique")
        for source in self.sources:
            if (
                source.issuer_id != self.binding.scope.issuer_id
                or source.available_at > self.binding.cutoff_at
                or not source.filed_at <= source.available_at <= source.captured_at
            ):
                raise ValueError("segment source differs from issuer or cutoff")
        for definition in self.definitions:
            if definition.source_id not in sources or not set(
                definition.citation_ids
            ).issubset(citations):
                raise ValueError("segment definition evidence is unresolved")
        for group in self.segment_sets:
            if (
                group.source_id not in sources
                or len(set(group.definition_ids)) != len(group.definition_ids)
                or not set(group.citation_ids).issubset(citations)
                or any(
                    identity not in definitions
                    or definitions[identity].source_id != group.source_id
                    or definitions[identity].kind
                    not in {
                        "geographic_reportable_segment",
                        "business_reportable_segment",
                    }
                    for identity in group.definition_ids
                )
                or any(
                    adjustment.definition_id not in definitions
                    or definitions[adjustment.definition_id].source_id
                    != group.source_id
                    or definitions[adjustment.definition_id].kind != "reconciling_item"
                    for adjustment in group.operating_adjustments
                )
            ):
                raise ValueError("reviewed complete segment membership is unresolved")
        for citation in self.citations:
            if citation.source_id not in sources:
                raise ValueError("segment citation source is unresolved")
        selected_sources = [
            source.source_id
            for source in self.sources
            if source.disclosure_role == "selected_disclosure"
        ]
        if len(selected_sources) != 1:
            raise ValueError("one selected segment disclosure is required")
        for source_id in selected_sources:
            if (
                len(
                    [
                        definition
                        for definition in self.definitions
                        if definition.source_id == source_id
                        and definition.kind == "consolidated"
                    ]
                )
                != 1
                or len(
                    [
                        group
                        for group in self.segment_sets
                        if group.source_id == source_id
                    ]
                )
                != 1
            ):
                raise ValueError(
                    "selected disclosure needs one consolidated scope and complete segment set"
                )
        for observation in self.facts:
            observation_definition = definitions.get(observation.definition_id)
            period = periods.get(observation.period_id)
            if (
                observation_definition is None
                or period is None
                or observation.source_id != observation_definition.source_id
            ):
                raise ValueError("segment observation binding is unresolved")
            if isinstance(observation, SegmentReportedFactV1):
                dimensions = (
                    observation_definition.dimensions
                    if isinstance(observation_definition, SegmentDimensionDefinitionV1)
                    else ()
                )
                if (
                    observation.fact.period_start != period.start
                    or observation.fact.period_end != period.end
                    or observation.fact.instant is not None
                    or observation.fact.dimensions != dimensions
                    or observation.fact.entity_identifier
                    != self.binding.scope.issuer_id
                    or observation.unit != self.binding.scope.unit
                ):
                    raise ValueError(
                        "segment fact period, entity, unit or dimensions differ"
                    )
        evidence_ids = set(witnesses) | citations
        for claim in self.claims:
            if (
                not set(claim.evidence_ids).issubset(evidence_ids)
                or not set(claim.period_ids).issubset(periods)
                or claim.evidence_cutoff_at != self.binding.cutoff_at
            ):
                raise ValueError("segment claim evidence or time is unresolved")
        for missing in self.missing_kpis:
            if not set(missing.source_ids).issubset(sources) or not set(
                missing.period_ids
            ).issubset(periods):
                raise ValueError("segment KPI absence review is unresolved")
        for comparison in self.disclosure_changes:
            if (
                comparison.earlier_period_id not in periods
                or comparison.later_period_id not in periods
                or not set(comparison.citation_ids).issubset(citations)
            ):
                raise ValueError("segment disclosure change evidence is unresolved")
        if (
            self.industry.available_at > self.binding.cutoff_at
            or self.industry.captured_at < self.industry.available_at
        ):
            raise ValueError("segment industry evidence differs from the cutoff")
        return self


class SegmentAnalysisV1(SegmentInputBundleV1):
    contract_version: Literal["fundamental.segment-analysis.v1"] = (
        "fundamental.segment-analysis.v1"
    )
    input_digest: Digest
    result_id: Digest
    metrics: tuple[SegmentMetricV1, ...]
    comparisons: tuple[SegmentComparisonV1, ...]
    quality: Literal["provisional"] = "provisional"
    valuation_eligibility: Literal["not_evaluated"] = "not_evaluated"
    supported_history_threshold: None = None

    @model_validator(mode="after")
    def saved_integrity(self) -> SegmentAnalysisV1:
        if self.result_id != sha256_digest(self.model_dump(exclude={"result_id"})):
            raise ValueError("SEGMENT_RESULT_DIGEST_MISMATCH")
        if self.input_digest != sha256_digest(
            {name: getattr(self, name) for name in SegmentInputBundleV1.model_fields}
        ):
            raise ValueError("SEGMENT_INPUT_DIGEST_MISMATCH")
        periods = {item.period_id for item in self.periods}
        definitions = {item.definition_id for item in self.definitions}
        witnesses = {item.witness_id for item in self.facts}
        for metric in self.metrics:
            if (
                metric.period_id not in periods
                or metric.definition_id not in definitions
                or not set(metric.input_ids).issubset(witnesses)
            ):
                raise ValueError("segment metric evidence is unresolved")
        return self


class SegmentPrepareRequestV1(SegmentTransportModel):
    contract_version: Literal["fundamental.segment-analysis.v1"] = (
        "fundamental.segment-analysis.v1"
    )
    manifest_digest: Digest
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    policy_id: Literal["segment-analysis-v1"] = "segment-analysis-v1"


class SegmentReadRequestV1(SegmentTransportModel):
    contract_version: Literal["fundamental.segment-analysis.v1"] = (
        "fundamental.segment-analysis.v1"
    )
    result_id: Digest
    binding: SegmentBindingV1


class SegmentReadPublicationV1(SegmentTransportModel):
    result_id: Digest
    binding: SegmentBindingV1


class SegmentPrepareResponseV1(SegmentTransportModel):
    result: SegmentAnalysisV1
    publication: SegmentReadPublicationV1
