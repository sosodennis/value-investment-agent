"""Join Fundamental asset discovery to pinned loader and retention evidence."""

from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from collections import Counter, defaultdict
from datetime import date, datetime
from fnmatch import fnmatchcase
from functools import lru_cache
from pathlib import Path, PurePosixPath

from scripts.fundamental_asset_reference_audit import build_inventory
from scripts.inventory_repository_guidance import (
    LEDGER,
    archived_qualification_tree,
    read_review,
)
from scripts.inventory_repository_guidance import build_inventory as review_paths
from scripts.inventory_repository_guidance import tree as guidance_tree

PACKAGE = "fundamental-service/src/fundamental_service"
RESOURCES = f"{PACKAGE}/resources"
LOADER = f"{PACKAGE}/retained_annual_mapping.py"
PROJECT = "fundamental-service/pyproject.toml"
AUDIT = "scripts/fundamental_asset_reference_audit.py"
WORKFLOW = ".github/workflows/monorepo-contract-gates.yml"
EVIDENCE = "docs/acceptance/issue-500-evidence"
ARCHIVE = f"{EVIDENCE}/archive-index.json"
DIGEST_AUDIT = "docs/acceptance/issue-698/qualification-audit.json"
QUARTERLY_FIXTURES = "fundamental-service/tests/fixtures/quarterly-statements"
QUARTERLY_MANIFEST = f"{QUARTERLY_FIXTURES}/issue495-golden-manifest.json"
QUARTERLY_REFERENCE = (
    "fundamental-service/scripts/reproduce_fiscal_statement_sources.py"
)
QUARTERLY_PROJECTION_TEST = (
    "fundamental-service/tests/test_fiscal_statement_projection.py"
)
QUARTERLY_PROJECTION_NODE = "test_all_frozen_quarter_and_ttm_cells"
QUARTERLY_REFERENCE_TEST = (
    "fundamental-service/tests/test_issue495_fiscal_statement_reference.py"
)
QUARTERLY_TEST_READS = {
    "golden/sources/*.json": (
        QUARTERLY_REFERENCE_TEST,
        "test_cohort_basis_and_availability_covers_every_published_cell",
    ),
    "basis/aapl-historical-2023-09-30.json": (
        QUARTERLY_REFERENCE_TEST,
        "test_only_reviewed_apple_q4_rows_point_to_the_proof",
    ),
    "issue495-boundary-cases.json": (
        QUARTERLY_REFERENCE_TEST,
        "test_base_proves_q1_q2_q3_q4_and_ttm",
    ),
    "issue495-row-policy.json": (
        QUARTERLY_PROJECTION_TEST,
        "test_policy_matches_frozen_25_row_aggregation_contract",
    ),
    "issue495-golden-manifest.json": (
        QUARTERLY_REFERENCE_TEST,
        "test_cohort_basis_and_availability_covers_every_published_cell",
    ),
}
CASH_FIXTURES = "fundamental-service/tests/fixtures/cash-continuations"
CASH_ORACLES = f"{CASH_FIXTURES}/oracles"
CASH_COHORT = f"{CASH_FIXTURES}/issue639-cohort.json"
CASH_ACCEPTANCE = "docs/acceptance/issue-639-runtime.json"
CASH_VERIFIER = "fundamental-service/scripts/cash_continuations.py"
PROVIDER_VERIFIER = "fundamental-service/scripts/provider_baseline.py"
PROVIDER_FIXTURES = "fundamental-service/tests/fixtures/provider-baseline"
PROVIDER_RESULTS = "docs/acceptance/issue-625-results.json"
PROVIDER_TEST = "fundamental-service/tests/test_provider_baseline.py"
PROVIDER_REPLAY_REVISION = "a4bee375433328d5b074cf5b7bd4a8190fc55f59"
SEC_FIXTURES = "fundamental-service/tests/fixtures/sec-edgar"
SEC_CAPTURE = f"{SEC_FIXTURES}/capture_manifest.json"
SEC_DTS_READER = "fundamental-service/scripts/issue_507_dts_evidence_core.py"
PUBLIC_SOURCE_FIXTURES = "fundamental-service/tests/fixtures/public-sources"
PUBLIC_SOURCE_MANIFEST = f"{PUBLIC_SOURCE_FIXTURES}/manifest.json"
SOURCE_COVERAGE = "fundamental-service/tests/fixtures/source-coverage"
SOURCE_COVERAGE_MANIFEST = f"{SOURCE_COVERAGE}/issue493-evidence.json"
SOURCE_COVERAGE_GUIDE = "fundamental-service/docs/reproduce-source-coverage.md"
ANNUAL_FIXTURES = "fundamental-service/tests/fixtures/annual-statements"
ANNUAL_TAXONOMY_BASE = tuple(
    f"{ANNUAL_FIXTURES}/issue494-sec-taxonomy-resources-part-{part}.json"
    for part in (1, 2)
)
ANNUAL_TAXONOMY_DELTA = f"{ANNUAL_FIXTURES}/issue522-ecd-taxonomy-resource-delta.json"
EQUITY_RECONCILIATION = "fundamental-service/tests/fixtures/equity-reconciliation"
ISSUE613_ORACLE = f"{EQUITY_RECONCILIATION}/issue613-seen-oracle.json"
ISSUE613_ACCEPTANCE = "docs/acceptance/issue-613-acceptance.md"
ISSUE613_RUNTIME = "docs/acceptance/issue-613-runtime.json"
VERIFICATION_FIXTURES = "fundamental-service/tests/fixtures/verification"
GOLDEN_COHORT = f"{VERIFICATION_FIXTURES}/golden_cohort.json"
VERIFICATION_GATE = "fundamental-service/src/fundamental_service/verification_gate.py"
VERIFICATION_TEST = "fundamental-service/tests/test_verification.py"
CVR_CURRENT_DEBT_FIXTURE = (
    "fundamental-service/tests/fixtures/issue500-cvr-current-debt-source-evidence.json"
)
CVR_CURRENT_DEBT_OWNER_TEST = (
    "fundamental-service/tests/test_cvr_current_debt_mapping.py"
)
CVR_QUARTERLY_OWNER_TEST = (
    "fundamental-service/tests/test_quarterly_current_debt_mapping.py"
)
CVR_PUBLIC_MAPPING_TEST = (
    "fundamental-service/tests/test_quarterly_mapping_operation.py"
)
CVR_FACT_SET_TEST = "fundamental-service/tests/test_quarterly_capital_fact_set.py"
CVR_V31_FIXTURE_REVISION = "a8354012b4352db9c9a6ec8bde729f1a3f6b67d9"
CVR_V31_FIXTURE_SHA256 = (
    "52aff68f3e565f679456f47efbbfc492cdbfccd2b590a921baa24d2efceba16d"
)
CVR_V31_FIXTURE_BLOB = "0e04bbf5017105d2aace7a4e597138395ebfa905"
JURISDICTION_FIXTURES = "fundamental-service/tests/fixtures/jurisdiction"
JURISDICTION_XSD = f"{JURISDICTION_FIXTURES}/dei.xsd"
JURISDICTION_HTML = f"{JURISDICTION_FIXTURES}/original.htm"
JURISDICTION_TEST = "fundamental-service/tests/test_jurisdiction_parser.py"
ANNUAL_TRANSFER_FIXTURE = (
    "fundamental-service/tests/fixtures/retained-annual-transfer/README.md"
)
ANNUAL_TRANSFER_GUIDE = "docs/acceptance/issue-561-retained-annual-transfer.md"
SIMPLE_XBRL = "fundamental-service/tests/fixtures/simple.xbrl"
SIMPLE_XBRL_TEST = "fundamental-service/tests/test_arelle_parser.py"
PARSER_BUDGET_TEST = "fundamental-service/tests/test_parser_process_budget.py"
JURISDICTION_FIXTURES = "fundamental-service/tests/fixtures/jurisdiction"
JURISDICTION_XSD = f"{JURISDICTION_FIXTURES}/dei.xsd"
JURISDICTION_HTML = f"{JURISDICTION_FIXTURES}/original.htm"
JURISDICTION_TEST = "fundamental-service/tests/test_jurisdiction_parser.py"
AUTOMATIC_ADMISSION = "fundamental-service/tests/fixtures/automatic-admission"
CYD_DELTA = f"{AUTOMATIC_ADMISSION}/issue602-cyd-taxonomy-resource-delta.json"
ISSUE602_ORACLE = f"{AUTOMATIC_ADMISSION}/issue602-oracle.json"
ISSUE602_ACCEPTANCE = "docs/acceptance/issue-602-acceptance.md"
ISSUE602_SOURCE_USE = "fundamental-service/docs/source-use-coverage.md"
ISSUE507_CORE = "fundamental-service/scripts/issue_507_dts_evidence_core.py"
ISSUE507_BUILDER = "fundamental-service/scripts/rebuild_taxonomy_cache.py"
ISSUE507_COMMAND = "docs/acceptance/issue-507-evidence/cache-builder-command.json"
ISSUE507_QUALIFICATION = "docs/acceptance/issue-507-evidence/qualification-impact.json"
ISSUE602_FREEZE_REVISION = "2d6bf3e0f2c2f5d5fa05228270b99752d6765fad"
DEVELOPMENT_FIXTURES = "fundamental-service/tests/fixtures/development"
DATA_TRUST_ROOTS = f"{DEVELOPMENT_FIXTURES}/data-release-trust-roots.json"
MODEL_TRUST_ROOTS = f"{DEVELOPMENT_FIXTURES}/model-trust-roots.json"
DATA_TRUST_ROOTS_OWNER = "fundamental-service/src/fundamental_service/data_releases.py"
MODEL_TRUST_ROOTS_OWNER = "fundamental-service/src/fundamental_service/governance.py"
DATA_TRUST_ROOTS_CONSUMERS = (
    "fundamental-service/src/fundamental_service/fiscal_preparation_runtime.py",
    "fundamental-service/src/fundamental_service/statement_preparation_runner.py",
    "fundamental-service/src/fundamental_service/preparation_runner.py",
    "fundamental-service/src/fundamental_service/app.py",
    "compose/verification/docker-compose.issue280-operations.yml",
    "compose/verification/docker-compose.issue373-storage.yml",
    "compose/verification/issue-500-tesla-fy2023.yml",
)
MODEL_TRUST_ROOTS_CONSUMERS = (
    "fundamental-service/src/fundamental_service/governance.py",
    "fundamental-service/src/fundamental_service/app.py",
    "compose/verification/docker-compose.issue280-operations.yml",
    "compose/verification/docker-compose.issue373-storage.yml",
)
CASH_EXPORTER = "fundamental-service/scripts/export_independent_cash_continuation.py"
CASH_TEST = "fundamental-service/tests/test_cash_continuation_caller.py"
CASH_TEST_NODE = "test_verified_source_refusal_does_not_claim_independent_cash_coverage"
CASH_REPLAY_REVISION = "7030d424816d63f01bab7491ba8f705a2dee516f"
BUNDLE = re.compile(rf"^{EVIDENCE}/retained-execution-v(\d+)(?:/|$)")
VERSION = re.compile(r"^issue500-original31b-execution-v(\d+)$")
PIN = re.compile(r"[a-f0-9]{64}")
AUDITED_CATEGORIES = {"package-resource", "test-fixture", "retained-qualification"}
FIRST_BATCH = {40, 45, 49, 53, 54, 55, 56, 64, 69, 70, 71}


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, encoding="utf-8")


def git_blobs(root: Path, revision: str) -> dict[str, str]:
    result = {}
    for entry in git(root, "ls-tree", "-rz", "--full-tree", revision).split("\0"):
        if entry:
            header, path = entry.split("\t", 1)
            _, kind, digest = header.split()
            if kind == "blob":
                result[path] = digest
    return result


def canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def assignment(node: ast.stmt) -> tuple[str, ast.expr] | None:
    if (
        isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    ):
        return node.targets[0].id, node.value
    return None


def strings(node: ast.AST) -> list[str]:
    return [
        item.value
        for item in ast.walk(node)
        if isinstance(item, ast.Constant) and isinstance(item.value, str)
    ]


def owner_attribute(node: ast.AST, attribute: str) -> str | None:
    if (
        isinstance(node, ast.Attribute)
        and node.attr == attribute
        and isinstance(node.value, ast.Name)
    ):
        return node.value.id
    return None


def loader_links(source: str) -> dict[str, dict]:
    """Read the loader's straight-line resource reads, hash pins and closure edges."""
    module = ast.parse(source)
    pins = {
        pair[0]: pair[1].value
        for node in module.body
        if (pair := assignment(node))
        and isinstance(pair[1], ast.Constant)
        and isinstance(pair[1].value, str)
        and PIN.fullmatch(pair[1].value)
    }
    function = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "retained_annual_mapping_policy"
    )
    paths: dict[str, str] = {}
    raw: dict[str, dict] = {}
    parsed: dict[str, str] = {}
    result: dict[str, dict] = {}
    for node in function.body:
        pair = assignment(node)
        if pair:
            name, expression = pair
            literals = [
                value.removeprefix("resources/")
                for value in strings(expression)
                if re.fullmatch(
                    r"(?:resources/)?retained-annual-mapping-31b[\w-]*\.json", value
                )
            ]
            if literals:
                paths[name] = literals.pop()
            if isinstance(expression, ast.Call) and isinstance(
                expression.func, ast.Attribute
            ):
                method = expression.func.attr
                if method == "read_bytes":
                    if isinstance(expression.func.value, ast.Name):
                        paths[name] = paths[expression.func.value.id]
                    filename = paths[name]
                    raw[name] = result[filename] = {
                        "line": node.lineno,
                        "predecessors": [],
                    }
                elif method == "model_validate_json" and isinstance(
                    expression.args[0], ast.Name
                ):
                    parsed[name] = paths[expression.args[0].id]
            continue
        if not isinstance(node, ast.If):
            continue
        for check in ast.walk(node.test):
            if not isinstance(check, ast.Compare) or len(check.comparators) != 1:
                continue
            pin = check.comparators[0]
            if isinstance(pin, ast.Name) and pin.id in pins:
                for call in ast.walk(check.left):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "sha256"
                        and len(call.args) == 1
                        and isinstance(call.args[0], ast.Name)
                        and call.args[0].id in raw
                    ):
                        raw[call.args[0].id].update(
                            pin=pin.id, pinned_sha256=pins[pin.id], pin_line=node.lineno
                        )
        own = {
            owner
            for item in ast.walk(node.test)
            if (owner := owner_attribute(item, "executing_closure_digest")) in parsed
        }
        dependencies = {
            owner
            for item in ast.walk(node.test)
            if (owner := owner_attribute(item, "executing_sources")) in parsed
        }
        for current in own:
            result[parsed[current]]["predecessors"] = sorted(
                {parsed[other] for other in dependencies - {current}}
            )
    if not result or any("pin" not in ref for ref in result.values()):
        raise ValueError("loader resource read has no verified SHA pin")
    return result


def qualification_resources(root: Path, links: dict[str, dict]) -> dict[str, dict]:
    result = {}
    for filename, reference in links.items():
        path = f"{RESOURCES}/{filename}"
        content = (root / path).read_bytes()
        digest = sha256(content)
        if digest != reference["pinned_sha256"]:
            raise ValueError(f"loader pin mismatch: {path}")
        resource = json.loads(content)
        sources = resource["executing_sources"]
        if sha256(canonical_json(sources)) != resource["executing_closure_digest"]:
            raise ValueError(f"executing-source closure mismatch: {path}")
        predecessors = reference["predecessors"]
        if set(predecessors) - result.keys():
            raise ValueError(f"missing or forward predecessor: {path}: {predecessors}")
        result[filename] = {
            "path": path,
            "sha256": digest,
            "identity": resource.get("qualification_id") or resource["approval_id"],
            "executing_sources": sources,
            "executing_closure_digest": resource["executing_closure_digest"],
            "original_certificate_sha256": resource.get("original_certificate_sha256"),
            "qualification_input_digest": resource.get("qualification_input_digest"),
            "qualification_output_digest": resource.get("qualification_output_digest"),
            "predecessors": [
                {"path": result[name]["path"], "sha256": result[name]["sha256"]}
                for name in predecessors
            ],
            "loader_read_line": reference["line"],
            "loader_pin": reference["pin"],
            "loader_pin_line": reference["pin_line"],
        }
    return result


def package_patterns(root: Path) -> list[str]:
    pyproject = tomllib.loads((root / PROJECT).read_text())
    return pyproject["tool"]["setuptools"]["package-data"]["fundamental_service"]


def package_data_matches(path: str, patterns: list[str]) -> bool:
    return any(
        path.count("/") == pattern.count("/") and fnmatchcase(path, pattern)
        for pattern in patterns
    )


