"""Pinned Arelle boundary for offline filing validation and XBRL extraction."""

from __future__ import annotations

import ast
import errno
import hashlib
import json
import multiprocessing
import os
import re
import shutil
import signal
import sys
import sysconfig
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Iterable
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from importlib.metadata import PackageNotFoundError, version
from multiprocessing.connection import Connection, wait as wait_for_process
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from lxml import etree
from pydantic import BaseModel, ConfigDict, Field, field_serializer, model_validator

from .historical_dqc import (
    HistoricalDqcExecution,
    execution_for,
    historical_profile,
)
from .serialization import (
    canonical_array_parts,
    canonical_bytes,
    canonical_object_parts,
    sha256_digest,
    sha256_parts,
)
from .inline_xbrl import (
    InlineDocumentSetError,
    inline_document_metadata,
    read_inline_document_input,
)
from .dqc_rulesets import (
    DQC_V18_CONSTANTS_MARKER,
    DQC_V18_PROFILE_ID,
    DQC_V18_RULESETS,
    DqcRulesetCatalogV1,
)
from .dqc_resource_packages import activate_v18_package
from .dqc_applicability import (
    DqcFilingContextV1,
    DqcRuleApplicabilityV1,
    evaluate_dqc_applicability,
    dqc_applicability_policy_digest,
)
from .xbrl_statement_structure import (
    XbrlStatementStructureV1,
    extract_statement_structure,
)
from .xbrl_document_bytes import document_content_hash

if TYPE_CHECKING:
    from arelle.ModelXbrl import ModelXbrl


_NON_BLOCKING_ARELLE_CODES = frozenset(
    {
        "ix11.10.1.2:invalidTransformation",
        "ix11.11.1.2:invalidTransformation",
    }
)
_PLUGIN_ROOT_LOCK = threading.Lock()
_PLUGIN_ROOTS: dict[str, tuple[tempfile.TemporaryDirectory[str], Path]] = {}
_PARSER_GATE = threading.Condition()
_ACTIVE_PARSER_WORKERS = 0
_PARSER_DEADLINE_EXIT = 124


@dataclass(frozen=True)
class ParserResourcePolicy:
    """Bound the memory and concurrency of one SEC parser process."""

    max_memory_bytes: int = 768 * 1024 * 1024
    max_concurrency: int = 1
    slot_directory: Path | None = None

    @classmethod
    def from_env(cls) -> "ParserResourcePolicy":
        def integer(name: str, default: int, minimum: int) -> int:
            raw = os.getenv(name)
            if raw is None:
                return default
            try:
                value = int(raw)
            except ValueError as error:
                raise ArelleParserError(
                    "PARSER_RESOURCE_POLICY_INVALID",
                    f"{name} must be an integer",
                ) from error
            if value < minimum:
                raise ArelleParserError(
                    "PARSER_RESOURCE_POLICY_INVALID",
                    f"{name} must be at least {minimum}",
                )
            return value

        return cls(
            max_memory_bytes=integer(
                "FUNDAMENTAL_SEC_PARSER_MAX_MEMORY_BYTES",
                768 * 1024 * 1024,
                64 * 1024 * 1024,
            ),
            max_concurrency=integer(
                "FUNDAMENTAL_SEC_PARSER_MAX_CONCURRENCY",
                1,
                1,
            ),
            slot_directory=Path(raw_directory)
            if (raw_directory := os.getenv("FUNDAMENTAL_SEC_PARSER_SLOT_DIRECTORY"))
            else None,
        )

    def validate(self) -> "ParserResourcePolicy":
        if self.max_memory_bytes < 64 * 1024 * 1024:
            raise ArelleParserError(
                "PARSER_RESOURCE_POLICY_INVALID",
                "parser memory budget is below the supported minimum",
            )
        if self.max_concurrency < 1:
            raise ArelleParserError(
                "PARSER_RESOURCE_POLICY_INVALID",
                "parser concurrency must be at least one",
            )
        if self.slot_directory is not None and not self.slot_directory.is_absolute():
            raise ArelleParserError(
                "PARSER_RESOURCE_POLICY_INVALID",
                "the shared parser slot directory must be absolute",
            )
        return self


class ArelleParserError(RuntimeError):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        validation_failure: ArelleValidationFailureV1 | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.validation_failure = validation_failure


@contextmanager
def _parser_slot(max_concurrency: int):
    """Fail closed when the process already owns the parser budget."""

    global _ACTIVE_PARSER_WORKERS
    with _PARSER_GATE:
        if _ACTIVE_PARSER_WORKERS >= max_concurrency:
            raise ArelleParserError(
                "PARSER_CONCURRENCY_EXHAUSTED",
                "the SEC parser concurrency budget is exhausted",
            )
        _ACTIVE_PARSER_WORKERS += 1
    try:
        yield
    finally:
        with _PARSER_GATE:
            _ACTIVE_PARSER_WORKERS -= 1
            _PARSER_GATE.notify_all()


def _claim_parser_process_slot(directory: Path | None, capacity: int) -> int | None:
    """Claim a container-wide slot; its dedicated worker owns the fd until exit."""
    if directory is None:
        return None
    try:
        import fcntl

        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if directory.is_symlink() or directory.stat().st_uid != os.getuid():
            raise OSError("parser slot directory must be owned by its runtime user")
        if directory.stat().st_mode & 0o077:
            raise OSError("parser slot directory must be private to its runtime user")
        for slot in range(capacity):
            descriptor = os.open(
                directory / f"slot-{slot}.lock",
                os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
                0o600,
            )
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                os.close(descriptor)
                if error.errno not in {errno.EACCES, errno.EAGAIN}:
                    raise
            else:
                return descriptor
    except (ImportError, OSError) as error:
        raise ArelleParserError(
            "PARSER_RESOURCE_POLICY_UNAVAILABLE",
            "the shared parser slot directory could not enforce its budget",
        ) from error
    raise ArelleParserError(
        "PARSER_CONCURRENCY_EXHAUSTED",
        "the shared SEC parser concurrency budget is exhausted",
    )


def _watch_parser_parent(
    parent_sentinel: int, deadline_at: datetime, scratch_directory: str
) -> None:
    """Bound worker teardown when the caller disappears or times out."""
    remaining = max(0, (deadline_at - datetime.now(timezone.utc)).total_seconds())
    try:
        parent_exited = bool(wait_for_process((parent_sentinel,), timeout=remaining))
    except OSError:
        parent_exited = True
    # Do not race creation of plugin roots while reclaiming this worker's files.
    with _PLUGIN_ROOT_LOCK:
        try:
            shutil.rmtree(scratch_directory, ignore_errors=True)
        finally:
            os._exit(125 if parent_exited else _PARSER_DEADLINE_EXIT)


def _apply_worker_memory_limit(max_memory_bytes: int) -> None:
    """Apply a child-only virtual memory ceiling before importing Arelle."""

    try:
        import resource
    except ImportError:
        return
    try:
        current_soft, current_hard = resource.getrlimit(resource.RLIMIT_AS)
        hard_limit = (
            max_memory_bytes
            if current_hard == resource.RLIM_INFINITY
            else min(current_hard, max_memory_bytes)
        )
        soft_limit = (
            hard_limit
            if current_soft == resource.RLIM_INFINITY
            else min(current_soft, hard_limit)
        )
        if soft_limit != current_soft:
            resource.setrlimit(resource.RLIMIT_AS, (soft_limit, current_hard))
        if hard_limit != current_hard:
            resource.setrlimit(resource.RLIMIT_AS, (soft_limit, hard_limit))
    except (OSError, ValueError) as error:
        if sys.platform == "darwin":
            # macOS does not allow this sandbox to lower RLIMIT_AS. The worker
            # still runs in a separate process and the concurrency gate applies.
            return
        raise ArelleParserError(
            "PARSER_RESOURCE_POLICY_INVALID",
            "the SEC parser memory budget could not be applied",
        ) from error


