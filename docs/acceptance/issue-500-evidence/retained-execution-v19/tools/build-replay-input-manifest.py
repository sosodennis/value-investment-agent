from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


root = Path(__file__).resolve().parent.parent
locator_path = os.environ.get("ISSUE500_REPLAY_INPUT_LOCATOR")
if locator_path is None:
    raise SystemExit("set ISSUE500_REPLAY_INPUT_LOCATOR to a local input locator")
locator = json.loads(Path(locator_path).read_bytes())
if locator.get("protocol") != "issue500-replay-input-locator-v1":
    raise SystemExit("replay input locator protocol differs")
content_root = Path(locator["artifact_content_root"]).resolve()
baseline = json.loads((root / "inputs/issue621/qualification-input.json").read_bytes())
readset_path = root / "inputs/issue495/content-readset.json"
readset = json.loads(readset_path.read_bytes())
if readset.get("protocol") != "issue500-retained-content-readset-v1":
    raise SystemExit("retained content readset protocol differs")


def record(path: Path, relative: str) -> dict[str, object]:
    raw = path.read_bytes()
    return {
        "path": relative,
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


fixture_path = Path(locator["fixture_report"]).resolve()
recordmap_path = Path(locator["recordmap"]).resolve()
manifest_path = Path(locator["data_release_manifests"]).resolve()
batch_inputs = locator["batch_inputs"]
operator_inputs = locator["operator_inputs"]
if set(batch_inputs) != set(baseline["batch_inputs"]):
    raise SystemExit("locator batch input identities differ from #621")
if (
    hashlib.sha256(fixture_path.read_bytes()).hexdigest()
    != baseline["fixture_inventory_sha256"]
):
    raise SystemExit("retained #495 fixture inventory hash differs")
if (
    hashlib.sha256(recordmap_path.read_bytes()).hexdigest()
    != baseline["recordmap_sha256"]
):
    raise SystemExit("retained #495 record map hash differs")
if {
    key: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    for key, path in batch_inputs.items()
} != baseline["batch_inputs"]:
    raise SystemExit("retained #495 batch input hashes differ from #621")

fixture = json.loads(fixture_path.read_bytes())
expected_operators = {
    case["case"]: case["operator_sha256"] for case in fixture["cases"]
}
if set(operator_inputs) != set(expected_operators):
    raise SystemExit("locator operator input identities differ from #495")
if {
    key: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    for key, path in operator_inputs.items()
} != expected_operators:
    raise SystemExit("retained #495 operator input hashes differ")

external_files = [
    {
        **record(fixture_path, "fixture-report.json"),
        "id": "fixture_report",
        "locator_key": "fixture_report",
    },
    {
        **record(recordmap_path, "artifact_references.jsonl"),
        "id": "recordmap",
        "locator_key": "recordmap",
    },
    {
        **record(manifest_path, "data_release_manifests.jsonl"),
        "id": "data_release_manifests",
        "locator_key": "data_release_manifests",
    },
]
external_files.extend(
    {
        **record(Path(path).resolve(), f"batch-inputs/{identity}.json"),
        "id": f"batch_input:{identity}",
        "locator_key": "batch_inputs",
        "subkey": identity,
    }
    for identity, path in sorted(batch_inputs.items())
)
external_files.extend(
    {
        **record(Path(path).resolve(), f"operator-inputs/{case}.json"),
        "id": f"operator_input:{case}",
        "locator_key": "operator_inputs",
        "subkey": case,
    }
    for case, path in sorted(operator_inputs.items())
)


local_inputs = [
    record(path, path.relative_to(root).as_posix())
    for path in sorted((root / "inputs").rglob("*"))
    if path.is_file()
]
external_content = []
for item in readset["objects"]:
    path = content_root / item["path"]
    receipt = record(path, item["path"])
    if receipt["size"] != item["size"]:
        raise SystemExit(f"retained content size differs: {item['path']}")
    external_content.append(receipt)

manifest = {
    "protocol": "issue500-replay-input-manifest-v1",
    "retained_scope": "#495 four annual publications and twenty classifications",
    "recordmap_sha256": readset["recordmap_sha256"],
    "local_inputs": local_inputs,
    "external_files": external_files,
    "external_content_objects": external_content,
    "external_file_count": len(external_files),
    "external_content_object_count": len(external_content),
    "external_content_bytes": sum(item["size"] for item in external_content),
}
(root / "replay-input-manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
)
print(
    json.dumps(
        {
            "local_inputs": len(local_inputs),
            "external_files": len(external_files),
            "external_content_objects": len(external_content),
            "external_content_bytes": manifest["external_content_bytes"],
        },
        sort_keys=True,
    )
)
