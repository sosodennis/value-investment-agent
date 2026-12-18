from __future__ import annotations
import hashlib
import json
from pathlib import Path
from fundamental_service.serialization import canonical_bytes, sha256_digest

root = Path(__file__).resolve().parent.parent
repo = Path.cwd()
package = repo / "fundamental-service/src/fundamental_service"
freeze = json.loads((root / "source-freeze.json").read_bytes())
executing = json.loads((root / "executing-sources-frozen.json").read_bytes())
changed = json.loads((root / "changed-executing-sources.json").read_bytes())
old_path = package / "resources/retained-annual-mapping-31b-execution-500-v12.json"
old_raw = old_path.read_bytes()
old = json.loads(old_raw)
assert hashlib.sha256(old_raw).hexdigest() == freeze["predecessor_resource_sha256"]
assert old["qualification_id"] == "issue500-original31b-execution-v12"
assert set(old["executing_sources"]) <= set(executing)
assert all(
    executing[name] == digest
    for name, digest in old["executing_sources"].items()
    if name not in changed
)
assert set(changed) == {
    "contracts.py",
    "equity_coverage.py",
    "sec_capture.py",
    "sec_legacy_document.py",
    "sec_source.py",
    "snapshots.py",
    "source_acquisition.py",
}
for name, item in changed.items():
    if item["previous_sha256"] is None:
        assert name not in old["executing_sources"]
    else:
        assert item["previous_sha256"] == old["executing_sources"][name]
    assert item["current_sha256"] == executing[name]
