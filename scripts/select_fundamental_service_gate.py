"""Select the full Fundamental Service gate for changes to its execution path."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


GUIDANCE_PATHS = frozenset({"AGENTS.md", "docs/README.md", "docs/backend-guideline.md"})


QUALIFICATION_RECOVERY_EVAL_PATHS = frozenset(
    {
        "docs/acceptance/issue-698/README.md",
        "docs/acceptance/issue-698/path-decisions.json",
        "docs/acceptance/issue-698/qualification-recovery-eval.json",
    }
)


def qualification_recovery_eval_only(paths: list[str]) -> bool:
    return bool(paths) and set(paths) <= QUALIFICATION_RECOVERY_EVAL_PATHS


def fundamental_service_changed(paths: list[str]) -> bool:
    if qualification_recovery_eval_only(paths):
        return False
    return not paths or any(
        path not in GUIDANCE_PATHS
        and not (path.startswith("docs/research-paper/") and path.endswith(".md"))
        for path in paths
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-output", type=Path, required=True)
    args = parser.parse_args()
    paths = [path for path in sys.stdin.read().split("\0") if path]
    value = str(fundamental_service_changed(paths)).lower()
    eval_only = str(qualification_recovery_eval_only(paths)).lower()
    with args.github_output.open("a", encoding="utf-8") as output:
        output.write(f"qualification_recovery_eval_only={eval_only}\n")
        output.write(f"fundamental_service={value}\n")
    print(f"Fundamental Service full gate selected: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
