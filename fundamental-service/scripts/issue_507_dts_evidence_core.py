"""Run and replay the fixed Tesla 2023 DTS parser evidence for issue #507."""

from __future__ import annotations

import hashlib
import json
import platform
import re
from collections import Counter, deque
from datetime import date
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

from lxml import etree

from fundamental_service import arelle_parser
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
)
from fundamental_service.dqc_applicability import (
    DqcFilingContextV1,
    dqc_applicability_policy_digest,
)
from fundamental_service.dqc_rulesets import DqcRulesetCatalogV1
from fundamental_service.regulatory_validation import (
    bind_dqc_filing_context,
    require_sec_validation_evidence,
)
from fundamental_service.source_errors import SnapshotError
from rebuild_taxonomy_cache import load_delta_manifest, load_manifest

from reproduce_source_coverage import (
    OriginalInventory,
)


REPOSITORY = Path(__file__).resolve().parents[2]
SOURCE_ROOT = REPOSITORY / "fundamental-service/tests/fixtures/sec-edgar"
BASE_MANIFEST_PATHS = (
    REPOSITORY
    / "fundamental-service/tests/fixtures/annual-statements/issue494-sec-taxonomy-resources-part-1.json",
    REPOSITORY
    / "fundamental-service/tests/fixtures/annual-statements/issue494-sec-taxonomy-resources-part-2.json",
)
DELTA_MANIFEST_PATH = (
    REPOSITORY
    / "fundamental-service/tests/fixtures/automatic-admission/issue602-cyd-taxonomy-resource-delta.json"
)
CAPTURE_MANIFEST_PATH = SOURCE_ROOT / "capture_manifest.json"

EXPECTED_CAPTURE_MANIFEST_SHA256 = (
    "b15468dec2c85c163ad3ef86b4ee4b8096bb71aa699f960a3981b235da4f88da"
)
EXPECTED_BASE_CACHE_SHA256 = (
    "fbcd82b406a2420f37bf17c7afc8baa823e7cfadd2308ccb8bfecf88648a9691"
)
EXPECTED_CACHE_SHA256 = (
    "ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82"
)
EXPECTED_PROFILE_ID = "sec-efm-us-dqc-v31.0.3"
EXPECTED_PROFILE_DIGEST = (
    "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
)
EXPECTED_EDGAR_SHA256 = (
    "054a21fa824797787acc2c6e98af4bb040c51bbee41b613cee1793db8fd144af"
)
EXPECTED_XULE_SHA256 = (
    "63123d67048019e3c49a0efde0e0aa8ec3eba0fc971da56ebd96dea8e40cd713"
)
EXPECTED_DQC_DEFAULT_SHA256 = (
    "0eb33d095ac0ae08f01c508526b35523534659d661bc62873ac1400deec87930"
)
EXPECTED_DQC_US_GAAP_2023_SHA256 = (
    "25114f8810ad4650d37f0c0e973e243378902c5cccc828e1bf4b12507d089059"
)
EXPECTED_CONTAINER_IMAGE_ID = (
    "sha256:c4acfec35c905d43ceba333beb3a1dc07c1e4cd6b206a3726d4aa3ff87b31c8a"
)
EXPECTED_PARSER_MAX_MEMORY_BYTES = 2 * 1024 * 1024 * 1024
EXPECTED_PARSER_MAX_CONCURRENCY = 1
PARSER_SOURCE_PATH = "fundamental-service/src/fundamental_service/arelle_parser.py"
EVIDENCE_RUNNER_PATH = "fundamental-service/scripts/issue_507_dts_evidence.py"

