"""One-shot source preparation outside the serving API request path."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, Protocol

from pydantic import Field, model_validator

from .source_plan_contracts import (
    SOURCE_PREPARATION_PLAN,
    AutomaticSourcePreparationPlanV1,
    SourcePreparationPlan,
    SourcePreparationPlanV2,
)
from .current_preparation import (
    CurrentSourcePreparation,
    CurrentSourcePreparationPublicationV1,
    CurrentSourcePreparationRequestV1,
)
from .automatic_mapping import AutomaticMappingDecisionV1
from .automatic_mapping_batch import (
    AutomaticMappingBatchDecisionV1,
    AutomaticMappingBatchRequestV1,
)
from .automatic_source_mapping import (
    AutomaticSourceMappingAuthority,
    original_selection_at,
)
from .automatic_data_release import (
    AutomaticDataReleasePolicyV1,
    AutomaticDataReleaseService,
)
from .preparation_release import (
    assemble_preparation_release,
    read_preparation_release_artifact,
)

from .application import FundamentalApplication
from .equity_award_evidence import (
    EQUITY_DILUTION_ARTIFACT_ROLE,
    EQUITY_DILUTION_ARTIFACT_ROLE_V2,
    EQUITY_DILUTION_ARTIFACT_ROLES,
    EquityDilutionEvidence,
    EquityDilutionEvidenceV1,
    EquityDilutionEvidenceV2,
    verify_dilution_fact_bindings,
)
from .equity_coverage import (
    AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE,
    EMPTY_AWARD_COVERAGE_ROLES,
    AutomaticEmptyAwardCoverageV1,
    SignedEmptyAwardCoverageV1,
    read_empty_award_coverage,
    produce_automatic_empty_award_coverage,
    verify_empty_award_coverage,
)
from .quote_admission import QuoteAdmissionV1
from .annual_history import AnnualHistoryError, resolve_annual_history
from .contracts import (
    CanonicalFactV1,
    QualityStatus,
    SecIntegrityEvidenceV1,
    SecIngestionResponseV1,
    SecMappingReferenceV1,
    SnapshotResolutionV1,
    SourceRole,
    SourceSnapshotV1,
    StrictModel,
    ValuationEvidenceReadRequestV1,
)
from .data_releases import (
    ArtifactRefV1,
    DataReleaseActivationRequestV1,
    DataReleaseCandidatePublishRequestV1,
    DataReleaseError,
    DataReleaseManifestV1,
    DataReleaseTrustRootsV1,
)
from .facts import CanonicalMappingV1, canonical_fact_digest
from .operations import ServiceError, guard_execution_deadline
from .history_composition import compose_original_history
from .issuer_market_preparation import (
    IssuerMarketPreparation,
    IssuerMarketPreparationEvidenceV1,
)
from .release_runner import DataReleaseCanaryRunner
from .market_policy_deployment import MarketPolicyDeployment
from .policies import MetadataPolicyRepository, PolicyRecordV1
from .replay import ArtifactPublicationV1
from .uncertainty import UncertaintyReportV1
from .mapping_input_storage import read_mapping_batch_input
from .mapping_input_identity import MappingInputDigests
from .original_issuer import OriginalIssuerEvidenceChecks
from .serialization import canonical_bytes, sha256_digest
from .process_output import write_stdout
from .source_acquisition import SecAcquisitionUseCase
from .snapshots import SnapshotError
from .public_acquisition import (
    PostgresPublicCaptureLock,
    PublicSourceAcquisition,
    PublicSourceAcquisitionEvidenceV1,
    PublicSourceCutoffV1,
)
from .quote_capture import quote_preparation_source_adapter
from .source_admission import SourceAdmissionV1
from .public_admission import (
    PublicSourceAdmission,
    PublicSourceAdmissionEvidenceV1,
)
from .valuation_preparation import AutomaticValuationPreparationV1
from .valuation_requirements import select_released_facts
from .conditional_capital_preparation import (
    ConditionalCapitalBindingV1,
    bind_conditional_capital_recipe,
)
from .conditional_reinvestment_preparation import (
    ConditionalReinvestmentBindingV1,
    prepare_conditional_reinvestment,
)
from .conditional_reinvestment_release import validate_reinvestment_assumption_document
from .valuation_release_inputs import valuation_input_requirements
from .valuation_fact_evidence import (
    SourceMappingRefusalV1,
    SourceFactEvidenceInventoryV1,
    build_source_fact_inventory,
)
from .working_capital import assess_composite_working_capital
from .working_capital_preparation import (
    WorkingCapitalBindingV1,
    bind_working_capital_recipe,
)


class SourceAcquisitionOutcomeV1(StrictModel):
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    accession_number: str | None = None
    quality_status: QualityStatus | None
    snapshot_id: str | None = None
    manifest_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    source_coverage_status: QualityStatus | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    mapping_evidence_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def outcome_matches_evidence(self) -> SourceAcquisitionOutcomeV1:
        if (self.snapshot_id is None) != (self.manifest_digest is None):
            raise ValueError("acquisition snapshot identity and digest must be paired")
        if self.quality_status is None and (
            not self.issue_codes or self.snapshot_id is not None
        ):
            raise ValueError("failed acquisition requires issues without a snapshot")
        if self.quality_status is QualityStatus.VERIFIED and self.snapshot_id is None:
            raise ValueError("verified acquisition requires a stored snapshot")
        if self.source_coverage_status is not None and self.snapshot_id is None:
            raise ValueError("source coverage requires a stored snapshot")
        if (
            self.quality_status is QualityStatus.VERIFIED
            and self.source_coverage_status is not None
            and self.source_coverage_status is not QualityStatus.VERIFIED
        ):
            raise ValueError("verified acquisition requires verified source coverage")
        for values in (self.issue_codes, self.missing_evidence):
            if values != tuple(sorted(set(values))):
                raise ValueError("acquisition diagnostics must be canonical")
        return self


class SourcePreparationAcquisitionsV1(StrictModel):
    plan_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_outcomes: tuple[SourceAcquisitionOutcomeV1, ...] = Field(
        min_length=1, max_length=6
    )


class SourcePreparationEvidenceV1(StrictModel):
    protocol: Literal["source-preparation-v1"] = "source-preparation-v1"
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    plan_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_plan_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    working_capital_binding_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_capital_binding_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    conditional_reinvestment_binding_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    issuer_market_preparation_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    market_policy_deployment_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    automatic_release_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    status: Literal["prepared", "blocked", "calculated", "release_required"]
    snapshot_id: str | None = None
    snapshot_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    data_release_manifest_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$"
    )
    issue_codes: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    source_outcomes: tuple[SourceAcquisitionOutcomeV1, ...] = Field(
        default=(), max_length=6, exclude_if=lambda value: not value
    )
    public_source_outcomes: tuple[PublicSourceAcquisitionEvidenceV1, ...] = Field(
        default=(), max_length=32, exclude_if=lambda value: not value
    )
    source_admission_outcomes: tuple[PublicSourceAdmissionEvidenceV1, ...] = Field(
        default=(), max_length=32, exclude_if=lambda value: not value
    )
    prepared_release_refs: tuple[ArtifactRefV1, ...] = Field(
        default=(), max_length=64, exclude_if=lambda value: not value
    )
    public_source_cutoff: PublicSourceCutoffV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    fact_evidence_inventory: SourceFactEvidenceInventoryV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    preparation: AutomaticValuationPreparationV1 | None = None
    calculation: UncertaintyReportV1 | None = None

    @model_validator(mode="after")
    def outcome_matches_evidence(self) -> SourcePreparationEvidenceV1:
        inventory = self.fact_evidence_inventory
        if inventory is not None and (
            self.snapshot_manifest_digest is None
            or inventory.snapshot_manifest_digest != self.snapshot_manifest_digest
        ):
            raise ValueError("fact evidence inventory requires its exact snapshot")
        automatic = self.automatic_release_ref
        if automatic is not None and (
            automatic.role
            not in {
                "automatic-release-decision-v1",
                "automatic-release-assembly-failure-v1",
            }
            or automatic.media_type != "application/json"
            or self.snapshot_id is None
        ):
            raise ValueError("automatic release decision requires its exact snapshot")
        capital = self.conditional_capital_binding_ref
        if capital is not None and (
            capital.role != "conditional-capital-binding-v1"
            or capital.media_type != "application/json"
            or self.snapshot_id is None
        ):
            raise ValueError("capital binding requires its snapshot and JSON artifact")
        reinvestment = self.conditional_reinvestment_binding_ref
        if reinvestment is not None and (
            reinvestment.role != "conditional-reinvestment-binding-v1"
            or reinvestment.media_type != "application/json"
            or self.snapshot_id is None
        ):
            raise ValueError("forward binding requires its snapshot and JSON artifact")
        deployment = self.market_policy_deployment_ref
        if deployment is not None and (
            deployment.role != "market-policy-deployment-v1"
            or deployment.media_type != "application/json"
            or self.snapshot_id is None
            or self.data_release_manifest_digest is None
        ):
            raise ValueError("market policy publication requires its exact release")
        market_ref = self.issuer_market_preparation_ref
        if market_ref is not None and (
            market_ref.role != "issuer-market-preparation-v1"
            or market_ref.media_type != "application/json"
            or self.snapshot_id is None
        ):
            raise ValueError(
                "issuer market evidence must bind a snapshot and JSON artifact"
            )
        if len({item.request.digest for item in self.source_admission_outcomes}) != len(
            self.source_admission_outcomes
        ) or (
            self.status != "blocked"
            and any(item.issue_codes for item in self.source_admission_outcomes)
        ):
            raise ValueError(
                "source admission outcomes require distinct evidenced decisions"
            )
        if self.public_source_cutoff is not None and (
            self.public_source_cutoff.captures != self.public_source_outcomes
        ):
            raise ValueError("current report must retain every cutoff capture")
        if self.status != "blocked" and any(
            outcome.issues_at(self.public_source_cutoff.valuation_at)
            if self.public_source_cutoff is not None
            else outcome.issue_codes
            for outcome in self.public_source_outcomes
        ):
            raise ValueError("unavailable required public sources block preparation")
        if len(
            {outcome.request.digest for outcome in self.public_source_outcomes}
        ) != len(self.public_source_outcomes):
            raise ValueError("public source outcomes must retain distinct requests")
        if self.source_plan_ref is not None and (
            self.source_plan_ref.content_hash != self.plan_digest
            or self.source_plan_ref.media_type != "application/json"
            or self.source_plan_ref.role
            not in {"source-preparation-plan-v2", "automatic-source-preparation-v1"}
        ):
            raise ValueError("source plan reference must bind the canonical input")
        if len({outcome.request_digest for outcome in self.source_outcomes}) != len(
            self.source_outcomes
        ):
            raise ValueError("source outcomes must retain distinct requests")
        if self.status != "blocked" and any(
            outcome.quality_status is not QualityStatus.VERIFIED
            for outcome in self.source_outcomes
        ):
            raise ValueError("unavailable source integrity requires a blocked outcome")
        if (self.snapshot_id is None) != (self.snapshot_manifest_digest is None):
            raise ValueError("snapshot identity and digest must be paired")
        if self.prepared_release_refs and (
            self.status != "release_required"
            or self.snapshot_id is None
            or self.prepared_release_refs
            != tuple(
                sorted(self.prepared_release_refs, key=lambda ref: ref.artifact_id)
            )
            or len({ref.artifact_id for ref in self.prepared_release_refs})
            != len(self.prepared_release_refs)
        ):
            raise ValueError(
                "prebuilt release evidence must be canonical and bind an unreleased snapshot"
            )
        if self.prepared_release_refs:
            roles = tuple(ref.role for ref in self.prepared_release_refs)
            if (
                sum(role in EQUITY_DILUTION_ARTIFACT_ROLES for role in roles) != 1
                or sum(role in EMPTY_AWARD_COVERAGE_ROLES for role in roles) != 1
                or roles.count("equity-quote-source-admission-v1") > 1
                or any(
                    ref.media_type != "application/json"
                    for ref in self.prepared_release_refs
                    if ref.role
                    in {
                        *EQUITY_DILUTION_ARTIFACT_ROLES,
                        *EMPTY_AWARD_COVERAGE_ROLES,
                        "equity-quote-source-admission-v1",
                    }
                )
            ):
                raise ValueError(
                    "empty-award release bundle requires one supported coverage and dilution artifact with at most one quote admission"
                )
        if self.preparation is not None and (
            self.snapshot_id is None or self.data_release_manifest_digest is None
        ):
            raise ValueError("preparation must retain its snapshot and release")
        if self.status == "release_required" and (
            self.snapshot_id is None or self.preparation is not None
        ):
            raise ValueError("release_required must retain the unreleased snapshot")
        if (self.status == "calculated") != (self.calculation is not None):
            raise ValueError("calculated status must match calculation evidence")
        if self.status in {"prepared", "calculated"} and (
            self.preparation is None or self.preparation.status != "prepared"
        ):
            raise ValueError("calculation flow requires a prepared valuation")
        return self


class PreparationArtifactWriter(Protocol):
    def put_with_receipt(
        self,
        artifact_id: str,
        value: object,
        dependency_hashes: tuple[str, ...] = (),
    ) -> ArtifactPublicationV1: ...


class PreparationMetadataReader(Protocol):
    def get_mapping(self, mapping_id: str) -> CanonicalMappingV1: ...

    def get_data_release_manifest(
        self, manifest_digest: str
    ) -> DataReleaseManifestV1 | None: ...


_EVIDENCE_MISS_CODES = frozenset(
    {
        "DATA_RELEASE_NOT_ACTIVE",
        "DATA_RELEASE_FIELDS_UNAVAILABLE",
        "SNAPSHOT_NOT_FOUND",
    }
)


@dataclass(frozen=True)
class _PreparedPlanFacts:
    plan_digest: str
    snapshot_manifest_digest: str
    mapping_groups: tuple[tuple[SecMappingReferenceV1, ...], ...]
    facts: tuple[CanonicalFactV1, ...]

    def require_scope(
        self, plan: SourcePreparationPlan, snapshot: SourceSnapshotV1
    ) -> None:
        if (
            self.plan_digest != plan.digest
            or self.snapshot_manifest_digest != snapshot.manifest_digest
        ):
            raise ValueError("prepared facts differ from the exact plan and snapshot")


class SourcePreparationRunner:
    def __init__(
        self,
        *,
        application: FundamentalApplication,
        metadata: PreparationMetadataReader,
        acquisition: SecAcquisitionUseCase | None,
        artifacts: PreparationArtifactWriter,
        canary: DataReleaseCanaryRunner | None,
        public_acquisition: PublicSourceAcquisition | None = None,
        public_admission: PublicSourceAdmission | None = None,
        issuer_market_preparation: IssuerMarketPreparation | None = None,
        market_policy_deployment: MarketPolicyDeployment | None = None,
        automatic_release: AutomaticDataReleaseService | None = None,
        automatic_release_policy: AutomaticDataReleasePolicyV1 | None = None,
    ) -> None:
        self._application = application
        self._metadata = metadata
        self._acquisition = acquisition
        self._artifacts = artifacts
        self._canary = canary
        self._market_policy_deployment = market_policy_deployment
        self._public_acquisition = public_acquisition
        self._public_admission = public_admission
        self._issuer_market_preparation = issuer_market_preparation
        if (automatic_release is None) != (automatic_release_policy is None):
            raise ValueError("automatic release requires its deployment policy")
        self._automatic_release = automatic_release
        self._automatic_release_policy = automatic_release_policy
        self._mapping_inputs: ContextVar[
            tuple[OriginalIssuerEvidenceChecks, MappingInputDigests] | None
        ] = ContextVar("source-preparation-mapping-inputs", default=None)

    def _plan_mappings(
        self,
        plan: SourcePreparationPlan,
        *,
        acquisitions: tuple[SecIngestionResponseV1 | None, ...] | None = None,
    ) -> tuple[tuple[SecMappingReferenceV1, ...], ...] | None:
        if isinstance(plan, SourcePreparationPlanV2):
            return tuple(request.mappings for request in plan.ingestions)
        if self._acquisition is None:
            return None
        originals, identities = self._mapping_inputs.get() or (None, None)
        groups = []
        if acquisitions is None:
            acquisitions = tuple(
                self._acquisition.retained_acquisition(request)
                for request in plan.ingestions
            )
        for request, retained in zip(plan.ingestions, acquisitions, strict=True):
            if (
                retained is None
                or retained.snapshot_id is None
                or retained.mapping_evidence_ref is None
            ):
                return None
            snapshot = self._application.snapshot(retained.snapshot_id)
            if (
                snapshot.manifest_digest != retained.manifest_digest
                or snapshot.coverage_status is not QualityStatus.VERIFIED
            ):
                return None
            artifacts = self._application.artifact_store
            record = artifacts.get(retained.mapping_evidence_ref)
            if record.status != "valid" or record.retention != "evidence":
                raise ValueError(
                    "automatic preparation requires valid retained mapping evidence"
                )
            batch = AutomaticMappingBatchDecisionV1.model_validate_json(
                artifacts.read(record.artifact_id)
            )
            _, batch_input = read_mapping_batch_input(
                batch.input_digest,
                AutomaticMappingBatchRequestV1,
                artifacts=artifacts,
                original_checks=originals,
                input_digests=identities,
            )
            if (
                batch_input.original.source.cik != request.cik
                or batch_input.original.source.accession_number
                != request.filing.accession_number
                or batch_input.original.decision_at != original_selection_at(request)
                or batch_input.security_identity != request.identity
                or batch_input.evaluator_id != request.evaluator_id
                or batch_input.mapping_version != request.mapping_version
                or batch_input.source_revision != batch.source_revision
                or batch_input.model_version != batch.model_version
                or batch_input.requirements != batch.requirements
                or batch.source_revision != request.source_revision
                or batch.policy_digest != request.mapping_policy_digest
                or batch.model_version != request.model_version
                or batch.requirements.digest != request.requirements_digest
            ):
                raise ValueError(
                    "retained automatic batch differs from source plan pins"
                )
            references = []
            for role in batch.roles:
                for outcome in role.proposal_decisions():
                    if outcome.status != "approved":
                        continue
                    assert outcome.decision is not None
                    decision = AutomaticMappingDecisionV1.model_validate_json(
                        artifacts.read(outcome.decision.artifact_id)
                    )
                    if (
                        sha256_digest(decision) != outcome.decision.content_hash
                        or decision.mapping is None
                        or decision.source_revision != request.source_revision
                        or decision.evaluator_id != request.evaluator_id
                        or decision.policy_digest != request.mapping_policy_digest
                        or decision.mapping.mapping_version != request.mapping_version
                        or decision.mapping.normalized_field != role.normalized_field
                    ):
                        raise ValueError(
                            "automatic mapping decision differs from its retained reference"
                        )
                    mapping = decision.mapping
                    references.append(
                        SecMappingReferenceV1(
                            decision_id=mapping.decision_id,
                            mapping_version=mapping.mapping_version,
                            normalized_field=mapping.normalized_field,
                        )
                    )
            groups.append(tuple(references))
        return tuple(groups)

    def _resolve(
        self,
        plan: SourcePreparationPlan,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> SnapshotResolutionV1 | None:
        try:
            resolution = self._application.resolve_snapshot(plan.resolution_request())
        except ServiceError as error:
            if error.code not in _EVIDENCE_MISS_CODES:
                raise
            return None
        snapshot = self._application.snapshot(resolution.snapshot_id)
        if not self._matches_plan(plan, snapshot):
            return None
        if resolution.data_release_manifest_digest is None:
            raise ValueError("preparation requires an immutable data release")
        manifest = self._metadata.get_data_release_manifest(
            resolution.data_release_manifest_digest
        )
        if not isinstance(
            manifest, DataReleaseManifestV1
        ) or manifest.manifest_digest != (resolution.data_release_manifest_digest):
            raise ServiceError(
                "DATA_RELEASE_MANIFEST_MISMATCH",
                "resolved release manifest is unavailable or changed",
                status_code=409,
                retryable=False,
            )
        if not self._matches_release(
            plan, snapshot, manifest, prepared_facts=prepared_facts
        ):
            return None
        if (
            self._automatic_release is not None
            and plan.issuer_market_policy is not None
        ):
            refs = tuple(
                ref
                for ref in manifest.artifact_refs
                if ref.role == "issuer-market-preparation-v1"
            )
            if len(refs) != 1:
                return None
            market = read_preparation_release_artifact(
                self._application.artifact_store,
                refs[0],
                IssuerMarketPreparationEvidenceV1,
            )
            if (
                market.request != plan.issuer_market_policy
                or market.snapshot_id != snapshot.snapshot_id
                or market.snapshot_manifest_digest != snapshot.manifest_digest
                or market.issue_codes
                or any(ref not in manifest.artifact_refs for ref in market.release_refs)
            ):
                return None
        return resolution

    def _matches_empty_award_coverage(
        self,
        plan: SourcePreparationPlan,
        manifest: DataReleaseManifestV1,
        snapshot_digest: str | None = None,
    ) -> bool:
        automatic_coverage_required = (
            isinstance(plan, AutomaticSourcePreparationPlanV1)
            and plan.ingestions[0].supplemental_filing_policy
            == "sec-equity-award-coverage.v3"
        )
        if plan.empty_award_coverage_ref is None and not automatic_coverage_required:
            return True
        expected_coverage_ref = plan.empty_award_coverage_ref
        if (
            expected_coverage_ref is not None
            and expected_coverage_ref not in manifest.artifact_refs
        ):
            return False
        declarations = {item.manifest_digest for item in manifest.snapshot_refs}
        matching = tuple(
            evidence
            for ref in manifest.artifact_refs
            if ref.role in EQUITY_DILUTION_ARTIFACT_ROLES
            and (
                evidence := read_preparation_release_artifact(
                    self._application.artifact_store,
                    ref,
                    EquityDilutionEvidenceV1
                    if ref.role == EQUITY_DILUTION_ARTIFACT_ROLE
                    else EquityDilutionEvidenceV2,
                )
            ).snapshot_manifest_digest
            in declarations
            and (
                snapshot_digest is None
                or evidence.snapshot_manifest_digest == snapshot_digest
            )
        )
        if len(matching) != 1 or matching[0].policy != plan.equity_dilution_policy:
            return False
        coverage_ref = matching[0].empty_award_coverage_ref
        if coverage_ref is None or coverage_ref not in manifest.artifact_refs:
            return False
        if expected_coverage_ref is not None and coverage_ref != expected_coverage_ref:
            return False
        try:
            coverage = read_empty_award_coverage(
                coverage_ref, artifacts=self._application.artifact_store
            )
        except (DataReleaseError, SnapshotError, ValueError):
            return False
        if automatic_coverage_required:
            if (
                not isinstance(coverage, AutomaticEmptyAwardCoverageV1)
                or coverage_ref.role != AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE
                or coverage.snapshot_manifest_digest
                != matching[0].snapshot_manifest_digest
            ):
                return False
            source_refs = tuple(item.source for item in coverage.source_scope) + tuple(
                item.source for item in coverage.submission_scope_sources
            )
        else:
            if not isinstance(coverage, SignedEmptyAwardCoverageV1):
                return False
            source_refs = coverage.statement.source_refs
        return all(ref in manifest.artifact_refs for ref in source_refs)

    def _matches_release_mappings(
        self,
        plan: SourcePreparationPlan,
        manifest: DataReleaseManifestV1,
        *,
        require_source_bindings: bool = True,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> bool:
        if prepared_facts is not None and prepared_facts.plan_digest != plan.digest:
            raise ValueError("prepared facts differ from the exact plan and snapshot")
        if not self._matches_empty_award_coverage(plan, manifest):
            return False
        policy = manifest.valuation_working_capital_policy
        recipe = plan.valuation_working_capital_recipe
        if recipe is None:
            if policy != plan.valuation_working_capital_policy:
                return False
        elif policy is None or any(
            getattr(policy, pin) != getattr(recipe, pin)
            for pin in (
                "model_id",
                "model_version",
                "requirements_profile_digest",
                "mapping_version",
            )
        ):
            return False
        released = {
            item.mapping_id: item.mapping_digest for item in manifest.mapping_refs
        }
        groups = (
            prepared_facts.mapping_groups
            if prepared_facts is not None
            else self._plan_mappings(plan)
        )
        if groups is None:
            return False
        references = {item.decision_id: item for group in groups for item in group}
        if isinstance(plan, AutomaticSourcePreparationPlanV1):
            mappings_match = released.keys() <= references.keys()
        else:
            mappings_match = references.keys() <= released.keys()
        if not mappings_match:
            return False
        for key, reference in sorted(references.items()):
            if (
                isinstance(plan, AutomaticSourcePreparationPlanV1)
                and key not in released
            ):
                continue
            mapping = self._metadata.get_mapping(key)
            if mapping.decision_id != key or sha256_digest(mapping) != released[key]:
                raise ServiceError(
                    "DATA_RELEASE_MAPPING_MISMATCH",
                    "plan mapping differs from the immutable release",
                    status_code=409,
                    retryable=False,
                )
            if (
                mapping.mapping_version != reference.mapping_version
                or mapping.normalized_field != reference.normalized_field
            ):
                return False
        capital_recipe = plan.conditional_capital_recipe
        if capital_recipe is None:
            if manifest.conditional_capital_policies:
                return False
        else:
            recipe_payload = capital_recipe.model_dump(exclude={"protocol"})
            if not manifest.conditional_capital_policies or any(
                policy.model_dump(include=set(recipe_payload)) != recipe_payload
                for policy in manifest.conditional_capital_policies
            ):
                return False
        reinvestment_recipe = plan.conditional_reinvestment_recipe
        if reinvestment_recipe is None:
            if manifest.conditional_reinvestment_policies:
                return False
        else:
            if not manifest.conditional_reinvestment_policies or any(
                item.recipe != reinvestment_recipe
                for item in manifest.conditional_reinvestment_policies
            ):
                return False
            validate_reinvestment_assumption_document(
                reinvestment_recipe,
                manifest.artifact_refs,
                artifacts=self._application.artifact_store,
            )
        if recipe is not None or (
            require_source_bindings
            and (capital_recipe is not None or reinvestment_recipe is not None)
        ):
            matched = False
            for snapshot_ref in manifest.snapshot_refs:
                try:
                    snapshot = self._application.snapshot(snapshot_ref.snapshot_id)
                except ServiceError as error:
                    if error.code != "SNAPSHOT_NOT_FOUND":
                        raise
                    continue
                if self._matches_plan(plan, snapshot):
                    selected = self._facts_for_snapshot(plan, snapshot, prepared_facts)
                    if recipe is not None:
                        binding = self._bind_working_capital(
                            plan, snapshot, facts=selected.facts
                        )
                        assert binding is not None
                        if binding.policy is None or binding.policy != policy:
                            return False
                    if require_source_bindings and capital_recipe is not None:
                        capital_binding = self._bind_conditional_capital(
                            plan, snapshot, facts=selected.facts
                        )
                        assert capital_binding is not None
                        if (
                            capital_binding.policy is None
                            or capital_binding.policy
                            not in manifest.conditional_capital_policies
                        ):
                            return False
                    if require_source_bindings and reinvestment_recipe is not None:
                        forward = self._bind_conditional_reinvestment(
                            plan, snapshot, facts=selected.facts
                        )
                        assert forward is not None
                        if (
                            forward.policy is None
                            or forward.policy
                            not in manifest.conditional_reinvestment_policies
                        ):
                            return False
                    matched = True
            if (
                not matched
                and require_source_bindings
                and (capital_recipe is not None or reinvestment_recipe is not None)
            ):
                return False
        return True

    def _matches_release(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        manifest: DataReleaseManifestV1,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> bool:
        declared = next(
            (
                item
                for item in manifest.snapshot_refs
                if item.snapshot_id == snapshot.snapshot_id
            ),
            None,
        )
        facts = self._application.fact_repository
        if declared is None or facts is None:
            return False
        if not self._matches_empty_award_coverage(
            plan, manifest, snapshot.manifest_digest
        ):
            return False
        try:
            prepared_facts = self._facts_for_snapshot(plan, snapshot, prepared_facts)
        except SnapshotError as error:
            if error.code != "HISTORY_MAPPING_EVIDENCE_UNAVAILABLE":
                raise
            return False
        if not self._matches_release_mappings(
            plan, manifest, prepared_facts=prepared_facts
        ):
            return False
        groups = prepared_facts.mapping_groups
        expected = {
            (request.filing.accession_number, item.normalized_field, item.decision_id)
            for request, group in zip(plan.ingestions, groups, strict=True)
            for item in group
        }
        sources = {
            source.content_hash: source.accession_number
            for source in snapshot.source_records
            if source.role is SourceRole.FILING
        }
        for reference in declared.facts:
            fact = facts.get(reference.fact_id)
            if canonical_fact_digest(fact) != reference.fact_digest:
                raise ServiceError(
                    "DATA_RELEASE_FACT_MISMATCH",
                    "source preparation fact differs from the immutable release",
                    status_code=409,
                    retryable=False,
                )
            if fact.source.content_hash not in sources:
                return False
            accession = sources.get(fact.source.content_hash)
            key = (accession, fact.normalized_field, fact.mapping_decision_id)
            if key not in expected:
                key = (None, fact.normalized_field, fact.mapping_decision_id)
            if key not in expected:
                return False
        return True

    def _candidate_snapshot_available(
        self,
        plan: SourcePreparationPlan,
        candidate: DataReleaseCandidatePublishRequestV1,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> bool:
        return (
            self._candidate_snapshot(plan, candidate, prepared_facts=prepared_facts)
            is not None
        )

    def _candidate_snapshot(
        self,
        plan: SourcePreparationPlan,
        candidate: DataReleaseCandidatePublishRequestV1,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> SourceSnapshotV1 | None:
        for reference in candidate.manifest.snapshot_refs:
            try:
                snapshot = self._application.snapshot(reference.snapshot_id)
            except ServiceError as error:
                if error.code != "SNAPSHOT_NOT_FOUND":
                    raise
                continue
            if self._matches_plan(plan, snapshot) and self._matches_release(
                plan, snapshot, candidate.manifest, prepared_facts=prepared_facts
            ):
                return snapshot
        return None

    @staticmethod
    def _matches_plan(plan: SourcePreparationPlan, snapshot: SourceSnapshotV1) -> bool:
        first = plan.ingestions[0]
        required_supplementals = {
            accession
            for request in plan.ingestions
            for accession in request.supplemental_filing_accessions
        }
        if not required_supplementals <= {
            source.accession_number
            for source in snapshot.source_records
            if source.source_id == "sec-supplemental-filing"
            and source.role is SourceRole.FILING
            and source.available_at <= snapshot.valuation_timestamp
        }:
            return False
        if any(
            getattr(snapshot, field) != getattr(first, field)
            for field in (
                "identity",
                "valuation_timestamp",
                "fiscal_period_selector",
                "parser_version",
                "policy_version",
                "taxonomy_manifest_id",
                "validation_profile_id",
            )
        ):
            return False
        expected = {request.filing.accession_number for request in plan.ingestions}
        if None not in expected:
            accessions = {
                source.accession_number
                for source in snapshot.source_records
                if source.role is SourceRole.FILING
                and source.source_id != "sec-supplemental-filing"
            }
            if accessions != expected:
                return False
        return True

    def _release_mapping_inputs(self) -> None:
        inputs = self._mapping_inputs.get()
        self._mapping_inputs.set(None)
        if inputs is not None:
            originals, identities = inputs
            originals.clear()
            identities.clear()

    def _verify_original_boundary(self, plan: SourcePreparationPlan) -> None:
        if (
            isinstance(plan, AutomaticSourcePreparationPlanV1)
            and self._acquisition is not None
        ):
            self._acquisition.verify_original_boundary()

    def _activate(
        self,
        candidate: DataReleaseCandidatePublishRequestV1,
        *,
        actor_id: str,
        organization_id: str,
        correlation_id: str,
        plan: SourcePreparationPlan,
        deadline_at: datetime,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> None:
        guard_execution_deadline(deadline_at)
        config = self._application.config
        if (
            organization_id not in config.release_publish_authorized_organizations
            or organization_id not in config.release_activation_authorized_organizations
        ):
            raise ServiceError(
                "DATA_RELEASE_FORBIDDEN",
                "organization is not authorized to publish and activate releases",
                status_code=403,
                retryable=False,
            )
        if self._canary is None:
            raise ServiceError(
                "DATA_RELEASE_UNAVAILABLE",
                "trusted candidate validation is not configured",
                status_code=503,
                retryable=False,
            )
        manifest = candidate.manifest
        try:
            active = self._application.active_data_release(manifest.profile_id)
        except ServiceError as error:
            if error.code != "DATA_RELEASE_NOT_ACTIVE":
                raise
            active = None
        self._release_mapping_inputs()
        self._canary.validate(manifest, candidate.verification)
        guard_execution_deadline(deadline_at)
        if not self._candidate_snapshot_available(
            plan, candidate, prepared_facts=prepared_facts
        ):
            raise ValueError(
                "candidate does not match the requested source, date and fact mappings"
            )
        guard_execution_deadline(deadline_at)
        self._verify_original_boundary(plan)
        guard_execution_deadline(deadline_at)
        self._application.publish_data_release_candidate(
            manifest, candidate.verification
        )
        if (
            active is not None
            and active.manifest.manifest_digest == manifest.manifest_digest
        ):
            return
        command = DataReleaseActivationRequestV1(
            manifest_digest=manifest.manifest_digest,
            expected_revision=0 if active is None else active.active.revision,
            expected_manifest_digest=(
                None if active is None else active.manifest.manifest_digest
            ),
            operation="activate",
            command_id=sha256_digest(
                {
                    "operation": "source-preparation-activation-v1",
                    "manifest_digest": manifest.manifest_digest,
                    "expected_revision": 0
                    if active is None
                    else active.active.revision,
                    "actor_id": actor_id,
                    "organization_id": organization_id,
                    "correlation_id": correlation_id,
                }
            ),
            reason="validated source preparation candidate",
        )
        try:
            guard_execution_deadline(deadline_at)
            self._verify_original_boundary(plan)
            guard_execution_deadline(deadline_at)
            self._application.change_active_data_release(
                manifest.profile_id,
                command,
                actor_id=actor_id,
                organization_id=organization_id,
                correlation_id=correlation_id,
            )
        except ServiceError as error:
            if error.code != "DATA_RELEASE_POINTER_CONFLICT":
                raise
            current = self._application.active_data_release(manifest.profile_id)
            if current.manifest.manifest_digest != manifest.manifest_digest:
                raise

    def _retained_outcomes(
        self, plan: SourcePreparationPlan
    ) -> tuple[SourceAcquisitionOutcomeV1, ...]:
        acquisitions_id = f"source-preparation-acquisitions:{plan.digest}"
        try:
            record = self._application.artifact_store.get(acquisitions_id)
        except SnapshotError as error:
            if error.code != "ARTIFACT_NOT_FOUND":
                raise
            if not isinstance(plan, AutomaticSourcePreparationPlanV1):
                return ()
            assert self._acquisition is not None
            outcomes = []
            for request in plan.ingestions:
                acquired = self._acquisition.retained_acquisition(request)
                if acquired is None or acquired.snapshot_id is None:
                    return ()
                snapshot = self._application.snapshot(acquired.snapshot_id)
                if snapshot.manifest_digest != acquired.manifest_digest:
                    raise ValueError("retained acquisition differs from its snapshot")
                outcomes.append(
                    SourceAcquisitionOutcomeV1(
                        request_digest=sha256_digest(request),
                        accession_number=request.filing.accession_number,
                        quality_status=acquired.quality_status,
                        snapshot_id=acquired.snapshot_id,
                        manifest_digest=acquired.manifest_digest,
                        issue_codes=tuple(sorted(set(acquired.issue_codes))),
                        missing_evidence=tuple(sorted(set(acquired.missing_evidence))),
                        source_coverage_status=snapshot.coverage_status,
                        mapping_evidence_ref=self._mapping_evidence_ref(
                            acquired.mapping_evidence_ref
                        ),
                    )
                )
            return tuple(outcomes)
        if (
            record.status != "valid"
            or record.retention != "evidence"
            or record.media_type != "application/json"
            or record.dependency_hashes != (plan.digest,)
        ):
            raise ValueError("retained acquisitions require valid evidence")
        raw = self._application.artifact_store.read(acquisitions_id)
        retained = SourcePreparationAcquisitionsV1.model_validate_json(raw)
        if (
            canonical_bytes(retained) != raw
            or sha256_digest(retained) != record.content_hash
        ):
            raise ValueError("retained acquisitions differ from their canonical digest")
        if retained.plan_digest != plan.digest or tuple(
            outcome.request_digest for outcome in retained.source_outcomes
        ) != tuple(sha256_digest(request) for request in plan.ingestions):
            raise ValueError("retained acquisitions differ from source plan")
        return retained.source_outcomes

    def _persist_acquisitions(
        self,
        plan: SourcePreparationPlan,
        outcomes: tuple[SourceAcquisitionOutcomeV1, ...],
    ) -> ArtifactPublicationV1:
        evidence = SourcePreparationAcquisitionsV1(
            plan_digest=plan.digest, source_outcomes=outcomes
        )
        artifact_id = f"source-preparation-acquisitions:{plan.digest}"
        if any(outcome.snapshot_id is None for outcome in outcomes):
            artifact_id += f":{sha256_digest(evidence)}"
        return self._artifacts.put_with_receipt(artifact_id, evidence, (plan.digest,))

    def _persist(
        self,
        plan: SourcePreparationPlan,
        evidence: SourcePreparationEvidenceV1,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> ArtifactPublicationV1:
        assembly_failed = (
            evidence.status == "blocked"
            and evidence.automatic_release_ref is not None
            and evidence.automatic_release_ref.role
            == "automatic-release-assembly-failure-v1"
        )
        if (
            not assembly_failed
            and plan.issuer_market_policy is not None
            and evidence.snapshot_id is not None
        ):
            market, publication = self._prepare_issuer_market(
                plan,
                self._application.snapshot(evidence.snapshot_id),
                evidence.source_admission_outcomes,
            )
            if market.issue_codes and evidence.calculation is not None:
                raise ValueError(
                    "refused issuer market evidence cannot have a calculation"
                )
            evidence = SourcePreparationEvidenceV1.model_validate(
                {
                    **evidence.model_dump(),
                    "issuer_market_preparation_ref": ArtifactRefV1(
                        artifact_id=publication.artifact.artifact_id,
                        content_hash=publication.artifact.content_hash,
                        media_type=publication.artifact.media_type,
                        role=market.protocol,
                    ),
                    "status": "blocked" if market.issue_codes else evidence.status,
                    "issue_codes": tuple(
                        sorted(set(evidence.issue_codes) | set(market.issue_codes))
                    ),
                }
            )
        if evidence.public_source_cutoff != plan.public_source_cutoff:
            raise ValueError("preparation must retain the plan's public source cutoff")
        if (
            tuple(item.request for item in evidence.source_admission_outcomes)
            != plan.source_admissions
        ):
            raise ValueError("preparation must retain every planned source admission")
        if (
            tuple(outcome.request for outcome in evidence.public_source_outcomes)
            != plan.public_sources
        ):
            raise ValueError("preparation must retain every planned public source")
        self._verify_original_boundary(plan)
        publication = self._artifacts.put_with_receipt(
            f"source-preparation-plan:{plan.digest}", plan
        )
        binding_snapshot = None
        binding_facts = None
        if (
            not assembly_failed
            and evidence.snapshot_id is not None
            and (
                isinstance(plan, AutomaticSourcePreparationPlanV1)
                or plan.valuation_working_capital_recipe is not None
                or plan.conditional_capital_recipe is not None
                or plan.conditional_reinvestment_recipe is not None
            )
        ):
            binding_snapshot = self._application.snapshot(evidence.snapshot_id)
            if (
                prepared_facts is not None
                and prepared_facts.snapshot_manifest_digest
                == binding_snapshot.manifest_digest
            ):
                prepared_facts.require_scope(plan, binding_snapshot)
                binding_facts = prepared_facts.facts
            else:
                groups = self._plan_mappings(plan)
                if groups is not None:
                    binding_facts = self._plan_facts(
                        plan, binding_snapshot, groups=groups
                    )
        binding_ref = None
        if (
            plan.valuation_working_capital_recipe is not None
            and binding_snapshot is not None
            and binding_facts is not None
        ):
            binding = self._bind_working_capital(
                plan, binding_snapshot, facts=binding_facts
            )
            assert binding is not None
            bound = self._artifacts.put_with_receipt(
                f"working-capital-binding:{plan.digest}:{binding.digest}",
                binding,
                (plan.digest, binding.recipe_digest, binding.snapshot_manifest_digest),
            )
            binding_ref = ArtifactRefV1(
                artifact_id=bound.artifact.artifact_id,
                content_hash=bound.artifact.content_hash,
                media_type=bound.artifact.media_type,
                role=binding.protocol,
            )
        capital_ref = None
        if (
            plan.conditional_capital_recipe is not None
            and binding_snapshot is not None
            and binding_facts is not None
        ):
            capital = self._bind_conditional_capital(
                plan, binding_snapshot, facts=binding_facts
            )
            assert capital is not None
            bound_capital = self._artifacts.put_with_receipt(
                f"conditional-capital-binding:{plan.digest}:{capital.digest}",
                capital,
                (
                    plan.digest,
                    capital.recipe_digest,
                    capital.snapshot_manifest_digest,
                    *capital.input_fact_digests,
                ),
            )
            capital_ref = ArtifactRefV1(
                artifact_id=bound_capital.artifact.artifact_id,
                content_hash=bound_capital.artifact.content_hash,
                media_type=bound_capital.artifact.media_type,
                role=capital.protocol,
            )
            if capital.issue_codes:
                evidence = SourcePreparationEvidenceV1.model_validate(
                    evidence.model_dump()
                    | {
                        "status": "blocked",
                        "issue_codes": tuple(
                            sorted(set(evidence.issue_codes) | set(capital.issue_codes))
                        ),
                        "missing_evidence": tuple(
                            sorted(
                                set(evidence.missing_evidence)
                                | set(capital.missing_evidence)
                            )
                        ),
                    }
                )
        if evidence.source_outcomes:
            self._persist_acquisitions(plan, evidence.source_outcomes)
        reinvestment_ref = None
        if (
            plan.conditional_reinvestment_recipe is not None
            and binding_snapshot is not None
            and binding_facts is not None
        ):
            forward = self._bind_conditional_reinvestment(
                plan, binding_snapshot, facts=binding_facts
            )
            assert forward is not None
            bound_forward = self._artifacts.put_with_receipt(
                f"conditional-reinvestment-binding:{plan.digest}:{forward.digest}",
                forward,
                (
                    plan.digest,
                    forward.recipe_digest,
                    forward.snapshot_manifest_digest,
                    *forward.input_fact_digests,
                    *(
                        (forward.assumption_document_ref.content_hash,)
                        if forward.assumption_document_ref is not None
                        else ()
                    ),
                ),
            )
            reinvestment_ref = ArtifactRefV1(
                artifact_id=bound_forward.artifact.artifact_id,
                content_hash=bound_forward.artifact.content_hash,
                media_type=bound_forward.artifact.media_type,
                role=forward.protocol,
            )
            if forward.issue_codes:
                evidence = SourcePreparationEvidenceV1.model_validate(
                    evidence.model_dump()
                    | {
                        "status": "blocked",
                        "issue_codes": tuple(
                            sorted(set(evidence.issue_codes) | set(forward.issue_codes))
                        ),
                        "missing_evidence": tuple(
                            sorted(
                                set(evidence.missing_evidence)
                                | set(forward.missing_evidence)
                            )
                        ),
                    }
                )
        fact_inventory = None
        if (
            isinstance(plan, AutomaticSourcePreparationPlanV1)
            and binding_snapshot is not None
            and binding_facts is not None
        ):
            if binding_snapshot.coverage_status is QualityStatus.VERIFIED:
                fact_inventory = build_source_fact_inventory(
                    binding_facts,
                    snapshot=binding_snapshot,
                    profile=plan.requirements_profile,
                    mapping_refusals=self._mapping_refusals(evidence.source_outcomes),
                )
        evidence = SourcePreparationEvidenceV1.model_validate(
            {
                **evidence.model_dump(),
                "working_capital_binding_ref": binding_ref,
                "conditional_capital_binding_ref": capital_ref,
                "conditional_reinvestment_binding_ref": reinvestment_ref,
                "fact_evidence_inventory": fact_inventory,
                "source_plan_ref": ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role="source-preparation-plan-v2"
                    if isinstance(plan, SourcePreparationPlanV2)
                    else plan.protocol,
                ),
            }
        )
        dependencies: tuple[str, ...] = (evidence.plan_digest,)
        if evidence.public_source_cutoff is not None:
            dependencies += (evidence.public_source_cutoff.digest,)
        for outcome in evidence.public_source_outcomes:
            dependencies += (outcome.request.digest, outcome.digest)
            if outcome.source is not None:
                dependencies += (outcome.source.content_sha256,)
        for admission in evidence.source_admission_outcomes:
            dependencies += (admission.request.digest, admission.digest)
            dependencies += tuple(ref.content_hash for ref in admission.release_refs)
        if binding_ref is not None:
            dependencies += (binding_ref.content_hash,)
        if capital_ref is not None:
            dependencies += (capital_ref.content_hash,)
        if reinvestment_ref is not None:
            dependencies += (reinvestment_ref.content_hash,)
        if evidence.issuer_market_preparation_ref is not None:
            dependencies += (evidence.issuer_market_preparation_ref.content_hash,)
        if evidence.market_policy_deployment_ref is not None:
            dependencies += (evidence.market_policy_deployment_ref.content_hash,)
        if evidence.automatic_release_ref is not None:
            dependencies += (evidence.automatic_release_ref.content_hash,)
        if evidence.snapshot_manifest_digest is not None:
            dependencies += (evidence.snapshot_manifest_digest,)
        dependencies += tuple(
            ref.content_hash for ref in evidence.prepared_release_refs
        )
        if evidence.data_release_manifest_digest is not None:
            dependencies += (evidence.data_release_manifest_digest,)
        dependencies += tuple(
            sorted(
                {
                    digest
                    for outcome in evidence.source_outcomes
                    for digest in (outcome.request_digest, outcome.manifest_digest)
                    if digest is not None
                }
            )
        )
        dependencies += tuple(
            sorted(
                {
                    outcome.mapping_evidence_ref.content_hash
                    for outcome in evidence.source_outcomes
                    if outcome.mapping_evidence_ref is not None
                }
            )
        )
        return self._artifacts.put_with_receipt(
            f"source-preparation:{sha256_digest(evidence)}",
            evidence,
            dependencies,
        )

    def acquire_sources(
        self,
        plan: SourcePreparationPlan,
        *,
        actor_id: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> ArtifactPublicationV1:
        """Retain independent SEC outcomes when current source selection fails."""
        if not actor_id.strip() or not organization_id.strip():
            raise ValueError("runner requires an actor and organization")
        if deadline_at.tzinfo is None or deadline_at <= datetime.now(UTC):
            raise ValueError("runner deadline must be an unexpired zoned timestamp")
        _, outcomes = self._acquire_sources(
            plan,
            actor_id=actor_id,
            organization_id=organization_id,
            correlation_id=correlation_id,
            deadline_at=deadline_at,
        )
        self._artifacts.put_with_receipt(f"source-preparation-plan:{plan.digest}", plan)
        return self._persist_acquisitions(plan, outcomes)

    def _acquire_sources(
        self,
        plan: SourcePreparationPlan,
        *,
        actor_id: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> tuple[tuple[SourceSnapshotV1, ...], tuple[SourceAcquisitionOutcomeV1, ...]]:
        if self._acquisition is None:
            raise ServiceError(
                "SOURCE_ACQUISITION_UNAVAILABLE",
                "SEC acquisition is not configured for this runner",
                status_code=503,
                retryable=False,
            )
        snapshots, outcomes = [], []
        for request in plan.ingestions:
            try:
                acquired = self._acquisition.execute(
                    request,
                    caller_principal=actor_id,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    audit_reuse=False,
                )
                snapshot = None
                if acquired.snapshot_id is not None:
                    retained_snapshot = self._application.snapshot(acquired.snapshot_id)
                    if retained_snapshot.manifest_digest != acquired.manifest_digest:
                        raise SnapshotError(
                            "ACQUIRED_SNAPSHOT_MISMATCH",
                            "acquisition differs from its retained snapshot",
                        )
                    if (
                        acquired.quality_status is QualityStatus.VERIFIED
                        or len(plan.ingestions) > 1
                    ):
                        snapshot = retained_snapshot
                elif acquired.quality_status is QualityStatus.VERIFIED:
                    raise ValueError(
                        "verified acquisition must identify a stored snapshot"
                    )
            except ServiceError as error:
                if error.retryable or error.status_code != 422:
                    raise
                outcome = SourceAcquisitionOutcomeV1(
                    request_digest=sha256_digest(request),
                    accession_number=request.filing.accession_number,
                    quality_status=None,
                    issue_codes=(error.code,),
                    missing_evidence=tuple(sorted(request.required_fields)),
                )
            except SnapshotError as error:
                if error.retryable:
                    raise
                outcome = SourceAcquisitionOutcomeV1(
                    request_digest=sha256_digest(request),
                    accession_number=request.filing.accession_number,
                    quality_status=None,
                    issue_codes=(error.code,),
                    missing_evidence=tuple(sorted(request.required_fields)),
                )
            else:
                outcome = SourceAcquisitionOutcomeV1(
                    request_digest=sha256_digest(request),
                    accession_number=request.filing.accession_number,
                    quality_status=acquired.quality_status,
                    snapshot_id=acquired.snapshot_id,
                    manifest_digest=acquired.manifest_digest,
                    issue_codes=tuple(sorted(set(acquired.issue_codes))),
                    missing_evidence=tuple(sorted(set(acquired.missing_evidence))),
                    source_coverage_status=(
                        snapshot.coverage_status if snapshot is not None else None
                    ),
                    mapping_evidence_ref=self._mapping_evidence_ref(
                        acquired.mapping_evidence_ref
                    ),
                )
                if snapshot is not None and (
                    acquired.quality_status is QualityStatus.VERIFIED
                    or (
                        snapshot.coverage_status is QualityStatus.VERIFIED
                        and isinstance(
                            snapshot.sec_integrity_evidence, SecIntegrityEvidenceV1
                        )
                        and snapshot.sec_integrity_evidence.quality_decision == "pass"
                    )
                ):
                    snapshots.append(snapshot)
            outcomes.append(outcome)
        return tuple(snapshots), tuple(outcomes)

    def _plan_facts(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        groups: tuple[tuple[SecMappingReferenceV1, ...], ...] | None = None,
        acquisitions: tuple[SecIngestionResponseV1 | None, ...] | None = None,
    ) -> tuple[CanonicalFactV1, ...]:
        facts = self._application.fact_repository
        if facts is None:
            raise ValueError("history assessment requires a canonical fact repository")
        if acquisitions is None and isinstance(plan, AutomaticSourcePreparationPlanV1):
            assert self._acquisition is not None
            acquisitions = tuple(
                self._acquisition.retained_acquisition(request)
                for request in plan.ingestions
            )
        if groups is None:
            groups = self._plan_mappings(plan, acquisitions=acquisitions)
        if groups is None:
            raise SnapshotError(
                "HISTORY_MAPPING_EVIDENCE_UNAVAILABLE",
                "history assessment requires retained plan mappings",
            )
        mappings = {
            (request.filing.accession_number, item.normalized_field, item.decision_id)
            for request, group in zip(plan.ingestions, groups, strict=True)
            for item in group
        }
        sources = {
            source.content_hash: source.accession_number
            for source in snapshot.source_records
            if source.role is SourceRole.FILING
        }
        if isinstance(plan, AutomaticSourcePreparationPlanV1):
            assert acquisitions is not None
            fact_ids: set[str] = set()
            for retained in acquisitions:
                if retained is None:
                    raise SnapshotError(
                        "HISTORY_MAPPING_EVIDENCE_UNAVAILABLE",
                        "history assessment requires retained plan acquisitions",
                    )
                fact_ids.update(retained.canonical_fact_ids)
            candidates = tuple(facts.get(fact_id) for fact_id in sorted(fact_ids))
        else:
            candidates = facts.list()
        return tuple(
            fact
            for fact in candidates
            if fact.source.content_hash in sources
            and fact.mapping_decision_id is not None
            and (
                sources[fact.source.content_hash],
                fact.normalized_field,
                fact.mapping_decision_id,
            )
            in mappings
        )

    def _prepare_plan_facts(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        groups: tuple[tuple[SecMappingReferenceV1, ...], ...] | None = None,
        acquisitions: tuple[SecIngestionResponseV1 | None, ...] | None = None,
    ) -> _PreparedPlanFacts:
        if acquisitions is None and isinstance(plan, AutomaticSourcePreparationPlanV1):
            assert self._acquisition is not None
            acquisitions = tuple(
                self._acquisition.retained_acquisition(request)
                for request in plan.ingestions
            )
        if groups is None:
            groups = self._plan_mappings(plan, acquisitions=acquisitions)
        if groups is None:
            raise SnapshotError(
                "HISTORY_MAPPING_EVIDENCE_UNAVAILABLE",
                "history assessment requires retained plan mappings",
            )
        return _PreparedPlanFacts(
            plan_digest=plan.digest,
            snapshot_manifest_digest=snapshot.manifest_digest,
            mapping_groups=groups,
            facts=self._plan_facts(
                plan, snapshot, groups=groups, acquisitions=acquisitions
            ),
        )

    def _facts_for_snapshot(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        prepared_facts: _PreparedPlanFacts | None,
    ) -> _PreparedPlanFacts:
        if prepared_facts is not None:
            if prepared_facts.plan_digest != plan.digest:
                raise ValueError(
                    "prepared facts differ from the exact plan and snapshot"
                )
            if prepared_facts.snapshot_manifest_digest == snapshot.manifest_digest:
                prepared_facts.require_scope(plan, snapshot)
                return prepared_facts
        return self._prepare_plan_facts(plan, snapshot)

    def _bind_working_capital(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        facts: tuple[CanonicalFactV1, ...] | None = None,
    ) -> WorkingCapitalBindingV1 | None:
        recipe = plan.valuation_working_capital_recipe
        if recipe is None:
            return None
        return bind_working_capital_recipe(
            recipe,
            self._plan_facts(plan, snapshot) if facts is None else facts,
            snapshot=snapshot,
        )

    def _assess_history_requirements(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        if prepared_facts is None:
            facts = self._plan_facts(plan, snapshot)
        else:
            prepared_facts.require_scope(plan, snapshot)
            facts = prepared_facts.facts
        capital = self._bind_conditional_capital(plan, snapshot, facts=facts)
        if capital is not None and capital.issue_codes:
            return capital.issue_codes, capital.missing_evidence
        forward = self._bind_conditional_reinvestment(plan, snapshot, facts=facts)
        if forward is not None:
            return forward.issue_codes, forward.missing_evidence
        binding = self._bind_working_capital(plan, snapshot, facts=facts)
        if binding is not None and binding.missing_evidence:
            return (
                "SOURCE_PREPARATION_WORKING_CAPITAL_INVALID",
            ), binding.missing_evidence
        policy = (
            binding.policy
            if binding is not None
            else plan.valuation_working_capital_policy
        )
        profile = plan.requirements_profile
        working_capital_inputs = policy.inputs if policy is not None else ()
        selected = select_released_facts(
            facts,
            profile=profile,
            snapshot=snapshot,
            valuation_timestamp=snapshot.valuation_timestamp,
            additional_fact_ids=tuple(
                fact_id for item in working_capital_inputs for fact_id in item.fact_ids
            ),
        )
        if selected.missing_fields:
            return selected.issue_codes, selected.missing_fields
        missing_composite = {
            missing
            for item in working_capital_inputs
            for missing in assess_composite_working_capital(
                item, selected.facts, snapshot=snapshot
            ).missing_evidence
        }
        if missing_composite:
            return ("SOURCE_PREPARATION_WORKING_CAPITAL_INVALID",), tuple(
                sorted(missing_composite)
            )
        try:
            history = resolve_annual_history(
                selected.facts,
                snapshot=snapshot,
                valuation_timestamp=snapshot.valuation_timestamp,
                profile=valuation_input_requirements(policy, plan.model_id),
                working_capital_inputs=working_capital_inputs,
            )
        except AnnualHistoryError as error:
            return (error.code,), ()
        if history.quality is QualityStatus.ABSTAIN:
            return history.issue_codes, tuple(
                f"{year}:{field}" for year, field in history.missing_fields
            )
        return (), ()

    def _bind_conditional_capital(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        facts: tuple[CanonicalFactV1, ...] | None = None,
    ) -> ConditionalCapitalBindingV1 | None:
        if plan.conditional_capital_recipe is None:
            return None
        return bind_conditional_capital_recipe(
            plan.conditional_capital_recipe,
            self._plan_facts(plan, snapshot) if facts is None else facts,
            snapshot=snapshot,
        )

    def _bind_conditional_reinvestment(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        facts: tuple[CanonicalFactV1, ...] | None = None,
    ) -> ConditionalReinvestmentBindingV1 | None:
        if plan.conditional_reinvestment_recipe is None:
            return None
        return prepare_conditional_reinvestment(
            plan.conditional_reinvestment_recipe,
            self._plan_facts(plan, snapshot) if facts is None else facts,
            snapshot=snapshot,
            artifacts=self._application.artifact_store,
            conditional_capital=plan.conditional_capital_recipe is not None,
            hypothetical_balance_fields=(
                plan.conditional_capital_recipe.hypothetical_balance_fields
                if plan.conditional_capital_recipe is not None
                else ()
            ),
        )

    def _mapping_evidence_ref(self, artifact_id: str | None) -> ArtifactRefV1 | None:
        if artifact_id is None:
            return None
        record = self._application.artifact_store.get(artifact_id)
        if record.status != "valid" or record.retention != "evidence":
            raise ValueError("source preparation requires valid mapping evidence")
        return ArtifactRefV1(
            artifact_id=record.artifact_id,
            content_hash=record.content_hash,
            media_type=record.media_type,
            role="automatic-mapping-batch-decision-v1",
        )

    def _mapping_refusals(
        self, outcomes: tuple[SourceAcquisitionOutcomeV1, ...]
    ) -> tuple[SourceMappingRefusalV1, ...]:
        """Project retained batch reasons after the plan-mapping boundary validates pins."""
        originals, identities = self._mapping_inputs.get() or (None, None)
        refusals = []
        for outcome in outcomes:
            if outcome.mapping_evidence_ref is None or outcome.snapshot_id is None:
                continue
            snapshot = self._application.snapshot(outcome.snapshot_id)
            batch = read_preparation_release_artifact(
                self._application.artifact_store,
                outcome.mapping_evidence_ref,
                AutomaticMappingBatchDecisionV1,
            )
            _, batch_input = read_mapping_batch_input(
                batch.input_digest,
                AutomaticMappingBatchRequestV1,
                artifacts=self._application.artifact_store,
                original_checks=originals,
                input_digests=identities,
            )
            source = batch_input.original.source
            if (
                snapshot.manifest_digest != outcome.manifest_digest
                or source.cik != snapshot.identity.issuer_id
                or source.accession_number != outcome.accession_number
                or not any(
                    record.role is SourceRole.FILING
                    and record.accession_number == source.accession_number
                    and record.content_hash == source.content_hash
                    for record in snapshot.source_records
                )
            ):
                raise ValueError(
                    "mapping diagnostics require their exact original snapshot"
                )
            for role in batch.roles:
                for index, proposal in enumerate(role.proposal_decisions()):
                    if proposal.status == "abstain":
                        refusals.append(
                            SourceMappingRefusalV1(
                                normalized_field=role.normalized_field,
                                accession_number=source.accession_number,
                                source_content_hash=source.content_hash,
                                batch_ref=outcome.mapping_evidence_ref,
                                proposal_index=index,
                                reason_codes=tuple(sorted(set(proposal.reason_codes))),
                            )
                        )
        return tuple(refusals)

    def _prepare_empty_award_dilution(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        *,
        facts: tuple[CanonicalFactV1, ...],
        admissions: tuple[PublicSourceAdmissionEvidenceV1, ...] = (),
        prepared_refs: tuple[ArtifactRefV1, ...] = (),
    ) -> tuple[ArtifactRefV1, ...]:
        artifacts = self._application.artifact_store
        ref = plan.empty_award_coverage_ref
        inventory = None
        automatic_coverage = (
            ref is None
            and isinstance(plan, AutomaticSourcePreparationPlanV1)
            and plan.ingestions[0].supplemental_filing_policy
            == "sec-equity-award-coverage.v3"
        )
        if ref is None and automatic_coverage:
            if self._application.content_store is None:
                raise DataReleaseError(
                    "DILUTION_COVERAGE_SOURCE_UNAVAILABLE",
                    "automatic award coverage requires the Service retained content store",
                )
            ref, inventory, _ = produce_automatic_empty_award_coverage(
                snapshot,
                facts=facts,
                artifacts=artifacts,
                content=self._application.content_store,
            )
        if ref is None:
            return ()
        review = read_empty_award_coverage(ref, artifacts=artifacts)
        if isinstance(review, AutomaticEmptyAwardCoverageV1):
            covered_inventory = inventory or review.inventory
            coverage_source_refs = tuple(
                item.source for item in review.source_scope
            ) + tuple(item.source for item in review.submission_scope_sources)
        else:
            covered_inventory = inventory or review.statement.inventory
            coverage_source_refs = review.statement.source_refs
        verify_empty_award_coverage(
            review,
            inventory=covered_inventory,
            snapshot=snapshot,
            artifacts=artifacts,
            trust_roots=self._application.data_release_trust_roots,
            released_facts=facts,
        )
        admitted_quote_outcomes = tuple(
            item
            for item in admissions
            if item.request.kind == "quote"
            and isinstance(item.admission, QuoteAdmissionV1)
            and not item.issue_codes
            and item.admission.status == "admitted"
            and item.admission.request.valuation_at == snapshot.valuation_timestamp
            and item.admission.request.intended_use == "valuation_preparation"
            and (
                item.admission.request.quote.issuer_id,
                item.admission.request.quote.security_id,
                item.admission.request.quote.currency,
            )
            == (
                snapshot.identity.issuer_id,
                snapshot.identity.security_id,
                snapshot.identity.currency,
            )
        )
        quote_release_refs = (
            admitted_quote_outcomes[0].release_refs
            if len(admitted_quote_outcomes) == 1
            else ()
        )
        quotes = tuple(
            item.admission
            for item in admitted_quote_outcomes
            if isinstance(item.admission, QuoteAdmissionV1)
        )
        if not quotes and prepared_refs:
            quotes = tuple(
                item
                for ref in prepared_refs
                if ref.role == "equity-quote-source-admission-v1"
                and (
                    item := read_preparation_release_artifact(
                        artifacts, ref, QuoteAdmissionV1
                    )
                ).status
                == "admitted"
                and item.request.valuation_at == snapshot.valuation_timestamp
                and item.request.intended_use == "valuation_preparation"
                and (
                    item.request.quote.issuer_id,
                    item.request.quote.security_id,
                    item.request.quote.currency,
                )
                == (
                    snapshot.identity.issuer_id,
                    snapshot.identity.security_id,
                    snapshot.identity.currency,
                )
            )
        if len(quotes) > 1:
            raise DataReleaseError(
                "DILUTION_QUOTE_ADMISSION_AMBIGUOUS",
                "reviewed empty awards require one admitted valuation quote",
            )
        if not quotes and covered_inventory.instruments:
            return ()
        assert plan.equity_dilution_policy is not None
        quote = quotes[0].request.quote if quotes else None
        evidence: EquityDilutionEvidence
        artifact_role: str = EQUITY_DILUTION_ARTIFACT_ROLE
        if quote is None:
            evidence = EquityDilutionEvidenceV2(
                snapshot_manifest_digest=snapshot.manifest_digest,
                inventory=covered_inventory,
                quote=None,
                policy=plan.equity_dilution_policy,
                empty_award_coverage_ref=ref,
            )
            artifact_role = EQUITY_DILUTION_ARTIFACT_ROLE_V2
        else:
            evidence = EquityDilutionEvidenceV1(
                snapshot_manifest_digest=snapshot.manifest_digest,
                inventory=covered_inventory,
                quote=quote,
                policy=plan.equity_dilution_policy,
                empty_award_coverage_ref=ref,
            )
        verify_dilution_fact_bindings(evidence, snapshot=snapshot, released_facts=facts)
        publication = artifacts.put_with_receipt(
            "equity-dilution-" + evidence.digest,
            evidence,
            (
                snapshot.manifest_digest,
                ref.content_hash,
                *(
                    (quote.content_hash, quotes[0].output_digest)
                    if quote is not None
                    else ()
                ),
            ),
        )
        record = publication.artifact
        return (
            ref,
            *coverage_source_refs,
            *quote_release_refs,
            ArtifactRefV1(
                artifact_id=record.artifact_id,
                content_hash=record.content_hash,
                media_type=record.media_type,
                role=artifact_role,
            ),
        )

    def _automatic_candidate(
        self,
        plan: AutomaticSourcePreparationPlanV1,
        snapshot: SourceSnapshotV1,
        outcomes: tuple[SourceAcquisitionOutcomeV1, ...],
        admissions: tuple[PublicSourceAdmissionEvidenceV1, ...],
        *,
        prepared_facts: _PreparedPlanFacts,
        deadline_at: datetime,
    ) -> tuple[
        DataReleaseCandidatePublishRequestV1 | None, ArtifactRefV1, tuple[str, ...]
    ]:
        assert self._automatic_release is not None
        assert self._automatic_release_policy is not None
        prepared_facts.require_scope(plan, snapshot)
        groups, facts = prepared_facts.mapping_groups, prepared_facts.facts
        working = self._bind_working_capital(plan, snapshot, facts=facts)
        capital = self._bind_conditional_capital(plan, snapshot, facts=facts)
        forward = self._bind_conditional_reinvestment(plan, snapshot, facts=facts)
        refs = tuple(ref for outcome in admissions for ref in outcome.release_refs)
        if forward is not None and forward.assumption_document_ref is not None:
            refs += (forward.assumption_document_ref,)
        if plan.issuer_market_policy is not None:
            market, _ = self._prepare_issuer_market(plan, snapshot, admissions)
            if market.issue_codes:
                raise DataReleaseError(
                    "AUTOMATIC_PREPARATION_MARKET_EVIDENCE_INVALID",
                    ",".join(market.issue_codes),
                )
            refs += market.release_refs
        refs += self._prepare_empty_award_dilution(
            plan,
            snapshot,
            facts=facts,
            admissions=admissions,
            prepared_refs=refs,
        )
        request = assemble_preparation_release(
            plan=plan,
            snapshot=snapshot,
            facts=facts,
            mappings=tuple(
                self._metadata.get_mapping(key)
                for key in sorted(
                    {item.decision_id for group in groups for item in group}
                )
            ),
            batch_refs=tuple(
                item.mapping_evidence_ref
                for item in outcomes
                if item.mapping_evidence_ref is not None
            ),
            artifacts=self._application.artifact_store,
            policy=self._automatic_release_policy,
            working_capital_policy=working.policy
            if working is not None
            else plan.valuation_working_capital_policy,
            conditional_capital_policy=capital.policy if capital is not None else None,
            conditional_reinvestment_policy=forward.policy
            if forward is not None
            else None,
            prepared_refs=refs,
        )
        if self._acquisition is not None:
            self._acquisition.verify_original_boundary()
        self._release_mapping_inputs()
        receipt = self._automatic_release.verify_and_sign(
            request, deadline_at=deadline_at
        )
        decision = receipt.decision_publication.artifact
        ref = ArtifactRefV1(
            artifact_id=decision.artifact_id,
            content_hash=decision.content_hash,
            media_type=decision.media_type,
            role="automatic-release-decision-v1",
        )
        if receipt.decision.status != "passed" or receipt.candidate_publication is None:
            return None, ref, receipt.decision.issue_codes
        candidate_record = receipt.candidate_publication.artifact
        candidate = read_preparation_release_artifact(
            self._application.artifact_store,
            ArtifactRefV1(
                artifact_id=candidate_record.artifact_id,
                content_hash=candidate_record.content_hash,
                media_type=candidate_record.media_type,
                role="automatic-release-candidate-v1",
            ),
            DataReleaseCandidatePublishRequestV1,
        )
        self.validate_candidate(plan, candidate, prepared_facts=prepared_facts)
        return candidate, ref, ()

    def _acquire_public_sources(
        self, plan: SourcePreparationPlan, *, deadline_at: datetime
    ) -> tuple[PublicSourceAcquisitionEvidenceV1, ...]:
        if not plan.public_sources:
            return ()
        if self._public_acquisition is None:
            raise ServiceError(
                "PUBLIC_SOURCE_ACQUISITION_UNAVAILABLE",
                "required public source capture is not configured",
                status_code=503,
                retryable=False,
            )
        outcomes = []
        for request in plan.public_sources:
            if datetime.now(UTC) >= deadline_at:
                raise SnapshotError(
                    "REQUEST_DEADLINE_EXCEEDED",
                    "public source acquisition deadline expired",
                    retryable=True,
                )
            publication = self._public_acquisition.execute(request)
            outcomes.append(
                self._public_acquisition.read(publication.artifact.artifact_id)
            )
        if (
            plan.public_source_cutoff is not None
            and tuple(outcomes) != plan.public_source_cutoff.captures
        ):
            raise SnapshotError(
                "CURRENT_CAPTURE_MISMATCH",
                "current plan differs from retained source captures",
            )
        return tuple(outcomes)

    def _admit_public_sources(
        self,
        plan: SourcePreparationPlan,
        captures: tuple[PublicSourceAcquisitionEvidenceV1, ...],
        *,
        deadline_at: datetime,
    ) -> tuple[PublicSourceAdmissionEvidenceV1, ...]:
        if not plan.source_admissions:
            return ()
        if self._public_admission is None:
            raise ServiceError(
                "PUBLIC_SOURCE_ADMISSION_UNAVAILABLE",
                "required public source admission is not configured",
                status_code=503,
                retryable=False,
            )
        outcomes = []
        for request in plan.source_admissions:
            if datetime.now(UTC) >= deadline_at:
                raise SnapshotError(
                    "REQUEST_DEADLINE_EXCEEDED",
                    "source admission deadline expired",
                    retryable=True,
                )
            outcome, _ = self._public_admission.execute(request, captures)
            outcomes.append(outcome)
        return tuple(outcomes)

    @staticmethod
    def _matches_source_admissions(
        manifest: DataReleaseManifestV1,
        outcomes: tuple[PublicSourceAdmissionEvidenceV1, ...],
    ) -> bool:
        return all(
            reference in manifest.artifact_refs
            for outcome in outcomes
            for reference in outcome.release_refs
        )

    def _prepare_issuer_market(
        self,
        plan: SourcePreparationPlan,
        snapshot: SourceSnapshotV1,
        admissions: tuple[PublicSourceAdmissionEvidenceV1, ...],
    ) -> tuple[IssuerMarketPreparationEvidenceV1, ArtifactPublicationV1]:
        if plan.issuer_market_policy is None or self._issuer_market_preparation is None:
            raise ValueError("issuer market preparation is not configured")
        return self._issuer_market_preparation.execute(
            plan.issuer_market_policy,
            snapshot=snapshot,
            admissions=tuple(
                item.admission
                for item in admissions
                if isinstance(item.admission, SourceAdmissionV1)
            ),
        )

    def validate_candidate(
        self,
        plan: SourcePreparationPlan,
        candidate: DataReleaseCandidatePublishRequestV1 | None,
        *,
        prepared_facts: _PreparedPlanFacts | None = None,
    ) -> None:
        """Reject incompatible release inputs before source acquisition."""
        if candidate is not None and (
            candidate.manifest.profile_id != plan.release_profile_id
            or candidate.verification.source_revision != plan.source_revision
            or not set(plan.resolution_request().required_fields).issubset(
                candidate.manifest.required_fields
            )
            or not self._matches_release_mappings(
                plan,
                candidate.manifest,
                require_source_bindings=False,
                prepared_facts=prepared_facts,
            )
        ):
            raise ValueError(
                "candidate does not match the plan profile, revision and mappings"
            )

    def run(
        self,
        plan: SourcePreparationPlan,
        *,
        actor_id: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
        candidate: DataReleaseCandidatePublishRequestV1 | None = None,
        prepare_only: bool = False,
        market_policy_authorization: PolicyRecordV1 | None = None,
        market_policy_authorization_digest: str | None = None,
    ) -> ArtifactPublicationV1:
        token = self._mapping_inputs.set(
            (OriginalIssuerEvidenceChecks(), MappingInputDigests())
        )
        try:
            if self._acquisition is None or not isinstance(
                plan, AutomaticSourcePreparationPlanV1
            ):
                return self._run(
                    plan,
                    actor_id=actor_id,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    candidate=candidate,
                    prepare_only=prepare_only,
                    market_policy_authorization=market_policy_authorization,
                    market_policy_authorization_digest=market_policy_authorization_digest,
                )
            with self._acquisition.evidence_operation():
                return self._run(
                    plan,
                    actor_id=actor_id,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    candidate=candidate,
                    prepare_only=prepare_only,
                    market_policy_authorization=market_policy_authorization,
                    market_policy_authorization_digest=market_policy_authorization_digest,
                )
        finally:
            self._mapping_inputs.reset(token)

    def _run(
        self,
        plan: SourcePreparationPlan,
        *,
        actor_id: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
        candidate: DataReleaseCandidatePublishRequestV1 | None = None,
        prepare_only: bool = False,
        market_policy_authorization: PolicyRecordV1 | None = None,
        market_policy_authorization_digest: str | None = None,
    ) -> ArtifactPublicationV1:
        if not actor_id.strip() or not organization_id.strip():
            raise ValueError("runner requires an actor and organization")
        received_at = datetime.now(UTC)
        if deadline_at.tzinfo is None or deadline_at <= received_at:
            raise ValueError("runner deadline must be an unexpired zoned timestamp")
        if self._automatic_release is not None and (
            not isinstance(plan, AutomaticSourcePreparationPlanV1)
            or candidate is not None
        ):
            raise ValueError(
                "automatic release requires an automatic plan without an external candidate"
            )
        if (
            self._automatic_release is not None
            and market_policy_authorization is not None
        ):
            raise ValueError(
                "automatic release requires an already deployed effective market policy"
            )
        if (market_policy_authorization is None) != (
            market_policy_authorization_digest is None
        ):
            raise ValueError("market-policy authorization requires its exact digest")
        if market_policy_authorization is not None and (
            candidate is None or self._market_policy_deployment is None
        ):
            raise ValueError(
                "market policy publication requires a signed candidate and deployment authority"
            )
        deployment_ref = None
        automatic_release_ref = None
        prepared_facts = None
        if (
            plan.issuer_market_policy is not None
            and self._issuer_market_preparation is None
        ):
            raise ValueError(
                "source plan requires configured issuer market preparation"
            )
        if isinstance(plan, AutomaticSourcePreparationPlanV1):
            if self._acquisition is None:
                raise ServiceError(
                    "SOURCE_ACQUISITION_UNAVAILABLE",
                    "automatic source acquisition is not configured",
                    status_code=503,
                    retryable=False,
                )
            for request in plan.ingestions:
                self._acquisition.retained_acquisition(request)
        outcomes = self._retained_outcomes(plan)
        guard_execution_deadline(deadline_at)
        self.validate_candidate(plan, candidate)
        guard_execution_deadline(deadline_at)
        public_outcomes = self._acquire_public_sources(plan, deadline_at=deadline_at)
        admission_outcomes = self._admit_public_sources(
            plan, public_outcomes, deadline_at=deadline_at
        )
        public_issues = tuple(
            sorted(
                {
                    code
                    for outcome in public_outcomes
                    for code in outcome.issues_at(
                        plan.ingestions[0].valuation_timestamp
                    )
                }
                | {
                    code
                    for admission in admission_outcomes
                    for code in admission.issue_codes
                }
                | (
                    {"SOURCE_ADMISSION_RELEASE_MISMATCH"}
                    if candidate is not None
                    and not self._matches_source_admissions(
                        candidate.manifest, admission_outcomes
                    )
                    else set()
                )
            )
        )
        if public_issues:
            if self._acquisition is not None and (
                bool(outcomes)
                or (
                    self._resolve(plan, prepared_facts=prepared_facts) is None
                    and not (
                        candidate is not None
                        and self._candidate_snapshot_available(plan, candidate)
                    )
                )
            ):
                _, outcomes = self._acquire_sources(
                    plan,
                    actor_id=actor_id,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                )
            return self._persist(
                plan,
                SourcePreparationEvidenceV1(
                    source_revision=plan.source_revision,
                    plan_digest=plan.digest,
                    status="blocked",
                    issue_codes=tuple(
                        sorted(
                            set(public_issues)
                            | {
                                code
                                for outcome in outcomes
                                for code in outcome.issue_codes
                            }
                        )
                    ),
                    missing_evidence=tuple(
                        sorted(
                            {
                                field
                                for outcome in outcomes
                                for field in outcome.missing_evidence
                            }
                        )
                    ),
                    source_outcomes=outcomes,
                    public_source_outcomes=public_outcomes,
                    public_source_cutoff=plan.public_source_cutoff,
                    source_admission_outcomes=admission_outcomes,
                ),
                prepared_facts=prepared_facts,
            )
        resolution = self._resolve(plan, prepared_facts=prepared_facts)
        if resolution is None and not (
            candidate is not None
            and self._candidate_snapshot_available(plan, candidate)
        ):
            snapshots, outcomes = self._acquire_sources(
                plan,
                actor_id=actor_id,
                organization_id=organization_id,
                correlation_id=correlation_id,
                deadline_at=deadline_at,
            )
            incomplete = any(
                outcome.quality_status is not QualityStatus.VERIFIED
                for outcome in outcomes
            )
            if incomplete and (
                len(plan.ingestions) == 1 or len(snapshots) != len(outcomes)
            ):
                first_incomplete = next(
                    outcome
                    for outcome in outcomes
                    if outcome.quality_status is not QualityStatus.VERIFIED
                )
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        plan_digest=plan.digest,
                        status="blocked",
                        snapshot_id=first_incomplete.snapshot_id,
                        snapshot_manifest_digest=first_incomplete.manifest_digest,
                        issue_codes=tuple(
                            sorted(
                                {
                                    code
                                    for outcome in outcomes
                                    for code in outcome.issue_codes
                                }
                            )
                        ),
                        missing_evidence=tuple(
                            sorted(
                                {
                                    field
                                    for outcome in outcomes
                                    for field in outcome.missing_evidence
                                }
                            )
                        ),
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
            try:
                snapshot = snapshots[0]
                if len(snapshots) > 1:
                    repository = self._application.snapshot_repository
                    if repository is None:
                        raise ValueError(
                            "history composition requires a snapshot repository"
                        )
                    snapshot = compose_original_history(
                        repository,
                        tuple(item.snapshot_id for item in snapshots),
                        valuation_timestamp=plan.ingestions[0].valuation_timestamp,
                        fiscal_period_selector=plan.ingestions[
                            0
                        ].fiscal_period_selector,
                    )
                if (
                    len(snapshots) > 1
                    or plan.valuation_working_capital_recipe is not None
                    or plan.conditional_capital_recipe is not None
                    or plan.conditional_reinvestment_recipe is not None
                ):
                    prepared_facts = self._prepare_plan_facts(plan, snapshot)
                    issues, missing = self._assess_history_requirements(
                        plan, snapshot, prepared_facts=prepared_facts
                    )
                    if issues:
                        return self._persist(
                            plan,
                            SourcePreparationEvidenceV1(
                                source_revision=plan.source_revision,
                                public_source_outcomes=public_outcomes,
                                public_source_cutoff=plan.public_source_cutoff,
                                source_admission_outcomes=admission_outcomes,
                                plan_digest=plan.digest,
                                status="blocked",
                                snapshot_id=snapshot.snapshot_id,
                                snapshot_manifest_digest=snapshot.manifest_digest,
                                issue_codes=issues,
                                missing_evidence=missing,
                                source_outcomes=outcomes,
                            ),
                            prepared_facts=prepared_facts,
                        )
                    if any(
                        outcome.quality_status is not QualityStatus.VERIFIED
                        for outcome in outcomes
                    ):
                        return self._persist(
                            plan,
                            SourcePreparationEvidenceV1(
                                source_revision=plan.source_revision,
                                public_source_outcomes=public_outcomes,
                                public_source_cutoff=plan.public_source_cutoff,
                                source_admission_outcomes=admission_outcomes,
                                plan_digest=plan.digest,
                                status="blocked",
                                snapshot_id=snapshot.snapshot_id,
                                snapshot_manifest_digest=snapshot.manifest_digest,
                                issue_codes=tuple(
                                    sorted(
                                        {
                                            code
                                            for outcome in outcomes
                                            for code in outcome.issue_codes
                                        }
                                    )
                                )
                                or ("REQUIRED_FACTS_UNAVAILABLE",),
                                missing_evidence=tuple(
                                    sorted(
                                        {
                                            field
                                            for outcome in outcomes
                                            for field in outcome.missing_evidence
                                        }
                                    )
                                ),
                                source_outcomes=outcomes,
                            ),
                            prepared_facts=prepared_facts,
                        )
            except ServiceError as error:
                if error.retryable or error.status_code != 422:
                    raise
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        plan_digest=plan.digest,
                        status="blocked",
                        issue_codes=(error.code,),
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
            except SnapshotError as error:
                if error.retryable:
                    raise
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        plan_digest=plan.digest,
                        status="blocked",
                        issue_codes=(error.code,),
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
            if candidate is not None and snapshot.snapshot_id not in {
                item.snapshot_id for item in candidate.manifest.snapshot_refs
            }:
                raise ValueError("candidate does not contain the acquired snapshot")
            resolution = self._resolve(plan, prepared_facts=prepared_facts)
            if (
                candidate is None
                and resolution is None
                and self._automatic_release is None
            ):
                prepared_release_refs: tuple[ArtifactRefV1, ...] = ()
                if (
                    plan.empty_award_coverage_ref is not None
                    or isinstance(plan, AutomaticSourcePreparationPlanV1)
                    and plan.ingestions[0].supplemental_filing_policy
                    == "sec-equity-award-coverage.v3"
                ):
                    facts_for_release = self._facts_for_snapshot(
                        plan, snapshot, prepared_facts
                    )
                    prepared_release_refs = tuple(
                        sorted(
                            self._prepare_empty_award_dilution(
                                plan,
                                snapshot,
                                facts=facts_for_release.facts,
                                admissions=admission_outcomes,
                            ),
                            key=lambda ref: ref.artifact_id,
                        )
                    )
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        plan_digest=plan.digest,
                        status="release_required",
                        snapshot_id=snapshot.snapshot_id,
                        snapshot_manifest_digest=snapshot.manifest_digest,
                        prepared_release_refs=prepared_release_refs,
                        issue_codes=("DATA_RELEASE_REQUIRED",),
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
        if outcomes:
            # Recover provenance even if activation succeeds before the flow report.
            self._persist_acquisitions(plan, outcomes)
        if self._automatic_release is not None and resolution is None:
            guard_execution_deadline(deadline_at)
            assert isinstance(plan, AutomaticSourcePreparationPlanV1)
            try:
                if prepared_facts is None:
                    assert self._acquisition is not None
                    acquisitions = tuple(
                        self._acquisition.retained_acquisition(request)
                        for request in plan.ingestions
                    )
                    groups = self._plan_mappings(plan, acquisitions=acquisitions)
                    if groups is None:
                        raise DataReleaseError(
                            "AUTOMATIC_PREPARATION_MAPPING_EVIDENCE_MISSING",
                            "release assembly requires retained automatic source mappings",
                        )
                    prepared_facts = self._prepare_plan_facts(
                        plan, snapshot, groups=groups, acquisitions=acquisitions
                    )
                candidate, automatic_release_ref, release_issues = (
                    self._automatic_candidate(
                        plan,
                        snapshot,
                        outcomes,
                        admission_outcomes,
                        prepared_facts=prepared_facts,
                        deadline_at=deadline_at,
                    )
                )
            except (
                DataReleaseError,
                SnapshotError,
                ValueError,
                OSError,
                KeyError,
            ) as error:
                if (
                    isinstance(error, (DataReleaseError, SnapshotError))
                    and error.retryable
                ):
                    raise
                code = (
                    error.code
                    if isinstance(error, (DataReleaseError, SnapshotError))
                    else "AUTOMATIC_PREPARATION_EVIDENCE_INVALID"
                )
                failure = {
                    "protocol": "automatic-release-assembly-failure-v1",
                    "plan_digest": plan.digest,
                    "snapshot_manifest_digest": snapshot.manifest_digest,
                    "code": code,
                    "message": str(error),
                }
                publication = self._artifacts.put_with_receipt(
                    "automatic-release-assembly-failure-" + sha256_digest(failure),
                    failure,
                    (plan.digest, snapshot.manifest_digest),
                )
                automatic_release_ref = ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role="automatic-release-assembly-failure-v1",
                )
                release_issues = (code,)
                candidate = None
            if candidate is None:
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        plan_digest=plan.digest,
                        status="blocked",
                        snapshot_id=snapshot.snapshot_id,
                        snapshot_manifest_digest=snapshot.manifest_digest,
                        issue_codes=release_issues,
                        source_outcomes=outcomes,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        automatic_release_ref=automatic_release_ref,
                    ),
                    prepared_facts=prepared_facts,
                )
            # Successful provenance is retained by the stored signed verification.
            # Serving an already active release must produce the same flow artifact.
            automatic_release_ref = None
        if plan.issuer_market_policy is not None:
            market_manifest: DataReleaseManifestV1 | None
            if candidate is not None:
                market_snapshot = self._candidate_snapshot(
                    plan, candidate, prepared_facts=prepared_facts
                )
                if market_snapshot is None:
                    raise ValueError(
                        "candidate does not contain the source-plan snapshot"
                    )
                market_manifest = candidate.manifest
            else:
                assert resolution is not None
                assert resolution.data_release_manifest_digest is not None
                market_snapshot = self._application.snapshot(resolution.snapshot_id)
                market_manifest = self._metadata.get_data_release_manifest(
                    resolution.data_release_manifest_digest
                )
            market, _ = self._prepare_issuer_market(
                plan, market_snapshot, admission_outcomes
            )
            market_issues = market.issue_codes
            if not market_issues and (
                not isinstance(market_manifest, DataReleaseManifestV1)
                or any(
                    ref not in market_manifest.artifact_refs
                    for ref in market.release_refs
                )
            ):
                market_issues = ("ISSUER_MARKET_PREPARATION_RELEASE_MISMATCH",)
            if market_issues:
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        plan_digest=plan.digest,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        status="blocked",
                        automatic_release_ref=automatic_release_ref,
                        snapshot_id=market_snapshot.snapshot_id,
                        snapshot_manifest_digest=market_snapshot.manifest_digest,
                        issue_codes=market_issues,
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
        if candidate is not None:
            if market_policy_authorization is not None:
                assert self._market_policy_deployment is not None
                assert market_policy_authorization_digest is not None
                deployment_snapshot = self._candidate_snapshot(
                    plan, candidate, prepared_facts=prepared_facts
                )
                if deployment_snapshot is None:
                    raise ValueError(
                        "policy candidate does not contain the requested snapshot"
                    )
                try:
                    guard_execution_deadline(deadline_at)
                    deployment, publication = self._market_policy_deployment.publish(
                        candidate,
                        authorization=market_policy_authorization,
                        authorization_digest=market_policy_authorization_digest,
                        snapshot_id=deployment_snapshot.snapshot_id,
                        organization_id=organization_id,
                        deadline_at=deadline_at,
                    )
                except DataReleaseError as error:
                    return self._persist(
                        plan,
                        SourcePreparationEvidenceV1(
                            source_revision=plan.source_revision,
                            plan_digest=plan.digest,
                            public_source_outcomes=public_outcomes,
                            public_source_cutoff=plan.public_source_cutoff,
                            source_admission_outcomes=admission_outcomes,
                            status="blocked",
                            snapshot_id=deployment_snapshot.snapshot_id,
                            snapshot_manifest_digest=deployment_snapshot.manifest_digest,
                            data_release_manifest_digest=candidate.manifest.manifest_digest,
                            issue_codes=(error.code,),
                            automatic_release_ref=automatic_release_ref,
                            source_outcomes=outcomes,
                        ),
                        prepared_facts=prepared_facts,
                    )
                deployment_ref = ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role=deployment.protocol,
                )
            self._activate(
                candidate,
                actor_id=actor_id,
                organization_id=organization_id,
                correlation_id=correlation_id,
                plan=plan,
                deadline_at=deadline_at,
                prepared_facts=prepared_facts,
            )
            resolution = self._resolve(plan, prepared_facts=prepared_facts)
            if resolution is None:
                raise ServiceError(
                    "DATA_RELEASE_SNAPSHOT_MISMATCH",
                    "activated candidate does not resolve the requested source and date",
                    status_code=409,
                    retryable=False,
                )
        assert resolution is not None
        if resolution.data_release_manifest_digest is None:
            raise ValueError("preparation requires an immutable data release")
        if admission_outcomes:
            manifest = self._metadata.get_data_release_manifest(
                resolution.data_release_manifest_digest
            )
            if not isinstance(
                manifest, DataReleaseManifestV1
            ) or not self._matches_source_admissions(manifest, admission_outcomes):
                return self._persist(
                    plan,
                    SourcePreparationEvidenceV1(
                        source_revision=plan.source_revision,
                        public_source_outcomes=public_outcomes,
                        public_source_cutoff=plan.public_source_cutoff,
                        source_admission_outcomes=admission_outcomes,
                        plan_digest=plan.digest,
                        status="blocked",
                        snapshot_id=resolution.snapshot_id,
                        snapshot_manifest_digest=self._application.snapshot(
                            resolution.snapshot_id
                        ).manifest_digest,
                        data_release_manifest_digest=resolution.data_release_manifest_digest,
                        market_policy_deployment_ref=deployment_ref,
                        automatic_release_ref=automatic_release_ref,
                        issue_codes=("SOURCE_ADMISSION_RELEASE_MISMATCH",),
                        source_outcomes=outcomes,
                    ),
                    prepared_facts=prepared_facts,
                )
        snapshot_digest = self._application.snapshot(
            resolution.snapshot_id
        ).manifest_digest
        try:
            preparation = self._application.prepare_valuation(
                ValuationEvidenceReadRequestV1(
                    contract_version="fundamental.v1",
                    snapshot_id=resolution.snapshot_id,
                    data_release_manifest_digest=resolution.data_release_manifest_digest,
                    model_id=plan.model_id,
                ),
                deadline_at=deadline_at,
            )
        except ServiceError as error:
            if error.retryable or error.status_code != 422:
                raise
            return self._persist(
                plan,
                SourcePreparationEvidenceV1(
                    source_revision=plan.source_revision,
                    public_source_outcomes=public_outcomes,
                    public_source_cutoff=plan.public_source_cutoff,
                    source_admission_outcomes=admission_outcomes,
                    plan_digest=plan.digest,
                    status="blocked",
                    snapshot_id=resolution.snapshot_id,
                    snapshot_manifest_digest=snapshot_digest,
                    data_release_manifest_digest=resolution.data_release_manifest_digest,
                    market_policy_deployment_ref=deployment_ref,
                    automatic_release_ref=automatic_release_ref,
                    issue_codes=(error.code,),
                    source_outcomes=outcomes,
                ),
                prepared_facts=prepared_facts,
            )
        guard_execution_deadline(deadline_at)
        if preparation.status != "prepared" or preparation.input is None:
            return self._persist(
                plan,
                SourcePreparationEvidenceV1(
                    source_revision=plan.source_revision,
                    public_source_outcomes=public_outcomes,
                    public_source_cutoff=plan.public_source_cutoff,
                    source_admission_outcomes=admission_outcomes,
                    plan_digest=plan.digest,
                    status="blocked",
                    snapshot_id=resolution.snapshot_id,
                    snapshot_manifest_digest=snapshot_digest,
                    data_release_manifest_digest=resolution.data_release_manifest_digest,
                    market_policy_deployment_ref=deployment_ref,
                    automatic_release_ref=automatic_release_ref,
                    issue_codes=preparation.issue_codes,
                    missing_evidence=preparation.missing_evidence,
                    source_outcomes=outcomes,
                    preparation=preparation,
                ),
                prepared_facts=prepared_facts,
            )
        if prepare_only:
            return self._persist(
                plan,
                SourcePreparationEvidenceV1(
                    source_revision=plan.source_revision,
                    public_source_outcomes=public_outcomes,
                    public_source_cutoff=plan.public_source_cutoff,
                    source_admission_outcomes=admission_outcomes,
                    plan_digest=plan.digest,
                    status="prepared",
                    snapshot_id=resolution.snapshot_id,
                    snapshot_manifest_digest=snapshot_digest,
                    data_release_manifest_digest=resolution.data_release_manifest_digest,
                    market_policy_deployment_ref=deployment_ref,
                    automatic_release_ref=automatic_release_ref,
                    source_outcomes=outcomes,
                    preparation=preparation,
                ),
                prepared_facts=prepared_facts,
            )
        self._verify_original_boundary(plan)
        calculation = self._application._calculate_prepared_scenario(
            preparation,
            correlation_id=correlation_id,
            deadline_at=deadline_at,
        )
        guard_execution_deadline(deadline_at)
        if not isinstance(calculation, UncertaintyReportV1):
            raise TypeError(
                "automatic preparation must retain the service uncertainty report"
            )
        calculation = calculation.model_copy(
            update={
                "base": calculation.base.model_copy(
                    update={"correlation_id": "persisted"}
                ),
                "scenario_results": tuple(
                    item.model_copy(update={"correlation_id": "persisted"})
                    for item in calculation.scenario_results
                ),
            }
        )
        return self._persist(
            plan,
            SourcePreparationEvidenceV1(
                source_revision=plan.source_revision,
                public_source_outcomes=public_outcomes,
                public_source_cutoff=plan.public_source_cutoff,
                source_admission_outcomes=admission_outcomes,
                plan_digest=plan.digest,
                status="calculated",
                snapshot_id=resolution.snapshot_id,
                snapshot_manifest_digest=snapshot_digest,
                data_release_manifest_digest=resolution.data_release_manifest_digest,
                market_policy_deployment_ref=deployment_ref,
                automatic_release_ref=automatic_release_ref,
                issue_codes=preparation.issue_codes,
                missing_evidence=preparation.missing_evidence,
                source_outcomes=outcomes,
                preparation=preparation,
                calculation=calculation,
            ),
            prepared_facts=prepared_facts,
        )


def _runtime_issuer_market_preparation(
    application: FundamentalApplication,
) -> IssuerMarketPreparation:
    from .sec_classification_snapshot import SecSnapshotClassificationSources
    from .sec_classification_source import SecSubmissionClassificationProvider
    from .sec_sic_damodaran_crosswalk import SecSicDamodaranIndustryCrosswalk
    from .sec_state_country_crosswalk import SecStateCountryCrosswalk

    if application.content_store is None:
        raise ValueError("issuer market preparation requires retained original bytes")
    return IssuerMarketPreparation(
        classification_provider=SecSubmissionClassificationProvider(),
        classification_sources=SecSnapshotClassificationSources(
            application.content_store,
            originals=application.statement_originals,
            artifacts=application.artifact_store,
        ),
        country_provider=SecStateCountryCrosswalk(),
        industry_provider=SecSicDamodaranIndustryCrosswalk(),
        artifacts=application.artifact_store,
    )


async def _run_command(args: argparse.Namespace) -> ArtifactPublicationV1:
    package_root = Path(__file__).resolve().parents[2]
    for root in (package_root, package_root.parent / "finance-agent-core"):
        root_string = str(root)
        if (
            root / "src/shared/internal_services"
        ).is_dir() and root_string not in sys.path:
            sys.path.insert(0, root_string)
    from .app import app

    plan = SOURCE_PREPARATION_PLAN.validate_json(args.plan.read_bytes())
    if plan.digest != args.plan_digest:
        raise ValueError("plan digest does not match the pinned input")
    candidate = (
        DataReleaseCandidatePublishRequestV1.model_validate_json(
            args.candidate.read_bytes()
        )
        if args.candidate
        else None
    )
    authorization = (
        PolicyRecordV1.model_validate_json(
            args.market_policy_authorization.read_bytes()
        )
        if args.market_policy_authorization
        else None
    )
    if (authorization is None) != (args.market_policy_authorization_digest is None):
        raise ValueError("market-policy authorization requires its exact digest")
    if authorization is not None and (
        candidate is None
        or args.runtime_source_revision != plan.source_revision
        or sha256_digest(authorization) != args.market_policy_authorization_digest
    ):
        raise ValueError(
            "policy publication requires a signed candidate, exact authorization and runtime revision"
        )
    received_at = datetime.now(UTC)
    deadline_at = received_at + timedelta(seconds=args.timeout_seconds)
    if not args.actor.strip() or not args.organization.strip():
        raise ValueError("runner requires an actor and organization")
    async with app.router.lifespan_context(app):
        application = app.state.application
        if not application.ready or app.state.metadata_store is None:
            raise RuntimeError(
                "Fundamental persistence and trust configuration are unavailable"
            )
        canary = None
        trust_roots_file = os.getenv("FUNDAMENTAL_DATA_RELEASE_TRUST_ROOTS_FILE")
        if trust_roots_file:
            canary = DataReleaseCanaryRunner(
                snapshot_repository=application.snapshot_repository,
                fact_repository=application.fact_repository,
                mapping_reader=app.state.metadata_store,
                artifact_reader=application.artifact_store,
                trust_roots=DataReleaseTrustRootsV1.from_file(Path(trust_roots_file)),
                quote_providers=application.quote_providers,
                macro_providers=application.macro_providers,
                reference_providers=application.reference_providers,
                source_use_policy=application.source_use_policy,
                policy_registry=application.policy_registry,
                statement_originals=application.statement_originals,
            )
        if isinstance(plan, AutomaticSourcePreparationPlanV1):
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric.ed25519 import (
                Ed25519PrivateKey,
            )

            if (
                not trust_roots_file
                or args.machine_private_key is None
                or args.runtime_source_revision is None
                or app.state.sec_acquisition is None
            ):
                raise ValueError(
                    "automatic source preparation requires deployment trust, machine key, source revision and SEC runtime"
                )
            key = serialization.load_pem_private_key(
                args.machine_private_key.read_bytes(), password=None
            )
            if not isinstance(key, Ed25519PrivateKey):
                raise ValueError("automatic mapping requires an Ed25519 deployment key")
            acquisition = app.state.sec_acquisition
            acquisition.automatic_mapping_authority = AutomaticSourceMappingAuthority(
                artifacts=application.artifact_store,
                content=acquisition.content_store,
                metadata=app.state.metadata_store,
                trust_roots=DataReleaseTrustRootsV1.from_file(Path(trust_roots_file)),
                private_key=key,
                source_revision=args.runtime_source_revision,
                taxonomy_cache_dir=acquisition.settings.taxonomy_cache_dir,
                taxonomy_cache_sha256=acquisition.settings.taxonomy_cache_sha256,
            )
        automatic_release = None
        automatic_release_policy = None
        market_preparation = (
            _runtime_issuer_market_preparation(application)
            if plan.issuer_market_policy is not None
            else None
        )
        if (args.automatic_release_policy is None) != (
            args.release_private_key is None
        ):
            raise ValueError(
                "automatic release requires deployment policy and signing key"
            )
        if args.automatic_release_policy is not None:
            if (
                not isinstance(plan, AutomaticSourcePreparationPlanV1)
                or not trust_roots_file
                or not args.runtime_source_revision
                or candidate is not None
                or application.snapshot_repository is None
                or application.fact_repository is None
            ):
                raise ValueError(
                    "automatic release requires automatic source preparation and configured trust"
                )
            release_key = serialization.load_pem_private_key(
                args.release_private_key.read_bytes(), password=None
            )
            if not isinstance(release_key, Ed25519PrivateKey):
                raise ValueError("automatic release requires an Ed25519 deployment key")
            automatic_release_policy = AutomaticDataReleasePolicyV1.model_validate_json(
                args.automatic_release_policy.read_bytes()
            )
        public_acquisition = None
        if plan.public_sources:
            user_agent = os.getenv("FUNDAMENTAL_PUBLIC_SOURCE_USER_AGENT") or os.getenv(
                "FUNDAMENTAL_SEC_USER_AGENT"
            )
            if not user_agent or application.content_store is None:
                raise ValueError(
                    "public preparation requires a contact User-Agent and content store"
                )
            public_acquisition = PublicSourceAcquisition(
                provider=quote_preparation_source_adapter(
                    user_agent=user_agent,
                    policy=application.source_use_policy,
                    api_key_file=Path(
                        os.environ["FUNDAMENTAL_TWELVE_DATA_API_KEY_FILE"]
                    )
                    if os.getenv("FUNDAMENTAL_TWELVE_DATA_API_KEY_FILE")
                    else None,
                ),
                artifacts=application.artifact_store,
                content=application.content_store,
                capture_lock=PostgresPublicCaptureLock(app.state.metadata_store),
            )
        public_admission = None
        if plan.source_admissions:
            if public_acquisition is None or application.source_use_policy is None:
                raise ValueError(
                    "source admission requires acquisition and trusted policy"
                )
            public_admission = PublicSourceAdmission(
                acquisitions=public_acquisition,
                artifacts=application.artifact_store,
                policy=application.source_use_policy,
                macro_providers=application.macro_providers,
                reference_providers=application.reference_providers,
                quote_providers=application.quote_providers,
            )
        if automatic_release_policy is not None:
            market_authority = None
            if automatic_release_policy.market_policy_authorization is not None:
                if (
                    public_acquisition is None
                    or public_admission is None
                    or market_preparation is None
                    or app.state.sec_acquisition is None
                    or application.content_store is None
                ):
                    raise ValueError(
                        "automatic market authority requires all configured source owners"
                    )
                from .annual_discovery_service import AnnualDiscovery
                from .automatic_market_authority import AutomaticMarketAuthorityRuntime
                from .original_preparation import OriginalPreparation
                from .original_source_plan import OriginalSourcePlan

                source_lock = PostgresPublicCaptureLock(app.state.metadata_store)
                originals = OriginalPreparation(
                    discovery=AnnualDiscovery(
                        provider=app.state.sec_acquisition.adapter,
                        artifacts=application.artifact_store,
                        content=application.content_store,
                        capture_lock=source_lock,
                    ),
                    validator=app.state.sec_acquisition,
                    artifacts=application.artifact_store,
                    content=application.content_store,
                    capture_lock=source_lock,
                )
                market_authority = AutomaticMarketAuthorityRuntime(
                    compiler=OriginalSourcePlan(
                        originals=originals,
                        artifacts=application.artifact_store,
                        compilation_lock=source_lock,
                    ),
                    current=CurrentSourcePreparation(
                        acquisitions=public_acquisition,
                        artifacts=application.artifact_store,
                        selection_lock=source_lock,
                    ),
                    acquisitions=public_acquisition,
                    admissions=public_admission,
                    preparation=market_preparation,
                )
            assert trust_roots_file is not None
            assert isinstance(release_key, Ed25519PrivateKey)
            automatic_release = AutomaticDataReleaseService(
                snapshots=application.snapshot_repository,
                facts=application.fact_repository,
                mappings=app.state.metadata_store,
                artifacts=application.artifact_store,
                trust_roots=DataReleaseTrustRootsV1.from_file(Path(trust_roots_file)),
                policy=automatic_release_policy,
                private_key=release_key,
                source_revision=args.runtime_source_revision,
                quote_providers=application.quote_providers,
                macro_providers=application.macro_providers,
                reference_providers=application.reference_providers,
                source_use_policy=application.source_use_policy,
                policy_registry=application.policy_registry,
                market_authority=market_authority,
            )
        policy_deployment = None
        if authorization is not None:
            if (
                not trust_roots_file
                or application.policy_registry is None
                or application.source_use_policy is None
                or application.fact_repository is None
                or application.snapshot_repository is None
            ):
                raise ValueError(
                    "market-policy publication requires configured deployment trust and evidence repositories"
                )
            policy_deployment = MarketPolicyDeployment(
                policies=MetadataPolicyRepository(app.state.metadata_store),
                registry=application.policy_registry,
                snapshots=application.snapshot_repository,
                facts=application.fact_repository,
                mappings=app.state.metadata_store,
                artifacts=application.artifact_store,
                trust_roots=DataReleaseTrustRootsV1.from_file(Path(trust_roots_file)),
                source_use_policy=application.source_use_policy,
                macro_providers=application.macro_providers,
                reference_providers=application.reference_providers,
                quote_providers=application.quote_providers,
                authorized_organizations=application.config.release_publish_authorized_organizations,
                runtime_source_revision=args.runtime_source_revision,
            )
        runner = SourcePreparationRunner(
            application=application,
            metadata=app.state.metadata_store,
            acquisition=app.state.sec_acquisition,
            artifacts=application.artifact_store,
            canary=canary,
            market_policy_deployment=policy_deployment,
            public_acquisition=public_acquisition,
            public_admission=public_admission,
            issuer_market_preparation=market_preparation,
            automatic_release=automatic_release,
            automatic_release_policy=automatic_release_policy,
        )
        runner.validate_candidate(plan, candidate)
        selected = None
        selection_publication = None
        if args.current:
            if public_acquisition is None:
                raise ValueError("current preparation requires public source requests")
            selected, selection_publication = CurrentSourcePreparation(
                acquisitions=public_acquisition,
                artifacts=application.artifact_store,
                selection_lock=PostgresPublicCaptureLock(app.state.metadata_store),
            ).execute(
                CurrentSourcePreparationRequestV1(template=plan),
                deadline_at=deadline_at,
            )
            if selected.plan is None:
                acquisitions = runner.acquire_sources(
                    plan,
                    actor_id=args.actor,
                    organization_id=args.organization,
                    correlation_id=f"source-preparation:{plan.digest[:32]}",
                    deadline_at=deadline_at,
                )
                return CurrentSourcePreparationPublicationV1(
                    artifact=selection_publication.artifact,
                    wrote=selection_publication.wrote,
                    current_selection=selected,
                    current_selection_publication=selection_publication,
                    source_acquisitions_publication=acquisitions,
                )
            plan = selected.plan
        publication = runner.run(
            plan,
            actor_id=args.actor,
            organization_id=args.organization,
            correlation_id=f"source-preparation:{plan.digest[:32]}",
            deadline_at=deadline_at,
            candidate=candidate,
            prepare_only=args.prepare_only,
            market_policy_authorization=authorization,
            market_policy_authorization_digest=args.market_policy_authorization_digest,
        )
        if selected is None:
            return publication
        assert selection_publication is not None
        return CurrentSourcePreparationPublicationV1(
            artifact=publication.artifact,
            wrote=publication.wrote,
            current_selection=selected,
            current_selection_publication=selection_publication,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-digest", required=True)
    parser.add_argument(
        "--current",
        action="store_true",
        help="capture current public originals, then freeze and reuse the effective valuation plan",
    )
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--market-policy-authorization", type=Path)
    parser.add_argument("--market-policy-authorization-digest")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--machine-private-key", type=Path)
    parser.add_argument("--automatic-release-policy", type=Path)
    parser.add_argument("--release-private-key", type=Path)
    parser.add_argument("--runtime-source-revision")
    parser.add_argument("--actor", required=True)
    parser.add_argument("--organization", required=True)
    parser.add_argument(
        "--timeout-seconds", type=int, choices=range(1, 3601), default=300
    )
    args = parser.parse_args(argv)
    try:
        receipt = asyncio.run(_run_command(args))
        write_stdout(canonical_bytes(receipt) + b"\n")
    except SnapshotError as error:
        print(
            canonical_bytes(
                {
                    "protocol": "source-preparation-error-v1",
                    "plan_digest": args.plan_digest,
                    "code": error.code,
                    "message": error.message,
                    "retryable": error.retryable,
                    "evidence_ref": error.evidence_ref,
                }
            ).decode("utf-8"),
            file=sys.stderr,
        )
        return 2
    except (
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
        ServiceError,
        DataReleaseError,
    ) as error:
        print(f"source preparation failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
