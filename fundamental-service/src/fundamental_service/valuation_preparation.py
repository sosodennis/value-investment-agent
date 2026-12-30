"""Deterministic evidence-to-input preparation for released FCFF models."""

from __future__ import annotations

from .historical_metric_arithmetic import operating_margin, revenue_growth

import hashlib
import re
from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from .forward_evidence import ForwardEvidenceReviewRefV1
from .companyfacts_observations import CompanyFactsRoleEvidenceV1
from .annual_history import (
    AnnualHistoryError,
    AnnualHistoryPeriodV1,
    AnnualHistoryV1,
    EstimatedOperatingInputsV1,
    resolve_annual_history,
)
from .conditional_capital_contracts import (
    ConditionalCapitalPolicyV1,
    ConditionalCapitalAssessmentV1,
)
from .conditional_capital import ConditionalCapitalError, assess_conditional_capital
from .conditional_reinvestment import (
    ConditionalReinvestmentError,
    assess_conditional_reinvestment,
    reinvestment_history_requirements_profile,
)
from .conditional_reinvestment_contracts import (
    REINVESTMENT_CORE_FIELDS,
    ConditionalReinvestmentAssessmentV1,
    ConditionalReinvestmentPolicyV1,
    ReinvestmentHypothesisV1,
)
from .capital_bridge_policy import (
    CapitalBridgePolicyError,
    capital_role_overlap_pairs,
    require_capital_fact_units,
    require_disjoint_non_operating_assets,
    require_disjoint_capital_roles,
)
from .contracts import (
    AssumptionsV1,
    CanonicalFactV1,
    CapitalBridgeAssumptionsV1,
    EligibilityReportV1,
    FiscalPeriodV1,
    FiscalPeriodSelectorV1,
    ForecastAssumptionsV1,
    ProvenanceInputV1,
    QualityInputV1,
    QualityStatus,
    SourceRecordV1,
    SourceRole,
    ScenarioInputV1,
    SensitivityInputV1,
    SourceSnapshotV1,
    StrictModel,
    TraceV1,
    UncertaintyV1,
    ValuationContextV1,
    ValuationInputV1,
    WaccAssumptionsV1,
)
from .numerical_policy import VALUATION_NUMERICAL_POLICY, using_valuation_context
from .equity_award_evidence import (
    EquityDilutionEvidence,
    EquityDilutionEvidenceV3,
    verify_dilution_fact_bindings,
)
from .forecast_timeline import ForecastTimelineError, build_forecast_timeline
from .equity_dilution import (
    AWARD_FACT_FIELDS,
    DilutionError,
    CommonShareQuoteV1,
    require_eligible_common_share_quote,
    TreasuryStockResult,
    compute_treasury_stock_dilution,
)
from .equity_bridge import (
    BridgeEvidenceStatus,
    BridgeAssumptionV1,
    BridgeDimensionV1,
    BridgeMovement,
    BridgeSourceWitnessV1,
    CapitalBridgeEvidenceV1,
    CapitalBridgeRoleV1,
    PROVISIONAL_CALCULATION_LIMITATIONS,
    FCFF_EQUITY_BRIDGE_REQUIRED_ROLES,
    ISSUER_WIDE_SHARE_CLAIMS_ROLE,
    bridge_status_for_roles,
)
from .operating_scenario_policy import (
    BASELINE_SCENARIO_POLICY,
    UnconsumedBaselineCapexV1,
    scenario_policy_digest,
)
from .original_issuer import IssuerOperatingSourceV1
from .serialization import sha256_digest
from .policies import ModelSpecV1, evaluate_eligibility
from .uncertainty_policy import (
    DEFAULT_UNCERTAINTY_POLICY_VERSION,
    build_default_uncertainty,
    build_conditional_uncertainty,
)
from .valuation_requirements import (
    ValuationRequirementsProfileV1,
    select_released_facts,
    valuation_requirements_profile,
    composite_working_capital_requirements_profile,
    conditional_capital_requirements_profile,
    conditional_reinvestment_requirements_profile,
)
from .working_capital import (
    CompositeWorkingCapitalAssessmentV1,
    CompositeWorkingCapitalInputV1,
    WORKING_CAPITAL_FIELDS,
    canonical_working_capital_inputs,
)

_ZERO_TOLERANCE = Decimal("0.000000001")
_MIN_REVENUE_GROWTH = Decimal("-0.90")
_MAX_REVENUE_GROWTH = Decimal("1.00")
_MIN_REINVESTMENT_RATE = Decimal("-1.00")
_MAX_REINVESTMENT_RATE = Decimal("1.00")
_FORECAST_PERIODS = 5
FORECAST_COMPOSER_VERSION = "fcff-forecast-composer-v5"
CONDITIONAL_FORECAST_COMPOSER_VERSION = "fcff-conditional-capital-composer-v1"
CONDITIONAL_REINVESTMENT_COMPOSER_VERSION = "fcff-conditional-reinvestment-composer-v1"


class PreparationError(ValueError):
    """A deterministic preparation gate failed."""

    def __init__(self, code: str, message: str, *, missing: tuple[str, ...] = ()):
        super().__init__(message)
        self.code = code
        self.missing = missing


class HistoricalMetricV1(StrictModel):
    """One derived historical metric with exact formula and fact lineage."""

    metric_id: str = Field(min_length=1)
    fiscal_year: int = Field(ge=1900, le=2200)
    value: Decimal
    unit: str = Field(min_length=1)
    formula: str = Field(min_length=1)
    fact_ids: tuple[str, ...] = Field(min_length=1)
    source_refs: tuple[str, ...] = ()
    period_end: str = Field(min_length=1)


class HistoricalMetricsV1(StrictModel):
    """Derived annual metrics and their quality disposition."""

    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    metrics: tuple[HistoricalMetricV1, ...] = ()
    quality_status: QualityStatus
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    working_capital_assessments: tuple[CompositeWorkingCapitalAssessmentV1, ...] = (
        Field(default=(), exclude_if=lambda value: not value)
    )
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )


class ConditionalOperatingScenarioV1(StrictModel):
    hypothesis: ReinvestmentHypothesisV1
    forecast: ForecastAssumptionsV1


class ConditionalOperatingForecastsV1(StrictModel):
    """Operating assumptions only; not a released or caller-approved valuation."""

    protocol: Literal["conditional-operating-forecasts-v1"] = (
        "conditional-operating-forecasts-v1"
    )
    composer_version: str = Field(min_length=1)
    numerical_policy_version: str = Field(min_length=1)
    composer_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    assessment: ConditionalReinvestmentAssessmentV1
    historical_metrics: HistoricalMetricsV1
    scenarios: tuple[ConditionalOperatingScenarioV1, ...]
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @property
    def output_digest(self) -> str:
        return sha256_digest(self)


class ShareClaimScenarioPolicyV1(StrictModel):
    """A basic-share scenario and one-share marginal sensitivity policy."""

    protocol: Literal["share-claim-scenario-policy-v1"] = (
        "share-claim-scenario-policy-v1"
    )
    policy_id: Literal["basic-share-only-unit-increment-v1"] = (
        "basic-share-only-unit-increment-v1"
    )
    policy_version: Literal["issuer-share-claims-scenario-v1"] = (
        "issuer-share-claims-scenario-v1"
    )
    interpretation: Literal["conditional_scenario_not_inventory_or_bound"] = (
        "conditional_scenario_not_inventory_or_bound"
    )
    basic_share_count: Decimal = Field(gt=0)
    assumed_incremental_award_shares: Decimal = Field(ge=0)
    assumed_other_share_class_shares: Decimal = Field(ge=0)
    other_share_class_source_digests: tuple[str, ...] = ()
    scenario_share_count: Decimal = Field(gt=0)
    award_evidence_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    incremental_share_sensitivity: tuple[Decimal, Decimal] = (
        Decimal("0"),
        Decimal("1"),
    )
    common_share_fact: BridgeSourceWitnessV1
    policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def policy_digest_matches_content(self) -> ShareClaimScenarioPolicyV1:
        if self.incremental_share_sensitivity != (Decimal("0"), Decimal("1")):
            raise ValueError("share scenario policy requires zero and one added share")
        if self.common_share_fact.candidate_status != "selected":
            raise ValueError(
                "share scenario requires the selected common-share witness"
            )
        if self.common_share_fact.unit != "xbrli:shares":
            raise ValueError("share scenario requires a shares-unit source witness")
        if (
            self.scenario_share_count
            != self.basic_share_count
            + self.assumed_incremental_award_shares
            + self.assumed_other_share_class_shares
        ):
            raise ValueError(
                "scenario shares must equal basic shares plus included award increments"
            )
        if self.policy_digest != self.digest_for(self):
            raise ValueError("share scenario policy digest does not match its content")
        return self

    @staticmethod
    def digest_for(policy: ShareClaimScenarioPolicyV1) -> str:
        return sha256_digest(policy.model_dump(mode="json", exclude={"policy_digest"}))

    @classmethod
    def create(
        cls,
        *,
        basic_share_count: Decimal,
        common_share_fact: BridgeSourceWitnessV1,
        assumed_incremental_award_shares: Decimal,
        assumed_other_share_class_shares: Decimal,
        other_share_class_source_digests: tuple[str, ...],
        award_evidence_digest: str | None,
    ) -> ShareClaimScenarioPolicyV1:
        draft = cls.model_construct(
            basic_share_count=basic_share_count,
            assumed_incremental_award_shares=assumed_incremental_award_shares,
            assumed_other_share_class_shares=assumed_other_share_class_shares,
            other_share_class_source_digests=other_share_class_source_digests,
            scenario_share_count=basic_share_count
            + assumed_incremental_award_shares
            + assumed_other_share_class_shares,
            award_evidence_digest=award_evidence_digest,
            common_share_fact=common_share_fact,
            policy_digest="0" * 64,
        )
        return cls.model_validate(
            {
                **draft.model_dump(mode="python"),
                "policy_digest": cls.digest_for(draft),
            }
        )


class ApprovedMarketPolicyInputsV1(StrictModel):
    """Explicit, source-bound non-SEC inputs required by FCFF preparation."""

    policy_version: str = Field(min_length=1)
    capital_weight_basis: Literal["market_observed", "approved_policy"] = (
        "approved_policy"
    )
    risk_free_rate: Decimal | None = None
    beta: Decimal | None = None
    equity_risk_premium: Decimal | None = None
    pre_tax_cost_of_debt: Decimal | None = None
    debt_weight: Decimal | None = None
    equity_weight: Decimal | None = None
    terminal_growth: Decimal | None = None
    evidence: dict[str, TraceV1] = Field(default_factory=dict)
    evidence_methods: dict[str, Literal["observed_source", "approved_policy"]] = Field(
        default_factory=dict
    )

    @model_validator(mode="after")
    @using_valuation_context
    def evidence_matches_values(self) -> ApprovedMarketPolicyInputsV1:
        required = (
            "risk_free_rate",
            "beta",
            "equity_risk_premium",
            "pre_tax_cost_of_debt",
            "debt_weight",
            "equity_weight",
            "terminal_growth",
        )
        missing = tuple(
            field
            for field in required
            if getattr(self, field) is None or field not in self.evidence
        )
        if missing:
            raise ValueError(
                "approved market and policy inputs require source evidence: "
                + ", ".join(missing)
            )
        methods = {
            field: self.evidence_methods.get(field, "approved_policy")
            for field in required
        }
        weight_methods = {methods[field] for field in ("debt_weight", "equity_weight")}
        if self.capital_weight_basis == "market_observed" and weight_methods != {
            "observed_source"
        }:
            raise ValueError(
                "market-observed capital weights require observed-source evidence"
            )
        if self.capital_weight_basis == "approved_policy" and weight_methods != {
            "approved_policy"
        }:
            raise ValueError(
                "approved-policy capital weights require approved-policy evidence"
            )
        if self.debt_weight is not None and self.equity_weight is not None:
            if not all(
                Decimal(0) <= value <= Decimal(1)
                for value in (self.debt_weight, self.equity_weight)
            ):
                raise ValueError("market policy weights must be between zero and one")
            if self.debt_weight + self.equity_weight != Decimal(1):
                raise ValueError("market policy weights must sum to one")
        if self.terminal_growth is not None and not (
            Decimal(-1) < self.terminal_growth < Decimal(1)
        ):
            raise ValueError("terminal growth must be between -100% and 100%")
        return self


class AssumptionEvidenceV1(StrictModel):
    """Reviewable evidence for one generated assumption path."""

    path: str = Field(min_length=1)
    value: Decimal
    method: Literal["derived", "approved_source", "approved_policy", "manual"]
    formula: str = Field(min_length=1)
    fact_ids: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    policy_version: str = Field(min_length=1)
    as_of: datetime
    editable: bool = True
    manual_provenance: ManualProvenanceV1 | None = None

    @model_validator(mode="after")
    def timestamp_has_timezone(self) -> AssumptionEvidenceV1:
        if self.as_of.tzinfo is None or self.as_of.utcoffset() is None:
            raise ValueError("assumption evidence as_of must include a timezone")
        return self

    @model_validator(mode="after")
    def manual_method_has_provenance(self) -> AssumptionEvidenceV1:
        if self.method == "manual" and self.manual_provenance is None:
            raise ValueError("manual assumption evidence requires provenance")
        if self.method != "manual" and self.manual_provenance is not None:
            raise ValueError(
                "automatic assumption evidence cannot include manual provenance"
            )
        return self


class ManualProvenanceV1(StrictModel):
    """Human attribution for one supported assumption override."""

    author: str = Field(min_length=1)
    modified_at: datetime
    reason: str = Field(min_length=1)
    automatic_preparation_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    forward_reference: ForwardReferenceProvenanceV1 | None = None

    @model_validator(mode="after")
    def timestamp_has_timezone(self) -> ManualProvenanceV1:
        if self.modified_at.tzinfo is None or self.modified_at.utcoffset() is None:
            raise ValueError("manual provenance modified_at must include a timezone")
        return self


class ForwardReferenceProvenanceV1(StrictModel):
    """Citation retained when a user applies optional forward evidence."""

    claim_id: str = Field(min_length=1)
    source_url: str = Field(min_length=1, max_length=2048)
    source_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    citation: str = Field(min_length=20, max_length=8192)
    license_reference: str = Field(min_length=1, max_length=2048)


AssumptionEvidenceV1.model_rebuild()
ManualProvenanceV1.model_rebuild()


