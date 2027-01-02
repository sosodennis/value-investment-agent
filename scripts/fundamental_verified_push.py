"""Check whether a protected main push can reuse a complete PR Service run."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from zipfile import BadZipFile, ZipFile


WORKFLOW = "monorepo-contract-gates.yml"
AGGREGATE = "fundamental-service-contract-gate"
COLLECTION = "fundamental-collection.json"
AUDIT_STEP = "Require every independently collected test exactly once"


def is_sha(value: str) -> bool:
    return re.fullmatch(r"[0-9a-f]{40}", value) is not None


def single_row(rows, message):
    if len(rows) != 1:
        raise ValueError(message)
    return rows[0]


def verified_pull_request(
    api: Callable[[str], bytes], repo: str, ref: str, before: str, head: str
) -> tuple[int, int, int, str, str]:
    if ref != "refs/heads/main" or not all(map(is_sha, (before, head))):
        raise ValueError("push is outside protected main or missing commit identity")

    pushed = json.loads(api(f"git/commits/{head}"))
    parents = [row["sha"] for row in pushed["parents"]]
    if pushed["sha"] != head or len(parents) != 2 or parents[0] != before:
        raise ValueError("push is not one merge commit on its previous main tip")
    pr_head = parents[1]
    if not is_sha(pr_head):
        raise ValueError("merge commit is missing the PR head identity")

    prs = json.loads(api(f"commits/{head}/pulls"))
    pr = single_row(
        [
            row
            for row in prs
            if row["merge_commit_sha"] == head
            and row["merged_at"]
            and row["base"]["ref"] == "main"
            and row["base"]["repo"]["full_name"] == repo
            and row["head"]["sha"] == pr_head
            and (row["head"]["repo"] or {}).get("full_name") == repo
        ],
        "expected one exact merged pull request",
    )
    runs = json.loads(
        api(f"actions/workflows/{WORKFLOW}/runs?event=pull_request&head_sha={pr_head}")
    )
    if runs["total_count"] != 1:
        raise ValueError("expected one pull request workflow run")
    run = single_row(runs["workflow_runs"], "expected one pull request workflow run")
    if (
        run["path"] != f".github/workflows/{WORKFLOW}"
        or run["event"] != "pull_request"
        or run["head_sha"] != pr_head
        or run["repository"]["full_name"] != repo
        or run["head_repository"]["full_name"] != repo
        or not isinstance(run["id"], int)
        or not isinstance(run["run_attempt"], int)
    ):
        raise ValueError("pull request workflow identity is incomplete or mismatched")
    run_id = run["id"]
    attempt = run["run_attempt"]
    jobs = json.loads(
        api(f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    )
    if len(jobs["jobs"]) != jobs["total_count"]:
        raise ValueError("attempt job list is incomplete")
    job = single_row(
        [row for row in jobs["jobs"] if row["name"] == AGGREGATE],
        "expected one successful full aggregate",
    )
    completed = job.get("completed_at")
    if (
        job["head_sha"] != pr_head
        or job["run_id"] != run_id
        or job["run_attempt"] != attempt
        or job["status"] != "completed"
        or job["conclusion"] != "success"
        or not completed
        or datetime.fromisoformat(completed) > datetime.fromisoformat(pr["merged_at"])
        or [step["conclusion"] for step in job["steps"] if step["name"] == AUDIT_STEP]
        != ["success"]
    ):
        raise ValueError("expected one successful full aggregate before merge")

    name = f"fundamental-suite-{attempt}-collection"
    collection = json.loads(api(f"actions/runs/{run_id}/artifacts?name={name}"))
    if collection["total_count"] != 1:
        raise ValueError("expected one current collection receipt")
    artifact = single_row(
        collection["artifacts"], "expected one current collection receipt"
    )
    if (
        artifact["name"] != name
        or artifact["expired"] is not False
        or artifact["workflow_run"]["id"] != run_id
        or artifact["workflow_run"]["head_sha"] != pr_head
        or not isinstance(artifact["id"], int)
    ):
        raise ValueError(
            "expected one current collection receipt for the exact PR head"
        )

    with ZipFile(BytesIO(api(f"actions/artifacts/{artifact['id']}/zip"))) as archive:
        if archive.namelist() != [COLLECTION]:
            raise ValueError("unexpected collection archive contents")
        receipt = json.loads(archive.read(COLLECTION))
    tested_sha, receipt_run, receipt_attempt = receipt["identity"]
    if (
        (receipt_run, receipt_attempt) != (str(run_id), str(attempt))
        or not is_sha(tested_sha)
        or receipt["exit_status"] != 0
        or not receipt["collected"]
    ):
        raise ValueError("collection receipt identity or status is mismatched")

    # The collection and shards use GITHUB_SHA, the synthetic merge commit.
    # Actions run metadata instead names the unmerged PR head.
    tested = json.loads(api(f"git/commits/{tested_sha}"))
    tree = pushed["tree"]["sha"]
    if (
        tested["sha"] != tested_sha
        or [row["sha"] for row in tested["parents"]] != parents
        or tested["tree"]["sha"] != tree
        or not is_sha(tree)
    ):
        raise ValueError("tested merge tree or parents differ from the push")
    return pr["number"], run_id, attempt, tested_sha, tree


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--before", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--github-output", type=Path, required=True)
    args = parser.parse_args()

    def api(path: str) -> bytes:
        return subprocess.run(
            ["gh", "api", f"repos/{args.repo}/{path}"],
            check=True,
            stdout=subprocess.PIPE,
            timeout=12,
        ).stdout

    verified = False
    try:
        pr, run, attempt, tested, tree = verified_pull_request(
            api, args.repo, args.ref, args.before, args.head
        )
    except (
        BadZipFile,
        KeyError,
        OSError,
        TypeError,
        ValueError,
        subprocess.SubprocessError,
    ) as error:
        print(f"Run full serial verification: {error}")
    else:
        verified = True
        print(
            f"Reuse full PR #{pr} run {run} attempt {attempt}: "
            f"tested commit {tested}, tree {tree}"
        )
    with args.github_output.open("a", encoding="utf-8") as output:
        output.write(f"verified_push={str(verified).lower()}\n")


if __name__ == "__main__":
    main()
