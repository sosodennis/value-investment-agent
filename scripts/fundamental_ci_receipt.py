"""Recover test counts from an exact main Fundamental Service Actions run."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timedelta

JOB_NAME = "fundamental-service-serial"
WORKFLOW = ".github/workflows/monorepo-contract-gates.yml"
SERIAL_EVENTS = ("push", "workflow_dispatch", "schedule")
STEPS = {
    "service": "Run Fundamental Service contracts and PostgreSQL tests",
    "typed_caller": "Verify Fundamental Service and typed caller preparation boundary",
}
TIMESTAMP = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z) (.*)$")
SUMMARY = re.compile(
    r"(?:(?P<failed>\d+) failed, )?(?P<passed>\d+) passed"
    r"(?:, (?P<skipped>\d+) skipped)?(?:, \d+ warnings?)?"
    r" in (?P<seconds>\d+(?:\.\d+)?)s(?: \(\d+:\d+:\d+\))?"
)


def successful(record: dict) -> bool:
    return (record.get("status"), record.get("conclusion")) == ("completed", "success")


def collect_counts(
    run: dict,
    job: dict,
    check: dict,
    log: str,
    *,
    expected_head: str,
    run_id: int,
    attempt: int,
    job_id: int,
    expected_event: str = "push",
) -> dict:
    identities = (
        run.get("id") == job.get("run_id") == run_id,
        run.get("run_attempt") == job.get("run_attempt") == attempt,
        run.get("head_sha")
        == job.get("head_sha")
        == check.get("head_sha")
        == expected_head,
        job.get("id") == job_id,
        job.get("check_run_url", "").endswith(f"/check-runs/{check.get('id')}"),
        check.get("check_suite", {}).get("id") == run.get("check_suite_id"),
        job.get("name") == check.get("name") == JOB_NAME,
        check.get("app", {}).get("slug") == "github-actions",
        expected_event in SERIAL_EVENTS and run.get("event") == expected_event,
        run.get("head_branch") == "main",
        run.get("path") == WORKFLOW,
        all(successful(record) for record in (run, job, check)),
    )
    if not all(identities):
        raise ValueError("GitHub Actions identity or conclusion differs")

    windows = {}
    for key, name in STEPS.items():
        steps = [step for step in job["steps"] if step.get("name") == name]
        if len(steps) != 1 or not successful(steps[0]):
            raise ValueError(f"expected one successful Actions step: {name}")
        step = steps[0]
        start, stop = (
            datetime.fromisoformat(step[field])
            for field in ("started_at", "completed_at")
        )
        if start.tzinfo is None or stop.tzinfo is None or start > stop:
            raise ValueError(f"invalid Actions step window: {name}")
        # Jobs rounds to seconds. Treat the final second as ambiguous when shared.
        windows[key] = (start, stop + timedelta(seconds=1))
    if windows["typed_caller"][0] < windows["service"][1] - timedelta(seconds=1):
        raise ValueError("Actions step windows overlap or are out of order")

    matches = {key: [] for key in windows}
    for line in log.lstrip("\ufeff").splitlines():
        rendered = line.split("\t", 2)
        job_label, step_label, line = (
            rendered if len(rendered) == 3 else (JOB_NAME, None, line)
        )
        line_match = TIMESTAMP.fullmatch(line)
        if job_label != JOB_NAME or line_match is None:
            continue
        timestamp, output = line_match.groups()
        counts = SUMMARY.fullmatch(output.strip("= "))
        if counts is None:
            continue
        time = datetime.fromisoformat(timestamp)
        keys = [key for key, (start, stop) in windows.items() if start <= time < stop]
        if not keys:
            continue
        if len(keys) != 1 or step_label not in (None, "UNKNOWN STEP", STEPS[keys[0]]):
            raise ValueError("pytest summary does not belong to one Actions step")
        matches[keys[0]].append(counts.groupdict())
    receipt = {}
    for key, rows in matches.items():
        if len(rows) != 1 or rows[0]["failed"] is not None:
            raise ValueError(f"expected one passing pytest summary for {STEPS[key]}")
        receipt[key] = {
            "passed": int(rows[0]["passed"]),
            "skipped": int(rows[0]["skipped"] or 0),
            "seconds": rows[0]["seconds"],
        }
    return {
        "head_sha": expected_head,
        "run_id": run_id,
        "attempt": attempt,
        "job_id": job_id,
    } | receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--event", choices=SERIAL_EVENTS, default="push")
    for name in ("run", "attempt", "job"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = parser.parse_args()
    repo = f"repos/{args.repo}"

    def api(path: str) -> bytes:
        return subprocess.check_output(
            ["gh", "api", "--allow-escape-sequences", f"{repo}/{path}"]
        )

    try:
        run = json.loads(api(f"actions/runs/{args.run}/attempts/{args.attempt}"))
        job = json.loads(api(f"actions/jobs/{args.job}"))
        check = json.loads(api(f"check-runs/{job['check_run_url'].rsplit('/', 1)[1]}"))
        log = api(f"actions/jobs/{args.job}/logs").decode("utf-8-sig")
        receipt = collect_counts(
            run,
            job,
            check,
            log,
            expected_head=args.head,
            run_id=args.run,
            attempt=args.attempt,
            job_id=args.job,
            expected_event=args.event,
        )
    except (KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Fundamental CI receipt refused: {exc}\n")
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