def resource_expression_line(
    functions: dict[str, ast.FunctionDef], function: str, expression: str
) -> int:
    expected = ast.dump(ast.parse(expression, mode="eval").body)
    definition = functions.get(function)
    for node in ast.walk(definition) if definition else ():
        if isinstance(node, ast.expr) and ast.dump(node) == expected:
            return node.lineno
    raise ValueError(f"missing resource reader expression in {function}: {expression}")


def fiscal_original_receipt(
    root: Path, blobs: dict[str, str], scope: dict
) -> dict | None:
    accession = scope["accession_number"]
    path = f"{QUARTERLY_FIXTURES}/golden/sources/{accession}.json"
    if path not in blobs:
        return None
    raw = (root / path).read_bytes()
    if sha256(raw) != scope["reviewed_source_digest"]:
        raise ValueError(f"reviewed fiscal original digest mismatch: {path}")

    original = json.loads(raw)["source"]
    if (
        any(
            original[key] != scope[key]
            for key in ("accession_number", "issuer_id", "form", "primary_document")
        )
        or original["reported_period_end"] != scope["report_date"]
        or datetime.fromisoformat(original["accepted_at"])
        != datetime.fromisoformat(scope["accepted_at"])
    ):
        raise ValueError(f"reviewed fiscal original identity mismatch: {path}")

    receipts = {}
    for role, digest, media_type in (
        ("xbrl_archive", scope["archive_sha256"], "application/zip"),
        ("primary_document", original["primary_html_sha256"], "text/html"),
    ):
        matches = [
            row for row in original["response_receipts"] if role in row["response_role"]
        ]
        if len(matches) != 1:
            raise ValueError(
                f"reviewed fiscal original needs one {role} receipt: {path}"
            )
        receipt = matches[0]
        if (
            receipt["content_hash"] != digest
            or receipt["media_type"] != media_type
            or receipt["http_status"] != 200
            or receipt["received_size"] <= 0
            or not receipt["uri"]
            or receipt["scope"]["accession_number"] != accession
            or receipt["scope"]["cik"] != scope["issuer_id"]
        ):
            raise ValueError(
                f"reviewed fiscal original {role} receipt mismatch: {path}"
            )
        receipts[role] = receipt
    archive = receipts["xbrl_archive"]
    if receipts["primary_document"]["scope"] != archive["scope"]:
        raise ValueError(f"reviewed fiscal original receipt scopes differ: {path}")
    cutoff = archive["scope"]["valuation_timestamp"]
    if (
        datetime.fromisoformat(scope["accepted_at"]) > datetime.fromisoformat(cutoff)
        or date.fromisoformat(original["filing_date"])
        > datetime.fromisoformat(cutoff).date()
    ):
        raise ValueError(
            f"reviewed fiscal original was unavailable at its cutoff: {path}"
        )

    return {
        "receipt_path": path,
        "receipt_sha256": scope["reviewed_source_digest"],
        "archive": archive,
        "primary_document": receipts["primary_document"],
        "primary_member_sha256": scope["primary_member_sha256"],
        "availability": {
            "accepted_at": scope["accepted_at"],
            "filing_date": original["filing_date"],
            "cutoff": cutoff,
        },
    }


def fiscal_primary_resource_references(
    root: Path,
    blobs: dict[str, str],
    manifest: str,
    registry: dict,
    functions: dict[str, ast.FunctionDef],
    common: dict,
    manifest_read: int,
    scope_read: int,
) -> dict[str, dict]:
    consumer = "fiscal_primary_scopes"
    selection_line = resource_expression_line(functions, consumer, "registry.sources")
    resource_expression_line(functions, consumer, "_resource(item)")
    references = {
        manifest: common
        | {
            "consumer": "fiscal_statement_registry",
            "selection_line": manifest_read,
            "reader": "fiscal_statement_registry",
            "read_line": manifest_read,
            "selection": {"sections": ["sources", "coverage"]},
            "protocol": registry["protocol"],
            "pinned_sha256": None,
            "manifest": None,
        },
    }
    accessions = set()
    if not registry["sources"]:
        raise ValueError(f"empty fiscal source registry: {manifest}")
    for entry in registry["sources"]:
        filename, pin = entry["filename"], entry["sha256"]
        match = re.fullmatch(r"fiscal-scope-(\d{10}-\d{2}-\d{6})\.json", filename)
        if not match:
            raise ValueError(f"unexpected packaged fiscal source name: {filename}")
        accession = match[1]
        if accession in accessions:
            raise ValueError(f"duplicate packaged fiscal source accession: {accession}")
        accessions.add(accession)
        path = f"{RESOURCES}/{filename}"
        if path not in blobs:
            raise ValueError(f"untracked packaged resource: {path}")
        raw = (root / path).read_bytes()
        if sha256(raw) != pin:
            raise ValueError(f"packaged resource pin mismatch: {path}")
        scope = json.loads(raw)
        if (
            scope["accession_number"] != accession
            or scope["protocol"] != "fundamental.fiscal-primary-scope.v1"
        ):
            raise ValueError(f"packaged fiscal source identity mismatch: {path}")
        references[path] = common | {
            "consumer": consumer,
            "selection_line": selection_line,
            "reader": "_resource",
            "read_line": scope_read,
            "selection": {
                key: scope[key]
                for key in ("accession_number", "issuer_id", "report_date", "form")
            },
            "protocol": scope["protocol"],
            "pinned_sha256": pin,
            "manifest": manifest,
            "reviewed_original": fiscal_original_receipt(root, blobs, scope),
        }
    return references


def source_functions(root: Path, path: str) -> dict[str, ast.FunctionDef]:
    tree = ast.parse((root / path).read_text())
    return {
        node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
    }


def reviewed_runtime_profiles(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    references = {}
    for filename, module, reader, consumer_module, consumer, call, test, keys in (
        (
            "health-input-registry-v1.json",
            "health_inputs",
            "mapping_profile",
            "health_inputs",
            "supplemental_inputs",
            "mapping_profile()",
            "test_health_metrics.py::test_supplement_selector_preserves_precision_and_rejects_source_defects",
            [
                "issuer_id",
                "accession_number",
                "primary_sha256",
                "cutoff",
                "dates",
                "unit",
            ],
        ),
        (
            "peer-cohort-ev-annual-v1.json",
            "peer_publications",
            "peer_cohort",
            "application/service",
            "prepare_peer_comparison",
            "peer_cohort(request.cohort_id)",
            "test_peer_comparison.py::test_served_selection_citations_contain_authored_summaries_not_raw_excerpts",
            ["cohort_id"],
        ),
        (
            "segment-input-registry-v1.json",
            "segment_inputs",
            "segment_mapping_profile",
            "segment_inputs",
            "segment_inputs",
            "segment_mapping_profile()",
            "test_segment_analysis.py::test_mapping_missing_and_conflicting_facts_are_source_failures",
            ["issuer_id", "currency", "accession_number", "primary_sha256", "cutoff"],
        ),
    ):
        path = f"{RESOURCES}/{filename}"
        if path not in blobs:
            raise ValueError(f"untracked packaged resource: {path}")
        owner = f"{PACKAGE}/{module}.py"
        caller = f"{PACKAGE}/{consumer_module}.py"
        read_line = resource_expression_line(
            source_functions(root, owner),
            reader,
            f'files("fundamental_service").joinpath("resources/{filename}").read_bytes()',
        )
        data = json.loads((root / path).read_bytes())
        references[path] = {
            "owner_path": owner,
            "consumer_path": caller,
            "consumer": consumer,
            "selection_line": resource_expression_line(
                source_functions(root, caller), consumer, call
            ),
            "reader": reader,
            "read_line": read_line,
            "selection": {"keys": keys, "cohort_id": data.get("cohort_id")},
            "protocol": data.get("protocol"),
            "pinned_sha256": None,
            "integrity": "The owner validates the typed JSON. The registry records the raw SHA.",
            "manifest": None,
            "test_node": f"fundamental-service/tests/{test}",
        }
    path, evidence = deployed_source_use_reference(root, blobs)
    references[path] = evidence
    return references


def deployed_source_use_reference(
    root: Path, blobs: dict[str, str]
) -> tuple[str, dict]:
    manifest = "compose/verification/docker-compose.personal-local-sources.json"
    file_key = "FUNDAMENTAL_SOURCE_USE_POLICY_FILE"
    digest_key = "FUNDAMENTAL_SOURCE_USE_POLICY_DIGEST"
    selector = json.loads((root / manifest).read_bytes())["services"][
        "fundamental-service"
    ]["environment"]
    path = selector[file_key].removeprefix("/app/src/")
    expected_path = "fundamental_service/resources/personal-local-source-use-v1.json"
    if path != expected_path or f"fundamental-service/src/{path}" not in blobs:
        raise ValueError("personal-local source policy deployment path is unexpected")
    path = f"fundamental-service/src/{path}"
    data = json.loads((root / path).read_bytes())
    pin = selector[digest_key]
    if sha256(canonical_json(data)) != pin:
        raise ValueError("personal-local source policy pin mismatch")
    owner = f"{PACKAGE}/source_use_deployment.py"
    caller = f"{PACKAGE}/app.py"
    reader = "load_runtime_source_use_policy"
    functions = source_functions(root, owner)
    for expression in (
        f'os.getenv("{file_key}")',
        f'os.getenv("{digest_key}")',
        "policy.digest != expected_digest",
    ):
        resource_expression_line(functions, reader, expression)
    return path, {
        "owner_path": owner,
        "consumer_path": caller,
        "consumer": "create_runtime_app",
        "selection_line": resource_expression_line(
            source_functions(root, caller), "create_runtime_app", f"{reader}()"
        ),
        "reader": reader,
        "read_line": resource_expression_line(
            functions, reader, "Path(file_value).read_bytes()"
        ),
        "selection": {
            "file_env": file_key,
            "digest_env": digest_key,
            "canonical_policy_digest": pin,
        },
        "protocol": data["policy_version"],
        "pinned_sha256": None,
        "integrity": "Opt-in deployment pins the canonical policy digest.",
        "manifest": manifest,
        "test_node": (
            "fundamental-service/tests/test_personal_local_source_policy.py::"
            "test_opt_in_catalog_preserves_market_rules_and_records_owner_scope"
        ),
    }


HISTORICAL_LOADER_SNAPSHOTS = {
    "sec-identity-v1": ("c91302ac096eec6e997c439940443929a4a0b387", {}),
    "v6": (
        "9566bb0bc201402eef7d3ae65ea37face04170f6",
        {"equity_coverage.py": "d904b79c0977fb159271fee1842752be8f35df5e"},
    ),
}


def historical_qualification_resources(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Identify resources needed only by an exact historical loader and source closure."""
    result = {}
    for version, (revision, source_revisions) in HISTORICAL_LOADER_SNAPSHOTS.items():
        filename = f"retained-annual-mapping-31b-execution-500-{version}.json"
        path = f"{RESOURCES}/{filename}"
        if path not in blobs:
            raise ValueError(f"untracked historical qualification: {path}")
        loader_source = git(root, "show", f"{revision}:{LOADER}")
        links = loader_links(loader_source)
        link = links[filename]
        raw = (root / path).read_bytes()
        historical = git(root, "show", f"{revision}:{path}").encode()
        if raw != historical or sha256(raw) != link["pinned_sha256"]:
            raise ValueError(f"historical loader pin mismatch: {path}")
        resource = json.loads(raw)
        sources = resource["executing_sources"]
        if (
            resource["qualification_id"] != f"issue500-original31b-execution-{version}"
            or sha256(canonical_json(sources)) != resource["executing_closure_digest"]
        ):
            raise ValueError(f"historical qualification identity differs: {path}")
        for name, digest in sources.items():
            source_revision = source_revisions.get(name, revision)
            source_path = f"{PACKAGE}/{name}"
            source_bytes = git(
                root, "show", f"{source_revision}:{source_path}"
            ).encode()
            if sha256(source_bytes) != digest:
                raise ValueError(f"historical executing source differs: {source_path}")
        predecessors = []
        for name in link["predecessors"]:
            predecessor = f"{RESOURCES}/{name}"
            predecessor_bytes = git(root, "show", f"{revision}:{predecessor}").encode()
            pin = links[name]["pinned_sha256"]
            if sha256(predecessor_bytes) != pin:
                raise ValueError(f"historical predecessor pin mismatch: {predecessor}")
            predecessors.append(
                {"path": predecessor, "revision": revision, "sha256": pin}
            )
        result[path] = {
            "revision": revision,
            "loader_path": LOADER,
            "loader_sha256": sha256(loader_source.encode()),
            "loader_read_line": link["line"],
            "loader_pin_line": link["pin_line"],
            "identity": resource["qualification_id"],
            "pinned_sha256": link["pinned_sha256"],
            "executing_closure_digest": resource["executing_closure_digest"],
            "executing_source_count": len(sources),
            "original_certificate_sha256": resource["original_certificate_sha256"],
            "source_revisions": source_revisions,
            "predecessors": predecessors,
        }
    return result


def packaged_resource_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind DQC dates and reviewed accounting resources to their installed readers.

    Match the owning reader expressions so a declaration alone cannot prove use.
    A reader rewrite requires reviewing and updating these bindings.
    """
    references = reviewed_runtime_profiles(root, blobs)
    for kind, module, consumer, producer, test_file in (
        (
            "dqc",
            "dqc_applicability",
            "evaluate_dqc_applicability",
            "build_dqc_effective_dates",
            "test_dqc_applicability",
        ),
        (
            "fiscal",
            "fiscal_statement_registry",
            "selected_fiscal_coverage",
            "build_fiscal_statement_registry",
            "test_fiscal_projection_builder",
        ),
    ):
        owner = f"{PACKAGE}/{module}.py"
        producer_path = f"fundamental-service/scripts/{producer}.py"
        test_path = f"fundamental-service/tests/{test_file}.py"
        tree = ast.parse((root / owner).read_text())
        functions = {
            node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)
        }
        manifest = None
        entries = []
        if kind == "dqc":
            constants = dict(pair for node in tree.body if (pair := assignment(node)))
            for prefix, reader, test in (
                (
                    "_CATALOG",
                    "_document_dates",
                    "test_exact_official_assertion_date_uses_original_filing_day",
                ),
                (
                    "_TABLE_CATALOG",
                    "_assertion_dates",
                    "test_official_xule_and_date_table_bind_exact_assertion",
                ),
            ):
                path_variable, pin = f"{prefix}_PATH", f"{prefix}_SHA256"
                (filename,) = (
                    value
                    for value in strings(constants[path_variable])
                    if re.fullmatch(r"dqc-v31-[a-z-]+\.json", value)
                )
                read = resource_expression_line(
                    functions, reader, f"{path_variable}.read_bytes()"
                )
                resource_expression_line(
                    functions, reader, f"hashlib.sha256(raw).hexdigest() != {pin}"
                )
                selection_line = resource_expression_line(
                    functions, consumer, f"{reader}().get(code)"
                )
                entries.append(
                    (
                        filename,
                        ast.literal_eval(constants[pin]),
                        reader,
                        read,
                        selection_line,
                        test,
                    )
                )
        else:
            manifest = f"{RESOURCES}/fiscal-statement-registry-v1.json"
            if manifest not in blobs:
                raise ValueError(f"untracked fiscal coverage manifest: {manifest}")
            manifest_read = resource_expression_line(
                functions,
                "fiscal_statement_registry",
                'files("fundamental_service").joinpath("resources", "fiscal-statement-registry-v1.json").read_bytes()',
            )
            resource_expression_line(
                functions, "fiscal_reviewed_coverage", "registry.coverage"
            )
            resource_expression_line(
                functions, "fiscal_reviewed_coverage", "_resource(item)"
            )
            selection_line = resource_expression_line(
                functions,
                consumer,
                "fiscal_reviewed_coverage(fiscal_statement_registry())",
            )
            resource_expression_line(
                functions,
                consumer,
                "item.issuer_id == discovery.request.cik",
            )
            resource_expression_line(
                functions,
                consumer,
                "tuple(quarter.period.end for quarter in item.quarters) == ends",
            )
            read = resource_expression_line(
                functions,
                "_resource",
                'files("fundamental_service").joinpath("resources", entry.filename).read_bytes()',
            )
            resource_expression_line(
                functions,
                "_resource",
                "hashlib.sha256(raw).hexdigest() != entry.sha256",
            )
            registry = json.loads((root / manifest).read_bytes())
            if (
                registry["protocol"] != "fundamental.fiscal-statement-registry.v1"
                or not registry["coverage"]
            ):
                raise ValueError("unexpected fiscal coverage manifest")
            fiscal_test = "test_reviewed_registry_contains_source_positions_without_expected_amounts"
            common = {
                "owner_path": owner,
                "producer": producer_path,
                "test_node": f"{test_path}::{fiscal_test}",
            }
            references.update(
                fiscal_primary_resource_references(
                    root,
                    blobs,
                    manifest,
                    registry,
                    functions,
                    common,
                    manifest_read,
                    read,
                )
            )
            entries = [
                (
                    entry["filename"],
                    entry["sha256"],
                    "_resource",
                    read,
                    selection_line,
                    fiscal_test,
                )
                for entry in registry["coverage"]
            ]

        for filename, pin, reader, read_line, selection_line, test in entries:
            pattern = (
                r"dqc-v31-[a-z-]+\.json"
                if kind == "dqc"
                else r"fiscal-coverage-[a-zA-Z0-9-]+\.json"
            )
            if not re.fullmatch(pattern, filename):
                raise ValueError(f"unexpected packaged resource name: {filename}")
            path = f"{RESOURCES}/{filename}"
            if path not in blobs:
                raise ValueError(f"untracked packaged resource: {path}")
            if path in references:
                raise ValueError(f"duplicate packaged resource: {path}")
            raw = (root / path).read_bytes()
            if sha256(raw) != pin:
                raise ValueError(f"packaged resource pin mismatch: {path}")
            data = json.loads(raw)
            selection = (
                {
                    "dqc_version": data["dqc_version"],
                    "official_commit": data["official_commit"],
                    "keys": ["assertion_code", "filing_date"],
                }
                if kind == "dqc"
                else {
                    "issuer_id": data["issuer_id"],
                    "period_ends": [
                        quarter["period"]["end"] for quarter in data["quarters"]
                    ],
                }
            )
            references[path] = {
                "owner_path": owner,
                "consumer": consumer,
                "selection_line": selection_line,
                "reader": reader,
                "read_line": read_line,
                "selection": selection,
                "protocol": data["protocol"],
                "pinned_sha256": pin,
                "manifest": manifest,
                "producer": producer_path,
                "test_node": f"{test_path}::{test}",
            }
    return references


def asset_status(
    *, loader: bool, test: bool, retained: bool, archived: bool, packaged: bool
) -> tuple[str, str]:
    if loader:
        return "live/runtime", "The installed loader reads and verifies this resource."
    if retained:
        return (
            "replay/qualification",
            "Keep the retained qualification packet and its receipt.",
        )
    if test:
        return "test", "A test declares the exact asset path."
    if archived:
        return (
            "evidence",
            "Keep the historical evidence at its ledger and Git archive locator.",
        )
    if packaged:
        return "unknown", "Shipped as package data. The runtime consumer is unverified."
    return "unknown", "Keep the asset while its exact consumers are unverified."


def test_consumers(root: Path, paths: dict[str, str]) -> list[tuple[str, str]]:
    result = []
    for path in paths:
        if not path.startswith("fundamental-service/tests/") or not path.endswith(
            ".py"
        ):
            continue
        source = ast.parse((root / path).read_text())
        path_literals = {
            node.right.value
            for node in ast.walk(source)
            if isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Div)
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, str)
        }
        for literal in path_literals:
            if literal.startswith(
                (
                    "fixtures/",
                    f"{EVIDENCE}/retained-execution-",
                    "retained-annual-mapping-31b",
                )
            ):
                result.append((literal, path))
    return sorted(result)


