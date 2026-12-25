from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from fundamental_service.serialization import sha256_digest


ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
PREDECESSOR_PATH = (
    PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v48.json"
)
PREVIOUS_SOURCES_PATH = (
    REPOSITORY
    / "docs/acceptance/issue-500-evidence/retained-execution-v48/executing-sources-frozen.json"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


previous = json.loads(PREVIOUS_SOURCES_PATH.read_bytes())
current = {name: digest(PACKAGE / name) for name in sorted(previous)}
changed = {
    name: {"previous_sha256": previous[name], "current_sha256": current[name]}
    for name in sorted(current)
    if previous[name] != current[name]
}
predecessor_sha256 = digest(PREDECESSOR_PATH)
candidate_revision = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPOSITORY, text=True
).strip()
branch_base_revision = subprocess.check_output(
    ["git", "merge-base", "origin/main", "HEAD"], cwd=REPOSITORY, text=True
).strip()

if (
    not {
        "accounting_roles.py",
        "lease_liability_mapping.py",
    }
    <= changed.keys()
):
    raise AssertionError(
        "V49 executing closure does not bind the comparative-period owner"
    )

write_json(ROOT / "executing-sources-frozen.json", current)
write_json(ROOT / "changed-executing-sources.json", changed)
write_json(
    ROOT / "source-freeze.json",
    {
        "branch_base_revision": branch_base_revision,
        "candidate_revision": candidate_revision,
        "executing_closure_digest": sha256_digest(current),
        "executing_source_count": len(current),
        "issue": 500,
        "predecessor_qualification_id": "issue500-original31b-execution-v48",
        "predecessor_resource": PREDECESSOR_PATH.name,
        "predecessor_resource_sha256": predecessor_sha256,
        "protocol": "issue500-retained-annual-source-freeze-v49",
        "scope": (
            "Successor qualification for the exact CVR FY2023 comparative finance-lease "
            "absence mapping, preserving FY2024/FY2025 roles and prior annual mapping "
            "outputs. Grants no new filing, release, publication, or valuation authority."
        ),
        "working_tree_state": (
            "Candidate implementation revision is committed before V49 replay and loader installation."
        ),
    },
)
print(
    json.dumps(
        {
            "candidate_revision": candidate_revision,
            "branch_base_revision": branch_base_revision,
            "executing_source_count": len(current),
            "executing_closure_digest": sha256_digest(current),
            "changed_executing_sources": changed,
            "predecessor_resource_sha256": predecessor_sha256,
        },
        sort_keys=True,
    )
)
