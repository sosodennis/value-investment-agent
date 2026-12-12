"""Run and replay the fixed Tesla 2023 DTS parser evidence for issue #507."""

from __future__ import annotations

import argparse
import gzip
import json
import lzma
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from lxml import etree

from fundamental_service import arelle_parser
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleParserError,
    ArelleValidationProfileV1,
    ParserResourcePolicy,
)
from fundamental_service.serialization import canonical_bytes

from reproduce_source_coverage import (
    OriginalInventory,
    extract_resources,
    original_inventory,
)

from issue_507_dts_evidence_core import (
    CASES,
    EXPECTED_CACHE_SHA256,
    EXPECTED_DQC_US_GAAP_2023_SHA256,
    EXPECTED_PROFILE_DIGEST,
    PRIOR_EVIDENCE,
    REPOSITORY,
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
    EXPECTED_CONTAINER_IMAGE_ID,
    EXPECTED_PARSER_MAX_MEMORY_BYTES,
    EXPECTED_PARSER_MAX_CONCURRENCY,
    EVIDENCE_RUNNER_PATH,
    PARSER_SOURCE_PATH,
)
from issue_507_dts_fact_identity import _fact_comparison, _verify_oracle_facts
from issue_507_dts_fact_values import _standard_value_comparison
from issue_507_dts_classification import (
    first_unproven_judgment,
    parser_coverage_status,
)
from issue_507_dts_replay import _replay_mode, _self_test_mode, _write_bundle_manifest
from issue_507_dts_source_inventory import (
    source_fact_inventory as _source_fact_inventory,
)


def _case_evidence(
    *,
    case: dict[str, Any],
    entry_map: dict[str, dict[str, Any]],
    resource_pins: dict[str, dict[str, Any]],
    taxonomy_cache: Path,
    report: ArelleParseReportV1,
    original: OriginalInventory,
    document: etree._Element,
    source_facts: list[dict[str, Any]],
    imports: list[dict[str, Any]],
    transitive_imports: list[dict[str, Any]],
) -> dict[str, Any]:
    html_entry, archive_entry, html_path, archive_path = _source_case(case, entry_map)
    comparison = _fact_comparison(
        original=original,
        document=document,
        source_facts=source_facts,
        report=report,
    )
    standard_values = _standard_value_comparison(
        source_facts=source_facts, report=report
    )
    declared_us_gaap = {
        uri
        for uri in original.declared_namespaces.values()
        if uri and uri.startswith("http://fasb.org/us-gaap/")
    }

    expected_us_gaap = {"http://fasb.org/us-gaap/2023"}
    if declared_us_gaap != expected_us_gaap:
        raise ValueError(
            f"source filing US-GAAP taxonomy declarations differ from its cohort: "
            f"expected={expected_us_gaap}, observed={declared_us_gaap}"
        )
    parsed_us_gaap = {
        fact.namespace_uri
        for fact in report.facts
        if fact.namespace_uri
        and fact.namespace_uri.startswith("http://fasb.org/us-gaap/")
    }
    if parsed_us_gaap - {"http://fasb.org/us-gaap/2023"}:
        raise ValueError(
            f"parser report contains a non-2023 US-GAAP namespace: {parsed_us_gaap}"
        )
    selected_dqc_marker = (
        "dqc-full-taxonomy-ruleset-v1:http://fasb.org/us-gaap/2023:"
        + EXPECTED_DQC_US_GAAP_2023_SHA256
    )
    if selected_dqc_marker not in report.validation_evidence:
        raise ValueError(
            f"strict DQC did not select the pinned 2023 ruleset for {case['accession']}"
        )
    parser_identity = {
        "source_content_hash": report.source_content_hash,
        "taxonomy_cache_hash": report.taxonomy_cache_hash,
        "validation_profile_id": report.validation_profile.profile_id,
        "validation_profile_digest": report.validation_profile_digest,
        "parser_version": report.parser_version,
    }
    _verify_report_identity(
        report,
        expected_source_sha256=html_entry["sha256"],
        expected_taxonomy_cache_sha256=EXPECTED_CACHE_SHA256,
        expected_profile_digest=EXPECTED_PROFILE_DIGEST,
    )
    fact_status = parser_coverage_status(comparison, standard_values)
    if (
        case["accession"] == "0001104659-25-042659"
        and comparison["us_gaap_original_occurrences"] != 0
    ):
        raise ValueError(
            "Part III amendment cohort unexpectedly contains US-GAAP original facts"
        )
    validation = _validation_summary(report, case)
    oracles = _verify_oracle_facts(
        accession=case["accession"],
        document=document,
        source_facts=source_facts,
        report=report,
    )
    first_unproven = first_unproven_judgment(
        comparison=comparison,
        values=standard_values,
        validation=validation,
    )
    return {
        "case_id": case["case_id"],
        "accession": case["accession"],
        "form": case["form"],
        "report_period_end": case["period_end"],
        "amendment_scope": html_entry["amendment_scope"],
        "amends_accession": html_entry["amends_accession"],
        "source_availability": {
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
        },
        "parser_coverage": {
            "status": fact_status,
            "fact_count": len(report.facts),
            "fact_identity": parser_identity,
            "comparison": comparison,
            "standard_value_comparison": standard_values,
            "source_imports_with_pins": imports,
            "dts_dependency_closure": {
                "status": "complete_manifest_pinned",
                "direct_import_count": len(imports),
                "transitive_dependency_count": len(transitive_imports),
                "transitive_dependency_bytes": sum(
                    item["byte_size"] for item in transitive_imports
                ),
                "transitive_dependency_manifest": transitive_imports,
            },
            "parser_report_file": f"{case['accession']}.parser-report.json.xz",
        },
        "efm_dqc": validation,
        "first_unproven_judgment": {
            **first_unproven,
        },
        "identity": {
            "status": "not_run_by_issue_507_parser_evidence",
            "reported_cik_fact_present": any(
                fact.concept.endswith(":EntityCentralIndexKey")
                and fact.value == "0001318605"
                for fact in report.facts
            ),
        },
        "mapping": {"status": "not_run"},
        "accounting_semantics": {"status": "not_evaluated_by_parser_evidence"},
        "calculation_qualification": {
            "status": validation["calculation_qualification"],
            "reason_codes": sorted(
                set(validation["blocking_finding_codes_after_applicability"])
                | (
                    {validation["qualification_gate"]["refusal_code"]}
                    if validation["qualification_gate"]["status"] != "pass"
                    else set()
                )
            ),
        },
        "independent_oracle_facts": oracles,
        "final_publication": {"status": "not_run", "release_created": False},
    }