def quarterly_fixture_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind the #495 replay manifest and the projection test's dynamic file reads."""
    if QUARTERLY_MANIFEST not in blobs:
        if any(path.startswith(f"{QUARTERLY_FIXTURES}/") for path in blobs):
            raise ValueError("missing quarterly golden fixture manifest")
        return {}

    if QUARTERLY_REFERENCE not in blobs:
        raise ValueError("missing quarterly fixture reference verifier")
    manifest = json.loads((root / QUARTERLY_MANIFEST).read_bytes())
    if manifest["protocol"] != "issue495-independent-decimal-golden-v1":
        raise ValueError("unexpected quarterly golden fixture manifest protocol")

    @lru_cache
    def test_definitions(path: str) -> dict[str, ast.FunctionDef]:
        if path not in blobs:
            raise ValueError(f"missing quarterly fixture consumer test: {path}")
        return {
            node.name: node
            for node in ast.parse((root / path).read_text()).body
            if isinstance(node, ast.FunctionDef)
        }

    projection = test_definitions(QUARTERLY_PROJECTION_TEST).get(
        QUARTERLY_PROJECTION_NODE
    )
    if projection is None:
        raise ValueError("missing quarterly fixture consumer test")
    case_ids = next(
        (
            ast.literal_eval(decorator.args[1])
            for decorator in projection.decorator_list
            if isinstance(decorator, ast.Call)
            and isinstance(decorator.func, ast.Attribute)
            and decorator.func.attr == "parametrize"
            and len(decorator.args) == 2
            and isinstance(decorator.args[0], ast.Constant)
            and decorator.args[0].value == "case_id"
        ),
        (),
    )
    if not case_ids:
        raise ValueError("quarterly fixture consumer has no fixed case IDs")

    test_reads = {
        pattern: (path, name, "")
        for pattern, (path, name) in QUARTERLY_TEST_READS.items()
    }
    for case_id in case_ids:
        for pattern in (
            f"golden/quarter/{case_id}/*.json",
            f"golden/ttm/{case_id}/*.json",
            f"cases/{case_id}.json",
            f"basis/cohort-{case_id}.json",
            "basis/cohort-filings.json",
        ):
            test_reads.setdefault(
                pattern,
                (QUARTERLY_PROJECTION_TEST, QUARTERLY_PROJECTION_NODE, f"[{case_id}]"),
            )

    def test_reference(name: str) -> dict | None:
        for pattern, (path, function, parameter) in test_reads.items():
            if not package_data_matches(name, [pattern]):
                continue
            definition = test_definitions(path).get(function)
            if definition is None:
                raise ValueError(
                    f"missing quarterly fixture consumer: {path}::{function}"
                )
            return {
                "node_id": f"{path}::{function}{parameter}",
                "line": definition.lineno,
                "selection": pattern,
            }
        return None

    references: dict[str, dict] = {
        QUARTERLY_MANIFEST: {
            "role": "manifest",
            "test_ref": test_reference(PurePosixPath(QUARTERLY_MANIFEST).name),
        }
    }
    for role, entries in (("input", manifest["inputs"]), ("shard", manifest["shards"])):
        for name, entry in entries.items():
            relative = PurePosixPath(name)
            path = f"{QUARTERLY_FIXTURES}/{name}"
            if relative.is_absolute() or ".." in relative.parts or path not in blobs:
                raise ValueError(
                    f"quarterly manifest references an untracked path: {path}"
                )
            if path in references:
                raise ValueError(f"duplicate quarterly manifest path: {path}")
            payload = (root / path).read_bytes()
            digest = entry if role == "input" else entry["sha256"]
            if sha256(payload) != digest or (
                role == "shard" and len(payload) != entry["bytes"]
            ):
                raise ValueError(f"quarterly fixture manifest mismatch: {path}")
            references[path] = {"role": role, "test_ref": test_reference(name)}
    return references


def cash_oracle_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind the #639 replay inputs and retained review artifacts to their owners."""
    cohort_raw = (root / CASH_COHORT).read_bytes()
    cohort = json.loads(cohort_raw)
    cohort_sha = sha256(cohort_raw)
    case_ids = {case["case_id"] for case in cohort["cases"]}
    freeze = cohort["independent_freeze_sha256"]

    def read(relative: str) -> tuple[str, bytes]:
        path = f"{CASH_ORACLES}/{relative}"
        if path not in blobs or not (root / path).is_file():
            raise ValueError(f"untracked or absent cash oracle: {path}")
        return path, (root / path).read_bytes()

    test_tree = source_functions(root, CASH_TEST)
    test_line = resource_expression_line(
        test_tree, CASH_TEST_NODE, "cash_continuations.main()"
    )
    test_ref = {
        "node_id": f"{CASH_TEST}::{CASH_TEST_NODE}",
        "line": test_line,
        "condition": "ISSUE639_REVIEWED_FIXED_COHORT",
    }
    references = {}
    source_digests = {}
    original_digests = {}
    for kind, field, owner, function, index_read, path_expression, data_read in (
        (
            "source",
            "path",
            CASH_VERIFIER,
            "verify",
            "oracle_path.read_bytes()",
            'oracle_path.parent / oracle_entry["path"]',
            "oracle_file.read_bytes()",
        ),
        (
            "relations",
            "file",
            PROVIDER_VERIFIER,
            "compare_relations",
            "index_path.read_bytes()",
            'index_path.parent / entry["file"]',
            '(index_path.parent / entry["file"]).read_bytes()',
        ),
    ):
        index_path, raw = read(f"{kind}/index.json")
        index = json.loads(raw)
        if (
            index["cohort_sha256"] != cohort_sha
            or index["independent_source_freeze_sha256"] != freeze
            or Counter(row["case_id"] for row in index["cases"]) != Counter(case_ids)
        ):
            raise ValueError(
                f"cash oracle index differs from frozen cohort: {index_path}"
            )

        resource_expression_line(
            test_tree, CASH_TEST_NODE, f'root / "oracles/{kind}/index.json"'
        )
        functions = source_functions(root, owner)
        resource_expression_line(functions, function, path_expression)
        common = {
            "owner_path": owner,
            "consumer": function,
            "test_ref": test_ref,
            "runtime_revision": CASH_REPLAY_REVISION,
            "status": "replay/qualification",
            "rationale": "The retained #639 verifier opens this input in the six-case replay.",
        }
        references[index_path] = common | {
            "manifest": CASH_COHORT,
            "read_line": resource_expression_line(functions, function, index_read),
            "selection": f"--{'oracle' if kind == 'source' else 'relations'}",
        }
        read_line = resource_expression_line(functions, function, data_read)
        for row in index["cases"]:
            case_id = row["case_id"]
            if row[field] != f"{case_id}.json":
                raise ValueError(
                    f"cash oracle index has a misbound case path: {case_id}"
                )
            path, raw = read(f"{kind}/{row[field]}")
            data = json.loads(raw)
            if sha256(raw) != row["sha256"] or data["case_id"] != case_id:
                raise ValueError(f"cash oracle manifest mismatch: {path}")
            references[path] = common | {
                "manifest": index_path,
                "read_line": read_line,
                "selection": f"cases[case_id].{field}",
                "case_id": case_id,
                "pinned_sha256": row["sha256"],
            }
            if kind == "source":
                source_digests[case_id] = row["independent_original_oracle_sha256"]
                original_digests[case_id] = row["source_sha256"]
            elif (
                data["cohort_sha256"] != cohort_sha
                or row["source_oracle_sha256"] != source_digests[case_id]
                or data["source_oracle_sha256"] != source_digests[case_id]
            ):
                raise ValueError(f"cash relation oracle does not bind source: {path}")

    refused = references[f"{CASH_ORACLES}/relations/uber_fy2023.json"]
    refused.update(
        status="evidence",
        rationale="The #639 source refusal stopped before relation comparison. Retain the predeclared conditional comparator input.",
        test_ref=None,
    )

    acceptance = json.loads((root / CASH_ACCEPTANCE).read_bytes())
    (unseal_pin,) = (
        item["sha256"]
        for check in acceptance["checks"]
        for item in check.get("evidence", ())
        if item["path"].endswith("/oracles/independent-unseal-receipt.json")
    )
    for filename, owner, manifest, rationale in (
        (
            "source-review.json",
            CASH_EXPORTER,
            CASH_COHORT,
            "The exporter writes the reviewed identity and source basis for the six-case oracle.",
        ),
        (
            "independent-freeze-inventory.json",
            CASH_EXPORTER,
            CASH_COHORT,
            "The exporter records the independent freeze bound by the cohort and both indexes.",
        ),
        (
            "independent-unseal-receipt.json",
            CASH_ACCEPTANCE,
            CASH_ACCEPTANCE,
            "The #639 acceptance manifest pins the before-unseal implementation and source freeze.",
        ),
    ):
        path, raw = read(filename)
        data = json.loads(raw)
        if filename == "source-review.json":
            valid = (
                data["cohort_sha256"] == cohort_sha
                and set(data["cases"])
                == set(cohort["development_case_ids"] + cohort["independent_case_ids"])
                and all(
                    review["source_sha256"] == original_digests[case_id]
                    for case_id, review in data["cases"].items()
                )
                and data["cases"]["uber_fy2023"]["independent_source_oracle_sha256"]
                == source_digests["uber_fy2023"]
            )
        elif filename == "independent-freeze-inventory.json":
            valid = data["freeze_manifest_sha256"] == freeze and data[
                "verified_file_count"
            ] == len(data["files"])
        else:
            valid = (
                data["independent_source_freeze_sha256"] == freeze
                and sha256(raw) == unseal_pin
            )
        if not valid:
            raise ValueError(f"cash oracle evidence identity differs: {path}")
        references[path] = {
            "status": "evidence",
            "owner_path": owner,
            "manifest": manifest,
            "rationale": rationale,
            "test_ref": None,
        }
    return references


def provider_baseline_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind fixture reads to the #625 publication and refusal outcomes."""
    cohort_path = f"{PROVIDER_FIXTURES}/issue625-cohort.json"
    if cohort_path not in blobs and not any(
        path.startswith(f"{PROVIDER_FIXTURES}/") for path in blobs
    ):
        return {}

    def read(path: str) -> bytes:
        if path not in blobs or not (root / path).is_file():
            raise ValueError(f"absent provider baseline input: {path}")
        return (root / path).read_bytes()

    cohort_raw = read(cohort_path)
    cohort_sha = sha256(cohort_raw)
    case_ids = Counter(case["case_id"] for case in json.loads(cohort_raw)["cases"])
    results = json.loads(read(PROVIDER_RESULTS))
    oracle_path = f"{PROVIDER_FIXTURES}/oracle/index.json"
    oracle_raw = read(oracle_path)
    oracle = json.loads(oracle_raw)
    if (
        oracle["cohort_sha256"] != cohort_sha
        or results["cohort_sha256"] != cohort_sha
        or any(
            Counter(row["case_id"] for row in document["cases"]) != case_ids
            for document in (oracle, results)
        )
    ):
        raise ValueError("provider baseline cohort identities differ")
    outcomes = {row["case_id"]: row for row in results["cases"]}
    published = Counter(
        row["case_id"]
        for row in results["cases"]
        if row["exit_code"] == 0
        and row["outcome"] in {"correct_complete", "correct_partial"}
        and row.get("independent_relations")
    )
    if any(
        row["case_id"] not in published
        and (row["outcome"] != "correct_refusal" or row["exit_code"] == 0)
        for row in results["cases"]
    ):
        raise ValueError("provider baseline result has no reviewed disposition")
    relations_path = f"{PROVIDER_FIXTURES}/relations/index.json"
    relations_raw = read(relations_path)
    relations = json.loads(relations_raw)
    if (
        results["relation_index_sha256"] != sha256(relations_raw)
        or relations["frozen_original400_row_oracle_index_sha256"]
        != oracle["original_frozen_index_sha256"]
        or Counter(row["case_id"] for row in relations["cases"]) != published
    ):
        raise ValueError(
            "provider baseline relation index differs from retained results"
        )

    functions = source_functions(root, PROVIDER_VERIFIER)
    test_functions = source_functions(root, PROVIDER_TEST)
    continuation_node = (
        "test_actual_disclosed_continuation_preserves_unadmitted_outcome"
    )
    continuation_ref = {
        "node_id": f"{PROVIDER_TEST}::{continuation_node}",
        "condition": "PROVIDER_BASELINE_CONTINUATION_SELECTION",
    }
    original_digests = {}
    references = {}
    for kind, path, index, field, function, index_read, member_read in (
        (
            "oracle",
            oracle_path,
            oracle,
            "path",
            "verify",
            "oracle_path.read_bytes()",
            "oracle_file.read_bytes()",
        ),
        (
            "relations",
            relations_path,
            relations,
            "file",
            "compare_relations",
            "index_path.read_bytes()",
            '(index_path.parent / entry["file"]).read_bytes()',
        ),
    ):
        common = {
            "status": "replay/qualification",
            "consumer_path": PROVIDER_VERIFIER,
            "consumer": function,
            "retained_results": PROVIDER_RESULTS,
            "replay_revision": PROVIDER_REPLAY_REVISION,
            "verifier_sha256": results["verifier_sha256"],
        }
        references[path] = common | {
            "manifest": cohort_path if kind == "oracle" else oracle_path,
            "read_line": resource_expression_line(functions, function, index_read),
            "test_ref": continuation_ref
            | {
                "line": resource_expression_line(
                    test_functions, continuation_node, f'root / "{kind}/index.json"'
                ),
            },
            "selection": f"--{kind}",
        }
        read_line = resource_expression_line(functions, function, member_read)
        for row in index["cases"]:
            case_id = row["case_id"]
            if row[field] != f"{case_id}.json":
                raise ValueError(f"provider baseline member path differs: {case_id}")
            member = f"{PROVIDER_FIXTURES}/{kind}/{row[field]}"
            raw = read(member)
            if sha256(raw) != row["sha256"]:
                raise ValueError(f"provider baseline member hash differs: {member}")
            data = json.loads(raw)
            outcome = outcomes[case_id]
            if data["case_id"] != case_id or data["cohort_sha256"] != cohort_sha:
                raise ValueError(
                    f"provider baseline member case or cohort differs: {member}"
                )
            if kind == "oracle":
                original_digests[case_id] = row["independent_original_oracle_sha256"]
                if (
                    outcome["source_oracle"] != member
                    or data["source"]["sha256"] != row["source_sha256"]
                    or data["independent_original_oracle_sha256"]
                    != original_digests[case_id]
                ):
                    raise ValueError(
                        f"provider baseline source oracle binding differs: {member}"
                    )
            elif (
                outcome["independent_relations"]["oracle_sha256"] != row["sha256"]
                or data["source_oracle_sha256"] != original_digests[case_id]
                or row["source_oracle_sha256"] != original_digests[case_id]
            ):
                raise ValueError(
                    f"provider baseline relation binding differs: {member}"
                )
            opened = case_id in published
            references[member] = common | {
                "status": "replay/qualification" if opened else "evidence",
                "manifest": path,
                "read_line": read_line if opened else None,
                "case_id": case_id,
                "outcome": outcome["outcome"],
                "selection": f"cases[case_id].{field}",
                "pinned_sha256": row["sha256"],
            }
            if not opened:
                references[member]["consumer_path"] = PROVIDER_RESULTS
                references[member]["consumer"] = "source_oracle"
            if kind == "relations" and case_id == "uber_fy2025":
                references[member]["test_ref"] = continuation_ref | {
                    "line": resource_expression_line(
                        test_functions, continuation_node, "compare_relations"
                    ),
                }
    return references


