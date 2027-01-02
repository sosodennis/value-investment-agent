"""Pure Decimal valuation graphs for the initial Fundamental profiles."""

from __future__ import annotations

from datetime import UTC
from decimal import Decimal

from .capabilities.valuation.projection_api import project_enterprise_nodes
from .contracts import (
    CalculationArtifactV1,
    CalculationNodeV1,
    CalculationStatus,
    QualityStatus,
    TraceV1,
    ValuationInputV1,
)
from .numerical_policy import using_valuation_context
from .operating_projection import (
    OperatingProjectionError,
    resolve_operating_model,
)
from .serialization import sha256_digest


class CalculationRefusal(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


CALCULATOR_RESULT_VERSION = "calculator-v2"


def _artifact_digests(
    request: ValuationInputV1,
    *,
    equity: Decimal,
    per_share: Decimal,
    nodes: list[CalculationNodeV1],
) -> tuple[str, str]:
    expected_input_digest = sha256_digest(request.model_dump(exclude={"input_digest"}))
    if (
        request.input_digest is not None
        and request.input_digest != expected_input_digest
    ):
        raise CalculationRefusal(
            "INPUT_DIGEST_MISMATCH", "input_digest does not match the complete request"
        )
    result_hash = sha256_digest(
        {
            "input_digest": expected_input_digest,
            "intrinsic_value": equity,
            "per_share_value": per_share,
            "nodes": nodes,
            "model_version": request.model_version,
        }
    )
    return expected_input_digest, result_hash


def _node(
    node_id: str,
    formula: str,
    value: Decimal,
    unit: str,
    inputs: tuple[str, ...],
    *,
    source_refs: tuple[str, ...] = (),
) -> CalculationNodeV1:
    return CalculationNodeV1(
        node_id=node_id,
        formula=formula,
        inputs=inputs,
        value=value,
        unit=unit,
        trace=TraceV1(expression=formula, inputs=inputs, source_refs=source_refs),
    )


def calculation_result_hash(artifact: CalculationArtifactV1) -> str:
    return sha256_digest(
        artifact.model_dump(
            mode="python",
            exclude={
                "result_hash",
                "artifact_references",
                "evaluated_at",
                "correlation_id",
                # Caller-vs-policy precedence describes how the same resolved
                # inputs were supplied; it is not part of calculation identity.
                "policy_resolution",
            },
        )
    )


def with_calculation_result_hash(
    artifact: CalculationArtifactV1,
) -> CalculationArtifactV1:
    return artifact.model_copy(
        update={"result_hash": calculation_result_hash(artifact)}
    )


@using_valuation_context
def calculate(
    request: ValuationInputV1,
    *,
    correlation_id: str = "local",
    allow_provisional: bool = False,
) -> CalculationArtifactV1:
    try:
        resolve_operating_model(request.model_id, request.model_version)
    except OperatingProjectionError as error:
        raise CalculationRefusal(error.code, str(error)) from error
    quality_status = request.quality.status
    if quality_status is not QualityStatus.VERIFIED and not (
        allow_provisional and quality_status is QualityStatus.PROVISIONAL
    ):
        raise CalculationRefusal(
            "QUALITY_NOT_VERIFIED", "calculation requires verified quality"
        )
    if request.uncertainty.mode != "none":
        raise CalculationRefusal(
            "UNCERTAINTY_NOT_IMPLEMENTED",
            "explicit uncertainty controls must be executed by service orchestration",
        )
    wacc = request.assumptions.wacc
    growth = request.assumptions.terminal_growth
    forecast = request.assumptions.forecast
    bridge = request.assumptions.capital_bridge
    dated = request.model_version == f"{request.model_id}-v3"
    timeline = forecast.timeline if forecast is not None else None
    if dated != (timeline is not None):
        raise CalculationRefusal(
            "FORECAST_TIMING_POLICY_MISMATCH",
            "dated model requires its timeline; integer-period model cannot accept one",
        )
    if (
        timeline is not None
        and timeline.valuation_date
        != request.valuation_context.valuation_timestamp.astimezone(UTC).date()
    ):
        raise CalculationRefusal(
            "FORECAST_VALUATION_DATE_MISMATCH",
            "timeline must use the request valuation date in UTC",
        )
    if wacc is None or growth is None or forecast is None or bridge is None:
        raise CalculationRefusal(
            "ASSUMPTIONS_INCOMPLETE", "complete FCFF assumptions are required"
        )
    try:
        nodes = list(
            project_enterprise_nodes(
                forecast,
                wacc=wacc,
                terminal_growth=growth,
                historical_fact_ids=tuple(request.historical_facts),
                base_revenue_inputs=("assumptions.forecast.base_revenue",),
            )
        )
    except OperatingProjectionError as error:
        raise CalculationRefusal(error.code, str(error)) from error
    enterprise = nodes[-1].value
    assert enterprise is not None
    equity = (
        enterprise
        + bridge.cash
        + bridge.non_operating_assets
        - bridge.debt
        - bridge.preferred_stock
        - bridge.lease_liabilities
        - bridge.non_controlling_interest
    )
    per_share = equity / bridge.diluted_shares
    bridge_refs = tuple(
        ref
        for ref in (
            request.assumptions.trace.source_refs if request.assumptions.trace else ()
        )
        if ref.startswith("equity-bridge.v1:")
    )
    if len(bridge_refs) > 1:
        raise CalculationRefusal(
            "CAPITAL_BRIDGE_EVIDENCE_AMBIGUOUS",
            "calculation input has multiple capital bridge evidence digests",
        )
    nodes.extend(
        (
            _node(
                "diluted_shares",
                "as-of diluted shares from capital bridge assumptions",
                bridge.diluted_shares,
                "shares",
                ("assumptions.capital_bridge.diluted_shares",),
                source_refs=bridge_refs,
            ),
            _node(
                "equity_value",
                "enterprise_value + cash + non_operating_assets - debt - preferred - leases - NCI",
                equity,
                "currency",
                (
                    "enterprise_value",
                    "assumptions.capital_bridge.cash",
                    "assumptions.capital_bridge.non_operating_assets",
                    "assumptions.capital_bridge.debt",
                    "assumptions.capital_bridge.lease_liabilities",
                    "assumptions.capital_bridge.preferred_stock",
                    "assumptions.capital_bridge.non_controlling_interest",
                ),
                source_refs=bridge_refs,
            ),
            _node(
                "per_share_value",
                "equity_value / diluted_shares",
                per_share,
                "currency/share",
                ("equity_value", "diluted_shares"),
                source_refs=bridge_refs,
            ),
        )
    )
    expected_input_digest = sha256_digest(request.model_dump(exclude={"input_digest"}))
    if (
        request.input_digest is not None
        and request.input_digest != expected_input_digest
    ):
        raise CalculationRefusal(
            "INPUT_DIGEST_MISMATCH", "input_digest does not match the complete request"
        )
    input_digest = expected_input_digest
    result = CalculationArtifactV1(
        contract_version="fundamental.v1",
        calculation_version="calculator-v3-dated-fcff"
        if dated
        else CALCULATOR_RESULT_VERSION,
        calculation_status=CalculationStatus.COMPLETED,
        quality_status=quality_status,
        issue_codes=(
            "UNIFORM_FCFF_ACCRUAL_ASSUMPTION",
            "ANNUAL_GORDON_TERMINAL_APPROXIMATION",
        )
        if dated
        else (),
        input_digest=input_digest,
        intrinsic_value=equity,
        per_share_value=per_share,
        nodes=tuple(nodes),
        assumptions=request.assumptions,
        policy_id=request.policy_id,
        model_version=request.model_version,
        policy_version=request.provenance.policy_version,
        snapshot_id=request.valuation_context.data_snapshot_id,
        valuation_timestamp=request.valuation_context.valuation_timestamp,
        evaluated_at=request.valuation_context.valuation_timestamp,
        correlation_id=correlation_id,
        result_hash="0" * 64,
    )
    return with_calculation_result_hash(result)


def validate(request: ValuationInputV1) -> ValuationInputV1:
    return request if request.input_digest is not None else request.with_digest()