CASES: tuple[dict[str, Any], ...] = (
    {
        "case_id": "tsla-fy2023-original",
        "accession": "0001628280-24-002390",
        "html": "tesla-2024-original-tsla-20231231.htm",
        "archive": "tesla-2024-original-0001628280-24-002390-xbrl.zip",
        "form": "10-K",
        "period_end": "2023-12-31",
        "amendment_scope": None,
        "amends_accession": None,
        "filing_date": "2024-01-29",
    },
    {
        "case_id": "tsla-fy2024-amendment",
        "accession": "0001104659-25-042659",
        "html": "tesla-2025-amendment-tm252787d2_10ka.htm",
        "archive": "tesla-2025-amendment-0001104659-25-042659-xbrl.zip",
        "form": "10-K/A",
        "period_end": "2024-12-31",
        "amendment_scope": "unknown",
        "amends_accession": "0001628280-25-003063",
        "filing_date": "2025-04-30",
    },
)

ORACLE_FACTS: tuple[dict[str, Any], ...] = (
    {
        "accession": "0001628280-24-002390",
        "element_id": "f-71",
        "concept": "us-gaap:Assets",
        "context_id": "c-5",
        "expected_value": "106618000000",
        "expected_unit": "iso4217:USD",
        "expected_decimals": "-6",
        "expected_scale": 6,
        "expected_instant": "2023-12-31",
        "oracle_source": "docs/acceptance/issue-613-acceptance.md",
    },
    {
        "accession": "0001628280-24-002390",
        "element_id": "f-89",
        "concept": "us-gaap:Liabilities",
        "context_id": "c-5",
        "expected_value": "43009000000",
        "expected_unit": "iso4217:USD",
        "expected_decimals": "-6",
        "expected_scale": 6,
        "expected_instant": "2023-12-31",
        "oracle_source": "docs/acceptance/issue-613-acceptance.md",
    },
    {
        "accession": "0001628280-24-002390",
        "element_id": "f-121",
        "concept": "us-gaap:StockholdersEquity",
        "context_id": "c-5",
        "expected_value": "62634000000",
        "expected_unit": "iso4217:USD",
        "expected_decimals": "-6",
        "expected_scale": 6,
        "expected_instant": "2023-12-31",
        "oracle_source": "docs/acceptance/issue-613-acceptance.md",
    },
    {
        "accession": "0001628280-24-002390",
        "element_id": "f-145",
        "concept": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "context_id": "c-1",
        "expected_value": "96773000000",
        "expected_unit": "iso4217:USD",
        "expected_decimals": "-6",
        "expected_scale": 6,
        "expected_period_start": "2023-01-01",
        "expected_period_end": "2023-12-31",
        "oracle_source": "docs/acceptance/issue-602-acceptance.md",
    },
    {
        "accession": "0001628280-24-002390",
        "element_id": "f-181",
        "concept": "us-gaap:OperatingIncomeLoss",
        "context_id": "c-1",
        "expected_value": "8891000000",
        "expected_unit": "iso4217:USD",
        "expected_decimals": "-6",
        "expected_scale": 6,
        "expected_period_start": "2023-01-01",
        "expected_period_end": "2023-12-31",
        "oracle_source": "docs/acceptance/issue-602-acceptance.md",
    },
)