class ArelleValidationProfileV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    arelle_version: str = "2.47.4"
    efm_release: str = "26.3"
    efm_validation_version: str = "1.26.3"
    efm_profile: str = "efm-strict-all-years"
    dqc_version: str = "v31.0.3"
    xule_version: str = "30055"
    offline: bool = True
    validation_mode: Literal["parse-only", "sec-efm-dqc"] = "parse-only"
    profile_id: str = Field(min_length=1)
    edgar_plugin_dir: Path | None = None
    xule_plugin_dir: Path | None = None
    dqc_ruleset_path: Path | None = None
    edgar_plugin_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    xule_plugin_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    dqc_ruleset_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    dqc_ruleset_catalog: DqcRulesetCatalogV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    dqc_applicability_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )
    historical_dqc_dir: Path | None = None
    historical_dqc_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    historical_dqc_axis_config: Path | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def pinned_runtime(self) -> "ArelleValidationProfileV1":
        if self.arelle_version != "2.47.4":
            raise ValueError("Arelle version must be pinned to 2.47.4")
        if self.efm_profile != "efm-strict-all-years":
            raise ValueError("SEC validation requires strict all-years EFM")
        historical = historical_profile(self.profile_id)
        compiled_version = "v18" if self.profile_id == DQC_V18_PROFILE_ID else "v31.0.3"
        if self.dqc_applicability_digest is not None and (
            historical is not None
            or self.validation_mode != "sec-efm-dqc"
            or self.dqc_applicability_digest
            != dqc_applicability_policy_digest(compiled_version)
        ):
            raise ValueError(
                "DQC applicability policy requires the pinned modern profile"
            )
        if self.dqc_ruleset_catalog is not None and (
            historical is not None or self.validation_mode != "sec-efm-dqc"
        ):
            raise ValueError("DQC taxonomy catalogs require modern SEC validation")
        if self.dqc_ruleset_catalog is not None and (
            self.dqc_ruleset_catalog.dqc_version != compiled_version
        ):
            raise ValueError("DQC catalog version must match its validation profile")
        if self.profile_id == DQC_V18_PROFILE_ID and (
            self.validation_mode != "sec-efm-dqc"
            or self.dqc_ruleset_catalog is None
            or self.dqc_ruleset_sha256
            not in {digest for _, digest in DQC_V18_RULESETS.values()}
        ):
            raise ValueError("V18 validation requires its exact pinned full catalog")
        if (self.historical_dqc_axis_config is not None) != bool(
            historical and historical.axis_config_sha256
        ):
            raise ValueError(
                "historical DQC axis config must match its selected profile"
            )
        if (
            self.dqc_version
            != (historical.dqc_version if historical else compiled_version)
            or self.xule_version != "30055"
        ):
            raise ValueError("SEC validation profile versions are not pinned")
        if historical:
            if (
                self.validation_mode != "sec-efm-dqc"
                or self.historical_dqc_dir is None
                or self.historical_dqc_sha256 is None
            ):
                raise ValueError(
                    "historical DQC requires SEC validation and pinned source"
                )
            if self.historical_dqc_sha256 != historical.source_sha256:
                raise ValueError(
                    "historical DQC source must match its pinned official package"
                )
        elif (
            self.historical_dqc_dir is not None
            or self.historical_dqc_sha256 is not None
        ):
            raise ValueError(
                "historical source cannot be used with a modern DQC profile"
            )
        if not self.offline:
            raise ValueError("offline parser profile must set offline=true")
        configured = (
            self.edgar_plugin_dir,
            self.xule_plugin_dir,
            self.dqc_ruleset_path,
            self.edgar_plugin_sha256,
            self.xule_plugin_sha256,
            self.dqc_ruleset_sha256,
        )
        if any(item is not None for item in configured) and not all(
            item is not None for item in configured
        ):
            raise ValueError(
                "validation plugin paths and hashes must be pinned together"
            )
        if self.validation_mode == "sec-efm-dqc" and not all(
            item is not None for item in configured
        ):
            raise ValueError(
                "SEC EFM/DQC validation requires pinned plugin paths and hashes"
            )
        return self

    def digest(self) -> str:
        payload = self.model_dump(mode="json")
        if self.dqc_ruleset_catalog is not None:
            payload["dqc_ruleset_catalog"]["bindings"] = [
                {**item, "path": Path(item["path"]).name}
                for item in payload["dqc_ruleset_catalog"]["bindings"]
            ]
        for name in (
            "edgar_plugin_dir",
            "xule_plugin_dir",
            "dqc_ruleset_path",
            "historical_dqc_dir",
        ):
            if payload.get(name) is not None:
                payload[name] = Path(payload[name]).name
        if self.historical_dqc_axis_config is not None:
            selected = historical_profile(self.profile_id)
            assert selected is not None
            payload["historical_dqc_axis_config"] = selected.axis_config_sha256
        return sha256_digest(payload)