class AutomaticValuationPreparationV1(StrictModel):
    """Complete or explicitly blocked service-owned valuation preparation."""

    contract_version: Literal["fundamental.v1"] = "fundamental.v1"
    status: Literal["prepared", "requires_input", "abstained", "unsupported"]
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    profile_id: str = Field(min_length=1)
    profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    policy_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    quality_status: QualityStatus
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    historical_metrics: HistoricalMetricsV1
    assumptions_evidence: tuple[AssumptionEvidenceV1, ...] = ()
    capital_bridge_evidence: CapitalBridgeEvidenceV1 | None = None
    input: ValuationInputV1 | None = None
    equity_dilution: TreasuryStockResult | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_capital: ConditionalCapitalAssessmentV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_quote: CommonShareQuoteV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    share_claims_scenario_policy: ShareClaimScenarioPolicyV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_operating: ConditionalOperatingForecastsV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    base_preparation_digest: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{64}$",
        exclude_if=lambda value: value is None,
    )
    companyfacts_role_evidence: CompanyFactsRoleEvidenceV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    preparation_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def status_matches_input(self) -> AutomaticValuationPreparationV1:
        if (self.status == "prepared") != (self.input is not None):
            raise ValueError("prepared status must match the presence of input")
        bridge = self.capital_bridge_evidence
        scenario_policy = self.share_claims_scenario_policy
        if scenario_policy is not None:
            if (
                self.input is None
                or bridge is None
                or not bridge.only_missing_issuer_wide_share_claims
                or bridge.status != "complete"
            ):
                raise ValueError(
                    "share scenario policy requires a provisional share-claims gap"
                )
            common_shares = next(
                row for row in bridge.roles if row.role == "common_shares_outstanding"
            )
            if (
                common_shares.status != "present"
                or common_shares.value != scenario_policy.basic_share_count
                or len(common_shares.fact_candidates) != 1
                or common_shares.fact_candidates[0] != scenario_policy.common_share_fact
            ):
                raise ValueError(
                    "share scenario policy must bind the selected basic-share role"
                )
            expected_values = (
                scenario_policy.scenario_share_count,
                scenario_policy.scenario_share_count + Decimal("1"),
            )
            share_sensitivity = tuple(
                item
                for item in self.input.uncertainty.sensitivity
                if item.path == "assumptions.capital_bridge.diluted_shares"
            )
            try:
                observed_share_values = tuple(
                    Decimal(str(value)) for value in share_sensitivity[0].values
                )
            except (IndexError, InvalidOperation, ValueError):
                observed_share_values = ()
            if (
                self.input.assumptions.capital_bridge is None
                or self.input.assumptions.capital_bridge.diluted_shares
                != scenario_policy.scenario_share_count
                or self.input.uncertainty.mode not in {"scenarios", "monte_carlo"}
                or len(share_sensitivity) != 1
                or observed_share_values != expected_values
                or not all(value.is_finite() for value in observed_share_values)
            ):
                raise ValueError(
                    "prepared share scenario input differs from its versioned policy: "
                    f"diluted_shares={self.input.assumptions.capital_bridge.diluted_shares if self.input.assumptions.capital_bridge is not None else None}, "
                    f"scenario_shares={scenario_policy.scenario_share_count}, "
                    f"uncertainty_mode={self.input.uncertainty.mode}, "
                    f"share_sensitivity={share_sensitivity}"
                )
        if bridge is not None and self.input is not None:
            trace = self.input.assumptions.trace
            if (
                trace is None
                or self.input.input_digest is None
                or not bridge.is_bound_to_input(
                    self.input.input_digest, trace.source_refs
                )
            ):
                raise ValueError(
                    "capital bridge evidence must bind to the prepared input digest"
                )
        if (
            bridge is not None
            and self.input is None
            and bridge.input_digest is not None
        ):
            raise ValueError(
                "blocked preparation cannot bind bridge evidence to an input"
            )
        if (
            self.quality_status is QualityStatus.VERIFIED
            and "HISTORY_THRESHOLD_UNVALIDATED" in self.issue_codes
        ):
            raise ValueError("unvalidated history cannot be marked verified")
        if (self.base_preparation_digest is None) != (
            self.companyfacts_role_evidence is None
        ):
            raise ValueError(
                "CompanyFacts evidence must bind the original preparation digest"
            )
        if self.companyfacts_role_evidence is not None:
            if self.status == "prepared":
                raise ValueError("candidate diagnostics require a blocked preparation")
            expected_digest = sha256_digest(
                self.model_dump(exclude={"preparation_digest"})
            )
            if self.preparation_digest != expected_digest:
                raise ValueError(
                    "preparation digest does not bind CompanyFacts role evidence"
                )
        return self


def bind_companyfacts_role_evidence(
    preparation: AutomaticValuationPreparationV1,
    evidence: CompanyFactsRoleEvidenceV1,
) -> AutomaticValuationPreparationV1:
    """Append supplemental source candidates without changing valuation inputs."""
    payload = preparation.model_dump(exclude={"preparation_digest"})
    payload.update(
        base_preparation_digest=preparation.preparation_digest,
        companyfacts_role_evidence=evidence,
    )
    return AutomaticValuationPreparationV1.model_validate(
        {
            **payload,
            "preparation_digest": sha256_digest(payload),
        }
    )


class ManualValuationOverrideRequestV1(StrictModel):
    """Request to edit one generated assumption while retaining its evidence."""

    contract_version: Literal["fundamental.v1"] = "fundamental.v1"
    preparation: AutomaticValuationPreparationV1
    forward_review_ref: ForwardEvidenceReviewRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    path: str = Field(min_length=1)
    value: Decimal
    provenance: ManualProvenanceV1


def _metric(
    metric_id: str,
    period: AnnualHistoryPeriodV1,
    value: Decimal,
    formula: str,
    facts: Iterable[CanonicalFactV1],
    *,
    unit: str = "ratio",
) -> HistoricalMetricV1:
    fact_items = tuple(facts)
    return HistoricalMetricV1(
        metric_id=metric_id,
        fiscal_year=period.fiscal_year,
        value=value,
        unit=unit,
        formula=formula,
        fact_ids=tuple(item.fact_id for item in fact_items),
        source_refs=tuple(item.source.content_hash for item in fact_items),
        period_end=period.period_end.isoformat(),
    )


@using_valuation_context
def derive_historical_metrics(
    history: AnnualHistoryV1,
    *,
    estimated_inputs: tuple[EstimatedOperatingInputsV1, ...] = (),
) -> HistoricalMetricsV1:
    """Derive reviewed FCFF historical metrics without numeric placeholders."""

    return _derive_historical_metrics(
        history, estimated_inputs=estimated_inputs, observed_reinvestment=True
    )


def _derive_historical_metrics(
    history: AnnualHistoryV1,
    *,
    estimated_inputs: tuple[EstimatedOperatingInputsV1, ...] = (),
    observed_reinvestment: bool,
) -> HistoricalMetricsV1:
    if history.quality is QualityStatus.ABSTAIN:
        return HistoricalMetricsV1(
            profile_id=history.requirements_profile_id,
            profile_digest=history.requirements_profile_digest,
            quality_status=QualityStatus.ABSTAIN,
            working_capital_assessments=history.working_capital_assessments,
            working_capital_inputs=(),
            issue_codes=history.issue_codes,
            missing_evidence=tuple(
                f"{year}:{field}" for year, field in history.missing_fields
            ),
        )

    estimates = {item.fiscal_year: item for item in estimated_inputs}
    if estimated_inputs and (
        len(estimates) != len(estimated_inputs)
        or set(estimates) != {period.fiscal_year for period in history.periods}
    ):
        raise ValueError("estimated operating inputs must cover each period exactly")
    metrics: list[HistoricalMetricV1] = []
    issue_codes = list(history.issue_codes)
    if estimates:
        issue_codes.append("SCENARIO_INPUTS_ASSUMED")
    missing: list[str] = []
    for index, period in enumerate(history.periods):
        required_fields = REINVESTMENT_CORE_FIELDS
        if observed_reinvestment:
            required_fields += (
                "capital_expenditure",
                "depreciation_and_amortization",
                *(WORKING_CAPITAL_FIELDS if period.working_capital is None else ()),
            )
        candidates = {field: period.fact(field) for field in required_fields}
        estimate = estimates.get(period.fiscal_year)
        if estimate is not None and isinstance(
            estimate.capital_expenditure, UnconsumedBaselineCapexV1
        ):
            if (
                index != 0
                or history.requirements_profile_id != BASELINE_SCENARIO_POLICY
                or history.requirements_profile_digest
                != scenario_policy_digest(BASELINE_SCENARIO_POLICY)
                or history.quality is not QualityStatus.PROVISIONAL
                or estimate.capex_facts
            ):
                raise PreparationError(
                    "BASELINE_CAPEX_POLICY_INVALID",
                    "an unknown capex nonoperand requires the pinned research baseline policy",
                    missing=(f"{period.fiscal_year}:capital_expenditure",),
                )
            issue_codes.append("BASELINE_CAPEX_UNKNOWN_UNCONSUMED")
        if estimate is not None:
            candidates = {
                name: fact
                for name, fact in candidates.items()
                if name not in (*WORKING_CAPITAL_FIELDS, "capital_expenditure")
            }
        absent = tuple(name for name, fact in candidates.items() if fact is None)
        if absent:
            missing.extend(f"{period.fiscal_year}:{name}" for name in absent)
            continue
        fields = {name: fact for name, fact in candidates.items() if fact is not None}
        values = {
            name: fact.value
            for name, fact in fields.items()
            if isinstance(fact.value, Decimal)
        }
        if len(values) != len(fields):
            issue_codes.append("METRIC_NON_NUMERIC_VALUE")
            continue
        if estimate is not None and isinstance(estimate.capital_expenditure, Decimal):
            values["capital_expenditure"] = estimate.capital_expenditure
        revenue = values["revenue"]
        operating_income = values["operating_income"]
        income_before_tax = values["income_before_tax"]
        tax_expense = values["income_tax_expense"]
        if revenue <= _ZERO_TOLERANCE:
            issue_codes.append("METRIC_REVENUE_NON_POSITIVE")
            continue
        if abs(income_before_tax) <= _ZERO_TOLERANCE:
            issue_codes.append("METRIC_TAX_DENOMINATOR_UNSTABLE")
            continue
        tax_rate = tax_expense / income_before_tax
        nopat = operating_income * (Decimal(1) - tax_rate)
        metrics.extend(
            (
                _metric(
                    "operating_margin",
                    period,
                    operating_margin(operating_income, revenue),
                    "operating_income / revenue",
                    (fields["operating_income"], fields["revenue"]),
                ),
                _metric(
                    "normalized_tax_rate",
                    period,
                    tax_rate,
                    "income_tax_expense / income_before_tax",
                    (fields["income_tax_expense"], fields["income_before_tax"]),
                ),
                _metric(
                    "nopat",
                    period,
                    nopat,
                    "operating_income * (1 - normalized_tax_rate)",
                    (
                        fields["operating_income"],
                        fields["income_tax_expense"],
                        fields["income_before_tax"],
                    ),
                    unit="currency",
                ),
            )
        )
        if index == 0:
            continue
        previous = history.periods[index - 1]
        previous_revenue = previous.fact("revenue")
        if previous_revenue is None or not isinstance(previous_revenue.value, Decimal):
            missing.append(f"{period.fiscal_year}:prior_revenue")
            continue
        if previous_revenue.value <= _ZERO_TOLERANCE:
            issue_codes.append("METRIC_GROWTH_DENOMINATOR_UNSTABLE")
            continue
        growth = _metric(
            "revenue_growth",
            period,
            revenue_growth(revenue, previous_revenue.value),
            "revenue / prior_revenue - 1",
            (fields["revenue"], previous_revenue),
        )
        if not observed_reinvestment:
            metrics.append(growth)
            continue
        current_working_capital: Decimal | None
        previous_working_capital: Decimal | None
        if estimate is not None:
            previous_estimate = estimates[previous.fiscal_year]
            current_working_capital = estimate.operating_working_capital
            previous_working_capital = previous_estimate.operating_working_capital
            current_working_capital_facts = estimate.working_capital_facts
            previous_working_capital_facts = previous_estimate.working_capital_facts
            capex_facts = estimate.capex_facts
        else:
            working_capital_fields = (
                WORKING_CAPITAL_FIELDS if previous.working_capital is None else ()
            )
            previous_candidates = {
                name: previous.fact(name) for name in working_capital_fields
            }
            absent_previous = tuple(
                name for name, fact in previous_candidates.items() if fact is None
            )
            if absent_previous:
                missing.extend(
                    f"{period.fiscal_year}:prior_{name}" for name in absent_previous
                )
                continue
            previous_fields = {
                name: fact
                for name, fact in previous_candidates.items()
                if fact is not None
            }
            previous_values = {
                name: fact.value
                for name, fact in previous_fields.items()
                if isinstance(fact.value, Decimal)
            }
            if len(previous_values) != len(previous_fields):
                issue_codes.append("METRIC_NON_NUMERIC_VALUE")
                continue
            current_working_capital = (
                period.working_capital.value
                if period.working_capital is not None
                else (
                    values["operating_current_receivables"]
                    + values["inventory"]
                    + values["contract_assets"]
                    - values["operating_current_payables"]
                    - values["accrued_operating_liabilities"]
                    - values["deferred_revenue"]
                )
            )
            previous_working_capital = (
                previous.working_capital.value
                if previous.working_capital is not None
                else (
                    previous_values["operating_current_receivables"]
                    + previous_values["inventory"]
                    + previous_values["contract_assets"]
                    - previous_values["operating_current_payables"]
                    - previous_values["accrued_operating_liabilities"]
                    - previous_values["deferred_revenue"]
                )
            )
            if current_working_capital is None or previous_working_capital is None:
                issue_codes.append("WORKING_CAPITAL_ESTIMATE_UNAVAILABLE")
                continue
            current_working_capital_facts = (
                period.working_capital.source_facts
                if period.working_capital is not None
                else tuple(fields[field] for field in WORKING_CAPITAL_FIELDS)
            )
            previous_working_capital_facts = (
                previous.working_capital.source_facts
                if previous.working_capital is not None
                else tuple(previous_fields[field] for field in WORKING_CAPITAL_FIELDS)
            )
            capex_facts = (fields["capital_expenditure"],)
        delta_working_capital = current_working_capital - previous_working_capital
        capex = values["capital_expenditure"]
        depreciation = values["depreciation_and_amortization"]
        if abs(nopat) <= _ZERO_TOLERANCE:
            issue_codes.append("METRIC_REINVESTMENT_DENOMINATOR_UNSTABLE")
            continue
        net_reinvestment = capex - depreciation + delta_working_capital
        realized_fact_candidates = (
            fields["operating_income"],
            fields["income_tax_expense"],
            fields["income_before_tax"],
            *capex_facts,
            fields["depreciation_and_amortization"],
            *current_working_capital_facts,
            *previous_working_capital_facts,
        )
        realized_facts = realized_fact_candidates
        metrics.extend(
            (
                growth,
                _metric(
                    "delta_operating_working_capital",
                    period,
                    delta_working_capital,
                    "operating_working_capital - prior_operating_working_capital",
                    (
                        *current_working_capital_facts,
                        *previous_working_capital_facts,
                    ),
                    unit="currency",
                ),
                _metric(
                    "reinvestment_rate",
                    period,
                    net_reinvestment / nopat,
                    (
                        "(capital_expenditure - depreciation_and_amortization + "
                        "delta_operating_working_capital) / nopat"
                    ),
                    (
                        *capex_facts,
                        fields["depreciation_and_amortization"],
                        *current_working_capital_facts,
                        fields["operating_income"],
                        fields["income_tax_expense"],
                        fields["income_before_tax"],
                        *previous_working_capital_facts,
                    ),
                ),
                _metric(
                    "realized_fcff",
                    period,
                    nopat - net_reinvestment,
                    "nopat - (capital_expenditure - depreciation_and_amortization + delta_operating_working_capital)",
                    realized_facts,
                    unit="currency",
                ),
            )
        )
    if missing:
        issue_codes.append("METRIC_REQUIRED_FIELDS_MISSING")
    status = QualityStatus.PROVISIONAL
    if any(
        code.endswith("UNSTABLE") or code == "METRIC_NON_NUMERIC_VALUE"
        for code in issue_codes
    ):
        status = QualityStatus.ABSTAIN
    return HistoricalMetricsV1(
        profile_id=history.requirements_profile_id,
        profile_digest=history.requirements_profile_digest,
        metrics=tuple(metrics),
        quality_status=status,
        issue_codes=tuple(dict.fromkeys(issue_codes)),
        missing_evidence=tuple(sorted(set(missing))),
        working_capital_assessments=history.working_capital_assessments,
    )


def _latest_fact(
    facts: Iterable[CanonicalFactV1], field: str
) -> CanonicalFactV1 | None:
    matches = tuple(
        fact
        for fact in facts
        if fact.normalized_field == field
        and fact.quality is QualityStatus.VERIFIED
        and isinstance(fact.value, Decimal)
        and fact.context.period_type.value == "instant"
        and fact.instant is not None
    )
    if not matches:
        return None
    latest_period = max(
        instant for fact in matches if (instant := fact.instant) is not None
    )
    period_matches = tuple(fact for fact in matches if fact.instant == latest_period)
    latest_available = max(fact.available_at for fact in period_matches)
    latest = tuple(
        fact for fact in period_matches if fact.available_at == latest_available
    )
    if len({(fact.value, fact.period_end, fact.instant) for fact in latest}) != 1:
        raise PreparationError("CAPITAL_FACT_CONFLICT", f"conflicting {field} facts")
    return min(latest, key=lambda fact: fact.fact_id)