PRIOR_EVIDENCE: dict[str, Any] = {
    "issue": 493,
    "pull_request": 508,
    "portable_result_url": "https://github.com/sosodennis/value-investment-agent/releases/download/issue-493-source-coverage-v1/issue493-evidence-v1.tar.gz",
    "portable_archive_sha256": "512ab606420e002b42130f3baa68f4d36c9abae8cce5036dcef16a655fcfdcaf",
    "result_json_sha256": "639d63ae43cd4d3931aedee3845c577e8eed42cd1369efaa5b7dafe07e4a88ea",
    "calculation_qualification": "SEC_VALIDATION_REQUIRED",
    "not_merged_with_current_cases": True,
    "tesla_cases": [
        {
            "accession": "0001628280-24-002390",
            "source_sha256": "450428c73c70775ccc288b2ac48ac2d6b81a128357fe6e92f0cf3ab76a05322e",
            "archive_sha256": "078b4b6ecfcb19653af5b75e87435104eb015094da70c050d9c568e1a43d1ec4",
            "parser_fact_count": 276,
            "parser_fact_digest": "807b30b640d8ebecb217e37220591d1a162f93601bab2d17630c68ccc3d40661",
            "status": "partial",
            "parsed_namespace_inventory": ["http://www.tesla.com/20231231"],
            "interpretation": "The old parser did not read the original US-GAAP and DEI facts. This is not evidence that Tesla omitted those facts.",
        },
        {
            "accession": "0001104659-25-042659",
            "source_sha256": "ac21201742aa3e815678e0f1dad7605b9f659423966981497b1e1e285233a432",
            "archive_sha256": "90f1933fa37f4937af8a88f70206274b2e6594496f27ed16445f807469761036",
            "parser_fact_count": 0,
            "parser_fact_digest": "a5126e3003d530455ad39b7cd74c1b932988a54fc5464aa600a0cfd7334e97a4",
            "status": "unsupported",
            "amendment_scope": "unknown",
            "amends_accession": "0001628280-25-003063",
            "parent_included": False,
            "interpretation": "The old parser read no facts from this Part III amendment. Neither its parent filing nor the Tesla FY2023 facts fill this gap.",
        },
    ],
}

INLINE_NAMESPACES = {
    "http://www.xbrl.org/2013/inlineXBRL",
    "http://www.xbrl.org/2008/inlineXBRL",
}
XBRLI_NAMESPACE = "http://www.xbrl.org/2003/instance"
XBRLDI_NAMESPACE = "http://xbrl.org/2006/xbrldi"
STANDARD_NAMESPACE_PREFIXES = ("http://fasb.org/", "http://xbrl.sec.gov/")


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _resource_cache_path(uri: str) -> Path:
    parsed = urlsplit(uri)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"taxonomy resource URI is invalid: {uri}")
    return Path(parsed.scheme) / parsed.netloc / PurePosixPath(parsed.path.lstrip("/"))


def _load_resource_pins() -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    relative_base_paths = [
        Path(path.relative_to(REPOSITORY).as_posix()) for path in BASE_MANIFEST_PATHS
    ]
    base_manifest_summary = []
    for path in BASE_MANIFEST_PATHS:
        raw = path.read_bytes()
        base_manifest_summary.append(
            {
                "path": path.relative_to(REPOSITORY).as_posix(),
                "sha256": _sha256(raw),
            }
        )
    delta_raw = DELTA_MANIFEST_PATH.read_bytes()
    if Path.cwd().resolve() != REPOSITORY:
        raise ValueError(
            "existing taxonomy builder requires the repository root as cwd"
        )
    base = load_manifest(relative_base_paths)
    if base.cache_sha256 != EXPECTED_BASE_CACHE_SHA256:
        raise ValueError("base pinned taxonomy cache hash changed")
    manifest = load_delta_manifest(
        relative_base_paths,
        Path(DELTA_MANIFEST_PATH.relative_to(REPOSITORY).as_posix()),
    )
    if manifest.cache_sha256 != EXPECTED_CACHE_SHA256:
        raise ValueError("rebuilt taxonomy cache differs from the committed cache pin")
    resources = {
        item.uri: item.model_dump(mode="json", exclude_none=True)
        for item in manifest.resources
    }
    return resources, {
        "base_manifests": base_manifest_summary,
        "base_cache_sha256": EXPECTED_BASE_CACHE_SHA256,
        "base_resource_count": len(base.resources),
        "delta_manifest": {
            "path": DELTA_MANIFEST_PATH.relative_to(REPOSITORY).as_posix(),
            "sha256": _sha256(delta_raw),
            "resource_count": len(manifest.resources) - len(base.resources),
        },
        "resource_count": len(manifest.resources),
        "cache_sha256": manifest.cache_sha256,
    }