assert (
    len(executing) == 73
    and sha256_digest(executing) == freeze["executing_closure_digest"]
)
assert {
    name: hashlib.sha256((package / name).read_bytes()).hexdigest()
    for name in executing
} == executing
mapping_raw = (root / "candidate/qualification-output.json").read_bytes()
mapping = json.loads(mapping_raw)
mapping_log = (root / "logs/candidate-mapping.log").read_text().splitlines()
mapping_summary = json.loads(mapping_log[-1])
historical = json.loads((root / "candidate/historical-output.json").read_bytes())
official_mapping = json.loads(
    (root / "official/qualification-output.json").read_bytes()
)
official_historical = json.loads(
    (root / "official/historical-output.json").read_bytes()
)
assert mapping["count"] == 500 and mapping["statuses"] == {
    "approved": 490,
    "abstain": 10,
}
assert mapping_summary["decisions"] == 500 and mapping_summary["counts"] == {
    "approved": 490,
    "abstain": 10,
}
assert mapping_summary["status"] == "PASS_SAVED_CANONICAL_500"
assert historical["status"] == "PASS" and len(historical["cases"]) == 4
assert sum(len(case["v1_classifications"]) for case in historical["cases"]) == 20
assert official_mapping == mapping
assert official_historical == historical | {
    "retained_reprojection": "deployment_loader"
}
scripts = {
    p.name: hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted((root / "tools/replay-scripts").glob("*.py"))
}
old_mapping_raw = (
    root / "inputs/issue500-v5/candidate-qualification-output.json"
).read_bytes()
old_historical = json.loads(
    (root / "inputs/issue500-v5/candidate-historical-output.json").read_bytes()
)
assert (
    hashlib.sha256(mapping_raw).hexdigest()
    == hashlib.sha256(old_mapping_raw).hexdigest()
)
assert sha256_digest(historical) == sha256_digest(old_historical)
input_value = {
    "protocol": "issue500-retained-annual-successor-input-v13",
    "candidate_revision": freeze["candidate_revision"],
    "branch_base_revision": freeze["branch_base_revision"],
    "previous_qualification_sha256": hashlib.sha256(old_raw).hexdigest(),
    "executing_closure_digest": sha256_digest(executing),
    "changed_executing_sources": changed,
    "source_freeze_sha256": hashlib.sha256(
        (root / "source-freeze.json").read_bytes()
    ).hexdigest(),
    "replay_tool_source_hashes": scripts,
    "mapping_output_sha256": hashlib.sha256(mapping_raw).hexdigest(),
    "historical_output_sha256": hashlib.sha256(canonical_bytes(historical)).hexdigest(),
    "replay_input_manifest_sha256": hashlib.sha256(
        (root / "replay-input-manifest.json").read_bytes()
    ).hexdigest(),
    "formal_source_probe_identity_sha256": hashlib.sha256(
        (root / "formal-source-probe-identity.json").read_bytes()
    ).hexdigest(),
    "uv_lock_sha256": hashlib.sha256(
        (repo / "fundamental-service/uv.lock").read_bytes()
    ).hexdigest(),
}
output_value = {
    "protocol": "issue500-retained-annual-successor-output-v13",
    "mapping_status": "PASS_SAVED_CANONICAL_500",
    "mapping_decisions": 500,
    "mapping_statuses": mapping["statuses"],
    "mapping_output_sha256": hashlib.sha256(mapping_raw).hexdigest(),
    "historical_status": "PASS",
    "historical_publications": 4,
    "historical_classifications": 20,
    "historical_output_sha256": hashlib.sha256(canonical_bytes(historical)).hexdigest(),
    "formal_source_probe_identity_sha256": hashlib.sha256(
        (root / "formal-source-probe-identity.json").read_bytes()
    ).hexdigest(),
    "source_probe_is_positive_valuation": False,
    "authority_limit": "no new filing, publication, mapping approval, or valuation authority",
}
in_digest = sha256_digest(input_value)
out_digest = sha256_digest(output_value)
resource = {
    "protocol": "retained-annual-execution-qualification.v1",
    "qualification_id": "issue500-original31b-execution-v13",
    "original_certificate_sha256": old["original_certificate_sha256"],
    "executing_sources": executing,
    "executing_closure_digest": sha256_digest(executing),
    "qualification_input_digest": in_digest,
    "qualification_output_digest": out_digest,
}
raw = canonical_bytes(resource) + b"\n"
(root / "qualification-input.json").write_bytes(canonical_bytes(input_value) + b"\n")
(root / "qualification-output.json").write_bytes(canonical_bytes(output_value) + b"\n")
(root / "final-resource.json").write_bytes(raw)
summary = {
    "protocol": "issue500-retained-annual-replay-receipt-v13",
    "status": "PASS_CANDIDATE_500_AND_FOUR_AND_20_CLASSIFICATIONS",
    "issue": 500,
    "candidate_commit": freeze["candidate_revision"],
    "main_base_commit": freeze["branch_base_revision"],
    "predecessor": {
        "qualification_id": old["qualification_id"],
        "resource_sha256": hashlib.sha256(old_raw).hexdigest(),
    },
    "changed_executing_sources": changed,
    "executing_source_count": len(executing),
    "executing_closure_digest": sha256_digest(executing),
    "mapping_decisions": 500,
    "mapping_statuses": output_value["mapping_statuses"],
    "mapping_output_sha256": output_value["mapping_output_sha256"],
    "historical_publications": 4,
    "historical_classifications": 20,
    "historical_output_sha256": output_value["historical_output_sha256"],
    "candidate_command_receipts": [
        json.loads((root / "candidate-mapping-receipt.json").read_bytes()),
        json.loads((root / "candidate-historical-receipt.json").read_bytes()),
    ],
    "official_command_receipts": [
        json.loads((root / "official-mapping-receipt.json").read_bytes()),
        json.loads((root / "official-historical-receipt.json").read_bytes()),
    ],
    "preserved_predecessor_failures": [
        {
            "scope": "v5 original validation failures and owner repairs remain in retained-v5; this successor does not rewrite them."
        },
        {
            "scope": "v5 initial and corrected replay-loader outcomes remain in retained-v5."
        },
    ],
    "rejected_prior_qualification_attempts": [
        {
            "qualification_id": "issue500-original31b-execution-v7",
            "resource_sha256": "66e94b0a169d17999347a4cc67dbe0e959d194f751048de203d0e10037de4be3",
            "reason": "Its claimed v6 predecessor used the changed worktree v6 bytes, not the committed canonical v6 resource bound by the v9 qualification.",
        },
        {
            "qualification_id": "issue500-original31b-execution-v8",
            "resource_sha256": "21a676b6b91de4a88e1e764b1d50f746dc93f2718ccd5e2df8c52621fec9363a",
            "reason": "Its local predecessor is v7, so the chain inherits v7's noncanonical v6 root. The v8 manifest is internally intact but does not qualify the canonical chain.",
        },
    ],
    "successor": {
        "qualification_id": resource["qualification_id"],
        "resource": "retained-annual-mapping-31b-execution-500-v13.json",
        "resource_sha256": hashlib.sha256(raw).hexdigest(),
        "qualification_input_digest": in_digest,
        "qualification_output_digest": out_digest,
    },
    "limits": [
        "Replay grants no authority to a new filing, award inventory, publication, or valuation release.",
        "All predecessor certificates and qualifications remain unchanged.",
    ],
}
(root / "candidate/summary.json").write_bytes(canonical_bytes(summary) + b"\n")
print(json.dumps(summary, sort_keys=True))