def sec_capture_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind the retained SEC capture to the tests that read and verify it."""
    if SEC_CAPTURE not in blobs:
        if any(path.startswith(f"{SEC_FIXTURES}/") for path in blobs):
            raise ValueError("absent SEC capture manifest")
        return {}

    manifest_raw = (root / SEC_CAPTURE).read_bytes()
    dts_source = ast.parse((root / SEC_DTS_READER).read_text())
    constants = dict(
        item for node in dts_source.body if (item := assignment(node)) is not None
    )
    manifest_sha = sha256(manifest_raw)
    if manifest_sha != ast.literal_eval(constants["EXPECTED_CAPTURE_MANIFEST_SHA256"]):
        raise ValueError("SEC capture manifest pin differs from #507 reader")
    manifest = json.loads(manifest_raw)

    @lru_cache
    def functions(filename: str) -> dict[str, ast.FunctionDef]:
        return source_functions(root, filename)

    def test_ref(
        filename: str,
        function: str,
        expression: str,
        *,
        parameter: str = "",
        condition: str | None = None,
    ) -> dict:
        path = f"fundamental-service/tests/{filename}"
        ref = {
            "node_id": f"{path}::{function}{parameter}",
            "line": resource_expression_line(functions(path), function, expression),
        }
        if condition:
            ref["condition"] = condition
        return ref

    def integrity_test(expression: str) -> dict:
        return test_ref(
            "test_arelle_parser.py",
            "test_sec_capture_manifest_has_verified_hashes_and_amendment_metadata",
            expression,
        )

    manifest_read = '(fixture_root / "capture_manifest.json").read_text()'
    refs = {
        SEC_CAPTURE: {
            "section": "manifest",
            "pinned_sha256": manifest_sha,
            "test_refs": [
                integrity_test(manifest_read),
                test_ref(
                    "test_sec_rebuild.py",
                    "test_captured_sec_bytes_rebuild_to_point_in_time_canonical_fact",
                    '(FIXTURE_ROOT / "capture_manifest.json").read_text()',
                ),
                test_ref(
                    "test_calibration.py",
                    "test_real_sec_snapshot_hash_is_carried_into_label_provenance",
                    manifest_read,
                ),
            ],
            "reader_ref": {
                "path": SEC_DTS_READER,
                "function": "_capture_entries",
                "line": resource_expression_line(
                    functions(SEC_DTS_READER),
                    "_capture_entries",
                    "CAPTURE_MANIFEST_PATH.read_bytes()",
                ),
            },
        },
    }
    for section, expression in (
        ("sources", "(fixture_root / path).read_bytes()"),
        ("test_fixtures", '(fixture_root / fixture["path"]).read_bytes()'),
    ):
        consumer = integrity_test(expression)
        for entry in manifest[section]:
            name = entry["path"]
            path = f"{SEC_FIXTURES}/{name}"
            if PurePosixPath(name).name != name or path in refs:
                raise ValueError(f"duplicate or invalid SEC capture member: {name}")
            if path not in blobs or not (root / path).is_file():
                raise ValueError(f"absent SEC capture member: {path}")
            raw = (root / path).read_bytes()
            if sha256(raw) != entry["sha256"] or len(raw) != entry.get(
                "bytes", len(raw)
            ):
                raise ValueError(f"SEC capture member hash differs: {path}")
            refs[path] = {
                "section": section,
                "manifest": SEC_CAPTURE,
                "selector": f'{section}[path="{name}"]',
                "pinned_sha256": entry["sha256"],
                "source": entry,
                "test_refs": [consumer],
            }

    for case_node in dts_source.body:
        if (
            isinstance(case_node, ast.AnnAssign)
            and isinstance(case_node.target, ast.Name)
            and case_node.target.id == "CASES"
        ):
            dts_cases = ast.literal_eval(case_node.value)
            break
    else:
        raise ValueError("SEC DTS reader has no staged cases")
    for case in dts_cases:
        for member in ("html", "archive"):
            ref = refs[f"{SEC_FIXTURES}/{case[member]}"]
            ref["reader_ref"] = {
                "path": SEC_DTS_READER,
                "function": "_source_case",
                "line": resource_expression_line(
                    functions(SEC_DTS_READER), "_source_case", "path.read_bytes()"
                ),
                "selector": f"CASES[{case['case_id']}].{member}",
            }
            ref["test_refs"].append(
                test_ref(
                    "test_issue_507_evidence_values.py",
                    "test_staged_original_preserves_sec_filename_and_complete_package",
                    "_source_case(case, entries)",
                    parameter=f"[{case['case_id']}]",
                )
            )

    for name, parser_expression, rebuild_expression, ingestion_expression in (
        (
            "apple-2024-original-aapl-20240928.htm",
            '(fixture_root / "apple-2024-original-aapl-20240928.htm").read_bytes()',
            '(FIXTURE_ROOT / "apple-2024-original-aapl-20240928.htm").read_bytes()',
            '(fixture_root / "apple-2024-original-aapl-20240928.htm").read_bytes()',
        ),
        (
            "apple-2024-original-0000320193-24-000123-xbrl.zip",
            'ZipFile(fixture_root / "apple-2024-original-0000320193-24-000123-xbrl.zip")',
            'ZipFile(FIXTURE_ROOT / "apple-2024-original-0000320193-24-000123-xbrl.zip")',
            "archive_path.read_bytes()",
        ),
        (
            "apple-companyfacts.json",
            '(fixture_root / "apple-companyfacts.json").read_text()',
            None,
            None,
        ),
    ):
        extra = refs[f"{SEC_FIXTURES}/{name}"]["test_refs"]
        extra.append(
            test_ref(
                "test_arelle_parser.py",
                "test_captured_sec_filing_rebuilds_with_pinned_taxonomy_cache_without_network",
                parser_expression,
            )
        )
        if rebuild_expression and ingestion_expression:
            extra.extend(
                (
                    test_ref(
                        "test_sec_rebuild.py",
                        "test_captured_sec_bytes_rebuild_to_point_in_time_canonical_fact",
                        rebuild_expression,
                    ),
                    test_ref(
                        "test_ingestion.py",
                        "test_sec_ingestion_connects_adapter_snapshot_parser_and_fact_selection",
                        ingestion_expression,
                    ),
                )
            )

    microsoft = refs[f"{SEC_FIXTURES}/microsoft-2024-original-xbrl-test-package.zip"]
    microsoft["test_refs"].append(
        test_ref(
            "test_arelle_parser.py",
            "test_microsoft_sec_efm_dqc_replay_allows_verified_fixture",
            "ZipFile(fixture)",
            condition="pinned ISSUE328 SEC EFM/DQC runtime",
        )
    )
    return refs


def public_source_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Register the manifest reader and tests that parse the retained FDIC report."""
    if PUBLIC_SOURCE_MANIFEST not in blobs:
        if any(path.startswith(f"{PUBLIC_SOURCE_FIXTURES}/") for path in blobs):
            raise ValueError("absent public source capture manifest")
        return {}
    manifest_raw = (root / PUBLIC_SOURCE_MANIFEST).read_bytes()
    manifest = json.loads(manifest_raw)
    if manifest["capture_version"] != "public-source-capture-v1":
        raise ValueError("unsupported public source capture version")

    public_test = "fundamental-service/tests/test_public_source.py"
    integrity_node = "test_captured_macro_and_vintage_fixtures_have_stable_hashes"
    public_functions = source_functions(root, public_test)
    bank_test = "fundamental-service/tests/test_bank_family.py"
    bank_functions = source_functions(root, bank_test)
    report_name = "fdic-jpmorgan-financials-20260630.json"
    bank_constants = dict(
        item
        for node in ast.parse((root / bank_test).read_text()).body
        if (item := assignment(node)) is not None
    )
    if ast.literal_eval(bank_constants["REPORT_FIXTURE"]) != report_name:
        raise ValueError("FDIC report fixture selector differs")
    bank_manifest_line = resource_expression_line(
        bank_functions, "fdic_source", '(FIXTURE_ROOT / "manifest.json").read_text()'
    )
    bank_refs = [
        {
            "node_id": f"{bank_test}::{node}",
            "line": resource_expression_line(
                bank_functions, node, "(FIXTURE_ROOT / REPORT_FIXTURE).read_bytes()"
            ),
        }
        for node in (
            "test_captured_fdic_report_does_not_claim_issuer_mapping",
            "test_fdic_parser_rejects_hash_and_certificate_mismatch",
        )
    ]
    integrity_ref = {
        "node_id": f"{public_test}::{integrity_node}",
        "line": resource_expression_line(
            public_functions, integrity_node, "(fixture_root / path).read_bytes()"
        ),
    }
    refs = {
        PUBLIC_SOURCE_MANIFEST: {
            "capture_version": manifest["capture_version"],
            "captured_at": manifest["captured_at"],
            "pinned_sha256": sha256(manifest_raw),
            "test_refs": [
                {
                    "node_id": integrity_ref["node_id"],
                    "line": resource_expression_line(
                        public_functions,
                        integrity_node,
                        '(fixture_root / "public-sources" / "manifest.json").read_text()',
                    ),
                },
                *[
                    dict(ref, line=bank_manifest_line, reader="fdic_source")
                    for ref in bank_refs
                ],
            ],
        }
    }
    for entry in manifest["sources"]:
        name = PurePosixPath(entry["path"]).name
        path = f"{PUBLIC_SOURCE_FIXTURES}/{name}"
        if entry["path"] != f"public-sources/{name}" or path in refs:
            raise ValueError(
                f"duplicate or invalid public source capture member: {path}"
            )
        if path not in blobs or not (root / path).is_file():
            raise ValueError(f"absent public source capture member: {path}")
        raw = (root / path).read_bytes()
        if sha256(raw) != entry["sha256"]:
            raise ValueError(f"public source capture member hash differs: {path}")
        if len(raw) != entry["bytes"]:
            raise ValueError(
                f"public source capture member byte length differs: {path}"
            )
        if entry["http_status"] != 200:
            raise ValueError(
                f"public source capture member HTTP status differs: {path}"
            )
        refs[path] = {
            "manifest": PUBLIC_SOURCE_MANIFEST,
            "selector": entry["path"],
            "pinned_sha256": entry["sha256"],
            "source": entry,
            "test_refs": [integrity_ref, *(bank_refs if name == report_name else [])],
        }
    if f"{PUBLIC_SOURCE_FIXTURES}/{report_name}" not in refs:
        raise ValueError("absent FDIC report in public source capture manifest")
    return refs


def source_coverage_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Identify the fixed #493 replay inputs and the evidence used to locate them."""
    if SOURCE_COVERAGE_MANIFEST not in blobs:
        if any(path.startswith(f"{SOURCE_COVERAGE}/") for path in blobs):
            raise ValueError("absent source-coverage evidence manifest")
        return {}
    manifest = json.loads((root / SOURCE_COVERAGE_MANIFEST).read_bytes())
    revision = manifest["implementation_commit"]
    for path, pin in manifest["repository_inputs"].items():
        if (
            path not in blobs
            or sha256((root / path).read_bytes()) != pin
            or sha256(
                subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=root)
            )
            != pin
        ):
            raise ValueError(f"source-coverage replay input hash differs: {path}")

    guide = (root / SOURCE_COVERAGE_GUIDE).read_text()
    if "](../tests/fixtures/source-coverage/README.md)" not in guide:
        raise ValueError("source-coverage guide link missing")
    cli = "fundamental-service/scripts/reproduce_source_coverage.py"
    matrix_reader = "fundamental-service/scripts/verify_source_research_matrix.py"
    test = "fundamental-service/tests/test_source_coverage.py"
    cli_functions = source_functions(root, cli)
    cli_consumer = {
        "path": cli,
        "function": "reproduce",
        "line": resource_expression_line(
            cli_functions, "reproduce", "cohort_path.read_bytes()"
        ),
        "option": "--cohort",
    }
    matrix_consumer = {
        "path": matrix_reader,
        "function": "verify_matrix",
        "line": resource_expression_line(
            source_functions(root, matrix_reader), "verify_matrix", "path.read_bytes()"
        ),
        "option": "--matrix",
        "caller_line": resource_expression_line(
            cli_functions,
            "reproduce",
            "verify_matrix(matrix_path, evidence_dir, acquisitions)",
        ),
    }
    cohort_test = {
        "node_id": f"{test}::test_real_frozen_originals_preserve_periods_and_partial_results",
        "line": resource_expression_line(
            source_functions(root, test),
            "cohort",
            "coverage.DEFAULT_COHORT.read_bytes()",
        ),
        "reader": "cohort",
    }
    refs = {
        f"{SOURCE_COVERAGE}/README.md": {
            "status": "evidence",
            "consumer_paths": [SOURCE_COVERAGE_GUIDE],
            "rationale": "The replay guide links to the frozen cohort's selection rationale.",
        },
        SOURCE_COVERAGE_MANIFEST: {
            "status": "evidence",
            "consumer_paths": [
                SOURCE_COVERAGE_GUIDE,
                "docs/acceptance/issue-493-source-coverage.md",
            ],
            "rationale": "The manifest pins the external release archive, repository inputs, and retained reports.",
            "archive": manifest["archive"],
            "reports": manifest["reports"],
        },
        f"{SOURCE_COVERAGE}/issue493-cohort.json": {
            "status": "replay/qualification",
            "consumer_paths": [cli, test],
            "rationale": "The offline CLI and cohort test fixture read the fixed source selections.",
            "reader_ref": cli_consumer,
            "test_ref": cohort_test,
        },
        f"{SOURCE_COVERAGE}/issue493-matrix.json": {
            "status": "replay/qualification",
            "consumer_paths": [cli, matrix_reader],
            "rationale": "The optional matrix argument binds the fixed research input to the offline verifier.",
            "reader_ref": matrix_consumer,
        },
    }
    for path, ref in refs.items():
        if path not in blobs or not (root / path).is_file():
            raise ValueError(f"absent source-coverage asset: {path}")
        if "reader_ref" in ref and path not in manifest["repository_inputs"]:
            raise ValueError(f"source-coverage replay input pin missing: {path}")
        ref["replay_revision"] = revision
        ref["runtime_identity"] = manifest["runtime_identity"]
    return refs