def _capture_entries() -> tuple[dict[str, dict[str, Any]], str]:
    raw = CAPTURE_MANIFEST_PATH.read_bytes()
    if _sha256(raw) != EXPECTED_CAPTURE_MANIFEST_SHA256:
        raise ValueError("SEC capture manifest hash changed")
    manifest = json.loads(raw)
    return {item["path"]: item for item in manifest["sources"]}, _sha256(raw)


def _cache_summary(
    *,
    taxonomy_cache: Path,
    resource_pins: dict[str, dict[str, Any]],
    manifest_summary: dict[str, Any],
) -> dict[str, Any]:
    actual_hash = arelle_parser._directory_hash(taxonomy_cache)
    if actual_hash != EXPECTED_CACHE_SHA256:
        raise ValueError(f"rebuilt taxonomy cache hash differs: {actual_hash}")
    resources_2023 = [item for uri, item in resource_pins.items() if "/2023/" in uri]
    return {
        "taxonomy_version": "us-gaap-2020-2026",
        "builder_source": {
            "path": "fundamental-service/scripts/rebuild_taxonomy_cache.py",
            "sha256": _sha256(
                (
                    REPOSITORY / "fundamental-service/scripts/rebuild_taxonomy_cache.py"
                ).read_bytes()
            ),
        },
        "cache_sha256": actual_hash,
        "manifest_files": manifest_summary,
        "resource_count": manifest_summary["resource_count"],
        "total_resource_bytes": sum(
            item["byte_size"] for item in resource_pins.values()
        ),
        "edition_2023_resource_count": len(resources_2023),
        "edition_2023_resource_bytes": sum(
            item["byte_size"] for item in resources_2023
        ),
        "source": "existing issue-494 pinned manifests plus issue-602 CYD 2024 delta",
        "network_fallback_used": False,
    }


def _evidence_tool_source_hashes() -> dict[str, str]:
    paths = (
        "fundamental-service/scripts/issue_507_dts_evidence.py",
        "fundamental-service/scripts/issue_507_dts_evidence_core.py",
        "fundamental-service/scripts/issue_507_dts_classification.py",
        "fundamental-service/scripts/issue_507_dts_fact_identity.py",
        "fundamental-service/scripts/issue_507_dts_fact_values.py",
        "fundamental-service/scripts/issue_507_dts_replay.py",
        "fundamental-service/scripts/issue_507_dts_source_inventory.py",
        "fundamental-service/scripts/reproduce_source_coverage.py",
        "fundamental-service/scripts/rebuild_taxonomy_cache.py",
        "fundamental-service/src/fundamental_service/arelle_parser.py",
    )
    return {path: _sha256((REPOSITORY / path).read_bytes()) for path in paths}


def _expected_runtime_identity(
    profile: ArelleValidationProfileV1, *, source_revision: str
) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-f]{40}", source_revision):
        raise ValueError("issue #507 runtime source revision must be a full commit SHA")
    source_hashes = _evidence_tool_source_hashes()
    parser_source_sha256 = source_hashes[PARSER_SOURCE_PATH]
    return {
        "evidence_runner_path": EVIDENCE_RUNNER_PATH,
        "evidence_runner_sha256": source_hashes[EVIDENCE_RUNNER_PATH],
        "evidence_tool_source_hashes": source_hashes,
        "parser_source_revision": source_revision,
        "parser_source_file_sha256": parser_source_sha256,
        "parser_module_path": PARSER_SOURCE_PATH,
        "parser_module_source_sha256": parser_source_sha256,
        "python_version": platform.python_version(),
        "pydantic_version": version("pydantic"),
        "arelle_release_version": version("arelle-release"),
        "isodate_version": version("isodate"),
        "validation_profile_id": profile.profile_id,
        "validation_profile_digest": profile.digest(),
        "container_image_id": EXPECTED_CONTAINER_IMAGE_ID,
        "container_network": "none",
        "compose_project": None,
        "published_ports": [],
        "parser_max_memory_bytes": EXPECTED_PARSER_MAX_MEMORY_BYTES,
        "parser_max_concurrency": EXPECTED_PARSER_MAX_CONCURRENCY,
    }


