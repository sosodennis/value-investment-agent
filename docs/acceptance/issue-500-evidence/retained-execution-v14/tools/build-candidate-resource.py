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
old_path = package / "resources/retained-annual-mapping-31b-execution-500-v13.json"
old_raw = old_path.read_bytes()
old = json.loads(old_raw)
assert old["qualification_id"] == "issue500-original31b-execution-v13"
mapping_raw = (root / "candidate/qualification-output.json").read_bytes()
mapping = json.loads(mapping_raw)
historical = json.loads((root / "candidate/historical-output.json").read_bytes())
assert mapping["count"] == 500 and mapping["statuses"] == {
    "approved": 490,
    "abstain": 10,
}
assert historical["status"] == "PASS" and len(historical["cases"]) == 4
assert sum(len(case["v1_classifications"]) for case in historical["cases"]) == 20
scripts = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted((root / "tools/replay-scripts").glob("*.py"))
}
input_value = {
    "protocol": "issue500-retained-annual-successor-input-v14",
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
    "protocol": "issue500-retained-annual-successor-output-v14",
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
resource = {
    "protocol": "retained-annual-execution-qualification.v1",
    "qualification_id": "issue500-original31b-execution-v14",
    "original_certificate_sha256": old["original_certificate_sha256"],
    "executing_sources": executing,
    "executing_closure_digest": sha256_digest(executing),
    "qualification_input_digest": sha256_digest(input_value),
    "qualification_output_digest": sha256_digest(output_value),
}
(root / "candidate-resource.json").write_bytes(canonical_bytes(resource) + b"\n")
(root / "qualification-input.json").write_bytes(canonical_bytes(input_value) + b"\n")
(root / "qualification-output.json").write_bytes(canonical_bytes(output_value) + b"\n")
print(
    json.dumps(
        {
            "qualification_id": resource["qualification_id"],
            "mapping_decisions": 500,
            "publications": 4,
            "classifications": 20,
            "candidate_resource_sha256": hashlib.sha256(
                (root / "candidate-resource.json").read_bytes()
            ).hexdigest(),
        },
        sort_keys=True,
    )
)
