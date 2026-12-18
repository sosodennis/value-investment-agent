from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

root = Path(__file__).resolve().parents[1]
summary = json.loads((root / "candidate/summary.json").read_bytes())
resource = root / "retained-annual-mapping-31b-execution-500-v13.json"
files = []
for path in sorted(
    item
    for item in root.rglob("*")
    if item.is_file() and "__pycache__" not in item.parts and item.suffix != ".pyc"
):
    relative = path.relative_to(root).as_posix()
    if relative == "integrity-manifest.json":
        continue
    raw = path.read_bytes()
    files.append(
        {
            "path": relative,
            "size": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    )
manifest = {
    "protocol": "issue500-retained-execution-integrity-manifest-v1",
    "qualification_id": summary["successor"]["qualification_id"],
    "candidate_commit": summary["candidate_commit"],
    "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    "resource_sha256": hashlib.sha256(resource.read_bytes()).hexdigest(),
    "files": files,
}
(root / "integrity-manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
)
print(
    json.dumps(
        {
            "manifest": "integrity-manifest.json",
            "qualification_id": manifest["qualification_id"],
            "resource_sha256": manifest["resource_sha256"],
            "files": len(files),
        },
        sort_keys=True,
    )
)
