"""Generated operating-peers.v1 consumer; no financial calculations.

Regenerate with scripts/generate-peer-wire-contract.py in the Service environment.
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

from src.shared.artifacts.fiscal_statement_contracts import (
    fiscal_digest as sha256_digest,
)
from src.shared.artifacts.health_metric_contracts import (
    HealthAvailableInputV1,
    HealthBindingV1,
    HealthCanonicalEvidenceV1,
    HealthInputV1,
    HealthMappedEvidenceV1,
    HealthMetricsV1,
    HealthReadRequestV1,
)


class PeerTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

PeerMetricId = Literal["revenue", "operating_income", "operating_margin"]


class PeerCitationV1(PeerTransportModel):
    issuer_id: str
    accession_number: str
    primary_sha256: Digest
    source_url: str
    available_at: AwareDatetime
    locator: str
    research_summary: str = Field(min_length=1)


class PeerSelectionV1(PeerTransportModel):
    kind: Literal["included", "excluded"]
    issuer_id: str
    ticker: str
    company_name: str
    reason: str = Field(min_length=1)
    citations: tuple[PeerCitationV1, ...] = Field(min_length=1)


class PeerPeriodV1(PeerTransportModel):
    kind: Literal["duration"] = "duration"
    frequency: Literal["annual"] = "annual"
    start: date
    end: date

    @model_validator(mode="after")
    def ordered(self) -> PeerPeriodV1:
        if self.end < self.start:
            raise ValueError("peer period is reversed")
        return self


class PeerOriginalSourceV1(PeerCitationV1):
    period: PeerPeriodV1


class PeerCohortV1(PeerTransportModel):
    cohort_id: str
    version: str
    target_issuer_id: str
    cutoff_at: AwareDatetime
    authored_at: AwareDatetime
    judgment_kind: Literal["retrospective_research_judgment"] = (
        "retrospective_research_judgment"
    )
    members: tuple[PeerSelectionV1, ...] = Field(min_length=2)
    periods: tuple[PeerPeriodV1, ...] = Field(min_length=1)
    accounting_definition: Literal[
        "reported-consolidated-us-gaap-no-adjustments-v1"
    ] = "reported-consolidated-us-gaap-no-adjustments-v1"
    limitations: tuple[str, ...] = Field(min_length=1)
    reviewed_originals: tuple[PeerOriginalSourceV1, ...] = Field(min_length=2)

    @model_validator(mode="after")
    def reviewed_members(self) -> PeerCohortV1:
        identities = [member.issuer_id for member in self.members]
        included = {
            member.issuer_id for member in self.members if member.kind == "included"
        }
        if (
            len(identities) != len(set(identities))
            or self.target_issuer_id not in included
            or len(included) < 2
            or len({(period.start, period.end) for period in self.periods})
            != len(self.periods)
            or any(
                citation.available_at > self.cutoff_at
                or citation.issuer_id != member.issuer_id
                for member in self.members
                for citation in member.citations
            )
        ):
            raise ValueError("peer cohort identities or cutoff evidence differ")
        return self


class PeerCellBaseV1(PeerTransportModel):
    issuer_id: str
    period: PeerPeriodV1
    metric_id: PeerMetricId
    health_result_id: Digest
    health_period_id: str | None
    input_ids: tuple[Digest, ...]
    definition_version: str


class PeerAvailableCellV1(PeerCellBaseV1):
    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("peer wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("peer wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

    status: Literal["available"] = "available"
    value: Decimal
    unit: str
    expression: str

    @model_validator(mode="after")
    def finite(self) -> PeerAvailableCellV1:
        if not self.value.is_finite():
            raise ValueError("peer amount must be finite")
        return self


class PeerUnavailableCellV1(PeerCellBaseV1):
    status: Literal["missing_input", "source_failure", "incomparable", "unsupported"]
    reason_codes: tuple[str, ...] = Field(min_length=1)


PeerCellV1 = Annotated[
    PeerAvailableCellV1 | PeerUnavailableCellV1, Field(discriminator="status")
]


class PeerMarketMetricV1(PeerTransportModel):
    issuer_id: str
    period: PeerPeriodV1
    metric_id: Literal["price_to_earnings", "ev_to_revenue", "ev_to_ebitda"]
    status: Literal["unavailable", "not_applicable"]
    reason_codes: tuple[str, ...] = Field(min_length=1)
    input_ids: tuple[Digest, ...]


class PeerOriginalInputV1(PeerTransportModel):
    issuer_id: str
    operand: HealthInputV1


class PeerDisclosureBridgeV1(PeerTransportModel):
    issuer_id: str
    period: PeerPeriodV1
    role: Literal["revenue", "operating_income", "net_income"]
    original_input_id: Digest | None
    selected_input_id: Digest | None
    status: Literal[
        "same_disclosure", "equivalent_comparative", "incomparable", "missing_input"
    ]
    reason_codes: tuple[str, ...]
    policy_version: Literal["admitted-original-to-selected-disclosure-v1"] = (
        "admitted-original-to-selected-disclosure-v1"
    )


class PeerInputBundleV1(PeerTransportModel):
    protocol: Literal["fundamental.operating-peer-inputs.v1"] = (
        "fundamental.operating-peer-inputs.v1"
    )
    cohort: PeerCohortV1
    binding: HealthBindingV1
    companies: tuple[HealthMetricsV1, ...] = Field(min_length=2)
    original_inputs: tuple[PeerOriginalInputV1, ...]
    executable_digest: Digest
    policy_version: Literal["reported-operating-peers-v1"] = (
        "reported-operating-peers-v1"
    )

    @model_validator(mode="after")
    def exact_companies(self) -> PeerInputBundleV1:
        included = {
            member.issuer_id
            for member in self.cohort.members
            if member.kind == "included"
        }
        identities = [company.binding.scope.issuer_id for company in self.companies]
        target = next(
            (company for company in self.companies if company.binding == self.binding),
            None,
        )
        if (
            len(identities) != len(set(identities))
            or set(identities) != included
            or target is None
            or self.binding.scope.issuer_id != self.cohort.target_issuer_id
            or any(
                company.binding.cutoff_at != self.cohort.cutoff_at
                or company.binding.frequency != "annual"
                or company.binding.source_kind != "annual_statement"
                for company in self.companies
            )
        ):
            raise ValueError("peer companies differ from the fixed cohort and binding")
        sources = {
            (citation.issuer_id, citation.accession_number, citation.primary_sha256)
            for citation in self.cohort.reviewed_originals
            if citation.available_at <= self.cohort.cutoff_at
        }
        for company in self.companies:
            for operand in company.inputs:
                if not isinstance(
                    operand, HealthAvailableInputV1
                ) or operand.role not in {"revenue", "operating_income", "net_income"}:
                    continue
                evidence = operand.evidence
                if isinstance(evidence, HealthCanonicalEvidenceV1):
                    identity = (
                        company.binding.scope.issuer_id,
                        evidence.fact.accession_number,
                        evidence.fact.source.content_hash,
                    )
                elif isinstance(evidence, HealthMappedEvidenceV1):
                    identity = (
                        company.binding.scope.issuer_id,
                        evidence.accession_number,
                        evidence.source_content_hash,
                    )
                else:
                    raise ValueError(
                        "annual peer input requires reviewed original evidence"
                    )
                if identity not in sources:
                    raise ValueError(
                        "peer operand is outside the reviewed original sources"
                    )
        companies = {
            company.binding.scope.issuer_id: company for company in self.companies
        }
        keys = [
            (item.issuer_id, item.operand.period_id, item.operand.role)
            for item in self.original_inputs
        ]
        if len(keys) != len(set(keys)):
            raise ValueError("peer original witness identities must be unique")
        for item in self.original_inputs:
            owner = companies.get(item.issuer_id)
            operand = item.operand
            if (
                owner is None
                or operand.role not in {"revenue", "operating_income", "net_income"}
                or operand.period_id
                not in {period.period_id for period in owner.periods}
            ):
                raise ValueError(
                    "peer original witness belongs to another issuer or period"
                )
            if not isinstance(operand, HealthAvailableInputV1):
                continue
            evidence = operand.evidence
            if isinstance(evidence, HealthCanonicalEvidenceV1):
                identity = (
                    item.issuer_id,
                    evidence.fact.accession_number,
                    evidence.fact.source.content_hash,
                )
            elif isinstance(evidence, HealthMappedEvidenceV1):
                identity = (
                    item.issuer_id,
                    evidence.accession_number,
                    evidence.source_content_hash,
                )
            else:
                raise ValueError(
                    "peer original witness requires annual original evidence"
                )
            if not any(
                identity
                == (source.issuer_id, source.accession_number, source.primary_sha256)
                and (operand.period_start, operand.period_end)
                == (source.period.start, source.period.end)
                for source in self.cohort.reviewed_originals
            ):
                raise ValueError(
                    "peer original witness is not from its original reporting period"
                )
        return self


class PeerComparisonV1(PeerInputBundleV1):
    contract_version: Literal["fundamental.operating-peers.v1"] = (
        "fundamental.operating-peers.v1"
    )
    result_id: Digest
    input_digest: Digest
    cells: tuple[PeerCellV1, ...]
    market_metrics: tuple[PeerMarketMetricV1, ...]
    disclosure_bridges: tuple[PeerDisclosureBridgeV1, ...]
    valuation_eligibility: Literal["not_evaluated"] = "not_evaluated"

    @model_validator(mode="after")
    def result_integrity(self) -> PeerComparisonV1:
        if self.result_id != sha256_digest(self.model_dump(exclude={"result_id"})):
            raise ValueError("PEER_RESULT_DIGEST_MISMATCH")
        if self.input_digest != sha256_digest(
            self.model_dump(include=set(PeerInputBundleV1.model_fields))
        ):
            raise ValueError("PEER_INPUT_DIGEST_MISMATCH")
        expected = {
            (company.binding.scope.issuer_id, period.start, period.end, metric)
            for company in self.companies
            for period in self.cohort.periods
            for metric in ("revenue", "operating_income", "operating_margin")
        }
        actual = {
            (cell.issuer_id, cell.period.start, cell.period.end, cell.metric_id)
            for cell in self.cells
        }
        if len(self.cells) != len(expected) or actual != expected:
            raise ValueError(
                "peer cells differ from the fixed issuer/period/metric set"
            )
        return self


class PeerPrepareRequestV1(PeerTransportModel):
    contract_version: Literal["fundamental.operating-peers.v1"] = (
        "fundamental.operating-peers.v1"
    )
    cohort_id: str
    publications: tuple[HealthReadRequestV1, ...] = Field(min_length=2, max_length=4)


class PeerReadRequestV1(PeerTransportModel):
    contract_version: Literal["fundamental.operating-peers.v1"] = (
        "fundamental.operating-peers.v1"
    )
    result_id: Digest
    binding: HealthBindingV1
    cohort_id: str
