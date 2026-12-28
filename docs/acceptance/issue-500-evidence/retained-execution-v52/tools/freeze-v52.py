from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from fundamental_service.serialization import sha256_digest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
PREDECESSOR = PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v51.json"
PREDECESSOR_COPY = ROOT / "predecessors/v51/candidate-resource.json"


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
    raise RuntimeError("installed V52 predecessor differs from retained V51")
if predecessor["qualification_id"] != "issue500-original31b-execution-v51":
    raise RuntimeError("V52 predecessor is not the qualified V51 resource")

predecessor_freeze = json.loads(
    (ROOT / "predecessors/v51/source-freeze.json").read_bytes()
)
predecessor_revision = predecessor_freeze["candidate_revision"]
changed_paths = subprocess.check_output(
    [
        "git",
        "diff",
        "--name-only",
        f"{predecessor_revision}...HEAD",
        "--",
        "fundamental-service/src/fundamental_service",
    ],
    cwd=REPOSITORY,
    text=True,
).splitlines()
newly_executing_sources = {
    Path(path).name
    for path in changed_paths
    if path.endswith(".py")
    and Path(path).name not in predecessor["executing_sources"]
    and Path(path).name != "retained_annual_mapping.py"
}
source_names = sorted({*predecessor["executing_sources"], *newly_executing_sources})
executing_sources = {name: digest(PACKAGE / name) for name in source_names}
changed_sources = {
    name: {
        "before": predecessor["executing_sources"].get(name),
        "after": current_hash,
        "before_exists": name in predecessor["executing_sources"],
    }
    for name, current_hash in executing_sources.items()
    if predecessor["executing_sources"].get(name) != current_hash
}
if not changed_sources:
    raise RuntimeError("V52 must identify its changed execution closure")
if newly_executing_sources != {
    "q3_asset_perimeter_mapping.py",
    "q3_lease_mapping.py",
    "q3_noncontrolling_interest_mapping.py",
}:
    raise RuntimeError(
        "V52 changed source additions differ from the reviewed quarterly owner set"
    )

candidate_revision = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPOSITORY, text=True
).strip()
branch_base_revision = subprocess.check_output(
    ["git", "merge-base", "origin/main", "HEAD"], cwd=REPOSITORY, text=True
).strip()
candidate_loader_sha256 = digest(PACKAGE / "retained_annual_mapping.py")
predecessor_official_identity = json.loads(
    (ROOT / "predecessors/v51/official/code-identity.json").read_bytes()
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

freeze = {
    "protocol": "issue500-retained-annual-successor-freeze-v52",
    "candidate_revision": candidate_revision,
    "branch_base_revision": branch_base_revision,
    "predecessor_qualification_id": predecessor["qualification_id"],
    "predecessor_resource_sha256": predecessor_sha256,
    "executing_source_count": len(executing_sources),
    "executing_closure_digest": sha256_digest(executing_sources),
    "changed_executing_sources": changed_sources,
    "outside_closure_changes": outside_closure_changes,
    "revalidation_disposition": "full-candidate-and-installed-loader-replay",
}
write_once(ROOT / "executing-sources-frozen.json", executing_sources)
write_once(ROOT / "changed-executing-sources.json", changed_sources)
write_once(ROOT / "source-freeze.json", freeze)
print(json.dumps(freeze, sort_keys=True))