def _refused_case_evidence(
    *,
    case: dict[str, Any],
    entry_map: dict[str, dict[str, Any]],
    resource_pins: dict[str, dict[str, Any]],
    taxonomy_cache: Path,
    error: ArelleParserError,
) -> dict[str, Any]:
    html_entry, archive_entry, html_path, archive_path = _source_case(case, entry_map)
    original = original_inventory(html_path.read_bytes(), archive_path)
    imports = _direct_import_pins(
        original=original,
        resource_pins=resource_pins,
        taxonomy_cache=taxonomy_cache,
    )
    transitive_imports = _dts_dependency_closure(
        original=original,
        resource_pins=resource_pins,
        taxonomy_cache=taxonomy_cache,
    )
    return {
        "case_id": case["case_id"],
        "accession": case["accession"],
        "form": case["form"],
        "report_period_end": case["period_end"],
        "amendment_scope": html_entry["amendment_scope"],
        "amends_accession": html_entry["amends_accession"],
        "source_availability": {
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
        },
        "parser_coverage": {
            "status": "refused",
            "refusal": {
                "type": type(error).__name__,
                "code": error.code,
                "message": str(error),
            },
            "parser_report_file": None,
            "source_imports_with_pins": imports,
            "dts_dependency_closure": {
                "status": "complete_manifest_pinned",
                "direct_import_count": len(imports),
                "transitive_dependency_count": len(transitive_imports),
                "transitive_dependency_bytes": sum(
                    item["byte_size"] for item in transitive_imports
                ),
                "transitive_dependency_manifest": transitive_imports,
            },
        },
        "first_unproven_judgment": first_unproven_judgment(
            comparison={},
            values={},
            refusal_code=error.code,
        ),
        "efm_dqc": {
            "status": "not_run_after_parser_refusal",
            "refusal": {"code": error.code, "message": str(error)},
        },
        "identity": {"status": "not_run"},
        "mapping": {"status": "not_run"},
        "accounting_semantics": {"status": "not_evaluated"},
        "calculation_qualification": {
            "status": "refused_before_validation",
            "reason_codes": [error.code],
        },
        "independent_oracle_facts": [],
        "final_publication": {"status": "not_run", "release_created": False},
    }


def _runtime_identity(
    args: argparse.Namespace, profile: ArelleValidationProfileV1
) -> dict[str, Any]:
    expected_parser_path = (REPOSITORY / PARSER_SOURCE_PATH).resolve()
    loaded_parser_path = Path(arelle_parser.__file__).resolve()
    if loaded_parser_path != expected_parser_path:
        raise ValueError(
            f"formal parser was not loaded from the issue worktree: {loaded_parser_path}"
        )
    expected = _expected_runtime_identity(profile, source_revision=args.source_revision)
    if args.container_image_id != EXPECTED_CONTAINER_IMAGE_ID:
        raise ValueError("formal parser container image differs from its pinned image")
    if args.container_network != "none":
        raise ValueError("formal parser must run with Docker networking disabled")
    if args.parser_max_memory_bytes != EXPECTED_PARSER_MAX_MEMORY_BYTES:
        raise ValueError("formal parser memory limit differs from its pinned limit")
    if expected["parser_max_concurrency"] != EXPECTED_PARSER_MAX_CONCURRENCY:
        raise ValueError("formal parser concurrency differs from its pinned limit")
    if expected["evidence_runner_path"] != EVIDENCE_RUNNER_PATH:
        raise ValueError("formal evidence runner path differs from its pinned path")
    return expected


