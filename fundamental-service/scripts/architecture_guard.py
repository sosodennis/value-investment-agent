"""Check the Fundamental Service import graph against its reviewed edge baseline."""

from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


def _module_name(path: Path, package_root: Path) -> str:
    relative = path.relative_to(package_root).with_suffix("")
    if relative.as_posix() == "__init__":
        return "fundamental_service"
    parts = relative.parts[:-1] if relative.name == "__init__" else relative.parts
    return "fundamental_service." + ".".join(parts)


def _imports(path: Path, module: str) -> tuple[set[str], set[str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    package = (
        module.split(".") if path.name == "__init__.py" else module.split(".")[:-1]
    )
    type_only_nodes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and (
            (isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING")
            or (
                isinstance(node.test, ast.Attribute)
                and node.test.attr == "TYPE_CHECKING"
            )
        ):
            for statement in node.body:
                type_only_nodes.update(id(child) for child in ast.walk(statement))

    runtime_names: set[str] = set()
    type_only_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - node.level + 1]
                prefix = ".".join([*base, node.module] if node.module else base)
            else:
                prefix = node.module or ""
            names = {prefix}
            names.update(
                f"{prefix}.{alias.name}" for alias in node.names if alias.name != "*"
            )
        else:
            continue
        if id(node) in type_only_nodes:
            type_only_names.update(names)
        else:
            runtime_names.update(names)
    return runtime_names, type_only_names


def _graph(
    package_root: Path,
) -> tuple[
    set[str],
    set[tuple[str, str]],
    set[tuple[str, str]],
    set[tuple[str, str]],
]:
    files = sorted(package_root.rglob("*.py"))
    modules = {_module_name(path, package_root): path for path in files}
    names = set(modules)
    runtime_edges: set[tuple[str, str]] = set()
    type_only_edges: set[tuple[str, str]] = set()
    for source, path in modules.items():
        runtime_names, type_only_names = _imports(path, source)
        for imported in runtime_names | type_only_names:
            targets = [
                target
                for target in names
                if imported == target or imported.startswith(target + ".")
            ]
            if targets:
                edge = (source, max(targets, key=len))
                if imported in type_only_names:
                    type_only_edges.add(edge)
                if imported in runtime_names:
                    runtime_edges.add(edge)
    return names, runtime_edges, type_only_edges, runtime_edges | type_only_edges


def _components(modules: set[str], edges: set[tuple[str, str]]) -> list[set[str]]:
    adjacency: dict[str, set[str]] = {module: set() for module in modules}
    for source, target in edges:
        adjacency[source].add(target)

    next_index = 0
    indexes: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    active: set[str] = set()
    components: list[set[str]] = []

    def visit(module: str) -> None:
        nonlocal next_index
        indexes[module] = lowlinks[module] = next_index
        next_index += 1
        stack.append(module)
        active.add(module)
        for target in adjacency[module]:
            if target not in indexes:
                visit(target)
                lowlinks[module] = min(lowlinks[module], lowlinks[target])
            elif target in active:
                lowlinks[module] = min(lowlinks[module], indexes[target])
        if lowlinks[module] == indexes[module]:
            component: set[str] = set()
            while True:
                target = stack.pop()
                active.remove(target)
                component.add(target)
                if target == module:
                    break
            if len(component) > 1 or module in adjacency[module]:
                components.append(component)

    for module in sorted(modules):
        if module not in indexes:
            visit(module)
    return components


def _cycle_edges(
    edges: set[tuple[str, str]], components: list[set[str]]
) -> set[tuple[str, str]]:
    owner = {
        module: index
        for index, component in enumerate(components)
        for module in component
    }
    return {
        edge
        for edge in edges
        if edge[0] in owner and owner.get(edge[1]) == owner[edge[0]]
    }


def _load_contract(path: Path) -> dict[str, Any]:
    contract = json.loads(path.read_text(encoding="utf-8"))
    if contract.get("schema_version") != 1:
        raise ValueError("unsupported architecture import contract version")
    return contract


def check(
    package_root: Path, contract_path: Path
) -> tuple[list[str], dict[str, object]]:
    modules, runtime_edges, type_only_edges, all_edges = _graph(package_root)
    components = _components(modules, all_edges)
    runtime_components = _components(modules, runtime_edges)
    type_only_components = _components(modules, type_only_edges)
    cycles = _cycle_edges(all_edges, components)
    contract = _load_contract(contract_path)
    failures = []
    expected_cycles = set()
    for item in contract["active_legacy_cycle_edges"]:
        edge = (item["source"], item["target"])
        label = f"{edge[0]} -> {edge[1]}"
        if edge in expected_cycles:
            failures.append(f"duplicate legacy cycle edge: {label}")
        expected_cycles.add(edge)
        if not item.get("issue") or any(
            not item.get(field, "").strip()
            for field in ("source_owner", "target_owner", "removal_condition")
        ):
            failures.append(f"unowned legacy cycle edge: {label}")
        if edge in cycles:
            context = "type-checking-only"
            if edge in runtime_edges:
                context = (
                    "runtime-and-type-checking"
                    if edge in type_only_edges
                    else "runtime"
                )
            if item.get("cycle_edge_context") != context:
                failures.append(
                    f"legacy cycle edge context changed to {context}: {label}"
                )
    if cycles != expected_cycles:
        for source, target in sorted(cycles - expected_cycles):
            failures.append(f"new cyclic import edge: {source} -> {target}")
        for source, target in sorted(expected_cycles - cycles):
            failures.append(f"stale legacy cycle edge: {source} -> {target}")

    for rule in contract.get("forbidden_edges", []):
        edge = (rule["source"], rule["target"])
        if edge in all_edges:
            failures.append(f"forbidden import edge: {edge[0]} -> {edge[1]}")

    for boundary in contract.get("capability_api_boundaries", []):
        api_value = boundary["public_api"]
        public_apis = {api_value} if isinstance(api_value, str) else set(api_value)
        api_label = ", ".join(sorted(public_apis))
        implementation_modules = set(boundary["implementation_modules"]) - public_apis
        external_callers = set(boundary["external_callers"])
        removed_modules = set(boundary.get("removed_modules", []))
        compatibility_facades = set(boundary.get("compatibility_facades", []))
        if compatibility_facades:
            failures.append(
                f"{boundary['name']} boundary declares prohibited compatibility "
                f"facades: {', '.join(sorted(compatibility_facades))}"
            )
        for source, target in sorted(all_edges):
            if source in external_callers and target in implementation_modules:
                failures.append(
                    f"{boundary['name']} caller bypasses capability API {api_label}: "
                    f"{source} -> {target}"
                )
        if removed_modules:
            for path in sorted(package_root.rglob("*.py")):
                source = _module_name(path, package_root)
                runtime_names, type_only_names = _imports(path, source)
                for imported in sorted(runtime_names | type_only_names):
                    removed = next(
                        (
                            module
                            for module in sorted(removed_modules)
                            if imported == module or imported.startswith(module + ".")
                        ),
                        None,
                    )
                    if removed is not None:
                        failures.append(
                            f"{boundary['name']} caller imports removed module "
                            f"{removed}: {source}"
                        )

    fan_in = Counter(target for _, target in all_edges)
    fan_out = Counter(source for source, _ in all_edges)
    metrics = {
        "modules": len(modules),
        "edges": len(all_edges),
        "runtime_edges": len(runtime_edges),
        "type_only_edges": len(type_only_edges - runtime_edges),
        "cyclic_components": len(components),
        "cyclic_modules": sum(map(len, components)),
        "cyclic_edges": len(cycles),
        "runtime_cyclic_edges": len(_cycle_edges(runtime_edges, runtime_components)),
        "type_checking_only_cyclic_edges": len(cycles - runtime_edges),
        "cycle_edges_with_both_contexts": len(cycles & runtime_edges & type_only_edges),
        "runtime_cyclic_components": len(runtime_components),
        "runtime_cyclic_modules": sum(map(len, runtime_components)),
        "type_only_cyclic_components": len(type_only_components),
        "type_only_cyclic_modules": sum(map(len, type_only_components)),
        "legacy_cycle_edges": len(expected_cycles),
        "forbidden_edge_rules": len(contract.get("forbidden_edges", [])),
        "capability_api_boundaries": len(contract.get("capability_api_boundaries", [])),
        "removed_import_rules": sum(
            len(item.get("removed_modules", []))
            for item in contract.get("capability_api_boundaries", [])
        ),
        "top_fan_in": fan_in.most_common(10),
        "top_fan_out": fan_out.most_common(10),
    }
    return failures, metrics


def _self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory(
        prefix="fundamental-architecture-guard-"
    ) as temporary:
        root = Path(temporary)
        package = root / "src/fundamental_service"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        left = package / "left.py"
        right = package / "right.py"
        left.write_text("import fundamental_service.right\n", encoding="utf-8")
        right.write_text("value = 1\n", encoding="utf-8")
        contract_path = root / "architecture-import-contract.json"
        contract = {
            "schema_version": 1,
            "active_legacy_cycle_edges": [],
            "forbidden_edges": [
                {
                    "source": "fundamental_service.left",
                    "target": "fundamental_service.forbidden",
                }
            ],
        }
        contract_path.write_text(json.dumps(contract), encoding="utf-8")
        failures, _ = check(package, contract_path)
        assert not failures, failures

        right.write_text("from . import left\n", encoding="utf-8")
        failures, _ = check(package, contract_path)
        assert any("new cyclic import edge" in item for item in failures), failures

        right.write_text("value = 1\n", encoding="utf-8")
        contract["active_legacy_cycle_edges"] = [
            {
                "source": "fundamental_service.left",
                "target": "fundamental_service.right",
            }
        ]
        contract_path.write_text(json.dumps(contract), encoding="utf-8")
        failures, _ = check(package, contract_path)
        assert any("stale legacy cycle edge" in item for item in failures), failures
        assert any("unowned legacy cycle edge" in item for item in failures), failures

        contract["active_legacy_cycle_edges"] = []
        contract["forbidden_edges"] = [
            {
                "source": "fundamental_service.left",
                "target": "fundamental_service.right",
            }
        ]
        contract_path.write_text(json.dumps(contract), encoding="utf-8")
        failures, _ = check(package, contract_path)
        assert any("forbidden import edge" in item for item in failures), failures

    repository_root = Path(__file__).resolve().parents[2]
    workflow_path = repository_root / ".github/workflows/monorepo-contract-gates.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    job_marker = "  fundamental-architecture-gate:\n"
    assert workflow.startswith("name:") and "on:\n  pull_request:\n" in workflow
    assert workflow.count(job_marker) == 1
    job = workflow.split(job_marker, maxsplit=1)[1]
    boundary = re.search(r"\n  [a-z0-9-]+:\n", job)
    assert boundary is not None
    job = job[: boundary.start()]
    assert "if:" not in job
    assert (
        "python3 fundamental-service/scripts/architecture_guard.py --self-test" in job
    )
    assert "python3 fundamental-service/scripts/architecture_guard.py" in job


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "src/fundamental_service",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "architecture-import-contract.json",
    )
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        print("Fundamental Service architecture guard self-test passed.")
        return 0
    failures, metrics = check(args.root, args.contract)
    print(json.dumps(metrics, sort_keys=True))
    if failures:
        for failure in failures:
            print(failure)
        return 1
    print("Fundamental Service architecture guard passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