_BRIDGE_MOVEMENT_BY_ROLE: dict[str, BridgeMovement] = {
    "cash_and_equivalents": "add",
    "non_operating_assets": "add",
    "current_interest_bearing_debt": "subtract",
    "long_term_interest_bearing_debt": "subtract",
    "convertible_instruments": "subtract",
    "current_operating_lease_liabilities": "memo",
    "long_term_operating_lease_liabilities": "memo",
    "current_finance_lease_liabilities": "subtract",
    "long_term_finance_lease_liabilities": "subtract",
    "preferred_claims": "subtract",
    "noncontrolling_interests": "subtract",
    "common_shares_outstanding": "denominator",
    "other_share_classes": "denominator",
    "equity_award_quantity": "memo",
    "equity_award_unrecognized_compensation": "memo",
    "equity_award_exercise_price": "memo",
    "equity_award_inventory": "memo",
    "valuation_date_common_share_quote": "memo",
}

_BRIDGE_CALCULATION_PATH_BY_ROLE = {
    "cash_and_equivalents": "assumptions.capital_bridge.cash",
    "non_operating_assets": "assumptions.capital_bridge.non_operating_assets",
    "current_interest_bearing_debt": "assumptions.capital_bridge.debt",
    "long_term_interest_bearing_debt": "assumptions.capital_bridge.debt",
    "convertible_instruments": "assumptions.capital_bridge.debt",
    "current_finance_lease_liabilities": "assumptions.capital_bridge.lease_liabilities",
    "long_term_finance_lease_liabilities": "assumptions.capital_bridge.lease_liabilities",
    "preferred_claims": "assumptions.capital_bridge.preferred_stock",
    "noncontrolling_interests": "assumptions.capital_bridge.non_controlling_interest",
    "common_shares_outstanding": "assumptions.capital_bridge.diluted_shares",
    "other_share_classes": "assumptions.capital_bridge.diluted_shares",
    "equity_award_quantity": "assumptions.capital_bridge.diluted_shares",
    "equity_award_unrecognized_compensation": "assumptions.capital_bridge.diluted_shares",
    "equity_award_exercise_price": "assumptions.capital_bridge.diluted_shares",
    "equity_award_inventory": "assumptions.capital_bridge.diluted_shares",
    "valuation_date_common_share_quote": "assumptions.capital_bridge.diluted_shares",
}


def _bridge_fact_witness(
    fact: CanonicalFactV1,
    *,
    candidate_status: Literal["selected", "rejected", "conflicting"],
    rejection_reason: str | None = None,
) -> BridgeSourceWitnessV1:
    return BridgeSourceWitnessV1(
        source_kind="filing",
        source_id=fact.accession_number or fact.source.source_url,
        source_uri=fact.source.source_url,
        content_hash=fact.source.content_hash,
        fact_id=fact.fact_id,
        accession_number=fact.accession_number or fact.source.accession_number,
        concept=fact.concept,
        normalized_field=fact.normalized_field,
        mapping_decision_id=fact.mapping_decision_id,
        mapping_confidence=fact.mapping_confidence,
        selection_reason=fact.selection_reason,
        point_in_time_policy=fact.point_in_time_policy,
        issuer_id=fact.issuer_id,
        security_id=fact.security_id,
        period_type=fact.context.period_type.value,
        period_start=fact.period_start,
        period_end=fact.period_end,
        instant=fact.instant,
        unit=fact.unit,
        currency=fact.currency,
        scale=fact.scale,
        dimensions=tuple(
            BridgeDimensionV1(
                name=(
                    dimension["name"] if isinstance(dimension, dict) else dimension.name
                ),
                member=(
                    dimension["member"]
                    if isinstance(dimension, dict)
                    else dimension.member
                ),
            )
            for dimension in fact.context.dimensions
        ),
        available_at=fact.available_at,
        captured_at=fact.captured_at,
        filed_at=fact.filed_at or fact.source.filed_at,
        parser_version=fact.source.parser_version,
        taxonomy_version=fact.taxonomy_version,
        value=fact.value if isinstance(fact.value, Decimal) else None,
        candidate_status=candidate_status,
        rejection_reason=rejection_reason,
    )


def _bridge_source_rejection(
    fact: CanonicalFactV1, *, snapshot: SourceSnapshotV1
) -> str:
    if fact.issuer_id != snapshot.identity.issuer_id:
        return "FACT_ISSUER_MISMATCH"
    if fact.security_id not in {None, snapshot.identity.security_id}:
        return "FACT_SECURITY_MISMATCH"
    if fact.source.content_hash not in {
        source.content_hash for source in snapshot.source_records
    }:
        return "FACT_SOURCE_NOT_IN_SNAPSHOT"
    if fact.available_at > snapshot.valuation_timestamp:
        return "FACT_AFTER_AVAILABILITY_CUTOFF"
    if fact.quality is not QualityStatus.VERIFIED:
        return "FACT_QUALITY_NOT_VERIFIED"
    if not isinstance(fact.value, Decimal):
        return "FACT_VALUE_NOT_NUMERIC"
    return "FACT_NOT_SELECTED_BY_REQUIREMENTS_PROFILE"


def _bridge_assumption(
    path: str | None,
    evidence: tuple[AssumptionEvidenceV1, ...],
    *,
    role: str,
    fact_ids: tuple[str, ...],
    source_refs: tuple[str, ...],
    as_of: datetime,
) -> BridgeAssumptionV1 | None:
    if role in {
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
    }:
        related = tuple(
            sorted(
                {
                    fact_id
                    for item in evidence
                    if item.path == "assumptions.capital_bridge.lease_liabilities"
                    for fact_id in item.fact_ids
                }
            )
        )
        return BridgeAssumptionV1(
            assumption_path="policy.lease-treatment-v1",
            method="approved_policy",
            transform_id="lease-treatment-v1",
            expression=(
                "operating lease expense remains in operating cash flow; do not "
                "deduct operating lease liabilities again as debt"
            ),
            fact_ids=tuple(sorted(set((*fact_ids, *related)))),
            source_refs=tuple(sorted(set(source_refs))),
            policy_version="lease-treatment-v1",
            as_of=as_of,
        )
    if path is None:
        return None
    matches = tuple(item for item in evidence if item.path == path)
    if len(matches) != 1:
        return None
    item = matches[0]
    provenance = item.manual_provenance
    return BridgeAssumptionV1(
        assumption_path=item.path,
        method=item.method,
        transform_id=item.policy_version,
        expression=item.formula,
        fact_ids=item.fact_ids,
        source_refs=item.source_refs,
        policy_version=item.policy_version,
        as_of=item.as_of,
        manual_author=provenance.author if provenance else None,
        manual_reason=provenance.reason if provenance else None,
        manual_modified_at=provenance.modified_at if provenance else None,
    )


def _issuer_share_claims_bridge_role(
    *,
    dilution: EquityDilutionEvidence | None,
    snapshot: SourceSnapshotV1,
    selected_facts: dict[str, CanonicalFactV1],
    source_records: dict[str, SourceRecordV1],
) -> CapitalBridgeRoleV1:
    if not isinstance(dilution, EquityDilutionEvidenceV3):
        return CapitalBridgeRoleV1(
            role=ISSUER_WIDE_SHARE_CLAIMS_ROLE,
            calculation_path="assumptions.capital_bridge.diluted_shares",
            movement="memo",
            status="missing",
            issue_codes=("ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",),
        )
    coverage = dilution.issuer_wide_share_claims_coverage

    fact_ids = tuple(
        sorted(
            {
                reference.fact_id
                for category in coverage.categories
                for reference in category.fact_refs
            }
        )
    )
    witnesses = [
        _bridge_fact_witness(selected_facts[fact_id], candidate_status="selected")
        for fact_id in fact_ids
        if fact_id in selected_facts
    ]
    for source_ref in coverage.source_refs:
        record = source_records.get(source_ref.content_hash)
        if record is None:
            continue
        witnesses.append(
            BridgeSourceWitnessV1(
                source_kind="filing",
                source_id=record.source_id,
                source_uri=record.uri,
                content_hash=record.content_hash,
                accession_number=record.accession_number,
                issuer_id=snapshot.identity.issuer_id,
                security_id=snapshot.identity.security_id,
                period_type="observation",
                unit="evidence",
                currency=snapshot.identity.currency,
                available_at=record.available_at,
                captured_at=record.captured_at,
                filed_at=record.filed_at or record.publication_at,
                parser_version=record.parser_version,
                source_version=record.taxonomy_manifest_id,
                selection_reason=(
                    "retained original used by issuer-wide share-claims coverage"
                ),
            )
        )
    unsupported = coverage.unsupported_present_categories
    status: BridgeEvidenceStatus = (
        "missing"
        if coverage.coverage_status == "partial"
        else "unsupported"
        if unsupported
        else "present"
    )
    source_refs = tuple(
        sorted(
            {
                *(item.content_hash for item in coverage.source_refs),
                dilution.digest,
            }
        )
    )
    assumption = BridgeAssumptionV1(
        assumption_path="issuer-wide-share-claims-coverage-v1",
        method="approved_source",
        transform_id=coverage.protocol,
        expression=(
            "source-bound all-holder share-claims coverage at the common-share "
            "measurement instant"
        ),
        fact_ids=fact_ids,
        source_refs=source_refs,
        policy_version=coverage.protocol,
        as_of=snapshot.valuation_timestamp,
    )
    return CapitalBridgeRoleV1(
        role=ISSUER_WIDE_SHARE_CLAIMS_ROLE,
        calculation_path="assumptions.capital_bridge.diluted_shares",
        movement="memo",
        status=status,
        fact_candidates=tuple(witnesses),
        assumption=assumption,
        issue_codes=(
            ("ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING",)
            if status == "missing"
            else ("ISSUER_WIDE_SHARE_CLAIMS_TREATMENT_UNSUPPORTED",)
            if status == "unsupported"
            else ()
        ),
    )


