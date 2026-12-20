"""Treasury-stock arithmetic for the formal composer; release checks stay outside."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .contracts import CanonicalFactV1, PeriodType, QualityStatus, SourceRole, TraceV1
from .numerical_policy import VALUATION_NUMERICAL_POLICY, using_valuation_context
from .serialization import sha256_digest

AWARD_FACT_FIELDS = (
    "equity_award_quantity",
    "equity_award_unrecognized_compensation",
    "equity_award_exercise_price",
)


class DilutionError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class DilutionModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RestrictedStockAwardV1(DilutionModel):
    kind: Literal["restricted_stock_unit"] = "restricted_stock_unit"
    instrument_id: str = Field(min_length=1)
    quantity: CanonicalFactV1
    unrecognized_compensation: CanonicalFactV1


class StockOptionAwardV1(DilutionModel):
    kind: Literal["stock_option"] = "stock_option"
    instrument_id: str = Field(min_length=1)
    quantity: CanonicalFactV1
    exercise_price: CanonicalFactV1
    unrecognized_compensation: CanonicalFactV1


class PerformanceStockAwardV1(DilutionModel):
    kind: Literal["performance_stock_unit"] = "performance_stock_unit"
    instrument_id: str = Field(min_length=1)
    quantity: CanonicalFactV1
    unrecognized_compensation: CanonicalFactV1
    conditions_satisfied: bool
    condition_evidence: TraceV1


class ConditionalAwardConversionV2(DilutionModel):
    """Source-described award conversion that the current calculator cannot price."""

    rule: Literal["rsu_to_options_on_employee_ownership_condition"]
    condition_text: str = Field(min_length=1)
    share_fraction: Decimal = Field(ge=0, le=1, allow_inf_nan=False)
    options_per_converted_rsu: Decimal = Field(gt=0, allow_inf_nan=False)
    exercise_price_rule: Literal["closing_price_on_conversion_date"]
    evidence: TraceV1

    @model_validator(mode="after")
    def conversion_has_original_evidence(self) -> ConditionalAwardConversionV2:
        if not self.evidence.source_refs or not self.evidence.source_ids:
            raise ValueError("conditional award conversion requires source evidence")
        return self


class ConditionalAwardEvidenceV2(DilutionModel):
    """Source-bound outcome terms; unresolved terms cannot enter V1 arithmetic."""

    protocol: Literal["conditional-award-evidence-v2"] = "conditional-award-evidence-v2"
    instrument_id: str = Field(min_length=1)
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    security_id: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    as_of: date
    valuation_cutoff: datetime
    source_accession: str = Field(min_length=1)
    source_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_validation_artifact_id: str = Field(min_length=1)
    source_occurrence_ids: tuple[str, ...] = Field(min_length=2)
    quantity: CanonicalFactV1
    unrecognized_compensation: CanonicalFactV1
    minimum_quantity: Decimal = Field(ge=0, allow_inf_nan=False)
    target_quantity: Decimal = Field(ge=0, allow_inf_nan=False)
    maximum_quantity: Decimal = Field(ge=0, allow_inf_nan=False)
    condition_text: str = Field(min_length=1)
    condition_evidence: TraceV1
    performance_period_end: date
    determination_deadline: datetime
    resolved_quantity: Decimal | None = Field(default=None, ge=0, allow_inf_nan=False)
    resolved_at: datetime | None = None
    conversion: ConditionalAwardConversionV2 | None = None

    @model_validator(mode="after")
    def source_bound_terms_are_consistent(self) -> ConditionalAwardEvidenceV2:
        for name, value in (
            ("valuation_cutoff", self.valuation_cutoff),
            ("determination_deadline", self.determination_deadline),
            ("resolved_at", self.resolved_at),
        ):
            if value is not None and (
                value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{name} must include a timezone")
        if not (self.minimum_quantity <= self.target_quantity <= self.maximum_quantity):
            raise ValueError(
                "award quantity range must satisfy minimum <= target <= maximum"
            )
        if self.resolved_quantity is not None and not (
            self.minimum_quantity <= self.resolved_quantity <= self.maximum_quantity
        ):
            raise ValueError(
                "resolved award quantity must be inside its disclosed range"
            )
        if len(set(self.source_occurrence_ids)) != len(self.source_occurrence_ids):
            raise ValueError("conditional award occurrence identities must be unique")
        facts = (self.quantity, self.unrecognized_compensation)
        expected_source_refs = {
            self.source_content_hash,
            self.parser_input_hash,
        }
        if (
            set(self.condition_evidence.source_refs) != expected_source_refs
            or len(self.condition_evidence.source_refs) != len(expected_source_refs)
            or set(self.condition_evidence.source_ids)
            != set(self.source_occurrence_ids)
            or len(self.condition_evidence.source_ids)
            != len(self.source_occurrence_ids)
            or self.condition_evidence.as_of is None
            or self.condition_evidence.as_of.date() != self.as_of
            or self.condition_evidence.available_at is None
            or self.condition_evidence.available_at > self.valuation_cutoff
            or any(fact.available_at > self.valuation_cutoff for fact in facts)
            or self.quantity.normalized_field != AWARD_FACT_FIELDS[0]
            or self.unrecognized_compensation.normalized_field != AWARD_FACT_FIELDS[1]
            or self.quantity.source.content_hash != self.source_content_hash
            or self.unrecognized_compensation.source.content_hash
            != self.source_content_hash
            or self.quantity.source.accession_number != self.source_accession
            or self.unrecognized_compensation.source.accession_number
            != self.source_accession
            or self.quantity.accession_number != self.source_accession
            or self.unrecognized_compensation.accession_number != self.source_accession
            or any(
                fact.issuer_id != self.issuer_id
                or fact.security_id != self.security_id
                or fact.instant != self.as_of
                or fact.period_end != self.as_of
                or fact.period_start is not None
                or fact.is_amendment
                or fact.source.source_role is not SourceRole.FILING
                or fact.context.period_type is not PeriodType.INSTANT
                or fact.context.instant != self.as_of
                or fact.context.start_date is not None
                or fact.context.end_date is not None
                or fact.context.entity_scope != self.issuer_id
                or fact.context.concept_qname != fact.concept
                or fact.context.dimensions != self.quantity.context.dimensions
                for fact in facts
            )
            or self.quantity.unit != "xbrli:shares"
            or self.quantity.currency is not None
            or self.unrecognized_compensation.unit != f"iso4217:{self.currency}"
            or self.unrecognized_compensation.currency != self.currency
        ):
            raise ValueError("conditional award evidence differs from its source scope")
        if self.conversion is not None and not set(
            self.conversion.evidence.source_refs
        ) <= set(self.condition_evidence.source_refs):
            raise ValueError(
                "conversion evidence must be within the retained award sources"
            )
        if self.conversion is not None and (
            not set(self.conversion.evidence.source_ids)
            <= set(self.source_occurrence_ids)
            or self.conversion.evidence.as_of is None
            or self.conversion.evidence.as_of.date() != self.as_of
            or self.conversion.evidence.available_at is None
            or self.conversion.evidence.available_at > self.valuation_cutoff
        ):
            raise ValueError(
                "conversion evidence differs from the retained award scope"
            )
        if (self.resolved_quantity is None) != (self.resolved_at is None):
            raise ValueError(
                "a resolved award requires both quantity and resolution time"
            )
        return self

    @property
    def readiness(self) -> Literal["resolved", "unresolved"]:
        if (
            self.resolved_quantity is None
            or self.resolved_at is None
            or self.performance_period_end > self.valuation_cutoff.date()
            or self.determination_deadline > self.valuation_cutoff
            or self.resolved_at > self.valuation_cutoff
        ):
            return "unresolved"
        return "resolved"

    def to_performance_stock_award(
        self,
        *,
        issuer_id: str,
        security_id: str,
        currency: str,
        period_end: date,
        valuation_cutoff: datetime,
    ) -> PerformanceStockAwardV1:
        if (
            valuation_cutoff.tzinfo is None
            or valuation_cutoff.utcoffset() is None
            or valuation_cutoff != self.valuation_cutoff
            or (issuer_id, security_id, currency, period_end)
            != (self.issuer_id, self.security_id, self.currency, self.as_of)
        ):
            raise DilutionError(
                "DILUTION_CONDITIONAL_AWARD_SCOPE_MISMATCH",
                "conditional award evidence differs from the calculation scope",
            )
        if self.readiness != "resolved":
            raise DilutionError(
                "DILUTION_PERFORMANCE_UNRESOLVED",
                "conditional performance terms are not resolved by the valuation cutoff",
            )
        if self.conversion is not None:
            raise DilutionError(
                "DILUTION_CONDITIONAL_CONVERSION_UNSUPPORTED",
                "conditional RSU-to-option conversion requires an explicitly supported dilution policy",
            )
        if self.quantity.value != self.resolved_quantity:
            raise DilutionError(
                "DILUTION_PERFORMANCE_RESOLUTION_MISMATCH",
                "resolved quantity must equal the source-bound admitted quantity fact",
            )
        return PerformanceStockAwardV1(
            instrument_id=self.instrument_id,
            quantity=self.quantity,
            unrecognized_compensation=self.unrecognized_compensation,
            conditions_satisfied=True,
            condition_evidence=self.condition_evidence,
        )


AwardV1 = Annotated[
    RestrictedStockAwardV1 | StockOptionAwardV1 | PerformanceStockAwardV1,
    Field(discriminator="kind"),
]


class EquityAwardInventoryV1(DilutionModel):
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    security_id: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    period_end: date
    complete_inventory: Literal[True]
    coverage_evidence: TraceV1
    instruments: tuple[AwardV1, ...]

    @field_validator("instruments")
    @classmethod
    def canonical_instrument_order(
        cls, values: tuple[AwardV1, ...]
    ) -> tuple[AwardV1, ...]:
        return tuple(sorted(values, key=lambda item: item.instrument_id))

    @model_validator(mode="after")
    def inventory_does_not_repeat_observations(self) -> EquityAwardInventoryV1:
        ids = tuple(item.instrument_id for item in self.instruments)
        if len(set(ids)) != len(ids):
            raise ValueError("award inventory must have distinct instrument identities")
        facts = tuple(fact for item in self.instruments for fact in _award_facts(item))
        keys = tuple(
            (
                fact.source.content_hash,
                fact.concept,
                fact.instant,
                fact.unit,
                fact.context.entity_scope,
                fact.context.consolidation_scope,
                tuple(
                    (dimension.name, dimension.member)
                    for dimension in fact.context.dimensions
                ),
            )
            for fact in facts
        )
        if len(set(keys)) != len(keys) or len({fact.fact_id for fact in facts}) != len(
            facts
        ):
            raise ValueError(
                "award inventory cannot count an original observation twice"
            )
        scopes: dict[tuple[str, str], set[bool]] = {}
        for fact in facts:
            scopes.setdefault((fact.source.content_hash, fact.concept), set()).add(
                bool(fact.context.dimensions)
            )
        if any(len(values) > 1 for values in scopes.values()):
            raise ValueError("award inventory cannot mix totals with class components")
        return self


class CommonShareQuoteV1(DilutionModel):
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    security_id: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    price: Decimal = Field(gt=0, allow_inf_nan=False)
    source_id: str = Field(min_length=1)
    source_uri: str = Field(min_length=1)
    source_version: str = Field(min_length=1)
    terms_reference: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    as_of: datetime
    available_at: datetime
    captured_at: datetime

    @model_validator(mode="after")
    def quote_times_are_ordered(self) -> CommonShareQuoteV1:
        times = (self.as_of, self.available_at, self.captured_at)
        if any(value.tzinfo is None or value.utcoffset() is None for value in times):
            raise ValueError("quote timestamps require a timezone")
        if self.as_of > self.available_at or self.available_at > self.captured_at:
            raise ValueError("quote timestamps are reversed")
        return self


class TreasuryStockPolicyV1(DilutionModel):
    protocol: Literal["treasury-stock-v1"] = "treasury-stock-v1"
    policy_version: str = Field(min_length=1)
    max_quote_age_seconds: int = Field(gt=0)


class InstrumentDilutionV1(DilutionModel):
    instrument_id: str
    kind: Literal["restricted_stock_unit", "stock_option", "performance_stock_unit"]
    quantity: Decimal
    exercise_proceeds: Decimal
    unrecognized_compensation: Decimal
    assumed_repurchased_shares: Decimal
    incremental_shares: Decimal
    anti_dilutive: bool
    source_fact_ids: tuple[str, ...]
    input_evidence_digests: tuple[str, ...]


class _TreasuryStockResult(DilutionModel):
    input_digest: str
    policy_version: str
    numerical_policy: str = VALUATION_NUMERICAL_POLICY
    incremental_shares: Decimal
    instruments: tuple[InstrumentDilutionV1, ...]

    @property
    def digest(self) -> str:
        return sha256_digest(self)


class TreasuryStockResultV1(_TreasuryStockResult):
    protocol: Literal["treasury-stock-v1"] = "treasury-stock-v1"
    quote_content_hash: str


class TreasuryStockResultV2(_TreasuryStockResult):
    protocol: Literal["treasury-stock-empty-inventory-v2"] = (
        "treasury-stock-empty-inventory-v2"
    )
    quote_content_hash: Literal[None] = None

    @model_validator(mode="after")
    def requires_empty_inventory_result(self) -> TreasuryStockResultV2:
        if self.incremental_shares != 0 or self.instruments:
            raise ValueError("v2 treasury-stock result requires an empty inventory")
        return self


TreasuryStockResult = TreasuryStockResultV1 | TreasuryStockResultV2


def _award_facts(award: AwardV1) -> tuple[CanonicalFactV1, ...]:
    return (
        (award.quantity, award.exercise_price, award.unrecognized_compensation)
        if isinstance(award, StockOptionAwardV1)
        else (award.quantity, award.unrecognized_compensation)
    )


def _validate_trace(
    trace: TraceV1, *, inventory: EquityAwardInventoryV1, cutoff: datetime
) -> None:
    if (
        not trace.source_refs
        or trace.as_of is None
        or trace.as_of.date() != inventory.period_end
        or trace.available_at is None
        or trace.available_at > cutoff
        or trace.captured_at is None
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_UNAVAILABLE",
            "award coverage requires dated source evidence for its exact instant",
        )


def require_eligible_common_share_quote(
    quote: CommonShareQuoteV1,
    *,
    issuer_id: str,
    security_id: str,
    currency: str,
    period_end: date,
    valuation_timestamp: datetime,
    max_quote_age_seconds: int,
) -> None:
    """Shared exact and conditional identity, availability and freshness policy."""

    if valuation_timestamp.tzinfo is None or valuation_timestamp.utcoffset() is None:
        raise DilutionError(
            "DILUTION_TIMESTAMP_INVALID", "valuation timestamp requires a timezone"
        )
    if (quote.issuer_id, quote.security_id, quote.currency) != (
        issuer_id,
        security_id,
        currency,
    ):
        raise DilutionError(
            "DILUTION_QUOTE_SCOPE_MISMATCH",
            "quote must match the inventory issuer, security and currency",
        )
    if (
        quote.available_at > valuation_timestamp
        or period_end > valuation_timestamp.date()
    ):
        raise DilutionError(
            "DILUTION_FUTURE_EVIDENCE",
            "award inventory and quote must be available by valuation time",
        )
    if valuation_timestamp - quote.as_of > timedelta(seconds=max_quote_age_seconds):
        raise DilutionError(
            "DILUTION_QUOTE_STALE", "quote exceeds the explicit policy freshness limit"
        )


@using_valuation_context
def compute_treasury_stock_dilution(
    inventory: EquityAwardInventoryV1,
    quote: CommonShareQuoteV1 | None,
    policy: TreasuryStockPolicyV1,
    *,
    valuation_timestamp: datetime,
) -> TreasuryStockResult:
    """Compute only arithmetic; completeness/review/release are owning caller gates."""

    if quote is None:
        if inventory.instruments:
            raise DilutionError(
                "DILUTION_QUOTE_ADMISSION_MISSING",
                "nonempty award inventories require an eligible valuation quote",
            )
    else:
        require_eligible_common_share_quote(
            quote,
            issuer_id=inventory.issuer_id,
            security_id=inventory.security_id,
            currency=inventory.currency,
            period_end=inventory.period_end,
            valuation_timestamp=valuation_timestamp,
            max_quote_age_seconds=policy.max_quote_age_seconds,
        )
    _validate_trace(
        inventory.coverage_evidence, inventory=inventory, cutoff=valuation_timestamp
    )
    rows = []
    for award in inventory.instruments:
        if isinstance(award, PerformanceStockAwardV1):
            _validate_trace(
                award.condition_evidence,
                inventory=inventory,
                cutoff=valuation_timestamp,
            )
            if not award.conditions_satisfied:
                raise DilutionError(
                    "DILUTION_PERFORMANCE_UNRESOLVED",
                    "performance awards require resolved conditions before treasury-stock use",
                )
        facts = _award_facts(award)
        for fact in facts:
            if (
                fact.issuer_id != inventory.issuer_id
                or fact.security_id != inventory.security_id
                or fact.security_scope
                not in {
                    inventory.security_id,
                    "segmented" if fact.context.dimensions else "unspecified",
                }
                or fact.instant != inventory.period_end
                or fact.period_start is not None
                or fact.period_end != inventory.period_end
                or fact.context.instant != inventory.period_end
                or fact.context.period_type is not PeriodType.INSTANT
                or fact.context.concept_qname != fact.concept
                or fact.context.start_date is not None
                or fact.context.end_date is not None
                or fact.context.entity_scope != inventory.issuer_id
                or fact.context.consolidation_scope
                != ("segmented" if fact.context.dimensions else "consolidated")
                or any(
                    dimension.name != "us-gaap:AwardTypeAxis"
                    for dimension in fact.context.dimensions
                )
                or len(fact.context.dimensions) > 1
                or fact.context.dimensions != award.quantity.context.dimensions
                or fact.source.content_hash != award.quantity.source.content_hash
                or fact.source.accession_number
                != award.quantity.source.accession_number
                or fact.source.source_role is not SourceRole.FILING
                or fact.source.accession_number is None
                or fact.accession_number != fact.source.accession_number
                or fact.is_amendment
                or fact.quality
                not in {QualityStatus.PROVISIONAL, QualityStatus.VERIFIED}
                or fact.source.content_hash
                not in inventory.coverage_evidence.source_refs
            ):
                raise DilutionError(
                    "DILUTION_FACT_SCOPE_MISMATCH",
                    "award facts must share the reviewed original, issuer, security and instant",
                )
            if (
                fact.available_at > valuation_timestamp
                or fact.source.available_at > valuation_timestamp
            ):
                raise DilutionError(
                    "DILUTION_FUTURE_EVIDENCE",
                    "award observation is unavailable at valuation time",
                )
            if (
                not isinstance(fact.value, Decimal)
                or not fact.value.is_finite()
                or fact.value < 0
            ):
                raise DilutionError(
                    "DILUTION_FACT_INVALID",
                    "award observations must be finite nonnegative quantities",
                )
        units = (award.quantity.unit, award.unrecognized_compensation.unit)
        if (
            units != ("xbrli:shares", f"iso4217:{inventory.currency}")
            or (
                isinstance(award, StockOptionAwardV1)
                and award.exercise_price.unit
                != f"iso4217:{inventory.currency}/xbrli:shares"
            )
            or award.quantity.currency is not None
            or award.unrecognized_compensation.currency != inventory.currency
            or (
                isinstance(award, StockOptionAwardV1)
                and award.exercise_price.currency != inventory.currency
            )
            or any(fact.context.unit_qname != fact.unit for fact in facts)
        ):
            raise DilutionError(
                "DILUTION_UNIT_MISMATCH",
                "award quantities, compensation and exercise prices require their exact units",
            )
        quantity = award.quantity.value
        compensation = award.unrecognized_compensation.value
        assert isinstance(quantity, Decimal) and isinstance(compensation, Decimal)
        if quantity == 0 and compensation != 0:
            raise DilutionError(
                "DILUTION_FACT_INCONSISTENT",
                "zero outstanding awards cannot carry remaining award compensation",
            )
        exercise = Decimal(0)
        if isinstance(award, StockOptionAwardV1):
            price = award.exercise_price
            concepts: tuple[str, ...] = (price.concept,)
            if price.accounting_evidence is not None:
                concepts += tuple(
                    fact.concept for fact in price.accounting_evidence.source_facts
                )
            if any(
                concept.rsplit(":", 1)[-1].endswith("WeightedAverageExercisePrice")
                for concept in concepts
            ):
                raise DilutionError(
                    "DILUTION_AGGREGATE_STRIKE_UNRESOLVED",
                    "weighted-average exercise prices require separately evidenced strike groups before exact dilution",
                )
            assert isinstance(award.exercise_price.value, Decimal)
            exercise = quantity * award.exercise_price.value
        assert quote is not None
        repurchased = (exercise + compensation) / quote.price
        rows.append(
            InstrumentDilutionV1(
                instrument_id=award.instrument_id,
                kind=award.kind,
                quantity=quantity,
                exercise_proceeds=exercise,
                unrecognized_compensation=compensation,
                assumed_repurchased_shares=repurchased,
                incremental_shares=max(Decimal(0), quantity - repurchased),
                anti_dilutive=repurchased >= quantity,
                source_fact_ids=tuple(f.fact_id for f in facts),
                input_evidence_digests=tuple(sha256_digest(f) for f in facts),
            )
        )
    inputs = {
        "inventory": inventory,
        "quote": quote,
        "policy": policy,
        "valuation_timestamp": valuation_timestamp,
        "numerical_policy": VALUATION_NUMERICAL_POLICY,
    }
    input_digest = sha256_digest(inputs)
    policy_version = policy.policy_version
    incremental_shares = sum((row.incremental_shares for row in rows), Decimal(0))
    instruments = tuple(rows)
    if quote is None:
        return TreasuryStockResultV2(
            input_digest=input_digest,
            policy_version=policy_version,
            incremental_shares=incremental_shares,
            instruments=instruments,
        )
    return TreasuryStockResultV1(
        input_digest=input_digest,
        policy_version=policy_version,
        incremental_shares=incremental_shares,
        instruments=instruments,
        quote_content_hash=quote.content_hash,
    )
