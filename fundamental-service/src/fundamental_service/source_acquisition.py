"""Authenticated orchestration for versioned, service-owned SEC ingestion."""

from __future__ import annotations

import hashlib
import json
import platform
import re
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from functools import partial
from importlib.metadata import version
from pathlib import Path
from typing import Literal, Protocol

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
)

from .annual_discovery import AnnualFilingV1
from .annual_discovery_service import AnnualDiscovery
from .arelle_parser import (
    ArelleParserError,
    ArelleValidationProfileV1,
    ParserResourcePolicy,
    _directory_hash,
    fact_semantic_digest,
)
from .artifact_evidence import retained_artifact_operation
from .automatic_mapping_batch import (
    AutomaticMappingBatchDecisionV1,
    AutomaticMappingBatchRequestV1,
    StatementMappingBatchDecisionV1,
    StatementMappingBatchRequestV1,
)
from .automatic_source_mapping import (
    AutomaticSecIngestionRequestV1,
    AutomaticSourceMappingAuthority,
    AutomaticSourceRequestV1,
    AutomaticStatementSecIngestionRequestV1,
    original_selection_at,
)
from .companyfacts_observations import (
    CompanyFactsRoleEvidenceV1,
    parse_companyfacts_role_evidence,
    refused_companyfacts_role_evidence,
)
from .contracts import (
    IdentityResolutionRequestV1,
    IdentityResolutionV1,
    IdentitySourceEvidenceV1,
    identity_source_artifact_id,
    IssueV1,
    QualityStatus,
    SecFilingSelectorV1,
    SecIngestionRequestV1,
    SecIngestionResponseV1,
    SecIngestionSourceV1,
    SecParserPreparationRequestV1,
    SecParserPreparationResponseV1,
    SecSourceRequestV1,
    Severity,
    SourceRole,
    SourceSnapshotV1,
)
from .data_releases import ArtifactRefV1, DataReleaseError
from .dqc_applicability import dqc_applicability_policy_digest
from .dqc_rulesets import DQC_V18_PROFILE_ID, DqcRulesetCatalogV1
from .facts import CanonicalFactRepository, CanonicalMappingV1
from .fiscal_diagnostic_focus import run_fiscal_diagnostic_focus
from .fiscal_discovery import FiscalDiscovery, FiscalDiscoveryStore
from .fiscal_focus_witness import (
    FiscalDiagnosticFocusWitnessOwner,
    configured_focus_authority,
    configured_focus_private_key,
)
from .fiscal_source_closure import FiscalSourceClosure
from .fiscal_source_contracts import FiscalFilingV1
from .fiscal_source_validation import (
    SecFiscalSourceValidation,
    fiscal_validation_budget,
    resolve_fiscal_validation_profile,
)
from .fiscal_validation_contracts import (
    FISCAL_TAXONOMY_CACHE_SHA256,
    FiscalValidationPinV1,
)
from .historical_dqc import historical_profile
from .ingestion import SecIngestionService, read_sec_xbrl_archive
from .ingestion_mapping import ValidatedOriginalV1
from .inline_xbrl import (
    InlineDocumentSetError,
    inline_document_metadata,
    select_inline_document_set,
)
from .issuer_identity import (
    IdentityResolutionError,
    original_history_identity_key,
    resolve_issuer_cik,
)
from .sec_identity_resolution import resolve_sec_issuer_identity
from .mapping_input_storage import read_mapping_batch_input
from .metadata_budget import metadata_operation_budget
from .metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
)
from .operations import ServiceError, guard_execution_deadline
from .original_issuer import OriginalOperatingSourceV1, evaluate_original_issuer
from .original_preparation import (
    OriginalPreparation,
    OriginalPreparationReads,
    OriginalValidationEvidenceV1,
    OriginalValidationRequestV1,
    OriginalValidationRuntimeV1,
    StatementOriginalPreparationRequestV1,
    StatementRuntimeSelectionV1,
    ValuationOriginalPreparationRequestV1,
)
from .parser_action_identity import IncompleteParserClosure, ParserBuildChecks
from .parser_action_evidence import require_current_parser_action_refs
from .parser_actions import postgres_parser_actions
from .public_acquisition import read_public_source_acquisition
from .quarterly_capital_fact_set import QuarterlyCapitalFactSetV1
from .q3_asset_perimeter_mapping import QuarterlyAssetPerimeterDecisionV1
from .q3_cash_mapping import QuarterlyCashMappingDecisionV1
from .q3_common_stock_mapping import QuarterlyCommonSharesMappingDecisionV1
from .q3_held_for_sale_mapping import QuarterlyHeldForSaleAssetMappingDecisionV1
from .q3_lease_mapping import QuarterlyOperatingLeaseMappingDecisionV1
from .q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
)
from .q3_preferred_stock_mapping import QuarterlyPreferredStockMappingDecisionV1
from .quarterly_accounting_contracts import QuarterlyCurrentDebtMappingDecisionV1
from .quarterly_mapping import (
    QuarterlyCapitalFactSetPreparationRequestV1,
    QuarterlyCommonSharesMappingPreparationRequestV1,
    QuarterlyCashMappingPreparationRequestV1,
    QuarterlyCurrentDebtMappingPreparationRequestV1,
    QuarterlyOperatingLeaseMappingPreparationRequestV1,
    QuarterlyHeldForSaleAssetMappingPreparationRequestV1,
    QuarterlyAssetPerimeterMappingPreparationRequestV1,
    QuarterlyNoncontrollingInterestMappingPreparationRequestV1,
    QuarterlyPreferredStockMappingPreparationRequestV1,
    prepare_quarterly_capital_fact_set,
    prepare_quarterly_common_shares,
    prepare_quarterly_cash,
    prepare_quarterly_current_debt,
    prepare_quarterly_held_for_sale_assets,
    prepare_quarterly_asset_perimeter,
    prepare_quarterly_operating_leases,
    prepare_quarterly_noncontrolling_interest,
    prepare_quarterly_preferred_stock,
)
from .sec_capture import (
    RetainedSecSourceAdapter,
    SecCaptureScopeV1,
)
from .sec_legacy_document import (
    SecLegacyDocumentError,
    locate_legacy_submission_documents,
    locate_named_submission_documents,
    verify_submission_index_html,
)
from .sec_source import (
    SEC_TERMS,
    SecEdgarSourceAdapter,
    SecRequestPolicy,
    SecSourceCapturePort,
    SecSourceError,
    sec_deadline_exceeded,
)
from .sec_submissions import SecRecentFilingsV1, SecSubmissionsV1
from .sec_taxonomy_namespace import package_us_gaap_namespace
from .serialization import sha256_digest
from .snapshots import CapturedSource, ContentAddressedStore, SnapshotRepository
from .source_errors import SnapshotError

IDENTITY_MAPPING_VERSION: Literal["sec-issuer-identity-v1"] = "sec-issuer-identity-v1"
_SUPPORTED_SEC_FILING_FORMS = frozenset({"10-K", "10-K/A", "10-Q", "10-Q/A"})
_AWARD_PROXY_LOOKBACK_DAYS = 548
MAX_AUTOMATIC_AWARD_SOURCE_FILINGS = 40
_AWARD_PROXY_BASE_FORM = "DEF 14A"
_AWARD_PROXY_COMPANION_FORMS = frozenset({"DEF 14A/A", "DEFA14A", "DEFA14A/A"})


def _legacy_submission_index_is_bound(names: list[str], accession_number: str) -> bool:
    """Require the accession's listed index JSON and complete submission member."""

    return (
        names.count(f"{accession_number}-index.json") == 1
        and names.count(f"{accession_number}.txt") == 1
    )


class _SecPayload(BaseModel):
    model_config = ConfigDict(extra="allow")


class _FilingIndexItem(_SecPayload):
    name: str
    type: str | None = None
    size: int | str


class _FilingIndexDirectory(_SecPayload):
    item: list[_FilingIndexItem]


class _FilingIndex(_SecPayload):
    directory: _FilingIndexDirectory


@dataclass(frozen=True)
class SecAcquisitionSettings:
    taxonomy_cache_dir: Path
    taxonomy_manifest_id: str
    taxonomy_version: str
    taxonomy_cache_sha256: str
    edgar_plugin_dir: Path
    xule_plugin_dir: Path
    dqc_ruleset_path: Path
    edgar_plugin_sha256: str
    xule_plugin_sha256: str
    dqc_ruleset_sha256: str
    supported_filing_years: tuple[int, ...]
    supported_filing_forms: tuple[str, ...]
    historical_dqc_dir: Path | None = None
    historical_dqc_sha256: str | None = None
    dqc_ruleset_catalog: DqcRulesetCatalogV1 | None = None
    dqc_v18_ruleset_catalog: DqcRulesetCatalogV1 | None = None

    def __post_init__(self) -> None:
        if self.dqc_ruleset_catalog is not None:
            if self.dqc_ruleset_catalog.dqc_version != "v31.0.3":
                raise ValueError("modern SEC catalog requires DQC v31.0.3")
            self.dqc_ruleset_catalog.verify_files()
        if self.dqc_v18_ruleset_catalog is not None:
            if self.dqc_v18_ruleset_catalog.dqc_version != "v18":
                raise ValueError("V18 SEC catalog requires DQC v18")
            self.dqc_v18_ruleset_catalog.verify_files()
        if (self.historical_dqc_dir is None) != (self.historical_dqc_sha256 is None):
            raise ValueError(
                "historical DQC source and hash must be configured together"
            )
        if self.historical_dqc_dir is not None:
            if not self.historical_dqc_dir.is_dir():
                raise ValueError("pinned historical DQC source is unavailable")
            if _directory_hash(self.historical_dqc_dir) != self.historical_dqc_sha256:
                raise ValueError("pinned historical DQC source hash does not match")
        if (
            not self.supported_filing_years
            or tuple(sorted(set(self.supported_filing_years)))
            != self.supported_filing_years
        ):
            raise ValueError("SEC validation runtime must declare sorted filing years")
        if any(year < 2000 or year > 2100 for year in self.supported_filing_years):
            raise ValueError("SEC validation runtime filing years are invalid")
        if (
            not self.supported_filing_forms
            or tuple(sorted(set(self.supported_filing_forms)))
            != self.supported_filing_forms
            or any(
                form not in _SUPPORTED_SEC_FILING_FORMS
                for form in self.supported_filing_forms
            )
        ):
            raise ValueError("SEC validation runtime filing forms are invalid")
        if not self.taxonomy_cache_dir.is_dir():
            raise ValueError("pinned SEC taxonomy cache is unavailable")
        if _directory_hash(self.taxonomy_cache_dir) != self.taxonomy_cache_sha256:
            raise ValueError("pinned SEC taxonomy cache hash does not match")
        if not self.edgar_plugin_dir.is_dir():
            raise ValueError("pinned EDGAR validation plugin is unavailable")
        if not self.xule_plugin_dir.is_dir():
            raise ValueError("pinned XULE validation plugin is unavailable")
        if not self.dqc_ruleset_path.is_file():
            raise ValueError("pinned DQC ruleset is unavailable")
        if _directory_hash(self.edgar_plugin_dir) != self.edgar_plugin_sha256:
            raise ValueError("pinned EDGAR validation plugin hash does not match")
        if _directory_hash(self.xule_plugin_dir) != self.xule_plugin_sha256:
            raise ValueError("pinned XULE validation plugin hash does not match")
        if (
            hashlib.sha256(self.dqc_ruleset_path.read_bytes()).hexdigest()
            != self.dqc_ruleset_sha256
        ):
            raise ValueError("pinned DQC ruleset hash does not match")


def parse_supported_filing_years(value: str | None) -> tuple[int, ...] | None:
    """Decode the deployment's certified SEC filing-year compatibility pin."""
    if value is None or not value.strip():
        return None
    try:
        years = tuple(sorted({int(item.strip()) for item in value.split(",")}))
    except ValueError as error:
        raise ValueError(
            "FUNDAMENTAL_SEC_SUPPORTED_FILING_YEARS must be comma-separated years"
        ) from error
    if not years or any(year < 2000 or year > 2100 for year in years):
        raise ValueError(
            "FUNDAMENTAL_SEC_SUPPORTED_FILING_YEARS contains an invalid year"
        )
    return years


def parse_supported_filing_forms(value: str | None) -> tuple[str, ...] | None:
    """Decode the deployment's certified SEC filing-form compatibility pin."""
    if value is None or not value.strip():
        return None
    forms = tuple(sorted({item.strip() for item in value.split(",") if item.strip()}))
    if not forms or any(form not in _SUPPORTED_SEC_FILING_FORMS for form in forms):
        raise ValueError(
            "FUNDAMENTAL_SEC_SUPPORTED_FILING_FORMS contains an invalid form"
        )
    return forms


@dataclass(frozen=True)
class _SelectedFiling:
    accession_number: str
    form: str
    filing_date: date
    accepted_at: datetime
    primary_document: str | None
    is_inline_xbrl: bool | None = None

    @property
    def is_amendment(self) -> bool:
        return self.form.endswith("/A")


@dataclass(frozen=True)
class _OriginalPackage:
    index_source: CapturedSource
    submission_source: CapturedSource
    xbrl_entrypoint: str
    dts_filenames: tuple[str, ...]
    archive_filename: str
    inline_documents: tuple[str, ...] = ()


@dataclass(frozen=True)
class _PreparedFiling:
    filing: _SelectedFiling
    validated: ValidatedOriginalV1
    sources: tuple[CapturedSource, ...]


class IdentityResolutionArtifactWriter(Protocol):
    def put_bytes_with_receipt(
        self,
        artifact_id: str,
        payload: bytes,
        dependency_hashes: tuple[str, ...] = (),
        *,
        media_type: str = "application/octet-stream",
        retention: Literal["evidence", "operational_cache"] = "evidence",
    ) -> object: ...


