from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fundamental_service.serialization import canonical_bytes, sha256_digest


ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
EVIDENCE = ROOT / "attempts/bootstrap"
RESOURCE_PATH = PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v49.json"


def read_json(path: Path) -> object:
    return json.loads(path.read_bytes())


freeze = read_json(ROOT / "source-freeze.json")
executing = read_json(ROOT / "executing-sources-frozen.json")
predecessor = read_json(
    ROOT / "predecessors/v48/retained-annual-mapping-31b-execution-500-v48.json"
)
candidate_input = ROOT / "candidate/qualification-input.json"
candidate_output = ROOT / "candidate/qualification-output.json"
input_value = {
    "protocol": "issue500-v49-loader-bootstrap-input-v1",
    "source_freeze_sha256": hashlib.sha256(
        (ROOT / "source-freeze.json").read_bytes()
    ).hexdigest(),
    "candidate_mapping_input_sha256": hashlib.sha256(
        candidate_input.read_bytes()
    ).hexdigest(),
    "candidate_mapping_output_sha256": hashlib.sha256(
        candidate_output.read_bytes()
    ).hexdigest(),
}
output_value = {
    "protocol": "issue500-v49-loader-bootstrap-output-v1",
    "status": "BOOTSTRAP_ONLY",
    "authorizes_valuation": False,
}
resource = {
    "protocol": "retained-annual-execution-qualification.v1",
    "qualification_id": "issue500-original31b-execution-v49",
    "original_certificate_sha256": predecessor["original_certificate_sha256"],
    "executing_sources": executing,
    "executing_closure_digest": sha256_digest(executing),
    "qualification_input_digest": sha256_digest(input_value),
    "qualification_output_digest": sha256_digest(output_value),
}
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "qualification-input.json").write_bytes(
    canonical_bytes(input_value) + b"\n"
)
(EVIDENCE / "qualification-output.json").write_bytes(
    canonical_bytes(output_value) + b"\n"
)
resource_raw = canonical_bytes(resource) + b"\n"
(EVIDENCE / RESOURCE_PATH.name).write_bytes(resource_raw)
RESOURCE_PATH.write_bytes(resource_raw)
print(
    json.dumps(
        {
            "resource_sha256": hashlib.sha256(resource_raw).hexdigest(),
            "status": output_value["status"],
        },
        sort_keys=True,
    )
)
