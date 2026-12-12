"""Verify retained issue #507 evidence without parser or network work."""

from __future__ import annotations

import argparse
import contextlib
import gzip
import io
import json
import lzma
import re
import shutil
import socket
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, NoReturn
from urllib.request import urlopen as stdlib_urlopen

from fundamental_service import arelle_parser
from fundamental_service.serialization import canonical_bytes
import reproduce_source_coverage as source_coverage
from reproduce_source_coverage import original_inventory
from issue_507_dts_evidence_core import (
    CASES,
    ORACLE_FACTS,
    EXPECTED_CACHE_SHA256,
    EXPECTED_PROFILE_DIGEST,
    PRIOR_EVIDENCE,
    SOURCE_ROOT,
    ArelleParseReportV1,
    _build_profile,
    _cache_summary,
    _capture_entries,
    _direct_import_pins,
    _dts_dependency_closure,
    _expected_runtime_identity,
    _load_resource_pins,
    _sha256,
    _source_case,
    _validation_summary,
    _verify_report_identity,
)
from issue_507_dts_fact_identity import _fact_comparison, _verify_oracle_facts
from issue_507_dts_fact_values import _standard_value_comparison
from issue_507_dts_classification import (
    first_unproven_judgment,
    parser_coverage_status,
)
from issue_507_dts_source_inventory import (
    source_fact_inventory as _source_fact_inventory,
)


