from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from fundamental_service.serialization import sha256_digest


ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE_ROOT = REPOSITORY / "fundamental-service/src/fundamental_service"
OFFICIAL_ROOT = ROOT / "official"
RESOURCE_PATH = (
    PACKAGE_ROOT / "resources/retained-annual-mapping-31b-execution-500-v49.json"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_bytes())


def git_loader_digest(revision: str) -> str:
    loader_path = (PACKAGE_ROOT / "retained_annual_mapping.py").relative_to(REPOSITORY)
    raw = subprocess.check_output(
        ["git", "show", f"{revision}:{loader_path.as_posix()}"], cwd=REPOSITORY
    )
    return hashlib.sha256(raw).hexdigest()


resource = read_json(ROOT / "candidate-resource.json")
installed_resource = read_json(RESOURCE_PATH)
freeze = read_json(ROOT / "source-freeze.json")
qualification_input = read_json(ROOT / "qualification-input.json")
qualification_output = read_json(ROOT / "qualification-output.json")
predecessor_path = (
    PACKAGE_ROOT / "resources/retained-annual-mapping-31b-execution-500-v48.json"
)
predecessor = read_json(predecessor_path)
frozen_sources = read_json(ROOT / "executing-sources-frozen.json")
current_sources = {name: digest(PACKAGE_ROOT / name) for name in sorted(frozen_sources)}
closure_digest = sha256_digest(current_sources)

candidate_mapping_path = ROOT / "candidate/qualification-output.json"
official_mapping_path = OFFICIAL_ROOT / "qualification-output.json"
candidate_historical_path = ROOT / "candidate/historical-output.json"
official_historical_path = OFFICIAL_ROOT / "historical-output.json"
candidate_finance_lease_path = ROOT / "candidate/finance-lease-absence-output.json"
official_finance_lease_path = OFFICIAL_ROOT / "finance-lease-absence-output.json"
candidate_mapping = read_json(candidate_mapping_path)
official_mapping = read_json(official_mapping_path)
candidate_historical = read_json(candidate_historical_path)
official_historical = read_json(official_historical_path)
candidate_finance_lease = read_json(candidate_finance_lease_path)
official_finance_lease = read_json(official_finance_lease_path)
candidate_identity = read_json(ROOT / "candidate/code-identity.json")
official_identity = read_json(OFFICIAL_ROOT / "code-identity.json")

