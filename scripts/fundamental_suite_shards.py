"""Plan Fundamental Service test shards and audit complete test receipts."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
from statistics import median
import sys


def make_plan(modules, weights, count):
    modules = sorted(set(modules))
    if not 1 <= count <= len(modules):
        raise ValueError("shard count must be between one and the number of modules")
    known = [weights[module] for module in modules if module in weights]
    default = median(known) if known else 1
    ordered = sorted(
        modules, key=lambda module: (-weights.get(module, default), module)
    )
    assignments = {shard: [] for shard in range(1, count + 1)}
    totals = dict.fromkeys(assignments, 0.0)
    for module in ordered:
        shard = min(
            totals, key=lambda index: (totals[index], len(assignments[index]), index)
        )
        assignments[shard].append(module)
        totals[shard] += weights.get(module, default)
    return {shard: sorted(assigned) for shard, assigned in assignments.items()}


def outcomes(receipt):
    if receipt["exit_status"]:
        raise ValueError(f"shard {receipt['shard']} has a nonzero pytest exit")
    nodes = receipt["collected"]
    if not nodes or len(set(nodes)) != len(nodes):
        raise ValueError("empty collection or duplicate collected node")

    by_node = {node: {} for node in nodes}
    for report in receipt["reports"]:
        node, phase, outcome = report["node"], report["phase"], report["outcome"]
        if node not in by_node or phase in by_node[node]:
            raise ValueError(f"unexpected or duplicate phase for {node}: {phase}")
        if outcome not in {"passed", "skipped"}:
            raise ValueError(f"{outcome} {phase} for {node}")
        by_node[node][phase] = (outcome, report["reason"])

    for node, phases in by_node.items():
        expected = {"setup", "teardown"}
        if phases.get("setup", (None,))[0] == "passed":
            expected.add("call")
        if phases.keys() != expected:
            raise ValueError(f"incomplete lifecycle for {node}: {sorted(phases)}")
    return by_node


def check_shards(plan, shards, serial=None, collection=None, *, expected_identity=None):
    seen_shards = set()
    combined = {}
    identity = (
        serial["identity"]
        if serial is not None
        else shards[0]["identity"]
        if shards
        else None
    )
    if expected_identity is not None and identity != expected_identity:
        raise ValueError("receipts do not match the current Actions run")
    for receipt in shards:
        shard = receipt["shard"]
        if shard not in plan or shard in seen_shards:
            raise ValueError(f"unexpected or duplicate shard: {shard}")
        if receipt["identity"] != identity:
            raise ValueError(f"shard {shard} has a different run identity")
        seen_shards.add(shard)
        current = outcomes(receipt)
        overlap = combined.keys() & current.keys()
        if overlap:
            raise ValueError(f"duplicate collected node across shards: {min(overlap)}")
        unexpected = {node.partition("::")[0] for node in current} - set(plan[shard])
        if unexpected:
            raise ValueError(
                f"shard {shard} collected modules outside its assignment: {sorted(unexpected)}"
            )
        combined.update(current)

    if missing := plan.keys() - seen_shards:
        raise ValueError(f"missing shards: {sorted(missing)}")
    if collection is not None:
        if collection["identity"] != identity or collection["exit_status"]:
            raise ValueError(
                "independent collection has a different run identity or failed"
            )
        compare_nodes(combined, collection["collected"])
    if serial is not None:
        expected = outcomes(serial)
        compare_nodes(combined, expected)
        for node, phases in expected.items():
            if phases != combined[node]:
                raise ValueError(f"different phase outcome or reason for {node}")
    return len(combined)


def compare_nodes(combined, expected):
    expected_nodes = set(expected)
    if len(expected_nodes) != len(expected):
        raise ValueError("duplicate node in independent collection")
    if combined.keys() != expected_nodes:
        raise ValueError(
            f"missing {len(expected_nodes - combined.keys())} node(s), "
            f"unexpected {len(combined.keys() - expected_nodes)} node(s)"
        )


def profile(receipt):
    outcomes(receipt)
    by_module = defaultdict(float)
    by_phase = Counter()
    for report in receipt["reports"]:
        module = report["node"].partition("::")[0]
        by_module[module] += report["seconds"]
        by_phase[report["phase"]] += report["seconds"]
    return {
        "identity": receipt["identity"],
        "seconds": receipt["seconds"],
        "collection_seconds": receipt["collection_seconds"],
        "phase_seconds": {
            phase: round(seconds, 3) for phase, seconds in by_phase.items()
        },
        "module_seconds": {
            module: round(seconds, 3) for module, seconds in sorted(by_module.items())
        },
    }


def check_workflow_results(
    event, scope, shard, boundary, serial, *, verified_push=False
):
    if verified_push and event != "push":
        raise ValueError("only a push may reuse verified PR evidence")
    actual = (scope, shard, boundary, serial)
    if event == "pull_request":
        expected = ("success", "success", "success", "skipped")
    elif event in {"push", "schedule", "workflow_dispatch"}:
        expected = (
            "success",
            "skipped",
            "skipped",
            "skipped" if verified_push else "success",
        )
    else:
        raise ValueError(f"unexpected workflow event: {event}")
    if actual != expected:
        names = ("scope", "shards", "caller and collection", "serial")
        incomplete = [
            f"{name}={found} (expected {required})"
            for name, found, required in zip(names, actual, expected, strict=True)
            if found != required
        ]
        raise ValueError(f"incomplete {event} verification: {', '.join(incomplete)}")


def read_json(path):
    return path.read_text(encoding="utf-8") if path is not None else sys.stdin.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    planning = commands.add_parser("plan")
    planning.add_argument("--profile", type=Path, required=True)
    planning.add_argument("--shards", type=int, required=True)
    profiling = commands.add_parser("profile")
    profiling.add_argument("receipt", type=Path)
    audit = commands.add_parser("audit")
    audit.add_argument("--matrix", type=Path)
    audit.add_argument("--receipts", type=Path, required=True)
    audit.add_argument("--serial", type=Path)
    audit.add_argument("--collection", type=Path)
    gate = commands.add_parser("gate")
    for field in ("event", "scope", "shard", "boundary", "serial"):
        gate.add_argument(field)
    gate.add_argument("--verified-push", choices=("true", "false"), default="false")
    args = parser.parse_args()

    try:
        if args.command == "plan":
            root = Path("fundamental-service")
            tests = root / "tests"
            modules = [
                path.relative_to(root).as_posix()
                for pattern in ("test_*.py", "*_test.py")
                for path in tests.rglob(pattern)
            ]
            weights = json.loads(read_json(args.profile))["module_seconds"]
            plan = make_plan(modules, weights, args.shards)
            matrix = [
                {"shard": index, "modules": modules} for index, modules in plan.items()
            ]
            print(json.dumps({"include": matrix}, separators=(",", ":")))
        elif args.command == "profile":
            print(json.dumps(profile(json.loads(read_json(args.receipt))), indent=2))
        elif args.command == "gate":
            check_workflow_results(
                args.event,
                args.scope,
                args.shard,
                args.boundary,
                args.serial,
                verified_push=args.verified_push == "true",
            )
        else:
            matrix = json.loads(read_json(args.matrix))["include"]
            plan = {row["shard"]: row["modules"] for row in matrix}
            serial = json.loads(read_json(args.serial)) if args.serial else None
            shards = [
                json.loads(read_json(path))
                for path in sorted(args.receipts.glob("fundamental-shard-*.json"))
            ]
            collection = (
                json.loads(read_json(args.collection)) if args.collection else None
            )
            identity = [
                os.getenv(name)
                for name in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")
            ]
            if os.getenv("GITHUB_ACTIONS") == "true" and not all(identity):
                raise ValueError("current Actions run identity is incomplete")
            count = check_shards(
                plan,
                shards,
                serial,
                collection,
                expected_identity=identity if all(identity) else None,
            )
            print(f"Audited {count} pytest nodes across {len(shards)} shards")
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(1, f"Fundamental Service suite evidence refused: {error}\n")


if __name__ == "__main__":
    main()