class SecIdentityResolutionUseCase:
    """Resolve issuer identity from captured SEC evidence owned by the service."""

    def __init__(
        self,
        *,
        adapter: SecSourceCapturePort,
        metadata: PostgresMetadataStore,
        content_store: ContentAddressedStore,
        artifacts: IdentityResolutionArtifactWriter,
        authorized_organizations: frozenset[str],
    ) -> None:
        self.adapter = adapter
        self.metadata = metadata
        self.content_store = content_store
        self.artifacts = artifacts
        self.authorized_organizations = authorized_organizations

    def _audit(
        self,
        *,
        request: IdentityResolutionRequestV1,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        sources: list[CapturedSource],
        outcome: str,
        diagnostics: dict[str, object] | None = None,
    ) -> None:
        acquisition_key = sha256_digest(
            {
                "operation": "resolve-issuer-identity",
                "ticker": request.ticker,
                "mapping_version": IDENTITY_MAPPING_VERSION,
            }
        )
        self.metadata.publish_source_audit(
            acquisition_key=acquisition_key,
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(
                sorted(hashlib.sha256(source.content).hexdigest() for source in sources)
            ),
            outcome=outcome,
            diagnostics=diagnostics,
        )

    def _store_source(self, source: CapturedSource) -> IdentitySourceEvidenceV1:
        media_type = source.media_type.split(";", maxsplit=1)[0].strip().lower()
        if source.http_status != 200 or media_type != "application/json":
            raise IdentityResolutionError(
                "ISSUER_IDENTITY_SOURCE_INVALID",
                "SEC issuer source response has an unsupported representation",
                status_code=502,
            )
        expected_hash = hashlib.sha256(source.content).hexdigest()
        stored_hash = self.content_store.put(
            source.content, media_type="application/json"
        )
        if stored_hash != expected_hash:
            raise SnapshotError(
                "SOURCE_HASH_MISMATCH",
                "SEC issuer source bytes do not match the content address",
            )
        artifact_id = identity_source_artifact_id(source.source_id, stored_hash)
        self.artifacts.put_bytes_with_receipt(
            artifact_id,
            source.content,
            media_type="application/json",
            retention="evidence",
        )
        return IdentitySourceEvidenceV1.model_validate(
            {
                "artifact_id": artifact_id,
                "source_id": source.source_id,
                "source_uri": source.uri,
                "content_hash": stored_hash,
                "captured_at": source.captured_at or source.available_at,
                "available_at": source.available_at,
                "media_type": "application/json",
                "byte_count": len(source.content),
            }
        )

    def execute(
        self,
        request: IdentityResolutionRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> IdentityResolutionV1:
        captured: list[CapturedSource] = []
        if organization_id not in self.authorized_organizations:
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome="IDENTITY_RESOLUTION_NOT_AUTHORIZED",
            )
            raise ServiceError(
                "IDENTITY_RESOLUTION_NOT_AUTHORIZED",
                "organization is not authorized for SEC identity resolution",
                status_code=403,
                retryable=False,
            )

        try:
            ticker_source = self.adapter.capture_company_tickers(
                deadline_at=deadline_at
            )
            captured.append(ticker_source)
            ticker_evidence = self._store_source(ticker_source)
            ticker_directory = json.loads(ticker_source.content)
            cik = resolve_issuer_cik(request, ticker_directory=ticker_directory)

            submissions_source = self.adapter.capture_submissions(
                cik, deadline_at=deadline_at
            )
            captured.append(submissions_source)
            submissions_evidence = self._store_source(submissions_source)
            submissions = json.loads(submissions_source.content)

            facts_source = self.adapter.capture_company_facts(
                cik, deadline_at=deadline_at
            )
            captured.append(facts_source)
            facts_evidence = self._store_source(facts_source)
            companyfacts = json.loads(facts_source.content)

            identity = resolve_sec_issuer_identity(
                request,
                ticker_directory=ticker_directory,
                submissions=submissions,
                companyfacts=companyfacts,
            )
            source_evidence = (
                ticker_evidence,
                submissions_evidence,
                facts_evidence,
            )
            digest_payload = {
                "ticker": request.ticker,
                "identity": identity.model_dump(mode="json"),
                "mapping_version": IDENTITY_MAPPING_VERSION,
                "source_evidence": [
                    source.model_dump(mode="json") for source in source_evidence
                ],
            }
            result = IdentityResolutionV1(
                ticker=request.ticker,
                identity=identity,
                mapping_version=IDENTITY_MAPPING_VERSION,
                source_evidence=source_evidence,
                resolution_digest=sha256_digest(digest_payload),
            )
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome="identity-resolved",
            )
            return result
        except IdentityResolutionError as error:
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome=error.code,
            )
            raise ServiceError(
                error.code,
                str(error),
                status_code=error.status_code,
                retryable=False,
            ) from error
        except SecSourceError as error:
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome=error.code,
                diagnostics=error.audit_diagnostics,
            )
            if error.code == "REQUEST_DEADLINE_EXCEEDED":
                raise ServiceError(
                    error.code,
                    "SEC identity resolution exceeded its request deadline",
                    status_code=408,
                    retryable=True,
                ) from error
            if error.code == "SOURCE_RATE_LIMITED":
                raise ServiceError(
                    "ISSUER_IDENTITY_SOURCE_RATE_LIMITED",
                    "SEC identity source is temporarily rate limited",
                    status_code=429,
                    retryable=True,
                    retry_after_ms=1000,
                ) from error
            raise ServiceError(
                "ISSUER_IDENTITY_SOURCE_UNAVAILABLE",
                "SEC issuer evidence is temporarily unavailable",
                status_code=503,
                retryable=error.retryable,
            ) from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome="ISSUER_IDENTITY_SOURCE_INVALID",
            )
            raise ServiceError(
                "ISSUER_IDENTITY_SOURCE_INVALID",
                "SEC issuer evidence is not valid JSON",
                status_code=502,
                retryable=False,
            ) from error
        except SnapshotError as error:
            self._audit(
                request=request,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                sources=captured,
                outcome=error.code,
            )
            raise ServiceError(
                "ISSUER_IDENTITY_EVIDENCE_UNAVAILABLE",
                "SEC issuer evidence could not be stored immutably",
                status_code=503,
                retryable=True,
            ) from error