def _parse_case_stdout(case: dict[str, Any]) -> dict[str, Any]:
    coverage = case["parser_coverage"]
    value_comparison = coverage.get("standard_value_comparison") or {}
    value_counts = (
        "source_standard_fact_occurrences",
        "source_standard_unit_fact_occurrences",
        "source_standard_unitless_fact_occurrences",
        "value_comparison_checked",
        "value_matches",
        "value_mismatches",
        "value_comparison_unsupported",
        "parser_fact_not_unique",
    )
    return {
        "accession": case["accession"],
        "source_sha256": case["source_availability"]["html_sha256"],
        "status": coverage["status"],
        "parser_report_digest": coverage.get("parser_report_digest"),
        "standard_value_comparison": {
            **{key: value_comparison.get(key, 0) for key in value_counts},
            "unsupported_value_transform_counts": value_comparison.get(
                "unsupported_value_transform_counts", {}
            ),
        },
    }


def _stage_filing_package(
    archive_path: Path, staging: Path, *, source_uri: str, raw_html: bytes
) -> Path:
    filing_name = Path(urlsplit(source_uri).path).name
    if not filing_name:
        raise ValueError("captured SEC URI has no filing filename")
    extract_resources(archive_path, staging)
    entrypoint = staging / filing_name
    entrypoint.write_bytes(raw_html)
    return entrypoint


