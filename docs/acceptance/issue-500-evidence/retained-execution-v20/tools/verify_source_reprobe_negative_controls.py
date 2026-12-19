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
        {"v10_probe_source_revision_and_request_binding"},
        lambda receipt: receipt["probe"].__setitem__("source_revision", "f" * 40),
    ),
    (
        "runner module substitution",
        "v10_probe_runner_command",
        {
            "v10_probe_runner_command",
            "v10_probe_runner_options",
            "v10_probe_source_revision_and_request_binding",
        },
        lambda receipt: receipt["probe"].__setitem__(
            "command",
            receipt["probe"]["command"].replace(
                "python -m fundamental_service.issuer_preparation_runner",
                "python -m fundamental_service.annual_discovery_runner "
                "fundamental_service.issuer_preparation_runner",
                1,
            ),
        ),
    ),
    (
        "equals-form source revision override",
        "v10_probe_runner_options",
        {
            "v10_probe_runner_options",
            "v10_probe_source_revision_and_request_binding",
        },
        lambda receipt: receipt["probe"].__setitem__(
            "command",
            receipt["probe"]["command"] + " --source-revision=" + "f" * 40,
        ),
    ),
)


def verify(bundle: Path) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["ISSUE500_QUALIFICATION_ROOT"] = str(bundle)
    environment["ISSUE500_REPLAY_INPUT_LOCATOR"] = locator
    return subprocess.run(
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


baseline = verify(source_root)
if baseline.returncode != 0:
    raise SystemExit(
        "untampered source bundle must pass before negative controls: "
        f"exit {baseline.returncode}: {baseline.stdout}{baseline.stderr}"
    )

for name, expected_error, allowed_errors, tamper in controls:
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

        verifier = verify(bundle)
        output = verifier.stdout + verifier.stderr
        failure = output.strip().removeprefix("FAIL ")
        failure_codes = set(failure.split(", "))
        if (
            verifier.returncode != 1
            or expected_error not in failure_codes
            or not failure_codes <= allowed_errors
        ):
            raise SystemExit(
                f"{name}: expected exit 1 and {expected_error}, got "
                f"exit {verifier.returncode}: {output}"
            )
        print(f"PASS {name}: {expected_error}")
    finally:
        shutil.rmtree(temporary_root, ignore_errors=True)