def _build_profile(resources_root: Path) -> ArelleValidationProfileV1:
    resources_root = resources_root.resolve()
    plugin_paths = {
        "edgar_plugin_dir": resources_root / "EDGAR",
        "xule_plugin_dir": resources_root / "xule",
        "dqc_ruleset_path": resources_root / "v31/dqc-us-2024-V31-ruleset.zip",
    }
    dqc_catalog_path = resources_root / "v31/catalog.json"
    catalog_payload = json.loads(dqc_catalog_path.read_bytes())
    for binding in catalog_payload["bindings"]:
        binding["path"] = str(resources_root / "v31" / Path(binding["path"]).name)
    catalog = DqcRulesetCatalogV1.model_validate(catalog_payload)
    resource_hashes = {
        "edgar_plugin_sha256": arelle_parser._directory_hash(
            plugin_paths["edgar_plugin_dir"]
        ),
        "xule_plugin_sha256": arelle_parser._directory_hash(
            plugin_paths["xule_plugin_dir"]
        ),
        "dqc_ruleset_sha256": _sha256(plugin_paths["dqc_ruleset_path"].read_bytes()),
    }
    if resource_hashes != {
        "edgar_plugin_sha256": EXPECTED_EDGAR_SHA256,
        "xule_plugin_sha256": EXPECTED_XULE_SHA256,
        "dqc_ruleset_sha256": EXPECTED_DQC_DEFAULT_SHA256,
    }:
        raise ValueError(f"EFM/XULE/DQC resource identity differs: {resource_hashes}")
    catalog.verify_files()
    profile = ArelleValidationProfileV1(
        profile_id=EXPECTED_PROFILE_ID,
        validation_mode="sec-efm-dqc",
        dqc_ruleset_catalog=catalog,
        dqc_applicability_digest=dqc_applicability_policy_digest("v31.0.3"),
        edgar_plugin_dir=plugin_paths["edgar_plugin_dir"],
        xule_plugin_dir=plugin_paths["xule_plugin_dir"],
        dqc_ruleset_path=plugin_paths["dqc_ruleset_path"],
        edgar_plugin_sha256=resource_hashes["edgar_plugin_sha256"],
        xule_plugin_sha256=resource_hashes["xule_plugin_sha256"],
        dqc_ruleset_sha256=resource_hashes["dqc_ruleset_sha256"],
    )
    if profile.digest() != EXPECTED_PROFILE_DIGEST:
        raise ValueError(f"SEC EFM/DQC profile digest differs: {profile.digest()}")
    return profile


def _source_case(
    case: dict[str, Any], capture_entries: dict[str, dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, Any], Path, Path]:
    html_entry = capture_entries[case["html"]]
    archive_entry = capture_entries[case["archive"]]
    html_path = SOURCE_ROOT / case["html"]
    archive_path = SOURCE_ROOT / case["archive"]
    for path, entry in ((html_path, html_entry), (archive_path, archive_entry)):
        if not path.is_file():
            raise ValueError(f"retained source is missing: {path.name}")
        actual = _sha256(path.read_bytes())
        if actual != entry["sha256"] or path.stat().st_size != entry["bytes"]:
            raise ValueError(f"retained source hash or size differs: {path.name}")
    if (
        html_entry["accession_number"] != case["accession"]
        or archive_entry["accession_number"] != case["accession"]
        or html_entry["form"] != case["form"]
        or archive_entry["form"] != case["form"]
        or html_entry["amendment_scope"] != case["amendment_scope"]
        or archive_entry["amendment_scope"] != case["amendment_scope"]
        or html_entry["amends_accession"] != case["amends_accession"]
        or archive_entry["amends_accession"] != case["amends_accession"]
    ):
        raise ValueError(
            f"retained accession or amendment scope differs: {case['accession']}"
        )
    return html_entry, archive_entry, html_path, archive_path