def automatic_admission_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the #507 CYD delta reader and #602's accepted oracle evidence."""
    paths = (CYD_DELTA, ISSUE602_ORACLE)
    present = [path for path in paths if path in blobs]
    if not present:
        return {}
    if len(present) != len(paths):
        raise ValueError("the #602 automatic-admission fixture pair is incomplete")
    required = (
        ISSUE507_CORE,
        ISSUE507_BUILDER,
        ISSUE507_COMMAND,
        ISSUE507_QUALIFICATION,
        ISSUE602_ACCEPTANCE,
        ISSUE602_SOURCE_USE,
    )
    if missing := set(required) - blobs.keys():
        raise ValueError(
            f"missing #602 automatic-admission evidence: {sorted(missing)}"
        )

    delta_raw = (root / CYD_DELTA).read_bytes()
    delta = json.loads(delta_raw)
    base_paths = tuple(item["path"] for item in delta["base_manifests"])
    expected_base_paths = tuple(
        f"{ANNUAL_FIXTURES}/issue494-sec-taxonomy-resources-part-{part}.json"
        for part in (1, 2)
    )
    if (
        delta["protocol"] != "arelle-taxonomy-cache-delta-v1"
        or base_paths != expected_base_paths
        or len(delta["resources"]) != 2
        or len({item["uri"] for item in delta["resources"]}) != 2
    ):
        raise ValueError("#602 CYD delta identities or base lineage differ")
    for pin in delta["base_manifests"]:
        base_path = root / pin["path"]
        if (
            not base_path.is_file()
            or sha256(base_path.read_bytes()) != pin["sha256"]
            or blobs.get(pin["path"])
            != git(root, "rev-parse", f"HEAD:{pin['path']}").strip()
        ):
            raise ValueError(f"#602 CYD base manifest pin differs: {pin['path']}")
    base_resources = sum(
        len(json.loads((root / path).read_bytes())["resources"]) for path in base_paths
    )
    if base_resources != 3229:
        raise ValueError("#602 CYD base resource count differs")

    core = ast.parse((root / ISSUE507_CORE).read_text())
    reader_function = next(
        (
            node
            for node in core.body
            if isinstance(node, ast.FunctionDef) and node.name == "_load_resource_pins"
        ),
        None,
    )
    delta_path_node = next(
        (
            node
            for node in core.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "DELTA_MANIFEST_PATH"
                for target in node.targets
            )
        ),
        None,
    )
    if reader_function is None or delta_path_node is None:
        raise ValueError("#507 CYD resource reader contract is missing")
    delta_path_literals = strings(delta_path_node.value)
    if not any(value.endswith(CYD_DELTA) for value in delta_path_literals):
        raise ValueError("#507 CYD resource reader points at a different fixture")
    byte_read = next(
        (
            node
            for node in ast.walk(reader_function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "read_bytes"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "DELTA_MANIFEST_PATH"
        ),
        None,
    )
    delta_load = next(
        (
            node
            for node in ast.walk(reader_function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "load_delta_manifest"
        ),
        None,
    )
    if byte_read is None or delta_load is None:
        raise ValueError("#507 reader does not hash and load the exact CYD delta")
    constants = {
        target.id: ast.literal_eval(node.value)
        for node in core.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    if (
        constants.get("EXPECTED_BASE_CACHE_SHA256") != delta["base_cache_sha256"]
        or constants.get("EXPECTED_CACHE_SHA256") != delta["cache_sha256"]
    ):
        raise ValueError("#507 CYD cache output pins differ from the fixture")
    command = json.loads((root / ISSUE507_COMMAND).read_bytes())
    argv = command["command"]
    if (
        command["exit_code"] != 0
        or command["stdout"].strip() != delta["cache_sha256"]
        or command["container_network"] != "none"
        or argv.count("--delta-manifest") != 1
        or argv[argv.index("--delta-manifest") + 1] != CYD_DELTA
        or tuple(
            argv[index + 1]
            for index, item in enumerate(argv[:-1])
            if item == "--base-manifest"
        )
        != expected_base_paths
        or "--allow-network" in argv
    ):
        raise ValueError(
            "retained #507 cache-builder receipt does not bind the CYD delta"
        )
    qualification = json.loads((root / ISSUE507_QUALIFICATION).read_bytes())
    if (
        qualification["new_qualification_required"] is not True
        or qualification["qualification_id"] != "issue662-original31b-execution-v1"
        or Path(CYD_DELTA).name not in qualification["unchanged_source_resources"]
        or qualification["parser_resource_cache_sha256"] != delta["cache_sha256"]
    ):
        raise ValueError(
            "retained #507 qualification impact does not bind the CYD delta"
        )
    delta_reference = {
        "status": "replay/qualification",
        "owner": "Fundamental Service SEC taxonomy evidence (#507)",
        "consumer_paths": [
            ISSUE507_CORE,
            ISSUE507_BUILDER,
            ISSUE507_COMMAND,
            ISSUE507_QUALIFICATION,
        ],
        "loader_evidence": {
            "path": ISSUE507_CORE,
            "function": reader_function.name,
            "line": byte_read.lineno,
            "delta_loader": "rebuild_taxonomy_cache.load_delta_manifest",
            "delta_loader_line": delta_load.lineno,
            "base_paths": list(base_paths),
            "base_resource_count": base_resources,
            "delta_resource_count": len(delta["resources"]),
            "resource_count": base_resources + len(delta["resources"]),
            "base_cache_sha256": delta["base_cache_sha256"],
            "cache_sha256": delta["cache_sha256"],
            "resources": delta["resources"],
        },
        "manifest_evidence": [
            {"path": path, "sha256": sha256((root / path).read_bytes())}
            for path in (*base_paths, CYD_DELTA)
        ],
        "manifest_paths": [
            *base_paths,
            CYD_DELTA,
            ISSUE507_COMMAND,
            ISSUE507_QUALIFICATION,
        ],
        "verifier_evidence": [
            {
                "path": ISSUE507_COMMAND,
                "exit_code": 0,
                "stdout": command["stdout"].strip(),
            },
            {
                "path": ISSUE507_QUALIFICATION,
                "qualification_id": qualification["qualification_id"],
                "qualification_resource_sha256": qualification[
                    "qualification_resource_sha256"
                ],
                "execution_source_count": qualification["execution_source_count"],
            },
        ],
        "recovery_locator": {
            "revision": git(root, "rev-parse", "HEAD").strip(),
            "path": CYD_DELTA,
        },
        "required_replay": (
            "Run the #507 resource reader and offline cache builder with the retained #507 cache. "
            "Require the pinned two-resource delta and final cache SHA-256."
        ),
        "rationale": (
            "The #507 evidence reader loads this exact delta, and its offline builder and "
            "qualification-impact receipt bind the resulting cache and resource hashes."
        ),
    }

    acceptance = (root / ISSUE602_ACCEPTANCE).read_text()
    source_use = (root / ISSUE602_SOURCE_USE).read_text()
    acceptance_link = f"../../{ISSUE602_ORACLE}"
    source_use_link = (
        f"../tests/fixtures/automatic-admission/{Path(ISSUE602_ORACLE).name}"
    )
    if (
        acceptance_link not in acceptance
        or "Production never loads this oracle." not in acceptance
        or source_use_link not in source_use
    ):
        raise ValueError("#602 independent oracle acceptance links or scope differ")
    frozen_blobs = git_blobs(root, ISSUE602_FREEZE_REVISION)
    oracle_blob = blobs[ISSUE602_ORACLE]
    if frozen_blobs.get(ISSUE602_ORACLE) != oracle_blob:
        raise ValueError("#602 oracle differs from its frozen source revision")
    oracle_reference = {
        "status": "evidence",
        "owner": "Fundamental Service independent numerical oracle (#602)",
        "consumer_paths": [ISSUE602_ACCEPTANCE, ISSUE602_SOURCE_USE],
        "manifest_paths": [],
        "production_or_test_consumer": False,
        "accepted_evidence": [
            {
                "kind": "pre-implementation freeze",
                "url": "https://github.com/sosodennis/value-investment-agent/issues/602#issuecomment-7404419376",
            },
            {
                "kind": "final acceptance and independent Decimal review",
                "url": "https://github.com/sosodennis/value-investment-agent/issues/602#issuecomment-7409180516",
            },
        ],
        "recovery_locator": {
            "revision": ISSUE602_FREEZE_REVISION,
            "path": ISSUE602_ORACLE,
            "blob": oracle_blob,
        },
        "required_replay": (
            "Preserve the exact frozen oracle bytes and the #602 accepted report. "
            "No current comparator is tracked, so do not claim a current test or replay consumer."
        ),
        "rationale": (
            "The #602 acceptance and independent review use this fixed source and Decimal "
            "oracle. Production does not load it, and no current comparator is claimed."
        ),
    }
    return {CYD_DELTA: delta_reference, ISSUE602_ORACLE: oracle_reference}


def development_trust_root_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the two development trust-root fixtures to their deployment readers."""
    paths = (DATA_TRUST_ROOTS, MODEL_TRUST_ROOTS)
    if not any(path in blobs for path in paths):
        return {}
    if any(path not in blobs for path in paths):
        raise ValueError("paired development trust-root fixtures are incomplete")
    for path in paths:
        if blobs[path] != git(root, "hash-object", path).strip():
            raise ValueError(f"development trust-root blob differs: {path}")
    data_raw = (root / DATA_TRUST_ROOTS).read_bytes()
    model_raw = (root / MODEL_TRUST_ROOTS).read_bytes()
    data = json.loads(data_raw)
    model = json.loads(model_raw)
    if set(data) != {"verifiers", "mapping_reviewers"}:
        raise ValueError("development data trust roots have unexpected keys")
    if set(model) != {"verifiers"}:
        raise ValueError("development model trust roots have unexpected keys")
    data_verifier = data["verifiers"].get("local-development-release-ci")
    model_verifier = model["verifiers"].get("fundamental-release-gate-v1")
    if not data_verifier or not model_verifier:
        raise ValueError("development trust root verifier IDs differ")
    required_data = {
        "workflow_identity",
        "public_key_ed25519_base64",
        "verification_suite_digest",
    }
    required_model = {
        "workflow_identity",
        "public_key_ed25519_base64",
        "expected_source_revision",
        "expected_verification_suite_sha256",
    }
    if set(data_verifier) != required_data or set(model_verifier) != required_model:
        raise ValueError("development trust root schema keys differ")
    for path, payload in ((DATA_TRUST_ROOTS, data), (MODEL_TRUST_ROOTS, model)):
        for name, verifier in payload["verifiers"].items():
            key = base64.b64decode(verifier["public_key_ed25519_base64"], validate=True)
            if len(key) != 32:
                raise ValueError(
                    f"development trust root key is not Ed25519: {path}:{name}"
                )
    data_source = (root / DATA_TRUST_ROOTS_OWNER).read_text()
    model_source = (root / MODEL_TRUST_ROOTS_OWNER).read_text()
    if (
        "class DataReleaseTrustRootsV1" not in data_source
        or "from_file" not in data_source
    ):
        raise ValueError("data trust-root schema owner changed")
    if (
        "class ModelTrustRootsV1" not in model_source
        or "from_deployment_file" not in model_source
    ):
        raise ValueError("model trust-root schema owner changed")
    data_consumers = [path for path in DATA_TRUST_ROOTS_CONSUMERS if path in blobs]
    model_consumers = [path for path in MODEL_TRUST_ROOTS_CONSUMERS if path in blobs]
    if len(data_consumers) < 4 or len(model_consumers) < 2:
        raise ValueError("development trust-root deployment consumers are missing")
    return {
        DATA_TRUST_ROOTS: {
            "status": "test",
            "owner": "Fundamental Service data-release trust-root deployment",
            "consumer_paths": data_consumers,
            "schema_owner": DATA_TRUST_ROOTS_OWNER,
            "required_keys": {
                "root": ["verifiers", "mapping_reviewers"],
                "verifier": sorted(required_data),
            },
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": DATA_TRUST_ROOTS,
            },
            "required_replay": "Load with DataReleaseTrustRootsV1.from_file and run the deployment/refusal controls with missing, changed, and wrong-role roots.",
            "rationale": "Compose and runtime deployment paths mount this fixture as a local development trust-root input. The owner model validates its schema and Ed25519 keys.",
            "negative_controls": [
                "missing file",
                "same-length JSON mutation",
                "wrong verifier ID",
            ],
        },
        MODEL_TRUST_ROOTS: {
            "status": "test",
            "owner": "Fundamental Service model trust-root deployment",
            "consumer_paths": model_consumers,
            "schema_owner": MODEL_TRUST_ROOTS_OWNER,
            "required_keys": {
                "root": ["verifiers"],
                "verifier": sorted(required_model),
            },
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": MODEL_TRUST_ROOTS,
            },
            "required_replay": "Load with ModelInventory.from_deployment_file and run the deployment/refusal controls with missing, changed, and wrong-role roots.",
            "rationale": "Compose and runtime deployment paths mount this fixture as a local development model trust-root input. The owner model validates the schema and exact source and suite pins.",
            "negative_controls": [
                "missing file",
                "same-length JSON mutation",
                "wrong verifier ID",
            ],
        },
    }


def jurisdiction_fixture_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the paired jurisdiction parser fixtures to their real test reader."""
    paths = (JURISDICTION_XSD, JURISDICTION_HTML)
    if not any(path in blobs for path in paths):
        return {}
    if any(path not in blobs for path in paths):
        raise ValueError("paired jurisdiction fixtures are incomplete")
    expected = {
        JURISDICTION_XSD: "0ca45b7bbf39f0e1638252947bcfd97d1481ec4e",
        JURISDICTION_HTML: "bd5724b6068112a9bead42568c03de07a802f7ad",
    }
    for path, blob in expected.items():
        if blobs[path] != blob:
            raise ValueError(f"jurisdiction fixture blob differs: {path}")
    xsd = (root / JURISDICTION_XSD).read_bytes()
    html = (root / JURISDICTION_HTML).read_bytes()
    if (
        sha256(xsd)
        != "1a3957ac395c02c1375ba283ff0dabeadb759a2689546d4bae9e0336ee37c19a"
    ):
        raise ValueError("jurisdiction XSD bytes differ")
    if (
        sha256(html)
        != "e9544d6ea339b29dc8574fa981142d0c3606c450d8eff734de6116dd3a49aa97"
    ):
        raise ValueError("jurisdiction HTML bytes differ")
    if b'targetNamespace="http://xbrl.sec.gov/dei/2024"' not in xsd:
        raise ValueError("jurisdiction XSD namespace marker differs")
    markers = (
        b'xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"',
        b'xmlns:dei="http://xbrl.sec.gov/dei/2024"',
        b'xlink:href="dei.xsd"',
        b'context id="annual"',
    )
    if any(marker not in html for marker in markers):
        raise ValueError("jurisdiction HTML schema/doctype markers differ")
    reader_refs = [
        {
            "path": JURISDICTION_TEST,
            "function": "test_parser_retains_lexical_location_without_changing_fact_identity",
            "line": 17,
            "expression": 'Path(__file__).parent / "fixtures/jurisdiction"',
        }
    ]
    common = {
        "status": "test",
        "owner": "Fundamental Service Arelle jurisdiction parser tests",
        "consumer_paths": [JURISDICTION_TEST],
        "reader_refs": reader_refs,
        "required_replay": (
            "Run the retained jurisdiction parser test with both files, then repeat "
            "with missing, same-length mutated, and restored bytes."
        ),
        "negative_controls": [
            "missing paired file",
            "same-length content/hash mutation",
            "wrong XSD target namespace",
            "wrong HTML schema reference or jurisdiction marker",
        ],
        "schema_contract": {
            "xsd_target_namespace": "http://xbrl.sec.gov/dei/2024",
            "html_namespace_markers": [
                "xbrl.sec.gov/dei/2024",
                "www.xbrl.org/2013/inlineXBRL",
            ],
            "encoding": "UTF-8-compatible bytes",
        },
        "rationale": (
            "The parser test copies both tracked bytes into one scratch package and "
            "the Arelle parser reads the HTML schema reference and DEI namespace."
        ),
    }
    return {
        path: {
            **common,
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": path,
            },
            "sha256": sha256(raw),
            "role": role,
        }
        for path, raw, role in (
            (
                JURISDICTION_XSD,
                xsd,
                "DEI schema referenced by the paired HTML parser input",
            ),
            (
                JURISDICTION_HTML,
                html,
                "synthetic inline XBRL original containing the jurisdiction fact",
            ),
        )
    }


def final_unknown_fixture_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the final two unknown fixtures to their distinct consumers."""
    refs = {}
    if ANNUAL_TRANSFER_FIXTURE in blobs:
        if blobs[ANNUAL_TRANSFER_FIXTURE] != "2566f4be345370f705ab36cb076133f8126a0201":
            raise ValueError("retained annual transfer README blob differs")
        raw = (root / ANNUAL_TRANSFER_FIXTURE).read_bytes()
        if (
            sha256(raw)
            != "9c77963d9f2ee6c38a10284e4e6cbebb8a4b8f408fb5a21cec6f0eff25141b32"
        ):
            raise ValueError("retained annual transfer README bytes differ")
        refs[ANNUAL_TRANSFER_FIXTURE] = {
            "status": "evidence",
            "owner": "Issue #561 retained annual transfer evidence",
            "consumer_paths": [ANNUAL_TRANSFER_GUIDE],
            "reader_refs": [
                {"path": ANNUAL_TRANSFER_GUIDE, "kind": "retention/navigation contract"}
            ],
            "schema_contract": {
                "protocol": "retained-annual-transfer.v1",
                "referenced_members": [
                    "e45-observed-semantic-parents.json.gz",
                    "e45-observed-parser-report.json.gz",
                ],
            },
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": ANNUAL_TRANSFER_FIXTURE,
            },
            "required_replay": "Read the #561 retention contract and replay the paired retained-annual-transfer tests before moving the guide.",
            "negative_controls": [
                "missing README",
                "same-length README mutation",
                "restored byte-identical README",
            ],
            "rationale": "The README is retained evidence/navigation for the #561 transfer specimen. It is not a production reader or a complete transfer/release proof.",
        }
    if SIMPLE_XBRL in blobs:
        if blobs[SIMPLE_XBRL] != "24e634903a220fff496b232b10b3242acdaeba26":
            raise ValueError("simple XBRL fixture bytes differ")
        raw = (root / SIMPLE_XBRL).read_bytes()
        if (
            sha256(raw)
            != "0c0c57187041ae40a14b5b156452f707d0102b373252378ce2623ddea314acdd"
        ):
            raise ValueError("simple XBRL fixture bytes differ")
        refs[SIMPLE_XBRL] = {
            "status": "test",
            "owner": "Fundamental Service Arelle parser tests",
            "consumer_paths": [SIMPLE_XBRL_TEST, PARSER_BUDGET_TEST],
            "reader_refs": [
                {
                    "path": SIMPLE_XBRL_TEST,
                    "functions": [
                        "test_pinned_arelle_parses_captured_xbrl_without_network",
                        "test_parser_hashes_complete_taxonomy_after_model_teardown",
                        "test_parser_uses_deadline_worker_for_isolated_replay",
                    ],
                },
                {
                    "path": PARSER_BUDGET_TEST,
                    "functions": [
                        "_parse",
                        "test_independent_parser_workers_share_capacity_and_release_after_exit",
                    ],
                },
            ],
            "schema_contract": {
                "format": "XBRL 2.1 instance XML",
                "encoding": "UTF-8",
                "namespaces": [
                    "http://www.xbrl.org/2003/instance",
                    "http://www.xbrl.org/2003/linkbase",
                    "http://example.test/gaap",
                    "http://www.xbrl.org/2003/iso4217",
                ],
                "schema_reference": "simple.xsd",
                "context": "c1 / SEC CIK 0000000001 / instant 2025-12-31",
                "unit": "USD / iso4217:USD",
            },
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": SIMPLE_XBRL,
            },
            "required_replay": "Run the Arelle parser and parser-process-budget owner tests with valid, missing/altered schema markers, and restored bytes.",
            "negative_controls": [
                "missing fixture",
                "same-length XML mutation",
                "wrong namespace/context/unit/schema reference",
                "restored byte-identical parser output",
            ],
            "rationale": "The tracked XBRL instance is a synthetic parser and process-budget test input. It is not a retained SEC filing or valuation source.",
        }
    return refs


def annual_statement_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Record annual fixture reads with the existing taxonomy and oracle pins."""
    if not any(path.startswith(f"{ANNUAL_FIXTURES}/") for path in blobs):
        return {}
    delta = json.loads((root / ANNUAL_TAXONOMY_DELTA).read_bytes())
    base_pins = delta["base_manifests"]
    if tuple(pin["path"] for pin in base_pins) != ANNUAL_TAXONOMY_BASE:
        raise ValueError("annual taxonomy base manifest paths differ")
    base_resources = {}
    for pin in base_pins:
        path = pin["path"]
        raw = (root / path).read_bytes()
        if sha256(raw) != pin["sha256"]:
            raise ValueError(f"annual taxonomy base manifest hash differs: {path}")
        manifest = json.loads(raw)
        if manifest["cache_sha256"] != delta["base_cache_sha256"]:
            raise ValueError(f"annual taxonomy base cache hash differs: {path}")
        base_resources[path] = len(manifest["resources"])

    def reader(path: str, function: str, expression: str) -> dict:
        return {
            "path": path,
            "function": function,
            "line": resource_expression_line(
                source_functions(root, path), function, expression
            ),
        }

    taxonomy = "fundamental-service/scripts/rebuild_taxonomy_cache.py"
    taxonomy_test = "fundamental-service/tests/test_dqc_resource_builders.py"
    delta_test_node = (
        "test_issue522_delta_fixture_binds_the_retained_base_and_new_resource"
    )
    delta_test = reader(
        taxonomy_test,
        delta_test_node,
        "taxonomy.load_delta_manifest(base_paths, delta_path)",
    )
    delta_test["node_id"] = f"{taxonomy_test}::{delta_test_node}"
    builder_base = reader(taxonomy, "load_manifest", "path.read_bytes()")
    builder_delta = reader(taxonomy, "load_delta_manifest", "delta_path.read_bytes()")
    dts = reader(SEC_DTS_READER, "_load_resource_pins", "path.read_bytes()")
    refs = {
        path: {
            "status": "replay/qualification",
            "owner": "Fundamental Service taxonomy resource verification (#494)",
            "rationale": "The offline cache builder and #507 resource inventory open this pinned base fragment.",
            "reader_refs": [builder_base, dts],
            "test_refs": [delta_test],
            "manifest_paths": [ANNUAL_TAXONOMY_DELTA],
            "resource_count": base_resources[path],
            "required_replay": "Run the #494 offline builder and #507 manifest expansion with the retained taxonomy bytes.",
        }
        for path in ANNUAL_TAXONOMY_BASE
    }
    refs[ANNUAL_TAXONOMY_DELTA] = {
        "status": "replay/qualification",
        "owner": "Fundamental Service fiscal taxonomy resource verification (#522)",
        "rationale": "The fiscal cache builder verifies the annual base pins and adds the named ECD resource.",
        "reader_refs": [builder_delta],
        "test_refs": [delta_test],
        "manifest_paths": list(ANNUAL_TAXONOMY_BASE),
        "base_manifests": base_pins,
        "resource_count": len(delta["resources"]),
        "base_cache_sha256": delta["base_cache_sha256"],
        "cache_sha256": delta["cache_sha256"],
        "resources": delta["resources"],
        "required_replay": "Rebuild offline using the two base manifests and retained ECD schema, then verify the target hash.",
    }
    guide = "docs/acceptance/issue-494-acceptance.md"
    if f"](../../{ANNUAL_FIXTURES}/README.md)" not in (root / guide).read_text():
        raise ValueError("annual statement fixture guide link missing")
    refs[f"{ANNUAL_FIXTURES}/README.md"] = {
        "status": "evidence",
        "owner": "Fundamental Service annual statement evidence (#494)",
        "rationale": "The #494 acceptance guide links to frozen-input and independent cash comparison instructions.",
        "consumer_paths": [guide],
        "required_replay": "Follow the #494 acceptance link and check the offline input requirements.",
    }
    test = "fundamental-service/tests/test_annual_statement_fixtures.py"
    boundary_nodes = (
        "test_boundary_expectations_distinguish_original_failures_and_synthetic_mutations",
        "test_boundary_zero_dimension_and_custom_observations_exist_in_raw_source",
    )
    boundary_tree = ast.parse((root / test).read_text())
    boundary_expression = ast.dump(
        ast.parse(
            '(FIXTURES / "issue494-boundary-cases.json").read_text()', mode="eval"
        ).body
    )
    boundary_line = next(
        node.lineno
        for node in ast.walk(boundary_tree)
        if isinstance(node, ast.Call) and ast.dump(node) == boundary_expression
    )
    refs[f"{ANNUAL_FIXTURES}/issue494-boundary-cases.json"] = {
        "status": "test",
        "owner": "Fundamental Service annual statement evidence (#494)",
        "rationale": "The annual fixture tests read the frozen boundaries and check the original refusals separately from synthetic mutations.",
        "reader_refs": [{"path": test, "line": boundary_line}],
        "test_refs": [
            reader(
                test, node, '{case["case_id"]: case for case in BOUNDARIES["cases"]}'
            )
            | {"node_id": f"{test}::{node}"}
            for node in boundary_nodes
        ],
        "required_replay": "Run the annual boundary controls with the separately retained SEC evidence directory for original reads.",
    }
    oracle_path = f"{ANNUAL_FIXTURES}/issue612-cash-oracle.json"
    oracle = json.loads((root / oracle_path).read_bytes())
    case_ids = sorted(case["case_id"] for case in oracle["cases"])
    if len(case_ids) != len(set(case_ids)) or not case_ids:
        raise ValueError("annual cash oracle case identities differ")
    refs[oracle_path] = {
        "status": "replay/qualification",
        "owner": "Fundamental Service independent cash comparison (#612)",
        "rationale": "The independent CLI reads the oracle and requires exact case coverage from the saved installed annual outputs.",
        "reader_refs": [
            reader(
                "fundamental-service/scripts/verify_statement_cash.py",
                "main",
                "args.oracle.read_text()",
            )
            | {"option": "--oracle"}
        ],
        "case_ids": case_ids,
        "source_oracle_sha256": oracle["source_oracle_sha256"],
        "required_replay": "Compare the five saved installed outputs using the #612 oracle and verify missing or substituted case refusal.",
    }
    if refs.keys() - blobs.keys():
        raise ValueError("annual statement registry references an untracked fixture")
    return refs


def equity_reconciliation_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the frozen #613 independent oracle to its accepted evidence only.

    The oracle deliberately excludes production selectors and arithmetic helpers.  Its
    consumer is the accepted #613 review/runtime evidence, so this function must not
    manufacture a runtime or test consumer from a basename match.
    """
    if ISSUE613_ORACLE not in blobs:
        if any(path.startswith(f"{EQUITY_RECONCILIATION}/") for path in blobs):
            raise ValueError("absent issue613 oracle")
        return {}
    raw = (root / ISSUE613_ORACLE).read_bytes()
    expected_sha = "873e10fbbe8d4e7c20fc9600f87b76b104b3f2b245057b16c5a090a0105c897f"
    if sha256(raw) != expected_sha:
        raise ValueError("issue613 oracle bytes or SHA differs")
    if blobs[ISSUE613_ORACLE] != "d21871aa3cf412958769fdd6a4b4884d4793d795":
        raise ValueError("issue613 oracle Git blob differs")
    oracle = json.loads(raw)
    expected_cases = {
        "tesla_fy2023",
        "tesla_fy2024",
    }
    if (
        oracle.get("protocol") != "statement-equity-independent-oracle-v1"
        or oracle.get("frozen_before_production_rules") is not True
        or oracle.get("source_oracle_sha256")
        != "f10872ee5da18622b319431a4a84126ea94e1fbd26737c725a70b2d89e45fad6"
        or {case.get("case_id") for case in oracle.get("cases", [])} != expected_cases
    ):
        raise ValueError("issue613 oracle protocol or case inventory differs")
    for path in (ISSUE613_ACCEPTANCE, ISSUE613_RUNTIME):
        if not (root / path).is_file():
            raise ValueError(f"missing issue613 accepted evidence: {path}")
    return {
        ISSUE613_ORACLE: {
            "status": "evidence",
            "owner": "Fundamental Service statement equity reconciliation (#613 independent review)",
            "consumer_paths": [ISSUE613_ACCEPTANCE, ISSUE613_RUNTIME],
            "protocol": oracle["protocol"],
            "case_ids": sorted(expected_cases),
            "source_oracle_sha256": oracle["source_oracle_sha256"],
            "frozen_before_production_rules": True,
            "rationale": "The accepted #613 review binds this frozen independent Decimal oracle. Production selectors, arithmetic helpers and release inputs explicitly exclude it.",
            "required_replay": "Preserve the frozen oracle and #613 acceptance/runtime receipts, then verify protocol, case inventory and bytes before any relocation; no production comparator is claimed.",
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": ISSUE613_ORACLE,
            },
            "negative_controls": [
                "missing file",
                "same-length content mutation",
                "wrong protocol or case identity",
            ],
        }
    }


def manifest_inputs(
    root: Path,
    prefix: str,
    blobs: dict[str, str],
    resource: dict,
    archive_revision: str | None,
) -> list[dict]:
    def read_packet(path: str) -> bytes:
        if archive_revision:
            return subprocess.check_output(
                ["git", "show", f"{archive_revision}:{path}"], cwd=root
            )
        return (root / path).read_bytes()

    inputs = []
    manifest_path = f"{prefix}/replay-input-manifest.json"
    if manifest_path in blobs:
        manifest = json.loads(read_packet(manifest_path))
        for entry in manifest["local_inputs"]:
            path = f"{prefix}/{entry['path']}"
            digest = sha256(read_packet(path)) if path in blobs else None
            inputs.append(
                {
                    "path": path,
                    "manifest": manifest_path,
                    "expected_sha256": entry["sha256"],
                    "matches": digest == entry["sha256"],
                }
            )
    freeze_path = f"{prefix}/source-freeze.json"
    if freeze_path in blobs:
        freeze = json.loads(read_packet(freeze_path))
        required = freeze.get("predecessor_resource_sha256")
        if required:
            inputs.append(
                {
                    "manifest": freeze_path,
                    "expected_sha256": required,
                    "path": next(
                        (
                            p["path"]
                            for p in resource["predecessors"]
                            if p["sha256"] == required
                        ),
                        None,
                    ),
                    "matches": any(
                        p["sha256"] == required for p in resource["predecessors"]
                    ),
                }
            )
    if archive_revision:
        for item in inputs:
            item["archive_revision"] = archive_revision
    return inputs


def verification_cohort_references(
    root: Path, blobs: dict[str, str]
) -> dict[str, dict]:
    """Bind the live independent release-gate cohort to its real consumers."""
    if GOLDEN_COHORT not in blobs:
        if any(path.startswith(f"{VERIFICATION_FIXTURES}/") for path in blobs):
            raise ValueError("absent golden cohort")
        return {}
    raw = (root / GOLDEN_COHORT).read_bytes()
    if (
        sha256(raw)
        != "e4cae921294cd0089205263c3c33a6f8081ea99d06a78c4a61756f511c080bbe"
    ):
        raise ValueError("golden cohort bytes or SHA differs")
    if blobs[GOLDEN_COHORT] != "e768051ceb7918a4cc14752b4a26853dae76657e":
        raise ValueError("golden cohort Git blob differs")
    cohort = json.loads(raw)
    cases = cohort.get("cases")
    if (
        set(cohort) != {"schema_version", "cohort_id", "base_request", "cases"}
        or cohort["schema_version"] != "fundamental-verification-cohort-v1"
        or cohort["cohort_id"] != "fundamental-engineering-cohort-v1"
        or not isinstance(cases, list)
        or len(cases) != 21
        or len({case.get("case_id") for case in cases}) != 21
    ):
        raise ValueError("golden cohort schema or case inventory differs")
    snapshots = {case.get("source_snapshot_id") for case in cases}
    if snapshots != {
        "apple-2024-original",
        "tesla-2024-original",
        "tesla-2025-amendment",
    }:
        raise ValueError("golden cohort source snapshot inventory differs")
    return {
        GOLDEN_COHORT: {
            "status": "live/runtime",
            "owner": "Fundamental Service independent verification release gate",
            "consumer_paths": [
                VERIFICATION_GATE,
                WORKFLOW,
                VERIFICATION_TEST,
                "fundamental-service/README.md",
            ],
            "reader_ref": {
                "path": VERIFICATION_GATE,
                "function": "run_release_gate",
                "line": resource_expression_line(
                    source_functions(root, VERIFICATION_GATE),
                    "run_release_gate",
                    "load_cohort_manifest(cohort_path)",
                ),
                "entrypoint": "python -m fundamental_service.verification_gate --cohort",
            },
            "test_refs": [
                {
                    "node_id": f"{VERIFICATION_TEST}::test_offline_cohort_has_required_counts_and_bound_source_bytes",
                    "line": 60,
                },
                {
                    "node_id": f"{VERIFICATION_TEST}::test_release_gate_replays_positive_and_explicit_abstention_cases",
                    "line": 84,
                },
            ],
            "ci_ref": {
                "path": WORKFLOW,
                "line": 363,
                "job": "fundamental-service-release-gate",
            },
            "schema": {
                "schema_version": cohort["schema_version"],
                "cohort_id": cohort["cohort_id"],
                "case_count": len(cases),
                "positive_count": sum(case.get("kind") == "positive" for case in cases),
                "abstain_or_degraded_count": sum(
                    case.get("kind") in {"abstain", "degraded"} for case in cases
                ),
                "source_snapshot_ids": sorted(snapshots),
            },
            "rationale": "The public release-gate entrypoint directly loads this cohort, verifies captured source bytes, runs production and independent challenger calculations, and fails on findings.",
            "required_replay": "Run the public verification_gate with the pinned cohort, require pass and the 21-case/3-snapshot counts, then run mutation/refusal controls before moving this fixture.",
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": GOLDEN_COHORT,
            },
            "negative_controls": [
                "missing file",
                "same-length source hash or identity mutation",
                "wrong schema",
                "duplicate case record",
                "restored bytes produce the original report digest",
            ],
        }
    }


def cvr_current_debt_references(root: Path, blobs: dict[str, str]) -> dict[str, dict]:
    """Bind the current CVR debt fixture to test and historical evidence use."""
    if CVR_CURRENT_DEBT_FIXTURE not in blobs:
        if (
            any(
                path.startswith("fundamental-service/tests/fixtures/") for path in blobs
            )
            and CVR_CURRENT_DEBT_OWNER_TEST in blobs
        ):
            raise ValueError("absent CVR current-debt fixture")
        return {}
    raw = (root / CVR_CURRENT_DEBT_FIXTURE).read_bytes()
    payload = json.loads(raw)
    expected_sources = {
        "Q2": ("0000019871-26-000022", "2026-06-30"),
        "Q3": ("0000019871-26-000025", "2026-09-30"),
    }
    if (
        payload.get("protocol")
        != "issue500-cvr-current-debt-source-evidence-fixture-v1"
    ):
        raise ValueError("CVR current-debt fixture protocol differs")
    if set(payload.get("sources", {})) != set(expected_sources):
        raise ValueError("CVR current-debt fixture source inventory differs")
    for label, (accession, period_end) in expected_sources.items():
        source = payload["sources"][label]
        if (
            source.get("cik") != "0000019871"
            or source.get("accession_number") != accession
            or source.get("period_end") != period_end
            or source.get("cutoff_at") != "2026-12-21T14:15:50.918044Z"
            or source.get("security_id") is not None
            or not isinstance(source.get("facts"), list)
        ):
            raise ValueError(
                f"CVR current-debt fixture {label} issuer/period/security differs"
            )
    q3_role_facts = [
        fact
        for fact in payload["sources"]["Q3"]["facts"]
        if fact.get("concept") == "us-gaap:OtherLiabilitiesCurrent"
        and fact.get("instant") == "2026-09-30"
        and fact.get("unit") == "iso4217:USD"
        and fact.get("value") == "1500000"
    ]
    if len(q3_role_facts) != 1:
        raise ValueError("CVR current-debt fixture Q3 mapped debt role differs")
    if (
        sha256(raw)
        != "918b4ecd64da2446a49d9b21d961838bc95e72a9cb5fd23ccf29094dbfb2a0ad"
        or blobs[CVR_CURRENT_DEBT_FIXTURE] != "4520d5fc603e31567ba6f14e137bcd4cb30d191e"
    ):
        raise ValueError("CVR current-debt fixture bytes or Git blob differs")

    historical_raw = subprocess.check_output(
        [
            "git",
            "show",
            f"{CVR_V31_FIXTURE_REVISION}:{CVR_CURRENT_DEBT_FIXTURE}",
        ],
        cwd=root,
    )
    if sha256(historical_raw) != CVR_V31_FIXTURE_SHA256:
        raise ValueError("CVR V31 historical fixture recovery bytes differ")
    historical_readmes = [
        f"docs/acceptance/issue-500-evidence/retained-execution-v{version}/README.md"
        for version in (31, 32, 33)
    ]
    if any(not (root / path).is_file() for path in historical_readmes):
        raise ValueError("CVR historical fixture receipt reference is missing")

    def reader(path: str, function: str, expression: str) -> dict:
        return {
            "path": path,
            "function": function,
            "line": resource_expression_line(
                source_functions(root, path), function, expression
            ),
        }

    reader_refs = []
    for path, function, expression in (
        (CVR_CURRENT_DEBT_OWNER_TEST, "_sources", "EVIDENCE_PATH.read_text()"),
        (CVR_QUARTERLY_OWNER_TEST, "_request", "FIXTURE.read_text()"),
        (
            CVR_PUBLIC_MAPPING_TEST,
            "test_public_current_debt_route_persists_current_only_owner_decision",
            "fixture_path.read_text()",
        ),
        (
            CVR_FACT_SET_TEST,
            "test_quarterly_fact_set_rebuilds_current_debt_candidate_from_approved_owner",
            "fixture_path.read_text()",
        ),
    ):
        reader_refs.append(reader(path, function, expression))
    test_refs = [
        f"{CVR_CURRENT_DEBT_OWNER_TEST}::test_registered_cvr_current_debt_selects_one_balance_sheet_fact",
        f"{CVR_CURRENT_DEBT_OWNER_TEST}::test_changed_or_incomplete_evidence_never_approves",
        f"{CVR_QUARTERLY_OWNER_TEST}::test_quarterly_handoff_approves_only_the_bound_cvr_current_debt_role",
        f"{CVR_QUARTERLY_OWNER_TEST}::test_quarterly_handoff_rejects_cutoff_or_accession_substitution",
        f"{CVR_PUBLIC_MAPPING_TEST}::test_public_current_debt_route_persists_current_only_owner_decision",
        f"{CVR_FACT_SET_TEST}::test_quarterly_fact_set_rebuilds_current_debt_candidate_from_approved_owner",
    ]
    return {
        CVR_CURRENT_DEBT_FIXTURE: {
            "status": "test",
            "owner": "Fundamental Service CVR current-debt mapping owner",
            "consumer_paths": [
                CVR_CURRENT_DEBT_OWNER_TEST,
                CVR_QUARTERLY_OWNER_TEST,
                CVR_PUBLIC_MAPPING_TEST,
                CVR_FACT_SET_TEST,
            ],
            "reader_refs": reader_refs,
            "test_refs": test_refs,
            "schema": {
                "protocol": payload["protocol"],
                "source_labels": ["Q2", "Q3"],
                "common_cik": "0000019871",
                "cutoff_at": "2026-12-21T14:15:50.918044Z",
                "source_identities": {
                    label: {"accession_number": accession, "period_end": period_end}
                    for label, (accession, period_end) in expected_sources.items()
                },
                "q3_mapped_fact": {
                    "concept": "us-gaap:OtherLiabilitiesCurrent",
                    "instant": "2026-09-30",
                    "unit": "iso4217:USD",
                    "value": "1500000",
                    "normalized_field": "current_interest_bearing_debt",
                },
                "fact_count": {
                    label: len(source["facts"])
                    for label, source in payload["sources"].items()
                },
            },
            "historical_evidence": {
                "receipt_paths": historical_readmes,
                "revision": CVR_V31_FIXTURE_REVISION,
                "blob": CVR_V31_FIXTURE_BLOB,
                "sha256": CVR_V31_FIXTURE_SHA256,
                "meaning": "V31-V33 receipts reference an earlier 44,886-byte fixture used for Q2/Q3 parser-report fact membership. These historical bytes differ from the current test fixture.",
            },
            "rationale": "Current exact readers are tests. The fixture supplies Q2 prior-instrument context and Q3 source facts for one current-debt role. No production application reader or package-data consumer is claimed.",
            "required_replay": "Run current-debt mapping, quarterly handoff and public current-debt/fact-set owner tests against the exact fixture; preserve the earlier V31 Git bytes for its historical evidence receipt.",
            "recovery_locator": {
                "revision": git(root, "rev-parse", "HEAD").strip(),
                "path": CVR_CURRENT_DEBT_FIXTURE,
            },
            "historical_recovery_locator": {
                "revision": CVR_V31_FIXTURE_REVISION,
                "path": CVR_CURRENT_DEBT_FIXTURE,
                "blob": CVR_V31_FIXTURE_BLOB,
                "sha256": CVR_V31_FIXTURE_SHA256,
            },
            "negative_controls": [
                "missing file",
                "same-length content mutation",
                "wrong issuer/period/security",
                "wrong Q3 debt concept/role",
                "restore current bytes and reproduce result",
            ],
            "claims_boundary": "Current-debt mapping evidence only. This fixture does not establish cutoff-bound common shares or issuer-wide awards, convertibles, warrants, rights, or other share-claim completeness.",
        }
    }


def verifier_tool_reads(source: str) -> list[str]:
    """Recognize the retained verifier's packet-local tool hash reads."""
    module = ast.parse(source)
    digest = ast.dump(
        ast.parse("hashlib.sha256(path.read_bytes()).hexdigest()", mode="eval").body
    )
    path_hash = ast.dump(ast.parse('digest(ROOT / "tools" / name)', mode="eval").body)
    if not any(
        isinstance(node, ast.FunctionDef)
        and node.name == "digest"
        and len(node.body) == 1
        and isinstance(node.body[0], ast.Return)
        and ast.dump(node.body[0].value) == digest
        for node in module.body
    ):
        return []
    for node in module.body:
        pair = assignment(node)
        if pair is None or pair[0] != "qualification_tool_source_hashes":
            continue
        match pair[1]:
            case ast.DictComp(
                key=ast.Name(id="name"),
                value=value,
                generators=[
                    ast.comprehension(
                        target=ast.Name(id="name"),
                        iter=ast.Tuple(elts=names),
                        ifs=[],
                        is_async=0,
                    )
                ],
            ) if ast.dump(value) == path_hash:
                return sorted(
                    f"tools/{name.value}"
                    for name in names
                    if isinstance(name, ast.Constant)
                    and isinstance(name.value, str)
                    and Path(name.value).name == name.value
                )
    return []


def qualification_packets(
    root: Path,
    blobs: dict[str, str],
    links: dict[str, dict],
    consumers: list[tuple[str, str]],
    archived_blobs: dict[str, str],
) -> dict[int, dict]:
    archive = json.loads((root / ARCHIVE).read_bytes())
    audit = json.loads((root / DIGEST_AUDIT).read_bytes())
    archived = archive["archived_qualification_packets"]
    historical = audit["archived_verifier_reruns"]
    smoke = audit["registry_recovery_smoke"]["results"]
    exceptions = {
        int(version.removeprefix("v")): item["reason"]
        for version, item in archive["qualification_retention_exceptions"].items()
    }
    exceptions.update(
        {
            49: "The historical verifier and installed-loader digests disagree.",
            53: "The digest audit records trailing data in a historical summary. Keep that receipt and the current tested packet.",
        }
    )
    packets = {}
    for resource in links.values():
        version_match = VERSION.fullmatch(resource["identity"])
        if not version_match:
            continue
        version = int(version_match[1])
        prefix = f"{EVIDENCE}/retained-execution-v{version}"
        packet_paths = [path for path in blobs if path.startswith(prefix + "/")]
        archive_record = archived.get(f"v{version}")
        if version == 20:
            archive_record = archive["archived_v20_packet"]
        if not packet_paths and not archive_record and version not in FIRST_BATCH:
            continue
        packet_blobs = blobs
        archive_revision = None
        if not packet_paths and archive_record and version != 20:
            packet_blobs = archived_blobs
            packet_paths = [
                path for path in packet_blobs if path.startswith(prefix + "/")
            ]
            archive_revision = archive_record["archive_commit"]
        verifier_paths = [
            path
            for path in packet_paths
            if path
            in {
                f"{prefix}/tools/verify-v{version}.py",
                f"{prefix}/verify-v{version}-bundle.py",
            }
        ]
        receipt_paths = [
            path
            for path in packet_paths
            if path
            in {
                f"{prefix}/verification-summary.json",
                f"{prefix}/command-receipts.txt",
                f"{prefix}/README.md",
                f"{prefix}/replay-input-manifest.json",
            }
        ]
        if archive_revision:
            path = archive_record["verifier"]
            verifier_paths = [path]
        verifiers = [
            {"path": path, "blob": packet_blobs[path]} for path in verifier_paths
        ]
        for verifier in verifiers:
            path = verifier["path"]
            if archive_revision:
                verifier["archive_revision"] = archive_revision
                source = git(root, "show", f"{archive_revision}:{path}")
            else:
                source = (root / path).read_text()
            tool_reads = [f"{prefix}/{tool}" for tool in verifier_tool_reads(source)]
            if missing := set(tool_reads) - packet_blobs.keys():
                raise ValueError(
                    f"missing verifier tools for {path}: {sorted(missing)}"
                )
            verifier["tool_reads"] = tool_reads
        history = historical.get(f"qualification_v{version}")
        packets[version] = {
            "path": prefix,
            "resource": resource["path"],
            "reviewed_in_first_batch": version in FIRST_BATCH,
            "bundle_consumers": sorted(
                {path for literal, path in consumers if literal == prefix}
            ),
            "verifiers": verifiers,
            "receipts": [
                {"path": path, "blob": packet_blobs[path]} for path in receipt_paths
            ],
            "archive": archive_record,
            "historical_replay": history,
            "recovery_smoke": smoke.get(str(version)),
            "manifest_inputs": manifest_inputs(
                root, prefix, packet_blobs, resource, archive_revision
            ),
            "first_unproved_judgment": exceptions.get(version),
            "required_replay": "Reproduce the original verifier and receipt before moving any packet.",
        }
        if version == 40:
            packets[version]["historical_replay"] = archive[
                "qualification_retention_exceptions"
            ]["v40"]
    return packets


def build_registry(root: Path, baseline: str, guidance_baseline: str) -> dict:
    target = git(root, "rev-parse", "HEAD").strip()
    baseline = git(root, "rev-parse", "--verify", f"{baseline}^{{commit}}").strip()
    if git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("generate the registry from a clean tracked checkout")
    blobs = git_blobs(root, target)
    archived_blobs = archived_qualification_tree(root, target)
    ledger = read_review((root / LEDGER).read_bytes())
    dispositions = review_paths(
        guidance_tree(root, guidance_baseline),
        guidance_tree(root, target),
        ledger,
        archived=archived_blobs,
    )
    if any(row["disposition"] == "needs_review" for row in dispositions):
        raise ValueError("guidance ledger has pending paths")
    refs = qualification_resources(root, loader_links((root / LOADER).read_text()))
    by_resource = {ref["path"]: ref for ref in refs.values()}
    consumers = test_consumers(root, blobs)
    quarterly_fixtures = quarterly_fixture_references(root, blobs)
    cash_oracles = cash_oracle_references(root, blobs)
    provider_oracles = provider_baseline_references(root, blobs)
    sec_captures = sec_capture_references(root, blobs)
    public_sources = public_source_references(root, blobs)
    source_coverage = source_coverage_references(root, blobs)
    annual_statements = annual_statement_references(root, blobs)
    equity_reconciliation = equity_reconciliation_references(root, blobs)
    verification_cohort = verification_cohort_references(root, blobs)
    cvr_current_debt = cvr_current_debt_references(root, blobs)
    jurisdiction = jurisdiction_fixture_references(root, blobs)
    final_unknown = final_unknown_fixture_references(root, blobs)
    automatic_admission = automatic_admission_references(root, blobs)
    development_trust_roots = development_trust_root_references(root, blobs)
    installed_resources = packaged_resource_references(root, blobs)
    historical_resources = historical_qualification_resources(root, blobs)
    if by_resource.keys() & historical_resources.keys():
        raise ValueError("historical qualification has a current loader consumer")
    packets = qualification_packets(root, blobs, refs, consumers, archived_blobs)
    patterns = package_patterns(root)
    audit = build_inventory(root, tracked_paths=list(blobs))
    assets = []
    manifest_consumers: dict[str, set[str]] = defaultdict(set)
    verifier_consumers: dict[str, list[dict]] = defaultdict(list)
    for packet in packets.values():
        for entry in packet["manifest_inputs"]:
            if entry["matches"]:
                manifest_consumers[entry["path"]].add(entry["manifest"])
        for verifier in packet["verifiers"]:
            for tool in verifier["tool_reads"]:
                verifier_consumers[tool].append(
                    {
                        key: value
                        for key, value in verifier.items()
                        if key != "tool_reads"
                    }
                )

    @lru_cache
    def archive_blobs(revision: str) -> dict[str, str]:
        reachable = subprocess.run(
            ["git", "merge-base", "--is-ancestor", revision, target],
            cwd=root,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return git_blobs(root, revision) if reachable.returncode == 0 else {}

    for candidate in audit["assets"]:
        if candidate["category"] not in AUDITED_CATEGORIES:
            continue
        path = candidate["path"]
        package_path = path.removeprefix(PACKAGE + "/")
        packaged = path.startswith(PACKAGE + "/") and package_data_matches(
            package_path, patterns
        )
        bundle = BUNDLE.match(path)
        packet = packets.get(int(bundle[1]), {}) if bundle else {}
        test_paths = {
            consumer
            for literal, consumer in consumers
            if path == f"fundamental-service/tests/{literal}"
            or path == f"{RESOURCES}/{literal}"
        }
        test_paths.update(packet.get("bundle_consumers", []))
        quarterly = quarterly_fixtures.get(path)
        cash_oracle = cash_oracles.get(path)
        provider_oracle = provider_oracles.get(path)
        sec_capture = sec_captures.get(path)
        public_source = public_sources.get(path)
        coverage = source_coverage.get(path)
        annual = annual_statements.get(path)
        equity = equity_reconciliation.get(path)
        verification = verification_cohort.get(path)
        cvr_debt = cvr_current_debt.get(path)
        jurisdiction_ref = jurisdiction.get(path)
        final_unknown_ref = final_unknown.get(path)
        if cvr_debt:
            test_paths.update(ref["path"] for ref in cvr_debt["reader_refs"])
        if jurisdiction_ref:
            test_paths.update(ref["path"] for ref in jurisdiction_ref["reader_refs"])
        if final_unknown_ref:
            test_paths.update(final_unknown_ref["consumer_paths"])
        if verification:
            test_paths.update(
                ref["node_id"].split("::", 1)[0] for ref in verification["test_refs"]
            )
        admission = automatic_admission.get(path)
        trust_root = development_trust_roots.get(path)
        provider_test = provider_oracle.get("test_ref") if provider_oracle else None
        quarterly_test = quarterly["test_ref"] if quarterly else None
        if quarterly_test:
            test_paths.add(quarterly_test["node_id"].split("::", 1)[0])
        cash_test = cash_oracle["test_ref"] if cash_oracle else None
        if cash_test:
            test_paths.add(CASH_TEST)
        if provider_test:
            test_paths.add(PROVIDER_TEST)
        captured_fixture = sec_capture or public_source
        if captured_fixture:
            test_paths.update(
                ref["node_id"].split("::", 1)[0]
                for ref in captured_fixture["test_refs"]
            )
        if coverage and (coverage_test := coverage.get("test_ref")):
            test_paths.add(coverage_test["node_id"].split("::", 1)[0])
        if annual:
            test_paths.update(
                ref["node_id"].split("::", 1)[0] for ref in annual.get("test_refs", ())
            )
        loader = by_resource.get(path)
        installed = installed_resources.get(path)
        historical = historical_resources.get(path)
        if installed:
            if not packaged:
                raise ValueError(
                    f"installed consumer resource is absent from package data: {path}"
                )
            test_paths.add(installed["test_node"].split("::", 1)[0])
        loader_path = LOADER if loader else None
        if installed:
            loader_path = installed["owner_path"]
        status, rationale = asset_status(
            loader=bool(loader_path),
            test=bool(test_paths),
            retained=bool(packet),
            archived=False,
            packaged=packaged,
        )
        if historical:
            status = "replay/qualification"
            rationale = "An installed historical loader pins these bytes and its exact source closure."
        if path in ledger and ledger[path]["disposition"] != "retain":
            raise ValueError(f"tracked asset contradicts path ledger: {path}")
        manifests = manifest_consumers[path]
        original = installed.get("reviewed_original") if installed else None
        if installed and installed["manifest"]:
            manifests.add(installed["manifest"])
        if installed and "reviewed_original" in installed and not original:
            status = "unknown"
            rationale = "The installed scope has no tracked reviewed-original receipt."
        if cash_oracle:
            status = cash_oracle["status"]
            rationale = cash_oracle["rationale"]
            manifests.add(cash_oracle["manifest"])
        if provider_oracle:
            status = provider_oracle["status"]
            rationale = (
                "The retained #625 verifier opens this input on the checked publication path."
                if status == "replay/qualification"
                else "The #625 result retains the frozen source expectation for this refusal."
            )
            manifests.add(provider_oracle["manifest"])
        if sec_capture:
            if sec_manifest := sec_capture.get("manifest"):
                manifests.add(sec_manifest)
            rationale = "The SEC capture integrity test reads these exact fixture bytes. Preserve the manifest pin and recorded consumer controls."
        if public_source:
            if public_manifest := public_source.get("manifest"):
                manifests.add(public_manifest)
            rationale = "The public source capture integrity test reads these exact fixture bytes."
        if coverage:
            status = coverage["status"]
            rationale = coverage["rationale"]
            if "reader_ref" in coverage:
                manifests.add(SOURCE_COVERAGE_MANIFEST)
        if annual:
            status = annual["status"]
            rationale = annual["rationale"]
            manifests.update(annual.get("manifest_paths", ()))
        if equity:
            status = equity["status"]
            rationale = equity["rationale"]
        if verification:
            status = verification["status"]
            rationale = verification["rationale"]
        if cvr_debt:
            status = cvr_debt["status"]
            rationale = cvr_debt["rationale"]
        if jurisdiction_ref:
            status = jurisdiction_ref["status"]
            rationale = jurisdiction_ref["rationale"]
        if final_unknown_ref:
            status = final_unknown_ref["status"]
            rationale = final_unknown_ref["rationale"]
        if admission:
            status = admission["status"]
            rationale = admission["rationale"]
            manifests.update(admission.get("manifest_paths", ()))
        if trust_root:
            status = trust_root["status"]
            rationale = trust_root["rationale"]
        if quarterly and path != QUARTERLY_MANIFEST:
            manifests.add(QUARTERLY_MANIFEST)
        if quarterly_test and status == "test":
            rationale = "The registered fiscal test opens this manifest-bound file."
        if quarterly and status == "unknown":
            status = "replay/qualification"
            rationale = "The independent #495 reference replay verifies this file."
        quarterly_guide = path == f"{QUARTERLY_FIXTURES}/README.md"
        if quarterly_guide and status == "unknown" and path in ledger:
            status = "evidence"
            rationale = (
                "The retained #495 guide documents the source replay and golden corpus."
            )
        verifier_reads = verifier_consumers[path]
        verified_paths = sorted(
            test_paths
            | manifests
            | (set(coverage["consumer_paths"]) if coverage else set())
            | (set(annual.get("consumer_paths", ())) if annual else set())
            | (
                {ref["path"] for ref in annual.get("reader_refs", ())}
                if annual
                else set()
            )
            | {read["path"] for read in verifier_reads}
            | ({original["receipt_path"]} if original else set())
            | ({loader_path} if loader_path else set())
            | (
                {installed["consumer_path"]}
                if installed and "consumer_path" in installed
                else set()
            )
            | ({cash_oracle["owner_path"]} if cash_oracle else set())
            | (
                {provider_oracle["consumer_path"], PROVIDER_RESULTS}
                if provider_oracle
                else set()
            )
            | ({QUARTERLY_REFERENCE} if quarterly else set())
            | (
                {sec_capture["reader_ref"]["path"]}
                if sec_capture and "reader_ref" in sec_capture
                else set()
            )
            | (
                {"docs/acceptance/issue-495-acceptance.md"}
                if quarterly_guide
                else set()
            )
            | (set(admission.get("consumer_paths", ())) if admission else set())
            | (set(trust_root.get("consumer_paths", ())) if trust_root else set())
            | (set(equity.get("consumer_paths", ())) if equity else set())
            | (set(verification.get("consumer_paths", ())) if verification else set())
            | (set(cvr_debt.get("consumer_paths", ())) if cvr_debt else set())
            | (
                set(jurisdiction_ref.get("consumer_paths", ()))
                if jurisdiction_ref
                else set()
            )
            | (
                set(final_unknown_ref.get("consumer_paths", ()))
                if final_unknown_ref
                else set()
            )
        )
        assets.append(
            {
                "path": path,
                "status": status,
                "owner": ledger[path]["owner"]
                if path in ledger
                else (
                    "Fundamental Service cash-continuation verification (#639)"
                    if cash_oracle
                    else "Fundamental Service provider baseline verification (#625)"
                    if provider_oracle
                    else "Fundamental Service SEC capture verification"
                    if sec_capture
                    else "Fundamental Service public source capture verification"
                    if public_source
                    else "Fundamental Service source coverage verification (#493)"
                    if coverage
                    else annual["owner"]
                    if annual
                    else equity["owner"]
                    if equity
                    else verification["owner"]
                    if verification
                    else cvr_debt["owner"]
                    if cvr_debt
                    else jurisdiction_ref["owner"]
                    if jurisdiction_ref
                    else final_unknown_ref["owner"]
                    if final_unknown_ref
                    else admission["owner"]
                    if admission
                    else trust_root["owner"]
                    if trust_root
                    else "Fundamental Service"
                ),
                "blob": blobs[path],
                "sha256": candidate["sha256"],
                "consumer_paths": verified_paths,
                "basename_discovery_paths": sorted(
                    {ref["path"] for ref in candidate["direct_references"]}
                ),
                "loader_evidence": loader_path,
                "test_evidence": sorted(test_paths),
                "package_data_evidence": PROJECT if packaged else None,
                "manifest_evidence": sorted(
                    manifests | set(admission.get("manifest_paths", ()))
                    if admission
                    else manifests
                ),
                "verifier_evidence": verifier_reads,
                "ci_evidence": WORKFLOW if loader_path or test_paths else None,
                "ledger_disposition": ledger.get(path, {}).get("disposition"),
                "replacement_or_archive_locator": None,
                "required_replay": packet.get("required_replay")
                or (
                    "Verify the installed loader and qualification before moving this resource."
                    if loader
                    else None
                ),
                "rationale": rationale,
            }
        )
        if equity:
            assets[-1]["equity_reconciliation_evidence"] = equity
            assets[-1]["recovery_locator"] = equity["recovery_locator"]
            assets[-1]["required_replay"] = equity["required_replay"]
        if verification:
            assets[-1]["verification_cohort_evidence"] = verification
            assets[-1]["recovery_locator"] = verification["recovery_locator"]
            assets[-1]["required_replay"] = verification["required_replay"]
            assets[-1]["test_refs"] = verification["test_refs"]
        if cvr_debt:
            assets[-1]["cvr_current_debt_evidence"] = cvr_debt
            assets[-1]["recovery_locator"] = cvr_debt["recovery_locator"]
            assets[-1]["required_replay"] = cvr_debt["required_replay"]
            assets[-1]["test_refs"] = [
                {"node_id": node_id} for node_id in cvr_debt["test_refs"]
            ]
        if jurisdiction_ref:
            assets[-1]["jurisdiction_fixture_evidence"] = jurisdiction_ref
            assets[-1]["recovery_locator"] = jurisdiction_ref["recovery_locator"]
            assets[-1]["required_replay"] = jurisdiction_ref["required_replay"]
            assets[-1]["test_refs"] = [
                {"path": ref["path"], "function": ref["function"], "line": ref["line"]}
                for ref in jurisdiction_ref["reader_refs"]
            ]
        if final_unknown_ref:
            assets[-1]["final_unknown_fixture_evidence"] = final_unknown_ref
            assets[-1]["recovery_locator"] = final_unknown_ref["recovery_locator"]
            assets[-1]["required_replay"] = final_unknown_ref["required_replay"]
        if historical:
            assets[-1]["historical_loader_evidence"] = historical
            assets[-1]["recovery_locator"] = {
                "revision": historical["revision"],
                "path": path,
            }
            assets[-1]["required_replay"] = (
                "Rebuild the historical wheel using the pinned source revisions and "
                "replay valid, missing, and corrupt resource controls before moving this resource."
            )
        if installed:
            integrity = installed.get("integrity")
            if integrity:
                assets[-1]["rationale"] = integrity
                replay = "Run the installed reader with valid, missing and corrupt bytes before moving this resource."
            elif installed["pinned_sha256"] is None:
                assets[-1]["rationale"] = (
                    "The installed fiscal registry loader reads this manifest. The mapping policy binds its parsed contents."
                )
                replay = "Replay the installed fiscal registry and its mapping policy before moving this manifest."
            else:
                replay = "Run the installed consumer and its hash-refusal control before moving this resource."
            assets[-1]["installed_resource_evidence"] = installed
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = replay
        if cash_oracle:
            assets[-1]["cash_oracle_evidence"] = cash_oracle
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = (
                "Verify #639 inputs from their Git bytes and replay the retained six-case verifier before moving them."
            )
        if cash_test:
            assets[-1]["test_refs"] = [cash_test]
        if provider_oracle:
            assets[-1]["provider_baseline_evidence"] = provider_oracle
            assets[-1]["recovery_locator"] = {
                "revision": PROVIDER_REPLAY_REVISION,
                "path": path,
            }
            assets[-1]["required_replay"] = (
                "Verify the Git bytes and run the original #625 verifier on the retained cohort."
            )
        if provider_test:
            assets[-1]["test_refs"] = [provider_test]
        if sec_capture:
            assets[-1]["sec_capture_evidence"] = sec_capture
            assets[-1]["test_refs"] = sec_capture["test_refs"]
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = (
                "Verify the SEC capture integrity test and the recorded source or parser controls before moving a fixture."
            )
        if public_source:
            assets[-1]["public_source_capture_evidence"] = public_source
            assets[-1]["test_refs"] = public_source["test_refs"]
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = (
                "Run capture integrity and the recorded FDIC parser controls before moving a fixture."
            )
        if coverage:
            assets[-1]["source_coverage_evidence"] = coverage
            if "test_ref" in coverage:
                assets[-1]["test_refs"] = [coverage["test_ref"]]
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = (
                "Verify the release archive and follow the pinned #493 offline replay procedure."
            )
        if annual:
            assets[-1]["annual_statement_evidence"] = annual
            if "test_refs" in annual:
                assets[-1]["test_refs"] = annual["test_refs"]
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
            assets[-1]["required_replay"] = annual["required_replay"]
        if admission:
            assets[-1]["automatic_admission_evidence"] = admission
            assets[-1]["recovery_locator"] = admission["recovery_locator"]
            assets[-1]["required_replay"] = admission["required_replay"]
        if trust_root:
            assets[-1]["development_trust_root_evidence"] = trust_root
            assets[-1]["recovery_locator"] = trust_root["recovery_locator"]
            assets[-1]["required_replay"] = trust_root["required_replay"]
        if quarterly or quarterly_guide:
            assets[-1]["recovery_locator"] = {"revision": target, "path": path}
        if quarterly:
            assets[-1]["reference_replay"] = {
                "consumer": QUARTERLY_REFERENCE,
                "manifest": QUARTERLY_MANIFEST,
                "role": quarterly["role"],
            }
            assets[-1]["required_replay"] = (
                "Run the #495 reference verifier before moving a manifest member."
            )
        if quarterly_test:
            assets[-1]["test_refs"] = [quarterly_test]
    for path, decision in ledger.items():
        bundle = BUNDLE.match(path)
        if not bundle or path in blobs:
            continue
        record = packets.get(int(bundle[1]), {}).get("archive") or {}
        match = re.search(
            r"/(?:blob|tree)/([0-9a-f]{40})/([^ |]+)", decision["evidence"]
        )
        candidates = [match.groups()] if match else []
        for key in ("archive_commit", "merged_bundle_copy"):
            if record.get(key):
                candidates.append((record[key], path))
        locator = next(
            (
                {"revision": revision, "path": archived_path}
                for revision, archived_path in candidates
                if archive_blobs(revision).get(archived_path) == decision["blob"]
            ),
            None,
        )
        replacement = decision.get("replacement")
        status, rationale = asset_status(
            loader=False,
            test=False,
            retained=False,
            archived=bool(locator or replacement),
            packaged=False,
        )
        assets.append(
            {
                "path": path,
                "status": status,
                "owner": decision["owner"],
                "blob": decision["blob"],
                "sha256": None,
                "consumer_paths": sorted(
                    manifest_consumers[path]
                    | {read["path"] for read in verifier_consumers[path]}
                ),
                "basename_discovery_paths": [],
                "loader_evidence": None,
                "test_evidence": [],
                "package_data_evidence": None,
                "manifest_evidence": sorted(manifest_consumers[path]),
                "verifier_evidence": verifier_consumers[path],
                "ci_evidence": None,
                "ledger_disposition": decision["disposition"],
                "replacement_or_archive_locator": locator or replacement,
                "declared_archive_locator": dict(
                    zip(("revision", "path"), match.groups())
                )
                if match
                else None,
                "required_replay": "Keep the existing archive receipt and verify recovery before relocating it.",
                "rationale": rationale,
            }
        )
    assets.sort(key=lambda row: row["path"])
    if len(assets) != len({row["path"] for row in assets}):
        raise ValueError("asset paths must be unique")
    registry = {
        "protocol": "fundamental-asset-registry-v1",
        "baseline_commit": baseline,
        "target_commit": target,
        "tool_sha256": {
            path: sha256((root / path).read_bytes())
            for path in (
                AUDIT,
                "scripts/fundamental_asset_registry.py",
                "scripts/inventory_repository_guidance.py",
            )
        },
        "input_blobs": {
            path: blobs[path]
            for path in (LOADER, PROJECT, ARCHIVE, LEDGER, DIGEST_AUDIT, WORKFLOW)
        },
        "guidance_ledger": {"path": LEDGER, "paths": len(dispositions), "pending": 0},
        "dynamic_loader_discovery": audit["dynamic_import_inventory"],
        "package_data_patterns": patterns,
        "status_counts": dict(Counter(row["status"] for row in assets)),
        "assets": assets,
        "loader_resources": list(refs.values()),
        "qualification_packets": packets,
    }
    registry["inventory_sha256"] = sha256(canonical_json(registry))
    return registry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default="HEAD")
    parser.add_argument(
        "--guidance-baseline", default="cfc1fcea411d104ab2cc6e1efdbeb0ac749f4f87"
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        root = Path(__file__).resolve().parents[1]
        registry = build_registry(root, args.baseline, args.guidance_baseline)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    args.output.write_bytes(canonical_json(registry) + b"\n")
    print(
        f"{len(registry['assets'])} assets, {len(registry['loader_resources'])} loader resources. "
        f"Inventory SHA-256 {registry['inventory_sha256']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
