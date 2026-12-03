"""Refuse shared writable Compose volumes before an isolated acceptance start.

Pass resolved Compose JSON on stdin. This stricter isolated-runtime profile does
not authorize shared storage; intentionally shared stacks use their own policy.
"""

from __future__ import annotations

import argparse
import json
import sys


def check(config: dict[str, object], project: str) -> list[str]:
    errors = []
    if config.get("name") != project:
        errors.append("resolved Compose project differs from the requested project")
    services = config.get("services")
    volumes = config.get("volumes", {})
    if not isinstance(services, dict) or not isinstance(volumes, dict):
        return ["resolved Compose services or volumes are invalid"]
    for service_name, service in services.items():
        if not isinstance(service, dict):
            errors.append(f"service {service_name} is invalid")
            continue
        mounts = service.get("volumes", [])
        if not isinstance(mounts, list):
            errors.append(f"service {service_name} mounts are invalid")
            continue
        for mount in mounts:
            if not isinstance(mount, dict):
                errors.append(
                    f"service {service_name} requires normalized mount declarations"
                )
                continue
            if mount.get("type") != "volume" or mount.get("read_only") is True:
                continue
            source = mount.get("source")
            declared = volumes.get(source) if isinstance(source, str) else None
            if not isinstance(declared, dict):
                errors.append(
                    f"service {service_name} has an anonymous or unresolved writable volume"
                )
                continue
            if (
                declared.get("external") is True
                or declared.get("name") != f"{project}_{source}"
            ):
                errors.append(
                    f"service {service_name} writable volume {source} is not isolated to this Compose project"
                )
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    config = json.load(sys.stdin)
    if not isinstance(config, dict):
        raise SystemExit("resolved Compose configuration must be an object")
    errors = check(config, args.project)
    if errors:
        print("isolated storage: REFUSED: " + "; ".join(errors), file=sys.stderr)
        raise SystemExit(2)
    print("isolated storage: PASS; named writable volumes are project-scoped")


if __name__ == "__main__":
    main()