def _build_capital_bridge_evidence(
    *,
    preparation: AutomaticValuationPreparationV1,
    facts: tuple[CanonicalFactV1, ...],
    snapshot: SourceSnapshotV1,
    data_release_manifest_digest: str,
    dilution: EquityDilutionEvidence | None,
) -> CapitalBridgeEvidenceV1:
    profile = valuation_requirements_profile(preparation.model_id)
    selection = select_released_facts(
        facts,
        profile=profile,
        snapshot=snapshot,
        valuation_timestamp=snapshot.valuation_timestamp,
    )
    selected_by_id = {fact.fact_id: fact for fact in selection.facts}
    assumption_evidence = preparation.assumptions_evidence
    fields = tuple(profile.point_in_time_fact_fields)
    award_fields = tuple(
        field for field in profile.supporting_fact_fields if field in AWARD_FACT_FIELDS
    )
    all_roles = (
        *fields,
        *award_fields,
        "equity_award_inventory",
        ISSUER_WIDE_SHARE_CLAIMS_ROLE,
        "valuation_date_common_share_quote",
    )
    required_roles = tuple(
        role for role in FCFF_EQUITY_BRIDGE_REQUIRED_ROLES if role in all_roles
    )
    supporting_roles = tuple(role for role in all_roles if role not in required_roles)
    rows: list[CapitalBridgeRoleV1] = []
    source_hashes = {record.content_hash: record for record in snapshot.source_records}
    applicable_award_fields = (
        {fact.normalized_field for fact in dilution.facts}
        if dilution is not None
        else set()
    )
    role_facts = {
        role: tuple(
            selected_by_id[fact.fact_id]
            for fact in facts
            if fact.normalized_field == role and fact.fact_id in selected_by_id
        )
        for role in (*fields, *award_fields)
        if role
        not in {
            "current_operating_lease_liabilities",
            "long_term_operating_lease_liabilities",
        }
    }
    overlaps = capital_role_overlap_pairs(role_facts)
    role_rejections = {
        role: code
        for code in ("CAPITAL_FACT_UNIT_MISMATCH", "CAPITAL_FACT_SIGN_INVALID")
        if code in preparation.issue_codes
        for role in preparation.missing_evidence
    }
    if "DILUTION_SHARE_PERIOD_MISMATCH" in preparation.issue_codes:
        role_rejections.update(
            {
                "common_shares_outstanding": "DILUTION_SHARE_PERIOD_MISMATCH",
                "other_share_classes": "DILUTION_SHARE_PERIOD_MISMATCH",
            }
        )

    for role in (*fields, *award_fields):
        if (
            role in award_fields
            and dilution is not None
            and dilution.inventory.complete_inventory
            and role not in applicable_award_fields
        ):
            coverage_sources = tuple(
                source_hashes[content_hash]
                for content_hash in dilution.inventory.coverage_evidence.source_refs
                if content_hash in source_hashes
            )
            witnesses = tuple(
                BridgeSourceWitnessV1(
                    source_kind="filing",
                    source_id=record.source_id,
                    source_uri=record.uri,
                    content_hash=record.content_hash,
                    accession_number=record.accession_number,
                    issuer_id=snapshot.identity.issuer_id,
                    security_id=snapshot.identity.security_id,
                    period_type="observation",
                    unit="evidence",
                    currency=snapshot.identity.currency,
                    available_at=record.available_at,
                    captured_at=record.captured_at,
                    filed_at=record.filed_at or record.publication_at,
                    parser_version=record.parser_version,
                    source_version=record.taxonomy_manifest_id,
                    terms_reference=record.terms_reference,
                )
                for record in coverage_sources
            )
            rows.append(
                CapitalBridgeRoleV1(
                    role=role,
                    calculation_path="assumptions.capital_bridge.diluted_shares",
                    movement="memo",
                    status="not_applicable",
                    fact_candidates=witnesses,
                    assumption=BridgeAssumptionV1(
                        assumption_path="EquityAwardInventoryV1",
                        method="approved_policy",
                        transform_id="equity-award-inventory-v1",
                        expression=(
                            f"complete admitted award inventory contains no {role} "
                            "role for the selected instrument types"
                        ),
                        fact_ids=tuple(fact.fact_id for fact in dilution.facts),
                        source_refs=tuple(
                            sorted(dilution.inventory.coverage_evidence.source_refs)
                        ),
                        policy_version=dilution.policy.policy_version,
                        as_of=snapshot.valuation_timestamp,
                    ),
                    issue_codes=("AWARD_ROLE_NOT_APPLICABLE",),
                )
            )
            continue
        candidates = tuple(
            sorted(
                (fact for fact in facts if fact.normalized_field == role),
                key=lambda fact: fact.fact_id,
            )
        )
        selected_candidates = tuple(
            selected_by_id[fact.fact_id]
            for fact in candidates
            if fact.fact_id in selected_by_id
        )
        issue_codes: tuple[str, ...] = ()
        chosen: CanonicalFactV1 | None = None
        conflict = False
        preparation_rejection = role_rejections.get(role)
        if selected_candidates and preparation_rejection is not None:
            issue_codes = (preparation_rejection,)
        elif selected_candidates:
            if role in overlaps:
                conflict = True
                issue_codes = ("CAPITAL_BRIDGE_ROLE_OVERLAP",)
            else:
                try:
                    chosen = _latest_fact(selected_candidates, role)
                except PreparationError as error:
                    conflict = error.code == "CAPITAL_FACT_CONFLICT"
                    issue_codes = (error.code,)
        candidate_witnesses: list[BridgeSourceWitnessV1] = []
        for fact in candidates:
            if preparation_rejection is not None:
                candidate_witnesses.append(
                    _bridge_fact_witness(
                        fact,
                        candidate_status="rejected",
                        rejection_reason=preparation_rejection,
                    )
                )
            elif conflict:
                candidate_witnesses.append(
                    _bridge_fact_witness(
                        fact,
                        candidate_status="conflicting",
                        rejection_reason=(
                            "CAPITAL_BRIDGE_ROLE_OVERLAP"
                            if role in overlaps
                            else "CAPITAL_FACT_CONFLICT"
                        ),
                    )
                )
            elif chosen is not None and fact.fact_id == chosen.fact_id:
                candidate_witnesses.append(
                    _bridge_fact_witness(fact, candidate_status="selected")
                )
            else:
                candidate_witnesses.append(
                    _bridge_fact_witness(
                        fact,
                        candidate_status="rejected",
                        rejection_reason=_bridge_source_rejection(
                            fact, snapshot=snapshot
                        )
                        if fact.fact_id not in selected_by_id
                        else "FACT_SUPERSEDED_BY_POINT_IN_TIME_SELECTION",
                    )
                )
        path = _BRIDGE_CALCULATION_PATH_BY_ROLE.get(role)
        source_ids = tuple(
            witness.fact_id
            for witness in candidate_witnesses
            if witness.candidate_status == "selected" and witness.fact_id
        )
        source_refs = tuple(
            witness.content_hash
            for witness in candidate_witnesses
            if witness.candidate_status == "selected"
        )
        as_of = (
            chosen.available_at if chosen is not None else snapshot.valuation_timestamp
        )
        if role in {
            "current_operating_lease_liabilities",
            "long_term_operating_lease_liabilities",
        }:
            operating_lease_costs = tuple(
                fact
                for fact in selection.facts
                if fact.normalized_field == "operating_lease_cost"
            )
            source_ids = tuple(
                sorted(
                    set(source_ids).union(
                        fact.fact_id for fact in operating_lease_costs
                    )
                )
            )
            source_refs = tuple(
                sorted(
                    set(
                        (
                            *source_refs,
                            *(
                                fact.source.content_hash
                                for fact in operating_lease_costs
                            ),
                        )
                    )
                )
            )
            if operating_lease_costs:
                as_of = max(
                    as_of, *(fact.available_at for fact in operating_lease_costs)
                )
        assumption = _bridge_assumption(
            path,
            assumption_evidence,
            role=role,
            fact_ids=source_ids,
            source_refs=source_refs,
            as_of=as_of,
        )
        if conflict:
            status: BridgeEvidenceStatus = "conflict"
        elif chosen is not None:
            status = "present"
        elif candidates:
            status = "refused"
            issue_codes = issue_codes or ("CAPITAL_FACT_NOT_ADMITTED",)
        else:
            status = "missing"
            issue_codes = ("CAPITAL_FACT_MISSING",)
        chosen_value: Decimal | None = None
        if chosen is not None:
            if not isinstance(chosen.value, Decimal) or not chosen.value.is_finite():
                raise PreparationError(
                    "CAPITAL_FACT_VALUE_INVALID",
                    f"{role} requires a finite numeric source value",
                    missing=(role,),
                )
            chosen_value = chosen.value
        rows.append(
            CapitalBridgeRoleV1(
                role=role,
                calculation_path=path,
                movement=_BRIDGE_MOVEMENT_BY_ROLE[role],
                status=status,
                value=chosen_value,
                unit=chosen.unit if chosen is not None else None,
                currency=chosen.currency if chosen is not None else None,
                fact_candidates=tuple(candidate_witnesses),
                assumption=assumption,
                issue_codes=issue_codes,
            )
        )

    inventory_refs: list[BridgeSourceWitnessV1] = []
    if dilution is not None:
        for content_hash in dilution.inventory.coverage_evidence.source_refs:
            record = source_hashes.get(content_hash)
            if record is None:
                continue
            inventory_refs.append(
                BridgeSourceWitnessV1(
                    source_kind="filing",
                    source_id=record.source_id,
                    source_uri=record.uri,
                    content_hash=record.content_hash,
                    accession_number=record.accession_number,
                    issuer_id=snapshot.identity.issuer_id,
                    security_id=snapshot.identity.security_id,
                    period_type="observation",
                    unit="evidence",
                    currency=snapshot.identity.currency,
                    available_at=record.available_at,
                    captured_at=record.captured_at,
                    filed_at=record.filed_at or record.publication_at,
                    parser_version=record.parser_version,
                    source_version=record.taxonomy_manifest_id,
                    terms_reference=record.terms_reference,
                )
            )
        for fact in dilution.facts:
            inventory_refs.append(
                _bridge_fact_witness(fact, candidate_status="selected")
            )
    conditional_inventory = preparation.conditional_capital is not None
    award_overlap = set(overlaps).intersection(award_fields)
    inventory_status: BridgeEvidenceStatus = (
        "refused"
        if "DILUTION_SHARE_PERIOD_MISMATCH" in preparation.issue_codes
        else "conflict"
        if award_overlap
        else "unsupported"
        if conditional_inventory
        else "present"
        if dilution is not None and dilution.inventory.complete_inventory
        else "missing"
    )
    rows.append(
        CapitalBridgeRoleV1(
            role="equity_award_inventory",
            calculation_path="assumptions.capital_bridge.diluted_shares",
            movement="memo",
            status=inventory_status,
            fact_candidates=tuple(inventory_refs),
            assumption=_bridge_assumption(
                "assumptions.capital_bridge.diluted_shares",
                assumption_evidence,
                role="equity_award_inventory",
                fact_ids=tuple(
                    witness.fact_id
                    for witness in inventory_refs
                    if witness.fact_id is not None
                ),
                source_refs=tuple(witness.content_hash for witness in inventory_refs),
                as_of=snapshot.valuation_timestamp,
            ),
            issue_codes=(
                ("DILUTION_SHARE_PERIOD_MISMATCH",)
                if "DILUTION_SHARE_PERIOD_MISMATCH" in preparation.issue_codes
                else ("CAPITAL_BRIDGE_ROLE_OVERLAP",)
                if award_overlap
                else ("CONDITIONAL_CAPITAL_HYPOTHESES",)
                if conditional_inventory
                else (("EQUITY_AWARD_INVENTORY_MISSING",) if dilution is None else ())
            ),
        )
    )
    rows.append(
        _issuer_share_claims_bridge_role(
            dilution=dilution,
            snapshot=snapshot,
            selected_facts=selected_by_id,
            source_records=source_hashes,
        )
    )
    quote = dilution.quote if dilution is not None else preparation.conditional_quote
    quote_not_applicable = (
        dilution is not None and not dilution.inventory.instruments and quote is None
    )
    quote_assumption = (
        BridgeAssumptionV1(
            assumption_path="policy.empty-award-inventory-no-quote-v1",
            method="approved_policy",
            transform_id="empty-award-inventory-no-quote-v1",
            expression=(
                "a source-reviewed complete empty award inventory contributes no "
                "treasury-stock shares, so no valuation quote is required"
            ),
            source_refs=tuple(
                sorted(
                    {
                        *(dilution.inventory.coverage_evidence.source_refs),
                        *(
                            (dilution.empty_award_coverage_ref.content_hash,)
                            if dilution.empty_award_coverage_ref is not None
                            else ()
                        ),
                    }
                )
            ),
            policy_version="empty-award-inventory-no-quote-v1",
            as_of=snapshot.valuation_timestamp,
        )
        if quote_not_applicable and dilution is not None
        else None
    )
    quote_witness = (
        BridgeSourceWitnessV1(
            source_kind="market",
            source_id=quote.source_id,
            source_uri=quote.source_uri,
            content_hash=quote.content_hash,
            issuer_id=quote.issuer_id,
            security_id=quote.security_id,
            period_type="observation",
            period_end=quote.as_of.date(),
            unit=f"{quote.currency}/share",
            currency=quote.currency,
            available_at=quote.available_at,
            captured_at=quote.captured_at,
            source_version=quote.source_version,
            terms_reference=quote.terms_reference,
            value=quote.price,
        )
        if quote is not None
        else None
    )
    rows.append(
        CapitalBridgeRoleV1(
            role="valuation_date_common_share_quote",
            calculation_path="assumptions.capital_bridge.diluted_shares",
            movement="memo",
            status=(
                "present"
                if quote_witness is not None
                else "not_applicable"
                if quote_not_applicable
                else "missing"
            ),
            value=quote.price if quote is not None else None,
            unit=f"{quote.currency}/share" if quote is not None else None,
            currency=quote.currency if quote is not None else None,
            fact_candidates=(quote_witness,) if quote_witness else (),
            assumption=quote_assumption
            or _bridge_assumption(
                "assumptions.capital_bridge.diluted_shares",
                assumption_evidence,
                role="valuation_date_common_share_quote",
                fact_ids=(),
                source_refs=(quote.content_hash,) if quote is not None else (),
                as_of=quote.as_of
                if quote is not None
                else snapshot.valuation_timestamp,
            ),
            issue_codes=(
                ()
                if quote is not None
                else ("AWARD_INVENTORY_EMPTY_QUOTE_NOT_REQUIRED",)
                if quote_not_applicable
                else ("VALUATION_DATE_QUOTE_MISSING",)
            ),
        )
    )

    bridge_status = bridge_status_for_roles(required_roles, tuple(rows))
    supporting_status = bridge_status_for_roles(supporting_roles, tuple(rows))
    required_rows = tuple(row for row in rows if row.role in required_roles)
    supporting_rows = tuple(row for row in rows if row.role in supporting_roles)
    issue_codes = tuple(
        sorted({code for row in required_rows for code in row.issue_codes})
    )
    supporting_issue_codes = tuple(
        sorted({code for row in supporting_rows for code in row.issue_codes})
    )
    missing_evidence = tuple(
        sorted(
            row.role
            for row in required_rows
            if row.status not in {"present", "not_applicable"}
        )
    )
    supporting_missing_evidence = tuple(
        sorted(
            row.role
            for row in supporting_rows
            if row.status not in {"present", "not_applicable"}
        )
    )
    return CapitalBridgeEvidenceV1.create(
        status=bridge_status,
        valuation_eligibility="not_evaluated",
        issuer_id=snapshot.identity.issuer_id,
        security_id=snapshot.identity.security_id,
        currency=snapshot.identity.currency,
        model_id=preparation.model_id,
        model_version=preparation.model_version,
        profile_id=profile.profile_id,
        profile_digest=profile.digest,
        preparation_profile_id=preparation.profile_id,
        preparation_profile_digest=preparation.profile_digest,
        snapshot_id=snapshot.snapshot_id,
        snapshot_manifest_digest=snapshot.manifest_digest,
        data_release_manifest_digest=data_release_manifest_digest,
        valuation_timestamp=snapshot.valuation_timestamp,
        required_roles=required_roles,
        supporting_roles=supporting_roles,
        roles=tuple(sorted(rows, key=lambda item: item.role)),
        supporting_status=supporting_status,
        supporting_issue_codes=supporting_issue_codes,
        supporting_missing_evidence=supporting_missing_evidence,
        issue_codes=issue_codes,
        missing_evidence=missing_evidence,
        input_digest=None,
    )


def _bind_bridge_evidence_to_preparation(
    preparation: AutomaticValuationPreparationV1,
    *,
    facts: tuple[CanonicalFactV1, ...],
    snapshot: SourceSnapshotV1,
    data_release_manifest_digest: str,
    dilution: EquityDilutionEvidence | None,
) -> AutomaticValuationPreparationV1:
    bridge = _build_capital_bridge_evidence(
        preparation=preparation,
        facts=facts,
        snapshot=snapshot,
        data_release_manifest_digest=data_release_manifest_digest,
        dilution=dilution,
    )
    input_value = preparation.input
    scenario_policy = None
    if (
        input_value is not None
        and input_value.quality.status is QualityStatus.PROVISIONAL
        and bridge.only_missing_issuer_wide_share_claims
        and "HISTORY_THRESHOLD_UNVALIDATED" in input_value.quality.issue_codes
        and not any(
            item.path == "assumptions.capital_bridge.diluted_shares"
            for item in input_value.uncertainty.sensitivity
        )
    ):
        common_shares = next(
            row for row in bridge.roles if row.role == "common_shares_outstanding"
        )
        if (
            common_shares.status != "present"
            or common_shares.value is None
            or len(common_shares.fact_candidates) != 1
        ):
            raise PreparationError(
                "SHARE_SCENARIO_BASIC_DENOMINATOR_UNAVAILABLE",
                "a numeric share scenario requires one selected basic-share fact",
                missing=("common_shares_outstanding",),
            )
        common_share_fact = common_shares.fact_candidates[0]
        if common_share_fact.fact_id is None:
            raise PreparationError(
                "SHARE_SCENARIO_BASIC_DENOMINATOR_UNAVAILABLE",
                "a numeric share scenario requires an identified selected common-share fact",
                missing=("common_shares_outstanding",),
            )
        common_share_fact_id = common_share_fact.fact_id
        other_share_classes = next(
            row for row in bridge.roles if row.role == "other_share_classes"
        )
        if other_share_classes.status != "present" or other_share_classes.value is None:
            raise PreparationError(
                "SHARE_SCENARIO_OTHER_CLASS_INPUT_UNAVAILABLE",
                "a numeric share scenario requires a present and valued other-share-class role",
                missing=("other_share_classes",),
            )
        scenario_policy = ShareClaimScenarioPolicyV1.create(
            basic_share_count=common_shares.value,
            common_share_fact=common_share_fact,
            assumed_incremental_award_shares=preparation.equity_dilution.incremental_shares
            if preparation.equity_dilution is not None
            else Decimal("0"),
            assumed_other_share_class_shares=other_share_classes.value,
            other_share_class_source_digests=tuple(
                sorted(
                    candidate.content_hash
                    for row in bridge.roles
                    if row.role == "other_share_classes"
                    for candidate in row.fact_candidates
                )
            ),
            award_evidence_digest=preparation.equity_dilution.digest
            if preparation.equity_dilution is not None
            else None,
        )
        capital_assumptions = input_value.assumptions.capital_bridge
        if (
            capital_assumptions is None
            or capital_assumptions.diluted_shares
            != scenario_policy.scenario_share_count
        ):
            raise PreparationError(
                "SHARE_SCENARIO_CAPITAL_INPUT_UNAVAILABLE",
                "the share scenario must match the prepared basic shares and known award increments",
            )
        previous_dilution_evidence = next(
            (
                row
                for row in preparation.assumptions_evidence
                if row.path == "assumptions.capital_bridge.diluted_shares"
            ),
            None,
        )
        scenario_assumption = AssumptionEvidenceV1(
            path="assumptions.capital_bridge.diluted_shares",
            value=scenario_policy.scenario_share_count,
            method="approved_policy",
            formula="source-reported common shares plus admitted award increments and enumerated other share classes under a conditional scenario; see separate one-share sensitivity",
            fact_ids=(common_share_fact_id,),
            source_refs=tuple(
                sorted(
                    {
                        ref
                        for ref in (
                            scenario_policy.common_share_fact.content_hash,
                            scenario_policy.policy_digest,
                            scenario_policy.award_evidence_digest,
                            *scenario_policy.other_share_class_source_digests,
                            *(
                                previous_dilution_evidence.source_refs
                                if previous_dilution_evidence is not None
                                else ()
                            ),
                        )
                        if ref is not None
                    }
                )
            ),
            policy_version=(
                previous_dilution_evidence.policy_version
                if previous_dilution_evidence is not None
                else scenario_policy.policy_version
            ),
            as_of=input_value.valuation_context.valuation_timestamp,
            editable=False,
        )
        assumption_evidence = tuple(
            row
            for row in preparation.assumptions_evidence
            if row.path != "assumptions.capital_bridge.diluted_shares"
        ) + (scenario_assumption,)
        sensitivity_input = SensitivityInputV1(
            path="assumptions.capital_bridge.diluted_shares",
            values=(
                scenario_policy.scenario_share_count,
                scenario_policy.scenario_share_count + Decimal("1"),
            ),
        )
        existing_uncertainty = input_value.uncertainty
        if existing_uncertainty.mode == "none":
            updated_uncertainty = UncertaintyV1(
                mode="scenarios",
                sensitivity=(sensitivity_input,),
            )
        else:
            updated_uncertainty = existing_uncertainty.model_copy(
                update={
                    "sensitivity": (
                        *existing_uncertainty.sensitivity,
                        sensitivity_input,
                    )
                }
            )
        input_value = input_value.model_copy(
            update={"uncertainty": updated_uncertainty, "input_digest": None}
        ).with_digest()
    if input_value is preparation.input and scenario_policy is None:
        return _bind_prepared_bridge(preparation, bridge)
    return _bind_prepared_bridge(
        preparation,
        bridge,
        input_value=input_value,
        share_claims_scenario_policy=scenario_policy,
        assumptions_evidence=assumption_evidence,
    )