def _sha256_files(root: Path) -> dict[str, tuple[str, int, int]]:
    return {
        path.relative_to(root).as_posix(): (
            _sha256(path.read_bytes()),
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _resource_stat(root: Path) -> dict[str, tuple[str, int, int]]:
    return {
        path.relative_to(root).as_posix(): (
            _sha256(path.read_bytes()),
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _assert_evidence_tree_has_no_symlinks(evidence_dir: Path) -> None:
    if evidence_dir.is_symlink():
        raise ValueError("retained evidence root is a symlink")
    root = evidence_dir.resolve(strict=True)
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(
                f"retained evidence contains a symlink: {path.relative_to(root)}"
            )
        try:
            path.resolve(strict=True).relative_to(root)
        except ValueError as error:
            raise ValueError("retained evidence path escapes its bundle") from error


def _resource_inventory_path(evidence_dir: Path, filename: Any) -> Path:
    if filename != "resource-pins.json.gz":
        raise ValueError(
            "retained resource inventory path differs from its canonical filename"
        )
    root = evidence_dir.resolve(strict=True)
    path = (root / filename).resolve(strict=True)
    try:
        path.relative_to(root)
    except ValueError as error:
        raise ValueError(
            "retained resource inventory path escapes its bundle"
        ) from error
    if not path.is_file():
        raise ValueError("retained resource inventory is not a regular file")
    return path


def _write_bundle_manifest(evidence_dir: Path) -> str:
    """Create a manifest only when producing a new or disposable test bundle."""
    raw = canonical_bytes(_bundle_manifest(evidence_dir)) + b"\n"
    (evidence_dir / "integrity-manifest.json").write_bytes(raw)
    return _sha256(raw)


def _bundle_manifest(evidence_dir: Path) -> dict[str, Any]:
    required = {"results.json.xz", "resource-pins.json.gz"}
    allowed_reports = {
        f"reports/{case['accession']}.parser-report.json.xz" for case in CASES
    }
    reports = {
        path.relative_to(evidence_dir).as_posix()
        for path in (evidence_dir / "reports").rglob("*")
        if path.is_file()
    }
    if not reports <= allowed_reports:
        raise ValueError("retained manifest contains an out-of-cohort report")
    files = {}
    for name in sorted(required | reports):
        path = evidence_dir / name
        if not path.is_file():
            raise ValueError(f"retained manifest file is missing: {name}")
        raw = path.read_bytes()
        files[name] = {"sha256": _sha256(raw), "bytes": len(raw)}
    return {"schema": "fundamental.issue-507-evidence-integrity.v1", "files": files}


def _verify_bundle_manifest(evidence_dir: Path, expected_sha256: str | None) -> str:
    if not isinstance(expected_sha256, str) or not re.fullmatch(
        r"[0-9a-f]{64}", expected_sha256
    ):
        raise ValueError("replay requires the caller-pinned bundle manifest SHA-256")
    raw = (evidence_dir / "integrity-manifest.json").read_bytes()
    if _sha256(raw) != expected_sha256:
        raise ValueError("retained bundle manifest differs from the caller pin")
    if json.loads(raw) != _bundle_manifest(evidence_dir):
        raise ValueError(
            "retained evidence bytes differ from the pinned bundle manifest"
        )
    return expected_sha256


def _verify_gzip_blob(
    compressed_bytes: bytes,
    *,
    expected_gzip_sha256: str,
    expected_raw_sha256: str,
) -> bytes:
    if _sha256(compressed_bytes) != expected_gzip_sha256:
        raise ValueError(
            "retained parser report compressed bytes differ from their pin"
        )
    try:
        report_raw = gzip.decompress(compressed_bytes)
    except (OSError, EOFError) as error:
        raise ValueError("retained gzip evidence is invalid") from error
    if _sha256(report_raw) != expected_raw_sha256:
        raise ValueError("retained parser report content differs from its pin")
    return report_raw


def _verify_xz_blob(
    compressed_bytes: bytes,
    *,
    expected_xz_sha256: str,
    expected_raw_sha256: str,
) -> bytes:
    if _sha256(compressed_bytes) != expected_xz_sha256:
        raise ValueError("retained parser evidence XZ bytes differ from their pin")
    try:
        raw = lzma.decompress(compressed_bytes, format=lzma.FORMAT_XZ)
    except lzma.LZMAError as error:
        raise ValueError("retained parser evidence XZ is invalid") from error
    if _sha256(raw) != expected_raw_sha256:
        raise ValueError("retained parser evidence content differs from its pin")
    return raw


def _verify_source_case_metadata(
    *,
    result_case: dict[str, Any],
    case: dict[str, Any],
    html_entry: dict[str, Any],
    archive_entry: dict[str, Any],
) -> None:
    expected_case_fields = {
        "case_id": case["case_id"],
        "accession": case["accession"],
        "form": case["form"],
        "report_period_end": case["period_end"],
        "amendment_scope": case["amendment_scope"],
        "amends_accession": case["amends_accession"],
    }
    for field, expected in expected_case_fields.items():
        if result_case.get(field) != expected:
            raise ValueError(
                f"retained case {field} differs from the canonical cohort: {case['accession']}"
            )
    expected_source = {
        "status": "retained_original_verified",
        "html_path": html_entry["path"],
        "html_url": html_entry["uri"],
        "html_sha256": html_entry["sha256"],
        "html_bytes": html_entry["bytes"],
        "archive_path": archive_entry["path"],
        "archive_url": archive_entry["uri"],
        "archive_sha256": archive_entry["sha256"],
        "archive_bytes": archive_entry["bytes"],
        "available_at": html_entry["available_at"],
        "filed_at": html_entry["filed_at"],
    }
    if result_case.get("source_availability") != expected_source:
        raise ValueError(
            f"retained source availability differs from the capture manifest: {case['accession']}"
        )


def _verify_case_summary(
    *,
    result_case: dict[str, Any],
    case: dict[str, Any],
    report: ArelleParseReportV1,
    comparison: dict[str, Any],
    values: dict[str, Any],
    validation: dict[str, Any],
    imports: list[dict[str, Any]],
    transitive_imports: list[dict[str, Any]],
) -> None:
    coverage = result_case["parser_coverage"]
    expected_status = parser_coverage_status(comparison, values)
    if coverage.get("status") != expected_status:
        raise ValueError(
            f"retained parser coverage status is inconsistent: {case['accession']}"
        )
    if coverage.get("fact_count") != len(report.facts):
        raise ValueError(f"retained parser fact count differs: {case['accession']}")
    expected_identity = {
        "source_content_hash": report.source_content_hash,
        "taxonomy_cache_hash": report.taxonomy_cache_hash,
        "validation_profile_id": report.validation_profile.profile_id,
        "validation_profile_digest": report.validation_profile_digest,
        "parser_version": report.parser_version,
    }
    if coverage.get("fact_identity") != expected_identity:
        raise ValueError(f"retained parser identity differs: {case['accession']}")
    if coverage.get("comparison") != comparison:
        raise ValueError(
            f"retained QName/context comparison differs: {case['accession']}"
        )
    if coverage.get("standard_value_comparison") != values:
        raise ValueError(f"retained standard values differ: {case['accession']}")
    if coverage.get("parser_report_digest") != report.replay_digest():
        raise ValueError(f"retained parser digest differs: {case['accession']}")
    if coverage.get("source_imports_with_pins") != imports:
        raise ValueError(f"retained DTS import summary differs: {case['accession']}")
    expected_closure = {
        "status": "complete_manifest_pinned",
        "direct_import_count": len(imports),
        "transitive_dependency_count": len(transitive_imports),
        "transitive_dependency_bytes": sum(
            item["byte_size"] for item in transitive_imports
        ),
        "transitive_dependency_manifest": transitive_imports,
    }
    if coverage.get("dts_dependency_closure") != expected_closure:
        raise ValueError(f"retained DTS closure summary differs: {case['accession']}")
    expected_validation = first_unproven_judgment(
        comparison=comparison,
        values=values,
        validation=validation,
    )
    if result_case.get("first_unproven_judgment") != expected_validation:
        raise ValueError(
            f"retained first unproven judgment differs: {case['accession']}"
        )
    if result_case.get("efm_dqc") != validation:
        raise ValueError(f"retained EFM/DQC evidence differs: {case['accession']}")
    if result_case.get("calculation_qualification") != {
        "status": validation["calculation_qualification"],
        "reason_codes": sorted(
            set(validation["blocking_finding_codes_after_applicability"])
            | (
                {validation["qualification_gate"]["refusal_code"]}
                if validation["qualification_gate"]["status"] != "pass"
                else set()
            )
        ),
    }:
        raise ValueError(
            f"retained calculation qualification differs: {case['accession']}"
        )
    if result_case.get("mapping") != {"status": "not_run"}:
        raise ValueError(f"retained mapping disposition differs: {case['accession']}")
    if result_case.get("accounting_semantics") != {
        "status": "not_evaluated_by_parser_evidence"
    }:
        raise ValueError(
            f"retained accounting semantics disposition differs: {case['accession']}"
        )
    if result_case.get("final_publication") != {
        "status": "not_run",
        "release_created": False,
    }:
        raise ValueError(
            f"retained publication disposition differs: {case['accession']}"
        )
    expected_identity_disposition = {
        "status": "not_run_by_issue_507_parser_evidence",
        "reported_cik_fact_present": any(
            fact.concept.endswith(":EntityCentralIndexKey")
            and fact.value == "0001318605"
            for fact in report.facts
        ),
    }
    if result_case.get("identity") != expected_identity_disposition:
        raise ValueError(f"retained identity disposition differs: {case['accession']}")


def _verify_result_case_cohort(result_cases: Any) -> None:
    expected_accessions = [case["accession"] for case in CASES]
    if (
        not isinstance(result_cases, list)
        or any(not isinstance(item, dict) for item in result_cases)
        or [item.get("accession") for item in result_cases] != expected_accessions
    ):
        raise ValueError(
            "retained case cohort differs from the canonical issue #507 cohort"
        )


def _verify_parser_refusals(result: dict[str, Any]) -> list[dict[str, Any]]:
    expected_refusals = []
    for case, result_case in zip(CASES, result["cases"], strict=True):
        coverage = result_case.get("parser_coverage")
        if not isinstance(coverage, dict):
            raise ValueError(
                f"retained parser coverage is malformed: {case['accession']}"
            )
        if coverage.get("status") == "refused":
            refusal = coverage.get("refusal")
            if not isinstance(refusal, dict) or set(refusal) != {
                "type",
                "code",
                "message",
            }:
                raise ValueError(
                    f"retained parser refusal is malformed: {case['accession']}"
                )
            expected_refusals.append({"accession": case["accession"], **refusal})
        elif "refusal" in coverage:
            raise ValueError(
                f"retained parser refusal is attached to a parsed case: {case['accession']}"
            )

    if result.get("parser_refusals") != expected_refusals:
        raise ValueError(
            "retained parser refusals differ from the canonical refused cases"
        )
    expected_status = (
        "evidence_complete_with_parser_refusals"
        if expected_refusals
        else "evidence_complete_with_recorded_partial_results"
    )
    if result.get("status") != expected_status:
        raise ValueError("retained result status differs from parser refusal cases")
    return expected_refusals


def _replay_mode(args: argparse.Namespace) -> int:
    requested_evidence_dir = args.evidence_dir
    if not requested_evidence_dir.is_dir():
        raise ValueError(
            f"retained issue #507 evidence is missing: {requested_evidence_dir}"
        )
    _assert_evidence_tree_has_no_symlinks(requested_evidence_dir)
    evidence_dir = requested_evidence_dir.resolve(strict=True)
    manifest_sha256 = _verify_bundle_manifest(
        evidence_dir, getattr(args, "bundle_manifest_sha256", None)
    )
    if args.taxonomy_cache is None or args.resources_root is None:
        raise ValueError("replay mode requires --taxonomy-cache and --resources-root")
    if args.source_revision == "unknown":
        raise ValueError(
            "replay mode requires the full source revision from its command"
        )
    result_path = evidence_dir / "results.json.xz"
    if not result_path.is_file():
        raise ValueError("retained result summary is missing")
    result_compressed_before = result_path.read_bytes()
    try:
        result_bytes_before = lzma.decompress(
            result_compressed_before, format=lzma.FORMAT_XZ
        )
    except lzma.LZMAError as error:
        raise ValueError("retained result summary XZ is invalid") from error
    result = json.loads(result_bytes_before)
    if (
        result.get("issue") != 507
        or result.get("schema") != "fundamental.issue-507-dts-evidence.v1"
    ):
        raise ValueError("retained issue #507 result identity differs")
    if result.get("status") not in {
        "evidence_complete_with_parser_refusals",
        "evidence_complete_with_recorded_partial_results",
    }:
        raise ValueError("retained issue #507 result status is unsupported")
    if result.get("prior_evidence") != PRIOR_EVIDENCE:
        raise ValueError("retained #493 refusal evidence differs from its pin")
    result_cases = result.get("cases")
    _verify_result_case_cohort(result_cases)
    expected_refusals = _verify_parser_refusals(result)
    entry_map, capture_sha256 = _capture_entries()
    if result.get("source_capture_manifest_sha256") != capture_sha256:
        raise ValueError("retained result does not bind the current capture manifest")
    resource_pins, manifest_summary = _load_resource_pins()
    resource_inventory_raw = canonical_bytes(
        {
            "schema": "fundamental.issue-507-taxonomy-resource-pins.v1",
            "resources": [resource_pins[uri] for uri in sorted(resource_pins)],
        }
    )
    resource_inventory_path = _resource_inventory_path(
        evidence_dir,
        result.get("resource_inventory", {}).get("file", "resource-pins.json.gz"),
    )
    resource_inventory_bytes = resource_inventory_path.read_bytes()
    resource_inventory_raw_retained = _verify_gzip_blob(
        resource_inventory_bytes,
        expected_gzip_sha256=result["resource_inventory"]["gzip_sha256"],
        expected_raw_sha256=result["resource_inventory"]["raw_sha256"],
    )
    if resource_inventory_raw_retained != resource_inventory_raw:
        raise ValueError(
            "retained taxonomy resource inventory differs from pinned manifests"
        )
    if result["resource_inventory"]["resource_count"] != len(resource_pins):
        raise ValueError("retained taxonomy resource inventory count differs")
    cache_identity = _cache_summary(
        taxonomy_cache=args.taxonomy_cache.resolve(),
        resource_pins=resource_pins,
        manifest_summary=manifest_summary,
    )
    profile = _build_profile(args.resources_root)
    if result.get("taxonomy_cache") != cache_identity:
        raise ValueError(
            "retained result taxonomy closure differs from current pinned resources"
        )
    if result.get("runtime") != _expected_runtime_identity(
        profile, source_revision=args.source_revision
    ):
        raise ValueError(
            "retained runtime identity differs from the pinned execution environment"
        )
    before = _sha256_files(evidence_dir)
    source_before = {
        path.name: (
            _sha256(path.read_bytes()),
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for case in CASES
        for path in (SOURCE_ROOT / case["html"], SOURCE_ROOT / case["archive"])
    }
    resource_files_before = _resource_stat(args.taxonomy_cache.resolve())
    runtime_resources_before = _sha256_files(args.resources_root.resolve())
    parser_module = arelle_parser
    original_parser = parser_module.parse_filing_offline
    original_source_parser = source_coverage.parse_filing_offline
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_urlopen = stdlib_urlopen
    calls = {"parser": 0, "network": 0}

    def forbidden_parser(*_args: Any, **_kwargs: Any) -> NoReturn:
        calls["parser"] += 1
        raise AssertionError("retained evidence replay attempted parser work")

    def forbidden_network(*_args: Any, **_kwargs: Any) -> None:
        calls["network"] += 1
        raise AssertionError("retained evidence replay attempted network access")

    parser_module.parse_filing_offline = forbidden_parser
    source_coverage.parse_filing_offline = forbidden_parser
    socket.socket.connect = forbidden_network  # type: ignore[assignment]
    socket.socket.connect_ex = forbidden_network  # type: ignore[assignment]
    setattr(urllib.request, "urlopen", forbidden_network)
    try:
        case_summaries = []
        for case in CASES:
            case_result = next(
                (
                    item
                    for item in result["cases"]
                    if item["accession"] == case["accession"]
                ),
                None,
            )
            if case_result is None:
                raise ValueError(
                    f"retained case result is missing: {case['accession']}"
                )
            html_entry, archive_entry, html_path, archive_path = _source_case(
                case, entry_map
            )
            _verify_source_case_metadata(
                result_case=case_result,
                case=case,
                html_entry=html_entry,
                archive_entry=archive_entry,
            )
            if case_result["parser_coverage"]["status"] == "refused":
                refusal = case_result["parser_coverage"].get("refusal")
                if (
                    refusal is None
                    or case_result["source_availability"]["html_sha256"]
                    != html_entry["sha256"]
                    or case_result["source_availability"]["archive_sha256"]
                    != archive_entry["sha256"]
                ):
                    raise ValueError(
                        f"retained parser refusal evidence differs: {case['accession']}"
                    )
                imports = _direct_import_pins(
                    original=original_inventory(html_path.read_bytes(), archive_path),
                    resource_pins=resource_pins,
                    taxonomy_cache=args.taxonomy_cache.resolve(),
                )
                if (
                    imports
                    != case_result["parser_coverage"]["source_imports_with_pins"]
                ):
                    raise ValueError(
                        f"refused source DTS dependency pins changed: {case['accession']}"
                    )
                original = original_inventory(html_path.read_bytes(), archive_path)
                transitive_imports = _dts_dependency_closure(
                    original=original,
                    resource_pins=resource_pins,
                    taxonomy_cache=args.taxonomy_cache.resolve(),
                )
                if (
                    transitive_imports
                    != case_result["parser_coverage"]["dts_dependency_closure"][
                        "transitive_dependency_manifest"
                    ]
                ):
                    raise ValueError(
                        f"refused transitive DTS dependency pins changed: {case['accession']}"
                    )
                expected_refusal = {
                    "type": refusal["type"],
                    "code": refusal["code"],
                    "message": refusal["message"],
                }
                if case_result.get("first_unproven_judgment") != {
                    "stage": "parser",
                    "reason_codes": [refusal["code"]],
                }:
                    raise ValueError(
                        f"retained parser refusal classification differs: {case['accession']}"
                    )
                if case_result.get("calculation_qualification") != {
                    "status": "refused_before_validation",
                    "reason_codes": [refusal["code"]],
                }:
                    raise ValueError(
                        f"retained refusal qualification differs: {case['accession']}"
                    )
                if case_result.get("efm_dqc") != {
                    "status": "not_run_after_parser_refusal",
                    "refusal": {"code": refusal["code"], "message": refusal["message"]},
                }:
                    raise ValueError(
                        f"retained refusal validation state differs: {case['accession']}"
                    )
                if case_result.get("mapping") != {"status": "not_run"} or (
                    case_result.get("identity") != {"status": "not_run"}
                ):
                    raise ValueError(
                        f"retained refusal downstream state differs: {case['accession']}"
                    )
                if case_result.get("accounting_semantics") != {
                    "status": "not_evaluated"
                } or case_result.get("final_publication") != {
                    "status": "not_run",
                    "release_created": False,
                }:
                    raise ValueError(
                        f"retained refusal accounting/release state differs: {case['accession']}"
                    )
                case_summaries.append(
                    {
                        "accession": case["accession"],
                        "source_sha256": html_entry["sha256"],
                        "archive_sha256": archive_entry["sha256"],
                        "parser_call": "retained_refusal_no_report",
                        "network_call": "forbidden_and_not_called",
                        "evidence_rewrite": "none",
                        "parser_refusal": expected_refusal,
                    }
                )
                continue
            expected_report_file = f"{case['accession']}.parser-report.json.xz"
            if (
                case_result["parser_coverage"]["parser_report_file"]
                != expected_report_file
            ):
                raise ValueError(
                    f"retained parser report path differs: {case['accession']}"
                )
            compressed_path = evidence_dir / "reports" / expected_report_file
            compressed_bytes = compressed_path.read_bytes()
            if (
                _sha256(compressed_bytes)
                != case_result["parser_coverage"]["parser_report_xz_sha256"]
            ):
                raise ValueError(
                    f"retained parser report bytes changed: {compressed_path.name}"
                )
            report_raw = _verify_xz_blob(
                compressed_bytes,
                expected_xz_sha256=case_result["parser_coverage"][
                    "parser_report_xz_sha256"
                ],
                expected_raw_sha256=case_result["parser_coverage"][
                    "parser_report_raw_sha256"
                ],
            )
            report = ArelleParseReportV1.model_validate_json(report_raw)
            if (
                report.replay_digest()
                != case_result["parser_coverage"]["parser_report_digest"]
            ):
                raise ValueError(
                    f"retained parser report replay identity changed: {compressed_path.name}"
                )
            raw_html = html_path.read_bytes()
            original = original_inventory(raw_html, archive_path)
            document, source_facts = _source_fact_inventory(raw_html, original)
            comparison = _fact_comparison(
                original=original,
                document=document,
                source_facts=source_facts,
                report=report,
            )
            if (
                comparison
                != case_result["parser_coverage"][
                    "source_parser_fact_identity_comparison"
                ]
            ):
                raise ValueError(
                    f"source QName/context comparison changed: {case['accession']}"
                )
            value_comparison = _standard_value_comparison(
                source_facts=source_facts, report=report
            )
            if (
                value_comparison
                != case_result["parser_coverage"]["standard_value_comparison"]
            ):
                raise ValueError(f"source standard values changed: {case['accession']}")
            if report.network_attempt_count != 0 or not report.offline:
                raise ValueError(
                    f"retained parser report source/runtime identity changed: {case['accession']}"
                )
            _verify_report_identity(
                report,
                expected_source_sha256=html_entry["sha256"],
                expected_taxonomy_cache_sha256=result["taxonomy_cache"]["cache_sha256"],
                expected_profile_digest=result["runtime"]["validation_profile_digest"],
            )
            imports = _direct_import_pins(
                original=original,
                resource_pins=resource_pins,
                taxonomy_cache=args.taxonomy_cache.resolve(),
            )
            if imports != case_result["parser_coverage"]["source_imports_with_pins"]:
                raise ValueError(
                    f"source DTS dependency pins changed: {case['accession']}"
                )
            transitive_imports = _dts_dependency_closure(
                original=original,
                resource_pins=resource_pins,
                taxonomy_cache=args.taxonomy_cache.resolve(),
            )
            if (
                case_result["parser_coverage"]["dts_dependency_closure"][
                    "transitive_dependency_manifest"
                ]
                != transitive_imports
            ):
                raise ValueError(
                    f"transitive source DTS dependency pins changed: {case['accession']}"
                )
            validation = _validation_summary(report, case)
            if validation != case_result["efm_dqc"]:
                raise ValueError(
                    f"EFM/DQC qualification summary changed: {case['accession']}"
                )
            _verify_case_summary(
                result_case=case_result,
                case=case,
                report=report,
                comparison=comparison,
                values=value_comparison,
                validation=validation,
                imports=imports,
                transitive_imports=transitive_imports,
            )
            oracles = _verify_oracle_facts(
                accession=case["accession"],
                document=document,
                source_facts=source_facts,
                report=report,
            )
            if oracles != case_result["independent_oracle_facts"]:
                raise ValueError(
                    f"independent source oracle comparison changed: {case['accession']}"
                )
            case_summaries.append(
                {
                    "accession": case["accession"],
                    "source_sha256": html_entry["sha256"],
                    "archive_sha256": archive_entry["sha256"],
                    "report_sha256": _sha256(compressed_bytes),
                    "report_digest": report.replay_digest(),
                    "parser_call": "forbidden_and_not_called",
                    "network_call": "forbidden_and_not_called",
                    "evidence_rewrite": "none",
                }
            )
    finally:
        parser_module.parse_filing_offline = original_parser
        source_coverage.parse_filing_offline = original_source_parser
        socket.socket.connect = original_connect  # type: ignore[method-assign]
        socket.socket.connect_ex = original_connect_ex  # type: ignore[method-assign]
        setattr(urllib.request, "urlopen", original_urlopen)
    after = _sha256_files(evidence_dir)
    source_after = {
        path.name: (
            _sha256(path.read_bytes()),
            path.stat().st_size,
            path.stat().st_mtime_ns,
        )
        for case in CASES
        for path in (SOURCE_ROOT / case["html"], SOURCE_ROOT / case["archive"])
    }
    resource_files_after = _resource_stat(args.taxonomy_cache.resolve())
    runtime_resources_after = _sha256_files(args.resources_root.resolve())
    if (
        before != after
        or source_before != source_after
        or resource_files_before != resource_files_after
        or runtime_resources_before != runtime_resources_after
    ):
        raise ValueError(
            "retained replay changed evidence, source bytes, or taxonomy resources"
        )
    if result_path.read_bytes() != result_compressed_before:
        raise ValueError("retained result summary was rewritten")
    if calls != {"parser": 0, "network": 0}:
        raise ValueError(f"retained replay called a forbidden dependency: {calls}")
    output = {
        "status": "PASS",
        "issue": 507,
        "replayed_cases": case_summaries,
        "parser_calls": calls["parser"],
        "prior_parser_refusals_replayed_without_parser_calls": len(expected_refusals),
        "issue493_refusal_evidence_preserved": True,
        "network_calls": calls["network"],
        "evidence_rewrites": 0,
        "source_unchanged": True,
        "taxonomy_cache_unchanged": True,
        "results_sha256": _sha256(result_compressed_before),
        "bundle_manifest_sha256": manifest_sha256,
    }
    print(json.dumps(output, indent=2))
    return 0


def _self_test_mode(args: argparse.Namespace) -> int:
    """Exercise the verifier with missing, misassigned, and altered evidence."""
    _assert_evidence_tree_has_no_symlinks(args.evidence_dir)
    _verify_bundle_manifest(
        args.evidence_dir, getattr(args, "bundle_manifest_sha256", None)
    )
    if args.taxonomy_cache is None or args.resources_root is None:
        raise ValueError(
            "self-test mode requires --taxonomy-cache and --resources-root"
        )
    if args.source_revision == "unknown":
        raise ValueError(
            "self-test mode requires the full source revision from its command"
        )
    result_path = args.evidence_dir.resolve() / "results.json.xz"
    try:
        result_raw = lzma.decompress(result_path.read_bytes(), format=lzma.FORMAT_XZ)
    except lzma.LZMAError as error:
        raise ValueError("retained result summary XZ is invalid") from error
    result = json.loads(result_raw)
    manifest_mutations = _self_test_manifest_pin(args)
    case = next(
        item for item in result["cases"] if item["accession"] == "0001628280-24-002390"
    )
    path = (
        args.evidence_dir.resolve()
        / "reports"
        / case["parser_coverage"]["parser_report_file"]
    )
    report = ArelleParseReportV1.model_validate_json(
        lzma.decompress(path.read_bytes(), format=lzma.FORMAT_XZ)
    )
    entry_map, _ = _capture_entries()
    _, _, html_path, archive_path = _source_case(CASES[0], entry_map)
    original = original_inventory(html_path.read_bytes(), archive_path)
    document, source_facts = _source_fact_inventory(html_path.read_bytes(), original)
    baseline = _fact_comparison(
        original=original,
        document=document,
        source_facts=source_facts,
        report=report,
    )
    if (
        baseline["missing_standard_occurrences"]
        or baseline["extra_standard_occurrences"]
    ):
        raise ValueError("positive control failed before mutation checks")

    amendment = next(
        item for item in result["cases"] if item["accession"] == "0001104659-25-042659"
    )
    html_entry, archive_entry, _, _ = _source_case(CASES[1], entry_map)
    metadata_mutations = {
        "form": {**amendment, "form": "10-K"},
        "amendment_scope": {**amendment, "amendment_scope": "all_statements"},
        "amends_accession": {**amendment, "amends_accession": None},
        "html_url": {
            **amendment,
            "source_availability": {
                **amendment["source_availability"],
                "html_url": "https://www.sec.gov/Archives/edgar/data/1318605/tampered.htm",
            },
        },
    }
    metadata_mutations_detected = {}
    for field, mutated_case in metadata_mutations.items():
        try:
            _verify_source_case_metadata(
                result_case=mutated_case,
                case=CASES[1],
                html_entry=html_entry,
                archive_entry=archive_entry,
            )
        except ValueError:
            metadata_mutations_detected[field] = True
        else:
            metadata_mutations_detected[field] = False
    if not all(metadata_mutations_detected.values()):
        raise ValueError(
            "self-test did not reject every amendment metadata mutation: "
            f"{metadata_mutations_detected}"
        )
    cohort_mutations = {
        "excluded_parent_added": [*result["cases"], amendment],
        "amendment_duplicated": [*result["cases"], result["cases"][1]],
    }
    cohort_mutations_detected = {}
    for mutation, cases in cohort_mutations.items():
        try:
            _verify_result_case_cohort(cases)
        except ValueError:
            cohort_mutations_detected[mutation] = True
        else:
            cohort_mutations_detected[mutation] = False
    if not all(cohort_mutations_detected.values()):
        raise ValueError(
            f"self-test did not reject case cohort mutations: {cohort_mutations_detected}"
        )

    synthetic_refusal = {
        "type": "ArelleParserError",
        "code": "ISSUE_507_SELF_TEST_REFUSAL",
        "message": "synthetic parser refusal used only by the self-test",
    }
    synthetic_refusal_case = json.loads(json.dumps(amendment))
    synthetic_refusal_case["parser_coverage"].update(
        status="refused",
        refusal=synthetic_refusal,
        parser_report_file=None,
    )
    refusal_result = {
        **result,
        "cases": [result["cases"][0], synthetic_refusal_case],
        "status": "evidence_complete_with_parser_refusals",
        "parser_refusals": [
            {"accession": synthetic_refusal_case["accession"], **synthetic_refusal}
        ],
    }
    if _verify_parser_refusals(refusal_result) != refusal_result["parser_refusals"]:
        raise ValueError("self-test positive parser refusal control failed")
    refusal_mutations = {
        "duplicate_refusal": {
            **refusal_result,
            "parser_refusals": [
                *refusal_result["parser_refusals"],
                refusal_result["parser_refusals"][0],
            ],
        },
        "out_of_cohort_refusal": {
            **refusal_result,
            "parser_refusals": [
                *refusal_result["parser_refusals"],
                {
                    "accession": "0001628280-25-003063",
                    "type": "ArelleParserError",
                    "code": "OUT_OF_COHORT",
                    "message": "parent accession is outside the fixed cohort",
                },
            ],
        },
        "inconsistent_status": {
            **refusal_result,
            "status": "evidence_complete_with_recorded_partial_results",
        },
    }
    refusal_mutations_detected = {}
    for mutation, mutated_result in refusal_mutations.items():
        try:
            _verify_parser_refusals(mutated_result)
        except ValueError:
            refusal_mutations_detected[mutation] = True
        else:
            refusal_mutations_detected[mutation] = False
    if not all(refusal_mutations_detected.values()):
        raise ValueError(
            f"self-test did not reject parser refusal mutations: {refusal_mutations_detected}"
        )

    path_mutations_detected = {}
    for filename in (
        "../outside-resource-pins.json.gz",
        "/tmp/outside-resource-pins.json.gz",
    ):
        try:
            _resource_inventory_path(args.evidence_dir.resolve(), filename)
        except ValueError:
            path_mutations_detected[filename] = True
        else:
            path_mutations_detected[filename] = False
    if not all(path_mutations_detected.values()):
        raise ValueError(
            f"self-test did not reject resource inventory path mutations: {path_mutations_detected}"
        )

    with tempfile.TemporaryDirectory(prefix="issue-507-symlink-self-test-") as temp:
        symlink_bundle = Path(temp) / "evidence"
        shutil.copytree(args.evidence_dir.resolve(), symlink_bundle)
        outside_target = Path(temp) / "outside-resource-pins.json.gz"
        shutil.copy2(symlink_bundle / "resource-pins.json.gz", outside_target)
        (symlink_bundle / "resource-pins.json.gz").unlink()
        (symlink_bundle / "resource-pins.json.gz").symlink_to(outside_target)
        symlink_rejected = False
        try:
            _assert_evidence_tree_has_no_symlinks(symlink_bundle)
        except ValueError:
            symlink_rejected = True
        if not symlink_rejected:
            raise ValueError("self-test did not reject an evidence bundle symlink")
        result_copy = symlink_bundle / "results.json.xz"
        result_copy.write_bytes(
            lzma.compress(
                result_raw,
                format=lzma.FORMAT_XZ,
                check=lzma.CHECK_SHA256,
                preset=9,
            )
        )
        symlink_replay_rejected = False
        try:
            _replay_mode(
                argparse.Namespace(
                    evidence_dir=symlink_bundle,
                    taxonomy_cache=args.taxonomy_cache,
                    resources_root=args.resources_root,
                    source_revision=args.source_revision,
                    bundle_manifest_sha256=args.bundle_manifest_sha256,
                )
            )
        except ValueError as error:
            symlink_replay_rejected = "symlink" in str(error)
        if not symlink_replay_rejected:
            raise ValueError(
                "retained replay did not reject an evidence bundle symlink"
            )

        root_symlink = Path(temp) / "evidence-root-symlink"
        root_symlink.symlink_to(args.evidence_dir.resolve(), target_is_directory=True)
        root_symlink_replay_rejected = False
        try:
            _replay_mode(
                argparse.Namespace(
                    evidence_dir=root_symlink,
                    taxonomy_cache=args.taxonomy_cache,
                    resources_root=args.resources_root,
                    source_revision=args.source_revision,
                    bundle_manifest_sha256=args.bundle_manifest_sha256,
                )
            )
        except ValueError as error:
            root_symlink_replay_rejected = "symlink" in str(error)
        if not root_symlink_replay_rejected:
            raise ValueError("retained replay accepted a symlinked evidence root")

    runtime_mutations: dict[str, dict[str, Any]] = {
        "network": {"container_network": "unrestricted"},
        "container_image": {"container_image_id": "sha256:" + "0" * 64},
        "dependency_versions": {
            "python_version": "0.0.0",
            "pydantic_version": "0.0.0",
            "arelle_release_version": "0.0.0",
            "isodate_version": "0.0.0",
        },
        "source_identity": {
            "parser_source_revision": "0" * 40,
            "parser_source_file_sha256": "0" * 64,
        },
        "evidence_source_hashes": {
            "evidence_runner_sha256": "0" * 64,
            "evidence_tool_source_hashes": {"tampered.py": "0" * 64},
        },
        "validation_profile": {
            "validation_profile_id": "tampered-profile",
            "validation_profile_digest": "0" * 64,
        },
        "compose_and_ports": {
            "compose_project": "unexpected-project",
            "published_ports": [9999],
        },
        "parser_limits": {"parser_max_memory_bytes": 1, "parser_max_concurrency": 99},
    }
    runtime_mutations_detected = {}
    with tempfile.TemporaryDirectory(prefix="issue-507-runtime-self-test-") as temp:
        runtime_bundle = Path(temp) / "evidence"
        shutil.copytree(args.evidence_dir.resolve(), runtime_bundle)
        runtime_result_path = runtime_bundle / "results.json.xz"
        for mutation_name, runtime_patch in runtime_mutations.items():
            mutated_result = json.loads(result_raw)
            mutated_result["runtime"].update(runtime_patch)
            runtime_result_path.write_bytes(
                lzma.compress(
                    canonical_bytes(mutated_result) + b"\n",
                    format=lzma.FORMAT_XZ,
                    check=lzma.CHECK_SHA256,
                    preset=9,
                )
            )
            disposable_manifest_sha256 = _write_bundle_manifest(runtime_bundle)
            try:
                _replay_mode(
                    argparse.Namespace(
                        evidence_dir=runtime_bundle,
                        taxonomy_cache=args.taxonomy_cache,
                        resources_root=args.resources_root,
                        source_revision=args.source_revision,
                        bundle_manifest_sha256=disposable_manifest_sha256,
                    )
                )
            except ValueError as error:
                runtime_mutations_detected[mutation_name] = (
                    "runtime identity differs" in str(error)
                )
            else:
                runtime_mutations_detected[mutation_name] = False
        if not all(runtime_mutations_detected.values()):
            raise ValueError(
                "self-test did not reject every runtime identity mutation: "
                f"{runtime_mutations_detected}"
            )

    mutated_facts = list(report.facts)
    index = next(
        i
        for i, fact in enumerate(mutated_facts)
        if fact.namespace_uri == "http://fasb.org/us-gaap/2023"
    )
    mutated_facts[index] = mutated_facts[index].model_copy(
        update={"context_id": "codex-self-test-wrong-context"}
    )
    mutated_report = report.model_copy(update={"facts": tuple(mutated_facts)})
    context_detected = (
        _fact_comparison(
            original=original,
            document=document,
            source_facts=source_facts,
            report=mutated_report,
        )["missing_standard_occurrences"]
        > 0
    )
    if not context_detected:
        raise ValueError("self-test did not detect a misassigned QName/context")

    mutated_oracle = dict(ORACLE_FACTS[0])
    mutated_oracle["expected_value"] = str(int(mutated_oracle["expected_value"]) + 1)
    oracle_detected = False
    try:
        _verify_oracle_facts(
            accession="0001628280-24-002390",
            document=document,
            source_facts=source_facts,
            report=report,
            oracle_facts=(mutated_oracle, *ORACLE_FACTS[1:]),
        )
    except ValueError:
        oracle_detected = True
    if not oracle_detected:
        raise ValueError("self-test did not detect a changed independent oracle value")
    identity_detected = False
    try:
        _verify_report_identity(
            report.model_copy(update={"source_content_hash": "0" * 64}),
            expected_source_sha256=report.source_content_hash or "",
            expected_taxonomy_cache_sha256=EXPECTED_CACHE_SHA256,
            expected_profile_digest=EXPECTED_PROFILE_DIGEST,
        )
    except ValueError:
        identity_detected = True
    if not identity_detected:
        raise ValueError("self-test did not detect a changed source hash")
    resource_detected = False
    try:
        _verify_report_identity(
            report.model_copy(update={"taxonomy_cache_hash": "0" * 64}),
            expected_source_sha256=report.source_content_hash or "",
            expected_taxonomy_cache_sha256=EXPECTED_CACHE_SHA256,
            expected_profile_digest=EXPECTED_PROFILE_DIGEST,
        )
    except ValueError:
        resource_detected = True
    if not resource_detected:
        raise ValueError("self-test did not detect a changed taxonomy cache hash")
    value_mutation_detected = False
    changed_facts = list(report.facts)
    changed_index = next(
        index
        for index, fact in enumerate(changed_facts)
        if fact.concept == "us-gaap:Assets" and fact.context_id == "c-5"
    )
    changed_facts[changed_index] = changed_facts[changed_index].model_copy(
        update={"value": "106618000001"}
    )
    try:
        _verify_oracle_facts(
            accession="0001628280-24-002390",
            document=document,
            source_facts=source_facts,
            report=report.model_copy(update={"facts": tuple(changed_facts)}),
        )
    except (ValueError, StopIteration):
        value_mutation_detected = True
    if not value_mutation_detected:
        raise ValueError("self-test did not detect a changed parser value")
    resource_pins, _ = _load_resource_pins()
    first_uri = original.schema_resource_urls[0]
    resource_pins[first_uri] = {**resource_pins[first_uri], "sha256": "0" * 64}
    resource_mutation_detected = False
    try:
        _direct_import_pins(
            original=original,
            resource_pins=resource_pins,
            taxonomy_cache=args.taxonomy_cache.resolve(),
        )
    except ValueError:
        resource_mutation_detected = True
    if not resource_mutation_detected:
        raise ValueError("self-test did not detect a changed source DTS pin")
    refusal_replay = _self_test_refusal_replay(args)
    print(
        json.dumps(
            {
                "status": "PASS",
                "positive_control": "all original QName/context counts match",
                "mutations_detected": {
                    "misassigned_qname_context": context_detected,
                    "changed_independent_oracle_value": oracle_detected,
                    "changed_parser_value": value_mutation_detected,
                    "source_hash": identity_detected,
                    "taxonomy_cache_hash": resource_detected,
                    "source_dts_pin": resource_mutation_detected,
                    "amendment_metadata": metadata_mutations_detected,
                    "case_cohort": cohort_mutations_detected,
                    "parser_refusals": refusal_mutations_detected,
                    "resource_inventory_paths": path_mutations_detected,
                    "evidence_symlink": symlink_rejected,
                    "evidence_symlink_replay": symlink_replay_rejected,
                    "evidence_root_symlink_replay": root_symlink_replay_rejected,
                    "runtime_identity": runtime_mutations_detected,
                    "bundle_manifest": manifest_mutations,
                },
                "parser_refusal_replay": refusal_replay,
            },
            indent=2,
        )
    )
    return 0


def _self_test_manifest_pin(args: argparse.Namespace) -> dict[str, bool]:
    """Reject coordinated report/result/manifest changes against the original pin."""
    with tempfile.TemporaryDirectory(prefix="issue-507-manifest-self-test-") as temp:
        bundle = Path(temp) / "evidence"
        shutil.copytree(args.evidence_dir.resolve(), bundle)
        result_path = bundle / "results.json.xz"
        result = json.loads(lzma.decompress(result_path.read_bytes()))
        coverage = result["cases"][0]["parser_coverage"]
        report_path = bundle / "reports" / coverage["parser_report_file"]
        report = ArelleParseReportV1.model_validate_json(
            lzma.decompress(report_path.read_bytes())
        )
        findings = list(report.findings)
        findings[0] = findings[0].model_copy(
            update={"message": "altered validation evidence"}
        )
        report = report.model_copy(update={"findings": tuple(findings)})
        report_raw = canonical_bytes(report.model_dump(mode="json"))
        report_xz = lzma.compress(report_raw, check=lzma.CHECK_SHA256, preset=9)
        report_path.write_bytes(report_xz)
        coverage.update(
            parser_report_raw_sha256=_sha256(report_raw),
            parser_report_xz_sha256=_sha256(report_xz),
            parser_report_digest=report.replay_digest(),
        )
        result_path.write_bytes(
            lzma.compress(
                canonical_bytes(result) + b"\n", check=lzma.CHECK_SHA256, preset=9
            )
        )
        changed_manifest_sha256 = _write_bundle_manifest(bundle)
        if changed_manifest_sha256 == args.bundle_manifest_sha256:
            raise ValueError(
                "coordinated manifest mutation did not change its identity"
            )
        mutations = {}
        for name, pin in (
            ("coordinated_report_result_manifest", args.bundle_manifest_sha256),
            ("missing_caller_pin", None),
            ("wrong_caller_pin", "0" * 64),
        ):
            try:
                _replay_mode(
                    argparse.Namespace(
                        evidence_dir=bundle,
                        bundle_manifest_sha256=pin,
                        taxonomy_cache=args.taxonomy_cache,
                        resources_root=args.resources_root,
                        source_revision=args.source_revision,
                    )
                )
            except ValueError as error:
                mutations[name] = "caller" in str(error)
            else:
                mutations[name] = False
        if not all(mutations.values()):
            raise ValueError(f"caller-pinned manifest self-test failed: {mutations}")
        return mutations


def _self_test_refusal_replay(args: argparse.Namespace) -> dict[str, Any]:
    """Replay a retained refusal in a disposable copy and guard parser and HTTP."""
    with tempfile.TemporaryDirectory(prefix="issue-507-refusal-replay-") as temp:
        evidence_copy = Path(temp) / "evidence"
        shutil.copytree(args.evidence_dir.resolve(), evidence_copy)
        result_path = evidence_copy / "results.json.xz"
        result_bytes = lzma.decompress(result_path.read_bytes(), format=lzma.FORMAT_XZ)
        result = json.loads(result_bytes)
        refused_case = next(
            item
            for item in result["cases"]
            if item["accession"] == "0001104659-25-042659"
        )
        report_file = refused_case["parser_coverage"].get("parser_report_file")
        if report_file:
            (evidence_copy / "reports" / report_file).unlink()
        refusal = {
            "type": "ArelleParserError",
            "code": "ISSUE_507_SELF_TEST_REFUSAL",
            "message": "synthetic parser refusal used only by the self-test",
        }
        refused_case["parser_coverage"] = {
            **refused_case["parser_coverage"],
            "status": "refused",
            "refusal": refusal,
            "parser_report_file": None,
        }
        refused_case["first_unproven_judgment"] = {
            "stage": "parser",
            "reason_codes": [refusal["code"]],
        }
        refused_case["calculation_qualification"] = {
            "status": "refused_before_validation",
            "reason_codes": [refusal["code"]],
        }
        refused_case["efm_dqc"] = {
            "status": "not_run_after_parser_refusal",
            "refusal": {"code": refusal["code"], "message": refusal["message"]},
        }
        refused_case["mapping"] = {"status": "not_run"}
        refused_case["identity"] = {"status": "not_run"}
        refused_case["accounting_semantics"] = {"status": "not_evaluated"}
        refused_case["calculation_qualification"] = {
            "status": "refused_before_validation",
            "reason_codes": [refusal["code"]],
        }
        refused_case["final_publication"] = {
            "status": "not_run",
            "release_created": False,
        }
        result["parser_refusals"] = [
            *(result.get("parser_refusals") or []),
            {"accession": refused_case["accession"], **refusal},
        ]
        result["status"] = "evidence_complete_with_parser_refusals"
        retained_bytes = canonical_bytes(result) + b"\n"
        result_path.write_bytes(
            lzma.compress(
                retained_bytes,
                format=lzma.FORMAT_XZ,
                check=lzma.CHECK_SHA256,
                preset=9,
            )
        )
        replay_args = argparse.Namespace(
            evidence_dir=evidence_copy,
            taxonomy_cache=args.taxonomy_cache,
            resources_root=args.resources_root,
            source_revision=args.source_revision,
            bundle_manifest_sha256=_write_bundle_manifest(evidence_copy),
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = _replay_mode(replay_args)
        replay = json.loads(output.getvalue())
        if (
            exit_code != 0
            or replay["parser_calls"] != 0
            or replay["network_calls"] != 0
            or replay["evidence_rewrites"] != 0
            or not replay["issue493_refusal_evidence_preserved"]
            or replay["prior_parser_refusals_replayed_without_parser_calls"] != 1
            or lzma.decompress(result_path.read_bytes(), format=lzma.FORMAT_XZ)
            != retained_bytes
        ):
            raise ValueError("retained parser refusal replay self-test failed")
        return {
            "status": "PASS",
            "parser_calls": replay["parser_calls"],
            "network_calls": replay["network_calls"],
            "evidence_rewrites": replay["evidence_rewrites"],
            "issue493_refusal_evidence_preserved": replay[
                "issue493_refusal_evidence_preserved"
            ],
            "retained_refusals": replay[
                "prior_parser_refusals_replayed_without_parser_calls"
            ],
            "disposable_copy_only": True,
        }
