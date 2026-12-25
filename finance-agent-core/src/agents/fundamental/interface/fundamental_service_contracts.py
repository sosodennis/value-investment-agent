"""Agent-owned wire projections for the Fundamental service boundary."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from src.shared.artifacts.fundamental_contracts import (
    CONDITIONAL_ENTERPRISE_REQUIRED_UNESTABLISHED_CLAIMS,
    FundamentalIdentityV1,
    fundamental_json_digest,
    is_conditional_enterprise_node_id,
)


class FundamentalIdentityResolutionRequestV1(BaseModel):
    """Agent-owned request projection for selected-ticker identity resolution."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")

    @field_validator("ticker", mode="before")
    @classmethod
    def normalize_ticker(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


class FundamentalIdentitySourceEvidenceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    artifact_id: str = Field(min_length=1)
    source_id: Literal["sec-company-tickers", "sec-submissions", "sec-companyfacts"]
    source_uri: str = Field(min_length=1, max_length=2048)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    captured_at: datetime
    available_at: datetime
    media_type: Literal["application/json"]
    byte_count: int = Field(ge=0)

    @model_validator(mode="after")
    def timestamps_have_timezone(self) -> FundamentalIdentitySourceEvidenceV1:
        for name, value in (
            ("captured_at", self.captured_at),
            ("available_at", self.available_at),
        ):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must include a timezone")
        if self.artifact_id != (
            f"sec-identity-source-v1-{self.source_id}-{self.content_hash}"
        ):
            raise ValueError("identity source artifact identity differs")
        return self


class FundamentalIdentityResolutionV1(BaseModel):
    """Typed Agent projection of the service's verified identity result."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")
    identity: FundamentalIdentityV1
    mapping_version: Literal["sec-issuer-identity-v1"]
    source_evidence: tuple[FundamentalIdentitySourceEvidenceV1, ...] = Field(
        min_length=3, max_length=3
    )
    resolution_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def response_is_bound_to_evidence(self) -> FundamentalIdentityResolutionV1:
        expected_source_ids = {
            "sec-company-tickers",
            "sec-submissions",
            "sec-companyfacts",
        }
        if {source.source_id for source in self.source_evidence} != expected_source_ids:
            raise ValueError("identity response requires all SEC source evidence")
        if (
            self.identity.domicile != "US"
            or self.identity.reporting_basis != "us-gaap"
            or self.identity.currency != "USD"
        ):
            raise ValueError("SEC identity response must use the US GAAP/USD profile")
        if (
            self.identity.security_id != self.ticker
            or self.identity.share_class != self.ticker
        ):
            raise ValueError("identity response must retain the selected ticker key")
        payload = self.model_dump(mode="json", exclude={"resolution_digest"})
        canonical = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        if hashlib.sha256(canonical).hexdigest() != self.resolution_digest:
            raise ValueError("resolution_digest does not bind identity evidence")
        return self


class FundamentalActiveReleasePointerV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    profile_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    revision: int = Field(ge=1)
    activated_at: datetime


class FundamentalReleaseManifestProjectionV1(BaseModel):
    """Selection metadata only; the service retains and validates the full manifest."""

    model_config = ConfigDict(extra="ignore", frozen=True)
    profile_id: str = Field(min_length=1)
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    required_fields: tuple[str, ...] = Field(min_length=1)

    @field_validator("required_fields")
    @classmethod
    def fields_are_unique(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not field.strip() for field in value) or len(value) != len(set(value)):
            raise ValueError("release required fields must be nonempty and unique")
        return value


class FundamentalAutomaticModelBindingV1(BaseModel):
    """The service-owned model supported by this configured release."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    model_version: str = Field(min_length=1)

    @field_validator("model_version")
    @classmethod
    def version_is_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("automatic model version must be nonblank")
        return value


class FundamentalActiveReleaseV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    active: FundamentalActiveReleasePointerV1
    manifest: FundamentalReleaseManifestProjectionV1
    automatic_model: FundamentalAutomaticModelBindingV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def pointer_matches_manifest(self) -> FundamentalActiveReleaseV1:
        if (
            self.active.profile_id != self.manifest.profile_id
            or self.active.manifest_digest != self.manifest.manifest_digest
        ):
            raise ValueError("active release pointer does not match its manifest")
        return self


class FundamentalServiceResponseV1(BaseModel):
    """Shared response metadata plus an opaque, service-owned result projection."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    correlation_id: str = Field(min_length=1, max_length=128)
    contract_version: Literal["internal.v1"]
    schema_version: Literal["fundamental.v1"]
    result: dict[str, object]


class FundamentalEnterpriseResearchResultV1(BaseModel):
    """Typed boundary for the Service's conditional EV report."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    contract_version: Literal["fundamental.v1"]
    report: dict[str, object]
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def report_is_conditional_ev_only(
        self,
    ) -> FundamentalEnterpriseResearchResultV1:
        if self.report.get("scope") != "conditional_enterprise_value_only":
            raise ValueError("enterprise research must retain conditional EV scope")
        if self.report.get("protocol") != "conditional-enterprise-research-report-v1":
            raise ValueError("enterprise research report protocol is invalid")
        if fundamental_json_digest(self.report) != self.output_digest:
            raise ValueError("enterprise research output digest does not bind report")
        if not isinstance(
            self.report.get("identity_binding_snapshot_id"), str
        ) or not isinstance(
            self.report.get("identity_binding_snapshot_manifest_digest"), str
        ):
            raise ValueError(
                "enterprise research report requires a pinned identity snapshot"
            )
        unestablished_claims = self.report.get("unestablished_claims")
        if (
            not isinstance(unestablished_claims, list | tuple)
            or not all(isinstance(claim, str) for claim in unestablished_claims)
            or len(unestablished_claims) != len(set(unestablished_claims))
            or not set(CONDITIONAL_ENTERPRISE_REQUIRED_UNESTABLISHED_CLAIMS).issubset(
                unestablished_claims
            )
        ):
            raise ValueError(
                "enterprise research must preserve all unestablished claims"
            )
        results = self.report.get("results", ())
        if not isinstance(results, list | tuple) or not results:
            raise ValueError("enterprise research results must be a non-empty sequence")
        scenario_ids: set[str] = set()
        for result in results:
            if not isinstance(result, dict):
                raise ValueError(
                    "enterprise research scenario result must be an object"
                )
            scenario = result.get("scenario")
            if not isinstance(scenario, dict) or not isinstance(
                scenario.get("scenario_id"), str
            ):
                raise ValueError("enterprise research scenario identity is required")
            scenario_id = scenario["scenario_id"]
            if scenario_id in scenario_ids:
                raise ValueError(
                    "enterprise research scenario identities must be unique"
                )
            scenario_ids.add(scenario_id)
            nodes = result.get("nodes", ())
            if not isinstance(nodes, list | tuple):
                raise ValueError("enterprise research nodes must be a sequence")
            node_ids: set[str] = set()
            for node in nodes:
                if not isinstance(node, dict) or not isinstance(
                    node.get("node_id"), str
                ):
                    raise ValueError(
                        "enterprise research nodes must identify each node"
                    )
                node_id = node["node_id"]
                if node_id in node_ids or not is_conditional_enterprise_node_id(
                    node_id
                ):
                    raise ValueError(
                        "conditional EV report contains an unsupported node"
                    )
                node_ids.add(node_id)
            status = result.get("status")
            enterprise_value = result.get("enterprise_value")
            enterprise_nodes = [
                node for node in nodes if node.get("node_id") == "enterprise_value"
            ]
            if status == "provisional_conditional_enterprise_value":
                if (
                    not isinstance(enterprise_value, str)
                    or len(enterprise_nodes) != 1
                    or enterprise_nodes[0].get("value") != enterprise_value
                ):
                    raise ValueError(
                        "conditional EV value must match its calculation node"
                    )
            elif status == "abstained":
                if enterprise_value is not None or nodes:
                    raise ValueError(
                        "abstained enterprise scenarios cannot carry values"
                    )
            else:
                raise ValueError("enterprise scenario status is unsupported")
        return self


class FundamentalServiceErrorV1(BaseModel):
    """Stable error projection used by the typed client implementation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    correlation_id: str = Field(min_length=1, max_length=128)
    contract_version: Literal["internal.v1"]
    error: dict[str, object]


class FundamentalForwardEvidenceSourceV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    source_id: str = Field(min_length=1, max_length=256)
    source_url: str = Field(min_length=1, max_length=2048)
    publisher: str = Field(min_length=1, max_length=256)
    source_type: Literal[
        "issuer_guidance", "analyst_estimate", "debt_terms", "search_discovery"
    ]
    retained_passage: str = Field(min_length=20, max_length=8192)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    published_at: datetime
    retrieved_at: datetime
    license_status: Literal["approved", "unknown", "rejected"]
    license_reference: str | None = Field(default=None, max_length=2048)


class FundamentalForwardEvidenceClaimV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    claim_id: str = Field(min_length=1, max_length=256)
    issuer_id: str = Field(min_length=1, max_length=256)
    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")
    model_id: Literal["fcff_dcf", "transition_fcff_dcf"]
    metric: Literal[
        "revenue_growth",
        "operating_margin",
        "reinvestment_rate",
        "terminal_growth",
        "debt_term",
    ]
    assumption_path: str | None = Field(default=None, max_length=256)
    value: Decimal
    unit: Literal["ratio", "currency", "days", "text"]
    fiscal_period: str = Field(min_length=2, max_length=32)
    period_type: Literal["annual", "quarterly"]
    period_end: date
    extraction_method: Literal["structured_provider", "llm_from_source_passage"]
    source: FundamentalForwardEvidenceSourceV1
    status: Literal["accepted", "excluded"]
    issue_codes: tuple[str, ...] = ()
    exclusion_reasons: tuple[str, ...] = ()


class FundamentalForwardEvidenceBudgetPolicyV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    policy_version: str = "forward-evidence-policy-v2"
    max_search_queries: int = Field(default=2, ge=1, le=5)
    max_results_per_query: int = Field(default=5, ge=1, le=20)
    max_source_bytes: int = Field(default=120_000, ge=1_000, le=1_000_000)
    max_llm_claims: int = Field(default=8, ge=1, le=32)
    max_duration_ms: int = Field(default=15_000, ge=500, le=120_000)


class FundamentalForwardEvidenceUsageV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    search_queries: int = Field(default=0, ge=0)
    search_results: int = Field(default=0, ge=0)
    source_fetches: int = Field(default=0, ge=0)
    llm_calls: int = Field(default=0, ge=0)
    llm_input_bytes: int = Field(default=0, ge=0)
    llm_output_tokens: int | None = Field(default=None, ge=0)
    elapsed_ms: int = Field(default=0, ge=0)


class FundamentalForwardEvidenceReviewRefV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    artifact_id: str = Field(pattern=r"^forward-review-v1-[0-9a-f]{64}$")
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: Literal["application/json"] = "application/json"


class FundamentalForwardEvidenceReviewResultV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    contract_version: Literal["fundamental.v1"]
    status: Literal["prepared", "unsupported", "unavailable"]
    label: Literal["forward-looking external evidence"]
    policy_version: str
    automatic_preparation_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    claims: tuple[FundamentalForwardEvidenceClaimV1, ...] = ()
    accepted_claim_ids: tuple[str, ...] = ()
    excluded_claim_ids: tuple[str, ...] = ()
    issue_codes: tuple[str, ...] = ()
    budget: FundamentalForwardEvidenceBudgetPolicyV1
    usage: FundamentalForwardEvidenceUsageV1
    reference_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    review_ref: FundamentalForwardEvidenceReviewRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


__all__ = [
    "FundamentalForwardEvidenceReviewRefV1",
    "FundamentalIdentityResolutionRequestV1",
    "FundamentalIdentityResolutionV1",
    "FundamentalIdentitySourceEvidenceV1",
    "FundamentalServiceErrorV1",
    "FundamentalServiceResponseV1",
    "FundamentalForwardEvidenceSourceV1",
    "FundamentalForwardEvidenceClaimV1",
    "FundamentalForwardEvidenceBudgetPolicyV1",
    "FundamentalForwardEvidenceUsageV1",
    "FundamentalForwardEvidenceReviewResultV1",
]