def _bind_prepared_bridge(
    preparation: AutomaticValuationPreparationV1,
    bridge: CapitalBridgeEvidenceV1,
    *,
    input_value: ValuationInputV1 | None = None,
    share_claims_scenario_policy: ShareClaimScenarioPolicyV1 | None = None,
    assumptions_evidence: tuple[AssumptionEvidenceV1, ...] | None = None,
) -> AutomaticValuationPreparationV1:
    caller_supplied_input = input_value is not None
    input_value = input_value or preparation.input
    if input_value is not None:
        trace = input_value.assumptions.trace
        if trace is None:
            raise PreparationError(
                "CAPITAL_BRIDGE_TRACE_MISSING",
                "prepared valuation input must contain an assumption trace",
            )
        bridge_ref = f"equity-bridge.v1:{bridge.evidence_digest}"
        previous = preparation.capital_bridge_evidence
        previous_ref = (
            f"equity-bridge.v1:{previous.evidence_digest}" if previous else None
        )
        source_refs = tuple(
            sorted(
                {ref for ref in trace.source_refs if ref != previous_ref} | {bridge_ref}
            )
        )
        assumptions = input_value.assumptions.model_copy(
            update={"trace": trace.model_copy(update={"source_refs": source_refs})}
        )
        input_value = input_value.model_copy(
            update={"assumptions": assumptions, "input_digest": None}
        ).with_digest()
        bridge = CapitalBridgeEvidenceV1.model_validate(
            {
                **bridge.model_dump(mode="python"),
                "input_digest": input_value.input_digest,
            }
        )
    bound_scenario_policy = (
        share_claims_scenario_policy
        if share_claims_scenario_policy is not None
        else preparation.share_claims_scenario_policy
    )
    if (
        share_claims_scenario_policy is None
        and bound_scenario_policy is not None
        and (caller_supplied_input or not bridge.only_missing_issuer_wide_share_claims)
    ):
        bound_scenario_policy = None
    payload = {
        **preparation.model_dump(mode="python", exclude={"preparation_digest"}),
        "input": input_value,
        "share_claims_scenario_policy": bound_scenario_policy,
        "assumptions_evidence": assumptions_evidence
        if assumptions_evidence is not None
        else preparation.assumptions_evidence,
        "capital_bridge_evidence": bridge,
    }
    return AutomaticValuationPreparationV1.model_validate(
        {**payload, "preparation_digest": sha256_digest(payload)}
    )


def assess_prepared_valuation(
    preparation: AutomaticValuationPreparationV1,
    *,
    model: ModelSpecV1,
    facts: tuple[CanonicalFactV1, ...],
    release_issue_codes: tuple[str, ...] = (),
) -> AutomaticValuationPreparationV1:
    """Bind the installed model's assessment to the exact prepared input."""
    value, bridge = preparation.input, preparation.capital_bridge_evidence
    if value is None or bridge is None:
        return preparation
    if (model.model_id, model.model_version) != (value.model_id, value.model_version):
        raise PreparationError(
            "MODEL_MISMATCH", "eligibility requires the prepared model version"
        )
    requirements_profile = valuation_requirements_profile(model.model_id)
    if (
        value.valuation_context.coverage_profile == requirements_profile.profile_id
        and value.valuation_context.coverage_profile != model.profile_id
    ):
        # Automatic preparation records its role-selection profile in this field.
        # Eligibility requires the installed model's broader support profile.
        # Rebind only this exact known profile pair; unknown caller profiles remain
        # unsupported by evaluate_eligibility below.
        context = value.valuation_context.model_copy(
            update={"coverage_profile": model.profile_id}
        )
        value = value.model_copy(
            update={"valuation_context": context, "input_digest": None}
        ).with_digest()
        bridge = rebind_capital_bridge_evidence(bridge, value)
        assert bridge is not None
        payload = {
            **preparation.model_dump(mode="python", exclude={"preparation_digest"}),
            "input": value,
            "capital_bridge_evidence": bridge,
        }
        preparation = AutomaticValuationPreparationV1.model_validate(
            {**payload, "preparation_digest": sha256_digest(payload)}
        )
    available_fields = {
        fact.normalized_field
        for fact in facts
        if fact.fact_id in value.historical_facts
    } | {
        item.path.removeprefix("assumptions.capital_bridge.")
        for item in preparation.assumptions_evidence
        if item.path.startswith("assumptions.capital_bridge.")
        and (item.fact_ids or item.source_refs)
    }
    report = evaluate_eligibility(
        request=value,
        model=model,
        available_fields=available_fields,
        quality=value.quality,
    ).report
    if release_issue_codes:
        report = EligibilityReportV1(
            contract_version="fundamental.v1",
            status=QualityStatus.UNSUPPORTED,
            candidates=(model.model_id,),
            issue_codes=release_issue_codes,
            rationale="the installed model release is unavailable",
        )
    elif (
        report.status is QualityStatus.VERIFIED
        and value.quality.status is not QualityStatus.VERIFIED
    ):
        report = EligibilityReportV1(
            contract_version="fundamental.v1",
            status=QualityStatus.ABSTAIN,
            candidates=(model.model_id,),
            issue_codes=("QUALITY_NOT_VERIFIED",),
            rationale="a verified per-share valuation requires verified input quality",
        )
    elif report.status is QualityStatus.VERIFIED and (
        bridge.status != "complete" or bridge.supporting_status != "complete"
    ):
        report = EligibilityReportV1(
            contract_version="fundamental.v1",
            status=QualityStatus.ABSTAIN,
            candidates=(model.model_id,),
            missing_fields=tuple(
                sorted(
                    set((*bridge.missing_evidence, *bridge.supporting_missing_evidence))
                )
            ),
            issue_codes=("CAPITAL_BRIDGE_INCOMPLETE",),
            rationale="capital evidence required by this input remains unresolved",
        )
    calculation_readiness = "refused"
    calculation_limitations: tuple[str, ...] = ()
    if report.status is QualityStatus.VERIFIED:
        calculation_readiness = "verified"
    elif (
        report.status is QualityStatus.ABSTAIN
        and report.issue_codes == ("INSUFFICIENT_QUALITY",)
        and value.quality.status is QualityStatus.PROVISIONAL
        and not value.quality.missing_evidence
        and not release_issue_codes
        and bridge.status == "complete"
        and value.quality.issue_codes
        and set(value.quality.issue_codes) <= PROVISIONAL_CALCULATION_LIMITATIONS
        and "HISTORY_THRESHOLD_UNVALIDATED" in value.quality.issue_codes
        and (
            bridge.supporting_status == "complete"
            or bridge.only_missing_issuer_wide_share_claims
        )
    ):
        calculation_readiness = "provisional"
        calculation_limitations = tuple(
            sorted(
                set(value.quality.issue_codes)
                | (
                    {"ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING"}
                    if bridge.only_missing_issuer_wide_share_claims
                    else set()
                )
            )
        )
    else:
        calculation_limitations = tuple(
            sorted(
                set(
                    (
                        *report.issue_codes,
                        *report.missing_fields,
                        *report.forbidden_conditions,
                    )
                )
            )
        ) or ("CALCULATION_NOT_ELIGIBLE",)
    assessed = bridge.model_copy(
        update={
            "valuation_eligibility": "eligible"
            if report.status is QualityStatus.VERIFIED
            else "not_eligible",
            "eligibility_report": report,
            "eligibility_policy_id": model.eligibility_policy,
            "model_spec_digest": sha256_digest(model),
            "calculation_readiness": calculation_readiness,
            "calculation_limitations": calculation_limitations,
            "input_digest": None,
        }
    )
    bridge = CapitalBridgeEvidenceV1.model_validate(
        {
            **assessed.model_dump(mode="python"),
            "evidence_digest": CapitalBridgeEvidenceV1.digest_for(assessed),
        }
    )
    return _bind_prepared_bridge(preparation, bridge)


def rebind_capital_bridge_evidence(
    bridge: CapitalBridgeEvidenceV1 | None,
    input_value: ValuationInputV1,
) -> CapitalBridgeEvidenceV1 | None:
    if bridge is None:
        return None
    trace = input_value.assumptions.trace
    if (
        trace is None
        or input_value.input_digest is None
        or f"equity-bridge.v1:{bridge.evidence_digest}" not in trace.source_refs
    ):
        raise PreparationError(
            "CAPITAL_BRIDGE_BINDING_MISMATCH",
            "revised input does not retain the original bridge evidence identity",
        )
    return CapitalBridgeEvidenceV1.model_validate(
        {
            **bridge.model_dump(mode="python"),
            "input_digest": input_value.input_digest,
        }
    )


def _assumption_evidence(
    path: str,
    value: Decimal,
    method: Literal["derived", "approved_source", "approved_policy"],
    formula: str,
    *,
    facts: Iterable[CanonicalFactV1] = (),
    trace: TraceV1 | None = None,
    policy_version: str,
    as_of: datetime,
) -> AssumptionEvidenceV1:
    fact_items = tuple(facts)
    return AssumptionEvidenceV1(
        path=path,
        value=value,
        method=method,
        formula=formula,
        fact_ids=tuple(item.fact_id for item in fact_items),
        source_refs=(
            tuple(item.source.content_hash for item in fact_items)
            if trace is None
            else trace.source_refs
        ),
        policy_version=policy_version,
        as_of=as_of,
    )


_FORECAST_OVERRIDE = re.compile(
    r"^assumptions\.forecast\.(revenue_growth|operating_margin|reinvestment_rate)\[(\d+)\]$"
)


def _override_assumptions(
    assumptions: AssumptionsV1,
    *,
    path: str,
    value: Decimal,
) -> AssumptionsV1:
    forecast_match = _FORECAST_OVERRIDE.fullmatch(path)
    if forecast_match:
        if assumptions.forecast is None:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED", "forecast assumptions are unavailable"
            )
        field, index_text = forecast_match.groups()
        values = list(getattr(assumptions.forecast, field))
        index = int(index_text)
        if index >= len(values):
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED", "forecast override index is out of range"
            )
        values[index] = value
        forecast = assumptions.forecast.model_copy(update={field: tuple(values)})
        return assumptions.model_copy(update={"forecast": forecast})

    if path == "assumptions.forecast.base_revenue":
        if assumptions.forecast is None:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED", "forecast assumptions are unavailable"
            )
        return assumptions.model_copy(
            update={
                "forecast": assumptions.forecast.model_copy(
                    update={"base_revenue": value}
                )
            }
        )

    if path == "assumptions.terminal_growth":
        return assumptions.model_copy(update={"terminal_growth": value})

    if path.startswith("assumptions.wacc."):
        if assumptions.wacc is None:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED", "WACC assumptions are unavailable"
            )
        field = path.removeprefix("assumptions.wacc.")
        if field not in assumptions.wacc.model_fields:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED", "WACC override field is unsupported"
            )
        return assumptions.model_copy(
            update={"wacc": assumptions.wacc.model_copy(update={field: value})}
        )

    if path.startswith("assumptions.capital_bridge."):
        if assumptions.capital_bridge is None:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED",
                "capital bridge assumptions are unavailable",
            )
        field = path.removeprefix("assumptions.capital_bridge.")
        if field not in assumptions.capital_bridge.model_fields:
            raise PreparationError(
                "MANUAL_OVERRIDE_UNSUPPORTED",
                "capital bridge override field is unsupported",
            )
        return assumptions.model_copy(
            update={
                "capital_bridge": assumptions.capital_bridge.model_copy(
                    update={field: value}
                )
            }
        )

    raise PreparationError(
        "MANUAL_OVERRIDE_UNSUPPORTED", "assumption path is not editable"
    )


@using_valuation_context
def apply_manual_override(
    preparation: AutomaticValuationPreparationV1,
    *,
    path: str,
    value: Decimal,
    provenance: ManualProvenanceV1,
) -> AutomaticValuationPreparationV1:
    """Apply one supported override and bind it to the automatic preparation."""

    if preparation.conditional_operating is not None:
        raise PreparationError(
            "CONDITIONAL_REINVESTMENT_OVERRIDE_UNSUPPORTED",
            "forward inputs require the exact retained policy and joint scenarios",
        )
    if preparation.conditional_capital is not None:
        raise PreparationError(
            "CONDITIONAL_CAPITAL_OVERRIDE_UNSUPPORTED",
            "conditional inputs require the exact immutable policy and joint scenarios",
        )
    if preparation.status != "prepared" or preparation.input is None:
        raise PreparationError(
            "MANUAL_OVERRIDE_UNAVAILABLE",
            "manual overrides require a prepared valuation input",
        )
    if provenance.automatic_preparation_digest != preparation.preparation_digest:
        raise PreparationError(
            "MANUAL_OVERRIDE_DIGEST_MISMATCH",
            "manual provenance is bound to a different automatic preparation",
        )
    automatic = tuple(
        evidence
        for evidence in preparation.assumptions_evidence
        if evidence.path == path
    )
    if (
        len(automatic) != 1
        or automatic[0].method == "manual"
        or not automatic[0].editable
    ):
        raise PreparationError(
            "MANUAL_OVERRIDE_UNSUPPORTED",
            "assumption path has no unique automatic evidence",
        )
    assumptions = _override_assumptions(
        preparation.input.assumptions, path=path, value=value
    )
    updated_input = preparation.input.model_copy(
        update={
            "assumptions": assumptions,
            "uncertainty": UncertaintyV1(mode="none"),
            "input_digest": None,
        }
    ).with_digest()
    if preparation.input.uncertainty.mode == "monte_carlo":
        uncertainty = build_default_uncertainty(
            updated_input,
            historical_metrics=preparation.historical_metrics.metrics,
            policy_version=(
                preparation.input.uncertainty.policy_version
                or DEFAULT_UNCERTAINTY_POLICY_VERSION
            ),
        )
        if preparation.share_claims_scenario_policy is not None:
            share_sensitivity = tuple(
                item
                for item in preparation.input.uncertainty.sensitivity
                if item.path == "assumptions.capital_bridge.diluted_shares"
            )
            uncertainty = uncertainty.model_copy(
                update={"sensitivity": (*uncertainty.sensitivity, *share_sensitivity)}
            )
        updated_input = updated_input.model_copy(
            update={"uncertainty": uncertainty, "input_digest": None}
        ).with_digest()
    manual_evidence = automatic[0].model_copy(
        update={
            "value": value,
            "method": "manual",
            "formula": f"manual override of {path}",
            "source_refs": (
                (provenance.forward_reference.source_content_hash,)
                if provenance.forward_reference is not None
                else automatic[0].source_refs
            ),
            "manual_provenance": provenance,
        }
    )
    updated_evidence = tuple((*preparation.assumptions_evidence, manual_evidence))
    issue_codes = tuple(
        dict.fromkeys((*preparation.issue_codes, "MANUAL_OVERRIDE_APPLIED"))
    )
    payload = {
        "status": preparation.status,
        "model_id": preparation.model_id,
        "model_version": preparation.model_version,
        "profile_id": preparation.profile_id,
        "profile_digest": preparation.profile_digest,
        "policy_id": preparation.policy_id,
        "policy_version": preparation.policy_version,
        "quality_status": preparation.quality_status,
        "issue_codes": issue_codes,
        "missing_evidence": preparation.missing_evidence,
        "historical_metrics": preparation.historical_metrics,
        "assumptions_evidence": updated_evidence,
        "capital_bridge_evidence": rebind_capital_bridge_evidence(
            preparation.capital_bridge_evidence, updated_input
        ),
        "input": updated_input,
    }
    return AutomaticValuationPreparationV1.model_validate(
        {
            **payload,
            "preparation_digest": sha256_digest(
                {
                    **payload,
                    "automatic_preparation_digest": preparation.preparation_digest,
                    "manual_provenance": provenance,
                }
            ),
        }
    )