assert resource == installed_resource
assert resource["qualification_id"] == "issue500-original31b-execution-v49"
assert sha256_digest(qualification_input) == resource["qualification_input_digest"]
assert sha256_digest(qualification_output) == resource["qualification_output_digest"]
assert qualification_input["protocol"] == "issue500-retained-annual-successor-input-v49"
assert (
    qualification_output["protocol"] == "issue500-retained-annual-successor-output-v49"
)
assert qualification_input["candidate_revision"] == freeze["candidate_revision"]
assert qualification_input["predecessor_qualification_id"] == (
    "issue500-original31b-execution-v48"
)
assert predecessor["qualification_id"] == "issue500-original31b-execution-v48"
assert digest(predecessor_path) == freeze["predecessor_resource_sha256"]
assert digest(predecessor_path) == digest(
    ROOT / "predecessors/v48/retained-annual-mapping-31b-execution-500-v48.json"
)
assert set(predecessor["executing_sources"]) <= set(resource["executing_sources"])
assert current_sources == frozen_sources
assert closure_digest == resource["executing_closure_digest"]
assert candidate_mapping == official_mapping
assert qualification_output["mapping_output_sha256"] == digest(candidate_mapping_path)
assert qualification_output["historical_output_sha256"] == digest(
    candidate_historical_path
)
assert {
    key: value
    for key, value in candidate_historical.items()
    if key != "retained_reprojection"
} == {
    key: value
    for key, value in official_historical.items()
    if key != "retained_reprojection"
}
assert candidate_historical["retained_reprojection"] == (
    "candidate_execution_source_snapshot"
)
assert official_historical["retained_reprojection"] == "deployment_loader"
assert candidate_mapping["count"] == 500
assert candidate_mapping["statuses"] == {"approved": 490, "abstain": 10}
assert official_historical["status"] == "PASS"
assert len(official_historical["cases"]) == 4
assert (
    sum(len(case["v1_classifications"]) for case in official_historical["cases"]) == 20
)
assert official_identity["retained_annual_mapping_loader_sha256"] == digest(
    PACKAGE_ROOT / "retained_annual_mapping.py"
)
assert official_identity["retained_annual_mapping_loader_sha256"] == git_loader_digest(
    official_identity["repository_revision"]
), "installed loader does not match the recorded revision"
assert candidate_identity["repository_revision"] == freeze["candidate_revision"]
assert candidate_identity["retained_annual_mapping_loader_sha256"] == git_loader_digest(
    freeze["candidate_revision"]
), "candidate loader does not match the frozen revision"
assert (
    official_identity["modules"]["automatic_mapping"]["sha256"]
    == current_sources["automatic_mapping.py"]
)
expected_finance_roles = {
    ("0000950170-25-046656", "2023-12-31", "current_finance_lease_liabilities"),
    ("0000950170-25-046656", "2023-12-31", "long_term_finance_lease_liabilities"),
    ("0000950170-25-046656", "2024-12-31", "current_finance_lease_liabilities"),
    ("0000950170-25-046656", "2024-12-31", "long_term_finance_lease_liabilities"),
    ("0000019871-26-000004", "2025-12-31", "current_finance_lease_liabilities"),
    ("0000019871-26-000004", "2025-12-31", "long_term_finance_lease_liabilities"),
}
candidate_finance_records = candidate_finance_lease["records"]
official_finance_records = official_finance_lease["records"]
assert candidate_finance_lease["status"] == "PASS_ALL_REQUIRED_ABSENCE_MAPPINGS"
assert official_finance_lease["status"] == "PASS_ALL_REQUIRED_ABSENCE_MAPPINGS"
assert candidate_finance_lease["first_abstention"] is None
assert official_finance_lease["first_abstention"] is None
assert candidate_finance_lease["execution_qualification"] == (
    "candidate_execution_source_snapshot"
)
assert official_finance_lease["execution_qualification"] == "deployment_loader"
assert candidate_finance_records == official_finance_records
assert {
    (row["accession"], row["period_end"], row["role"])
    for row in candidate_finance_records
} == expected_finance_roles
assert len(candidate_finance_records) == len(expected_finance_roles)
assert all(
    row["status"] == "approved"
    and row["reason_codes"] == []
    and row["value"] == "0"
    and row["unit"] == "iso4217:USD"
    and row["cik"] == "0000019871"
    and len(row["mapping_input_refs"]) == 15
    and row["mapping_id"] is not None
    and row["mapping_digest"] is not None
    and row["candidate_fact_digest"] is not None
    for row in candidate_finance_records
)
assert (
    candidate_finance_lease["validation_export_sha256"]
    == (qualification_input["finance_lease_validation_export_sha256"])
)
finance_lease_replay_tool_sha256 = digest(
    ROOT / "tools/audit-cvr-finance-lease-absence.py"
)
assert qualification_input["finance_lease_replay_tool_sha256"] == (
    finance_lease_replay_tool_sha256
)
assert qualification_output["finance_lease_replay_tool_sha256"] == (
    finance_lease_replay_tool_sha256
)
assert qualification_input["candidate_finance_lease_output_sha256"] == digest(
    candidate_finance_lease_path
)
assert qualification_input["official_finance_lease_output_sha256"] == digest(
    official_finance_lease_path
)
assert qualification_output["candidate_finance_lease_output_sha256"] == digest(
    candidate_finance_lease_path
)
assert qualification_output["official_finance_lease_output_sha256"] == digest(
    official_finance_lease_path
)
finance_records_digest = sha256_digest(candidate_finance_records)
assert qualification_input["finance_lease_records_digest"] == finance_records_digest
assert qualification_output["finance_lease_records_digest"] == finance_records_digest
assert qualification_output["finance_lease_status"] == candidate_finance_lease["status"]
assert qualification_output["finance_lease_role_decisions"] == 6

summary = {
    "protocol": "issue500-retained-annual-verification-v49",
    "qualification_id": resource["qualification_id"],
    "resource_sha256": digest(RESOURCE_PATH),
    "predecessor_id": predecessor["qualification_id"],
    "predecessor_sha256": digest(predecessor_path),
    "executing_source_count": len(current_sources),
    "executing_closure_digest": closure_digest,
    "mapping_decisions": candidate_mapping["count"],
    "mapping_statuses": candidate_mapping["statuses"],
    "candidate_mapping_sha256": digest(candidate_mapping_path),
    "official_mapping_sha256": digest(official_mapping_path),
    "candidate_historical_sha256": digest(candidate_historical_path),
    "official_historical_sha256": digest(official_historical_path),
    "historical_publications": len(official_historical["cases"]),
    "historical_classifications": sum(
        len(case["v1_classifications"]) for case in official_historical["cases"]
    ),
    "official_loader_sha256": official_identity[
        "retained_annual_mapping_loader_sha256"
    ],
    "candidate_code_identity_sha256": digest(ROOT / "candidate/code-identity.json"),
    "official_code_identity_sha256": digest(OFFICIAL_ROOT / "code-identity.json"),
    "finance_lease_role_decisions": len(candidate_finance_records),
    "finance_lease_replay_tool_sha256": finance_lease_replay_tool_sha256,
    "finance_lease_records_digest": finance_records_digest,
    "candidate_finance_lease_sha256": digest(candidate_finance_lease_path),
    "official_finance_lease_sha256": digest(official_finance_lease_path),
    "source_probe_is_positive_valuation": False,
    "status": "PASS_CANDIDATE_AND_INSTALLED_LOADER",
}
summary_path = ROOT / "verification-summary.json"
summary_path.write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
print(json.dumps(summary, sort_keys=True))
