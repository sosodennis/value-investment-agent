from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

repository = Path.cwd()
source_root = Path(__file__).resolve().parents[1]
locator = os.environ.get("ISSUE500_REPLAY_INPUT_LOCATOR")
if not locator:
    raise SystemExit("set ISSUE500_REPLAY_INPUT_LOCATOR to retained inputs")

controls = (
    (
        "nested source revision mismatch",
        "v10_probe_source_revision_and_request_binding",
        lambda receipt: receipt["probe"].__setitem__("source_revision", "f" * 40),
    ),
    (
        "runner module substitution",
        "v10_probe_runner_command",
        lambda receipt: receipt["probe"].__setitem__(
            "command",
            receipt["probe"]["command"].replace(
                "python -m fundamental_service.issuer_preparation_runner",
                "python -m fundamental_service.annual_discovery_runner",
                1,
            ),
        ),
    ),
    (
        "equals-form source revision override",
        "v10_probe_runner_options",
        lambda receipt: receipt["probe"].__setitem__(
            "command",
            receipt["probe"]["command"] + " --source-revision=" + "f" * 40,
        ),
    ),
)

for name, expected_error, tamper in controls:
    temporary_root = Path(tempfile.mkdtemp(prefix="issue500-v10-negative-control-"))
    bundle = temporary_root / "bundle"
    try:
        shutil.copytree(source_root, bundle)
        receipt_path = bundle / "runtime/source-reprobe-v10.json"
        receipt = json.loads(receipt_path.read_bytes())
        tamper(receipt)
        receipt_path.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")

        builder = subprocess.run(
            [
                "uv",
                "run",
                "--python",
                "3.12",
                "--frozen",
                "--project",
                "fundamental-service",
                "python",
                str(bundle / "tools/build-integrity-manifest.py"),
            ],
            cwd=repository,
            text=True,
            capture_output=True,
            check=False,
        )
        if builder.returncode != 0:
            raise SystemExit(
                f"{name}: manifest builder exited {builder.returncode}: "
                f"{builder.stdout}{builder.stderr}"
            )

        environment = os.environ.copy()
        environment["ISSUE500_QUALIFICATION_ROOT"] = str(bundle)
        environment["ISSUE500_REPLAY_INPUT_LOCATOR"] = locator
        verifier = subprocess.run(
            [
                "uv",
                "run",
                "--python",
                "3.12",
                "--frozen",
                "--project",
                "fundamental-service",
                "python",
                str(bundle / "tools/verify-qualification-bundle.py"),
            ],
            cwd=repository,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        output = verifier.stdout + verifier.stderr
        if verifier.returncode != 1 or expected_error not in output:
            raise SystemExit(
                f"{name}: expected exit 1 and {expected_error}, got "
                f"exit {verifier.returncode}: {output}"
            )
        print(f"PASS {name}: {expected_error}")
    finally:
        shutil.rmtree(temporary_root, ignore_errors=True)