def _parse_mode(args: argparse.Namespace) -> int:
    evidence_dir = args.evidence_dir.resolve()
    if evidence_dir.exists():
        raise ValueError(
            f"evidence output already exists; refusing to overwrite: {evidence_dir}"
        )
    if args.taxonomy_cache is None or args.resources_root is None:
        raise ValueError("parse mode requires --taxonomy-cache and --resources-root")
    taxonomy_cache = args.taxonomy_cache.resolve()
    profile = _build_profile(args.resources_root)
    resource_pins, manifest_summary = _load_resource_pins()
    resource_inventory_raw = canonical_bytes(
        {
            "schema": "fundamental.issue-507-taxonomy-resource-pins.v1",
            "resources": [resource_pins[uri] for uri in sorted(resource_pins)],
        }
    )
    resource_inventory_gzip = gzip.compress(
        resource_inventory_raw, compresslevel=9, mtime=0
    )
    cache_identity = _cache_summary(
        taxonomy_cache=taxonomy_cache,
        resource_pins=resource_pins,
        manifest_summary=manifest_summary,
    )
    entry_map, capture_sha256 = _capture_entries()
    evidence_dir.mkdir(parents=True, exist_ok=True)
    cases_dir = evidence_dir / "reports"
    cases_dir.mkdir(exist_ok=True)
    (evidence_dir / "resource-pins.json.gz").write_bytes(resource_inventory_gzip)
    case_results = []
    parser_refusals = []
    for case in CASES:
        html_entry, archive_entry, html_path, archive_path = _source_case(
            case, entry_map
        )
        raw_html = html_path.read_bytes()
        original = original_inventory(raw_html, archive_path)
        document, source_facts = _source_fact_inventory(raw_html, original)
        imports = _direct_import_pins(
            original=original,
            resource_pins=resource_pins,
            taxonomy_cache=taxonomy_cache,
        )
        transitive_imports = _dts_dependency_closure(
            original=original,
            resource_pins=resource_pins,
            taxonomy_cache=taxonomy_cache,
        )
        with tempfile.TemporaryDirectory(prefix="issue-507-dts-") as temporary:
            staging = Path(temporary) / case["accession"]
            staging.mkdir()
            entrypoint = _stage_filing_package(
                archive_path,
                staging,
                source_uri=html_entry["uri"],
                raw_html=raw_html,
            )
            try:
                report = arelle_parser.parse_filing_offline(
                    entrypoint,
                    profile=profile,
                    taxonomy_version="us-gaap-2020-2026",
                    taxonomy_cache_dir=taxonomy_cache,
                    source_content_hash=html_entry["sha256"],
                    resource_policy=ParserResourcePolicy(
                        max_memory_bytes=args.parser_max_memory_bytes,
                        max_concurrency=1,
                    ),
                )
            except ArelleParserError as error:
                refusal = {
                    "accession": case["accession"],
                    "type": type(error).__name__,
                    "code": error.code,
                    "message": str(error),
                }
                parser_refusals.append(refusal)
                case_results.append(
                    _refused_case_evidence(
                        case=case,
                        entry_map=entry_map,
                        resource_pins=resource_pins,
                        taxonomy_cache=taxonomy_cache,
                        error=error,
                    )
                )
                continue
            report_raw = canonical_bytes(report.model_dump(mode="json"))
            report_xz = lzma.compress(
                report_raw,
                format=lzma.FORMAT_XZ,
                check=lzma.CHECK_SHA256,
                preset=9,
            )
            report_filename = f"{case['accession']}.parser-report.json.xz"
            (cases_dir / report_filename).write_bytes(report_xz)
            case_result = _case_evidence(
                case=case,
                entry_map=entry_map,
                resource_pins=resource_pins,
                taxonomy_cache=taxonomy_cache,
                report=report,
                original=original,
                document=document,
                source_facts=source_facts,
                imports=imports,
                transitive_imports=transitive_imports,
            )
            case_result["parser_coverage"]["parser_report_raw_sha256"] = _sha256(
                report_raw
            )
            case_result["parser_coverage"]["parser_report_xz_sha256"] = _sha256(
                report_xz
            )
            case_result["parser_coverage"]["parser_report_digest"] = (
                report.replay_digest()
            )
            case_result["parser_coverage"]["source_parser_fact_identity_comparison"] = (
                _fact_comparison(
                    original=original,
                    document=document,
                    source_facts=source_facts,
                    report=report,
                )
            )
            case_result["parser_coverage"]["standard_value_comparison"] = (
                _standard_value_comparison(source_facts=source_facts, report=report)
            )
            case_results.append(case_result)
    result = {
        "schema": "fundamental.issue-507-dts-evidence.v1",
        "issue": 507,
        "status": "evidence_complete_with_parser_refusals"
        if parser_refusals
        else "evidence_complete_with_recorded_partial_results",
        "source_capture_manifest_sha256": capture_sha256,
        "prior_evidence": PRIOR_EVIDENCE,
        "parser_refusals": parser_refusals,
        "taxonomy_cache": cache_identity,
        "resource_inventory": {
            "file": "resource-pins.json.gz",
            "resource_count": len(resource_pins),
            "raw_sha256": _sha256(resource_inventory_raw),
            "gzip_sha256": _sha256(resource_inventory_gzip),
        },
        "runtime": _runtime_identity(args, profile),
        "resource_hashes": {
            "edgar_plugin_sha256": profile.edgar_plugin_sha256,
            "xule_plugin_sha256": profile.xule_plugin_sha256,
            "dqc_default_ruleset_sha256": profile.dqc_ruleset_sha256,
            "dqc_catalog_sha256": _sha256(
                (args.resources_root / "v31/catalog.json").read_bytes()
            ),
            "dqc_us_gaap_2023_selected_sha256": EXPECTED_DQC_US_GAAP_2023_SHA256,
        },
        "cases": case_results,
        "non_execution": {
            "identity_resolution": "not_run",
            "mapping": "not_run",
            "accounting_semantics": "not_evaluated_by_parser_only_evidence",
            "calculation": "not_run",
            "statement_release": "not_run",
        },
    }
    result_bytes = canonical_bytes(result) + b"\n"
    result_xz = lzma.compress(
        result_bytes,
        format=lzma.FORMAT_XZ,
        check=lzma.CHECK_SHA256,
        preset=9,
    )
    result_path = evidence_dir / "results.json.xz"
    result_path.write_bytes(result_xz)
    manifest_sha256 = _write_bundle_manifest(evidence_dir)
    print(
        json.dumps(
            {
                "issue": 507,
                "status": result["status"],
                "results_path": result_path.as_posix(),
                "results_sha256": _sha256(result_xz),
                "bundle_manifest_sha256": manifest_sha256,
                "resource_count": len(resource_pins),
                "parser_refusal_count": len(parser_refusals),
                "cases": [_parse_case_stdout(case) for case in case_results],
            },
            indent=2,
        )
    )
    return 1 if parser_refusals else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("parse", "replay", "self-test"), required=True
    )
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--taxonomy-cache", type=Path)
    parser.add_argument("--resources-root", type=Path)
    parser.add_argument("--source-revision", default="unknown")
    parser.add_argument("--container-image-id", default="unknown")
    parser.add_argument("--container-network", default="unrestricted")
    parser.add_argument("--bundle-manifest-sha256")
    parser.add_argument(
        "--parser-max-memory-bytes", type=int, default=2 * 1024 * 1024 * 1024
    )
    args = parser.parse_args()
    if args.mode == "parse":
        return _parse_mode(args)
    if args.mode == "replay":
        return _replay_mode(args)
    return _self_test_mode(args)


if __name__ == "__main__":
    raise SystemExit(main())