class SecAcquisitionUseCase:
    """Capture, parse, and atomically publish one canonical SEC acquisition."""

    _DTS_LINKBASE_SUFFIXES = ("_cal.xml", "_def.xml", "_lab.xml", "_pre.xml")
    _MAX_DTS_FILES = 5
    _MAX_DTS_FILE_BYTES = 12_000_000
    _MAX_DTS_TOTAL_BYTES = 48_000_000
    _MAX_ARCHIVE_BYTES = 24_000_000

    def __init__(
        self,
        *,
        adapter: SecSourceCapturePort,
        ingestion: SecIngestionService,
        metadata: PostgresMetadataStore,
        content_store: ContentAddressedStore,
        settings: SecAcquisitionSettings,
        authorized_organizations: frozenset[str],
        capture_store: FiscalDiscoveryStore | None = None,
        automatic_mapping_authority: AutomaticSourceMappingAuthority | None = None,
    ) -> None:
        self._original_reads: ContextVar[OriginalPreparationReads | None] = ContextVar(
            "original_preparation_reads", default=None
        )
        self.adapter = adapter
        self.ingestion = ingestion
        self.metadata = metadata
        self.content_store = content_store
        self.settings = settings
        self.authorized_organizations = authorized_organizations
        self.capture_store = capture_store
        self.automatic_mapping_authority = automatic_mapping_authority

    def prepare_quarterly_mapping(
        self,
        request: QuarterlyCurrentDebtMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyCurrentDebtMappingDecisionV1:
        """Resolve persisted parser evidence and emit one typed debt decision."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly mapping preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        packages = tuple(
            package
            for package in (request.prior, request.current)
            if package is not None
        )
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for package in packages
                    for ref in package.source_receipt_refs
                }
                | {
                    ref.artifact_id
                    for package in packages
                    for ref in package.parser_action_refs
                }
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_current_debt(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-mapping-approved"
                if decision.status == "approved"
                else "quarterly-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_cash_mapping(
        self,
        request: QuarterlyCashMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyCashMappingDecisionV1:
        """Emit a source-bound Q3 cash owner decision without release authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly cash preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly cash mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_cash(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-cash-mapping-approved"
                if decision.status == "approved"
                else "quarterly-cash-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_capital_fact_set(
        self,
        request: QuarterlyCapitalFactSetPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyCapitalFactSetV1:
        """Rebuild partial Q3 capital candidates from retained owner decisions."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly capital preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly capital fact-set preparation requires retained artifacts",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        decision_ids = {ref.artifact_id for ref in request.mapping_decision_refs}
        if request.asset_perimeter_decision_ref is not None:
            decision_ids.add(request.asset_perimeter_decision_ref.artifact_id)
        artifact_ids = tuple(
            sorted(
                decision_ids
                | {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            result = prepare_quarterly_capital_fact_set(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            f"quarterly-capital-fact-set-v1:{sha256_digest(result)}",
            result,
            dependency_hashes=result.evidence_refs,
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=result.evidence_refs,
            outcome="quarterly-capital-fact-set-partial",
        )
        return result

    def prepare_quarterly_common_share_mapping(
        self,
        request: QuarterlyCommonSharesMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyCommonSharesMappingDecisionV1:
        """Emit a source-bound Q3 share-count decision without release authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly common-share preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly common-share mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_common_shares(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-common-share-mapping-approved"
                if decision.status == "approved"
                else "quarterly-common-share-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_preferred_stock_mapping(
        self,
        request: QuarterlyPreferredStockMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyPreferredStockMappingDecisionV1:
        """Emit a source-bound Q3 preferred-share observation without USD claim authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for preferred-share preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "preferred-share mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_preferred_stock(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-preferred-stock-mapping-approved"
                if decision.status == "approved"
                else "quarterly-preferred-stock-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_noncontrolling_interest_mapping(
        self,
        request: QuarterlyNoncontrollingInterestMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyNoncontrollingInterestMappingDecisionV1:
        """Emit a source-bound Q3 NCI absence decision without release authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly NCI mapping",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly NCI mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_noncontrolling_interest(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-noncontrolling-interest-mapping-approved"
                if decision.status == "approved"
                else "quarterly-noncontrolling-interest-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_operating_lease_mapping(
        self,
        request: QuarterlyOperatingLeaseMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyOperatingLeaseMappingDecisionV1:
        """Emit source-bound Q3 lease role decisions without release authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for quarterly lease preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "quarterly lease mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_operating_leases(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-operating-lease-mapping-approved"
                if decision.status == "approved"
                else "quarterly-operating-lease-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_held_for_sale_asset_mapping(
        self,
        request: QuarterlyHeldForSaleAssetMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyHeldForSaleAssetMappingDecisionV1:
        """Emit one held-for-sale source observation without perimeter authority."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for held-for-sale preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "held-for-sale mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_held_for_sale_assets(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-held-for-sale-mapping-approved"
                if decision.status == "approved"
                else "quarterly-held-for-sale-mapping-abstain"
            ),
        )
        return decision

    def prepare_quarterly_asset_perimeter_mapping(
        self,
        request: QuarterlyAssetPerimeterMappingPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> QuarterlyAssetPerimeterDecisionV1:
        """Emit one source-bound, range-preserving Q3 asset perimeter decision."""
        if organization_id not in self.authorized_organizations:
            raise ServiceError(
                "QUARTERLY_MAPPING_NOT_AUTHORIZED",
                "organization is not authorized for asset-perimeter preparation",
                status_code=403,
                retryable=False,
            )
        if self.capture_store is None:
            raise ServiceError(
                "QUARTERLY_MAPPING_PERSISTENCE_UNAVAILABLE",
                "asset-perimeter mapping requires the retained artifact store",
                status_code=503,
                retryable=False,
            )
        guard_execution_deadline(deadline_at)
        artifact_ids = tuple(
            sorted(
                {
                    ref.receipt_ref.artifact_id
                    for ref in request.current.source_receipt_refs
                }
                | {ref.artifact_id for ref in request.current.parser_action_refs}
            )
        )
        with retained_artifact_operation(
            self.capture_store, artifact_ids
        ) as evidence_artifacts:
            decision = prepare_quarterly_asset_perimeter(
                request,
                artifacts=evidence_artifacts,
            )
        guard_execution_deadline(deadline_at)
        self.capture_store.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=tuple(sorted(set(decision.evidence_refs))),
        )
        self.metadata.publish_source_audit(
            acquisition_key=sha256_digest(request),
            caller_principal=caller_principal,
            organization_id=organization_id,
            correlation_id=correlation_id,
            source_hashes=tuple(sorted(set(decision.evidence_refs))),
            outcome=(
                "quarterly-asset-perimeter-approved"
                if decision.status == "approved"
                else "quarterly-asset-perimeter-abstain"
            ),
        )
        return decision

    @staticmethod
    def _canonical_key_payload(request: SecSourceRequestV1) -> dict[str, object]:
        return SecAcquisitionUseCase._canonical_request_payload(request)

    @staticmethod
    def _canonical_request_payload(
        request: SecSourceRequestV1,
    ) -> dict[str, object]:
        payload = request.model_dump(mode="json")
        payload["required_fields"] = sorted(request.required_fields)
        if isinstance(request, SecIngestionRequestV1):
            payload["mappings"] = [
                item.model_dump(mode="json")
                for item in sorted(
                    request.mappings, key=lambda mapping: mapping.normalized_field
                )
            ]
        filing = dict(payload["filing"])
        filing["forms"] = sorted(request.filing.forms)
        payload["filing"] = filing
        return payload

    def _validation_profile(
        self, request: SecSourceRequestV1
    ) -> ArelleValidationProfileV1:
        return self._profile_for_id(request.validation_profile_id)

    def _profile_for_id(self, profile_id: str) -> ArelleValidationProfileV1:
        historical = historical_profile(profile_id)
        v18 = profile_id == DQC_V18_PROFILE_ID
        catalog = (
            self.settings.dqc_v18_ruleset_catalog
            if v18
            else self.settings.dqc_ruleset_catalog
        )
        if v18 and catalog is None:
            raise ServiceError(
                "VALIDATION_RESOURCES_UNAVAILABLE",
                "full DQC V18 catalog is not configured",
                status_code=503,
                retryable=False,
            )
        if historical and self.settings.historical_dqc_dir is None:
            raise ServiceError(
                "VALIDATION_RESOURCES_UNAVAILABLE",
                "historical DQC source is not configured",
                status_code=503,
                retryable=False,
            )
        default_binding = catalog.bindings[0] if v18 and catalog is not None else None
        dqc_version = (
            historical.dqc_version if historical else "v18" if v18 else "v31.0.3"
        )
        return ArelleValidationProfileV1(
            profile_id=profile_id,
            validation_mode="sec-efm-dqc",
            edgar_plugin_dir=self.settings.edgar_plugin_dir,
            xule_plugin_dir=self.settings.xule_plugin_dir,
            dqc_ruleset_path=default_binding.path
            if default_binding is not None
            else self.settings.dqc_ruleset_path,
            edgar_plugin_sha256=self.settings.edgar_plugin_sha256,
            xule_plugin_sha256=self.settings.xule_plugin_sha256,
            dqc_ruleset_sha256=default_binding.sha256
            if default_binding is not None
            else self.settings.dqc_ruleset_sha256,
            dqc_ruleset_catalog=catalog if not historical else None,
            dqc_version=dqc_version,
            dqc_applicability_digest=None
            if historical
            else dqc_applicability_policy_digest(dqc_version),
            historical_dqc_dir=self.settings.historical_dqc_dir if historical else None,
            historical_dqc_sha256=self.settings.historical_dqc_sha256
            if historical
            else None,
        )

    def _runtime_key_payload(
        self,
        request: SecSourceRequestV1,
        validation_profile: ArelleValidationProfileV1,
    ) -> dict[str, object]:
        payload = self._canonical_request_payload(request)
        payload["runtime_releases"] = {
            "taxonomy_cache_sha256": self.settings.taxonomy_cache_sha256,
            "validation_profile_digest": validation_profile.digest(),
            "supported_filing_years": self.settings.supported_filing_years,
            "supported_filing_forms": self.settings.supported_filing_forms,
        }
        if isinstance(
            request,
            (AutomaticSecIngestionRequestV1, AutomaticStatementSecIngestionRequestV1),
        ):
            payload["automatic_mapping_authority"] = (
                self._automatic_authority().runtime_pin(request)
            )
        return payload

    def _automatic_authority(self) -> AutomaticSourceMappingAuthority:
        if self.automatic_mapping_authority is None:
            raise ServiceError(
                "MAPPING_AUTOMATIC_AUTHORITY_UNAVAILABLE",
                "automatic source mapping authority is not configured",
                status_code=503,
                retryable=False,
            )
        if (
            self.automatic_mapping_authority.taxonomy_cache_sha256
            != self.settings.taxonomy_cache_sha256
        ):
            raise ServiceError(
                "MAPPING_AUTOMATIC_RUNTIME_MISMATCH",
                "mapping authority and acquisition taxonomy pins differ",
                status_code=422,
                retryable=False,
            )
        return self.automatic_mapping_authority

    def original_validation_runtime(
        self,
        *,
        declared_source_revision: str,
        validation_profile_id: Literal[
            "sec-efm-us-dqc-v31.0.3",
            "sec-efm-us-dqc-v18-xule30055-build-v1",
            "sec-efm-us-dqc-v1.0.0-historical",
        ] = "sec-efm-us-dqc-v31.0.3",
    ) -> OriginalValidationRuntimeV1:
        profile = self._profile_for_id(validation_profile_id)
        if version("arelle-release") != "2.47.4":
            raise ServiceError(
                "ORIGINAL_VALIDATION_RUNTIME_MISMATCH",
                "original validation requires the pinned Arelle runtime",
                status_code=503,
                retryable=False,
            )
        return OriginalValidationRuntimeV1(
            declared_source_revision=declared_source_revision,
            taxonomy_manifest_id=self.settings.taxonomy_manifest_id,
            taxonomy_version=self.settings.taxonomy_version,
            taxonomy_cache_sha256=self.settings.taxonomy_cache_sha256,
            validation_profile_digest=profile.digest(),
            validation_profile_id=validation_profile_id,
            supported_filing_years=self.settings.supported_filing_years,
            supported_filing_forms=self.settings.supported_filing_forms,
            source_max_response_bytes=self.adapter.policy.max_response_bytes,
            source_max_submission_bytes=self.adapter.policy.max_submission_bytes,
            python_version=platform.python_version(),
            pydantic_version=version("pydantic"),
        )

    def statement_original_runtime(
        self,
        *,
        cik: str,
        filing: AnnualFilingV1,
        cutoff_at: datetime,
        source_revision: str,
        deadline_at: datetime,
    ) -> StatementRuntimeSelectionV1:
        """Choose configured validation from retained package bytes, not a filing registry."""
        if self.capture_store is None:
            raise SnapshotError(
                "SEC_CAPTURE_STORE_UNAVAILABLE",
                "statement runtime selection requires persistent source receipts",
            )
        adapter = RetainedSecSourceAdapter(
            self.adapter,
            scope=SecCaptureScopeV1(
                cik=cik,
                accession_number=filing.accession_number,
                valuation_timestamp=cutoff_at,
                source_profile="sec-pit-v1",
            ),
            receipts=self.capture_store,
            content=self.content_store,
            capture_lock=self._capture_lock,
        )
        namespace = None
        runtime = None
        codes: tuple[str, ...] = ()
        retryable = False
        try:
            self._require_before_deadline(deadline_at)
            if (
                filing.accepted_at > cutoff_at
                or filing.filing_date > cutoff_at.date()
                or filing.filing_date.year not in self.settings.supported_filing_years
                or filing.form not in self.settings.supported_filing_forms
                or not filing.is_xbrl
            ):
                raise SnapshotError(
                    "ORIGINAL_FILING_NOT_ELIGIBLE",
                    "selected original is unavailable or unsupported",
                )
            selected = _SelectedFiling(
                accession_number=filing.accession_number,
                form=filing.form,
                filing_date=filing.filing_date,
                accepted_at=filing.accepted_at,
                primary_document=filing.primary_document,
                is_inline_xbrl=filing.is_inline_xbrl,
            )
            package = self._capture_original_package(
                adapter=adapter,
                cik=cik,
                filing=selected,
                deadline_at=deadline_at,
            )
            archive = adapter.capture_filing_archive(
                cik=cik,
                accession_number=filing.accession_number,
                filed_at=filing.accepted_at,
                filename=package.archive_filename,
                deadline_at=deadline_at,
            )
            members = read_sec_xbrl_archive(
                archive.content,
                primary_document=package.xbrl_entrypoint,
                dts_filenames=package.dts_filenames,
                inline_documents=package.inline_documents,
            )
            namespace = package_us_gaap_namespace(
                members,
                schema_filename=package.dts_filenames[0],
                documents=package.inline_documents or (package.xbrl_entrypoint,),
            )
            profiles = tuple(
                profile
                for profile, catalog in (
                    (DQC_V18_PROFILE_ID, self.settings.dqc_v18_ruleset_catalog),
                    ("sec-efm-us-dqc-v31.0.3", self.settings.dqc_ruleset_catalog),
                )
                if catalog is not None
                and namespace
                in {binding.taxonomy_namespace for binding in catalog.bindings}
            )
            if len(profiles) != 1:
                raise SnapshotError(
                    "STATEMENT_VALIDATION_NAMESPACE_UNAVAILABLE",
                    "the exact original US-GAAP namespace requires one configured validation catalog",
                )
            runtime = self.original_validation_runtime(
                declared_source_revision=source_revision,
                validation_profile_id="sec-efm-us-dqc-v18-xule30055-build-v1"
                if profiles[0] == DQC_V18_PROFILE_ID
                else "sec-efm-us-dqc-v31.0.3",
            )
        except (SnapshotError, ServiceError) as error:
            codes, retryable = (error.code,), error.retryable
        result = StatementRuntimeSelectionV1(
            cik=cik,
            filing=filing,
            cutoff_at=cutoff_at,
            source_revision=source_revision,
            us_gaap_namespace=namespace,
            runtime=runtime,
            responses=adapter.observed_responses,
            issue_codes=codes,
            retryable=retryable,
        )
        self.capture_store.put_with_receipt(
            result.artifact_id,
            result,
            tuple(sorted({response.content_hash for response in result.responses})),
        )
        return result

    def validate_original_filing(
        self,
        request: OriginalValidationRequestV1,
        *,
        deadline_at: datetime,
        build_checks: ParserBuildChecks | None = None,
    ) -> OriginalValidationEvidenceV1:
        """Validate a frozen catalog original without assuming security identity."""
        if self.capture_store is None:
            raise ServiceError(
                "SEC_CAPTURE_STORE_UNAVAILABLE",
                "original preparation requires persistent capture receipts",
                status_code=503,
                retryable=False,
            )
        runtime = request.runtime
        if runtime != self.original_validation_runtime(
            declared_source_revision=runtime.declared_source_revision,
            validation_profile_id=runtime.validation_profile_id,
        ):
            raise ServiceError(
                "ORIGINAL_VALIDATION_RUNTIME_MISMATCH",
                "original preparation pins differ from the configured runtime",
                status_code=422,
                retryable=False,
            )
        adapter = RetainedSecSourceAdapter(
            self.adapter,
            scope=request.scope,
            receipts=self.capture_store,
            content=self.content_store,
            capture_lock=self._capture_lock,
        )
        try:
            self._require_before_deadline(deadline_at)
            annual = request.filing
            filing = self._catalog_filing(request)
            package = self._capture_original_package(
                adapter=adapter, cik=request.cik, filing=filing, deadline_at=deadline_at
            )
            captured_at = package.index_source.captured_at
            if captured_at is None:
                raise SnapshotError(
                    "SEC_CAPTURE_IDENTITY_MISMATCH", "missing capture timestamp"
                )
            validated = self.ingestion.validate_filing(
                build_checks=build_checks,
                parser_delivery_revision=runtime.declared_source_revision,
                source_adapter=adapter,
                cik=request.cik,
                accession_number=filing.accession_number,
                primary_document=package.xbrl_entrypoint,
                filing_archive_filename=package.archive_filename,
                filed_at=filing.accepted_at,
                filing_date=filing.filing_date,
                accepted_at=filing.accepted_at,
                captured_at=captured_at,
                taxonomy_manifest_id=runtime.taxonomy_manifest_id,
                taxonomy_version=runtime.taxonomy_version,
                taxonomy_cache_dir=self.settings.taxonomy_cache_dir,
                reference_sources=(package.index_source,),
                submission_source=package.submission_source,
                dts_filenames=package.dts_filenames,
                inline_documents=package.inline_documents,
                profile=self._profile_for_id(runtime.validation_profile_id),
                form=filing.form,
                deadline_at=deadline_at,
            )
            if (
                validated.parser_report.taxonomy_cache_hash
                != runtime.taxonomy_cache_sha256
            ):
                raise SnapshotError(
                    "TAXONOMY_PACKAGE_INVALID", "parser taxonomy release differs"
                )
            execution_build = None
            if build_checks is not None:
                try:
                    execution_build = build_checks.current()
                except (IncompleteParserClosure, OSError):
                    execution_build = None
            original = evaluate_original_issuer(
                validated.parser_report,
                source=OriginalOperatingSourceV1(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    form=filing.form,
                    uri=validated.source.uri,
                    content_hash=validated.integrity_evidence.raw_content_hash,
                    parser_input_hash=validated.integrity_evidence.parser_input_hash,
                    available_at=filing.accepted_at,
                    captured_at=captured_at,
                    http_status=validated.source.http_status,
                ),
                decision_at=request.valuation_timestamp,
            )
            codes = set(original.issue_codes)
            if (
                original.status == "matched"
                and original.report_period_end != annual.report_period_end
            ):
                codes.add("ORIGINAL_CATALOG_PERIOD_MISMATCH")
            return OriginalValidationEvidenceV1(
                request=request,
                execution_build=execution_build,
                responses=adapter.observed_responses,
                captured_sources=validated.captured_sources,
                original=original,
                integrity=validated.integrity_evidence,
                primary_media_type=validated.source.media_type,
                issue_codes=tuple(sorted(codes)),
            )
        except (
            SecSourceError,
            SnapshotError,
            ArelleParserError,
            ServiceError,
        ) as error:
            failure = None
            if isinstance(error, SnapshotError) and error.evidence_ref is not None:
                record = self.capture_store.get(error.evidence_ref)
                failure = ArtifactRefV1(
                    artifact_id=record.artifact_id,
                    content_hash=record.content_hash,
                    media_type=record.media_type,
                    role="sec-original-validation-failure-v1",
                )
            if (
                isinstance(error, ArelleParserError)
                and error.validation_failure is not None
            ):
                record = self.ingestion.audit_store.put(
                    "original-parser-failure:"
                    + sha256_digest(error.validation_failure),
                    error.validation_failure,
                    retention="evidence",
                )
                failure = ArtifactRefV1(
                    artifact_id=record.artifact_id,
                    content_hash=record.content_hash,
                    media_type=record.media_type,
                    role="sec-original-validation-failure-v1",
                )
            retryable = (
                error.code
                in {"PARSER_CONCURRENCY_EXHAUSTED", "PARSER_RESOURCE_EXHAUSTED"}
                if isinstance(error, ArelleParserError)
                else error.retryable
            )
            execution_build = None
            if build_checks is not None:
                try:
                    execution_build = build_checks.current()
                except (IncompleteParserClosure, OSError):
                    execution_build = None
            return OriginalValidationEvidenceV1(
                request=request,
                execution_build=execution_build,
                responses=adapter.observed_responses,
                failure_evidence=failure,
                issue_codes=(error.code,),
                retryable=retryable,
            )

    @staticmethod
    def _catalog_filing(request: OriginalValidationRequestV1) -> _SelectedFiling:
        annual, runtime = request.filing, request.runtime
        if (
            annual.accepted_at > request.valuation_timestamp
            or annual.filing_date > request.valuation_timestamp.date()
            or annual.filing_date.year not in runtime.supported_filing_years
            or annual.form not in runtime.supported_filing_forms
            or not annual.is_xbrl
        ):
            raise SnapshotError(
                "ORIGINAL_FILING_NOT_ELIGIBLE",
                "catalog original is unavailable at the cutoff or unsupported",
            )
        return _SelectedFiling(
            accession_number=annual.accession_number,
            form=annual.form,
            filing_date=annual.filing_date,
            accepted_at=annual.accepted_at,
            primary_document=annual.primary_document,
            is_inline_xbrl=annual.is_inline_xbrl,
        )

    def original_preparation(self) -> OriginalPreparation:
        if self.capture_store is None:
            raise SnapshotError("SEC_CAPTURE_STORE_UNAVAILABLE", "evidence unavailable")
        return OriginalPreparation(
            discovery=AnnualDiscovery(
                provider=self.adapter,
                artifacts=self.capture_store,
                content=self.content_store,
                capture_lock=self._capture_lock,
            ),
            validator=self,
            artifacts=self.capture_store,
            content=self.content_store,
            capture_lock=self._capture_lock,
        )

    def fiscal_discovery(self) -> FiscalDiscovery:
        if self.capture_store is None:
            raise SnapshotError("SEC_CAPTURE_STORE_UNAVAILABLE", "evidence unavailable")
        return FiscalDiscovery(
            provider=self.adapter,
            artifacts=self.capture_store,
            content=self.content_store,
            capture_lock=self._capture_lock,
            operation=self._fiscal_metadata_operation,
        )

    def fiscal_source_closure(
        self, *, declared_source_revision: str
    ) -> FiscalSourceClosure:
        store = self.capture_store
        if store is None:
            raise SnapshotError("SEC_CAPTURE_STORE_UNAVAILABLE", "evidence unavailable")
        if self.settings.taxonomy_cache_sha256 != FISCAL_TAXONOMY_CACHE_SHA256:
            raise SnapshotError(
                "FISCAL_RUNTIME_PIN_MISMATCH",
                "fiscal validation requires its pinned taxonomy cache",
            )
        pin = FiscalValidationPinV1(
            declared_source_revision=declared_source_revision,
            taxonomy_manifest_id=self.settings.taxonomy_manifest_id,
        )
        return FiscalSourceClosure(
            discovery=self.fiscal_discovery(),
            artifacts=store,
            pin=pin,
            source=SecFiscalSourceValidation(self, pin=pin, store=store),
            capture_lock=lambda key, _: self._capture_lock(
                sha256_digest(("fiscal-validation", key))
            ),
            operation=self._fiscal_metadata_operation,
        )

    def fiscal_focus_witness(
        self, *, declared_source_revision: str, read_only: bool = False
    ) -> FiscalDiagnosticFocusWitnessOwner:
        store = self.capture_store
        if store is None:
            raise SnapshotError("SEC_CAPTURE_STORE_UNAVAILABLE", "evidence unavailable")
        return FiscalDiagnosticFocusWitnessOwner(
            closure=self.fiscal_source_closure(
                declared_source_revision=declared_source_revision
            ),
            artifacts=store,
            content=self.content_store,
            taxonomy_cache_dir=self.settings.taxonomy_cache_dir,
            authority=configured_focus_authority,
            private_key=None if read_only else configured_focus_private_key,
            worker=run_fiscal_diagnostic_focus,
            profile_resolver=partial(resolve_fiscal_validation_profile, self),
            resource_policy=ParserResourcePolicy.from_env().validate(),
            capture_lock=lambda key, _: self._capture_lock(
                sha256_digest(("fiscal-focus-witness", key))
            ),
        )

    @staticmethod
    @contextmanager
    def _fiscal_metadata_operation(deadline_at: datetime) -> Iterator[None]:
        with metadata_operation_budget(
            partial(fiscal_validation_budget, deadline_at), sec_deadline_exceeded
        ):
            yield

    def _capture_fiscal_package(
        self,
        *,
        adapter: SecSourceCapturePort,
        filing: FiscalFilingV1,
        deadline_at: datetime,
    ) -> _OriginalPackage:
        return self._capture_original_package(
            adapter=adapter,
            cik=filing.cik,
            filing=_SelectedFiling(
                accession_number=filing.accession_number,
                form=filing.form,
                filing_date=filing.filing_date,
                accepted_at=filing.accepted_at,
                primary_document=filing.primary_document,
                is_inline_xbrl=filing.is_inline_xbrl,
            ),
            deadline_at=deadline_at,
        )

    @contextmanager
    def evidence_operation(self) -> Iterator[None]:
        """Start a fresh validation scope; callers never inherit another verifier."""
        if self.capture_store is None:
            yield
            return
        scope = OriginalPreparationReads(self.original_preparation())
        token = self._original_reads.set(scope)
        try:
            yield
            scope.finish()
        finally:
            scope.clear()
            self._original_reads.reset(token)

    def verify_original_boundary(self) -> None:
        scope = self._original_reads.get()
        if scope is not None:
            scope.verify()

    def _prepared_filing(
        self, request: SecIngestionRequestV1 | AutomaticSourceRequestV1
    ) -> _PreparedFiling | None:
        if not isinstance(
            request,
            (AutomaticSecIngestionRequestV1, AutomaticStatementSecIngestionRequestV1),
        ):
            return None
        reference = request.original_preparation
        if reference is None:
            return None
        if self.capture_store is None:
            raise SnapshotError(
                "SEC_CAPTURE_STORE_UNAVAILABLE",
                "original evidence store is unavailable",
            )
        scope = self._original_reads.get()
        originals = scope.owner if scope is not None else self.original_preparation()
        if originals.reference(reference.artifact_id, reference.role) != reference:
            raise SnapshotError("ORIGINAL_PREPARATION_INVALID", "reference differs")
        cutoff = request.public_source_cutoff
        selection_at = original_selection_at(request)
        if cutoff is not None:
            for capture in cutoff.captures:
                if (
                    read_public_source_acquisition(
                        capture.artifact_id,
                        artifacts=self.capture_store,
                        content=self.content_store,
                    )
                    != capture
                ):
                    raise SnapshotError(
                        "CURRENT_CAPTURE_MISMATCH", "current capture differs"
                    )
        if scope is None:
            raise RuntimeError("prepared acquisition requires an evidence operation")
        prepared, item, validation = scope.filing(
            reference.artifact_id, request.filing.accession_number or ""
        )
        runtime = self.original_validation_runtime(
            declared_source_revision=request.source_revision,
            validation_profile_id=request.validation_profile_id,
        )
        if (
            isinstance(prepared.request, StatementOriginalPreparationRequestV1)
            and not isinstance(prepared.request, ValuationOriginalPreparationRequestV1)
            and not isinstance(request, AutomaticStatementSecIngestionRequestV1)
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_PURPOSE_MISMATCH",
                "statement original preparation cannot authorize valuation ingestion",
            )
        if (
            (
                prepared.issue_codes
                and not isinstance(request, AutomaticStatementSecIngestionRequestV1)
            )
            or item.issue_codes
            or (
                prepared.retryable
                and not isinstance(request, AutomaticStatementSecIngestionRequestV1)
            )
            or validation.retryable
            or prepared.request.runtime_for(request.filing.accession_number or "")
            != runtime
            or request.parser_version != runtime.arelle_version
            or request.taxonomy_manifest_id != runtime.taxonomy_manifest_id
            or request.taxonomy_version != runtime.taxonomy_version
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "prepared runtime or outcome differs"
            )
        original = validation.request
        policy = prepared.request.history_identity_policy
        if (
            original.cik != request.cik
            or original.valuation_timestamp != selection_at
            or original.source_selection_policy != request.source_selection_policy
            or item.identity is None
            or original_history_identity_key(item.identity, policy)
            != original_history_identity_key(request.identity, policy)
            or original.filing.filing_date
            < selection_at.date() - timedelta(days=request.filing.lookback_days)
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "pinned original scope differs"
            )
        if (
            validation.original is None
            or validation.integrity is None
            or validation.primary_media_type is None
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "prepared validation is incomplete"
            )
        validated = ValidatedOriginalV1(
            identity=request.identity,
            original=validation.original,
            integrity=validation.integrity,
            captured_sources=validation.captured_sources,
            primary_media_type=validation.primary_media_type,
        )
        return _PreparedFiling(
            filing=self._catalog_filing(original),
            validated=validated,
            sources=self._restore_original_sources(
                validated, runtime, filing_date=original.filing.filing_date
            ),
        )

    def _restore_original_sources(
        self,
        validated: ValidatedOriginalV1,
        runtime: OriginalValidationRuntimeV1,
        *,
        filing_date: date,
    ) -> tuple[CapturedSource, ...]:
        sources = []
        by_uri = {item.uri: item for item in validated.captured_sources}
        verified_content: dict[tuple[str, str], bytes] = {}

        def read_verified(content_hash: str, media_type: str) -> bytes:
            identity = (content_hash, media_type)
            if identity not in verified_content:
                payload = self.content_store.get(content_hash, media_type=media_type)
                if hashlib.sha256(payload).hexdigest() != content_hash:
                    raise SnapshotError(
                        "ORIGINAL_PREPARATION_INVALID",
                        "retained source bytes differ",
                    )
                verified_content[identity] = payload
            return verified_content[identity]

        for retained in validated.captured_sources:
            content = read_verified(retained.content_hash, retained.media_type)
            response = (
                by_uri[retained.uri.split("#member=", 1)[0]]
                if retained.source_id == "sec-taxonomy"
                else retained
            )
            response_content = (
                read_verified(response.content_hash, response.media_type)
                if response is not retained
                else content
            )
            if len(response_content) != retained.received_size:
                raise SnapshotError(
                    "ORIGINAL_PREPARATION_INVALID", "retained response size differs"
                )
            sources.append(
                CapturedSource(
                    source_id=retained.source_id,
                    uri=retained.uri,
                    role=retained.role,
                    content=content,
                    media_type=retained.media_type,
                    http_status=retained.http_status,
                    available_at=retained.available_at,
                    captured_at=retained.captured_at,
                    publication_at=retained.publication_at,
                    accession_number=retained.accession_number,
                    form=retained.form,
                    filing_date=(
                        filing_date
                        if retained.source_id == "sec-filing-submission"
                        else None
                    ),
                    filed_at=retained.filed_at,
                    filing_version=retained.accession_number,
                    taxonomy_manifest_id=(
                        runtime.taxonomy_manifest_id
                        if retained.source_id == "sec-taxonomy"
                        else None
                    ),
                    response_headers=retained.response_headers,
                    declared_size=retained.declared_size,
                    received_size=retained.received_size,
                )
            )
        return tuple(sources)

    def retained_acquisition(
        self, request: SecIngestionRequestV1 | AutomaticSourceRequestV1
    ) -> SecIngestionResponseV1 | None:
        """Read a completed exact-runtime acquisition without provider/parser I/O."""
        if self.capture_store is not None and self._original_reads.get() is None:
            with self.evidence_operation():
                return self._retained_acquisition(request)
        return self._retained_acquisition(request)

    def capture_companyfacts_role_evidence(
        self,
        *,
        snapshot: SourceSnapshotV1,
        data_release_manifest_digest: str,
        model_id: Literal["fcff_dcf", "transition_fcff_dcf"],
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> CompanyFactsRoleEvidenceV1:
        """Capture and retain CompanyFacts candidates for one pinned valuation release."""
        acquisition_key = sha256_digest(
            {
                "operation": "companyfacts-role-candidates-v1",
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_manifest_digest": snapshot.manifest_digest,
                "data_release_manifest_digest": data_release_manifest_digest,
                "model_id": model_id,
                "valuation_timestamp": snapshot.valuation_timestamp,
            }
        )
        captured: tuple[CapturedSource, ...] = ()
        if organization_id not in self.authorized_organizations:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome="COMPANYFACTS_ROLE_EVIDENCE_NOT_AUTHORIZED",
            )
            raise ServiceError(
                "COMPANYFACTS_ROLE_EVIDENCE_NOT_AUTHORIZED",
                "organization is not authorized for SEC CompanyFacts capture",
                status_code=403,
                retryable=False,
            )
        try:
            guard_execution_deadline(deadline_at)
            cik = snapshot.identity.issuer_id
            if not cik.isdigit() or len(cik) > 10:
                raise ServiceError(
                    "COMPANYFACTS_ISSUER_ID_INVALID",
                    "CompanyFacts capture requires the snapshot CIK identity",
                    status_code=422,
                    retryable=False,
                )
            source = self.adapter.capture_company_facts(
                cik,
                captured_at=datetime.now(UTC),
                deadline_at=deadline_at,
            )
            captured = (source,)
            expected_hash = hashlib.sha256(source.content).hexdigest()
            normalized_media_type = (
                source.media_type.split(";", maxsplit=1)[0].strip().lower()
            )
            stored_hash = self.content_store.put(
                source.content, media_type=normalized_media_type
            )
            if stored_hash != expected_hash:
                raise SnapshotError(
                    "SOURCE_HASH_MISMATCH",
                    "SEC CompanyFacts bytes differ from the content address",
                )
            result = parse_companyfacts_role_evidence(
                source.content,
                source_uri=source.uri,
                source_hash=stored_hash,
                http_status=source.http_status,
                media_type=source.media_type,
                captured_at=source.captured_at or source.available_at,
                response_available_at=source.available_at,
                terms_reference=SEC_TERMS,
                identity=snapshot.identity,
                snapshot=snapshot,
                data_release_manifest_digest=data_release_manifest_digest,
                model_id=model_id,
            )
            guard_execution_deadline(deadline_at)
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(stored_hash,),
                outcome=result.status,
            )
            return result
        except SecSourceError as error:
            result = refused_companyfacts_role_evidence(
                identity=snapshot.identity,
                snapshot=snapshot,
                data_release_manifest_digest=data_release_manifest_digest,
                model_id=model_id,
                issue_code=error.code,
            )
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    hashlib.sha256(item.content).hexdigest() for item in captured
                ),
                outcome=error.code,
                diagnostics=error.audit_diagnostics,
            )
            return result
        except SnapshotError as error:
            result = refused_companyfacts_role_evidence(
                identity=snapshot.identity,
                snapshot=snapshot,
                data_release_manifest_digest=data_release_manifest_digest,
                model_id=model_id,
                issue_code=error.code,
            )
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    hashlib.sha256(item.content).hexdigest() for item in captured
                ),
                outcome=error.code,
            )
            return result
        except Exception:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    hashlib.sha256(item.content).hexdigest() for item in captured
                ),
                outcome="COMPANYFACTS_ROLE_EVIDENCE_FAILED",
            )
            raise

    def _retained_acquisition(
        self, request: SecIngestionRequestV1 | AutomaticSourceRequestV1
    ) -> SecIngestionResponseV1 | None:
        payload = self._runtime_key_payload(request, self._validation_profile(request))
        prepared = self._prepared_filing(request)
        result = self.metadata.get_sec_ingestion(
            sha256_digest(payload), expected_acquisition_payload=payload
        )
        self._verify_retained_original(result, prepared, request)
        self.verify_original_boundary()
        return result

    def prepare_quarterly_parser(
        self,
        request: SecParserPreparationRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
    ) -> SecParserPreparationResponseV1:
        """Persist one accession-bound quarterly parser action without mappings."""
        acquisition_key = sha256_digest(
            {
                "operation": request.protocol,
                "request": request.model_dump(mode="json"),
                "taxonomy_cache_sha256": self.settings.taxonomy_cache_sha256,
            }
        )
        if organization_id not in self.authorized_organizations:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome="SEC_PARSER_PREPARATION_NOT_AUTHORIZED",
            )
            raise ServiceError(
                "SEC_PARSER_PREPARATION_NOT_AUTHORIZED",
                "organization is not authorized for SEC parser preparation",
                status_code=403,
                retryable=False,
            )
        if (
            request.taxonomy_manifest_id != self.settings.taxonomy_manifest_id
            or request.taxonomy_version != self.settings.taxonomy_version
        ):
            raise ServiceError(
                "TAXONOMY_PACKAGE_INVALID",
                "requested taxonomy release is not installed",
                status_code=422,
                retryable=False,
            )
        if self.ingestion.parser_actions is None:
            raise ServiceError(
                "PARSER_ACTION_PERSISTENCE_UNAVAILABLE",
                "quarterly parser preparation requires persistent parser actions",
                status_code=503,
                retryable=False,
            )
        validation_profile = self._profile_for_id(request.validation_profile_id)
        adapter = self.adapter
        if self.capture_store is not None:
            adapter = RetainedSecSourceAdapter(
                adapter,
                scope=SecCaptureScopeV1(
                    cik=request.cik,
                    accession_number=request.filing.accession_number or "",
                    valuation_timestamp=request.cutoff_at,
                    source_profile=request.source_selection_policy,
                ),
                receipts=self.capture_store,
                content=self.content_store,
                capture_lock=self._capture_lock,
            )
        captured: list[CapturedSource] = []
        try:
            guard_execution_deadline(deadline_at)
            submissions_source = adapter.capture_submissions(
                request.cik, deadline_at=deadline_at
            )
            captured.append(submissions_source)
            self.content_store.put(
                submissions_source.content,
                media_type=(
                    submissions_source.media_type.split(";", maxsplit=1)[0]
                    .strip()
                    .lower()
                ),
            )
            submissions = self._decode_submissions(submissions_source.content, request)
            filing = self._select_filing(
                submissions,
                request.filing,
                request.cutoff_at,
                supported_filing_years=self.settings.supported_filing_years,
                supported_filing_forms=self.settings.supported_filing_forms,
            )
            if filing.form == "10-Q":
                form: Literal["10-Q", "10-Q/A"] = "10-Q"
            elif filing.form == "10-Q/A":
                form = "10-Q/A"
            else:
                raise ServiceError(
                    "SEC_PARSER_PREPARATION_FILING_FORM_UNSUPPORTED",
                    "quarterly parser preparation requires a 10-Q or 10-Q/A",
                    status_code=422,
                    retryable=False,
                )
            package = self._capture_original_package(
                adapter=adapter,
                cik=request.cik,
                filing=filing,
                deadline_at=deadline_at,
            )
            captured.extend(
                (
                    package.index_source,
                    package.submission_source,
                )
            )
            captured_at = max(
                item.captured_at or item.available_at
                for item in (
                    submissions_source,
                    package.index_source,
                    package.submission_source,
                )
            )
            validated = self.ingestion.validate_filing(
                build_checks=ParserBuildChecks(),
                parser_delivery_revision=(
                    request.parser_action_delivery.delivery_revision
                ),
                parser_action_expected_build=(
                    request.parser_action_delivery.expected_build
                ),
                source_adapter=adapter,
                cik=request.cik,
                accession_number=filing.accession_number,
                primary_document=package.xbrl_entrypoint,
                filing_archive_filename=package.archive_filename,
                filed_at=filing.accepted_at,
                filing_date=filing.filing_date,
                captured_at=captured_at,
                accepted_at=filing.accepted_at,
                taxonomy_manifest_id=request.taxonomy_manifest_id,
                taxonomy_version=request.taxonomy_version,
                taxonomy_cache_dir=self.settings.taxonomy_cache_dir,
                reference_sources=(package.index_source,),
                submission_source=package.submission_source,
                dts_filenames=package.dts_filenames,
                inline_documents=package.inline_documents,
                profile=validation_profile,
                form=form,
                is_amendment=filing.is_amendment,
                deadline_at=deadline_at,
            )
            current_action_refs = tuple(
                ArtifactRefV1(
                    artifact_id=reference.artifact_id,
                    content_hash=reference.content_hash,
                    media_type=reference.media_type,
                    role=reference.role,
                )
                for reference in validated.parser_action_refs
            )
            require_current_parser_action_refs(
                current_action_refs,
                artifacts=self.ingestion.parser_actions.artifacts,
                build_checks=ParserBuildChecks(),
            )
            source_evidence = tuple(
                SecIngestionSourceV1(
                    source_id=source.source_id,
                    uri=source.uri,
                    role=source.role,
                    content_hash=source.content_hash,
                    accession_number=source.accession_number,
                    available_at=source.available_at,
                    captured_at=source.captured_at,
                    filed_at=source.filed_at,
                )
                for source in validated.captured_sources
            )
            result = SecParserPreparationResponseV1(
                cik=request.cik,
                accession_number=filing.accession_number,
                form=form,
                primary_document=package.xbrl_entrypoint,
                cutoff_at=request.cutoff_at,
                accepted_at=filing.accepted_at,
                captured_at=captured_at,
                source_evidence=source_evidence,
                integrity_evidence=validated.integrity_evidence,
                parser_version=request.parser_version,
                validation_profile_digest=(
                    validated.parser_report.validation_profile_digest
                ),
                parser_report_digest=sha256_digest(
                    validated.parser_report.model_dump(mode="json")
                ),
                parser_fact_digest=fact_semantic_digest(validated.parser_report),
                parser_finding_codes=tuple(
                    sorted(validated.parser_report.finding_codes)
                ),
                parser_action_refs=validated.parser_action_refs,
            )
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    sorted(source.content_hash for source in validated.captured_sources)
                ),
                outcome="parser-prepared",
            )
            guard_execution_deadline(deadline_at)
            return result
        except ServiceError as error:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    sorted(
                        hashlib.sha256(source.content).hexdigest()
                        for source in captured
                    )
                ),
                outcome=error.code,
            )
            raise
        except SecSourceError as error:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    sorted(
                        hashlib.sha256(source.content).hexdigest()
                        for source in captured
                    )
                ),
                outcome=error.code,
                diagnostics=error.audit_diagnostics,
            )
            raise ServiceError(
                error.code,
                error.message,
                status_code=429 if error.code == "SOURCE_RATE_LIMITED" else 503,
                retryable=error.retryable,
                retry_after_ms=1000 if error.code == "SOURCE_RATE_LIMITED" else None,
            ) from error
        except (SnapshotError, ArelleParserError) as error:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    sorted(
                        hashlib.sha256(source.content).hexdigest()
                        for source in captured
                    )
                ),
                outcome=error.code,
            )
            retryable = isinstance(error, ArelleParserError) and error.code in {
                "PARSER_CONCURRENCY_EXHAUSTED",
                "PARSER_RESOURCE_EXHAUSTED",
            }
            raise ServiceError(
                error.code,
                error.message if isinstance(error, SnapshotError) else str(error),
                status_code=503 if retryable else 422,
                retryable=retryable,
                retry_after_ms=1000 if retryable else None,
            ) from error

    def execute(
        self,
        request: SecIngestionRequestV1 | AutomaticSourceRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
        audit_reuse: bool = True,
    ) -> SecIngestionResponseV1:
        try:
            if organization_id not in self.authorized_organizations:
                return self._execute(
                    request,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    audit_reuse=audit_reuse,
                )
            operation = (
                self.evidence_operation()
                if self._original_reads.get() is None
                else nullcontext()
            )
            with operation:
                return self._execute(
                    request,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    audit_reuse=audit_reuse,
                )
        except SnapshotError as error:
            raise ServiceError(
                error.code, error.message, status_code=422, retryable=error.retryable
            ) from error

    def _execute(
        self,
        request: SecIngestionRequestV1 | AutomaticSourceRequestV1,
        *,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
        audit_reuse: bool,
    ) -> SecIngestionResponseV1:
        validation_profile = self._validation_profile(request)
        key_payload = self._runtime_key_payload(request, validation_profile)
        acquisition_key = sha256_digest(key_payload)
        if organization_id not in self.authorized_organizations:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome="INGESTION_NOT_AUTHORIZED",
            )
            raise ServiceError(
                "INGESTION_NOT_AUTHORIZED",
                "organization is not authorized for SEC data acquisition",
                status_code=403,
                retryable=False,
            )
        if (
            request.taxonomy_manifest_id != self.settings.taxonomy_manifest_id
            or request.taxonomy_version != self.settings.taxonomy_version
        ):
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome="TAXONOMY_PACKAGE_INVALID",
            )
            raise ServiceError(
                "TAXONOMY_PACKAGE_INVALID",
                "requested taxonomy release is not installed",
                status_code=422,
                retryable=False,
            )
        try:
            prepared_filing = self._prepared_filing(request)
        except SnapshotError as error:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome=error.code,
            )
            raise ServiceError(
                error.code, error.message, status_code=422, retryable=error.retryable
            ) from error
        existing = self.metadata.get_sec_ingestion(
            acquisition_key, expected_acquisition_payload=key_payload
        )
        if existing is not None:
            self._verify_retained_original(existing, prepared_filing, request)
            return self._reuse_response(
                existing,
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                audit_reuse=audit_reuse,
            )
        lease = self.metadata.try_acquire_ingestion_lock(acquisition_key)
        if lease is None:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=(),
                outcome="INGESTION_IN_PROGRESS",
            )
            raise ServiceError(
                "INGESTION_IN_PROGRESS",
                "an identical SEC acquisition is already in progress",
                status_code=409,
                retryable=True,
                retry_after_ms=1000,
            )
        try:
            existing = self.metadata.get_sec_ingestion(
                acquisition_key,
                expected_acquisition_payload=key_payload,
            )
            if existing is not None:
                self._verify_retained_original(existing, prepared_filing, request)
                return self._reuse_response(
                    existing,
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    audit_reuse=audit_reuse,
                )
            self._require_before_deadline(deadline_at)
            try:
                result = self._acquire_and_publish(
                    request,
                    acquisition_key=acquisition_key,
                    key_payload=key_payload,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    deadline_at=deadline_at,
                    validation_profile=validation_profile,
                    prepared_filing=prepared_filing,
                )
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=tuple(
                        sorted(item.content_hash for item in result.source_evidence)
                    ),
                    outcome=result.status,
                )
                return result
            except ServiceError:
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=(),
                    outcome="failed",
                )
                raise
            except SecSourceError as error:
                diagnostics = self._source_failure_diagnostics(error, request)
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=(),
                    outcome=error.code,
                    diagnostics=diagnostics,
                )
                status_code = 429 if error.code == "SOURCE_RATE_LIMITED" else 503
                raise ServiceError(
                    error.code,
                    error.message,
                    status_code=status_code,
                    retryable=error.retryable,
                    retry_after_ms=1000
                    if error.code == "SOURCE_RATE_LIMITED"
                    else None,
                ) from error
            except ArelleParserError as error:
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=(),
                    outcome=error.code,
                )
                resource_failure = error.code in {
                    "PARSER_CONCURRENCY_EXHAUSTED",
                    "PARSER_RESOURCE_EXHAUSTED",
                }
                raise ServiceError(
                    error.code,
                    str(error),
                    status_code=503 if resource_failure else 422,
                    retryable=resource_failure,
                    retry_after_ms=1000 if resource_failure else None,
                ) from error
            except DataReleaseError as error:
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=(),
                    outcome=error.code,
                )
                raise ServiceError(
                    error.code, str(error), status_code=422, retryable=False
                ) from error
            except SnapshotError as error:
                self.metadata.publish_source_audit(
                    acquisition_key=acquisition_key,
                    caller_principal=caller_principal,
                    organization_id=organization_id,
                    correlation_id=correlation_id,
                    source_hashes=(),
                    outcome=error.code,
                )
                raise ServiceError(
                    error.code,
                    error.message,
                    status_code=422,
                    retryable=error.retryable,
                ) from error
        finally:
            self.metadata.release_ingestion_lock(lease)

    @staticmethod
    def _source_failure_diagnostics(
        error: SecSourceError,
        request: SecIngestionRequestV1 | AutomaticSourceRequestV1,
    ) -> dict[str, object]:
        return {
            **error.audit_diagnostics,
            "issuer_cik": request.cik,
            "requested_accession_number": request.filing.accession_number,
            "valuation_timestamp": request.valuation_timestamp.isoformat(),
            "ingestion_request_digest": sha256_digest(request),
        }

    def _reuse_response(
        self,
        existing: SecIngestionResponseV1,
        *,
        acquisition_key: str,
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        audit_reuse: bool,
    ) -> SecIngestionResponseV1:
        self.verify_original_boundary()
        if audit_reuse:
            self.metadata.publish_source_audit(
                acquisition_key=acquisition_key,
                caller_principal=caller_principal,
                organization_id=organization_id,
                correlation_id=correlation_id,
                source_hashes=tuple(
                    sorted(item.content_hash for item in existing.source_evidence)
                ),
                outcome="reused",
            )
        return existing.model_copy(
            update={
                "status": "reused",
                "reused": True,
                "correlation_id": correlation_id,
            }
        )

    def _verify_retained_original(
        self,
        result: SecIngestionResponseV1 | None,
        prepared: _PreparedFiling | None,
        request: SecIngestionRequestV1 | AutomaticSourceRequestV1,
    ) -> None:
        if result is None or prepared is None:
            return
        if self.capture_store is None or result.mapping_evidence_ref is None:
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "retained original mapping is absent"
            )
        record = self.capture_store.get(result.mapping_evidence_ref)
        raw = self.capture_store.read(record.artifact_id)
        if (
            record.status != "valid"
            or record.retention != "evidence"
            or hashlib.sha256(raw).hexdigest() != record.content_hash
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "retained original mapping differs"
            )
        batch_input: StatementMappingBatchRequestV1 | AutomaticMappingBatchRequestV1
        if isinstance(request, AutomaticStatementSecIngestionRequestV1):
            batch = StatementMappingBatchDecisionV1.model_validate_json(raw)
            _, batch_input = read_mapping_batch_input(
                batch.input_digest,
                StatementMappingBatchRequestV1,
                artifacts=self.capture_store,
            )
        else:
            automatic_batch = AutomaticMappingBatchDecisionV1.model_validate_json(raw)
            _, batch_input = read_mapping_batch_input(
                automatic_batch.input_digest,
                AutomaticMappingBatchRequestV1,
                artifacts=self.capture_store,
            )
        if (
            batch_input.original != prepared.validated.original
            or batch_input.integrity != prepared.validated.integrity
            or batch_input.security_identity != prepared.validated.identity
            or any(
                SecIngestionSourceV1(
                    source_id=source.source_id,
                    uri=source.uri,
                    role=source.role,
                    content_hash=source.content_hash,
                    accession_number=source.accession_number,
                    available_at=source.available_at,
                    captured_at=source.captured_at,
                    filed_at=source.filed_at,
                )
                not in result.source_evidence
                for source in prepared.validated.captured_sources
            )
        ):
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID",
                "retained acquisition differs from the exact prepared original",
            )

    @contextmanager
    def _capture_lock(self, key: str) -> Iterator[None]:
        lease = self.metadata.try_acquire_ingestion_lock(key)
        if lease is None:
            raise SecSourceError(
                "SEC_CAPTURE_IN_PROGRESS",
                "identical SEC response capture is in progress",
                retryable=True,
            )
        try:
            yield
        finally:
            self.metadata.release_ingestion_lock(lease)

    def _acquire_and_publish(
        self,
        request: SecIngestionRequestV1 | AutomaticSourceRequestV1,
        *,
        acquisition_key: str,
        key_payload: dict[str, object],
        caller_principal: str,
        organization_id: str,
        correlation_id: str,
        deadline_at: datetime,
        validation_profile: ArelleValidationProfileV1,
        prepared_filing: _PreparedFiling | None = None,
    ) -> SecIngestionResponseV1:
        original_reads = self._original_reads.get()
        mapping_resolver = (
            self._automatic_authority().resolver_for(
                request,
                build_checks=original_reads.builds
                if original_reads is not None
                else None,
            )
            if isinstance(
                request,
                (
                    AutomaticSecIngestionRequestV1,
                    AutomaticStatementSecIngestionRequestV1,
                ),
            )
            else None
        )
        adapter = self.adapter
        if (
            self.capture_store is not None
            and request.filing.accession_number is not None
        ):
            adapter = RetainedSecSourceAdapter(
                adapter,
                scope=SecCaptureScopeV1(
                    cik=request.cik,
                    accession_number=request.filing.accession_number,
                    valuation_timestamp=request.valuation_timestamp,
                    source_profile=request.source_selection_policy,
                ),
                receipts=self.capture_store,
                content=self.content_store,
                capture_lock=self._capture_lock,
            )
        submissions_source = adapter.capture_submissions(
            request.cik, deadline_at=deadline_at
        )
        submissions_source = replace(
            submissions_source,
            role=SourceRole.ACQUISITION,
        )
        self.content_store.put(
            submissions_source.content, media_type=submissions_source.media_type
        )
        submissions = self._decode_submissions(submissions_source.content, request)
        filing = (
            prepared_filing.filing
            if prepared_filing is not None
            else self._select_filing(
                submissions,
                request.filing,
                request.valuation_timestamp,
                supported_filing_years=self.settings.supported_filing_years,
                supported_filing_forms=self.settings.supported_filing_forms,
            )
        )
        supplemental_sources, supplemental_issues = self._capture_award_proxy_sources(
            request,
            submissions,
            annual_accession=filing.accession_number,
            deadline_at=deadline_at,
        )
        if self.capture_store is not None and not isinstance(
            adapter, RetainedSecSourceAdapter
        ):
            adapter = RetainedSecSourceAdapter(
                adapter,
                scope=SecCaptureScopeV1(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    valuation_timestamp=request.valuation_timestamp,
                    source_profile=request.source_selection_policy,
                ),
                receipts=self.capture_store,
                content=self.content_store,
                capture_lock=self._capture_lock,
            )
        if prepared_filing is not None:
            captured_at = max(
                item.captured_at or item.available_at
                for item in (
                    submissions_source,
                    *prepared_filing.sources,
                    *supplemental_sources,
                )
            )
            if mapping_resolver is None or request.ticker is None:
                raise SnapshotError(
                    "MAPPING_RESOLUTION_MODE_INVALID",
                    "prepared original requires automatic mapping",
                )
            preparation = self.ingestion.prepare_original(
                validated=prepared_filing.validated,
                sources=prepared_filing.sources,
                identity_ticker=request.ticker,
                captured_at=captured_at,
                valuation_timestamp=request.valuation_timestamp,
                fiscal_period_selector=request.fiscal_period_selector,
                parser_version=request.parser_version,
                policy_version=request.policy_version,
                taxonomy_manifest_id=request.taxonomy_manifest_id,
                acquisition_key=acquisition_key,
                mapping_resolver=mapping_resolver,
                reference_sources=(submissions_source, *supplemental_sources),
                additional_issues=supplemental_issues,
            )
        else:
            package = self._capture_original_package(
                adapter=adapter, cik=request.cik, filing=filing, deadline_at=deadline_at
            )
            index_source = package.index_source
            submission_source = package.submission_source
            xbrl_entrypoint = package.xbrl_entrypoint
            dts_filenames = package.dts_filenames
            filing_archive_filename = package.archive_filename
            mappings = (
                self._resolve_mappings(request)
                if isinstance(request, SecIngestionRequestV1)
                else ()
            )
            if isinstance(
                request,
                (
                    AutomaticSecIngestionRequestV1,
                    AutomaticStatementSecIngestionRequestV1,
                ),
            ):
                parser_delivery_revision = request.source_revision
                parser_action_expected_build = None
            elif request.parser_action_delivery is not None:
                parser_delivery_revision = (
                    request.parser_action_delivery.delivery_revision
                )
                parser_action_expected_build = (
                    request.parser_action_delivery.expected_build
                )
            else:
                parser_delivery_revision = None
                parser_action_expected_build = None
            if original_reads is not None:
                parser_build_checks = original_reads.builds
            elif parser_action_expected_build is not None:
                parser_build_checks = ParserBuildChecks()
            else:
                parser_build_checks = None
            captured_at = (
                max(
                    item.captured_at or item.available_at
                    for item in (
                        submissions_source,
                        index_source,
                        *supplemental_sources,
                    )
                )
                if isinstance(adapter, RetainedSecSourceAdapter)
                else datetime.now(UTC)
            )
            preparation = self.ingestion.prepare_filing(
                build_checks=parser_build_checks,
                parser_delivery_revision=parser_delivery_revision,
                parser_action_expected_build=parser_action_expected_build,
                source_adapter=adapter,
                identity=request.identity,
                identity_basis=request.identity_basis,
                identity_ticker=request.ticker,
                cik=request.cik,
                accession_number=filing.accession_number,
                primary_document=xbrl_entrypoint,
                filing_archive_filename=filing_archive_filename,
                filed_at=filing.accepted_at,
                filing_date=filing.filing_date,
                accepted_at=filing.accepted_at,
                captured_at=captured_at,
                valuation_timestamp=request.valuation_timestamp,
                fiscal_period_selector=request.fiscal_period_selector,
                parser_version=request.parser_version,
                policy_version=request.policy_version,
                taxonomy_manifest_id=request.taxonomy_manifest_id,
                taxonomy_version=request.taxonomy_version,
                acquisition_key=acquisition_key,
                taxonomy_cache_dir=self.settings.taxonomy_cache_dir,
                mappings=mappings,
                mapping_resolver=mapping_resolver,
                reference_sources=(
                    submissions_source,
                    index_source,
                    *supplemental_sources,
                ),
                additional_issues=supplemental_issues,
                submission_source=submission_source,
                dts_filenames=dts_filenames,
                inline_documents=package.inline_documents,
                profile=validation_profile,
                form=filing.form,
                is_amendment=filing.is_amendment,
                amendment_scope="unknown" if filing.is_amendment else None,
                deadline_at=deadline_at,
            )
        if (
            preparation.parser_report.taxonomy_cache_hash
            != self.settings.taxonomy_cache_sha256
        ):
            raise ServiceError(
                "TAXONOMY_PACKAGE_INVALID",
                "Arelle parser used a different taxonomy cache release",
                status_code=422,
                retryable=False,
            )
        source_evidence = tuple(
            SecIngestionSourceV1(
                source_id=record.source_id,
                uri=record.uri,
                role=record.role,
                content_hash=record.content_hash,
                accession_number=record.accession_number,
                available_at=record.available_at,
                captured_at=record.captured_at,
                filed_at=record.filed_at,
            )
            for record in preparation.snapshot.source_records
        )
        present_fields = {fact.normalized_field for fact in preparation.facts}
        verified_fields = {
            fact.normalized_field
            for fact in preparation.facts
            if fact.quality is QualityStatus.VERIFIED
        }
        required_missing = tuple(sorted(set(request.required_fields) - present_fields))
        issue_codes = set(preparation.parser_report.finding_codes)
        issue_codes.update(issue.code for issue in preparation.issues)
        status: Literal["created", "degraded", "abstain"]
        if required_missing:
            issue_codes.add("REQUIRED_FACTS_UNAVAILABLE")
            if (
                isinstance(request, AutomaticStatementSecIngestionRequestV1)
                and preparation.facts
            ):
                status = "degraded"
                quality = QualityStatus.PROVISIONAL
            else:
                status = "abstain"
                quality = QualityStatus.ABSTAIN
        elif (
            not set(request.required_fields) <= verified_fields
            or preparation.snapshot.coverage_status is not QualityStatus.VERIFIED
        ):
            status = "degraded"
            quality = QualityStatus.PROVISIONAL
        else:
            status = "created"
            quality = preparation.snapshot.coverage_status
        result = SecIngestionResponseV1(
            contract_version="fundamental.v1",
            status=status,
            identity=request.identity,
            valuation_timestamp=request.valuation_timestamp,
            snapshot_id=preparation.snapshot.snapshot_id,
            manifest_digest=preparation.snapshot.manifest_digest,
            canonical_fact_ids=tuple(
                sorted(fact.fact_id for fact in preparation.facts)
            ),
            source_evidence=source_evidence,
            identity_evidence_ref=preparation.identity_evidence_ref,
            mapping_evidence_ref=preparation.mapping_evidence_ref,
            quality_status=quality,
            issue_codes=tuple(sorted(issue_codes)),
            missing_evidence=required_missing,
            parser_version=request.parser_version,
            validation_profile_id=preparation.parser_report.validation_profile.profile_id,
            validation_profile_digest=preparation.parser_report.validation_profile_digest,
            taxonomy_manifest_id=request.taxonomy_manifest_id,
            taxonomy_version=request.taxonomy_version,
            correlation_id=correlation_id,
        )
        self._require_before_deadline(deadline_at)
        self.verify_original_boundary()
        return self.metadata.publish_sec_ingestion(
            acquisition_key=acquisition_key,
            acquisition_payload=key_payload,
            snapshot=preparation.snapshot,
            facts=preparation.facts,
            result=result,
            caller_principal=caller_principal,
            organization_id=organization_id,
        )

    def _capture_original_package(
        self,
        *,
        adapter: SecSourceCapturePort,
        cik: str,
        filing: _SelectedFiling,
        deadline_at: datetime,
    ) -> _OriginalPackage:
        if filing.primary_document is None:
            raise ServiceError(
                "FILING_METADATA_INVALID",
                "valuation originals require an SEC-declared primary document filename",
                status_code=422,
                retryable=False,
            )
        index_source = adapter.capture_filing_index(
            cik=cik,
            accession_number=filing.accession_number,
            deadline_at=deadline_at,
        )
        submission_source = adapter.capture_filing_submission(
            cik=cik,
            accession_number=filing.accession_number,
            filed_at=filing.accepted_at,
            accepted_at=filing.accepted_at,
            filing_date=filing.filing_date,
            form=filing.form,
            is_amendment=filing.is_amendment,
            amendment_scope="unknown" if filing.is_amendment else None,
            deadline_at=deadline_at,
        )
        index_source = replace(
            index_source,
            available_at=filing.accepted_at,
            publication_at=filing.accepted_at,
            filed_at=filing.accepted_at,
            accession_number=filing.accession_number,
            form=filing.form,
            filing_version=filing.accession_number,
            is_amendment=filing.is_amendment,
            amendment_scope="unknown" if filing.is_amendment else None,
        )
        xbrl_entrypoint = self._select_xbrl_entrypoint(
            index_source.content,
            filing.primary_document,
            is_inline_xbrl=filing.is_inline_xbrl,
        )
        schema_filename = None
        inline_documents: tuple[str, ...] = ()
        if Path(xbrl_entrypoint).suffix.lower() in {".htm", ".html", ".xhtml"}:
            primary_source = adapter.capture_filing(
                cik=cik,
                accession_number=filing.accession_number,
                primary_document=xbrl_entrypoint,
                filed_at=filing.accepted_at,
                accepted_at=filing.accepted_at,
                form=filing.form,
                is_amendment=filing.is_amendment,
                amendment_scope="unknown" if filing.is_amendment else None,
                deadline_at=deadline_at,
            )
            try:
                inline_documents, set_schema = select_inline_document_set(
                    submission_source.content, index_source.content, xbrl_entrypoint
                )
            except InlineDocumentSetError as error:
                raise ServiceError(
                    "XBRL_DOCUMENT_SET_UNRESOLVED",
                    str(error),
                    status_code=422,
                    retryable=False,
                ) from error
            schema_filename = set_schema or self._inline_schema_filename(
                primary_source.content
            )
        dts_filenames = self._select_dts_filenames(
            index_source.content, xbrl_entrypoint, schema_filename=schema_filename
        )
        filing_archive_filename = self._select_filing_archive_filename(
            index_source.content, filing.accession_number
        )
        return _OriginalPackage(
            index_source=index_source,
            submission_source=submission_source,
            xbrl_entrypoint=xbrl_entrypoint,
            dts_filenames=dts_filenames,
            archive_filename=filing_archive_filename,
            inline_documents=inline_documents,
        )

    def _resolve_mappings(
        self, request: SecIngestionRequestV1
    ) -> tuple[CanonicalMappingV1, ...]:
        mappings = []
        for reference in request.mappings:
            try:
                mapping = self.metadata.get_mapping(reference.decision_id)
            except SnapshotError as error:
                raise ServiceError(
                    "FACT_MAPPING_UNRESOLVED",
                    "requested mapping release is unavailable",
                    status_code=422,
                    retryable=False,
                ) from error
            if (
                mapping.mapping_version != reference.mapping_version
                or mapping.normalized_field != reference.normalized_field
            ):
                raise ServiceError(
                    "FACT_MAPPING_UNRESOLVED",
                    "requested mapping release is unavailable",
                    status_code=422,
                    retryable=False,
                )
            mappings.append(mapping)
        return tuple(mappings)

    @staticmethod
    def _decode_submissions(
        payload: bytes,
        request: SecSourceRequestV1 | SecParserPreparationRequestV1,
    ) -> SecSubmissionsV1:
        try:
            submissions = SecSubmissionsV1.model_validate_json(payload)
        except ValidationError as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC submissions response does not match the expected schema",
                status_code=502,
                retryable=False,
            ) from error
        if str(submissions.cik).lstrip("0") != request.cik.lstrip("0"):
            raise ServiceError(
                "IDENTITY_AMBIGUOUS",
                "SEC submissions CIK does not match the requested issuer",
                status_code=422,
                retryable=False,
            )
        if not isinstance(request, SecParserPreparationRequestV1) and (
            request.identity_basis == "current-sec-ticker-v1"
            and request.ticker not in {item.upper() for item in submissions.tickers}
        ):
            raise ServiceError(
                "IDENTITY_AMBIGUOUS",
                "requested ticker is not registered to the SEC issuer",
                status_code=422,
                retryable=False,
            )
        lengths = {
            len(submissions.filings.recent.accessionNumber),
            len(submissions.filings.recent.filingDate),
            len(submissions.filings.recent.acceptanceDateTime),
            len(submissions.filings.recent.form),
            len(submissions.filings.recent.primaryDocument),
            len(submissions.filings.recent.isXBRL),
        }
        if submissions.filings.recent.isInlineXBRL is not None:
            lengths.add(len(submissions.filings.recent.isInlineXBRL))
        if len(lengths) != 1:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC submissions columns have inconsistent lengths",
                status_code=502,
                retryable=False,
            )
        return submissions

    @staticmethod
    def _select_filing(
        submissions: SecSubmissionsV1,
        selector: SecFilingSelectorV1,
        valuation_timestamp: datetime,
        *,
        supported_filing_years: tuple[int, ...],
        supported_filing_forms: tuple[str, ...],
    ) -> _SelectedFiling:
        recent = submissions.filings.recent
        cutoff_date = valuation_timestamp.date() - timedelta(
            days=selector.lookback_days
        )
        eligible = []
        incompatible_count = 0
        for index, accession in enumerate(recent.accessionNumber):
            if selector.accession_number and accession != selector.accession_number:
                continue
            form = recent.form[index]
            if form not in selector.forms or str(recent.isXBRL[index]) not in {
                "1",
                "true",
                "True",
            }:
                continue
            try:
                filing_date = date.fromisoformat(recent.filingDate[index])
                accepted_raw = recent.acceptanceDateTime[index]
                if accepted_raw is None:
                    raise ValueError("acceptanceDateTime is missing")
                accepted_at = datetime.fromisoformat(
                    accepted_raw.replace("Z", "+00:00")
                )
            except ValueError as error:
                raise ServiceError(
                    "FILING_METADATA_INVALID",
                    "SEC filing metadata is missing a valid acceptance timestamp",
                    status_code=502,
                    retryable=False,
                ) from error
            if accepted_at.tzinfo is None or accepted_at > valuation_timestamp:
                continue
            if filing_date < cutoff_date:
                continue
            if filing_date.year not in supported_filing_years:
                incompatible_count += 1
                if selector.accession_number:
                    raise ServiceError(
                        "FILING_RUNTIME_INCOMPATIBLE",
                        "requested SEC filing is outside the installed "
                        "validation runtime",
                        status_code=422,
                        retryable=False,
                    )
                continue
            if form not in supported_filing_forms:
                incompatible_count += 1
                if selector.accession_number:
                    raise ServiceError(
                        "FILING_RUNTIME_INCOMPATIBLE",
                        "requested SEC filing is outside the installed "
                        "validation runtime",
                        status_code=422,
                        retryable=False,
                    )
                continue
            inline_flags = recent.isInlineXBRL
            is_inline_xbrl = None
            if inline_flags is not None:
                inline_flag = str(inline_flags[index]).lower()
                if inline_flag not in {"0", "1", "false", "true"}:
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "SEC inline XBRL indicator is invalid",
                        status_code=502,
                        retryable=False,
                    )
                is_inline_xbrl = inline_flag in {"1", "true"}
            eligible.append(
                _SelectedFiling(
                    accession_number=accession,
                    form=form,
                    filing_date=filing_date,
                    accepted_at=accepted_at.astimezone(UTC),
                    primary_document=recent.primaryDocument[index],
                    is_inline_xbrl=is_inline_xbrl,
                )
            )
        if not eligible:
            if incompatible_count:
                raise ServiceError(
                    "FILING_RUNTIME_INCOMPATIBLE",
                    "no eligible SEC filing matches the installed validation runtime",
                    status_code=422,
                    retryable=False,
                )
            raise ServiceError(
                "FILING_NOT_AVAILABLE_AS_OF",
                "no eligible SEC filing is available at the requested cutoff",
                status_code=422,
                retryable=False,
            )
        return max(eligible, key=lambda item: (item.accepted_at, item.accession_number))

    @staticmethod
    def _select_award_proxy_filings(
        submissions: SecSubmissionsV1,
        valuation_timestamp: datetime,
        *,
        history_rows: tuple[SecRecentFilingsV1, ...] = (),
    ) -> tuple[tuple[_SelectedFiling, ...], tuple[IssueV1, ...]]:
        row_sets = (submissions.filings.recent, *history_rows)
        recent = SecRecentFilingsV1(
            accessionNumber=[
                value for rows in row_sets for value in rows.accessionNumber
            ],
            filingDate=[value for rows in row_sets for value in rows.filingDate],
            acceptanceDateTime=[
                value for rows in row_sets for value in rows.acceptanceDateTime
            ],
            form=[value for rows in row_sets for value in rows.form],
            primaryDocument=[
                value for rows in row_sets for value in rows.primaryDocument
            ],
            isXBRL=[value for rows in row_sets for value in rows.isXBRL],
        )
        cutoff_date = valuation_timestamp.astimezone(UTC).date() - timedelta(
            days=_AWARD_PROXY_LOOKBACK_DAYS
        )
        eligible: list[_SelectedFiling] = []
        for index, form in enumerate(recent.form):
            if (
                form != _AWARD_PROXY_BASE_FORM
                and form not in _AWARD_PROXY_COMPANION_FORMS
            ):
                continue
            try:
                filing_date = date.fromisoformat(recent.filingDate[index])
                if filing_date < cutoff_date:
                    continue
                accession = recent.accessionNumber[index]
                accepted_raw = recent.acceptanceDateTime[index]
                if accepted_raw is None:
                    raise ValueError("acceptanceDateTime is missing")
                accepted_at = datetime.fromisoformat(
                    accepted_raw.replace("Z", "+00:00")
                )
                primary_document = recent.primaryDocument[index]
            except (IndexError, ValueError) as error:
                raise ServiceError(
                    "FILING_METADATA_INVALID",
                    "SEC proxy filing metadata is incomplete or invalid",
                    status_code=502,
                    retryable=False,
                ) from error
            if (
                not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession)
                or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", primary_document)
                or accepted_at.tzinfo is None
            ):
                raise ServiceError(
                    "FILING_METADATA_INVALID",
                    "SEC proxy filing metadata is incomplete or invalid",
                    status_code=502,
                    retryable=False,
                )
            if accepted_at > valuation_timestamp:
                continue
            eligible.append(
                _SelectedFiling(
                    accession_number=accession,
                    form=form,
                    filing_date=filing_date,
                    accepted_at=accepted_at.astimezone(UTC),
                    primary_document=primary_document,
                )
            )

        unique: dict[str, _SelectedFiling] = {}
        for item in eligible:
            previous = unique.setdefault(item.accession_number, item)
            if previous != item:
                raise ServiceError(
                    "FILING_METADATA_CONFLICT",
                    "SEC filing indexes disagree on proxy accession metadata",
                    status_code=502,
                    retryable=False,
                )
        eligible = list(unique.values())
        originals = [item for item in eligible if item.form == _AWARD_PROXY_BASE_FORM]
        if not originals:
            return (), (
                IssueV1(
                    code="EQUITY_AWARD_PROXY_UNAVAILABLE",
                    severity=Severity.WARNING,
                    message=(
                        "no definitive proxy original is available within the "
                        "versioned award-source lookback"
                    ),
                ),
            )
        original = max(
            originals, key=lambda item: (item.accepted_at, item.accession_number)
        )
        companions = sorted(
            (
                item
                for item in eligible
                if item.form in _AWARD_PROXY_COMPANION_FORMS
                and item.accepted_at >= original.accepted_at
            ),
            key=lambda item: (item.accepted_at, item.accession_number),
        )
        selected = (original, *companions)
        if len({item.accession_number for item in selected}) != len(selected):
            raise ServiceError(
                "FILING_METADATA_INVALID",
                "SEC proxy submissions repeat an accession",
                status_code=502,
                retryable=False,
            )
        if len(selected) > 12:
            raise ServiceError(
                "SEC_SUPPLEMENTAL_SOURCE_LIMIT",
                "SEC proxy source set exceeds the bounded filing limit",
                status_code=422,
                retryable=False,
            )
        return selected, ()

    @staticmethod
    def _report_period_end_from_submissions(
        source_rows: tuple[SecRecentFilingsV1, ...], accession_number: str
    ) -> date:
        values: set[date] = set()
        for rows in source_rows:
            require_aligned = getattr(rows, "require_aligned_columns", None)
            if require_aligned is not None:
                require_aligned()
            if rows.reportDate is None:
                continue
            for index, accession in enumerate(rows.accessionNumber):
                if accession != accession_number:
                    continue
                try:
                    raw_date = rows.reportDate[index]
                    if not raw_date:
                        raise ValueError("reportDate is missing")
                    values.add(date.fromisoformat(raw_date))
                except (IndexError, ValueError, TypeError) as error:
                    raise ServiceError(
                        "EQUITY_COVERAGE_SOURCE_UNRESOLVED",
                        "SEC annual filing does not declare one exact report period",
                        status_code=422,
                        retryable=False,
                    ) from error
        if len(values) != 1:
            raise ServiceError(
                "EQUITY_COVERAGE_SOURCE_UNRESOLVED",
                "SEC annual filing period is missing or conflicting in submission history",
                status_code=422,
                retryable=False,
            )
        return next(iter(values))

    @staticmethod
    def _select_award_plan_filings(
        source_rows: tuple[SecRecentFilingsV1, ...],
        valuation_timestamp: datetime,
    ) -> tuple[_SelectedFiling, ...]:
        """Select every registered equity plan through the valuation cutoff."""
        return SecAcquisitionUseCase._select_scoped_award_filings(
            source_rows,
            valuation_timestamp=valuation_timestamp,
            forms=frozenset({"S-8", "S-8/A", "S-8 POS"}),
            allow_legacy_sequence_identity=True,
        )

    @staticmethod
    def _select_award_followup_filings(
        source_rows: tuple[SecRecentFilingsV1, ...],
        period_end: date | None,
        valuation_timestamp: datetime,
    ) -> tuple[_SelectedFiling, ...]:
        """Select quarterly, current-event and amendment evidence after a 10-K."""
        if period_end is None:
            raise ServiceError(
                "EQUITY_COVERAGE_SOURCE_UNRESOLVED",
                "automatic award coverage requires the exact annual period end",
                status_code=422,
                retryable=False,
            )
        return SecAcquisitionUseCase._select_scoped_award_filings(
            source_rows,
            valuation_timestamp=valuation_timestamp,
            forms=frozenset({"10-K/A", "10-Q", "10-Q/A", "8-K", "8-K/A"}),
            filed_on_or_after=period_end,
        )

    @staticmethod
    def _select_scoped_award_filings(
        source_rows: tuple[SecRecentFilingsV1, ...],
        *,
        valuation_timestamp: datetime,
        forms: frozenset[str],
        filed_on_or_after: date | None = None,
        allow_legacy_sequence_identity: bool = False,
    ) -> tuple[_SelectedFiling, ...]:
        selected: dict[str, _SelectedFiling] = {}
        for rows in source_rows:
            require_aligned = getattr(rows, "require_aligned_columns", None)
            if require_aligned is not None:
                require_aligned()
            elif (
                len(
                    {
                        len(rows.accessionNumber),
                        len(rows.filingDate),
                        len(rows.acceptanceDateTime),
                        len(rows.form),
                        len(rows.primaryDocument),
                    }
                )
                != 1
            ):
                raise ServiceError(
                    "SOURCE_PAYLOAD_INVALID",
                    "SEC filing metadata columns are not aligned",
                    status_code=502,
                    retryable=False,
                )
            for index, form in enumerate(rows.form):
                if form not in forms:
                    continue
                try:
                    filing_date = date.fromisoformat(rows.filingDate[index])
                except (IndexError, ValueError, TypeError) as error:
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "SEC award filing metadata is incomplete or invalid",
                        status_code=502,
                        retryable=False,
                    ) from error
                try:
                    accession = rows.accessionNumber[index]
                    accepted_raw = rows.acceptanceDateTime[index]
                    if accepted_raw is None:
                        raise ValueError("acceptanceDateTime is missing")
                    accepted_at = datetime.fromisoformat(
                        accepted_raw.replace("Z", "+00:00")
                    )
                    primary_document = rows.primaryDocument[index]
                except (IndexError, ValueError, TypeError) as error:
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "SEC award filing metadata is incomplete or invalid",
                        status_code=502,
                        retryable=False,
                    ) from error
                if accepted_at.tzinfo is None or not re.fullmatch(
                    r"\d{10}-\d{2}-\d{6}", accession
                ):
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "SEC award filing metadata is incomplete or invalid",
                        status_code=502,
                        retryable=False,
                    )
                if accepted_at > valuation_timestamp or (
                    filed_on_or_after is not None and filing_date < filed_on_or_after
                ):
                    continue
                legacy_missing_document = (
                    allow_legacy_sequence_identity
                    and form in {"S-8", "S-8/A", "S-8 POS"}
                    and primary_document == ""
                )
                if not legacy_missing_document and (
                    not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", primary_document)
                    or primary_document in {".", ".."}
                ):
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "SEC award filing metadata is incomplete or invalid",
                        status_code=502,
                        retryable=False,
                    )
                candidate = _SelectedFiling(
                    accession_number=accession,
                    form=form,
                    filing_date=filing_date,
                    accepted_at=accepted_at.astimezone(UTC),
                    primary_document=(
                        None if legacy_missing_document else primary_document
                    ),
                )
                previous = selected.setdefault(accession, candidate)
                if previous != candidate:
                    raise ServiceError(
                        "FILING_METADATA_CONFLICT",
                        "SEC submission histories disagree on award filing metadata",
                        status_code=502,
                        retryable=False,
                    )
        return tuple(
            sorted(
                selected.values(),
                key=lambda item: (item.accepted_at, item.accession_number),
            )
        )

    @staticmethod
    def _select_explicit_supplemental_filings(
        submissions: SecSubmissionsV1,
        valuation_timestamp: datetime,
        *,
        accessions: tuple[str, ...],
        history_rows: tuple[SecRecentFilingsV1, ...] = (),
    ) -> tuple[_SelectedFiling, ...]:
        selected = []
        for accession in accessions:
            matches = []
            for rows in (submissions.filings.recent, *history_rows):
                rows.require_aligned_columns()
                for index, value in enumerate(rows.accessionNumber):
                    if value != accession:
                        continue
                    try:
                        form = rows.form[index]
                        accepted_raw = rows.acceptanceDateTime[index]
                        if accepted_raw is None:
                            raise ValueError("missing acceptance timestamp")
                        accepted = datetime.fromisoformat(
                            accepted_raw.replace("Z", "+00:00")
                        )
                        filed = date.fromisoformat(rows.filingDate[index])
                        document = rows.primaryDocument[index]
                    except (IndexError, ValueError, TypeError) as error:
                        raise ServiceError(
                            "EQUITY_COVERAGE_SOURCE_SCOPE_INVALID",
                            "supplemental disclosure metadata is incomplete",
                            status_code=422,
                            retryable=False,
                        ) from error
                    if (
                        form
                        not in {
                            "S-8",
                            "S-8 POS",
                            "10-K",
                            "10-K/A",
                            "DEF 14A",
                            "DEFA14A",
                            "8-K",
                            "8-K/A",
                        }
                        or accepted.tzinfo is None
                        or accepted > valuation_timestamp
                        or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", document)
                        or document in {".", ".."}
                    ):
                        raise ServiceError(
                            "EQUITY_COVERAGE_SOURCE_SCOPE_INVALID",
                            "supplemental disclosure metadata is outside the declared source scope",
                            status_code=422,
                            retryable=False,
                        )
                    matches.append(
                        _SelectedFiling(accession, form, filed, accepted, document)
                    )
            if not matches or any(item != matches[0] for item in matches):
                raise ServiceError(
                    "EQUITY_COVERAGE_SOURCE_UNRESOLVED",
                    "supplemental disclosure requires unambiguous issuer submission metadata",
                    status_code=422,
                    retryable=False,
                )
            selected.append(matches[0])
        return tuple(selected)

    def _capture_award_proxy_sources(
        self,
        request: SecSourceRequestV1,
        submissions: SecSubmissionsV1,
        *,
        annual_accession: str,
        deadline_at: datetime,
    ) -> tuple[tuple[CapturedSource, ...], tuple[IssueV1, ...]]:
        if request.supplemental_filing_policy is None:
            return (), ()
        sources: list[CapturedSource] = []
        history_rows: tuple[SecRecentFilingsV1, ...] = ()
        if request.supplemental_filing_policy in {
            "sec-equity-award-proxy.v2",
            "sec-equity-award-coverage.v3",
        }:
            history_sources, history_rows = self._capture_award_proxy_history(
                request,
                submissions,
                annual_accession=annual_accession,
                deadline_at=deadline_at,
                include_full_history=(
                    request.supplemental_filing_policy == "sec-equity-award-coverage.v3"
                ),
            )
            sources.extend(history_sources)
        selected, issues = self._select_award_proxy_filings(
            submissions, request.valuation_timestamp, history_rows=history_rows
        )
        selected_by_accession = {item.accession_number: item for item in selected}
        if request.supplemental_filing_policy == "sec-equity-award-coverage.v3":
            source_rows = (submissions.filings.recent, *history_rows)
            period_end = self._report_period_end_from_submissions(
                source_rows, annual_accession
            )
            automatic_sources = (
                *self._select_award_plan_filings(
                    source_rows, request.valuation_timestamp
                ),
                *self._select_award_followup_filings(
                    source_rows,
                    period_end,
                    request.valuation_timestamp,
                ),
            )
            for item in automatic_sources:
                prior = selected_by_accession.setdefault(item.accession_number, item)
                if prior != item:
                    raise ServiceError(
                        "FILING_METADATA_CONFLICT",
                        "SEC award coverage source selection conflicts on accession metadata",
                        status_code=502,
                        retryable=False,
                    )
        for item in self._select_explicit_supplemental_filings(
            submissions,
            request.valuation_timestamp,
            accessions=request.supplemental_filing_accessions,
            history_rows=history_rows,
        ):
            prior = selected_by_accession.setdefault(item.accession_number, item)
            if prior != item:
                raise ServiceError(
                    "EQUITY_COVERAGE_SOURCE_UNRESOLVED",
                    "supplemental disclosure conflicts with selected proxy metadata",
                    status_code=422,
                    retryable=False,
                )
        selected = tuple(
            selected_by_accession[key] for key in sorted(selected_by_accession)
        )
        selection_limit = (
            MAX_AUTOMATIC_AWARD_SOURCE_FILINGS
            if request.supplemental_filing_policy == "sec-equity-award-coverage.v3"
            else 12
        )
        if len(selected) > selection_limit:
            raise ServiceError(
                "SEC_SUPPLEMENTAL_SOURCE_LIMIT",
                "SEC award source set exceeds the bounded filing limit",
                status_code=422,
                retryable=False,
            )
        if not selected:
            return tuple(sources), issues

        for filing in selected:
            adapter: SecSourceCapturePort = self.adapter
            if self.capture_store is not None:
                delegate = (
                    self.adapter._delegate
                    if isinstance(self.adapter, RetainedSecSourceAdapter)
                    else self.adapter
                )
                adapter = RetainedSecSourceAdapter(
                    delegate,
                    scope=SecCaptureScopeV1(
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        valuation_timestamp=request.valuation_timestamp,
                        source_profile=(
                            f"{request.source_selection_policy}+"
                            f"{request.supplemental_filing_policy}"
                        ),
                    ),
                    receipts=self.capture_store,
                    content=self.content_store,
                    capture_lock=self._capture_lock,
                )
            index = adapter.capture_filing_index(
                cik=request.cik,
                accession_number=filing.accession_number,
                filed_at=filing.accepted_at,
                deadline_at=deadline_at,
            )
            try:
                names = [
                    item.name
                    for item in _FilingIndex.model_validate_json(
                        index.content
                    ).directory.item
                ]
            except ValidationError as error:
                raise ServiceError(
                    "SOURCE_PAYLOAD_INVALID",
                    "SEC proxy filing index response is invalid",
                    status_code=502,
                    retryable=False,
                ) from error
            if filing.primary_document is None:
                if (
                    request.supplemental_filing_policy != "sec-equity-award-coverage.v3"
                    or filing.form not in {"S-8", "S-8/A", "S-8 POS"}
                    or not _legacy_submission_index_is_bound(
                        names, filing.accession_number
                    )
                ):
                    raise ServiceError(
                        "FILING_METADATA_INVALID",
                        "legacy SEC submission is outside the supported registered-plan scope",
                        status_code=502,
                        retryable=False,
                    )
                sources.append(
                    replace(
                        index,
                        source_id="sec-supplemental-filing-index",
                        available_at=filing.accepted_at,
                        publication_at=filing.accepted_at,
                        accession_number=filing.accession_number,
                        form=filing.form,
                        filing_date=filing.filing_date,
                        filed_at=filing.accepted_at,
                        filing_version=filing.accession_number,
                        is_amendment=filing.is_amendment,
                        amendment_scope="unknown" if filing.is_amendment else None,
                    )
                )
                submission = adapter.capture_filing_submission(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    filed_at=filing.accepted_at,
                    accepted_at=filing.accepted_at,
                    filing_date=filing.filing_date,
                    form=filing.form,
                    is_amendment=filing.is_amendment,
                    amendment_scope="unknown" if filing.is_amendment else None,
                    deadline_at=deadline_at,
                )
                try:
                    locators = locate_legacy_submission_documents(
                        submission.content,
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        filing_form=filing.form,
                        filing_date=filing.filing_date,
                        source_uri=submission.uri,
                    )
                except SecLegacyDocumentError as error:
                    raise ServiceError(
                        "SEC_LEGACY_DOCUMENT_IDENTITY_UNRESOLVED",
                        "retained SEC submission has no supported unique document locator",
                        status_code=422,
                        retryable=False,
                    ) from error
                sources.append(
                    replace(
                        submission,
                        source_id="sec-equity-award-coverage-v3",
                        legacy_document_locators=locators,
                    )
                )
                index_html = adapter.capture_filing_index_html(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    filed_at=filing.accepted_at,
                    deadline_at=deadline_at,
                )
                try:
                    verify_submission_index_html(
                        index_html.content,
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        source_uri=index_html.uri,
                        locators=locators,
                    )
                except SecLegacyDocumentError as error:
                    raise ServiceError(
                        "SEC_LEGACY_INDEX_IDENTITY_UNRESOLVED",
                        "SEC accession index document identities differ from the complete submission",
                        status_code=422,
                        retryable=False,
                    ) from error
                sources.append(index_html)
                continue
            if names.count(filing.primary_document) != 1:
                raise ServiceError(
                    "FILING_INDEX_ENTRY_MISMATCH",
                    "SEC proxy primary document is not uniquely listed in its accession",
                    status_code=502,
                    retryable=False,
                )
            sources.append(
                replace(
                    index,
                    source_id="sec-supplemental-filing-index",
                    available_at=filing.accepted_at,
                    publication_at=filing.accepted_at,
                    accession_number=filing.accession_number,
                    form=filing.form,
                    filing_date=filing.filing_date,
                    filed_at=filing.accepted_at,
                    filing_version=filing.accession_number,
                    is_amendment=filing.is_amendment,
                    amendment_scope="unknown" if filing.is_amendment else None,
                )
            )
            if (
                request.supplemental_filing_policy == "sec-equity-award-coverage.v3"
                and filing.form in {"S-8", "S-8/A", "S-8 POS"}
            ):
                index_html = adapter.capture_filing_index_html(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    filed_at=filing.accepted_at,
                    deadline_at=deadline_at,
                )
                submission = adapter.capture_filing_submission(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    filed_at=filing.accepted_at,
                    accepted_at=filing.accepted_at,
                    filing_date=filing.filing_date,
                    form=filing.form,
                    is_amendment=filing.is_amendment,
                    amendment_scope="unknown" if filing.is_amendment else None,
                    deadline_at=deadline_at,
                )
                try:
                    named_locators = locate_named_submission_documents(
                        submission.content,
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        filing_form=filing.form,
                        filing_date=filing.filing_date,
                        source_uri=submission.uri,
                        primary_document=filing.primary_document,
                    )
                    verify_submission_index_html(
                        index_html.content,
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        source_uri=index_html.uri,
                        locators=named_locators,
                    )
                except SecLegacyDocumentError as error:
                    raise ServiceError(
                        "SEC_NAMED_INDEX_IDENTITY_UNRESOLVED",
                        "SEC accession index document identities differ from the complete submission",
                        status_code=422,
                        retryable=False,
                    ) from error
                sources.extend(
                    (
                        index_html,
                        replace(
                            submission,
                            source_id="sec-equity-award-coverage-v3",
                            legacy_document_locators=named_locators,
                        ),
                    )
                )
                adapter.capture_filing(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    primary_document=filing.primary_document,
                    filed_at=filing.accepted_at,
                    accepted_at=filing.accepted_at,
                    filing_date=filing.filing_date,
                    form=filing.form,
                    is_amendment=filing.is_amendment,
                    amendment_scope="unknown" if filing.is_amendment else None,
                    deadline_at=deadline_at,
                    allow_not_found=True,
                )
                continue
            source = adapter.capture_filing(
                cik=request.cik,
                accession_number=filing.accession_number,
                primary_document=filing.primary_document,
                filed_at=filing.accepted_at,
                accepted_at=filing.accepted_at,
                filing_date=filing.filing_date,
                form=filing.form,
                is_amendment=filing.is_amendment,
                amendment_scope="unknown" if filing.is_amendment else None,
                deadline_at=deadline_at,
                allow_not_found=True,
            )
            source_id = (
                "sec-equity-award-coverage-v3"
                if request.supplemental_filing_policy == "sec-equity-award-coverage.v3"
                else "sec-supplemental-filing"
            )
            if source.http_status == 404:
                if (
                    request.supplemental_filing_policy != "sec-equity-award-coverage.v3"
                    or filing.form not in {"S-8", "S-8/A", "S-8 POS"}
                ):
                    raise ServiceError(
                        "SEC_SUPPLEMENTAL_SOURCE_NOT_FOUND",
                        "SEC filing primary document returned HTTP 404 outside registered-plan fallback scope",
                        status_code=502,
                        retryable=False,
                    )
                submission = adapter.capture_filing_submission(
                    cik=request.cik,
                    accession_number=filing.accession_number,
                    filed_at=filing.accepted_at,
                    accepted_at=filing.accepted_at,
                    filing_date=filing.filing_date,
                    form=filing.form,
                    is_amendment=filing.is_amendment,
                    amendment_scope="unknown" if filing.is_amendment else None,
                    deadline_at=deadline_at,
                )
                try:
                    named_locators = locate_named_submission_documents(
                        submission.content,
                        cik=request.cik,
                        accession_number=filing.accession_number,
                        filing_form=filing.form,
                        filing_date=filing.filing_date,
                        source_uri=submission.uri,
                        primary_document=filing.primary_document,
                    )
                except SecLegacyDocumentError as error:
                    raise ServiceError(
                        "SEC_NAMED_DOCUMENT_IDENTITY_UNRESOLVED",
                        "SEC complete submission does not reproduce the unique indexed primary document",
                        status_code=422,
                        retryable=False,
                    ) from error
                sources.append(
                    replace(
                        submission,
                        source_id=source_id,
                        legacy_document_locators=named_locators,
                    )
                )
                continue
            if source.http_status != 200:
                raise ServiceError(
                    "SEC_SUPPLEMENTAL_SOURCE_INVALID",
                    "SEC filing primary document returned an unsupported HTTP status",
                    status_code=502,
                    retryable=False,
                )
            sources.append(
                replace(
                    source,
                    source_id=source_id,
                )
            )
        return tuple(sources), issues

    def _capture_award_proxy_history(
        self,
        request: SecSourceRequestV1,
        submissions: SecSubmissionsV1,
        *,
        annual_accession: str,
        deadline_at: datetime,
        include_full_history: bool = False,
    ) -> tuple[tuple[CapturedSource, ...], tuple[SecRecentFilingsV1, ...]]:
        cutoff = request.valuation_timestamp.astimezone(UTC).date() - timedelta(
            days=_AWARD_PROXY_LOOKBACK_DAYS
        )
        try:
            recent_dates = tuple(
                date.fromisoformat(value)
                for value in submissions.filings.recent.filingDate
            )
        except ValueError as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC recent filing dates are invalid",
                status_code=502,
                retryable=False,
            ) from error
        references = submissions.filings.files
        if references is None:
            if include_full_history:
                raise ServiceError(
                    "EQUITY_AWARD_PROXY_HISTORY_INCOMPLETE",
                    "SEC submission history does not prove complete registered-plan coverage",
                    status_code=502,
                    retryable=False,
                )
            if recent_dates and min(recent_dates) <= cutoff:
                return (), ()
            raise ServiceError(
                "EQUITY_AWARD_PROXY_HISTORY_INCOMPLETE",
                "SEC recent filings do not cover the award-source window and the history index is missing",
                status_code=502,
                retryable=False,
            )
        if len({item.name for item in references}) != len(references) or any(
            not item.name.startswith(f"CIK{request.cik}-")
            or item.filingFrom > item.filingTo
            for item in references
        ):
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC historical filing index has duplicate, foreign or reversed entries",
                status_code=502,
                retryable=False,
            )
        overlapping = sorted(
            (
                item
                for item in references
                if include_full_history or item.filingTo >= cutoff
            ),
            key=lambda item: (item.filingFrom, item.filingTo, item.name),
        )
        shard_limit = 32 if include_full_history else 12
        if len(overlapping) > shard_limit:
            raise ServiceError(
                "SEC_SUPPLEMENTAL_SOURCE_LIMIT",
                "SEC award-source history exceeds the pinned historical shard limit",
                status_code=422,
                retryable=False,
            )
        adapter: SecSourceCapturePort = self.adapter
        if self.capture_store is not None:
            delegate = (
                self.adapter._delegate
                if isinstance(self.adapter, RetainedSecSourceAdapter)
                else self.adapter
            )
            adapter = RetainedSecSourceAdapter(
                delegate,
                scope=SecCaptureScopeV1(
                    cik=request.cik,
                    accession_number=annual_accession,
                    valuation_timestamp=request.valuation_timestamp,
                    source_profile=(
                        f"{request.source_selection_policy}+{request.supplemental_filing_policy}"
                    ),
                ),
                receipts=self.capture_store,
                content=self.content_store,
                capture_lock=self._capture_lock,
            )
        sources: list[CapturedSource] = []
        rows: list[SecRecentFilingsV1] = []
        for reference in overlapping:
            source = adapter.capture_submission_history(
                cik=request.cik, filename=reference.name, deadline_at=deadline_at
            )
            try:
                history = SecRecentFilingsV1.model_validate_json(source.content)
                lengths = {
                    len(history.accessionNumber),
                    len(history.filingDate),
                    len(history.acceptanceDateTime),
                    len(history.form),
                    len(history.primaryDocument),
                    len(history.isXBRL),
                }
                if history.isInlineXBRL is not None:
                    lengths.add(len(history.isInlineXBRL))
                dates = tuple(date.fromisoformat(value) for value in history.filingDate)
                if (
                    lengths != {reference.filingCount}
                    or not dates
                    or min(dates) != reference.filingFrom
                    or max(dates) != reference.filingTo
                    or len(set(history.accessionNumber)) != reference.filingCount
                ):
                    raise ValueError("history shard differs from the SEC index")
            except (ValidationError, ValueError) as error:
                raise ServiceError(
                    "EQUITY_AWARD_PROXY_HISTORY_INCOMPLETE",
                    "SEC historical filing shard does not match its indexed rows and dates",
                    status_code=502,
                    retryable=False,
                ) from error
            sources.append(source)
            rows.append(history)
        return tuple(sources), tuple(rows)

    def _select_xbrl_entrypoint(
        self,
        payload: bytes,
        primary_document: str,
        *,
        is_inline_xbrl: bool | None,
    ) -> str:
        try:
            filing_index = _FilingIndex.model_validate_json(payload)
        except ValidationError as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index response does not match the expected schema",
                status_code=502,
                retryable=False,
            ) from error
        names = [item.name for item in filing_index.directory.item]
        if is_inline_xbrl is not False:
            candidates = [primary_document]
        else:
            candidates = [
                name
                for name in names
                if name.endswith(".xml")
                and not name.endswith(self._DTS_LINKBASE_SUFFIXES)
                and f"{Path(name).stem}.xsd" in names
            ]
            if primary_document.endswith(".xml"):
                candidates = [name for name in candidates if name == primary_document]
        if (
            len(candidates) != 1
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", candidates[0])
            or names.count(candidates[0]) != 1
            or (
                is_inline_xbrl is False
                and names.count(f"{Path(candidates[0]).stem}.xsd") != 1
            )
            or (
                is_inline_xbrl is True
                and Path(candidates[0]).suffix.lower()
                not in {".htm", ".html", ".xhtml"}
            )
        ):
            raise ServiceError(
                "XBRL_ENTRYPOINT_UNRESOLVED",
                "SEC filing does not identify one indexed XBRL entrypoint",
                status_code=422,
                retryable=False,
            )
        return candidates[0]

    @staticmethod
    def _inline_schema_filename(content: bytes) -> str:
        try:
            _, references = inline_document_metadata(content)
        except InlineDocumentSetError:
            references = ()
        if len(references) != 1:
            raise ServiceError(
                "XBRL_SCHEMA_UNRESOLVED",
                "inline SEC original must reference one local taxonomy schema",
                status_code=422,
                retryable=False,
            )
        return references[0]

    def _select_dts_filenames(
        self,
        payload: bytes,
        primary_document: str,
        *,
        schema_filename: str | None = None,
    ) -> tuple[str, ...]:
        try:
            filing_index = _FilingIndex.model_validate_json(payload)
        except ValidationError as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index response does not match the expected schema",
                status_code=502,
                retryable=False,
            ) from error
        schema_filename = schema_filename or f"{Path(primary_document).stem}.xsd"
        if [item.name for item in filing_index.directory.item].count(
            schema_filename
        ) != 1:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index must contain the primary taxonomy schema exactly once",
                status_code=502,
                retryable=False,
            )
        filing_stem = Path(schema_filename).stem
        expected_names = {
            f"{filing_stem}.xsd",
            *(f"{filing_stem}{suffix}" for suffix in self._DTS_LINKBASE_SUFFIXES),
        }
        selected_sizes: dict[str, int] = {}
        for item in filing_index.directory.item:
            filename = item.name
            if filename not in expected_names:
                continue
            try:
                size = int(item.size) if str(item.size).strip() else 0
            except (TypeError, ValueError) as error:
                raise ServiceError(
                    "SOURCE_PAYLOAD_INVALID",
                    "SEC filing index contains an invalid resource size",
                    status_code=502,
                    retryable=False,
                ) from error
            if size < 0 or size > self._MAX_DTS_FILE_BYTES:
                raise ServiceError(
                    "INGESTION_BUDGET_EXCEEDED",
                    "SEC filing resource exceeds the supported size",
                    status_code=413,
                    retryable=False,
                )
            prior_size = selected_sizes.get(filename)
            if prior_size is not None and prior_size != size:
                raise ServiceError(
                    "SOURCE_PAYLOAD_INVALID",
                    "SEC filing index repeats a resource with conflicting sizes",
                    status_code=502,
                    retryable=False,
                )
            selected_sizes[filename] = size
        selected = sorted(selected_sizes)
        total_bytes = sum(selected_sizes.values())
        if (
            len(selected) > self._MAX_DTS_FILES
            or total_bytes > self._MAX_DTS_TOTAL_BYTES
        ):
            raise ServiceError(
                "INGESTION_BUDGET_EXCEEDED",
                "SEC filing package exceeds the synchronous resource budget",
                status_code=413,
                retryable=False,
            )
        return tuple(selected)

    def _select_filing_archive_filename(
        self, payload: bytes, accession_number: str
    ) -> str:
        try:
            filing_index = _FilingIndex.model_validate_json(payload)
        except ValidationError as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index response does not match the expected schema",
                status_code=502,
                retryable=False,
            ) from error
        expected_name = f"{accession_number}-xbrl.zip"
        matches = [
            item for item in filing_index.directory.item if item.name == expected_name
        ]
        if len(matches) != 1:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index does not contain one accession-matched XBRL archive",
                status_code=502,
                retryable=False,
            )
        try:
            size = int(matches[0].size)
        except (TypeError, ValueError) as error:
            raise ServiceError(
                "SOURCE_PAYLOAD_INVALID",
                "SEC filing index contains an invalid XBRL archive size",
                status_code=502,
                retryable=False,
            ) from error
        if size < 1 or size > self._MAX_ARCHIVE_BYTES:
            raise ServiceError(
                "INGESTION_BUDGET_EXCEEDED",
                "SEC XBRL archive exceeds the supported size",
                status_code=413,
                retryable=False,
            )
        return expected_name

    @staticmethod
    def _require_before_deadline(deadline_at: datetime) -> None:
        if datetime.now(UTC) >= deadline_at:
            raise ServiceError(
                "REQUEST_DEADLINE_EXCEEDED",
                "SEC ingestion exceeded its bounded request deadline",
                status_code=408,
                retryable=True,
            )


