from copy import deepcopy

import pytest

from scripts.fundamental_ci_receipt import collect_counts

HEAD = "a" * 40
JOB_NAME = "fundamental-service-serial"
SERVICE_STEP = "Run Fundamental Service contracts and PostgreSQL tests"
CALLER_STEP = "Verify Fundamental Service and typed caller preparation boundary"
SUCCESS = {"status": "completed", "conclusion": "success"}


@pytest.fixture
def evidence():
    run = {
        **SUCCESS,
        "head_sha": HEAD,
        "id": 7,
        "run_attempt": 2,
        "event": "push",
        "head_branch": "main",
        "path": ".github/workflows/monorepo-contract-gates.yml",
        "check_suite_id": 42,
    }
    job = {
        **SUCCESS,
        "head_sha": HEAD,
        "id": 27,
        "run_id": 7,
        "run_attempt": 2,
        "name": JOB_NAME,
        "check_run_url": "https://api.github.com/repos/example/repo/check-runs/27",
        "steps": [
            {
                **SUCCESS,
                "name": SERVICE_STEP,
                "started_at": "2027-01-01T00:34:36Z",
                "completed_at": "2027-01-01T00:54:59Z",
            },
            {
                **SUCCESS,
                "name": CALLER_STEP,
                "started_at": "2027-01-01T00:54:59Z",
                "completed_at": "2027-01-01T00:55:04Z",
            },
        ],
    }
    check = {
        **SUCCESS,
        "id": 27,
        "head_sha": HEAD,
        "name": JOB_NAME,
        "app": {"slug": "github-actions"},
        "check_suite": {"id": 42},
    }
    return run, job, check


SERVICE_LOG = "2027-01-01T00:54:57.6397837Z ========== 7871 passed, 872 skipped, 6 warnings in 1220.08s (0:20:20) =========="
CALLER_LOG = "2027-01-01T00:55:04.3211498Z 21 passed, 1 warning in 4.89s"


def parse(evidence, log):
    return collect_counts(
        *evidence, log, expected_head=HEAD, run_id=7, attempt=2, job_id=27
    )


@pytest.mark.parametrize("prefix", ["", f"{JOB_NAME}\tUNKNOWN STEP\t"])
def test_counts_use_job_step_windows_even_when_logs_have_no_step_label(
    evidence, prefix
):
    actual = parse(evidence, prefix + SERVICE_LOG + "\n" + prefix + CALLER_LOG)
    assert actual["service"] == {"passed": 7871, "skipped": 872, "seconds": "1220.08"}
    assert actual["typed_caller"] == {"passed": 21, "skipped": 0, "seconds": "4.89"}
    assert actual["job_id"] == 27
    assert actual["head_sha"] == HEAD


@pytest.mark.parametrize(
    ("which", "field", "value"),
    [
        (0, "head_sha", "b" * 40),
        (1, "run_attempt", 1),
        (1, "id", 99),
        (2, "head_sha", "b" * 40),
        (2, "conclusion", "failure"),
        (2, "check_suite", {"id": 24}),
    ],
)
def test_failed_or_foreign_actions_evidence_is_refused(evidence, which, field, value):
    evidence[which][field] = value
    with pytest.raises(ValueError, match="GitHub Actions identity or conclusion"):
        parse(evidence, SERVICE_LOG + "\n" + CALLER_LOG)


@pytest.mark.parametrize("change", ["missing", "duplicate", "unknown", "overlap"])
def test_step_metadata_must_identify_two_distinct_windows(evidence, change):
    steps = evidence[1]["steps"]
    if change == "missing":
        steps.pop()
    elif change == "duplicate":
        steps.append(deepcopy(steps[1]))
    elif change == "unknown":
        steps[1]["name"] = "UNKNOWN STEP"
    else:
        steps[1]["started_at"] = steps[0]["started_at"]
    with pytest.raises(ValueError, match="step"):
        parse(evidence, SERVICE_LOG + "\n" + CALLER_LOG)


@pytest.mark.parametrize(
    "log",
    [
        SERVICE_LOG,
        SERVICE_LOG + "\n" + CALLER_LOG + "\n" + CALLER_LOG,
        SERVICE_LOG.replace("54:57", "54:59") + "\n" + CALLER_LOG,
        SERVICE_LOG + "\n" + "other-job\tUNKNOWN STEP\t" + CALLER_LOG,
        SERVICE_LOG + "\n" + CALLER_LOG.replace("21 passed", "1 failed, 21 passed"),
    ],
)
def test_missing_duplicate_boundary_foreign_or_failed_summary_is_refused(evidence, log):
    with pytest.raises(ValueError, match="pytest summary"):
        parse(evidence, log)


@pytest.mark.parametrize("event", ["workflow_dispatch", "schedule"])
def test_serial_receipt_requires_exact_requested_event(evidence, event):
    evidence[0]["event"] = event
    log = SERVICE_LOG + "\n" + CALLER_LOG
    with pytest.raises(ValueError, match="GitHub Actions identity or conclusion"):
        parse(evidence, log)
    receipt = collect_counts(
        *evidence,
        log,
        expected_head=HEAD,
        run_id=7,
        attempt=2,
        job_id=27,
        expected_event=event,
    )
    assert receipt["service"]["passed"] == 7871
    assert receipt["typed_caller"]["passed"] == 21