def _transition_filing_evidence(
    facts: Iterable[CanonicalFactV1],
    *,
    snapshot: SourceSnapshotV1 | IssuerOperatingSourceV1,
) -> tuple[CanonicalFactV1, ...]:
    """Require transition evidence to remain tied to a filed SEC source."""

    evidence = tuple(
        fact for fact in facts if fact.normalized_field == "filed_operating_evidence"
    )
    if not evidence:
        raise PreparationError(
            "TRANSITION_EVIDENCE_MISSING",
            "transition FCFF requires pinned filing operating evidence",
            missing=("filed_operating_evidence",),
        )
    invalid = tuple(
        fact.fact_id
        for fact in evidence
        if fact.source.source_role is not SourceRole.FILING
        or not fact.accession_number
        or fact.source.accession_number != fact.accession_number
        or fact.period_end > snapshot.valuation_timestamp.date()
        or fact.available_at > snapshot.valuation_timestamp
        or fact.quality is not QualityStatus.VERIFIED
    )
    if invalid:
        raise PreparationError(
            "TRANSITION_EVIDENCE_INVALID",
            (
                "transition evidence must be verified, filed, accession-bound, "
                "and point-in-time eligible"
            ),
            missing=tuple(f"filed_operating_evidence:{fact_id}" for fact_id in invalid),
        )
    return tuple(sorted(evidence, key=lambda fact: fact.fact_id))


@using_valuation_context
def compose_forecast_assumptions(
    history: AnnualHistoryV1,
    metrics: HistoricalMetricsV1,
    *,
    reinvestment_hypothesis: ReinvestmentHypothesisV1 | None = None,
    valuation_timestamp: datetime | None = None,
    dated: bool = False,
) -> ForecastAssumptionsV1:
    """Compose the shared #352 operating assumptions without valuation claims."""

    metric_by_name: dict[str, list[HistoricalMetricV1]] = {}
    for metric in metrics.metrics:
        metric_by_name.setdefault(metric.metric_id, []).append(metric)
    growth = [item.value for item in metric_by_name.get("revenue_growth", ())]
    margins = [item.value for item in metric_by_name.get("operating_margin", ())]
    reinvestment = [item.value for item in metric_by_name.get("reinvestment_rate", ())]
    if (
        len(growth) < 2
        or len(margins) < 3
        or (reinvestment_hypothesis is None and len(reinvestment) < 2)
    ):
        raise PreparationError(
            "FORECAST_HISTORY_INSUFFICIENT",
            "forecast requires three margins, two growth periods and a reinvestment basis",
            missing=("forecast_history",),
        )
    latest_revenue = history.periods[-1].fact("revenue")
    assert latest_revenue is not None and isinstance(latest_revenue.value, Decimal)
    mean_growth = sum(growth, Decimal(0)) / Decimal(len(growth))
    mean_margin = sum(margins[-3:], Decimal(0)) / Decimal(min(3, len(margins)))
    if not _MIN_REVENUE_GROWTH <= mean_growth <= _MAX_REVENUE_GROWTH:
        raise PreparationError(
            "FORECAST_GROWTH_OUT_OF_BOUNDS", "mean revenue growth exceeds policy bounds"
        )
    if reinvestment_hypothesis is None:
        mean_reinvestment = sum(reinvestment, Decimal("0")) / Decimal(len(reinvestment))
        bounded_reinvestment = min(
            _MAX_REINVESTMENT_RATE,
            max(_MIN_REINVESTMENT_RATE, mean_reinvestment),
        )
    else:
        hypothesis = ReinvestmentHypothesisV1.model_validate_json(
            reinvestment_hypothesis.model_dump_json()
        )
        bounded_reinvestment = hypothesis.reinvestment_rate
    forecast_growth = tuple(
        mean_growth * (Decimal(_FORECAST_PERIODS - index) / Decimal(_FORECAST_PERIODS))
        for index in range(_FORECAST_PERIODS)
    )
    timeline = None
    if dated:
        if valuation_timestamp is None:
            raise PreparationError(
                "FORECAST_VALUATION_DATE_MISSING",
                "dated forecasts require the explicit valuation timestamp",
            )
        try:
            timeline = build_forecast_timeline(
                (
                    fact
                    for period in history.periods
                    for fact in period.duration_facts
                    if fact.normalized_field == "revenue"
                ),
                valuation_timestamp=valuation_timestamp,
                horizon=_FORECAST_PERIODS,
            )
        except ForecastTimelineError as error:
            raise PreparationError(
                error.code, str(error), missing=("forecast_calendar",)
            ) from error
    return ForecastAssumptionsV1(
        timeline=timeline,
        base_revenue=latest_revenue.value,
        revenue_growth=forecast_growth,
        operating_margin=(mean_margin,) * _FORECAST_PERIODS,
        reinvestment_rate=(bounded_reinvestment,) * _FORECAST_PERIODS,
    )


def _conditional_operating_composer_digest() -> str:
    root = Path(__file__).parent
    return sha256_digest(
        {
            "protocol": "conditional-operating-forecasts-v1",
            "composer_version": FORECAST_COMPOSER_VERSION,
            "numerical_policy_version": VALUATION_NUMERICAL_POLICY,
            "sources": {
                name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                for name in ("valuation_preparation.py", "numerical_policy.py")
            },
        }
    )


@using_valuation_context
def compose_conditional_operating_forecasts(
    policy: ConditionalReinvestmentPolicyV1,
    facts: Iterable[CanonicalFactV1],
    *,
    snapshot: SourceSnapshotV1,
    mapping_version: str,
) -> ConditionalOperatingForecastsV1:
    """Reuse formal operating formulas with explicitly assumed forward rates."""

    assessment = assess_conditional_reinvestment(
        policy, facts, snapshot=snapshot, mapping_version=mapping_version
    )
    policy = assessment.policy
    history = resolve_annual_history(
        assessment.source_facts,
        snapshot=snapshot,
        valuation_timestamp=snapshot.valuation_timestamp,
        profile=reinvestment_history_requirements_profile(policy.recipe.model_id),
    )
    metrics = _derive_historical_metrics(history, observed_reinvestment=False)
    if metrics.quality_status is QualityStatus.ABSTAIN or any(
        code.startswith("METRIC_") for code in metrics.issue_codes
    ):
        raise PreparationError(
            "CONDITIONAL_OPERATING_METRICS_INVALID",
            "core operating metrics cannot support a forward forecast",
            missing=metrics.issue_codes,
        )
    metrics = metrics.model_copy(
        update={
            "issue_codes": (
                *metrics.issue_codes,
                "CONDITIONAL_FORWARD_REINVESTMENT_HYPOTHESES",
            ),
            "missing_evidence": tuple(
                sorted(set(metrics.missing_evidence) | set(policy.unknowns))
            ),
        }
    )
    composer_digest = _conditional_operating_composer_digest()
    return ConditionalOperatingForecastsV1(
        composer_version=FORECAST_COMPOSER_VERSION,
        numerical_policy_version=VALUATION_NUMERICAL_POLICY,
        composer_digest=composer_digest,
        assessment=assessment,
        historical_metrics=metrics,
        scenarios=tuple(
            ConditionalOperatingScenarioV1(
                hypothesis=hypothesis,
                forecast=compose_forecast_assumptions(
                    history,
                    metrics,
                    reinvestment_hypothesis=hypothesis,
                    valuation_timestamp=snapshot.valuation_timestamp,
                    dated=policy.recipe.model_version == f"{policy.recipe.model_id}-v3",
                ),
            )
            for hypothesis in policy.recipe.scenarios
        ),
        input_digest=sha256_digest(
            {
                "protocol": "conditional-operating-forecasts-v1",
                "composer_version": FORECAST_COMPOSER_VERSION,
                "numerical_policy_version": VALUATION_NUMERICAL_POLICY,
                "composer_digest": composer_digest,
                "assessment_digest": assessment.output_digest,
            }
        ),
    )


