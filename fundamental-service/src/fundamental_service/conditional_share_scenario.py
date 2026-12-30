"""Assumption-based per-share scenarios on a retained conditional EV."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .contracts import PeriodType, SourceSnapshotV1, StrictModel
from .numerical_policy import using_valuation_context
from .quarterly_capital_fact_set import QuarterlyCapitalFactSetV1
from .serialization import sha256_digest


ShareCount = Annotated[
    Decimal, Field(ge=0, allow_inf_nan=False, max_digits=20, decimal_places=0)
]


class ConditionalShareScenarioInputV1(StrictModel):
    enterprise_scenario_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")
    capital_fact_set_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    measurement_date: date
    net_equity_adjustment: Decimal = Field(allow_inf_nan=False, max_digits=24)
    incremental_share_counts: tuple[ShareCount, ...] = Field(
        min_length=2, max_length=10
    )
    rationale: str = Field(min_length=40, max_length=2000)

    @model_validator(mode="after")
    def each_increment_differs(self) -> "ConditionalShareScenarioInputV1":
        if any(
            left >= right
            for left, right in zip(
                self.incremental_share_counts, self.incremental_share_counts[1:]
            )
        ):
            raise ValueError(
                "share sensitivity requires distinct increasing increments"
            )
        return self


class ConditionalShareSensitivityV1(StrictModel):
    incremental_shares: ShareCount
    scenario_shares: Decimal
    per_share: Decimal


class ConditionalShareScenarioV1(StrictModel):
    protocol: Literal["conditional-share-scenario-v1"] = "conditional-share-scenario-v1"
    status: Literal["refused_complete_valuation"] = "refused_complete_valuation"
    assumption_source: Literal["explicit_caller_input"] = "explicit_caller_input"
    assumptions: ConditionalShareScenarioInputV1
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    accession_number: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_uri: str
    common_share_candidate_id: str
    common_share_candidate_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    common_shares: Decimal
    enterprise_value: Decimal
    scenario_equity_value: Decimal
    basic_per_share: Decimal | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    sensitivity: tuple[ConditionalShareSensitivityV1, ...]
    unresolved_roles: tuple[str, ...]


class ConditionalShareScenarioAbstentionV1(StrictModel):
    assumptions: ConditionalShareScenarioInputV1
    issue_code: Literal["CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE"] = (
        "CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE"
    )


class ConditionalShareScenarioError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@using_valuation_context
def calculate_conditional_share_scenario(
    assumptions: ConditionalShareScenarioInputV1,
    *,
    operating_input_digest: str,
    enterprise_value: Decimal,
    capital: QuarterlyCapitalFactSetV1,
    snapshot: SourceSnapshotV1,
) -> ConditionalShareScenarioV1:
    identity = snapshot.identity
    if (
        capital.issuer_id,
        capital.security_id,
        capital.currency,
        capital.valuation_timestamp,
    ) != (
        identity.issuer_id,
        identity.security_id,
        identity.currency,
        snapshot.valuation_timestamp,
    ) or assumptions.measurement_date > snapshot.valuation_timestamp.date():
        raise ConditionalShareScenarioError(
            "CAPITAL_SCENARIO_SCOPE_MISMATCH",
            "capital evidence must match the operating issuer, security, currency and cutoff",
        )
    role = "common_shares_outstanding"
    common_facts = tuple(
        fact for fact in capital.facts if fact.normalized_field == role
    )
    if role not in capital.eligible_roles or len(common_facts) != 1:
        raise ConditionalShareScenarioError(
            "CAPITAL_SCENARIO_COMMON_SHARES_UNAVAILABLE",
            "capital scenario requires exactly one eligible common-share observation",
        )
    fact = common_facts[0]
    if (
        fact.issuer_id != identity.issuer_id
        or fact.security_id != identity.security_id
        or fact.period_type is not PeriodType.INSTANT
        or fact.instant != assumptions.measurement_date
        or fact.unit not in {"xbrli:shares", "shares"}
        or fact.accession_number != capital.accession_number
        or fact.source.content_hash != capital.source_sha256
        or max(fact.available_at, fact.source.available_at)
        > snapshot.valuation_timestamp
        or fact.mapping is None
        or fact.mapping.status != "approved"
        or not isinstance(fact.value, (Decimal, str))
    ):
        raise ConditionalShareScenarioError(
            "CAPITAL_SCENARIO_COMMON_SHARES_UNAVAILABLE",
            "the selected common-share observation does not match the scenario",
        )
    try:
        common_shares = Decimal(fact.value)
    except ArithmeticError:
        common_shares = Decimal("NaN")
    if not common_shares.is_finite() or common_shares <= 0 or common_shares % 1 != 0:
        raise ConditionalShareScenarioError(
            "CAPITAL_SCENARIO_COMMON_SHARES_UNAVAILABLE",
            "the selected common-share count must be a positive integer",
        )

    equity = enterprise_value + assumptions.net_equity_adjustment
    return ConditionalShareScenarioV1(
        assumptions=assumptions,
        input_digest=sha256_digest(
            {
                "operating_input_digest": operating_input_digest,
                "assumptions": assumptions,
            }
        ),
        accession_number=capital.accession_number,
        source_sha256=capital.source_sha256,
        source_uri=fact.source.source_url,
        common_share_candidate_id=fact.candidate_id,
        common_share_candidate_digest=sha256_digest(fact),
        common_shares=common_shares,
        enterprise_value=enterprise_value,
        scenario_equity_value=equity,
        basic_per_share=equity / common_shares,
        sensitivity=tuple(
            ConditionalShareSensitivityV1(
                incremental_shares=increment,
                scenario_shares=common_shares + increment,
                per_share=equity / (common_shares + increment),
            )
            for increment in assumptions.incremental_share_counts
        ),
        unresolved_roles=tuple(
            sorted(
                {
                    *capital.missing_evidence,
                    *capital.conflicts,
                    *capital.unsupported_evidence,
                    "issuer_wide_share_claims_inventory",
                }
            )
        ),
    )
