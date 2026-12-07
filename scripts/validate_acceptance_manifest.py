#!/usr/bin/env python3
"""Validate the machine-readable runtime tuple used for issue acceptance."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SENSITIVE_KEY_RE = re.compile(
    r"(?:secret|token|password|api[_-]?key|private[_-]?key)", re.IGNORECASE
)
STATUSES = {"WIP", "BLOCKED", "VERIFIED"}
CHECK_STATUSES = {"pass", "fail", "not_run"}
VALUATION_FLOW_PROFILE = "persistent-valuation-flow-v1"
HEALTH_METRICS_PROFILE = "published-health-metrics-v1"
ANNUAL_ADMISSION_PROFILE = "automatic-annual-admission-v1"
EQUITY_RECONCILIATION_PROFILE = "statement-equity-reconciliation-v1"
CASH_RECONCILIATION_PROFILE = "statement-cash-reconciliation-v1"
DIRECT_REVENUE_PROFILE = "statement-direct-revenue-v1"
ORIGINAL_JURISDICTION_PROFILE = "same-original-jurisdiction-v1"
PROVIDER_BASELINE_PROFILE = "annual-provider-baseline-v1"
CASH_CONTINUATIONS_PROFILE = "statement-cash-continuations-v1"
CASH_CONTINUATIONS_CHECKS = {
    "retained_before_results",
    "independent_source_freeze",
    "original_decimal_oracle",
    "logical_membership_and_refusals",
    "source_integrity_and_balanced_tamper",
    "installed_publications",
    "retained_cash_equity_controls",
    "required_input_comparator",
    "mapping_and_release_reproduction",
    "deterministic_repeat",
    "immutable_read",
    "guard_controls",
    "historical_replay",
    "old_publication_read",
    "restart_restore",
    "downstream_contract",
    "source_identity",
    "cost_and_uncertainty",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}
PROVIDER_BASELINE_CHECKS = {
    "cohort_freeze",
    "all_sixteen_results",
    "source_oracle",
    "comparator_controls",
    "installed_publications",
    "deterministic_repeat",
    "immutable_read",
    "guard_controls",
    "cost_and_uncertainty",
    "followup_priority",
    "source_identity",
    "owner_consumer_replay",
    "tool_tests",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "review",
}
ORIGINAL_JURISDICTION_CHECKS = {
    "original_refusal",
    "source_oracle",
    "installed_classification",
    "header_and_non_gm_controls",
    "scope_conflict_and_transform_refusals",
    "source_tamper",
    "consumer_contracts",
    "deterministic_repeat",
    "historical_replay",
    "immutable_read",
    "required_input_comparator",
    "source_identity",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "full_service_suite",
    "service_acceptance",
    "review",
}
DIRECT_REVENUE_CHECKS = {
    "original_revenue_refusal",
    "original_decimal_oracle",
    "source_identity",
    "strict_validation",
    "empty_store_publication",
    "direct_representation_holdout",
    "retained_income_cash_equity_controls",
    "complete_revenue_source_and_refusals",
    "required_input_comparator",
    "mapping_and_machine_authority",
    "release_canary_and_challenger",
    "immutable_historical_evidence",
    "deterministic_repeat",
    "immutable_read",
    "historical_replay",
    "restart_restore",
    "downstream_contract",
    "cost_and_uncertainty",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}
CASH_RECONCILIATION_CHECKS = {
    "original_decimal_oracle",
    "source_identity",
    "strict_validation",
    "empty_store_publication",
    "unseen_issuer_or_year_holdout",
    "apple_microsoft_controls",
    "cash_scope_and_refusals",
    "required_input_comparator",
    "mapping_and_machine_authority",
    "release_canary_and_challenger",
    "immutable_historical_evidence",
    "deterministic_repeat",
    "immutable_read",
    "historical_replay",
    "restart_restore",
    "downstream_contract",
    "cost_and_uncertainty",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}
EQUITY_RECONCILIATION_CHECKS = {
    "original_decimal_oracle",
    "source_identity",
    "strict_validation",
    "seen_publications",
    "unseen_issuer_or_year_holdout",
    "apple_microsoft_controls",
    "equity_scope_and_refusals",
    "mapping_and_machine_authority",
    "release_canary",
    "immutable_historical_evidence",
    "deterministic_repeat",
    "immutable_read",
    "historical_replay",
    "downstream_contract",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}
ANNUAL_ADMISSION_CHECKS = {
    "empty_store_publication",
    "new_year_holdout",
    "unseen_issuer_holdout",
    "original_decimal_oracle",
    "source_identity",
    "strict_validation",
    "mapping_and_machine_authority",
    "release_canary_and_challenger",
    "refusals_and_missing_states",
    "transient_retry",
    "deterministic_repeat",
    "restart_restore",
    "immutable_read",
    "historical_replay",
    "cost_and_uncertainty",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}
HEALTH_METRICS_CHECKS = {
    "original_oracle",
    "health_formulas",
    "rejection_states",
    "publication_persistence",
    "replay",
    "immutable_read",
    "service_acceptance",
    "downstream_contract",
    "restart_restore",
    "deterministic_repeat",
    "architecture",
    "ruff",
    "types",
    "diff",
    "review",
    "full_service_suite",
}
VALUATION_FLOW_CHECKS = {
    "source_acquisition",
    "source_reuse",
    "snapshot_persistence",
    "mapping",
    "preparation",
    "forecast",
    "calculation",
    "artifact_retrieval",
    "restart_restore",
    "deterministic_repeat",
    "failure_retention",
    "concurrent_deduplication",
    "architecture",
    "ruff",
    "types",
    "diff",
    "service_acceptance",
    "full_flow_repeat",
    "review",
}


def acceptance_metadata_path(path: str, issue: int) -> bool:
    if issue == 361:
        return (
            bool(
                re.fullmatch(
                    r"docs/acceptance/issue-361-[a-zA-Z0-9_./-]+\.(?:md|json|json\.gz)",
                    path,
                )
            )
            and ".." not in Path(path).parts
        )
    return path in {
        f"docs/acceptance/issue-{issue}-runtime.json",
        f"docs/acceptance/issue-{issue}-acceptance.md",
    } or bool(re.fullmatch(rf"docs/acceptance/issue-{issue}-progress-.+\.md", path))


def _digest(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        errors.append(f"{path} must be a 64-character lowercase SHA-256")


def _compose_context(context: dict[str, Any], path: str, errors: list[str]) -> None:
    _string(context.get("compose_project"), f"{path}.compose_project", errors)
    for key in ("compose_files", "env_files"):
        values = context.get(key)
        if not isinstance(values, list) or not values:
            errors.append(f"{path}.{key} must be a non-empty ordered list")
            continue
        for index, value in enumerate(values):
            item = f"{path}.{key}[{index}]"
            if key == "env_files":
                if not isinstance(value, dict):
                    errors.append(f"{item} must be an object")
                    continue
                _string(value.get("path"), f"{item}.path", errors)
                _digest(value.get("sha256"), f"{item}.sha256", errors)
            else:
                _string(value, item, errors)


def _service_evidence(service: dict[str, Any], errors: list[str]) -> None:
    prefix = "runtime.fundamental"
    if service.get("published_host") not in {"127.0.0.1", "0.0.0.0", "[::1]", "[::]"}:
        errors.append(f"{prefix}.published_host must record the local Docker binding")
    env_files = service.get("env_files")
    if not isinstance(env_files, list) or not env_files:
        errors.append(f"{prefix}.env_files must be a non-empty ordered list")
    else:
        paths = []
        for index, entry in enumerate(env_files):
            path = f"{prefix}.env_files[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{path} must be an object")
                continue
            paths.append(_string(entry.get("path"), f"{path}.path", errors))
            _digest(entry.get("sha256"), f"{path}.sha256", errors)
        if len(paths) != len(set(paths)):
            errors.append(f"{prefix}.env_files contains duplicate paths")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", str(service.get("image_id", ""))):
        errors.append(f"{prefix}.image_id must pin a Docker image SHA-256")
    source = service.get("source")
    if not isinstance(source, dict):
        errors.append(f"{prefix}.source must be an object")
    else:
        # This scope checks the installed Fundamental Python package against Git.
        for key, expected in {
            "repository_path": "fundamental-service/src/fundamental_service",
            "container_path": "/app/src/fundamental_service",
        }.items():
            if source.get(key) != expected:
                errors.append(f"{prefix}.source.{key} must be {expected}")
        _digest(source.get("sha256"), f"{prefix}.source.sha256", errors)
        _positive_int(source.get("file_count"), f"{prefix}.source.file_count", errors)
    pins = service.get("runtime_pins")
    if not isinstance(pins, dict) or set(pins) != {
        "python",
        "arelle-release",
        "pydantic",
    }:
        errors.append(
            f"{prefix}.runtime_pins must pin python, arelle-release and pydantic"
        )
    else:
        for name, value in pins.items():
            _string(value, f"{prefix}.runtime_pins.{name}", errors)
    dependencies = service.get("dependencies")
    if not isinstance(dependencies, list) or not dependencies:
        errors.append(f"{prefix}.dependencies must list required healthy services")
    else:
        for index, dependency in enumerate(dependencies):
            path = f"{prefix}.dependencies[{index}]"
            if not isinstance(dependency, dict):
                errors.append(f"{path} must be an object")
                continue
            _string(dependency.get("service"), f"{path}.service", errors)
            if "compose" in dependency:
                if not isinstance(dependency["compose"], dict):
                    errors.append(f"{path}.compose must be an object")
                else:
                    _compose_context(dependency["compose"], f"{path}.compose", errors)
            if dependency.get("published_host") not in {
                "127.0.0.1",
                "0.0.0.0",
                "[::1]",
                "[::]",
            }:
                errors.append(
                    f"{path}.published_host must record the local Docker binding"
                )
            for key in ("container_port", "published_port"):
                _positive_int(dependency.get(key), f"{path}.{key}", errors)
    ownership = service.get("resource_ownership", {})
    if not isinstance(ownership, dict) or set(ownership) - {"networks", "volumes"}:
        errors.append(f"{prefix}.resource_ownership must contain networks/volumes")
        ownership = {}
    for key in ("networks", "volumes"):
        values = service.get(key)
        declared = ownership.get(key, {})
        if not isinstance(declared, dict):
            errors.append(f"{prefix}.resource_ownership.{key} must be an object")
            declared = {}
        if (
            not isinstance(values, list)
            or not values
            or any(not isinstance(value, str) or not value for value in values)
        ):
            errors.append(f"{prefix}.{key} must list resource names")
            continue
        if set(declared) - set(values):
            errors.append(f"{prefix}.resource_ownership.{key} has unlisted resources")
        for value in values:
            record = declared.get(value)
            if record is None:
                if not value.startswith(str(service.get("compose_project")) + "_"):
                    errors.append(
                        f"{prefix}.{key} must list project-owned resource names"
                    )
                continue
            path = f"{prefix}.resource_ownership.{key}.{value}"
            if not isinstance(record, dict) or set(record) != {
                "owner_project",
                "inspect_identity",
            }:
                errors.append(f"{path} must record owner_project and inspect_identity")
                continue
            if record["owner_project"] is not None:
                _string(record["owner_project"], f"{path}.owner_project", errors)
            identity = record["inspect_identity"]
            fields = {"Id"} if key == "networks" else {"CreatedAt", "Driver", "Scope"}
            if not isinstance(identity, dict) or set(identity) != fields:
                errors.append(f"{path}.inspect_identity must pin {sorted(fields)}")
            else:
                for field, field_value in identity.items():
                    _string(field_value, f"{path}.inspect_identity.{field}", errors)


def _required(mapping: dict[str, Any], key: str, path: str, errors: list[str]) -> Any:
    if key not in mapping:
        errors.append(f"missing {path}.{key}")
        return None
    return mapping[key]


def _string(value: Any, path: str, errors: list[str]) -> str | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path} must be a non-empty string")
        return None
    return value


def _positive_int(value: Any, path: str, errors: list[str]) -> int | None:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        errors.append(f"{path} must be a positive integer")
        return None
    return value


def _sensitive_keys(value: Any, path: str = "manifest") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if SENSITIVE_KEY_RE.search(str(key)):
                found.append(child_path)
            found.extend(_sensitive_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_sensitive_keys(child, f"{path}[{index}]"))
    return found


def _validate_service(
    runtime: dict[str, Any], name: str, errors: list[str], *, service_only: bool = False
) -> dict[str, Any] | None:
    service = _required(runtime, name, "runtime", errors)
    if not isinstance(service, dict):
        errors.append(f"runtime.{name} must be an object")
        return None

    compose_project = _string(
        _required(service, "compose_project", f"runtime.{name}", errors),
        f"runtime.{name}.compose_project",
        errors,
    )
    env_file = (
        None
        if service_only
        else _string(
            _required(service, "env_file", f"runtime.{name}", errors),
            f"runtime.{name}.env_file",
            errors,
        )
    )
    env_file_sha256 = (
        None
        if service_only
        else _string(
            _required(service, "env_file_sha256", f"runtime.{name}", errors),
            f"runtime.{name}.env_file_sha256",
            errors,
        )
    )
    if env_file_sha256 is not None and not SHA256_RE.fullmatch(env_file_sha256):
        errors.append(
            f"runtime.{name}.env_file_sha256 must be a 64-character lowercase SHA-256"
        )
    service_name = _string(
        _required(service, "service", f"runtime.{name}", errors),
        f"runtime.{name}.service",
        errors,
    )
    url = _string(
        _required(service, "url", f"runtime.{name}", errors),
        f"runtime.{name}.url",
        errors,
    )
    container_port = _positive_int(
        _required(service, "container_port", f"runtime.{name}", errors),
        f"runtime.{name}.container_port",
        errors,
    )
    published_port = _positive_int(
        _required(service, "published_port", f"runtime.{name}", errors),
        f"runtime.{name}.published_port",
        errors,
    )
    compose_files = _required(service, "compose_files", f"runtime.{name}", errors)
    if not isinstance(compose_files, list) or not compose_files:
        errors.append(f"runtime.{name}.compose_files must be a non-empty list")
        compose_files = []
    else:
        for index, compose_file in enumerate(compose_files):
            _string(compose_file, f"runtime.{name}.compose_files[{index}]", errors)

    if url is not None:
        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError:
            errors.append(f"runtime.{name}.url must be a valid HTTP URL")
            parsed = urlsplit("")
            port = None
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            errors.append(f"runtime.{name}.url must be an HTTP URL with a hostname")
        elif port != published_port:
            errors.append(
                f"runtime.{name}.url port {port} does not match "
                f"published_port {published_port}"
            )

        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            errors.append(
                f"runtime.{name}.url cannot contain credentials, query or fragment"
            )
        if service_only and (
            parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.path not in {"", "/"}
        ):
            errors.append(f"runtime.{name}.url must use the local service root")

    if service_only:
        _service_evidence(service, errors)

    return {
        "compose_project": compose_project,
        "env_file": env_file,
        "env_file_sha256": env_file_sha256,
        "service": service_name,
        "url": url,
        "container_port": container_port,
        "published_port": published_port,
        "compose_files": compose_files,
    }


def validate_manifest(
    manifest: dict[str, Any],
    *,
    expected_commit: str | None = None,
    expected_issue: int | None = None,
    require_sec_identity: bool = False,
) -> list[str]:
    errors: list[str] = []
    service_only = manifest.get("schema_version") == 2
    if (
        manifest.get("issue") in (602, 612, 613, 621, 622, 625, 639)
        and not service_only
    ):
        errors.append(
            f"issue {manifest.get('issue')} requires acceptance schema_version=2"
        )
    if manifest.get("schema_version") not in {1, 2}:
        errors.append("schema_version must be 1 or 2")
    if service_only and manifest.get("acceptance_scope") != "fundamental-service":
        errors.append("schema_version 2 requires acceptance_scope=fundamental-service")
    profile_issue = manifest.get("issue")
    expected_profile = {
        496: HEALTH_METRICS_PROFILE,
        602: ANNUAL_ADMISSION_PROFILE,
        612: CASH_RECONCILIATION_PROFILE,
        613: EQUITY_RECONCILIATION_PROFILE,
        622: DIRECT_REVENUE_PROFILE,
        621: ORIGINAL_JURISDICTION_PROFILE,
        625: PROVIDER_BASELINE_PROFILE,
        639: CASH_CONTINUATIONS_PROFILE,
    }.get(
        profile_issue if isinstance(profile_issue, int) else 0,
        VALUATION_FLOW_PROFILE,
    )
    if service_only and manifest.get("acceptance_profile") != expected_profile:
        errors.append(
            f"schema_version 2 requires acceptance_profile={expected_profile}"
        )
    if profile_issue == 612 and manifest.get("sec_identity_required") is not True:
        errors.append(
            "cash source-producing acceptance requires sec_identity_required=true"
        )
    if (
        profile_issue in (621, 622, 625, 639)
        and manifest.get("sec_identity_required") is not True
    ):
        errors.append(
            {
                621: "same-original jurisdiction",
                622: "direct revenue",
                625: "provider baseline",
                639: "cash continuation",
            }[profile_issue]
            + " source-producing acceptance requires sec_identity_required=true"
        )
    if not service_only and "acceptance_scope" in manifest:
        errors.append("schema_version 1 retains the app and browser acceptance scope")

    issue = manifest.get("issue")
    if not isinstance(issue, int) or isinstance(issue, bool) or issue <= 0:
        errors.append("issue must be a positive integer")
    elif expected_issue is not None and issue != expected_issue:
        errors.append(f"issue {issue} does not match expected issue {expected_issue}")

    status = manifest.get("status")
    if status not in STATUSES:
        errors.append(f"status must be one of {sorted(STATUSES)}")

    _string(manifest.get("branch"), "branch", errors)
    commit = _string(manifest.get("commit"), "commit", errors)
    if commit is not None and not COMMIT_RE.fullmatch(commit):
        errors.append("commit must be a full 40-character lowercase SHA")
    if expected_commit is not None and commit != expected_commit:
        errors.append(
            f"commit {commit} does not match expected commit {expected_commit}"
        )

    runtime = manifest.get("runtime")
    if not isinstance(runtime, dict):
        errors.append("runtime must be an object")
        runtime = {}
    _string(runtime.get("worktree"), "runtime.worktree", errors)
    if service_only:
        if "app" in runtime or "browser_session" in runtime:
            errors.append(
                "fundamental-service scope cannot contain app or browser_session"
            )
    else:
        _string(runtime.get("browser_session"), "runtime.browser_session", errors)
        _validate_service(runtime, "app", errors)
    fundamental = _validate_service(
        runtime, "fundamental", errors, service_only=service_only
    )

    allowed_untracked = runtime.get("allowed_untracked_paths", [])
    if not isinstance(allowed_untracked, list) or any(
        not isinstance(item, str) or not item.strip() for item in allowed_untracked
    ):
        errors.append("runtime.allowed_untracked_paths must be a list of strings")

    readiness = manifest.get("readiness")
    if not isinstance(readiness, dict):
        errors.append("readiness must be an object")
        readiness = {}
    readiness_status = readiness.get("status")
    if readiness_status not in {"ready", "not_ready", "not_run"}:
        errors.append("readiness.status must be ready, not_ready, or not_run")
    capabilities = readiness.get("capabilities", {})
    if not isinstance(capabilities, dict):
        errors.append("readiness.capabilities must be an object")
        capabilities = {}

    sec_required = (
        bool(manifest.get("sec_identity_required"))
        or require_sec_identity
        or expected_profile
        in {
            ANNUAL_ADMISSION_PROFILE,
            CASH_RECONCILIATION_PROFILE,
            EQUITY_RECONCILIATION_PROFILE,
        }
    )
    if sec_required:
        if not isinstance(fundamental, dict) or not any(
            str(path).endswith("docker-compose.issue312-sec-ingestion.yml")
            for path in fundamental.get("compose_files", [])
        ):
            errors.append(
                "SEC-backed acceptance requires docker-compose.issue312-sec-ingestion.yml"
            )
        if capabilities.get("identity_resolution_configured") is not True:
            errors.append(
                "SEC-backed acceptance requires readiness capability "
                "identity_resolution_configured=true"
            )

    checks = manifest.get("checks")
    if not isinstance(checks, list):
        errors.append("checks must be a list")
        checks = []
    for index, check in enumerate(checks):
        path = f"checks[{index}]"
        if not isinstance(check, dict):
            errors.append(f"{path} must be an object")
            continue
        _string(check.get("name"), f"{path}.name", errors)
        check_status = check.get("status")
        if check_status not in CHECK_STATUSES:
            errors.append(f"{path}.status must be one of {sorted(CHECK_STATUSES)}")
        _string(check.get("command"), f"{path}.command", errors)
        if service_only and check_status == "pass":
            if check.get("commit") != commit:
                errors.append(f"{path}.commit must match the tested manifest commit")
            for key in ("input_digest", "output_digest"):
                _digest(check.get(key), f"{path}.{key}", errors)
            exit_code = check.get("exit_code")
            if (
                not isinstance(exit_code, int)
                or isinstance(exit_code, bool)
                or exit_code != 0
            ):
                errors.append(f"{path}.exit_code must be 0 for a passing check")

    if service_only:
        names = [check.get("name") for check in checks if isinstance(check, dict)]
        if len(names) != len(set(str(name) for name in names)):
            errors.append("checks must have unique names")
        check_label, required_checks = {
            HEALTH_METRICS_PROFILE: ("published health metrics", HEALTH_METRICS_CHECKS),
            ANNUAL_ADMISSION_PROFILE: (
                "automatic annual admission",
                ANNUAL_ADMISSION_CHECKS,
            ),
            EQUITY_RECONCILIATION_PROFILE: (
                "statement equity reconciliation",
                EQUITY_RECONCILIATION_CHECKS,
            ),
            CASH_RECONCILIATION_PROFILE: (
                "statement cash reconciliation",
                CASH_RECONCILIATION_CHECKS,
            ),
            DIRECT_REVENUE_PROFILE: (
                "statement direct revenue",
                DIRECT_REVENUE_CHECKS,
            ),
            ORIGINAL_JURISDICTION_PROFILE: (
                "same-original jurisdiction",
                ORIGINAL_JURISDICTION_CHECKS,
            ),
            PROVIDER_BASELINE_PROFILE: (
                "annual provider baseline",
                PROVIDER_BASELINE_CHECKS,
            ),
            CASH_CONTINUATIONS_PROFILE: (
                "statement cash continuations",
                CASH_CONTINUATIONS_CHECKS,
            ),
            VALUATION_FLOW_PROFILE: (
                "persistent valuation flow",
                VALUATION_FLOW_CHECKS,
            ),
        }[expected_profile]
        missing = required_checks - set(str(name) for name in names)
        if missing:
            errors.append(f"missing {check_label} checks: {', '.join(sorted(missing))}")

    blockers = manifest.get("blockers", [])
    if not isinstance(blockers, list) or any(
        not isinstance(item, str) or not item.strip() for item in blockers
    ):
        errors.append("blockers must be a list of strings")
        blockers = []
    _string(manifest.get("next_step"), "next_step", errors)

    if status == "VERIFIED":
        if blockers:
            errors.append("VERIFIED manifest cannot contain blockers")
        if any(
            check.get("status") != "pass" for check in checks if isinstance(check, dict)
        ):
            errors.append("VERIFIED manifest requires every check to have status=pass")
        if readiness_status != "ready":
            errors.append("VERIFIED manifest requires readiness.status=ready")

    for path in _sensitive_keys(manifest):
        errors.append(f"sensitive field is not allowed in acceptance manifest: {path}")

    return errors


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read manifest {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise TypeError("manifest root must be an object")
    return value


def emit_preflight_env(manifest: dict[str, Any]) -> None:
    if manifest.get("schema_version") == 2:
        print("ACCEPTANCE_SCOPE\tfundamental-service")
        return
    runtime = manifest["runtime"]
    app = runtime["app"]
    fundamental = runtime["fundamental"]
    values = {
        "EXPECTED_WORKTREE": runtime["worktree"],
        "EXPECTED_ISSUE": str(manifest["issue"]),
        "EXPECTED_BRANCH": manifest["branch"],
        "EXPECTED_COMMIT": manifest["commit"],
        "APP_COMPOSE_PROJECT": app["compose_project"],
        "APP_COMPOSE_FILES": ":".join(app["compose_files"]),
        "APP_ENV_FILE": app["env_file"],
        "APP_ENV_FILE_SHA256": app["env_file_sha256"],
        "APP_URL": app["url"],
        "APP_EXPECTED_PORT": str(app["published_port"]),
        "APP_SERVICE": app["service"],
        "APP_CONTAINER_PORT": str(app["container_port"]),
        "FUNDAMENTAL_COMPOSE_PROJECT": fundamental["compose_project"],
        "FUNDAMENTAL_COMPOSE_FILES": ":".join(fundamental["compose_files"]),
        "FUNDAMENTAL_ENV_FILE": fundamental["env_file"],
        "FUNDAMENTAL_ENV_FILE_SHA256": fundamental["env_file_sha256"],
        "FUNDAMENTAL_URL": fundamental["url"],
        "FUNDAMENTAL_EXPECTED_PORT": str(fundamental["published_port"]),
        "FUNDAMENTAL_SERVICE": fundamental["service"],
        "FUNDAMENTAL_CONTAINER_PORT": str(fundamental["container_port"]),
        "REQUIRE_SEC_IDENTITY_RESOLUTION": "1"
        if manifest.get("sec_identity_required")
        else "0",
        "ALLOWED_UNTRACKED_PATHS": ":".join(runtime.get("allowed_untracked_paths", [])),
    }
    for key, value in values.items():
        print(f"{key}\t{value}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--expected-commit")
    parser.add_argument("--expected-issue", type=int)
    parser.add_argument("--require-sec-identity", action="store_true")
    parser.add_argument("--emit-preflight-env", action="store_true")
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest(args.path)
    except (TypeError, ValueError) as exc:
        print(f"acceptance manifest: FAIL: {exc}", file=sys.stderr)
        return 1

    errors = validate_manifest(
        manifest,
        expected_commit=args.expected_commit,
        expected_issue=args.expected_issue,
        require_sec_identity=args.require_sec_identity,
    )
    if errors:
        for error in errors:
            print(f"acceptance manifest: FAIL: {error}", file=sys.stderr)
        return 1

    if args.emit_preflight_env:
        emit_preflight_env(manifest)
    else:
        print(
            f"acceptance manifest: PASS issue={manifest['issue']} "
            f"status={manifest['status']} commit={manifest['commit']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
