import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from fundamental_verified_push import verified_pull_request


REPO = "owner/project"
HEAD, BEFORE, PR_HEAD, TESTED, TREE = (char * 40 for char in "abcde")
WORKFLOW = ".github/workflows/monorepo-contract-gates.yml"
RUNS = f"actions/workflows/monorepo-contract-gates.yml/runs?event=pull_request&head_sha={PR_HEAD}"
JOBS = "actions/runs/23/attempts/2/jobs?per_page=100"
ARTIFACTS = "actions/runs/23/artifacts?name=fundamental-suite-2-collection"


@pytest.fixture
def evidence():
    return {
        f"git/commits/{HEAD}": {
            "sha": HEAD,
            "tree": {"sha": TREE},
            "parents": [{"sha": BEFORE}, {"sha": PR_HEAD}],
        },
        f"commits/{HEAD}/pulls": [
            {
                "number": 7,
                "merge_commit_sha": HEAD,
                "merged_at": "2026-12-30T12:00:00Z",
                "base": {"ref": "main", "repo": {"full_name": REPO}},
                "head": {"sha": PR_HEAD, "repo": {"full_name": REPO}},
            }
        ],
        RUNS: {
            "total_count": 1,
            "workflow_runs": [
                {
                    "id": 23,
                    "path": WORKFLOW,
                    "run_attempt": 2,
                    "event": "pull_request",
                    "head_sha": PR_HEAD,
                    "repository": {"full_name": REPO},
                    "head_repository": {"full_name": REPO},
                }
            ],
        },
        JOBS: {
            "total_count": 1,
            "jobs": [
                {
                    "name": "fundamental-service-contract-gate",
                    "head_sha": PR_HEAD,
                    "run_id": 23,
                    "run_attempt": 2,
                    "status": "completed",
                    "conclusion": "success",
                    "completed_at": "2026-12-30T11:59:00Z",
                    "steps": [
                        {
                            "name": "Require every independently collected test exactly once",
                            "conclusion": "success",
                        }
                    ],
                }
            ],
        },
        ARTIFACTS: {
            "total_count": 1,
            "artifacts": [
                {
                    "name": "fundamental-suite-2-collection",
                    "id": 42,
                    "expired": False,
                    "workflow_run": {"id": 23, "head_sha": PR_HEAD},
                }
            ],
        },
        "actions/artifacts/42/zip": {
            "identity": [TESTED, "23", "2"],
            "exit_status": 0,
            "collected": ["tests/test_fact.py::test_fact"],
        },
        f"git/commits/{TESTED}": {
            "sha": TESTED,
            "tree": {"sha": TREE},
            "parents": [{"sha": BEFORE}, {"sha": PR_HEAD}],
        },
    }


def verify(evidence, *, before=BEFORE, ref="refs/heads/main"):
    def api(path):
        data = evidence[path]
        if path.endswith("/zip"):
            archive = io.BytesIO()
            with ZipFile(archive, "w") as package:
                package.writestr("fundamental-collection.json", json.dumps(data))
            return archive.getvalue()
        return json.dumps(data).encode()

    return verified_pull_request(api, REPO, ref, before, HEAD)


def test_reuses_successful_attempt_from_same_tested_tree(evidence):
    assert verify(evidence) == (7, 23, 2, TESTED, TREE)


@pytest.mark.parametrize(
    ("change", "diagnostic"),
    [
        ("merged pull request missing", "one exact merged pull request"),
        ("duplicate runs", "one pull request workflow run"),
        ("different repository", "workflow identity"),
        ("cancelled aggregate", "successful full aggregate"),
        ("failed aggregate", "successful full aggregate"),
        ("missing aggregate", "successful full aggregate"),
        ("duplicate aggregate", "successful full aggregate"),
        ("stale attempt", "successful full aggregate"),
        ("late completion", "successful full aggregate"),
        ("audit skipped", "successful full aggregate"),
        ("artifact expired", "one current collection receipt"),
        ("receipt wrong attempt", "collection receipt identity"),
        ("different tree", "tested merge tree"),
        ("different tested base", "tested merge tree"),
    ],
)
def test_refuses_inexact_or_incomplete_evidence(evidence, change, diagnostic):
    run = evidence[RUNS]["workflow_runs"][0]
    job = evidence[JOBS]["jobs"][0]
    if change == "merged pull request missing":
        evidence[f"commits/{HEAD}/pulls"].clear()
    elif change == "duplicate runs":
        evidence[RUNS]["total_count"] = 2
    elif change == "different repository":
        run["head_repository"]["full_name"] = "another/repo"
    elif change == "cancelled aggregate":
        job["conclusion"] = "cancelled"
    elif change == "failed aggregate":
        job["conclusion"] = "failure"
    elif change == "missing aggregate":
        evidence[JOBS]["jobs"].clear()
        evidence[JOBS]["total_count"] = 0
    elif change == "duplicate aggregate":
        evidence[JOBS]["jobs"].append(job)
        evidence[JOBS]["total_count"] = 2
    elif change == "stale attempt":
        job["run_attempt"] = 1
    elif change == "late completion":
        job["completed_at"] = "2026-12-30T12:01:00Z"
    elif change == "audit skipped":
        job["steps"][0]["conclusion"] = "skipped"
    elif change == "artifact expired":
        evidence[ARTIFACTS]["artifacts"][0]["expired"] = True
    elif change == "receipt wrong attempt":
        evidence["actions/artifacts/42/zip"]["identity"][2] = "1"
    elif change == "different tree":
        evidence[f"git/commits/{TESTED}"]["tree"]["sha"] = BEFORE
    elif change == "different tested base":
        evidence[f"git/commits/{TESTED}"]["parents"][0]["sha"] = HEAD
    with pytest.raises(ValueError, match=diagnostic):
        verify(evidence)


def test_non_main_or_multiple_push_commits_need_serial(evidence):
    with pytest.raises(ValueError, match="protected main"):
        verify(evidence, ref="refs/heads/master")
    with pytest.raises(ValueError, match="one merge commit"):
        verify(evidence, before="f" * 40)
