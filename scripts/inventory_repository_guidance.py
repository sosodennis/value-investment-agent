"""Report repository guidance paths and review decisions for immutable Git trees."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath

DOCUMENT_SUFFIXES = frozenset(
    {".md", ".mdx", ".rst", ".adoc", ".org", ".txt", ".pdf", ".docx", ".ipynb"}
)
GENERATED_CORE_CONTRACTS = frozenset(
    f"finance-agent-core/src/shared/artifacts/{name}_contracts.py"
    for name in (
        "fiscal_statement",
        "health_metric",
        "peer_comparison",
        "segment_analysis",
        "statement_cash",
    )
)
GUIDANCE_TOOLS = frozenset(
    {
        ".github/workflows/engineering-runbooks.yml",
        "finance-agent-core/scripts/sync_skills.sh",
        "fundamental-service/architecture-import-contract.json",
        "scripts/check_engineering_runbooks.py",
        "scripts/docker/cleanup_retired_model_cache_volumes.py",
        "scripts/docker/retire-worktree-model-caches.sh",
        "scripts/inventory_repository_guidance.py",
        "scripts/tests/test_inventory_repository_guidance.py",
        "scripts/validate_architecture_guidance.py",
    }
)
ACCEPTANCE_ISSUE = re.compile(r"^docs/acceptance/issue-(\d+)(?:[-./]|$)")
DISPOSITIONS = frozenset({"retain", "migrate", "remove"})
LEDGER = "docs/acceptance/issue-698/path-decisions.json"


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, cwd=root, encoding="utf-8"
    ).stdout


def included(path: str) -> bool:
    file = PurePosixPath(path)
    return (
        file.suffix.lower() in DOCUMENT_SUFFIXES
        or bool({"docs", ".agent", ".agents"}.intersection(file.parts[:-1]))
        or path.startswith(("contracts/", "frontend/src/types/generated/"))
        or path in GENERATED_CORE_CONTRACTS
        or path in GUIDANCE_TOOLS
    )


def tree(root: Path, commit: str) -> dict[str, str]:
    files = {}
    for entry in git(root, "ls-tree", "-r", "-z", "--full-tree", commit).split("\0"):
        if not entry:
            continue
        header, path = entry.split("\t", 1)
        _, kind, identity = header.split()
        if kind == "blob" and included(path):
            files[path] = identity
    return files


def initial_owner(path: str) -> tuple[str, str]:
    issue = ACCEPTANCE_ISSUE.match(path)
    if issue:
        number = issue[1]
        evidence = (
            f"https://github.com/sosodennis/value-investment-agent/issues/{number}"
        )
        if number == "500" and "/retained-execution-v" in path:
            return "Fundamental qualification owners (#696)", evidence
        return f"Acceptance owner (#{number})", evidence
    if path.startswith(("contracts/", "frontend/src/types/generated/")) or (
        path in GENERATED_CORE_CONTRACTS
    ):
        return "Cross-stack contract owner", "contracts/README.md"
    if path.startswith(".agents/skills/"):
        folder = "/".join(path.split("/")[:3])
        return f"Maintainer of {folder}", f"{folder}/SKILL.md"
    component = path.split("/", 1)[0]
    if component in {
        "finance-agent-core",
        "frontend",
        "fundamental-service",
        "llm-provider-service",
        "model-inference-service",
        "search-service",
    }:
        return f"{component} owner", "docs/README.md"
    return "Repository guidance owners (#698)", "docs/README.md"


def read_review(content: bytes | None) -> dict[str, dict[str, str]]:
    if content is None:
        return {}
    decisions = {}
    for decision in json.loads(content):
        path = decision["path"]
        if path in decisions:
            raise ValueError(f"multiple review decisions for {path}")
        if decision.get("disposition") not in DISPOSITIONS:
            raise ValueError(f"invalid disposition for {path}")
        for key in ("blob", "owner", "evidence", "reason"):
            if not decision.get(key):
                raise ValueError(f"missing {key} for {path}")
        decisions[path] = decision
    return decisions


def review_for_tree(
    root: Path, current: dict[str, str], review_file: Path | None
) -> dict[str, dict[str, str]]:
    if review_file is None:
        return {}
    content = review_file.read_bytes()
    decisions = read_review(content)
    if LEDGER in current:
        review_blob = (
            subprocess.run(
                ["git", "hash-object", "--no-filters", "--stdin"],
                input=content,
                check=True,
                capture_output=True,
                cwd=root,
            )
            .stdout.decode("ascii")
            .strip()
        )
        if review_blob == current[LEDGER]:
            decisions[LEDGER] = {
                "path": LEDGER,
                "disposition": "retain",
                "blob": review_blob,
                "owner": "Repository guidance owners (#698)",
                "evidence": "docs/acceptance/issue-698/README.md#reproduce-the-path-inventory",
                "reason": "The reviewed decisions match the ledger blob in the target tree.",
            }
    return decisions


def build_inventory(
    baseline: dict[str, str],
    current: dict[str, str],
    decisions: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    rows = []
    for path in sorted(baseline.keys() | current.keys()):
        previous = baseline.get(path, "")
        latest = current.get(path, "")
        owner, evidence = initial_owner(path)
        decision = decisions.get(path)
        row = {
            "path": path,
            "baseline_blob": previous,
            "current_blob": latest,
            "owner": owner,
            "evidence": evidence,
            "disposition": "needs_review",
        }
        if decision is not None:
            disposition = decision["disposition"]
            if decision["blob"] != (latest or previous):
                raise ValueError(f"stale review for {path}")
            if (disposition == "retain") != bool(latest):
                raise ValueError(f"review disagrees with tracked path state: {path}")
            if disposition == "migrate" and decision.get("replacement") not in current:
                raise ValueError(f"missing tracked replacement for {path}")
            row.update(decision)
        rows.append(row)

    unknown_decisions = decisions.keys() - (baseline.keys() | current.keys())
    if unknown_decisions:
        raise ValueError(
            f"review paths outside the inventory: {sorted(unknown_decisions)}"
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="Baseline commit or Git ref")
    parser.add_argument("--at", default="HEAD", help="Target commit or Git ref")
    parser.add_argument(
        "--review", type=Path, help="JSON array of exact-blob decisions"
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    base = git(root, "rev-parse", "--verify", f"{args.base}^{{commit}}").strip()
    at = git(root, "rev-parse", "--verify", f"{args.at}^{{commit}}").strip()
    baseline = tree(root, base)
    current = tree(root, at)
    rows = build_inventory(
        baseline, current, review_for_tree(root, current, args.review)
    )
    counts = Counter(row["disposition"] for row in rows)
    document = {
        "baseline": base,
        "target": at,
        "baseline_paths": len(baseline),
        "current_paths": len(current),
        "dispositions": dict(counts),
        "paths": rows,
    }
    args.output.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"{len(rows)} unique paths, {counts['needs_review']} pending, report {args.output}"
    )
    return int(args.require_complete and bool(counts["needs_review"]))


if __name__ == "__main__":
    raise SystemExit(main())
