"""Select the full Fundamental Service gate for changes to its execution path."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


SERVICE_PATH_PREFIXES = (
    "fundamental-service/",
    "finance-agent-core/src/shared/internal_services/",
    "compose/verification/docker-compose.issue280-operations.yml",
    "compose/verification/docker-compose.parser-actions.yml",
)
SERVICE_CONTRACT_PATHS = {
    ".github/workflows/monorepo-contract-gates.yml",
    "contracts/openapi.json",
    "scripts/generate-contracts.sh",
}


def fundamental_service_changed(paths: list[str]) -> bool:
    return any(
        path in SERVICE_CONTRACT_PATHS
        or any(path.startswith(prefix) for prefix in SERVICE_PATH_PREFIXES)
        for path in paths
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-output", type=Path, required=True)
    args = parser.parse_args()
    paths = [line.strip() for line in sys.stdin if line.strip()]
    value = str(fundamental_service_changed(paths)).lower()
    with args.github_output.open("a", encoding="utf-8") as output:
        output.write(f"fundamental_service={value}\n")
    print(f"Fundamental Service full gate selected: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