def _verify_report_identity(
    report: ArelleParseReportV1,
    *,
    expected_source_sha256: str,
    expected_taxonomy_cache_sha256: str,
    expected_profile_digest: str,
) -> None:
    if report.source_content_hash != expected_source_sha256:
        raise ValueError("parser report source hash differs from the retained original")
    if report.taxonomy_cache_hash != expected_taxonomy_cache_sha256:
        raise ValueError(
            "parser report taxonomy cache hash differs from the pinned cache"
        )
    if report.validation_profile.profile_id != EXPECTED_PROFILE_ID:
        raise ValueError(
            "parser report validation profile id differs from the pinned profile"
        )
    if report.validation_profile_digest != expected_profile_digest:
        raise ValueError(
            "parser report validation profile digest differs from the pinned profile"
        )
    if report.parser_version != "2.47.4":
        raise ValueError("parser report Arelle version differs from the pinned release")


def _direct_import_pins(
    *,
    original: OriginalInventory,
    resource_pins: dict[str, dict[str, Any]],
    taxonomy_cache: Path,
) -> list[dict[str, Any]]:
    result = []
    for uri in original.schema_resource_urls:
        pin = resource_pins.get(uri)
        if pin is None:
            raise ValueError(
                f"source DTS import is not pinned by the existing manifests: {uri}"
            )
        cache_path = _resource_cache_path(uri)
        resource_path = taxonomy_cache / cache_path
        if not resource_path.is_file():
            raise ValueError(
                f"pinned source DTS import is missing from the rebuilt cache: {uri}"
            )
        raw = resource_path.read_bytes()
        if len(raw) != pin["byte_size"] or _sha256(raw) != pin["sha256"]:
            raise ValueError(f"pinned source DTS import bytes differ: {uri}")
        result.append(
            {
                "uri": uri,
                "sha256": pin["sha256"],
                "byte_size": pin["byte_size"],
                "cache_path": cache_path.as_posix(),
            }
        )
    return result


def _dts_dependency_closure(
    *,
    original: OriginalInventory,
    resource_pins: dict[str, dict[str, Any]],
    taxonomy_cache: Path,
) -> list[dict[str, Any]]:
    """Resolve transitive schema and linkbase imports from retained pinned bytes."""
    queue = deque(original.schema_resource_urls)
    resolved: dict[str, dict[str, Any]] = {}
    while queue:
        uri = queue.popleft()
        if uri in resolved:
            continue
        pin = resource_pins.get(uri)
        if pin is None:
            raise ValueError(f"transitive source DTS dependency is not pinned: {uri}")
        cache_path = _resource_cache_path(uri)
        resource_path = taxonomy_cache / cache_path
        if not resource_path.is_file():
            raise ValueError(
                f"transitive pinned source DTS dependency is missing: {uri}"
            )
        raw = resource_path.read_bytes()
        if len(raw) != pin["byte_size"] or _sha256(raw) != pin["sha256"]:
            raise ValueError(f"transitive pinned source DTS bytes differ: {uri}")
        resolved[uri] = {
            "uri": uri,
            "sha256": pin["sha256"],
            "byte_size": pin["byte_size"],
            "cache_path": cache_path.as_posix(),
        }
        try:
            document = etree.fromstring(
                raw,
                etree.XMLParser(
                    recover=True,
                    resolve_entities=False,
                    load_dtd=False,
                    no_network=True,
                ),
            )
        except etree.XMLSyntaxError:
            continue
        for element in document.iter():
            if not isinstance(element.tag, str):
                continue
            local_name = etree.QName(element).localname
            candidate = None
            if local_name in {"import", "include", "redefine", "override"}:
                candidate = element.get("schemaLocation")
            elif local_name in {"linkbaseRef", "roleRef", "arcroleRef"}:
                candidate = element.get("{http://www.w3.org/1999/xlink}href")
            if not candidate:
                continue
            base = element.get("{http://www.w3.org/XML/1998/namespace}base")
            resolved_uri = urljoin(urljoin(uri, base or ""), candidate)
            parsed_uri = urlsplit(resolved_uri)
            resolved_uri = urlunsplit(
                (
                    parsed_uri.scheme,
                    parsed_uri.netloc,
                    parsed_uri.path,
                    parsed_uri.query,
                    "",
                )
            )
            if urlsplit(resolved_uri).scheme in {"http", "https"}:
                if resolved_uri not in resource_pins:
                    raise ValueError(
                        f"transitive source DTS dependency is absent from pinned manifests: {resolved_uri}"
                    )
                if resolved_uri not in resolved:
                    queue.append(resolved_uri)
    return [resolved[uri] for uri in sorted(resolved)]