@using_valuation_context
def _prepare_automatic_valuation(
    facts: Iterable[CanonicalFactV1],
    *,
    snapshot: SourceSnapshotV1,
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"],
    model_version: str,
    policy_id: str,
    policy_version: str,
    data_release_manifest_digest: str,
    market_policy: ApprovedMarketPolicyInputsV1 | None = None,
    mapping_version: str = "sec-canonical-mapping-v1",
    equity_dilution_evidence: EquityDilutionEvidence | None = None,
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = (),
    conditional_capital_policy: ConditionalCapitalPolicyV1 | None = None,
    conditional_quote: CommonShareQuoteV1 | None = None,
    conditional_reinvestment_policy: ConditionalReinvestmentPolicyV1 | None = None,
) -> AutomaticValuationPreparationV1:
    """Compose a deterministic valuation request or an explicit gate outcome."""

    facts = tuple(facts)
    profile = (
        conditional_reinvestment_requirements_profile(
            model_id,
            conditional_capital=conditional_capital_policy is not None,
            hypothetical_balance_fields=(
                conditional_capital_policy.hypothetical_balance_fields
                if conditional_capital_policy is not None
                else ()
            ),
        )
        if conditional_reinvestment_policy is not None
        else conditional_capital_requirements_profile(
            model_id,
            composite_inputs=bool(working_capital_inputs),
            hypothetical_balance_fields=conditional_capital_policy.hypothetical_balance_fields,
        )
        if conditional_capital_policy is not None
        else composite_working_capital_requirements_profile(
            model_id, operating_only=False
        )
        if working_capital_inputs
        else valuation_requirements_profile(model_id)
    )
    selected = select_released_facts(
        facts,
        profile=profile,
        snapshot=snapshot,
        valuation_timestamp=snapshot.valuation_timestamp,
        additional_fact_ids=tuple(
            fact_id for item in working_capital_inputs for fact_id in item.fact_ids
        ),
    )
    if conditional_reinvestment_policy is not None and working_capital_inputs:
        return _blocked_preparation(
            status="abstained",
            quality=QualityStatus.ABSTAIN,
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            issues=("CONDITIONAL_REINVESTMENT_POLICY_CONFLICT",),
            missing=(),
            facts=selected.facts,
            snapshot=snapshot,
        )
    if any(item.mapping_version != mapping_version for item in working_capital_inputs):
        return _blocked_preparation(
            status="abstained",
            quality=QualityStatus.ABSTAIN,
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            issues=("WORKING_CAPITAL_MAPPING_VERSION_MISMATCH",),
            missing=(),
            facts=selected.facts,
            snapshot=snapshot,
        )
    if selected.missing_fields:
        return _blocked_preparation(
            status="abstained",
            quality=QualityStatus.ABSTAIN,
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            issues=selected.issue_codes,
            missing=selected.missing_fields,
            facts=selected.facts,
            snapshot=snapshot,
        )
    transition_evidence: tuple[CanonicalFactV1, ...] = ()
    if profile.transition_filing_evidence_required:
        try:
            transition_evidence = _transition_filing_evidence(
                selected.facts,
                snapshot=snapshot,
            )
        except PreparationError as error:
            metrics = HistoricalMetricsV1(
                profile_id=profile.profile_id,
                profile_digest=profile.digest,
                quality_status=QualityStatus.ABSTAIN,
                issue_codes=(error.code,),
                missing_evidence=error.missing,
            )
            return _blocked_from_metrics(
                metrics,
                profile=profile,
                model_id=model_id,
                model_version=model_version,
                policy_id=policy_id,
                policy_version=policy_version,
                facts=selected.facts,
                snapshot=snapshot,
            )
    conditional_operating = None
    try:
        if conditional_reinvestment_policy is not None:
            if (
                conditional_reinvestment_policy.recipe.model_id,
                conditional_reinvestment_policy.recipe.model_version,
            ) != (model_id, model_version):
                raise PreparationError(
                    "CONDITIONAL_REINVESTMENT_MODEL_MISMATCH",
                    "forward hypotheses require the exact composer model/version",
                )
            conditional_operating = compose_conditional_operating_forecasts(
                conditional_reinvestment_policy,
                facts,
                snapshot=snapshot,
                mapping_version=mapping_version,
            )
            history = resolve_annual_history(
                conditional_operating.assessment.source_facts,
                snapshot=snapshot,
                valuation_timestamp=snapshot.valuation_timestamp,
                profile=reinvestment_history_requirements_profile(model_id),
            )
            metrics = conditional_operating.historical_metrics
        else:
            history = resolve_annual_history(
                selected.facts,
                snapshot=snapshot,
                valuation_timestamp=snapshot.valuation_timestamp,
                profile=profile,
                working_capital_inputs=working_capital_inputs,
            )
            metrics = derive_historical_metrics(history)
    except (
        PreparationError,
        AnnualHistoryError,
        ConditionalReinvestmentError,
    ) as error:
        metrics = HistoricalMetricsV1(
            profile_id=profile.profile_id,
            profile_digest=profile.digest,
            quality_status=QualityStatus.ABSTAIN,
            issue_codes=(error.code,),
            missing_evidence=error.missing
            if isinstance(error, PreparationError)
            else (),
        )
        return _blocked_from_metrics(
            metrics,
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            facts=selected.facts,
            snapshot=snapshot,
        )
    if metrics.quality_status is QualityStatus.ABSTAIN:
        return _blocked_from_metrics(
            metrics,
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            facts=selected.facts,
            snapshot=snapshot,
        )
    try:
        forecast = (
            conditional_operating.scenarios[0].forecast
            if conditional_operating is not None
            else compose_forecast_assumptions(
                history,
                metrics,
                valuation_timestamp=snapshot.valuation_timestamp,
                dated=model_version == f"{model_id}-v3",
            )
        )
    except PreparationError as error:
        return _blocked_from_metrics(
            metrics.model_copy(
                update={
                    "quality_status": QualityStatus.ABSTAIN,
                    "issue_codes": (*metrics.issue_codes, error.code),
                    "missing_evidence": (*metrics.missing_evidence, *error.missing),
                }
            ),
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            facts=selected.facts,
            snapshot=snapshot,
        )
    latest_revenue = history.periods[-1].fact("revenue")
    assert latest_revenue is not None and isinstance(latest_revenue.value, Decimal)
    metric_by_name: dict[str, list[HistoricalMetricV1]] = {}
    for metric in metrics.metrics:
        metric_by_name.setdefault(metric.metric_id, []).append(metric)
    if market_policy is None:
        return _blocked_from_metrics(
            metrics.model_copy(
                update={
                    "issue_codes": (
                        *metrics.issue_codes,
                        "MARKET_POLICY_INPUTS_MISSING",
                    ),
                    "missing_evidence": (
                        *metrics.missing_evidence,
                        "approved_market_policy_inputs",
                    ),
                }
            ),
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            facts=selected.facts,
            snapshot=snapshot,
            status="requires_input",
        )
    try:
        assert market_policy.risk_free_rate is not None
        assert market_policy.beta is not None
        assert market_policy.equity_risk_premium is not None
        assert market_policy.pre_tax_cost_of_debt is not None
        assert market_policy.debt_weight is not None
        assert market_policy.equity_weight is not None
        assert market_policy.terminal_growth is not None
        tax_metrics = metric_by_name["normalized_tax_rate"]
        tax_rate = sum((item.value for item in tax_metrics), Decimal("0")) / Decimal(
            len(tax_metrics)
        )
        wacc = WaccAssumptionsV1.model_validate(
            {
                "risk_free_rate": market_policy.risk_free_rate,
                "beta": market_policy.beta,
                "equity_risk_premium": market_policy.equity_risk_premium,
                "pre_tax_cost_of_debt": market_policy.pre_tax_cost_of_debt,
                "tax_rate": tax_rate,
                "debt_weight": market_policy.debt_weight,
                "equity_weight": market_policy.equity_weight,
            }
        )
        terminal_growth = market_policy.terminal_growth
        if terminal_growth is None:
            raise ValueError("terminal growth is required")
        cost_of_equity = wacc.risk_free_rate + wacc.beta * wacc.equity_risk_premium
        weighted_average_cost = (
            cost_of_equity * wacc.equity_weight
            + wacc.pre_tax_cost_of_debt * (Decimal(1) - tax_rate) * wacc.debt_weight
        )
        if terminal_growth >= min(cost_of_equity, weighted_average_cost):
            raise PreparationError(
                "TERMINAL_GROWTH_NOT_BELOW_DISCOUNT_RATE",
                "terminal growth must be below the applicable discount rates",
            )
        conditional_assessment = None
        dilution = None
        if conditional_capital_policy is not None:
            if equity_dilution_evidence is not None:
                raise PreparationError(
                    "CONDITIONAL_CAPITAL_INVENTORY_CONFLICT",
                    "conditional hypotheses cannot assert a complete award inventory",
                )
            if (
                conditional_capital_policy.model_id,
                conditional_capital_policy.model_version,
            ) != (model_id, model_version):
                raise PreparationError(
                    "CONDITIONAL_CAPITAL_MODEL_MISMATCH",
                    "conditional hypotheses require the exact composer model and version",
                )
            conditional_assessment = assess_conditional_capital(
                conditional_capital_policy,
                selected.facts,
                snapshot=snapshot,
                mapping_version=mapping_version,
            )
            if conditional_quote is None:
                raise PreparationError(
                    "DILUTION_QUOTE_ADMISSION_MISSING",
                    "conditional hypotheses require an eligible released quote",
                    missing=("conditional_quote",),
                )
            require_eligible_common_share_quote(
                conditional_quote,
                issuer_id=snapshot.identity.issuer_id,
                security_id=snapshot.identity.security_id,
                currency=snapshot.identity.currency,
                period_end=conditional_capital_policy.period_end,
                valuation_timestamp=snapshot.valuation_timestamp,
                max_quote_age_seconds=conditional_capital_policy.max_quote_age_seconds,
            )
            capital = conditional_assessment.scenarios[0].bridge
        else:
            if conditional_quote is not None:
                raise PreparationError(
                    "CONDITIONAL_CAPITAL_POLICY_MISSING",
                    "conditional quote requires an explicit capital policy",
                )
            if equity_dilution_evidence is None:
                raise PreparationError(
                    "DILUTION_EVIDENCE_MISSING",
                    "reviewed award inventory and valuation-date quote are required",
                    missing=("equity_dilution_evidence",),
                )
            verify_dilution_fact_bindings(
                equity_dilution_evidence,
                snapshot=snapshot,
                released_facts=selected.facts,
            )
            dilution = compute_treasury_stock_dilution(
                equity_dilution_evidence.inventory,
                equity_dilution_evidence.quote,
                equity_dilution_evidence.policy,
                valuation_timestamp=snapshot.valuation_timestamp,
            )
            capital = _capital_bridge(
                selected.facts,
                snapshot,
                dilution,
                equity_dilution_evidence.facts,
            )
    except (PreparationError, TypeError, ValueError) as error:
        code = (
            error.code
            if isinstance(
                error, (PreparationError, DilutionError, ConditionalCapitalError)
            )
            else "MARKET_POLICY_INPUTS_INVALID"
        )
        missing = error.missing if isinstance(error, PreparationError) else ()
        return _blocked_from_metrics(
            metrics.model_copy(
                update={
                    "quality_status": QualityStatus.ABSTAIN,
                    "issue_codes": (*metrics.issue_codes, code),
                    "missing_evidence": (*metrics.missing_evidence, *missing),
                }
            ),
            profile=profile,
            model_id=model_id,
            model_version=model_version,
            policy_id=policy_id,
            policy_version=policy_version,
            facts=selected.facts,
            snapshot=snapshot,
        )
    if conditional_assessment is not None:
        metrics = metrics.model_copy(
            update={
                "quality_status": QualityStatus.PROVISIONAL,
                "issue_codes": tuple(
                    dict.fromkeys(
                        (*metrics.issue_codes, "CONDITIONAL_CAPITAL_HYPOTHESES")
                    )
                ),
                "missing_evidence": tuple(
                    dict.fromkeys(
                        (
                            *metrics.missing_evidence,
                            *conditional_assessment.policy.unknowns,
                        )
                    )
                ),
            }
        )
    evidence = (
        _assumption_evidence(
            "assumptions.forecast.base_revenue",
            latest_revenue.value,
            "derived",
            "latest annual revenue",
            facts=(latest_revenue,),
            policy_version=policy_version,
            as_of=latest_revenue.available_at,
        ),
        _assumption_evidence(
            "assumptions.terminal_growth",
            terminal_growth,
            "approved_policy",
            "approved market/policy input",
            trace=market_policy.evidence["terminal_growth"],
            policy_version=market_policy.policy_version,
            as_of=(
                market_policy.evidence["terminal_growth"].as_of
                or snapshot.valuation_timestamp
            ),
        ),
    )
    assumptions = AssumptionsV1(
        forecast=forecast,
        wacc=wacc,
        terminal_growth=market_policy.terminal_growth,
        capital_bridge=capital,
        trace=TraceV1(
            expression="service-owned historical metrics and approved policy inputs",
            source_refs=(
                *(item.output_digest for item in metrics.working_capital_assessments),
                *(
                    (
                        conditional_operating.output_digest,
                        conditional_operating.assessment.policy.recipe.assumption_document_digest,
                    )
                    if conditional_operating is not None
                    else ()
                ),
                *(
                    (
                        conditional_assessment.output_digest,
                        conditional_quote.content_hash,
                    )
                    if conditional_assessment is not None
                    and conditional_quote is not None
                    else ()
                ),
            ),
            inputs=tuple(item.fact_id for item in selected.facts),
            description=(
                (
                    "automatic deterministic FCFF preparation with pinned "
                    "transition filing evidence"
                )
                if transition_evidence
                else "automatic deterministic FCFF preparation"
            ),
        ),
    )
    history_years = tuple(period.fiscal_year for period in history.periods)
    context = ValuationContextV1(
        valuation_timestamp=snapshot.valuation_timestamp,
        data_snapshot_id=snapshot.snapshot_id,
        fiscal_period_selector=FiscalPeriodSelectorV1(
            mode="explicit_periods",
            periods=tuple(FiscalPeriodV1(fiscal_year=year) for year in history_years),
        ),
        data_release_manifest_digest=data_release_manifest_digest,
        source_selection_policy=snapshot.policy_version,
        coverage_profile=profile.profile_id,
    )
    request = ValuationInputV1(
        contract_version="fundamental.v1",
        identity=snapshot.identity,
        valuation_context=context,
        historical_facts=tuple(sorted(item.fact_id for item in selected.facts)),
        assumptions=assumptions,
        uncertainty=UncertaintyV1(mode="none"),
        quality=QualityInputV1(
            status=metrics.quality_status,
            issue_codes=(
                *metrics.issue_codes,
                *(
                    (
                        "UNIFORM_FCFF_ACCRUAL_ASSUMPTION",
                        "ANNUAL_GORDON_TERMINAL_APPROXIMATION",
                    )
                    if forecast.timeline is not None
                    else ()
                ),
            ),
            missing_evidence=metrics.missing_evidence,
        ),
        provenance=ProvenanceInputV1(
            snapshot_id=snapshot.snapshot_id,
            fact_ids=tuple(sorted(item.fact_id for item in selected.facts)),
            fiscal_period_selector=context.fiscal_period_selector,
            mapping_version=mapping_version,
            parser_version=snapshot.parser_version,
            taxonomy_version=snapshot.taxonomy_manifest_id or "sec-taxonomy-v1",
            policy_version=policy_version,
            preparation_version=(
                CONDITIONAL_REINVESTMENT_COMPOSER_VERSION
                if conditional_operating is not None
                else CONDITIONAL_FORECAST_COMPOSER_VERSION
                if conditional_assessment is not None
                else FORECAST_COMPOSER_VERSION
            ),
            equity_dilution_evidence_digest=(
                equity_dilution_evidence.digest
                if equity_dilution_evidence is not None
                else None
            ),
        ),
        model_id=model_id,
        model_version=model_version,
        policy_id=policy_id,
    ).with_digest()
    if conditional_assessment is not None or conditional_operating is not None:
        scenario_names: tuple[Literal["base", "downside", "upside"], ...] = (
            "base",
            "downside",
            "upside",
        )
        capital_scenarios = (
            {
                row.hypothesis.name: row.bridge
                for row in conditional_assessment.scenarios
            }
            if conditional_assessment is not None
            else {}
        )
        operating_scenarios = (
            {
                row.hypothesis.name: row.forecast
                for row in conditional_operating.scenarios
            }
            if conditional_operating is not None
            else {}
        )
        if (
            capital_scenarios
            and operating_scenarios
            and capital_scenarios.keys() != operating_scenarios.keys()
        ):
            raise PreparationError(
                "CONDITIONAL_SCENARIO_NAMES_MISMATCH",
                "joint hypotheses must share all three exact scenario names",
            )
        request = request.model_copy(
            update={
                "uncertainty": build_conditional_uncertainty(
                    request,
                    historical_metrics=metrics.metrics,
                    joint_scenarios=tuple(
                        ScenarioInputV1(
                            name=name,
                            assumptions={
                                **(
                                    {
                                        f"assumptions.capital_bridge.{field}": getattr(
                                            capital_scenarios[name], field
                                        )
                                        for field in CapitalBridgeAssumptionsV1.model_fields
                                    }
                                    if capital_scenarios
                                    else {}
                                ),
                                **(
                                    {
                                        f"assumptions.forecast.reinvestment_rate[{index}]": value
                                        for index, value in enumerate(
                                            operating_scenarios[name].reinvestment_rate
                                        )
                                    }
                                    if operating_scenarios
                                    else {}
                                ),
                            },
                        )
                        for name in scenario_names
                    ),
                ),
            }
        ).with_digest()
    else:
        request = request.model_copy(
            update={
                "uncertainty": build_default_uncertainty(
                    request,
                    historical_metrics=metrics.metrics,
                    policy_version=DEFAULT_UNCERTAINTY_POLICY_VERSION,
                )
            }
        ).with_digest()
    fact_by_id = {fact.fact_id: fact for fact in selected.facts}

    def metric_facts(metric_name: str) -> tuple[CanonicalFactV1, ...]:
        fact_ids = {
            fact_id
            for metric in metric_by_name.get(metric_name, ())
            for fact_id in metric.fact_ids
        }
        return tuple(fact_by_id[fact_id] for fact_id in sorted(fact_ids))

    def latest_fact_time(facts: Iterable[CanonicalFactV1]) -> datetime:
        fact_items = tuple(facts)
        return max(
            (fact.available_at for fact in fact_items),
            default=snapshot.valuation_timestamp,
        )

    growth_facts = metric_facts("revenue_growth")
    margin_facts = metric_facts("operating_margin")
    reinvestment_facts = metric_facts("reinvestment_rate")
    tax_facts = metric_facts("normalized_tax_rate")
    if conditional_assessment is not None:
        assert conditional_quote is not None
        capital_evidence = _conditional_capital_assumptions_evidence(
            conditional_assessment, conditional_quote
        )
    else:
        assert equity_dilution_evidence is not None
        capital_fact_map = _capital_bridge_facts(selected.facts, snapshot=snapshot)
        share_facts = (
            capital_fact_map["common_shares_outstanding"],
            *equity_dilution_evidence.facts,
            capital_fact_map["other_share_classes"],
        )
        capital_evidence = (
            _assumption_evidence(
                "assumptions.capital_bridge.cash",
                capital.cash,
                "derived",
                "cash_and_equivalents",
                facts=(capital_fact_map["cash_and_equivalents"],),
                policy_version=policy_version,
                as_of=latest_fact_time((capital_fact_map["cash_and_equivalents"],)),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.non_operating_assets",
                capital.non_operating_assets,
                "derived",
                "non_operating_assets (excluding cash and operating working capital)",
                facts=(capital_fact_map["non_operating_assets"],),
                policy_version=policy_version,
                as_of=latest_fact_time((capital_fact_map["non_operating_assets"],)),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.debt",
                capital.debt,
                "derived",
                (
                    "current_interest_bearing_debt + long_term_interest_bearing_debt "
                    "+ convertible_instruments"
                ),
                facts=(
                    capital_fact_map["current_interest_bearing_debt"],
                    capital_fact_map["long_term_interest_bearing_debt"],
                    capital_fact_map["convertible_instruments"],
                ),
                policy_version=policy_version,
                as_of=latest_fact_time(
                    (
                        capital_fact_map["current_interest_bearing_debt"],
                        capital_fact_map["long_term_interest_bearing_debt"],
                        capital_fact_map["convertible_instruments"],
                    )
                ),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.lease_liabilities",
                capital.lease_liabilities,
                "derived",
                "current_finance_lease_liabilities + long_term_finance_lease_liabilities",
                facts=tuple(
                    capital_fact_map[field]
                    for field in (
                        "current_finance_lease_liabilities",
                        "long_term_finance_lease_liabilities",
                    )
                ),
                policy_version=policy_version,
                as_of=latest_fact_time(
                    tuple(
                        capital_fact_map[field]
                        for field in (
                            "current_finance_lease_liabilities",
                            "long_term_finance_lease_liabilities",
                        )
                    )
                ),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.preferred_stock",
                capital.preferred_stock,
                "derived",
                "preferred_claims",
                facts=(capital_fact_map["preferred_claims"],),
                policy_version=policy_version,
                as_of=latest_fact_time((capital_fact_map["preferred_claims"],)),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.non_controlling_interest",
                capital.non_controlling_interest,
                "derived",
                "noncontrolling_interests",
                facts=(capital_fact_map["noncontrolling_interests"],),
                policy_version=policy_version,
                as_of=latest_fact_time((capital_fact_map["noncontrolling_interests"],)),
            ),
            _assumption_evidence(
                "assumptions.capital_bridge.diluted_shares",
                capital.diluted_shares,
                "derived",
                (
                    "common_shares_outstanding + zero incremental shares from "
                    "a source-reviewed empty award inventory + other_share_classes"
                    if equity_dilution_evidence.quote is None
                    else "common_shares_outstanding + sum(max(0, award_quantity - (exercise_proceeds + unrecognized_compensation) / valuation_date_quote)) + other_share_classes"
                ),
                facts=share_facts,
                trace=TraceV1(
                    source_refs=tuple(
                        sorted(
                            {
                                *(
                                    (equity_dilution_evidence.quote.content_hash,)
                                    if equity_dilution_evidence.quote is not None
                                    else ()
                                ),
                                *(
                                    (
                                        equity_dilution_evidence.empty_award_coverage_ref.content_hash,
                                    )
                                    if equity_dilution_evidence.empty_award_coverage_ref
                                    is not None
                                    else ()
                                ),
                                *(fact.source.content_hash for fact in share_facts),
                            }
                        )
                    )
                ),
                policy_version=equity_dilution_evidence.policy.policy_version,
                as_of=max(
                    latest_fact_time(share_facts),
                    equity_dilution_evidence.quote.as_of
                    if equity_dilution_evidence.quote is not None
                    else snapshot.valuation_timestamp,
                ),
            ),
        )
    capital_evidence = tuple(
        item.model_copy(update={"editable": False}) for item in capital_evidence
    )
    assumptions_evidence = (
        *evidence,
        _assumption_evidence(
            "assumptions.forecast.base_revenue",
            latest_revenue.value,
            "derived",
            "latest admitted annual revenue fact",
            facts=(latest_revenue,),
            policy_version=policy_version,
            as_of=latest_revenue.available_at,
        ),
        *tuple(
            _assumption_evidence(
                f"assumptions.forecast.revenue_growth[{index}]",
                value,
                "derived",
                (
                    "mean(historical revenue_growth) * (forecast_periods - index) "
                    "/ forecast_periods"
                ),
                facts=growth_facts,
                policy_version=policy_version,
                as_of=latest_fact_time(growth_facts),
            )
            for index, value in enumerate(forecast.revenue_growth)
        ),
        *tuple(
            _assumption_evidence(
                f"assumptions.forecast.operating_margin[{index}]",
                forecast.operating_margin[index],
                "derived",
                "mean(last_three historical operating_margin)",
                facts=margin_facts,
                policy_version=policy_version,
                as_of=latest_fact_time(margin_facts),
            )
            for index in range(_FORECAST_PERIODS)
        ),
        *(
            _conditional_reinvestment_assumptions_evidence(conditional_operating)
            if conditional_operating is not None
            else tuple(
                _assumption_evidence(
                    f"assumptions.forecast.reinvestment_rate[{index}]",
                    forecast.reinvestment_rate[index],
                    "derived",
                    "clamp(mean(historical reinvestment_rate), -1, 1)",
                    facts=reinvestment_facts,
                    policy_version=policy_version,
                    as_of=latest_fact_time(reinvestment_facts),
                )
                for index in range(_FORECAST_PERIODS)
            )
        ),
        _assumption_evidence(
            "assumptions.wacc.tax_rate",
            tax_rate,
            "derived",
            "mean(historical normalized_tax_rate)",
            facts=tax_facts,
            policy_version=policy_version,
            as_of=latest_fact_time(tax_facts),
        ),
        *tuple(
            _assumption_evidence(
                f"assumptions.wacc.{field}",
                getattr(market_policy, field),
                (
                    "approved_source"
                    if market_policy.evidence_methods.get(field) == "observed_source"
                    else "approved_policy"
                ),
                "released market policy input",
                trace=market_policy.evidence[field],
                policy_version=market_policy.policy_version,
                as_of=(
                    market_policy.evidence[field].as_of or snapshot.valuation_timestamp
                ),
            )
            for field in (
                "risk_free_rate",
                "beta",
                "equity_risk_premium",
                "pre_tax_cost_of_debt",
                "debt_weight",
                "equity_weight",
            )
        ),
        *capital_evidence,
    )
    if conditional_assessment is not None or conditional_operating is not None:
        assumptions_evidence = tuple(
            item.model_copy(
                update={"editable": item.path == "assumptions.terminal_growth"}
            )
            for item in assumptions_evidence
        )
    digest_payload = {
        "input": request,
        "metrics": metrics,
        "evidence": assumptions_evidence,
        "profile_digest": profile.digest,
    }
    if conditional_assessment is not None:
        digest_payload.update(
            conditional_capital=conditional_assessment,
            conditional_quote=conditional_quote,
        )
    if conditional_operating is not None:
        digest_payload["conditional_operating"] = conditional_operating
    digest = sha256_digest(digest_payload)
    return AutomaticValuationPreparationV1(
        status="prepared",
        model_id=model_id,
        model_version=model_version,
        profile_id=profile.profile_id,
        profile_digest=profile.digest,
        policy_id=policy_id,
        policy_version=policy_version,
        quality_status=metrics.quality_status,
        issue_codes=metrics.issue_codes,
        missing_evidence=metrics.missing_evidence,
        historical_metrics=metrics,
        assumptions_evidence=assumptions_evidence,
        input=request,
        preparation_digest=digest,
        equity_dilution=dilution,
        conditional_capital=conditional_assessment,
        conditional_quote=conditional_quote,
        conditional_operating=conditional_operating,
    )