def build_runtime_sec_acquisition(
    *,
    metadata: PostgresMetadataStore,
    content_store: PostgresContentStore,
    snapshot_repository: SnapshotRepository,
    fact_repository: CanonicalFactRepository,
    service_token: str | None,
    user_agent: str | None,
    taxonomy_cache_dir: str | None,
    taxonomy_manifest_id: str | None,
    taxonomy_version: str | None,
    taxonomy_cache_sha256: str | None,
    edgar_plugin_dir: str | None,
    xule_plugin_dir: str | None,
    dqc_ruleset_path: str | None,
    edgar_plugin_sha256: str | None,
    xule_plugin_sha256: str | None,
    dqc_ruleset_sha256: str | None,
    supported_filing_years: tuple[int, ...] | None,
    supported_filing_forms: tuple[str, ...] | None,
    authorized_organizations: frozenset[str],
    historical_dqc_dir: str | None = None,
    historical_dqc_sha256: str | None = None,
    dqc_ruleset_catalog_path: str | None = None,
    dqc_v18_ruleset_catalog_path: str | None = None,
) -> SecAcquisitionUseCase | None:
    values = (
        service_token,
        user_agent,
        taxonomy_cache_dir,
        taxonomy_manifest_id,
        taxonomy_version,
        taxonomy_cache_sha256,
        edgar_plugin_dir,
        xule_plugin_dir,
        dqc_ruleset_path,
        edgar_plugin_sha256,
        xule_plugin_sha256,
        dqc_ruleset_sha256,
        supported_filing_years,
        supported_filing_forms,
    )
    if not all(values):
        return None
    settings = SecAcquisitionSettings(
        taxonomy_cache_dir=Path(taxonomy_cache_dir or ""),
        taxonomy_manifest_id=taxonomy_manifest_id or "",
        taxonomy_version=taxonomy_version or "",
        taxonomy_cache_sha256=taxonomy_cache_sha256 or "",
        edgar_plugin_dir=Path(edgar_plugin_dir or ""),
        xule_plugin_dir=Path(xule_plugin_dir or ""),
        dqc_ruleset_path=Path(dqc_ruleset_path or ""),
        edgar_plugin_sha256=edgar_plugin_sha256 or "",
        xule_plugin_sha256=xule_plugin_sha256 or "",
        dqc_ruleset_sha256=dqc_ruleset_sha256 or "",
        supported_filing_years=supported_filing_years or (),
        supported_filing_forms=supported_filing_forms or (),
        historical_dqc_dir=Path(historical_dqc_dir) if historical_dqc_dir else None,
        historical_dqc_sha256=historical_dqc_sha256,
        dqc_ruleset_catalog=DqcRulesetCatalogV1.model_validate_json(
            Path(dqc_ruleset_catalog_path).read_bytes()
        )
        if dqc_ruleset_catalog_path
        else None,
        dqc_v18_ruleset_catalog=DqcRulesetCatalogV1.model_validate_json(
            Path(dqc_v18_ruleset_catalog_path).read_bytes()
        )
        if dqc_v18_ruleset_catalog_path
        else None,
    )
    adapter = SecEdgarSourceAdapter(
        policy=SecRequestPolicy(user_agent=user_agent or ""),
        request_slot=metadata.reserve_sec_provider_request_slot,
    )
    ingestion = SecIngestionService(
        source_adapter=adapter,
        content_store=content_store,
        snapshot_repository=snapshot_repository,
        audit_store=PostgresArtifactStore(metadata, content_store),
        fact_repository=fact_repository,
        parser_actions=postgres_parser_actions(
            metadata,
            PostgresArtifactStore(metadata, content_store),
        ),
    )
    return SecAcquisitionUseCase(
        adapter=adapter,
        ingestion=ingestion,
        metadata=metadata,
        content_store=content_store,
        settings=settings,
        authorized_organizations=authorized_organizations,
        capture_store=PostgresArtifactStore(metadata, content_store),
    )


def build_runtime_sec_identity_resolution(
    *,
    metadata: PostgresMetadataStore,
    content_store: ContentAddressedStore,
    artifacts: PostgresArtifactStore,
    user_agent: str | None,
    authorized_organizations: frozenset[str],
) -> SecIdentityResolutionUseCase | None:
    """Build SEC identity resolution without requiring parser artifacts."""
    if not user_agent:
        return None
    adapter = SecEdgarSourceAdapter(
        policy=SecRequestPolicy(user_agent=user_agent),
        request_slot=metadata.reserve_sec_provider_request_slot,
    )
    return SecIdentityResolutionUseCase(
        adapter=adapter,
        metadata=metadata,
        content_store=content_store,
        artifacts=artifacts,
        authorized_organizations=authorized_organizations,
    )
