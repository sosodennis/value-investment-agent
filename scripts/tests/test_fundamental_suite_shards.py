from copy import deepcopy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from fundamental_suite_shards import check_shards, check_workflow_results, make_plan


HEAVY = "tests/test_heavy.py"
LIGHT = "tests/test_light.py"
NEW = "tests/test_new.py"
IDENTITY = ["merge-sha", "run-id", "attempt"]


def receipt(nodes, *, shard=0, skip=None):
    reports = []
    for node in nodes:
        for phase in ("setup", "call", "teardown"):
            skipped = node == skip and phase == "call"
            reports.append(
                {
                    "node": node,
                    "phase": phase,
                    "outcome": "skipped" if skipped else "passed",
                    "reason": "Skipped: retained exemption" if skipped else None,
                    "seconds": 1,
                }
            )
    return {
        "identity": IDENTITY,
        "shard": shard,
        "exit_status": 0,
        "collected": nodes,
        "reports": reports,
    }


@pytest.fixture
def trial():
    heavy = f"{HEAVY}::test_a"
    light = f"{LIGHT}::test_b"
    return (
        {1: [HEAVY], 2: [LIGHT]},
        [receipt([heavy], shard=1), receipt([light], shard=2, skip=light)],
        receipt([heavy, light], skip=light),
    )


def test_plan_balances_modules_and_adds_unprofiled_modules():
    weights = {HEAVY: 80, LIGHT: 35, "tests/test_removed.py": 100}
    plan = make_plan([LIGHT, NEW, HEAVY], weights, count=2)
    assert plan == {1: [HEAVY], 2: [LIGHT, NEW]}
    assert make_plan([HEAVY, NEW, LIGHT], weights, count=2) == plan


def test_exact_nodes_and_skip_reasons_match_serial(trial):
    plan, shards, serial = trial
    assert check_shards(plan, list(reversed(shards)), serial) == 2


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        ("cancelled", "missing shards: \\[2\\]"),
        ("repeated shard", "duplicate shard"),
        ("repeated node", "duplicate collected node"),
        ("failed", "nonzero pytest exit"),
        ("test failure", "failed call"),
        ("skip drift", "different phase outcome or reason"),
        ("missing result", "incomplete lifecycle"),
        ("wrong runner attempt", "different run identity"),
        ("missing node", "missing 1 node"),
        ("wrong module", "outside its assignment"),
    ],
)
def test_incomplete_or_different_run_cannot_pass(trial, failure, message):
    plan, shards, serial = deepcopy(trial)
    if failure == "cancelled":
        shards.pop()
    elif failure == "repeated shard":
        shards.append(shards[0])
    elif failure == "repeated node":
        shards[0]["collected"].append(shards[0]["collected"][0])
    elif failure == "failed":
        shards[1]["exit_status"] = 1
    elif failure == "test failure":
        shards[0]["reports"][1]["outcome"] = "failed"
    elif failure == "skip drift":
        shards[1]["reports"][1]["reason"] = "Skipped: changed"
    elif failure == "missing result":
        shards[0]["reports"].pop()
    elif failure == "wrong runner attempt":
        shards[1]["identity"] = ["merge-sha", "run-id", "attempt-2"]
    elif failure == "missing node":
        node = f"{LIGHT}::test_c"
        additional = receipt([node])
        serial["collected"].append(node)
        serial["reports"].extend(additional["reports"])
    elif failure == "wrong module":
        shards[1] = receipt([f"{NEW}::test_b"], shard=2)

    with pytest.raises(ValueError, match=message):
        check_shards(plan, shards, serial)


def test_fast_gate_checks_independent_full_collection_without_serial(trial):
    plan, shards, serial = trial
    collection = {
        "identity": serial["identity"],
        "exit_status": 0,
        "collected": serial["collected"],
    }
    assert check_shards(plan, shards, collection=collection) == 2
    collection["collected"] = [*collection["collected"], "tests/test_extra.py::test_c"]
    with pytest.raises(ValueError, match="missing 1 node"):
        check_shards(plan, shards, collection=collection)


def test_same_stale_identity_cannot_pass_current_run(trial):
    plan, shards, serial = trial
    with pytest.raises(ValueError, match="current Actions run"):
        check_shards(
            plan,
            shards,
            serial,
            expected_identity=["different-sha", "run-id", "attempt"],
        )


@pytest.mark.parametrize("event", ["pull_request", "push", "workflow_dispatch"])
def test_workflow_requires_the_expected_complete_path_for_each_event(event):
    job_results = (
        ("success", "success", "success", "skipped")
        if event == "pull_request"
        else ("success", "skipped", "skipped", "success")
    )
    check_workflow_results(event, *job_results)
    for index, final_status in enumerate(job_results):
        if final_status == "success":
            incomplete = list(job_results)
            incomplete[index] = "cancelled"
            with pytest.raises(ValueError, match="incomplete"):
                check_workflow_results(event, *incomplete)


def test_workflow_requires_skipped_serial_only_for_verified_push():
    check_workflow_results(
        "push", "success", "skipped", "skipped", "skipped", verified_push=True
    )
    with pytest.raises(ValueError, match="serial=skipped"):
        check_workflow_results("push", "success", "skipped", "skipped", "skipped")
    for event in ("pull_request", "schedule", "workflow_dispatch"):
        with pytest.raises(ValueError, match="only a push"):
            check_workflow_results(
                event, "success", "skipped", "skipped", "skipped", verified_push=True
            )


@pytest.mark.parametrize("event", ["schedule", "workflow_dispatch"])
@pytest.mark.parametrize("status", ["failure", "cancelled", "skipped"])
def test_full_serial_events_require_success(event, status):
    check_workflow_results(event, "success", "skipped", "skipped", "success")
    with pytest.raises(ValueError, match=f"serial={status}"):
        check_workflow_results(event, "success", "skipped", "skipped", status)
