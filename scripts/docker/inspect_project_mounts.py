#!/usr/bin/env python3
"""Read-only actual-mount inventory for one explicit Compose project."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone

CONTAINER_FORMAT = (
    '{"id":{{json .Id}},"state":{{json .State.Status}},'
    '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
    '"service":{{json (index .Config.Labels "com.docker.compose.service")}},'
    '"mounts":{{json .Mounts}}}'
)
INFO_FORMAT = '{"id":{{json .ID}},"server_version":{{json .ServerVersion}}}'
ID_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
LIMITATIONS = [
    "Non-atomic observation; references may change during or after the scan.",
    "Not deletion authorization; ownership and disposability are not established.",
    "Only mounts of observed target containers identify resources; detached volumes "
    "and removed containers cannot be attributed to this project.",
    "Bind references match exact source strings; nested paths and aliases are not resolved.",
]


@dataclass(frozen=True)
class Mount:
    type: str
    source: str
    target: str
    read_write: bool


@dataclass(frozen=True)
class Container:
    id: str
    state: str
    project: str | None
    service: str | None
    mounts: tuple[Mount, ...]


def required_text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("missing or invalid required text")
    return value


def parse_container(raw: dict) -> Container:
    identity = required_text(raw["id"])
    if not ID_PATTERN.fullmatch(identity):
        raise ValueError("invalid container identity")
    labels = [raw["project"], raw["service"]]
    if any(value is not None and not isinstance(value, str) for value in labels):
        raise ValueError("invalid Compose identity")
    if not isinstance(raw["mounts"], list):
        raise ValueError("missing mount list")
    mounts = []
    for mount in raw["mounts"]:
        kind = required_text(mount["Type"])
        # Other mount kinds have no supported persistent-resource identity here.
        if kind not in {"volume", "bind", "tmpfs"}:
            raise ValueError("unsupported mount type")
        source = (
            ""
            if kind == "tmpfs"
            else required_text(mount["Name"] if kind == "volume" else mount["Source"])
        )
        target = required_text(mount["Destination"])
        if not isinstance(mount["RW"], bool):
            raise ValueError("invalid mount access mode")
        mounts.append(Mount(kind, source, target, mount["RW"]))
    return Container(
        identity,
        required_text(raw["state"]),
        labels[0] or None,
        labels[1] or None,
        tuple(mounts),
    )


class Docker:
    def __init__(self):
        self.prefix = ["docker"]
        self.errors: list[dict] = []

    def error(self, operation: str, reason: str) -> None:
        self.errors.append({"operation": operation, "reason": reason})

    def query(self, operation: str, *arguments: str) -> str | None:
        try:
            result = subprocess.run(
                [*self.prefix, *arguments],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired):
            self.error(operation, "Docker unavailable or query exceeded 30 seconds")
            return None
        if result.returncode:
            # Raw Docker diagnostics can contain credentials or arbitrary daemon data.
            self.error(
                operation,
                f"Docker command failed (exit {result.returncode}); "
                "raw diagnostics suppressed",
            )
            return None
        return result.stdout.strip()

    def info(self) -> dict | None:
        output = self.query("daemon_identity", "info", "--format", INFO_FORMAT)
        if output is None:
            return None
        try:
            raw = json.loads(output)
            return {
                "daemon_id": required_text(raw["id"]),
                "server_version": required_text(raw["server_version"]),
            }
        except (ValueError, KeyError, TypeError):
            self.error("daemon_identity", "missing or malformed daemon identity")
            return None

    def container_ids(self) -> list[str] | None:
        output = self.query("container_list", "ps", "--all", "--no-trunc", "--quiet")
        if output is None:
            return None
        ids = output.splitlines()
        if len(set(ids)) != len(ids) or any(not ID_PATTERN.fullmatch(i) for i in ids):
            self.error("container_list", "invalid or duplicate container identity")
            return None
        return sorted(ids)

    def containers(self, ids: list[str]) -> list[Container]:
        containers = []
        for start in range(0, len(ids), 100):
            requested = ids[start : start + 100]
            output = self.query(
                "container_inspect",
                "container",
                "inspect",
                "--format",
                CONTAINER_FORMAT,
                *requested,
            )
            if output is None:
                continue
            seen = set()
            for line in output.splitlines():
                try:
                    container = parse_container(json.loads(line))
                    if container.id not in requested or container.id in seen:
                        raise ValueError("unexpected or duplicate container identity")
                    seen.add(container.id)
                    containers.append(container)
                except (ValueError, KeyError, TypeError):
                    self.error(
                        "container_inspect",
                        "malformed, unsupported, or unexpected container/mount record",
                    )
            if seen != set(requested):
                self.error(
                    "container_inspect",
                    "missing requested container records; "
                    "a container may have disappeared",
                )
        return containers


def inventory(containers: list[Container], project: str) -> dict:
    targets = sorted(c.id for c in containers if c.project == project)
    keys = {
        (m.type, m.source)
        for c in containers
        if c.id in targets
        for m in c.mounts
        if m.type in {"volume", "bind"}
    }
    resources, findings = [], []
    relevant = set(targets)
    for kind, source in sorted(keys):
        references = []
        external = False
        for container in sorted(containers, key=lambda c: c.id):
            for mount in container.mounts:
                if (mount.type, mount.source) != (kind, source):
                    continue
                relevant.add(container.id)
                references.append(
                    {
                        "container_id": container.id,
                        "target": mount.target,
                        "read_write": mount.read_write,
                    }
                )
                external |= container.project != project
        references.sort(key=lambda r: (r["container_id"], r["target"], r["read_write"]))
        resource = {
            "type": kind,
            "source": source,
            "ownership": "unknown",
            "references": references,
        }
        if kind == "volume":
            resource["allocation_kind"] = "unknown"
        resources.append(resource)
        if external:
            findings.append(
                {
                    "type": "reference_outside_target_project",
                    "resource_type": kind,
                    "source": source,
                }
            )
    return {
        "target_container_ids": targets,
        "resources": resources,
        "findings": findings,
        "containers": [
            {"id": c.id, "state": c.state, "project": c.project, "service": c.service}
            for c in sorted(containers, key=lambda c: c.id)
            if c.id in relevant
        ],
    }


def observe(project: str) -> dict:
    started = datetime.now(timezone.utc).isoformat()
    docker = Docker()
    context = docker.query("context_identity", "context", "show")
    if context is not None and not context:
        docker.error("context_identity", "missing Docker context identity")
        context = None
    host_override = bool(os.environ.get("DOCKER_HOST")) and not os.environ.get(
        "DOCKER_CONTEXT"
    )
    if context and not host_override:
        docker.prefix.extend(["--context", context])
    runtime = {
        "context": context,
        "host_override": host_override,
        "daemon_id": None,
        "server_version": None,
    }
    before = docker.info()
    if before:
        runtime.update(before)
    ids = docker.container_ids()
    containers = docker.containers(ids) if ids is not None else []
    after_ids = docker.container_ids()
    if ids is not None and after_ids is not None and ids != after_ids:
        docker.error(
            "container_list", "container identities changed during observation"
        )
    after = docker.info()
    if before is not None and after is not None and before != after:
        docker.error("daemon_identity", "daemon identity changed during observation")
    report = inventory(containers, project)
    status = (
        "incomplete"
        if docker.errors
        else "complete"
        if report["target_container_ids"]
        else "no_target_containers"
    )
    return {
        "schema_version": 1,
        "project": project,
        "status": status,
        "observation": {
            "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
        },
        "runtime": runtime,
        **report,
        "errors": docker.errors,
        "limitations": LIMITATIONS,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="Exact Compose project name")
    arguments = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", arguments.project):
        parser.error("project must be a lowercase Compose project name")
    report = observe(arguments.project)
    print(json.dumps(report, indent=2, sort_keys=True))
    print(
        f"{report['status']}: {len(report['target_container_ids'])} target containers, "
        f"{len(report['resources'])} resources, {len(report['errors'])} query errors; "
        "read-only, not deletion authorization",
        file=sys.stderr,
    )
    return {"complete": 0, "incomplete": 1, "no_target_containers": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
