"""Bind all retained V21 candidate and Service evidence files by SHA-256."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
MANIFEST_NAME = "file-manifest.json"
DERIVED_RECEIPTS = {
    MANIFEST_NAME,
    "verification-receipt.json",
    "verification-receipt.stdout.json",
}


def main() -> None:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.name in DERIVED_RECEIPTS:
            continue
        raw = path.read_bytes()
        files.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    result = {
        "protocol": "issue500-v21-evidence-file-manifest-v1",
        "file_count": len(files),
        "files": files,
    }
    (ROOT / MANIFEST_NAME).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"file_count": len(files), "manifest": MANIFEST_NAME}))


if __name__ == "__main__":
    main()
