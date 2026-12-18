from __future__ import annotations

import hashlib
import importlib.util
import json
import shlex
import sys
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


manifest = json.loads((root / "integrity-manifest.json").read_bytes())
errors: list[str] = []
for item in manifest["files"]:
    path = root / item["path"]
    if not path.is_file():
        errors.append(f"missing:{item['path']}")
        continue
    raw = path.read_bytes()
    if len(raw) != item["size"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
        errors.append(f"hash_or_size:{item['path']}")
    if path.suffix == ".json":
        json.loads(raw)

resource_path = root / "retained-annual-mapping-31b-execution-500-v13.json"
resource = json.loads(resource_path.read_bytes())
freeze = json.loads((root / "source-freeze.json").read_bytes())
executing = json.loads((root / "executing-sources-frozen.json").read_bytes())
changed = json.loads((root / "changed-executing-sources.json").read_bytes())
predecessor_path = (
    root / "predecessors/v12/retained-annual-mapping-31b-execution-500-v12.json"
)
predecessor_raw = predecessor_path.read_bytes()
predecessor = json.loads(predecessor_raw)
if hashlib.sha256(predecessor_raw).hexdigest() != freeze["predecessor_resource_sha256"]:
    errors.append("qualified_v11_predecessor_hash")
if predecessor["qualification_id"] != "issue500-original31b-execution-v12":
    errors.append("qualified_v11_predecessor_id")
if not set(predecessor.get("executing_sources", {})) <= set(executing):
    errors.append("predecessor_closure_not_preserved")
if (
    len(executing) != 73
    or hashlib.sha256(canonical(executing)).hexdigest()
    != freeze["executing_closure_digest"]
):
    errors.append("executing_closure_identity")
if set(changed) != {
    "contracts.py",
    "equity_coverage.py",
    "sec_capture.py",
    "sec_legacy_document.py",
    "sec_source.py",
    "snapshots.py",
    "source_acquisition.py",
}:
    errors.append("changed_executing_source_set")
else:
    for name, digest in predecessor.get("executing_sources", {}).items():
        if name not in changed and executing.get(name) != digest:
            errors.append(f"unmodified_predecessor_source_changed:{name}")
    for name, item in changed.items():
        previous = item.get("previous_sha256")
        if previous is None:
            if name in predecessor["executing_sources"]:
                errors.append(f"new_executing_source_was_already_qualified:{name}")
        elif predecessor["executing_sources"].get(name) != previous:
            errors.append(f"previous_executing_source_hash:{name}")
        if executing.get(name) != item.get("current_sha256"):
            errors.append(f"current_executing_source_hash:{name}")
if resource["qualification_id"] != "issue500-original31b-execution-v13":
    errors.append("successor_qualification_id")
if resource["executing_sources"] != executing:
    errors.append("resource_closure_mismatch")
if (
    hashlib.sha256(resource_path.read_bytes()).hexdigest()
    != manifest["resource_sha256"]
):
    errors.append("resource_manifest_hash")

candidate_mapping = json.loads(
    (root / "candidate/qualification-output.json").read_bytes()
)
official_mapping = json.loads(
    (root / "official/qualification-output.json").read_bytes()
)
if candidate_mapping["count"] != 500 or candidate_mapping != official_mapping:
    errors.append("candidate_official_mapping_replay")
if candidate_mapping["statuses"] != {"approved": 490, "abstain": 10}:
    errors.append("mapping_status_counts")
summary = json.loads((root / "candidate/summary.json").read_bytes())
if summary["successor"]["resource_sha256"] != manifest["resource_sha256"]:
    errors.append("summary_resource_hash")
if (
    summary["predecessor"]["resource_sha256"]
    != hashlib.sha256(predecessor_raw).hexdigest()
):
    errors.append("summary_qualified_v11_predecessor_hash")

candidate_history = json.loads((root / "candidate/historical-output.json").read_bytes())
official_history = json.loads((root / "official/historical-output.json").read_bytes())
if candidate_history["status"] != "PASS" or official_history["status"] != "PASS":
    errors.append("historical_replay_status")
if len(candidate_history["cases"]) != 4 or len(official_history["cases"]) != 4:
    errors.append("historical_publication_count")
if sum(len(case["v1_classifications"]) for case in official_history["cases"]) != 20:
    errors.append("historical_classification_count")
if [case["saved_result_sha256"] for case in candidate_history["cases"]] != [
    case["saved_result_sha256"] for case in official_history["cases"]
]:
    errors.append("candidate_official_historical_results")
if (
    candidate_history | {"retained_reprojection": "deployment_loader"}
    != official_history
):
    errors.append("candidate_official_historical_output")
receipts = json.loads((root / "replay-command-receipts.json").read_bytes())
receipt_names = {item["name"] for item in receipts["commands"]}
if receipt_names != {
    "candidate-mapping",
    "candidate-historical",
    "official-mapping",
    "official-historical",
}:
    errors.append("replay_command_receipt_set")
for receipt in receipts["commands"]:
    log_path = root / receipt["log"]
    if not log_path.is_file():
        errors.append(f"replay_command_log_missing:{receipt['name']}")
        continue
    log_raw = log_path.read_bytes()
    if (
        receipt["exit_code"] != 0
        or len(log_raw) != receipt["stdout_bytes"]
        or hashlib.sha256(log_raw).hexdigest() != receipt["stdout_sha256"]
    ):
        errors.append(f"replay_command_receipt_mismatch:{receipt['name']}")
receipt_by_name = {item["name"]: item for item in receipts["commands"]}
official_identity_path = root / "official/code-identity.json"
official_identity = json.loads(official_identity_path.read_bytes())
official_revisions = {
    receipt_by_name[name]["environment"].get("deployment_repository_revision")
    for name in ("official-mapping", "official-historical")
}
official_loader_hashes = {
    receipt_by_name[name]["environment"].get("deployment_loader_sha256")
    for name in ("official-mapping", "official-historical")
}
official_identity_hashes = {
    receipt_by_name[name]["environment"].get("deployment_module_identity_sha256")
    for name in ("official-mapping", "official-historical")
}
if (
    len(official_revisions) != 1
    or None in official_revisions
    or next(iter(official_revisions)) != official_identity.get("repository_revision")
    or len(official_loader_hashes) != 1
    or len(official_identity_hashes) != 1
    or next(iter(official_identity_hashes))
    != hashlib.sha256(official_identity_path.read_bytes()).hexdigest()
):
    errors.append("official_loader_code_identity_receipt")
else:
    repository = Path.cwd()
    loader_path = (
        repository
        / "fundamental-service/src/fundamental_service/retained_annual_mapping.py"
    )
    if not loader_path.is_file() or hashlib.sha256(
        loader_path.read_bytes()
    ).hexdigest() != next(iter(official_loader_hashes)):
        errors.append("official_loader_source_hash")
    module_paths = {
        "automatic_mapping": "automatic_mapping.py",
        "statement_cash": "statement_cash.py",
        "statement_cash_membership": "statement_cash_membership.py",
        "statement_profiles": "statement_profiles.py",
        "statement_releases": "statement_releases.py",
    }
    for module, filename in module_paths.items():
        expected = executing.get(filename)
        recorded = official_identity.get("modules", {}).get(module, {})
        actual_path = (
            repository / "fundamental-service/src/fundamental_service" / filename
        )
        if (
            expected is None
            or recorded.get("path")
            != f"fundamental-service/src/fundamental_service/{filename}"
            or recorded.get("sha256") != expected
            or not actual_path.is_file()
            or hashlib.sha256(actual_path.read_bytes()).hexdigest() != expected
        ):
            errors.append(f"official_loader_executing_module:{module}")

formal = json.loads((root / "market-source-formal-service-refusal.json").read_bytes())
identity = json.loads((root / "formal-source-probe-identity.json").read_bytes())
result = formal["service_result"]
capture_fields = (
    "source_id",
    "source_profile",
    "status",
    "issue_codes",
    "valuation_timestamp",
    "available_at",
    "content_sha256",
)


def service_capture_receipt(capture: dict[str, object]) -> dict[str, object]:
    return {field: capture.get(field) for field in capture_fields}


for result_key, identity_key in (
    ("issuer_cik", "issuer_cik"),
    ("security", "security_id"),
    ("model", "model"),
    ("valuation_timestamp", "valuation_timestamp"),
    ("current_source_attempt_id", "current_source_attempt_id"),
    ("source_plan_artifact_id", "source_plan_artifact_id"),
    ("source_plan_compilation_digest", "source_plan_compilation_digest"),
    ("source_acquisition_artifact_id", "source_acquisition_artifact_id"),
    ("source_acquisition_digest", "source_acquisition_digest"),
    ("runner_exit_code", "runner_exit_code"),
):
    if result.get(result_key) != identity.get(identity_key):
        errors.append(f"formal_probe_identity:{result_key}")
if result.get("status") != "blocked":
    errors.append("formal_source_outcome")
if result.get("current_source_issue_codes") != identity["current_source_issue_codes"]:
    errors.append("formal_source_refusal_code")
if identity.get("capture_receipts") != [
    service_capture_receipt(capture) for capture in result.get("captures", [])
]:
    errors.append("formal_probe_capture_receipts")
if identity.get("probe_kind") != "current_source_connectivity_diagnostic":
    errors.append("formal_probe_kind")
if identity.get("valuation_timestamp") != "2026-12-16T13:02:47Z":
    errors.append("formal_probe_cutoff")
service_path = root / result["file"]
export_path = root / result["artifact_capture_export"]
if (
    not service_path.is_file()
    or hashlib.sha256(service_path.read_bytes()).hexdigest() != result["sha256"]
):
    errors.append("formal_probe_service_artifact_hash")
if (
    not export_path.is_file()
    or hashlib.sha256(export_path.read_bytes()).hexdigest()
    != result["artifact_capture_export_sha256"]
):
    errors.append("formal_probe_capture_export_hash")
if service_path.is_file() and export_path.is_file():
    service = json.loads(service_path.read_bytes())
    export = json.loads(export_path.read_bytes())
    records = {item["artifact_id"]: item for item in export}
    attempt = records.get(identity["current_source_attempt_id"])
    acquisition = records.get(identity["source_acquisition_artifact_id"])
    if (
        service.get("status") != "blocked"
        or service.get("current_source_issue_codes")
        != identity["current_source_issue_codes"]
        or service.get("source_plan_issue_codes") != identity["source_plan_issue_codes"]
        or service.get("source_plan_request_digest")
        != identity["source_plan_request_digest"]
        or service.get("source_plan_compilation_digest")
        != identity["source_plan_compilation_digest"]
    ):
        errors.append("formal_probe_service_result_binding")
    source_ref = service.get("source_plan_ref", {})
    acquisition_ref = service.get("source_acquisitions", {}).get("artifact", {})
    lineage = service.get("lineage", {})
    source_selection_lineage = lineage.get("current_source_selection", {})
    acquisition_lineage = lineage.get("source_acquisition", {})
    if (
        source_ref.get("artifact_id") != identity["source_plan_artifact_id"]
        or source_ref.get("content_hash") != identity["source_plan_digest"]
        or service.get("source_plan_request_digest")
        != identity["source_plan_request_digest"]
        or service.get("source_plan_compilation_digest")
        != identity["source_plan_compilation_digest"]
        or acquisition_ref.get("artifact_id")
        != identity["source_acquisition_artifact_id"]
        or acquisition_ref.get("content_hash") != identity["source_acquisition_digest"]
        or source_selection_lineage.get("artifact_id")
        != identity["current_source_attempt_id"]
        or source_selection_lineage.get("source_digest")
        != identity["source_plan_digest"]
        or acquisition_lineage.get("artifact_id")
        != identity["source_acquisition_artifact_id"]
        or acquisition_lineage.get("output_digest")
        != identity["source_acquisition_digest"]
    ):
        errors.append("formal_probe_source_reference_binding")
    if attempt is None or acquisition is None:
        errors.append("formal_probe_artifact_lineage")
    else:
        artifact_captures = attempt["payload"].get("captures", [])
        if len(artifact_captures) != len(identity["capture_receipts"]):
            errors.append("formal_probe_capture_count")
        for capture, expected in zip(
            artifact_captures, identity["capture_receipts"], strict=False
        ):
            request = capture.get("request", {})
            source = capture.get("source") or {}
            actual = {
                "source_id": request.get("source_id"),
                "source_profile": request.get("source_profile"),
                "status": capture.get("status"),
                "issue_codes": capture.get("issue_codes"),
                "valuation_timestamp": request.get("valuation_timestamp"),
                "available_at": capture.get("available_at"),
                "content_sha256": source.get("content_sha256"),
            }
            if actual != expected:
                errors.append("formal_probe_capture_artifact_binding")
                break
            if actual["valuation_timestamp"] != identity["valuation_timestamp"]:
                errors.append("formal_probe_capture_cutoff_binding")
                break
            available_at = actual["available_at"]
            if available_at is None:
                if (
                    actual["status"] != "failed"
                    or "SOURCE_UNAVAILABLE" not in actual["issue_codes"]
                ):
                    errors.append("formal_probe_unavailable_capture_status")
                    break
            else:
                captured_at = datetime.fromisoformat(
                    str(available_at).replace("Z", "+00:00")
                )
                valuation_at = datetime.fromisoformat(
                    identity["valuation_timestamp"].replace("Z", "+00:00")
                )
                if (
                    captured_at <= valuation_at
                    or actual["status"] != "captured"
                    or "SOURCE_NOT_AVAILABLE_AT_VALUATION" not in actual["issue_codes"]
                ):
                    errors.append("formal_probe_post_cutoff_capture_refusal")
                    break
        template = attempt["payload"]["request"]["template"]
        if template.get("model_id") != identity["model_id"]:
            errors.append("formal_probe_model_binding")
        for capture in attempt["payload"].get("captures", []):
            if (
                capture["request"].get("valuation_timestamp")
                != identity["valuation_timestamp"]
            ):
                errors.append("formal_probe_capture_cutoff_binding")
                break
        for ingestion in template["ingestions"]:
            issuer = ingestion["identity"]
            if (
                issuer.get("issuer_id") != identity["issuer_cik"]
                or issuer.get("security_id") != identity["security_id"]
                or ingestion.get("model_version") != identity["model_version"]
                or ingestion.get("valuation_timestamp")
                != identity["valuation_timestamp"]
            ):
                errors.append("formal_probe_ingestion_binding")
                break
        market_plan = template["issuer_market_policy"]
        market_policy = market_plan["market_policy"]
        if (
            market_plan["classification_request"].get("valuation_at")
            != identity["valuation_timestamp"]
            or market_policy["terminal_growth_plan"].get("valuation_at")
            != identity["valuation_timestamp"]
        ):
            errors.append("formal_probe_market_cutoff_binding")
        if acquisition["payload"].get("plan_digest") != identity["source_plan_digest"]:
            errors.append("formal_probe_acquisition_plan_binding")

runtime_probe_path = root / "runtime/source-reprobe-v10.json"
runtime_probe = json.loads(runtime_probe_path.read_bytes())
v10_official_identity = json.loads(
    (root / "predecessors/v10/official/code-identity.json").read_bytes()
)
probe = runtime_probe.get("probe", {})
probe_diagnostics = probe.get("diagnostics", {})
if (
    runtime_probe.get("protocol") != "issue500-v10-formal-source-reprobe-runtime-v1"
    or runtime_probe.get("issue") != 500
    or runtime_probe.get("branch") != "codex/issue-500-qualified-bridge"
    or runtime_probe.get("commit") != v10_official_identity.get("repository_revision")
    or runtime_probe.get("image_id")
    != runtime_probe.get("container", {}).get("image_id")
):
    errors.append("v10_runtime_probe_identity")

probe_command = probe.get("command", "")
try:
    command_tokens = shlex.split(probe_command)
except ValueError:
    command_tokens = []
    errors.append("v10_probe_command_parse")
runner_module = "fundamental_service.issuer_preparation_runner"
expected_command_prefix = [
    "docker",
    "exec",
    runtime_probe.get("container", {}).get("name"),
    "python",
    "-m",
    runner_module,
]
if command_tokens[: len(expected_command_prefix)] != expected_command_prefix:
    errors.append("v10_probe_runner_command")
runner_arguments = command_tokens[len(expected_command_prefix) :]
value_options = {
    "--cik",
    "--valuation-timestamp",
    "--source-revision",
    "--source-plan-configuration",
    "--configuration-digest",
    "--original-count",
    "--timeout-seconds",
    "--ticker",
    "--validation-profile-id",
    "--actor",
    "--organization",
    "--machine-private-key",
}
flag_options = {"--current", "--prepare-only"}
expected_options = value_options | flag_options
parsed_runner_options: dict[str, str | bool] = {}
option_index = 0
while option_index < len(runner_arguments):
    option = runner_arguments[option_index]
    if option not in expected_options or option in parsed_runner_options:
        errors.append("v10_probe_runner_options")
        break
    if option in flag_options:
        parsed_runner_options[option] = True
        option_index += 1
        continue
    if option_index + 1 >= len(runner_arguments) or runner_arguments[
        option_index + 1
    ].startswith("--"):
        errors.append("v10_probe_runner_options")
        break
    parsed_runner_options[option] = runner_arguments[option_index + 1]
    option_index += 2
if set(parsed_runner_options) != expected_options:
    errors.append("v10_probe_runner_options")


probe_request = probe.get("request", {})
probe_source_revision = probe.get("source_revision")
expected_probe_options = {
    "--cik": probe_request.get("cik"),
    "--valuation-timestamp": probe_request.get("valuation_timestamp"),
    "--source-revision": runtime_probe.get("commit"),
    "--source-plan-configuration": "/tmp/issue500-automatic-source-plan-v2.json",
    "--configuration-digest": "277f7def767133c3da19820163bed3e90e356694b183355990b562728a36d401",
    "--original-count": str(probe_request.get("original_count")),
    "--timeout-seconds": "900",
    "--ticker": probe_request.get("security"),
    "--validation-profile-id": probe_request.get("validation_profile"),
    "--actor": probe_request.get("actor"),
    "--organization": probe_request.get("organization"),
    "--machine-private-key": "/tmp/issue500-automatic-mapping-machine-key.pem",
}
if (
    probe_source_revision != runtime_probe.get("commit")
    or probe.get("source_plan_configuration_sha256")
    != probe.get("source_plan_configuration_digest")
    or any(
        not isinstance(expected, str) or parsed_runner_options.get(flag) != expected
        for flag, expected in expected_probe_options.items()
    )
    or parsed_runner_options.get("--current") is not True
    or parsed_runner_options.get("--prepare-only") is not True
    or probe_request.get("current") is not True
    or probe_request.get("prepare_only") is not True
    or probe_request.get("original_count") != 2
    or probe_request.get("cik") != "0000019871"
    or probe_request.get("issuer_name") != "Chicago Rivet & Machine Co."
    or probe_request.get("model_id") != "fcff_dcf"
    or probe_request.get("security") != "CVR"
    or probe_request.get("model_version") != "fcff_dcf-v2"
    or probe_request.get("actor") != "issue500-v10-source-probe"
    or probe_request.get("organization") != "issue500-cvr"
    or probe_request.get("validation_profile") != "sec-efm-us-dqc-v31.0.3"
    or probe_request.get("valuation_timestamp") != "2026-12-16T17:37:00Z"
):
    errors.append("v10_probe_source_revision_and_request_binding")


def verify_probe_bytes(
    relative_path: str, expected_bytes: int, expected_sha256: str, label: str
) -> bytes | None:
    path = root / relative_path
    if not path.is_file():
        errors.append(f"{label}_missing")
        return None
    raw = path.read_bytes()
    if len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_sha256:
        errors.append(f"{label}_hash_or_size")
    return raw


for setup_attempt in probe_diagnostics.get("setup_attempts", []):
    stdout = verify_probe_bytes(
        setup_attempt["stdout_path"],
        setup_attempt["stdout_bytes"],
        setup_attempt["stdout_sha256"],
        f"{setup_attempt['attempt_id']}_stdout",
    )
    stderr = verify_probe_bytes(
        setup_attempt["stderr_path"],
        setup_attempt["stderr_bytes"],
        setup_attempt["stderr_sha256"],
        f"{setup_attempt['attempt_id']}_stderr",
    )
    if (
        stdout != b""
        or stderr is None
        or setup_attempt["error_code"].encode() not in stderr
        or setup_attempt.get("reported_child_exit_code") != 2
    ):
        errors.append(f"{setup_attempt['attempt_id']}_setup_failure_binding")

wrong_profile = probe_diagnostics.get("wrong_profile_attempt", {})
wrong_profile_raw = verify_probe_bytes(
    wrong_profile.get(
        "runner_stdout", "market-source-probe/issuer-preparation-v15.json"
    ),
    wrong_profile.get("stdout_bytes", 1990),
    wrong_profile.get("stdout_sha256", ""),
    "v10_wrong_profile_stdout",
)
wrong_profile_details_raw = verify_probe_bytes(
    wrong_profile.get(
        "details_path", "market-source-probe/original-preparation-v15-details.json"
    ),
    wrong_profile.get("details_bytes", 761),
    wrong_profile.get("details_sha256", ""),
    "v10_wrong_profile_details",
)
wrong_profile_validation_raw = verify_probe_bytes(
    wrong_profile.get(
        "validation_diagnostics_path",
        "market-source-probe/original-preparation-v15-validation-diagnostics.json",
    ),
    wrong_profile.get("validation_diagnostics_bytes", 379),
    wrong_profile.get("validation_diagnostics_sha256", ""),
    "v10_wrong_profile_validation",
)
if wrong_profile_raw is not None:
    wrong_profile_result = json.loads(wrong_profile_raw)
    if (
        wrong_profile_result.get("status") != "blocked"
        or "DQC_TAXONOMY_RULESET_UNAVAILABLE"
        not in wrong_profile_result.get("source_plan_issue_codes", [])
        or wrong_profile.get("validation_profile")
        != "sec-efm-us-dqc-v18-xule30055-build-v1"
    ):
        errors.append("v10_wrong_profile_outcome")
if wrong_profile_details_raw is not None:
    wrong_profile_details = json.loads(wrong_profile_details_raw)
    if [item.get("report_period_end") for item in wrong_profile_details["filings"]] != [
        "2025-12-31",
        "2024-12-31",
    ]:
        errors.append("v10_wrong_profile_periods")
if wrong_profile_validation_raw is not None:
    wrong_profile_validation = json.loads(wrong_profile_validation_raw)
    if wrong_profile_validation.get("preparation_issue_codes") != [
        "DQC_TAXONOMY_RULESET_UNAVAILABLE"
    ]:
        errors.append("v10_wrong_profile_validation_result")

correct_profile = probe_diagnostics.get("correct_profile_attempt", {})
correct_stdout = verify_probe_bytes(
    correct_profile.get(
        "runner_stdout", "market-source-probe/issuer-preparation-v16.json"
    ),
    correct_profile.get("stdout_bytes", 2024),
    correct_profile.get("stdout_sha256", ""),
    "v10_correct_profile_stdout",
)
correct_validation_raw = verify_probe_bytes(
    correct_profile.get(
        "validation_diagnostics_path",
        "market-source-probe/original-preparation-v16-validation-diagnostics.json",
    ),
    correct_profile.get("validation_diagnostics_bytes", 365),
    correct_profile.get("validation_diagnostics_sha256", ""),
    "v10_correct_profile_validation",
)
if correct_stdout is not None:
    correct_result = json.loads(correct_stdout)
    if (
        correct_profile.get("exit_code") != 0
        or correct_profile.get("validation_profile") != "sec-efm-us-dqc-v31.0.3"
        or correct_profile.get("history_rule", {}).get("satisfied") is not False
        or correct_profile.get("history_rule", {}).get("requested_original_count") != 2
        or correct_result.get("status") != "blocked"
        or correct_result.get("preparation") is not None
        or correct_result.get("source_plan_issue_codes")
        != ["ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING", "REQUEST_DEADLINE_EXCEEDED"]
    ):
        errors.append("v10_correct_profile_outcome")
if correct_validation_raw is not None:
    correct_validation = json.loads(correct_validation_raw)
    validations = correct_validation.get("validations", [])
    if (
        correct_validation.get("preparation_issue_codes")
        != ["REQUEST_DEADLINE_EXCEEDED"]
        or len(validations) != 2
        or [item.get("accession") for item in validations]
        != ["0000019871-26-000004", "0000950170-25-046656"]
        or [item.get("period") for item in validations]
        != [
            "2025-12-31",
            "2024-12-31",
        ]
        or any(
            item.get("issue_codes") != ["REQUEST_DEADLINE_EXCEEDED"]
            for item in validations
        )
        or any(item.get("captured_sources") != [] for item in validations)
    ):
        errors.append("v10_correct_profile_validation_result")
if (
    correct_profile.get("result", {}).get("market_source_acquisition_reached")
    is not False
    or correct_profile.get("result", {}).get("release_published") is not False
    or correct_profile.get("result", {}).get("calculation_called") is not False
    or correct_profile.get("result", {}).get("per_share_result") is not False
    or identity.get("valuation_timestamp") == correct_profile.get("valuation_timestamp")
):
    errors.append("v10_probe_stage_separation")

sys.path.insert(0, str(root / "tools/replay-scripts"))
setup_spec = importlib.util.spec_from_file_location(
    "issue500_v10_qualification_setup",
    root / "tools/replay-scripts/qualification_setup.py",
)
if setup_spec is None or setup_spec.loader is None:
    errors.append("portable_replay_setup_loader")
    setup = None
else:
    setup = importlib.util.module_from_spec(setup_spec)
    setup_spec.loader.exec_module(setup)
try:
    if setup is None:
        raise RuntimeError("replay setup loader unavailable")
    replay_input_manifest = setup.verify_external_content_inputs()
    if (
        replay_input_manifest["recordmap_sha256"]
        != "709b3995909097519ad884d097f5e243976d15ad4562bc81b8cc2c9933b03e42"
    ):
        errors.append("portable_replay_recordmap_identity")
except Exception as error:
    errors.append(f"portable_replay_inputs:{error}")
if errors:
    raise SystemExit("FAIL " + ", ".join(errors))
print(
    "PASS v13 manifest=%d files mapping=%d approved=%d abstain=%d publications=%d classifications=%d probe=bound cutoff=%s positive=false source_status=blocked"
    % (
        len(manifest["files"]),
        candidate_mapping["count"],
        candidate_mapping["statuses"]["approved"],
        candidate_mapping["statuses"]["abstain"],
        len(official_history["cases"]),
        sum(len(case["v1_classifications"]) for case in official_history["cases"]),
        identity["valuation_timestamp"],
    )
)
