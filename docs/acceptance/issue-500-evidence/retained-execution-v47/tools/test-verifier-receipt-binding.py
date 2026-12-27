from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
EXPECTED_REFUSAL = "candidate code identity hash differs from bound qualification input"


def main() -> None:
    with tempfile.TemporaryDirectory(
        prefix="issue500-v47-verifier-tamper-"
    ) as temporary:
        copied_root = Path(temporary) / ROOT.name
        shutil.copytree(ROOT, copied_root)
        identity_path = copied_root / "code-identity.json"
        identity = json.loads(identity_path.read_bytes())
        identity["repository_revision"] = "tampered-candidate-revision"
        identity_path.write_text(
            json.dumps(identity, sort_keys=True, separators=(",", ":")) + "\n"
        )

        result = subprocess.run(
            [
                sys.executable,
                str(copied_root / "tools/verify-v47.py"),
            ],
            cwd=REPOSITORY,
            env=os.environ.copy(),
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 or EXPECTED_REFUSAL not in result.stderr:
            raise RuntimeError(
                "tampered candidate code identity was not refused at its bound hash"
            )

    print("PASS_TAMPERED_CANDIDATE_CODE_IDENTITY_REFUSED")


if __name__ == "__main__":
    main()