class ParsedXbrlFactV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    concept: str = Field(min_length=1)
    namespace_uri: str | None = None
    value: str
    context_id: str = Field(min_length=1)
    unit: str | None = None
    decimals: str | None = None
    entity_scheme: str | None = None
    entity_identifier: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    instant: date | None = None
    dimensions: tuple[tuple[str, str], ...] = ()
    dimension_namespace_uris: tuple[tuple[str, str | None, str | None], ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    is_numeric: bool = False
    scale: int = 0
    consolidation_scope: str = "unknown"
    security_scope: str = "unknown"

    @model_validator(mode="after")
    def dimension_namespaces_match_context(self) -> "ParsedXbrlFactV1":
        if self.dimension_namespace_uris and (
            tuple(item[0] for item in self.dimension_namespace_uris)
            != tuple(sorted(axis for axis, _ in self.dimensions))
            or len({item[0] for item in self.dimension_namespace_uris})
            != len(self.dimension_namespace_uris)
        ):
            raise ValueError("dimension namespaces must cover the exact context axes")
        return self


def _typed_dimension_member_identity(
    typed_member: object,
) -> tuple[str, str | None]:
    """Return a stable, namespace-aware identity for an XBRL typed member."""
    tag = getattr(typed_member, "tag", None)
    if not isinstance(tag, str):
        raise ArelleParserError(
            "XBRL_TYPED_DIMENSION_INVALID",
            "Arelle returned a typed dimension without an XML element",
        )
    namespace_uri = getattr(typed_member, "namespaceURI", None)
    raw_nsmap = getattr(typed_member, "nsmap", {})
    nsmap = raw_nsmap if isinstance(raw_nsmap, dict) else {}
    try:
        canonical_xml = etree.tostring(
            typed_member,
            method="c14n",
            exclusive=False,
            with_comments=False,
        ).decode("utf-8")
    except (TypeError, ValueError, etree.C14NError) as error:
        raise ArelleParserError(
            "XBRL_TYPED_DIMENSION_INVALID",
            "Arelle returned an unserializable typed dimension",
        ) from error
    identity = {
        "format": "xbrl-typed-dimension-xml-v1",
        "namespaces": [
            [prefix or "", uri]
            for prefix, uri in sorted(nsmap.items(), key=lambda item: item[0] or "")
            if uri is not None
        ],
        "xml": canonical_xml,
    }
    return "typed:" + canonical_bytes(identity).decode("utf-8"), namespace_uri


class ArelleFindingV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str = Field(min_length=1)
    severity: str = Field(min_length=1)
    message: str = Field(min_length=1)
    rule_severity: Literal["warning", "error", "critical", "fatal"] | None = None
    rule_effective_date: date | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class ArelleValidationFailureV1(BaseModel):
    """Retained evidence of incomplete validation, never a release certificate."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    taxonomy_namespaces: tuple[str, ...]
    findings: tuple[ArelleFindingV1, ...]
    validation_engines: tuple[str, ...]
    validation_evidence: tuple[str, ...]

    def replay_digest(self) -> str:
        payload = self.model_dump(mode="json")
        payload["taxonomy_namespaces"] = sorted(set(self.taxonomy_namespaces))
        payload["findings"] = sorted(payload["findings"], key=sha256_digest)
        return sha256_digest(payload)


class ParsedJurisdictionOccurrenceV1(BaseModel):
    """Arelle's lexical and validation evidence, outside economic fact identity."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    concept_namespace: str
    concept_local_name: Literal["EntityIncorporationStateCountryCode"]
    fact_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    context_id: str | None
    document_name: str
    document_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    element_path: str
    element_id: str | None
    raw_lexical: str
    normalized_lexical: str
    format_lexical: str | None
    format_namespace: str | None
    format_local_name: str | None
    is_nil: bool
    is_valid: bool
    has_non_dimensional_content: bool


class ArelleParseReportV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    filing_path: str = Field(min_length=1)
    parser_version: str = Field(min_length=1)
    taxonomy_version: str = Field(min_length=1)
    validation_profile: ArelleValidationProfileV1
    validation_profile_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    facts: tuple[ParsedXbrlFactV1, ...] = ()
    findings: tuple[ArelleFindingV1, ...] = ()
    finding_codes: tuple[str, ...] = ()
    validation_engines: tuple[str, ...] = ()
    validation_evidence: tuple[str, ...] = ()
    execution_evidence: tuple[str, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    identity_protocol: Literal["parser-report-computation-v1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    parsed_at: datetime
    offline: bool = True
    network_attempt_count: int = Field(default=0, ge=0)
    source_content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    taxonomy_cache_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    dqc_filing_context: DqcFilingContextV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    statement_structure: XbrlStatementStructureV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    jurisdiction_occurrences: tuple[ParsedJurisdictionOccurrenceV1, ...] | None = Field(
        default=None, exclude_if=lambda value: value is None, max_length=4096
    )

    @field_serializer("parsed_at", when_used="json")
    def serialize_parse_time(self, value: datetime) -> str:
        if self.identity_protocol == "parser-report-computation-v1":
            return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        return value.isoformat().replace("+00:00", "Z")

    @model_validator(mode="after")
    def bound_dqc_filing_context(self) -> "ArelleParseReportV1":
        context = self.dqc_filing_context
        markers = tuple(
            value
            for value in self.validation_evidence
            if value.startswith("dqc-sec-filing-date-applicability-v1:")
        )
        if (
            context is None
            and markers
            or context is not None
            and (
                self.validation_profile.validation_mode != "sec-efm-dqc"
                or self.validation_profile.dqc_version != context.dqc_version
                or self.validation_profile.dqc_applicability_digest
                != context.policy_digest
                or markers != (context.evidence_marker(),)
            )
        ):
            raise ValueError(
                "DQC filing-date context lacks matching validation evidence"
            )
        return self

    @model_validator(mode="after")
    def statement_structure_matches_observations(self) -> ArelleParseReportV1:
        structure = self.statement_structure
        if structure is not None and (
            structure.parser_input_hash != self.source_content_hash
            or Counter(item.fact_digest for item in structure.occurrences)
            != Counter(sha256_digest(fact) for fact in self.facts)
        ):
            raise ValueError(
                "statement structure must bind the exact parser input and every observation"
            )
        if structure is not None:
            facts = {sha256_digest(fact): fact for fact in self.facts}
            for occurrence in structure.occurrences:
                for owner in occurrence.logical_text_block_owners:
                    fact = facts.get(owner.fact_digest)
                    if (
                        fact is None
                        or fact.concept != owner.concept
                        or fact.namespace_uri != owner.namespace
                        or fact.context_id != owner.context_id
                        or fact.unit is not None
                        or fact.is_numeric
                    ):
                        raise ValueError(
                            "text-block owner identity must match its parsed source fact"
                        )
        return self

    @model_validator(mode="after")
    def jurisdiction_occurrences_match_source(self) -> ArelleParseReportV1:
        occurrences = self.jurisdiction_occurrences
        if occurrences is None:
            return self
        keys = [(x.document_name, x.element_path) for x in occurrences]
        if keys != sorted(set(keys)):
            raise ValueError(
                "jurisdiction occurrences require distinct ordered locations"
            )
        facts = {sha256_digest(fact): fact for fact in self.facts}
        locations = (
            {
                (x.document_name, x.element_path): x
                for x in self.statement_structure.occurrences
            }
            if self.statement_structure is not None
            else {}
        )
        for item in occurrences:
            if item.fact_digest is None:
                if item.is_valid:
                    raise ValueError(
                        "valid jurisdiction occurrence lacks its parsed fact"
                    )
                continue
            fact = facts.get(item.fact_digest)
            location = locations.get((item.document_name, item.element_path))
            if (
                fact is None
                or location is None
                or location.fact_digest != item.fact_digest
                or location.document_hash != item.document_sha256
                or fact.namespace_uri != item.concept_namespace
                or fact.concept.rsplit(":", 1)[-1] != item.concept_local_name
                or fact.context_id != item.context_id
                or fact.value != item.normalized_lexical
            ):
                raise ValueError(
                    "jurisdiction occurrence differs from its parsed source"
                )
        return self

    def finding_applicability(
        self, finding: ArelleFindingV1
    ) -> DqcRuleApplicabilityV1 | None:
        if self.dqc_filing_context is None:
            return None
        return evaluate_dqc_applicability(
            code=finding.code,
            emitted_date=finding.rule_effective_date,
            context=self.dqc_filing_context,
        )

    def finding_blocks(self, finding: ArelleFindingV1) -> bool:
        if finding.code in _NON_BLOCKING_ARELLE_CODES or not (
            finding.severity in {"error", "critical", "fatal"}
            or finding.rule_severity in {"error", "critical", "fatal"}
        ):
            return False
        if {finding.severity, finding.rule_severity} & {"critical", "fatal"}:
            return True
        applicability = self.finding_applicability(finding)
        return applicability is None or applicability.status != "future"

    def blocking_finding_codes(self) -> tuple[str, ...]:
        if not self.findings:
            # Older persisted reports contain only codes. Treat every such
            # code as blocking; only current reports may carry explicit
            # severity evidence.
            return tuple(sorted(set(self.finding_codes)))
        return tuple(
            sorted(
                {
                    finding.code
                    for finding in self.findings
                    if self.finding_blocks(finding)
                }
            )
        )

    def replay_digest(self) -> str:
        return sha256_parts(
            canonical_object_parts(
                {
                    "parser_version": self.parser_version,
                    "taxonomy_version": self.taxonomy_version,
                    "validation_profile_digest": self.validation_profile_digest,
                    "source_content_hash": self.source_content_hash,
                    "taxonomy_cache_hash": self.taxonomy_cache_hash,
                    "validation_engines": self.validation_engines,
                    "validation_evidence": self.validation_evidence,
                    "offline": self.offline,
                    "network_attempt_count": self.network_attempt_count,
                    **(
                        {"statement_structure": self.statement_structure.digest}
                        if self.statement_structure is not None
                        else {}
                    ),
                    **(
                        {"jurisdiction_occurrences": self.jurisdiction_occurrences}
                        if self.jurisdiction_occurrences is not None
                        else {}
                    ),
                },
                {
                    "facts": canonical_array_parts(_sorted_report_items(self.facts)),
                    "findings": canonical_array_parts(
                        _sorted_report_items(self.findings)
                    ),
                },
            )
        )


def _sorted_report_items(
    items: Iterable[ParsedXbrlFactV1 | ArelleFindingV1],
) -> list[bytes]:
    return sorted(
        (canonical_bytes(item.model_dump(mode="json")) for item in items),
        key=lambda raw: hashlib.sha256(raw).hexdigest(),
    )


def fact_semantic_digest(report: ArelleParseReportV1) -> str:
    """Digest XBRL fact meaning without parser paths or run-time timestamps."""
    return sha256_parts(
        canonical_object_parts(
            {"fact_count": len(report.facts)},
            {"facts": canonical_array_parts(_sorted_report_items(report.facts))},
        )
    )


def _jurisdiction_occurrences(
    model: ModelXbrl, fact_digests: dict[int, str]
) -> tuple[ParsedJurisdictionOccurrenceV1, ...]:
    from arelle import XmlUtil
    from arelle.ModelInstanceObject import ModelInlineFact
    from arelle.XmlValidateConst import VALID

    occurrences: list[ParsedJurisdictionOccurrenceV1] = []
    document_hashes: dict[str, str] = {}
    for fact in model.facts:
        name = fact.qname
        if name is None or name.localName != "EntityIncorporationStateCountryCode":
            continue
        if len(occurrences) == 4096:
            raise ArelleParserError(
                "JURISDICTION_OCCURRENCE_LIMIT", "too many jurisdiction occurrences"
            )
        filename = fact.modelDocument.filepath
        if filename not in document_hashes:
            document_hashes[filename] = document_content_hash(filename)
        inline = isinstance(fact, ModelInlineFact)
        transform = fact.format if inline else None
        context = fact.context
        occurrences.append(
            ParsedJurisdictionOccurrenceV1(
                concept_namespace=name.namespaceURI,
                concept_local_name="EntityIncorporationStateCountryCode",
                fact_digest=fact_digests.get(fact.objectIndex),
                context_id=fact.contextID,
                document_name=Path(filename).name,
                document_sha256=document_hashes[filename],
                element_path=fact.getroottree().getpath(fact),
                element_id=fact.get("id"),
                raw_lexical=XmlUtil.innerText(
                    fact, ixExclude="html", ixContinuation=inline, strip=False
                ),
                normalized_lexical=fact.value,
                format_lexical=fact.get("format") if inline else None,
                format_namespace=transform.namespaceURI if transform else None,
                format_local_name=transform.localName if transform else None,
                is_nil=fact.isNil,
                is_valid=getattr(fact, "xValid", 0) >= VALID,
                has_non_dimensional_content=bool(
                    context is None
                    or context.nonDimValues("segment")
                    or context.nonDimValues("scenario")
                ),
            )
        )
    return tuple(sorted(occurrences, key=lambda x: (x.document_name, x.element_path)))


def _directory_hash(root: Path) -> str:
    from .resource_hashing import ResourceHashReader

    digest = hashlib.sha256()
    with ResourceHashReader() as reader:
        for path in sorted(
            path
            for path in root.rglob("*")
            if path.is_file()
            and "__pycache__" not in path.relative_to(root).parts
            and path.suffix not in {".pyc", ".pyo"}
        ):
            digest.update(str(path.relative_to(root)).encode("utf-8"))
            digest.update(b"\0")
            reader.update(path, digest.update)
    return digest.hexdigest()


def _validation_plugin_root(profile: "ArelleValidationProfileV1") -> Path:
    assert profile.edgar_plugin_dir and profile.xule_plugin_dir
    semantic_hash = profile.xule_plugin_dir / "semanticHash.py"
    if not semantic_hash.is_file():
        raise ArelleParserError(
            "DQC_PLUGIN_UNAVAILABLE",
            "pinned XULE semantic hash dependency is unavailable",
        )
    cache_key = hashlib.sha256(
        f"{profile.edgar_plugin_sha256}:{profile.xule_plugin_sha256}".encode()
    ).hexdigest()
    with _PLUGIN_ROOT_LOCK:
        cached = _PLUGIN_ROOTS.get(cache_key)
        if cached is not None:
            return cached[1]
        config_root = tempfile.TemporaryDirectory(
            prefix=f"fundamental-arelle-{cache_key[:12]}-"
        )
        plugin_root = Path(config_root.name) / "plugins"
        plugin_root.mkdir()
        (plugin_root / "EDGAR").symlink_to(
            profile.edgar_plugin_dir, target_is_directory=True
        )
        (plugin_root / "xule").symlink_to(
            profile.xule_plugin_dir / "xule", target_is_directory=True
        )
        (plugin_root / "semanticHash.py").symlink_to(semantic_hash)
        (plugin_root / "validate").mkdir()
        (plugin_root / "validate" / "DQC.py").symlink_to(
            profile.xule_plugin_dir / "validate" / "DQC.py"
        )
        _PLUGIN_ROOTS[cache_key] = (config_root, plugin_root)
        return plugin_root


def _close_parser_models(controller: object, manager: object) -> None:
    """Release single-use worker models after extracting every report value."""
    try:
        imported = getattr(controller, "xule_vars", {}).get("importModelManager")
        if imported is not None:
            for model in tuple(imported.loadedModelXbrls):
                imported.close(model)
    finally:
        close = getattr(manager, "close", None)
        if callable(close):
            close()


def _finding_from_log(record: dict[str, Any]) -> ArelleFindingV1 | None:
    level = str(record.get("level", "")).lower()
    level = {"warning-semantic": "warning", "error-semantic": "error"}.get(level, level)
    code = str(record.get("code") or "arelle:unknown")
    if code == "xule:ValidationException":
        message = record.get("message")
        details = message.get("args") if isinstance(message, dict) else None
        trace = details.get("traceback") if isinstance(details, dict) else None
        if isinstance(trace, str) and len(trace) <= 65536:
            try:
                trace = ast.literal_eval(trace)
            except (ValueError, SyntaxError, RecursionError):
                trace = None
        reason = (
            trace[-1].strip()
            if isinstance(trace, list) and trace and isinstance(trace[-1], str)
            else ""
        )
        return ArelleFindingV1(
            code=code,
            severity="error",
            message=reason[:2048]
            or "XULE validation raised an exception without a readable terminal cause",
        )
    if level not in {"error", "critical", "warning", "fatal"}:
        return None
    if code in _NON_BLOCKING_ARELLE_CODES:
        level = "warning"
    message = record.get("message")
    if isinstance(message, dict):
        message_text = str(message.get("text") or code)
    else:
        message_text = str(message or code)
    details = message.get("args") if isinstance(message, dict) else None
    rule_severity = (
        details.get("fundamental_rule_severity") if isinstance(details, dict) else None
    )
    if rule_severity not in {"warning", "error", "critical", "fatal"}:
        rule_severity = None
    effective_date = None
    if re.fullmatch(r"DQC\.US\.[0-9]{4}\.[0-9]+", code) and isinstance(details, dict):
        raw_date = details.get("effectiveDate")
        if raw_date is not None and raw_date not in ("", "None"):
            try:
                if not isinstance(raw_date, str) or not re.fullmatch(
                    r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw_date
                ):
                    raise ValueError("effective date must use the ISO date format")
                effective_date = date.fromisoformat(raw_date)
            except ValueError as error:
                raise ArelleParserError(
                    "DQC_EFFECTIVE_DATE_INVALID",
                    "official DQC diagnostic has a malformed effective date",
                ) from error
    return ArelleFindingV1(
        code=code,
        severity=level,
        message=message_text[:2048],
        rule_severity=rule_severity,
        rule_effective_date=effective_date,
    )


def _unlogged_model_error_findings(
    model_errors: tuple[str, ...], logged_codes: set[str]
) -> tuple[ArelleFindingV1, ...]:
    return tuple(
        ArelleFindingV1(
            code=code,
            severity="warning" if code in _NON_BLOCKING_ARELLE_CODES else "error",
            message=(
                "Arelle reported a known non-blocking Inline XBRL "
                "transformation diagnostic."
                if code in _NON_BLOCKING_ARELLE_CODES
                else "Arelle reported a model error without a corresponding log record."
            ),
        )
        for code in model_errors
        if code not in logged_codes
    )


def _dqc_validation_completed(handler: Any, records: tuple[Any, ...]) -> bool:
    entries = tuple(handler.recordToJson(record) for record in records)
    codes = {str(entry.get("code") or "") for entry in entries}
    if codes & {
        "xule.ValidationIncomplete",
        "xule:ValidationException",
        "arelle:dqcrtException",
    } or any(code.startswith("DQC") and code.endswith(".incomplete") for code in codes):
        return False
    for entry in entries:
        code = str(entry.get("code") or "")
        if code.startswith("DQC"):
            return True
        message = entry.get("message")
        details = message.get("args") if isinstance(message, dict) else None
        if (
            code == "info:profileActivity"
            and isinstance(details, dict)
            and details.get("activity") == "... DQCRT checks"
        ):
            return True
    return False


def _missing_dqc_error(
    profile: ArelleValidationProfileV1,
    source_hash: str,
    namespaces: tuple[str, ...],
    findings: tuple[ArelleFindingV1, ...],
    historical_execution: HistoricalDqcExecution | None = None,
) -> ArelleParserError:
    diagnostic = ArelleValidationFailureV1(
        validation_profile_digest=profile.digest(),
        source_content_hash=source_hash,
        taxonomy_namespaces=tuple(sorted(set(namespaces))),
        findings=tuple(
            sorted(findings, key=lambda item: sha256_digest(item.model_dump()))
        ),
        validation_engines=("sec-efm",),
        validation_evidence=("strict-sec-efm-profile-selected", "dqc-not-completed")
        + (
            tuple(
                f"historical-module-returned:{name}"
                for name in historical_execution.returned_modules
            )
            if historical_execution is not None
            else ()
        ),
    )
    if historical_profile(profile.profile_id) is not None:
        unsupported = historical_execution is not None and bool(
            historical_execution.unsupported_namespaces
        )
        return ArelleParserError(
            "DQC_TAXONOMY_UNSUPPORTED" if unsupported else "DQC_VALIDATION_UNAVAILABLE",
            "official historical DQC does not cover the filing's namespaces"
            if unsupported
            else "official historical DQC modules did not all complete",
            validation_failure=diagnostic,
        )
    years = {
        match.group(1)
        for namespace in namespaces
        if (
            match := re.fullmatch(
                r"http://fasb\.org/us-gaap/(\d{4})(?:-\d{2}-\d{2})?", namespace
            )
        )
    }
    # EDGAR 26.3 loadDqcRules explicitly excludes US GAAP before 2020.
    if (
        profile.efm_release == "26.3"
        and profile.efm_validation_version == "1.26.3"
        and years
        and max(years) < "2020"
    ):
        return ArelleParserError(
            "DQC_TAXONOMY_UNSUPPORTED",
            "pinned EDGAR DQC rules exclude the filing's pre-2020 US GAAP taxonomy",
            validation_failure=diagnostic,
        )
    return ArelleParserError(
        "DQC_VALIDATION_UNAVAILABLE",
        "DQC rules did not complete",
        validation_failure=diagnostic,
    )


def _store_worker_result(result_file: Connection, payload: object) -> None:
    with os.fdopen(os.dup(result_file.fileno()), "w", encoding="utf-8") as output:
        output.seek(0)
        output.truncate()
        json.dump(payload, output)


def parser_worker_import_paths() -> tuple[str, ...]:
    """Use the same parser imports regardless of the API or CLI launcher."""
    config = sysconfig.get_paths()
    return tuple(
        dict.fromkeys(
            str(path.resolve())
            for path in (
                Path(__file__).resolve().parent.parent,
                Path(config["stdlib"]),
                Path(config["platstdlib"]),
                Path(config["stdlib"]) / "lib-dynload",
                Path(config["purelib"]),
                Path(config["platlib"]),
            )
        )
    )


def _parse_worker(
    result_file: Connection,
    filing_path: str,
    profile_data: dict[str, Any],
    taxonomy_version: str,
    taxonomy_cache_dir: str | None,
    expected_source_hash: str | None,
    max_memory_bytes: int,
    slot_directory: str | None,
    max_concurrency: int,
    deadline_at: datetime,
    scratch_directory: str,
) -> None:
    attempted_network = 0
    try:
        sys.path[:] = parser_worker_import_paths()
        tempfile.tempdir = scratch_directory
        parent = multiprocessing.parent_process()
        if parent is None:
            raise ArelleParserError(
                "PARSER_PROCESS_START_FAILED", "parser worker requires its caller"
            )
        threading.Thread(
            target=_watch_parser_parent,
            args=(parent.sentinel, deadline_at, scratch_directory),
            daemon=True,
        ).start()
        # Keep the raw fd through OS teardown, including result serialization.
        _slot_fd = _claim_parser_process_slot(
            Path(slot_directory) if slot_directory else None, max_concurrency
        )
        _apply_worker_memory_limit(max_memory_bytes)
        sys.dont_write_bytecode = True
        import socket

        def block_network(*args: Any, **kwargs: Any) -> None:
            nonlocal attempted_network
            attempted_network += 1
            raise OSError("offline Arelle worker attempted network access")

        setattr(socket.socket, "connect", block_network)
        setattr(socket.socket, "connect_ex", block_network)
        report = _parse_in_process(
            Path(filing_path),
            ArelleValidationProfileV1.model_validate(profile_data),
            taxonomy_version,
            Path(taxonomy_cache_dir) if taxonomy_cache_dir else None,
            expected_source_hash,
        )
        _store_worker_result(
            result_file,
            report.model_copy(
                update={"network_attempt_count": attempted_network}
            ).model_dump(mode="json"),
        )
    except MemoryError:
        _store_worker_result(
            result_file,
            {
                "error": "PARSER_RESOURCE_EXHAUSTED",
                "message": "offline SEC parser exceeded its child memory budget",
                "network_attempt_count": attempted_network,
            },
        )
    except ArelleParserError as error:
        _store_worker_result(
            result_file,
            {
                "error": error.code,
                "message": str(error),
                "network_attempt_count": attempted_network,
                "validation_failure": error.validation_failure.model_dump(mode="json")
                if error.validation_failure is not None
                else None,
            },
        )
    except Exception as error:
        _store_worker_result(
            result_file,
            {
                "error": getattr(error, "code", "XBRL_PARSE_FAILED"),
                "message": str(error),
                "network_attempt_count": attempted_network,
            },
        )


def _parse_in_process(
    filing_path: Path,
    profile: ArelleValidationProfileV1,
    taxonomy_version: str,
    taxonomy_cache_dir: Path | None,
    source_content_hash: str | None,
) -> ArelleParseReportV1:
    if not filing_path.is_file():
        raise ArelleParserError("FILING_BYTES_UNAVAILABLE", str(filing_path))
    actual_source_hash = hashlib.sha256(filing_path.read_bytes()).hexdigest()
    if source_content_hash is not None and source_content_hash != actual_source_hash:
        raise ArelleParserError(
            "SOURCE_HASH_MISMATCH", "parser bytes do not match source manifest"
        )
    try:
        installed_version = version("arelle-release")
    except PackageNotFoundError as error:
        raise ArelleParserError(
            "ARELLE_UNAVAILABLE", "arelle-release==2.47.4 is required"
        ) from error
    if installed_version != profile.arelle_version:
        raise ArelleParserError(
            "ARELLE_VERSION_MISMATCH",
            f"installed Arelle {installed_version} does not match "
            f"{profile.arelle_version}",
        )
    inline_manifest = None
    inline_paths: tuple[Path, ...] = ()
    if filing_path.name.endswith(".ixds.json"):
        try:
            inline_manifest = read_inline_document_input(filing_path)
            inline_paths = inline_manifest.paths(filing_path.parent)
            if any(
                not inline_document_metadata(path.read_bytes())[0]
                for path in inline_paths
            ):
                raise InlineDocumentSetError(
                    "every inline input member must be inline XBRL"
                )
        except (ValueError, OSError) as error:
            raise ArelleParserError(
                "INLINE_DOCUMENT_SET_INVALID", str(error)
            ) from error
    if (
        inline_manifest is not None or filing_path.suffix.lower() in {".htm", ".html"}
    ) and taxonomy_cache_dir is None:
        raise ArelleParserError(
            "TAXONOMY_CACHE_REQUIRED",
            "inline SEC filings require a captured taxonomy cache for offline parsing",
        )

    validation_paths = (
        profile.edgar_plugin_dir,
        profile.xule_plugin_dir,
        profile.dqc_ruleset_path,
        profile.edgar_plugin_sha256,
        profile.xule_plugin_sha256,
        profile.dqc_ruleset_sha256,
    )
    has_validation_resources = all(item is not None for item in validation_paths)
    if (
        any(item is not None for item in validation_paths)
        and not has_validation_resources
    ):
        raise ArelleParserError(
            "VALIDATION_RESOURCES_UNAVAILABLE",
            "validation resources are not fully pinned",
        )
    if profile.validation_mode == "sec-efm-dqc" and not has_validation_resources:
        raise ArelleParserError(
            "VALIDATION_RESOURCES_UNAVAILABLE",
            "SEC validation plugins and DQC rules are required",
        )
    validation_enabled = profile.validation_mode == "sec-efm-dqc"
    if profile.dqc_ruleset_catalog is not None:
        try:
            profile.dqc_ruleset_catalog.verify_files()
        except ValueError as error:
            raise ArelleParserError(
                "VALIDATION_RESOURCE_HASH_MISMATCH", str(error)
            ) from error
    if has_validation_resources:
        assert (
            profile.edgar_plugin_dir
            and profile.xule_plugin_dir
            and profile.dqc_ruleset_path
        )
        actual_hashes = (
            _directory_hash(profile.edgar_plugin_dir),
            _directory_hash(profile.xule_plugin_dir),
            hashlib.sha256(profile.dqc_ruleset_path.read_bytes()).hexdigest()
            if profile.dqc_ruleset_path.is_file()
            else "",
        )
        if actual_hashes != (
            profile.edgar_plugin_sha256,
            profile.xule_plugin_sha256,
            profile.dqc_ruleset_sha256,
        ):
            raise ArelleParserError(
                "VALIDATION_RESOURCE_HASH_MISMATCH",
                "pinned EFM/DQC resource hash does not match",
            )
    if profile.historical_dqc_dir is not None:
        if not profile.historical_dqc_dir.is_dir():
            raise ArelleParserError(
                "VALIDATION_RESOURCES_UNAVAILABLE",
                "historical DQC source is unavailable",
            )
        if _directory_hash(profile.historical_dqc_dir) != profile.historical_dqc_sha256:
            raise ArelleParserError(
                "VALIDATION_RESOURCE_HASH_MISMATCH",
                "historical DQC source hash does not match",
            )
    selected_config_profile = historical_profile(profile.profile_id)
    if selected_config_profile and selected_config_profile.axis_config_sha256:
        config_path = profile.historical_dqc_axis_config
        if config_path is None or not config_path.is_file():
            raise ArelleParserError(
                "VALIDATION_RESOURCES_UNAVAILABLE",
                "historical DQC axis config is unavailable",
            )
        if (
            hashlib.sha256(config_path.read_bytes()).hexdigest()
            != selected_config_profile.axis_config_sha256
        ):
            raise ArelleParserError(
                "VALIDATION_RESOURCE_HASH_MISMATCH",
                "historical DQC axis config hash does not match",
            )

    manager = None
    validation_resources = ExitStack()
    findings: tuple[ArelleFindingV1, ...] = ()
    validation_engines: tuple[str, ...] = ()
    validation_evidence: tuple[str, ...] = ()
    try:
        if validation_enabled:
            from arelle.CntlrCmdLine import CntlrCmdLine, ParserForDynamicPlugins
            from arelle.logging.handlers.LogToXmlHandler import LogToXmlHandler
            from arelle.RuntimeOptions import RuntimeOptions

            controller = CntlrCmdLine(disable_persistent_config=True)
            controller.webCache.workOffline = True
            if taxonomy_cache_dir is not None:
                controller.webCache.cacheDir = str(taxonomy_cache_dir)
            plugin_root = _validation_plugin_root(profile)
            controller._pluginManager._pluginBase = str(plugin_root) + os.sep
            xule_plugin = controller._pluginManager.addPluginModule("xule")
            if xule_plugin is None:
                raise ArelleParserError(
                    "DQC_PLUGIN_UNAVAILABLE", "pinned XULE engine did not load"
                )
            edgar_plugin = controller._pluginManager.addPluginModule("EDGAR/validate")
            if edgar_plugin is None:
                raise ArelleParserError(
                    "EFM_PLUGIN_UNAVAILABLE", "pinned SEC EFM plugin did not load"
                )
            # Cntlr initializes ModelManager before these modules are registered,
            # which caches an empty DisclosureSystem.Types hook list.
            controller._pluginManager.pluginMethodsForClasses.clear()
            controller.preloadedPlugins = {
                "xule": xule_plugin,
                "EDGAR/validate": edgar_plugin,
            }
            # Listing XULE directly registers a second validator alongside EDGAR's.
            plugin_names = ["EDGAR/validate"]
            if inline_manifest is not None:
                import arelle

                inline_plugin = str(
                    Path(arelle.__file__).parent / "plugin/inlineXbrlDocumentSet.py"
                )
                loaded_plugin = controller._pluginManager.addPluginModule(inline_plugin)
                if loaded_plugin is None:
                    raise ArelleParserError(
                        "INLINE_DOCUMENT_SET_INVALID",
                        "pinned Arelle IXDS plugin did not load",
                    )
                controller.preloadedPlugins[inline_plugin] = loaded_plugin
                plugin_names.append(inline_plugin)
                controller._pluginManager.pluginMethodsForClasses.clear()
            diagnostic_evidence: tuple[str, ...] = ()
            if profile.dqc_ruleset_catalog is not None:
                ruleset_plugin = str(Path(__file__).with_name("dqc_ruleset_plugin.py"))
                loaded_plugin = controller._pluginManager.addPluginModule(
                    ruleset_plugin
                )
                if loaded_plugin is None:
                    raise ArelleParserError(
                        "DQC_PLUGIN_UNAVAILABLE",
                        "DQC taxonomy ruleset selection did not load",
                    )
                controller.preloadedPlugins[ruleset_plugin] = loaded_plugin
                plugin_names.append(ruleset_plugin)
                controller._pluginManager.pluginMethodsForClasses.clear()
            if (
                profile.efm_release == "26.3"
                and profile.efm_validation_version == "1.26.3"
            ):
                v18_diagnostics = profile.profile_id == DQC_V18_PROFILE_ID
                diagnostic_plugin = Path(__file__).with_name(
                    "dqc_severity_plugin.py"
                    if v18_diagnostics
                    else "dqc_diagnostic_plugin.py"
                )
                name = str(diagnostic_plugin)
                loaded_plugin = controller._pluginManager.addPluginModule(name)
                if loaded_plugin is None:
                    raise ArelleParserError(
                        "DQC_PLUGIN_UNAVAILABLE", "bound DQC diagnostics did not load"
                    )
                controller.preloadedPlugins[name] = loaded_plugin
                plugin_names.append(name)
                diagnostic_evidence = (
                    (
                        "dqc-rule-severity-preserved-v1:"
                        if v18_diagnostics
                        else "dqc-0090-bound-diagnostics-v2:"
                    )
                    + hashlib.sha256(diagnostic_plugin.read_bytes()).hexdigest(),
                )
                controller._pluginManager.pluginMethodsForClasses.clear()
            if profile.historical_dqc_dir is not None:
                import arelle

                historical_plugin = str(
                    Path(__file__).with_name("historical_dqc_plugin.py")
                )
                logging_plugin = str(
                    Path(arelle.__file__).parent / "plugin/logging/dqcParameters.py"
                )
                for name in (logging_plugin, historical_plugin):
                    loaded_plugin = controller._pluginManager.addPluginModule(name)
                    if loaded_plugin is None:
                        raise ArelleParserError(
                            "DQC_PLUGIN_UNAVAILABLE",
                            "historical DQC adapter did not load",
                        )
                    controller.preloadedPlugins[name] = loaded_plugin
                    plugin_names.append(name)
                controller._pluginManager.pluginMethodsForClasses.clear()
            controller.startLogging(logHandler=LogToXmlHandler(controller))
            v18_constants = None
            if profile.profile_id == DQC_V18_PROFILE_ID:
                v18_constants = plugin_root / "v18-no-precomputed-constants.json"
                v18_constants.write_bytes(b"{}")
                diagnostic_evidence += (DQC_V18_CONSTANTS_MARKER,)
                assert profile.dqc_ruleset_path is not None
                package_marker = validation_resources.enter_context(
                    activate_v18_package(controller.packages, profile.dqc_ruleset_path)
                )
                diagnostic_evidence += (package_marker,)
            options = RuntimeOptions(
                pluginOptions={
                    "xule_rule_set": str(profile.dqc_ruleset_path),
                    "xule_multi": False,
                    "xule_bypass_packages": v18_constants is not None,
                    "xule_cache_size_bytes": 32 * 1024 * 1024,
                    **(
                        {"xule_args_file": str(v18_constants)}
                        if v18_constants is not None
                        else {}
                    ),
                    **(
                        {
                            "fundamental_dqc_ruleset_catalog": profile.dqc_ruleset_catalog.model_dump_json()
                        }
                        if profile.dqc_ruleset_catalog is not None
                        else {}
                    ),
                    **(
                        {
                            "fundamental_historical_dqc_root": str(
                                profile.historical_dqc_dir
                            ),
                            "fundamental_historical_dqc_profile": profile.profile_id,
                            "fundamental_historical_dqc_axis_config": str(
                                profile.historical_dqc_axis_config
                            )
                            if profile.historical_dqc_axis_config is not None
                            else None,
                        }
                        if profile.historical_dqc_dir is not None
                        else {}
                    ),
                },
                entrypointFile=json.dumps(
                    [
                        {
                            "ixds": [{"file": str(path)} for path in inline_paths],
                            "ixdsTarget": "(default)",
                        }
                    ]
                )
                if inline_manifest is not None
                else str(filing_path),
                plugins="|".join(plugin_names),
                validate=True,
                disclosureSystemName=profile.efm_profile,
                workOffline=True,
                cacheDirectory=str(taxonomy_cache_dir)
                if taxonomy_cache_dir is not None
                else None,
                keepOpen=True,
                disablePersistentConfig=True,
                logLevel="DEBUG",
                parameters="dqcRuleFilter=XULE:2000 XULE_RUN_ALL"
                if profile.dqc_ruleset_catalog is not None
                else None,
            )
            for extender in controller.plugins.hooks("CntlrCmdLine.Options"):
                extender(ParserForDynamicPlugins(options))
            controller.postLoggingInit()
            if not controller.run(options):
                raise ArelleParserError(
                    "XBRL_PARSE_FAILED", "Arelle command-line validation failed"
                )
            manager = controller.modelManager
            model = manager.modelXbrl
        else:
            from arelle import Cntlr, ModelManager

            controller = Cntlr.Cntlr(logFileName=None, disable_persistent_config=True)
            manager = ModelManager.initialize(controller)
            controller.modelManager = manager
            if profile.offline and hasattr(controller, "webCache"):
                controller.webCache.workOffline = True
                if taxonomy_cache_dir is not None:
                    if not taxonomy_cache_dir.is_dir():
                        raise ArelleParserError(
                            "TAXONOMY_CACHE_UNAVAILABLE", str(taxonomy_cache_dir)
                        )
                    controller.webCache.cacheDir = str(taxonomy_cache_dir)
            entrypoint = str(filing_path)
            if inline_manifest is not None:
                import arelle
                from arelle.UrlUtil import IXDS_DOC_SEPARATOR, IXDS_SURROGATE

                plugin = str(
                    Path(arelle.__file__).parent / "plugin/inlineXbrlDocumentSet.py"
                )
                if controller._pluginManager.addPluginModule(plugin) is None:
                    raise ArelleParserError(
                        "INLINE_DOCUMENT_SET_INVALID",
                        "pinned Arelle IXDS plugin did not load",
                    )
                controller._pluginManager.pluginMethodsForClasses.clear()
                entrypoint = str(
                    filing_path.parent / IXDS_SURROGATE
                ) + IXDS_DOC_SEPARATOR.join(str(path) for path in inline_paths)
            model = manager.load(entrypoint)
        if model is None:
            raise ArelleParserError("XBRL_PARSE_FAILED", "Arelle returned no model")
        model_errors = tuple(sorted({str(code) for code in model.errors}))
        if validation_enabled:
            disclosure_system = controller.modelManager.disclosureSystem
            if (
                disclosure_system.name
                != "US SEC (Edgar Filing Manual, Strict, all years)"
                or not getattr(disclosure_system, "EFMplugin", False)
            ):
                raise ArelleParserError(
                    "EFM_PROFILE_UNAVAILABLE", "strict SEC EFM profile is not available"
                )
            handler = controller.logHandler
            records = getattr(handler, "logRecordBuffer", ())
            findings = tuple(
                item
                for record in records
                if (item := _finding_from_log(handler.recordToJson(record))) is not None
            )
            logged_codes = {item.code for item in findings}
            findings += _unlogged_model_error_findings(model_errors, logged_codes)
            historical_execution = execution_for(controller)
            dqc_completed = (
                historical_execution is not None and historical_execution.completed
                if profile.historical_dqc_dir is not None
                else _dqc_validation_completed(handler, records)
            )
            if not dqc_completed:
                namespaces = tuple(str(namespace) for namespace in model.namespaceDocs)
                raise _missing_dqc_error(
                    profile,
                    actual_source_hash,
                    namespaces,
                    findings,
                    historical_execution,
                )
            validation_engines = ("sec-efm", "dqc-us")
            selected_binding = getattr(
                controller, "fundamental_dqc_ruleset_binding", None
            )
            if profile.dqc_ruleset_catalog is not None:
                if selected_binding is None:
                    raise ArelleParserError(
                        "DQC_TAXONOMY_RULESET_UNAVAILABLE",
                        "DQC taxonomy selection did not execute",
                    )
                diagnostic_evidence += (
                    "dqc-full-taxonomy-ruleset-v1:"
                    + selected_binding.taxonomy_namespace
                    + ":"
                    + selected_binding.sha256,
                )
            selected_historical = historical_profile(profile.profile_id)
            validation_evidence = (
                "strict-sec-efm-profile-selected",
                selected_historical.completion_marker
                if selected_historical is not None
                else "dqc-dqcrt-checks-completed",
            ) + diagnostic_evidence
        else:
            blocking_model_errors = tuple(
                code for code in model_errors if code not in _NON_BLOCKING_ARELLE_CODES
            )
            if blocking_model_errors:
                raise ArelleParserError(
                    "XBRL_PARSE_FAILED",
                    "Arelle could not load the filing DTS: "
                    + ", ".join(blocking_model_errors),
                )
        facts: list[ParsedXbrlFactV1] = []
        fact_digests: dict[int, str] = {}
        for fact in getattr(model, "facts", ()):
            concept = getattr(getattr(fact, "concept", None), "qname", None)
            context = getattr(fact, "contextID", None)
            if concept is None or context is None:
                continue
            model_context = getattr(fact, "context", None)
            entity_identifier = getattr(model_context, "entityIdentifier", None)
            start_datetime = getattr(model_context, "startDatetime", None)
            end_datetime = getattr(model_context, "endDatetime", None)
            instant_datetime = getattr(model_context, "instantDatetime", None)
            period_end = (
                (end_datetime - timedelta(days=1)).date()
                if end_datetime is not None and start_datetime is not None
                else None
            )
            dimensions: list[tuple[str, str]] = []
            dimension_namespace_uris: list[tuple[str, str | None, str | None]] = []
            for dimension, member in sorted(
                getattr(model_context, "qnameDims", {}).items(),
                key=lambda item: str(item[0]),
            ):
                member_name = getattr(member, "memberQname", None)
                if member_name is not None:
                    member_value = str(member_name)
                    member_namespace_uri = getattr(member_name, "namespaceURI", None)
                else:
                    (
                        member_value,
                        member_namespace_uri,
                    ) = _typed_dimension_member_identity(
                        getattr(member, "typedMember", None)
                    )
                dimensions.append((str(dimension), member_value))
                dimension_namespace_uris.append(
                    (
                        str(dimension),
                        getattr(dimension, "namespaceURI", None),
                        member_namespace_uri,
                    )
                )
            model_unit = getattr(fact, "unit", None)
            measures = getattr(
                model_unit, "measures", ((), ()) if model_unit is not None else None
            )
            unit = (
                "/".join(
                    "*".join(str(measure) for measure in side)
                    for side in measures
                    if side
                )
                if measures is not None
                else None
            )
            facts.append(
                ParsedXbrlFactV1(
                    concept=str(concept),
                    value=str(getattr(fact, "value", "")),
                    namespace_uri=str(concept.namespaceURI),
                    context_id=str(context),
                    unit=unit,
                    decimals=str(getattr(fact, "decimals", "")) or None,
                    entity_scheme=str(entity_identifier[0])
                    if entity_identifier
                    else None,
                    entity_identifier=str(entity_identifier[1])
                    if entity_identifier
                    else None,
                    period_start=start_datetime.date()
                    if start_datetime is not None
                    else None,
                    period_end=period_end,
                    instant=(instant_datetime - timedelta(days=1)).date()
                    if instant_datetime is not None
                    else None,
                    dimensions=tuple(dimensions),
                    dimension_namespace_uris=tuple(dimension_namespace_uris),
                    is_numeric=bool(getattr(fact, "isNumeric", False)),
                    scale=int(getattr(fact, "scale", 0) or 0),
                    consolidation_scope="segmented" if dimensions else "consolidated",
                    security_scope="segmented" if dimensions else "unspecified",
                )
            )
            fact_digests[fact.objectIndex] = sha256_digest(facts[-1])
        statement_structure = extract_statement_structure(
            model, parser_input_hash=actual_source_hash, fact_digests=fact_digests
        )
        jurisdiction_occurrences = _jurisdiction_occurrences(model, fact_digests)
        model_manager, manager = manager, None
        _close_parser_models(controller, model_manager)
        return ArelleParseReportV1(
            filing_path=str(filing_path),
            parser_version=profile.arelle_version,
            taxonomy_version=taxonomy_version,
            validation_profile=profile,
            validation_profile_digest=profile.digest(),
            facts=tuple(facts),
            statement_structure=statement_structure,
            jurisdiction_occurrences=jurisdiction_occurrences,
            findings=findings,
            finding_codes=tuple(sorted({item.code for item in findings})),
            validation_engines=validation_engines,
            validation_evidence=validation_evidence
            + (
                (f"sec-inline-document-set-v1:{inline_manifest.digest}",)
                if inline_manifest is not None
                else ()
            ),
            parsed_at=datetime.now(timezone.utc),
            offline=profile.offline,
            source_content_hash=actual_source_hash,
            taxonomy_cache_hash=_directory_hash(taxonomy_cache_dir)
            if taxonomy_cache_dir
            else None,
        )
    except ArelleParserError:
        raise
    except MemoryError as error:
        raise ArelleParserError(
            "PARSER_RESOURCE_EXHAUSTED",
            "offline SEC parser exceeded its child memory budget",
        ) from error
    except Exception as error:
        raise ArelleParserError(
            "XBRL_PARSE_FAILED", "Arelle failed to parse or validate captured filing"
        ) from error
    finally:
        close = getattr(manager, "close", None)
        try:
            if callable(close):
                close()
        finally:
            validation_resources.close()


def parse_filing_offline(
    filing_path: Path,
    *,
    profile: ArelleValidationProfileV1,
    taxonomy_version: str,
    taxonomy_cache_dir: Path | None = None,
    source_content_hash: str | None = None,
    deadline_at: datetime | None = None,
    resource_policy: ParserResourcePolicy | None = None,
) -> ArelleParseReportV1:
    """Parse and validate captured bytes offline under a hard worker deadline."""
    policy = (resource_policy or ParserResourcePolicy.from_env()).validate()
    if not filing_path.is_file():
        raise ArelleParserError("FILING_BYTES_UNAVAILABLE", str(filing_path))
    if source_content_hash is not None:
        actual = hashlib.sha256(filing_path.read_bytes()).hexdigest()
        if actual != source_content_hash:
            raise ArelleParserError(
                "SOURCE_HASH_MISMATCH", "parser bytes do not match source manifest"
            )
    if deadline_at is None:
        deadline_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    remaining = (deadline_at - datetime.now(timezone.utc)).total_seconds()
    if remaining <= 0:
        raise ArelleParserError(
            "REQUEST_DEADLINE_EXCEEDED",
            "SEC acquisition deadline expired before parsing",
        )
    with (
        _parser_slot(policy.max_concurrency),
        tempfile.TemporaryDirectory(prefix="fundamental-parser-worker-") as scratch,
        tempfile.TemporaryFile() as output,
        Connection(os.dup(output.fileno())) as result_file,
    ):
        ctx = multiprocessing.get_context("spawn")
        process = ctx.Process(
            target=_parse_worker,
            args=(
                result_file,
                str(filing_path),
                profile.model_dump(mode="json"),
                taxonomy_version,
                str(taxonomy_cache_dir) if taxonomy_cache_dir else None,
                source_content_hash,
                policy.max_memory_bytes,
                str(policy.slot_directory) if policy.slot_directory else None,
                policy.max_concurrency,
                deadline_at,
                scratch,
            ),
            daemon=True,
        )
        try:
            process.start()
        except OSError as error:
            raise ArelleParserError(
                "PARSER_PROCESS_START_FAILED",
                "offline SEC parser worker could not start",
            ) from error
        monotonic_deadline = time.monotonic() + remaining
        try:
            while process.is_alive():
                remaining = monotonic_deadline - time.monotonic()
                if remaining <= 0:
                    raise ArelleParserError(
                        "REQUEST_DEADLINE_EXCEEDED",
                        "offline SEC parser exceeded the acquisition deadline",
                    )
                process.join(timeout=min(0.1, remaining))
            if process.exitcode == _PARSER_DEADLINE_EXIT:
                raise ArelleParserError(
                    "REQUEST_DEADLINE_EXCEEDED",
                    "offline SEC parser exceeded the acquisition deadline",
                )
            if process.exitcode in {-signal.SIGKILL, -signal.SIGSEGV, -signal.SIGXCPU}:
                raise ArelleParserError(
                    "PARSER_RESOURCE_EXHAUSTED",
                    "offline SEC parser exceeded its child resource budget",
                )
            if process.exitcode != 0:
                raise ArelleParserError(
                    "XBRL_PARSE_FAILED", "offline SEC parser exited without a result"
                )
            try:
                output.seek(0)
                result = json.load(output)
                if not isinstance(result, dict):
                    raise ValueError("parser result must be an object")
            except (OSError, ValueError) as error:
                raise ArelleParserError(
                    "XBRL_PARSE_FAILED", "offline SEC parser result is unavailable"
                ) from error
        finally:
            if process.is_alive():
                process.terminate()
                process.join(timeout=0.2)
                if process.is_alive() and hasattr(process, "kill"):
                    process.kill()
                    process.join(timeout=0.2)
    if result.get("network_attempt_count", 0) != 0:
        raise ArelleParserError(
            "OFFLINE_NETWORK_ATTEMPT",
            "offline Arelle worker attempted network access",
        )
    if "error" in result:
        raise ArelleParserError(
            str(result["error"]),
            str(result.get("message", "Arelle parse failed")),
            validation_failure=ArelleValidationFailureV1.model_validate(
                result["validation_failure"]
            )
            if result.get("validation_failure") is not None
            else None,
        )
    return ArelleParseReportV1.model_validate(result)
