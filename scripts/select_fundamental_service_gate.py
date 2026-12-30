"""Select the full Fundamental Service gate for changes to its execution path."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


GUIDANCE_PATHS = frozenset({"AGENTS.md", "docs/README.md", "docs/backend-guideline.md"})


def fundamental_service_changed(paths: list[str]) -> bool:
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
    with args.github_output.open("a", encoding="utf-8") as output:
        output.write(f"fundamental_service={value}\n")
    print(f"Fundamental Service full gate selected: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
