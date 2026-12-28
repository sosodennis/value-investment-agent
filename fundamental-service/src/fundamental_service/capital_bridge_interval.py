"""Candidate Decimal interval calculations pending trusted release admission."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import Field, model_validator

from .calculator import CalculationRefusal, calculate
from .contracts import CalculationArtifactV1, StrictModel, ValuationInputV1
from .equity_bridge import CapitalBridgeEvidenceV1
from .numerical_policy import using_valuation_context
from .serialization import sha256_digest


class CapitalBridgeIntervalError(ValueError):
    """A capital interval cannot be admitted against the prepared bridge."""


class CapitalBridgeAssetSourceRefV1(StrictModel):
    artifact_id: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class CapitalBridgeAssetValueBoundV1(StrictModel):
    """An unadmitted source-bound candidate range for non-operating assets."""

    contract_version: Literal["capital-asset-value-bound-candidate.v1"] = (
        "capital-asset-value-bound-candidate.v1"
    )
    admission_status: Literal["unadmitted_candidate"] = "unadmitted_candidate"
    issuer_id: str = Field(min_length=1)
    security_id: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)
    valuation_timestamp: datetime
    snapshot_id: str = Field(min_length=1)
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    lower_bound: Decimal = Field(ge=0)
    upper_bound: Decimal = Field(ge=0)
    basis: Literal["economic_value", "carrying_amount"]
    policy_id: str = Field(min_length=1)
    policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    equity_tolerance: Decimal = Field(ge=0)
    per_share_tolerance: Decimal = Field(ge=0)
    qualitative_triggers: tuple[str, ...] = ()
    source_refs: tuple[CapitalBridgeAssetSourceRefV1, ...] = Field(min_length=1)
    decision_artifact_id: str = Field(min_length=1)
    evidence_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def validate_bound_identity(self) -> CapitalBridgeAssetValueBoundV1:
        if (
            self.valuation_timestamp.tzinfo is None
            or self.valuation_timestamp.utcoffset() is None
        ):
            raise ValueError("asset value bound timestamp must include a timezone")
        if any(
            not value.is_finite()
            for value in (
                self.lower_bound,
                self.upper_bound,
                self.equity_tolerance,
                self.per_share_tolerance,
            )
        ):
            raise ValueError("asset value bounds and tolerances must be finite")
        if self.lower_bound > self.upper_bound:
            raise ValueError("asset value lower bound cannot exceed its upper bound")
        if len({source.artifact_id for source in self.source_refs}) != len(
            self.source_refs
        ):
            raise ValueError("asset value source artifact ids must be unique")
        if self.evidence_digest != self.digest_for(self):
            raise ValueError("asset value bound digest does not match its content")
        return self

    @staticmethod
    def digest_for(value: CapitalBridgeAssetValueBoundV1) -> str:
        payload = value.model_dump(mode="json", exclude={"evidence_digest"})
        return sha256_digest(payload)

    @classmethod
    def create(cls, **payload: Any) -> CapitalBridgeAssetValueBoundV1:
        source_refs = tuple(
            source
            if isinstance(source, CapitalBridgeAssetSourceRefV1)
            else CapitalBridgeAssetSourceRefV1.model_validate(source)
            for source in payload.get("source_refs", ())
        )
        draft = cls.model_construct(
            **{**payload, "source_refs": source_refs}, evidence_digest="0" * 64
        )
        return cls.model_validate(
            {
                **draft.model_dump(mode="python"),
                "evidence_digest": cls.digest_for(draft),
            }
        )


class CapitalBridgeIntervalCalculationV1(StrictModel):
    """Two calculator replays retained as unadmitted candidate endpoints."""

    contract_version: Literal["capital-bridge-interval-candidate.v1"] = (
        "capital-bridge-interval-candidate.v1"
    )
    admission_status: Literal["unadmitted_candidate"] = "unadmitted_candidate"
    status: Literal["candidate_range"] = "candidate_range"
    base_input: ValuationInputV1
    bridge_evidence: CapitalBridgeEvidenceV1
    asset_value_bound: CapitalBridgeAssetValueBoundV1
    data_release_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    lower_input: ValuationInputV1
    upper_input: ValuationInputV1
    lower_calculation: CalculationArtifactV1
    upper_calculation: CalculationArtifactV1
    single_point_disposition: Literal[
        "within_policy", "range_only", "qualitative_override"
    ]
    result_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def endpoints_bind_to_source_bound(self) -> CapitalBridgeIntervalCalculationV1:
        _require_interval_bridge(
            self.base_input, self.bridge_evidence, self.asset_value_bound
        )
        base_trace = self.base_input.assumptions.trace
        if self.base_input.input_digest is None or base_trace is None:
            raise ValueError("capital interval requires a digest-bound base input")
        if not self.bridge_evidence.is_bound_to_input(
            self.base_input.input_digest, base_trace.source_refs
        ):
            raise ValueError(
                "capital interval must retain its prepared bridge evidence"
            )
        if (
            self.data_release_manifest_digest
            != self.base_input.valuation_context.data_release_manifest_digest
            or self.data_release_manifest_digest
            != self.asset_value_bound.data_release_manifest_digest
        ):
            raise ValueError("capital interval must retain its exact data release")
        bound_ref = (
            "capital-asset-value-bound-candidate.v1:"
            f"{self.asset_value_bound.evidence_digest}"
        )
        lower_bridge = self.lower_input.assumptions.capital_bridge
        upper_bridge = self.upper_input.assumptions.capital_bridge
        if lower_bridge is None or upper_bridge is None:
            raise ValueError("capital interval endpoints require FCFF assumptions")
        if (
            self.lower_input.input_digest is None
            or self.upper_input.input_digest is None
            or self.lower_calculation.input_digest != self.lower_input.input_digest
            or self.upper_calculation.input_digest != self.upper_input.input_digest
        ):
            raise ValueError("interval calculations must bind to endpoint inputs")
        if (
            lower_bridge.non_operating_assets != self.asset_value_bound.lower_bound
            or upper_bridge.non_operating_assets != self.asset_value_bound.upper_bound
        ):
            raise ValueError("interval inputs must use the source-bound endpoints")
        if any(
            endpoint.assumptions.trace is None
            or bound_ref not in endpoint.assumptions.trace.source_refs
            for endpoint in (self.lower_input, self.upper_input)
        ):
            raise ValueError("interval endpoints must retain the asset bound reference")
        lower_equity = self.lower_calculation.intrinsic_value
        upper_equity = self.upper_calculation.intrinsic_value
        lower_per_share = self.lower_calculation.per_share_value
        upper_per_share = self.upper_calculation.per_share_value
        if any(
            value is None
            for value in (lower_equity, upper_equity, lower_per_share, upper_per_share)
        ):
            raise ValueError("interval endpoints require equity and per-share values")
        assert lower_equity is not None
        assert upper_equity is not None
        assert lower_per_share is not None
        assert upper_per_share is not None
        if lower_equity > upper_equity or lower_per_share > upper_per_share:
            raise ValueError("capital interval endpoints must be ordered")
        if self.single_point_disposition != _single_point_disposition(
            self.asset_value_bound,
            lower_equity=lower_equity,
            upper_equity=upper_equity,
            lower_per_share=lower_per_share,
            upper_per_share=upper_per_share,
        ):
            raise ValueError("single-point disposition must match the frozen policy")
        if self.result_digest != self.digest_for(self):
            raise ValueError("capital interval digest does not match its content")
        return self

    @staticmethod
    def digest_for(value: CapitalBridgeIntervalCalculationV1) -> str:
        payload = value.model_dump(mode="json", exclude={"result_digest"})
        return sha256_digest(payload)

    @classmethod
    def create(cls, **payload: Any) -> CapitalBridgeIntervalCalculationV1:
        draft = cls.model_construct(**payload, result_digest="0" * 64)
        return cls.model_validate(
            {
                **draft.model_dump(mode="python"),
                "result_digest": cls.digest_for(draft),
            }
        )


def _require_interval_bridge(
    request: ValuationInputV1,
    bridge_evidence: CapitalBridgeEvidenceV1,
    asset_value_bound: CapitalBridgeAssetValueBoundV1,
) -> None:
    assumptions = request.assumptions.capital_bridge
    trace = request.assumptions.trace
    if assumptions is None or trace is None or request.input_digest is None:
        raise CapitalBridgeIntervalError(
            "interval calculation requires a digest-bound FCFF input and bridge trace"
        )
    if bridge_evidence.currency != request.identity.currency:
        raise CapitalBridgeIntervalError(
            "capital bridge evidence currency does not match the valuation input"
        )
    if not bridge_evidence.is_bound_to_input(request.input_digest, trace.source_refs):
        raise CapitalBridgeIntervalError(
            "capital bridge evidence is not bound to the prepared input"
        )
    if (
        request.valuation_context.data_release_manifest_digest is None
        or bridge_evidence.issuer_id != request.identity.issuer_id
        or bridge_evidence.security_id != request.identity.security_id
        or bridge_evidence.model_id != request.model_id
        or bridge_evidence.model_version != request.model_version
        or bridge_evidence.valuation_timestamp
        != request.valuation_context.valuation_timestamp
        or bridge_evidence.snapshot_id != request.valuation_context.data_snapshot_id
        or bridge_evidence.data_release_manifest_digest
        != request.valuation_context.data_release_manifest_digest
    ):
        raise CapitalBridgeIntervalError(
            "capital bridge evidence does not match the prepared cutoff or release"
        )
    if asset_value_bound.currency != request.identity.currency:
        raise CapitalBridgeIntervalError(
            "asset value bound currency does not match the valuation input"
        )
    required_roles = {
        row.role: row
        for row in bridge_evidence.roles
        if row.role in bridge_evidence.required_roles
    }
    supporting_roles = {
        row.role: row
        for row in bridge_evidence.roles
        if row.role in bridge_evidence.supporting_roles
    }
    missing_roles = tuple(
        sorted(
            role
            for role, row in required_roles.items()
            if role != "non_operating_assets"
            and row.status not in {"present", "not_applicable"}
        )
    )
    missing_support = tuple(
        sorted(
            role
            for role, row in supporting_roles.items()
            if row.status not in {"present", "not_applicable"}
        )
    )
    non_operating = required_roles.get("non_operating_assets")
    if non_operating is None or non_operating.status not in {"present", "missing"}:
        raise CapitalBridgeIntervalError(
            "non-operating asset value must be present or missing before interval admission"
        )
    if missing_roles or missing_support:
        missing = ", ".join((*missing_roles, *missing_support))
        raise CapitalBridgeIntervalError(
            f"capital interval refuses incomplete roles: {missing}"
        )
    if asset_value_bound.basis != "economic_value":
        raise CapitalBridgeIntervalError(
            "asset interval requires an admitted economic-value bound"
        )
    if not asset_value_bound.source_refs:
        raise CapitalBridgeIntervalError("asset interval requires source evidence")
    if (
        asset_value_bound.issuer_id != request.identity.issuer_id
        or asset_value_bound.security_id != request.identity.security_id
        or asset_value_bound.currency != request.identity.currency
        or asset_value_bound.currency != bridge_evidence.currency
        or asset_value_bound.model_id != request.model_id
        or asset_value_bound.model_version != request.model_version
        or asset_value_bound.valuation_timestamp
        != request.valuation_context.valuation_timestamp
        or asset_value_bound.snapshot_id != request.valuation_context.data_snapshot_id
        or asset_value_bound.snapshot_manifest_digest
        != bridge_evidence.snapshot_manifest_digest
        or asset_value_bound.data_release_manifest_digest
        != request.valuation_context.data_release_manifest_digest
    ):
        raise CapitalBridgeIntervalError(
            "asset value bound does not match the prepared cutoff or release"
        )


@using_valuation_context
def _single_point_disposition(
    bound: CapitalBridgeAssetValueBoundV1,
    *,
    lower_equity: Decimal,
    upper_equity: Decimal,
    lower_per_share: Decimal,
    upper_per_share: Decimal,
) -> Literal["within_policy", "range_only", "qualitative_override"]:
    if bound.qualitative_triggers:
        return "qualitative_override"
    if (
        upper_equity - lower_equity <= bound.equity_tolerance
        and upper_per_share - lower_per_share <= bound.per_share_tolerance
    ):
        return "within_policy"
    return "range_only"


def _endpoint_input(
    request: ValuationInputV1,
    *,
    asset_value: Decimal,
    asset_value_bound: CapitalBridgeAssetValueBoundV1,
) -> ValuationInputV1:
    bridge = request.assumptions.capital_bridge
    trace = request.assumptions.trace
    assert bridge is not None and trace is not None
    bound_ref = (
        f"capital-asset-value-bound-candidate.v1:{asset_value_bound.evidence_digest}"
    )
    assumptions = request.assumptions.model_copy(
        update={
            "capital_bridge": bridge.model_copy(
                update={"non_operating_assets": asset_value}
            ),
            "trace": trace.model_copy(
                update={"source_refs": tuple(sorted({*trace.source_refs, bound_ref}))}
            ),
        }
    )
    return request.model_copy(
        update={"assumptions": assumptions, "input_digest": None}
    ).with_digest()


def calculate_capital_bridge_interval(
    request: ValuationInputV1,
    *,
    bridge_evidence: CapitalBridgeEvidenceV1,
    asset_value_bound: CapitalBridgeAssetValueBoundV1,
    allow_provisional: bool = False,
    correlation_id: str = "local",
) -> CapitalBridgeIntervalCalculationV1:
    """Replay the calculator without granting trusted-release authority."""
    if request.uncertainty.mode != "none":
        raise CapitalBridgeIntervalError(
            "interval endpoint replay requires an explicit deterministic input"
        )
    _require_interval_bridge(request, bridge_evidence, asset_value_bound)
    lower_input = _endpoint_input(
        request,
        asset_value=asset_value_bound.lower_bound,
        asset_value_bound=asset_value_bound,
    )
    upper_input = _endpoint_input(
        request,
        asset_value=asset_value_bound.upper_bound,
        asset_value_bound=asset_value_bound,
    )
    try:
        lower_calculation = calculate(
            lower_input,
            correlation_id=correlation_id,
            allow_provisional=allow_provisional,
        )
        upper_calculation = calculate(
            upper_input,
            correlation_id=correlation_id,
            allow_provisional=allow_provisional,
        )
    except CalculationRefusal as error:
        raise CapitalBridgeIntervalError(
            f"calculator refused interval endpoint: {error.code}"
        ) from error
    lower_equity = lower_calculation.intrinsic_value
    upper_equity = upper_calculation.intrinsic_value
    lower_per_share = lower_calculation.per_share_value
    upper_per_share = upper_calculation.per_share_value
    if any(
        value is None
        for value in (lower_equity, upper_equity, lower_per_share, upper_per_share)
    ):
        raise CapitalBridgeIntervalError(
            "calculator endpoint omitted equity or per-share output"
        )
    assert lower_equity is not None
    assert upper_equity is not None
    assert lower_per_share is not None
    assert upper_per_share is not None
    return CapitalBridgeIntervalCalculationV1.create(
        base_input=request,
        bridge_evidence=bridge_evidence,
        asset_value_bound=asset_value_bound,
        data_release_manifest_digest=(
            request.valuation_context.data_release_manifest_digest
        ),
        lower_input=lower_input,
        upper_input=upper_input,
        lower_calculation=lower_calculation,
        upper_calculation=upper_calculation,
        single_point_disposition=_single_point_disposition(
            asset_value_bound,
            lower_equity=lower_equity,
            upper_equity=upper_equity,
            lower_per_share=lower_per_share,
            upper_per_share=upper_per_share,
        ),
    )
