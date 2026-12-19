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
    "fundamental_service.preparation_runner",
    "--plan",
    "/tmp/issue500-source-preparation-plan-v28.json",
    "--plan-digest",
    "f2f3988f4b5d838b0aac90c8583b0016727d56a38cdb14b3a75832b08e70d34e",
    "--runtime-source-revision",
    "2bad057b427de70bb4273e4c933dce4e7719b1bc",
    "--actor",
    "codex-issue500-v28-msft",
    "--organization",
    "issue500-msft",
    "--machine-private-key",
    "/tmp/issue500-automatic-mapping-machine-key.pem",
    "--prepare-only",
    "--timeout-seconds",
    "900",
)
FIELDS = ("rchar", "wchar", "syscr", "syscw", "read_bytes", "write_bytes")
TRACE = Path("/tmp/issue500-v28-source-preparation-process-tree.json")
ROOT_PID = os.getpid()


def io_for(pid: int) -> dict[str, int] | None:
    try:
        result = {}
        for line in Path(f"/proc/{pid}/io").read_text().splitlines():
            key, raw = line.split(":", 1)
            result[key] = int(raw.strip())
        return {key: result[key] for key in FIELDS}
    except (
        FileNotFoundError,
        PermissionError,
        ProcessLookupError,
        KeyError,
        ValueError,
    ):
        return None


def process_info(pid: int) -> tuple[int | None, int | None, str]:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
        tail = stat[stat.rfind(")") + 2 :].split()
        ppid = int(tail[1])
        euid = None
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("Uid:"):
                euid = int(line.split()[2])
                break
        cmd = (
            Path(f"/proc/{pid}/cmdline")
            .read_bytes()
            .replace(bytes([0]), b" ")
            .decode(errors="replace")
            .strip()
        )
        return ppid, euid, cmd[:300]
    except (FileNotFoundError, PermissionError, ProcessLookupError, ValueError):
        return None, None, ""


def process_tree(root: int) -> dict[int, tuple[int | None, int | None, str]]:
    info = {}
    try:
        pids = [
            int(item.name) for item in Path("/proc").iterdir() if item.name.isdigit()
        ]
    except OSError:
        return info
    for pid in pids:
        parent, euid, cmd = process_info(pid)
        if parent is not None:
            info[pid] = (parent, euid, cmd)
    selected = {root}
    changed = True
    while changed:
        changed = False
        for pid, (parent, _, _) in info.items():
            if parent in selected and pid not in selected:
                selected.add(pid)
                changed = True
    return {pid: info.get(pid, (None, None, "")) for pid in selected}


started = datetime.now(UTC)
started_mono = time.monotonic()
stop = threading.Event()
seen: dict[int, dict[str, object]] = {}
samples: list[dict[str, object]] = []


def sample() -> None:
    elapsed = round(time.monotonic() - started_mono, 3)
    rows = []
    for pid, (_, euid, cmd) in process_tree(ROOT_PID).items():
        io = io_for(pid)
        if io is None:
            continue
        row = seen.setdefault(
            pid, {"first": io, "last": io, "euid": euid, "cmd": cmd, "sample_count": 0}
        )
        row["last"] = io
        row["sample_count"] = int(row["sample_count"]) + 1
        rows.append({"pid": pid, "euid": euid, "cmd": cmd[:180], "io": io})
    samples.append({"elapsed_seconds": elapsed, "processes": rows})


def sampler() -> None:
    while not stop.wait(0.2):
        sample()


sample()
thread = threading.Thread(target=sampler, name="process-tree-io-sampler", daemon=True)
thread.start()
previous_argv = sys.argv
sys.argv = [COMMAND[0], *COMMAND[1:]]
try:
    try:
        runpy.run_module(COMMAND[0], run_name="__main__", alter_sys=True)
        exit_code = 0
    except SystemExit as error:
        exit_code = error.code if isinstance(error.code, int) else 1
finally:
    stop.set()
    thread.join()
    sys.argv = previous_argv
sample()
processes = []
for pid, row in sorted(seen.items()):
    first, last = row["first"], row["last"]
    processes.append(
        {
            "pid": pid,
            "euid": row["euid"],
            "cmd": row["cmd"],
            "sample_count": row["sample_count"],
            "first": first,
            "last": last,
            "delta": {key: int(last[key]) - int(first[key]) for key in FIELDS},
        }
    )
result = {
    "protocol": "issue500-v28-source-preparation-process-tree-io-v1",
    "started_at_utc": started.isoformat(),
    "completed_at_utc": datetime.now(UTC).isoformat(),
    "duration_seconds": round(time.monotonic() - started_mono, 3),
    "root_pid": ROOT_PID,
    "root_euid": os.geteuid(),
    "sample_interval_seconds": 0.2,
    "sample_count": len(samples),
    "command": COMMAND,
    "exit_code": exit_code,
    "processes": processes,
    "samples": samples,
    "limits": "Per-process /proc io observations sampled from this command tree; short-lived child reads between samples may be absent. Parent/child pipe reads are separate syscall counters and must not be summed as unique payload bytes.",
}
TRACE.write_text(json.dumps(result, sort_keys=True, separators=(",", ":")))
if exit_code:
    raise SystemExit(exit_code)