def _validation_summary(
    report: ArelleParseReportV1, case: dict[str, Any]
) -> dict[str, Any]:
    profile_gate: dict[str, Any]
    bound_report = None
    try:
        require_sec_validation_evidence(report)
        profile_gate = {"status": "pass", "refusal_code": None, "refusal_message": None}
        filed_at = case["filing_date"]
        context = DqcFilingContextV1(
            issuer_id="0001318605",
            accession_number=case["accession"],
            filing_date=date.fromisoformat(filed_at),
            policy_digest=dqc_applicability_policy_digest("v31.0.3"),
        )
        bound_report = bind_dqc_filing_context(report, context)
    except SnapshotError as error:
        profile_gate = {
            "status": "refused",
            "refusal_code": getattr(error, "code", type(error).__name__),
            "refusal_message": str(error),
        }
    checked_report = bound_report or report
    dqc_findings = []
    for finding in checked_report.findings:
        if not finding.code.startswith("DQC."):
            continue
        applicability = checked_report.finding_applicability(finding)
        dqc_findings.append(
            {
                "code": finding.code,
                "severity": finding.severity,
                "rule_severity": finding.rule_severity,
                "rule_effective_date": finding.rule_effective_date.isoformat()
                if finding.rule_effective_date is not None
                else None,
                "applicability": applicability.model_dump(mode="json")
                if applicability is not None
                else None,
                "blocks_after_filing_date_binding": checked_report.finding_blocks(
                    finding
                ),
            }
        )
    blocking = checked_report.blocking_finding_codes()
    qualification = (
        "PARSER_VALIDATION_BLOCKED"
        if blocking
        else "SEC_VALIDATION_REQUIRED"
        if profile_gate["status"] != "pass"
        else "not_evaluated"
    )
    return {
        "engine_completion": {
            "validation_mode": report.validation_profile.validation_mode,
            "validation_engines": list(report.validation_engines),
            "validation_evidence": list(report.validation_evidence),
            "network_attempt_count": report.network_attempt_count,
            "offline": report.offline,
        },
        "qualification_gate": profile_gate,
        "dqc_filing_date": case["filing_date"] if bound_report is not None else None,
        "dqc_findings_after_date_binding": dqc_findings,
        "finding_code_counts": dict(
            sorted(Counter(item.code for item in report.findings).items())
        ),
        "blocking_finding_codes_after_applicability": list(blocking),
        "calculation_qualification": qualification,
    }


__all__ = [
    "ArelleParseReportV1",
    "ArelleValidationProfileV1",
    "CASES",
    "ORACLE_FACTS",
    "PRIOR_EVIDENCE",
    "EXPECTED_CACHE_SHA256",
    "EXPECTED_PROFILE_ID",
    "EXPECTED_PROFILE_DIGEST",
    "EXPECTED_DQC_US_GAAP_2023_SHA256",
    "EXPECTED_CAPTURE_MANIFEST_SHA256",
    "CAPTURE_MANIFEST_PATH",
    "REPOSITORY",
    "SOURCE_ROOT",
    "_sha256",
    "_resource_cache_path",
    "_load_resource_pins",
    "_build_profile",
    "_source_case",
    "_verify_report_identity",
    "_direct_import_pins",
    "_dts_dependency_closure",
    "_validation_summary",
]
