from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from fundamental_service.serialization import sha256_digest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
PREDECESSOR = PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v79.json"
PREDECESSOR_ROOT = (
    REPOSITORY / "docs/acceptance/issue-500-evidence/retained-execution-v79"
)
PREDECESSOR_COPY = PREDECESSOR_ROOT / "candidate-resource.json"
EXPECTED_CHANGED_SOURCES = {
    "app.py",
    "automatic_data_release.py",
    "automatic_mapping.py",
    "equity_award_evidence.py",
    "facts.py",
    "metadata.py",
    "quarterly_mapping.py",
    "source_acquisition.py",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path: Path, value: object) -> None:
    encoded = json.dumps(value, sort_keys=True, indent=2).encode() + b"\n"
    if path.exists():
        if path.read_bytes() != encoded:
            raise RuntimeError(f"refusing to replace frozen evidence: {path}")
        return
    path.write_bytes(encoded)


predecessor_raw = PREDECESSOR.read_bytes()
predecessor = json.loads(predecessor_raw)
predecessor_sha256 = hashlib.sha256(predecessor_raw).hexdigest()
if predecessor_sha256 != digest(PREDECESSOR_COPY):
    raise RuntimeError("installed v79 predecessor differs from its retained resource")
if predecessor["qualification_id"] != "issue500-original31b-execution-v79":
    raise RuntimeError("V80 predecessor is not the qualified v79 resource")

source_names = set(predecessor["executing_sources"])
executing_sources = {name: digest(PACKAGE / name) for name in sorted(source_names)}
changed_sources = {
    name: {
        "before": predecessor["executing_sources"].get(name),
        "after": current_hash,
        "before_exists": name in predecessor["executing_sources"],
    }
    for name, current_hash in executing_sources.items()
    if predecessor["executing_sources"].get(name) != current_hash
}
if set(changed_sources) != EXPECTED_CHANGED_SOURCES:
    raise RuntimeError(
        "V80 changed execution sources differ from the clean capability cutover: "
        f"{sorted(changed_sources)}"
    )

candidate_revision = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPOSITORY, text=True
).strip()
branch_base_revision = subprocess.check_output(
    ["git", "merge-base", "origin/main", "HEAD"], cwd=REPOSITORY, text=True
).strip()
candidate_loader_sha256 = digest(PACKAGE / "retained_annual_mapping.py")
predecessor_official_identity = json.loads(
    (PREDECESSOR_ROOT / "official/code-identity.json").read_bytes()
)
outside_closure_changes = {
    "retained_annual_mapping.py": {
        "before_sha256": predecessor_official_identity[
            "retained_annual_mapping_loader_sha256"
        ],
        "after_sha256": candidate_loader_sha256,
        "before_exists": True,
    }
}
qualification_tool_source_hashes = {
    name: digest(ROOT / "tools" / name)
    for name in (
        "freeze-v80.py",
        "build-candidate-resource.py",
        "verify-v80.py",
    )
}

freeze = {
    "protocol": "issue500-retained-annual-successor-freeze-v80",
    "candidate_revision": candidate_revision,
    "branch_base_revision": branch_base_revision,
    "predecessor_qualification_id": predecessor["qualification_id"],
    "predecessor_resource_sha256": predecessor_sha256,
    "executing_source_count": len(executing_sources),
    "executing_closure_digest": sha256_digest(executing_sources),
    "changed_executing_sources": changed_sources,
    "outside_closure_changes": outside_closure_changes,
    "qualification_tool_source_hashes": qualification_tool_source_hashes,
    "revalidation_disposition": "full-candidate-and-installed-loader-replay",
}
write_once(ROOT / "executing-sources-frozen.json", executing_sources)
write_once(ROOT / "changed-executing-sources.json", changed_sources)
write_once(ROOT / "source-freeze.json", freeze)
print(json.dumps(freeze, sort_keys=True))
