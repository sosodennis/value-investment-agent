from __future__ import annotations

import hashlib
import json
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

resource_path = root / "retained-annual-mapping-31b-execution-500-v9.json"
resource = json.loads(resource_path.read_bytes())
freeze = json.loads((root / "source-freeze.json").read_bytes())
executing = json.loads((root / "executing-sources-frozen.json").read_bytes())
changed = json.loads((root / "changed-executing-sources.json").read_bytes())
predecessor_path = (
    root / "predecessors/retained-annual-mapping-31b-execution-500-v6.json"
)
predecessor_raw = predecessor_path.read_bytes()
predecessor = json.loads(predecessor_raw)
if hashlib.sha256(predecessor_raw).hexdigest() != freeze["predecessor_resource_sha256"]:
    errors.append("canonical_v6_predecessor_hash")
if predecessor["qualification_id"] != "issue500-original31b-execution-v6":
    errors.append("canonical_v6_predecessor_id")
if (
    len(executing) != 69
    or hashlib.sha256(canonical(executing)).hexdigest()
    != freeze["executing_closure_digest"]
):
    errors.append("executing_closure_identity")
if set(changed) != {"equity_coverage.py", "source_acquisition.py"}:
    errors.append("changed_executing_source_set")
if resource["qualification_id"] != "issue500-original31b-execution-v9":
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
    errors.append("summary_canonical_v6_predecessor_hash")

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

formal = json.loads((root / "market-source-formal-service-refusal.json").read_bytes())
if formal["service_result"]["status"] != "blocked":
    errors.append("formal_source_outcome")
if formal["service_result"]["current_source_issue_codes"] != ["SOURCE_UNAVAILABLE"]:
    errors.append("formal_source_refusal_code")
if errors:
    raise SystemExit("FAIL " + ", ".join(errors))
print(
    "PASS v9 manifest=%d files mapping=%d approved=%d abstain=%d publications=%d classifications=%d positive=false source_status=blocked"
    % (
        len(manifest["files"]),
        candidate_mapping["count"],
        candidate_mapping["statuses"]["approved"],
        candidate_mapping["statuses"]["abstain"],
        len(official_history["cases"]),
        sum(len(case["v1_classifications"]) for case in official_history["cases"]),
    )
)
