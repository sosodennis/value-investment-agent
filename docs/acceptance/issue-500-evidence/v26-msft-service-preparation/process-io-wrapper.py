from __future__ import annotations

import json
import os
import runpy
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path


COMMAND = (
    "/app/.venv/bin/python",
    "-m",
    "fundamental_service.preparation_runner",
    "--plan",
    "/tmp/issue500-msft-source-plan-v14.json",
    "--plan-digest",
    "ab8e1db0a344267bc03aead4b29a5acc8b24a67fe285e8cee8b364d66a0b8752",
    "--runtime-source-revision",
    "2bad057b427de70bb4273e4c933dce4e7719b1bc",
    "--actor",
    "codex-issue500-v26-msft",
    "--organization",
    "issue500-msft",
    "--machine-private-key",
    "/tmp/issue500-automatic-mapping-machine-key.pem",
    "--prepare-only",
    "--timeout-seconds",
    "600",
)
PROC_FIELDS = ("rchar", "wchar", "syscr", "syscw", "read_bytes", "write_bytes")
TRACE_PATH = Path("/tmp/issue500-msft-process-io-trace.json")


def read_self_io() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path("/proc/self/io").read_text().splitlines():
        name, raw = line.split(":", 1)
        values[name] = int(raw.strip())
    return {name: values[name] for name in PROC_FIELDS}


started_at = datetime.now(UTC)
started_monotonic = time.monotonic()
stop_sampling = threading.Event()
samples = [
    {
        "elapsed_seconds": 0.0,
        "pid": os.getpid(),
        "io": read_self_io(),
    }
]


def sample_io() -> None:
    while not stop_sampling.wait(1):
        samples.append(
            {
                "elapsed_seconds": round(time.monotonic() - started_monotonic, 3),
                "pid": os.getpid(),
                "io": read_self_io(),
            }
        )


sampler = threading.Thread(target=sample_io, name="process-io-sampler", daemon=True)
sampler.start()
previous_argv = sys.argv
sys.argv = [COMMAND[2], *COMMAND[3:]]
try:
    try:
        runpy.run_module(COMMAND[2], run_name="__main__", alter_sys=True)
        returncode = 0
    except SystemExit as error:
        returncode = error.code if isinstance(error.code, int) else 1
finally:
    stop_sampling.set()
    sampler.join()
    sys.argv = previous_argv

samples.append(
    {
        "elapsed_seconds": round(time.monotonic() - started_monotonic, 3),
        "pid": os.getpid(),
        "io": read_self_io(),
    }
)
completed_at = datetime.now(UTC)
result = {
    "protocol": "issue500-v26-msft-process-io-v2",
    "started_at_utc": started_at.isoformat(),
    "completed_at_utc": completed_at.isoformat(),
    "process_pid": os.getpid(),
    "process_euid": os.geteuid(),
    "sample_count": len(samples),
    "sample_interval_seconds": 1,
    "sampled_process_io_delta": {
        name: samples[-1]["io"][name] - samples[0]["io"][name] for name in PROC_FIELDS
    },
    "samples": samples,
    "command": COMMAND,
    "exit_code": returncode,
    "scope": "the preparation_runner executes in this same non-root, no-new-privileges Service process; rchar includes its imports, startup, I/O sampler and runner through completion",
}
TRACE_PATH.write_text(json.dumps(result, sort_keys=True, separators=(",", ":")))
if returncode:
    raise SystemExit(returncode)
