from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fundamental_service.serialization import canonical_bytes, sha256_digest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
PRIVATE_LOCATOR_SHA256 = (
    "7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc"
)


def read_json(path: Path) -> object:
    return json.loads(path.read_bytes())


freeze = read_json(ROOT / "source-freeze.json")
executing = read_json(ROOT / "executing-sources-frozen.json")
changed = read_json(ROOT / "changed-executing-sources.json")
predecessor_path = (
    PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v43.json"
)
predecessor_raw = predecessor_path.read_bytes()
predecessor = json.loads(predecessor_raw)
assert (
    hashlib.sha256(predecessor_raw).hexdigest() == freeze["predecessor_resource_sha256"]
)
assert predecessor["qualification_id"] == "issue500-original31b-execution-v43"
assert set(predecessor["executing_sources"]) <= set(executing)
assert sha256_digest(executing) == freeze["executing_closure_digest"]

mapping_raw = (ROOT / "candidate/qualification-output.json").read_bytes()
mapping = json.loads(mapping_raw)
historical_raw = (ROOT / "candidate/historical-output.json").read_bytes()
historical = json.loads(historical_raw)
predecessor_mapping = json.loads(
    (ROOT / "predecessors/v43/candidate-qualification-output.json").read_bytes()
)
predecessor_historical = json.loads(
    (ROOT / "predecessors/v43/candidate-historical-output.json").read_bytes()
)
assert mapping == predecessor_mapping
assert historical == predecessor_historical
assert mapping["count"] == 500
assert mapping["statuses"] == {"approved": 490, "abstain": 10}
assert historical["status"] == "PASS"
assert len(historical["cases"]) == 4
assert sum(len(case["v1_classifications"]) for case in historical["cases"]) == 20

source_owner_path = ROOT / "source-owner-result.json"
source_owner_raw = source_owner_path.read_bytes()
source_owner = json.loads(source_owner_raw)
assert source_owner["source_revision"] == freeze["candidate_revision"]
assert source_owner["decision_status"] == "approved"
assert (
    source_owner["authority"]
    == "source-bound mapping and statement-row overlap evidence only"
)
assert source_owner["working_capital_overlap_evidence"]["protocol"] == (
    "fundamental.quarterly-lease-wc-overlap-evidence.v1"
)

role_inventory = read_json(ROOT / "predecessor-role-inventory.json")
assert role_inventory["decision_count"] == 500
assert role_inventory["lease_role_counts"] == {}

replay_scripts = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted((ROOT / "tools/replay-scripts").glob("*.py"))
}
code_identity_raw = (ROOT / "code-identity.json").read_bytes()
input_value = {
    "protocol": "issue500-retained-annual-successor-input-v44",
    "candidate_revision": freeze["candidate_revision"],
    "branch_base_revision": freeze["branch_base_revision"],
    "predecessor_qualification_id": predecessor["qualification_id"],
    "predecessor_resource_sha256": hashlib.sha256(predecessor_raw).hexdigest(),
    "executing_closure_digest": sha256_digest(executing),
    "changed_executing_sources": changed,
    "outside_closure_changes": freeze["outside_closure_changes"],
    "source_freeze_sha256": hashlib.sha256(
        (ROOT / "source-freeze.json").read_bytes()
    ).hexdigest(),
    "source_owner_result_sha256": hashlib.sha256(source_owner_raw).hexdigest(),
    "predecessor_role_inventory_sha256": hashlib.sha256(
        (ROOT / "predecessor-role-inventory.json").read_bytes()
    ).hexdigest(),
    "replay_tool_source_hashes": replay_scripts,
    "candidate_code_identity_sha256": hashlib.sha256(code_identity_raw).hexdigest(),
    "mapping_output_sha256": hashlib.sha256(mapping_raw).hexdigest(),
    "historical_output_sha256": hashlib.sha256(historical_raw).hexdigest(),
    "replay_input_manifest_sha256": hashlib.sha256(
        (ROOT / "replay-input-manifest.json").read_bytes()
    ).hexdigest(),
    "private_replay_locator_sha256": PRIVATE_LOCATOR_SHA256,
    "uv_lock_sha256": hashlib.sha256(
        (REPOSITORY / "fundamental-service/uv.lock").read_bytes()
    ).hexdigest(),
    "revalidation_disposition": "full-candidate-and-installed-loader-replay",
}
output_value = {
    "protocol": "issue500-retained-annual-successor-output-v44",
    "mapping_status": "PASS_SAVED_CANONICAL_500",
    "mapping_decisions": 500,
    "mapping_statuses": mapping["statuses"],
    "mapping_output_sha256": hashlib.sha256(mapping_raw).hexdigest(),
    "historical_status": "PASS",
    "historical_publications": 4,
    "historical_classifications": 20,
    "historical_output_sha256": hashlib.sha256(historical_raw).hexdigest(),
    "source_owner_status": source_owner["decision_status"],
    "source_owner_result_sha256": hashlib.sha256(source_owner_raw).hexdigest(),
    "source_probe_is_positive_valuation": False,
    "authority_limit": "no new release, publication, calculation or valuation authority",
}
resource = {
    "protocol": "retained-annual-execution-qualification.v1",
    "qualification_id": "issue500-original31b-execution-v44",
    "original_certificate_sha256": predecessor["original_certificate_sha256"],
    "executing_sources": executing,
    "executing_closure_digest": sha256_digest(executing),
    "qualification_input_digest": sha256_digest(input_value),
    "qualification_output_digest": sha256_digest(output_value),
}

(ROOT / "candidate-resource.json").write_bytes(canonical_bytes(resource) + b"\n")
(ROOT / "qualification-input.json").write_bytes(canonical_bytes(input_value) + b"\n")
(ROOT / "qualification-output.json").write_bytes(canonical_bytes(output_value) + b"\n")
print(
    json.dumps(
        {
            "qualification_id": resource["qualification_id"],
            "mapping_decisions": 500,
            "mapping_statuses": mapping["statuses"],
            "historical_publications": 4,
            "historical_classifications": 20,
            "candidate_resource_sha256": hashlib.sha256(
                (ROOT / "candidate-resource.json").read_bytes()
            ).hexdigest(),
        },
        sort_keys=True,
    )
)