@using_valuation_context
def prepare_automatic_valuation(
    facts: Iterable[CanonicalFactV1],
    *,
    snapshot: SourceSnapshotV1,
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"],
    model_version: str,
    policy_id: str,
    policy_version: str,
    data_release_manifest_digest: str,
    market_policy: ApprovedMarketPolicyInputsV1 | None = None,
    mapping_version: str = "sec-canonical-mapping-v1",
    equity_dilution_evidence: EquityDilutionEvidence | None = None,
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = (),
    conditional_capital_policy: ConditionalCapitalPolicyV1 | None = None,
    conditional_quote: CommonShareQuoteV1 | None = None,
    conditional_reinvestment_policy: ConditionalReinvestmentPolicyV1 | None = None,
) -> AutomaticValuationPreparationV1:
    """Compose exact or explicitly versioned composite inputs; retain all refusals."""

    inputs = canonical_working_capital_inputs(working_capital_inputs)
    fact_items = tuple(facts)
    result = _prepare_automatic_valuation(
        fact_items,
        snapshot=snapshot,
        model_id=model_id,
        model_version=model_version,
        policy_id=policy_id,
        policy_version=policy_version,
        data_release_manifest_digest=data_release_manifest_digest,
        market_policy=market_policy,
        mapping_version=mapping_version,
        equity_dilution_evidence=equity_dilution_evidence,
        working_capital_inputs=inputs,
        conditional_capital_policy=conditional_capital_policy,
        conditional_quote=conditional_quote,
        conditional_reinvestment_policy=conditional_reinvestment_policy,
    )
    if inputs:
        metrics = result.historical_metrics.model_copy(
            update={"working_capital_inputs": inputs}
        )
        payload = {
            **result.model_dump(exclude={"preparation_digest"}),
            "historical_metrics": metrics,
        }
        result = AutomaticValuationPreparationV1.model_validate(
            {**payload, "preparation_digest": sha256_digest(payload)}
        )
    return _bind_bridge_evidence_to_preparation(
        result,
        facts=fact_items,
        snapshot=snapshot,
        data_release_manifest_digest=data_release_manifest_digest,
        dilution=equity_dilution_evidence,
    )


def _conditional_reinvestment_assumptions_evidence(
    operating: ConditionalOperatingForecastsV1,
) -> tuple[AssumptionEvidenceV1, ...]:
    policy = operating.assessment.policy
    return tuple(
        _assumption_evidence(
            f"assumptions.forecast.reinvestment_rate[{index}]",
            value,
            "approved_policy",
            "source-bound base forward hypothesis; historical reinvestment remains unknown",
            facts=operating.assessment.source_facts,
            trace=TraceV1(
                source_refs=(
                    operating.output_digest,
                    policy.recipe.assumption_document_digest,
                )
            ),
            policy_version=policy.protocol + ":" + policy.digest,
            as_of=policy.valuation_timestamp,
        ).model_copy(update={"editable": False})
        for index, value in enumerate(operating.scenarios[0].forecast.reinvestment_rate)
    )


def _conditional_capital_assumptions_evidence(
    assessment: ConditionalCapitalAssessmentV1, quote: CommonShareQuoteV1
) -> tuple[AssumptionEvidenceV1, ...]:
    bridge = assessment.scenarios[0].bridge
    return tuple(
        _assumption_evidence(
            f"assumptions.capital_bridge.{field}",
            getattr(bridge, field),
            "approved_policy",
            "source-bound base conditional hypothesis; not an estimate or proven bound",
            facts=assessment.source_facts,
            trace=TraceV1(
                source_refs=tuple(
                    sorted(
                        {
                            assessment.output_digest,
                            quote.content_hash,
                            *(
                                fact.source.content_hash
                                for fact in assessment.source_facts
                            ),
                        }
                    )
                )
            ),
            policy_version=assessment.policy.protocol + ":" + assessment.policy.digest,
            as_of=assessment.policy.valuation_timestamp,
        ).model_copy(update={"editable": False})
        for field in CapitalBridgeAssumptionsV1.model_fields
    )


def _capital_bridge(
    facts: Iterable[CanonicalFactV1],
    snapshot: SourceSnapshotV1,
    dilution: TreasuryStockResult,
    award_facts: tuple[CanonicalFactV1, ...],
) -> CapitalBridgeAssumptionsV1:
    facts = tuple(facts)
    facts_by_field = _capital_bridge_facts(facts, snapshot=snapshot)
    try:
        require_disjoint_non_operating_assets(facts_by_field, facts, snapshot)
        require_capital_fact_units(facts_by_field, currency=snapshot.identity.currency)
        role_facts: dict[str, tuple[CanonicalFactV1, ...]] = {
            field: (fact,)
            for field, fact in facts_by_field.items()
            if field
            not in {
                "current_operating_lease_liabilities",
                "long_term_operating_lease_liabilities",
            }
        }
        role_facts.update(
            {
                field: tuple(
                    fact for fact in award_facts if fact.normalized_field == field
                )
                for field in AWARD_FACT_FIELDS
                if any(fact.normalized_field == field for fact in award_facts)
            }
        )
        require_disjoint_capital_roles(role_facts)
    except CapitalBridgePolicyError as error:
        raise PreparationError(
            error.code,
            str(error),
            missing=(error.field,) if error.field is not None else (),
        ) from error
    values = {
        name: fact.value
        for name, fact in facts_by_field.items()
        if isinstance(fact.value, Decimal)
    }
    if len(values) != len(facts_by_field):
        raise PreparationError(
            "METRIC_NON_NUMERIC_VALUE", "capital bridge facts must be numeric"
        )
    return CapitalBridgeAssumptionsV1(
        cash=values["cash_and_equivalents"],
        non_operating_assets=values["non_operating_assets"],
        debt=(
            values["current_interest_bearing_debt"]
            + values["long_term_interest_bearing_debt"]
            + values["convertible_instruments"]
        ),
        preferred_stock=values["preferred_claims"],
        lease_liabilities=(
            values["current_finance_lease_liabilities"]
            + values["long_term_finance_lease_liabilities"]
        ),
        non_controlling_interest=values["noncontrolling_interests"],
        diluted_shares=(
            values["common_shares_outstanding"]
            + dilution.incremental_shares
            + values["other_share_classes"]
        ),
    )


def _capital_bridge_facts(
    facts: Iterable[CanonicalFactV1],
    *,
    snapshot: SourceSnapshotV1 | None = None,
) -> dict[str, CanonicalFactV1]:
    values: dict[str, CanonicalFactV1] = {}
    valuation_date = snapshot.valuation_timestamp.date() if snapshot else None
    for field in (
        "cash_and_equivalents",
        "non_operating_assets",
        "current_interest_bearing_debt",
        "long_term_interest_bearing_debt",
        "current_operating_lease_liabilities",
        "long_term_operating_lease_liabilities",
        "current_finance_lease_liabilities",
        "long_term_finance_lease_liabilities",
        "preferred_claims",
        "noncontrolling_interests",
        "convertible_instruments",
        "common_shares_outstanding",
        "other_share_classes",
    ):
        eligible = tuple(
            fact
            for fact in facts
            if valuation_date is None
            or fact.instant is None
            or fact.instant <= valuation_date
        )
        fact = _latest_fact(eligible, field)
        if fact is None:
            raise PreparationError(
                "CAPITAL_BRIDGE_FACTS_MISSING",
                f"capital bridge fact {field} is missing",
                missing=(field,),
            )
        values[field] = fact
    return values


def _blocked_from_metrics(
    metrics: HistoricalMetricsV1,
    *,
    profile: ValuationRequirementsProfileV1,
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"],
    model_version: str,
    policy_id: str,
    policy_version: str,
    facts: Iterable[CanonicalFactV1],
    snapshot: SourceSnapshotV1,
    status: Literal["requires_input", "abstained"] = "abstained",
) -> AutomaticValuationPreparationV1:
    missing = tuple(sorted(set(metrics.missing_evidence)))
    return _blocked_preparation(
        status=status,
        quality=metrics.quality_status,
        profile=profile,
        model_id=model_id,
        model_version=model_version,
        policy_id=policy_id,
        policy_version=policy_version,
        issues=metrics.issue_codes,
        missing=missing,
        facts=facts,
        snapshot=snapshot,
        metrics=metrics,
    )


def _blocked_preparation(
    *,
    status: Literal["requires_input", "abstained"],
    quality: QualityStatus,
    profile: ValuationRequirementsProfileV1,
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"],
    model_version: str,
    policy_id: str,
    policy_version: str,
    issues: Iterable[str],
    missing: Iterable[str],
    facts: Iterable[CanonicalFactV1],
    snapshot: SourceSnapshotV1,
    metrics: HistoricalMetricsV1 | None = None,
) -> AutomaticValuationPreparationV1:
    if metrics is None:
        metrics = HistoricalMetricsV1(
            profile_id=profile.profile_id,
            profile_digest=profile.digest,
            quality_status=quality,
            issue_codes=tuple(dict.fromkeys(issues)),
            missing_evidence=tuple(sorted(set(missing))),
        )
    payload = {
        "status": status,
        "model_id": model_id,
        "model_version": model_version,
        "profile_id": profile.profile_id,
        "profile_digest": profile.digest,
        "policy_id": policy_id,
        "policy_version": policy_version,
        "quality_status": quality,
        "issue_codes": tuple(dict.fromkeys(issues)),
        "missing_evidence": tuple(sorted(set(missing))),
        "historical_metrics": metrics,
        "assumptions_evidence": (),
        "input": None,
    }
    digest_payload = {
        **payload,
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_manifest_digest": snapshot.manifest_digest,
        "fact_ids": tuple(sorted(fact.fact_id for fact in facts)),
    }
    return AutomaticValuationPreparationV1.model_validate(
        {**payload, "preparation_digest": sha256_digest(digest_payload)}
    )


@using_valuation_context
def apply_conditional_terminal_growth_revision(
    automatic: AutomaticValuationPreparationV1,
    *,
    value: Decimal,
    provenance: ManualProvenanceV1,
) -> AutomaticValuationPreparationV1:
    """Transform fresh automatic evidence without altering its joint hypotheses."""
    if automatic.input is None or not (
        automatic.conditional_capital is not None
        or automatic.conditional_operating is not None
    ):
        raise PreparationError(
            "CONDITIONAL_REVISION_UNAVAILABLE",
            "revision requires a prepared conditional input",
        )
    if automatic.input.provenance.conditional_revision_ref is not None or any(
        item.method == "manual" for item in automatic.assumptions_evidence
    ):
        raise PreparationError(
            "CONDITIONAL_REVISION_CHAINED", "revision requires an automatic preparation"
        )
    if provenance.automatic_preparation_digest != automatic.preparation_digest:
        raise PreparationError(
            "MANUAL_OVERRIDE_DIGEST_MISMATCH",
            "revision is bound to another preparation",
        )
    if not value.is_finite() or not Decimal("0") <= value <= Decimal("0.04"):
        raise PreparationError(
            "CONDITIONAL_REVISION_BOUNDS", "terminal growth must be between 0 and 0.04"
        )
    if value == automatic.input.assumptions.terminal_growth:
        raise PreparationError(
            "CONDITIONAL_REVISION_NOOP", "terminal growth must change"
        )
    path = "assumptions.terminal_growth"
    evidence = tuple(
        item for item in automatic.assumptions_evidence if item.path == path
    )
    if len(evidence) != 1 or not evidence[0].editable:
        raise PreparationError(
            "MANUAL_OVERRIDE_UNSUPPORTED",
            "terminal growth has no unique editable automatic evidence",
        )
    assumptions = _override_assumptions(
        automatic.input.assumptions, path=path, value=value
    )
    updated_input = automatic.input.model_copy(
        update={
            "assumptions": assumptions,
            "uncertainty": UncertaintyV1(mode="none"),
            "input_digest": None,
        }
    ).with_digest()
    uncertainty = build_conditional_uncertainty(
        updated_input,
        historical_metrics=automatic.historical_metrics.metrics,
        joint_scenarios=automatic.input.uncertainty.scenarios,
    )
    if automatic.share_claims_scenario_policy is not None:
        share_sensitivity = tuple(
            item
            for item in automatic.input.uncertainty.sensitivity
            if item.path == "assumptions.capital_bridge.diluted_shares"
        )
        uncertainty = uncertainty.model_copy(
            update={"sensitivity": (*uncertainty.sensitivity, *share_sensitivity)}
        )
    updated_input = updated_input.model_copy(
        update={"uncertainty": uncertainty, "input_digest": None}
    ).with_digest()
    manual = evidence[0].model_copy(
        update={
            "value": value,
            "method": "manual",
            "editable": False,
            "formula": f"manual override of {path}",
            "source_refs": (
                (provenance.forward_reference.source_content_hash,)
                if provenance.forward_reference is not None
                else evidence[0].source_refs
            ),
            "manual_provenance": provenance,
        }
    )
    payload = automatic.model_dump(exclude={"preparation_digest"})
    payload.update(
        input=updated_input,
        capital_bridge_evidence=rebind_capital_bridge_evidence(
            automatic.capital_bridge_evidence, updated_input
        ),
        assumptions_evidence=tuple(
            item.model_copy(update={"editable": False})
            for item in automatic.assumptions_evidence
        )
        + (manual,),
        issue_codes=tuple(
            dict.fromkeys((*automatic.issue_codes, "MANUAL_OVERRIDE_APPLIED"))
        ),
    )
    return AutomaticValuationPreparationV1.model_validate(
        {
            **payload,
            "preparation_digest": sha256_digest(
                {
                    **payload,
                    "automatic_preparation_digest": automatic.preparation_digest,
                }
            ),
        }
    )


__all__ = [
    "ApprovedMarketPolicyInputsV1",
    "AssumptionEvidenceV1",
    "AutomaticValuationPreparationV1",
    "ForwardReferenceProvenanceV1",
    "HistoricalMetricV1",
    "HistoricalMetricsV1",
    "ManualProvenanceV1",
    "ManualValuationOverrideRequestV1",
    "PreparationError",
    "apply_conditional_terminal_growth_revision",
    "apply_manual_override",
    "derive_historical_metrics",
    "prepare_automatic_valuation",
]
