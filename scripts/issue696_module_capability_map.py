#!/usr/bin/env python3
"""Build a reproducible Fundamental Service module/caller ownership map."""

from __future__ import annotations

import argparse
import json
import runpy
from pathlib import Path


def owner_for(module: str) -> str:
    if module.startswith("fundamental_service.release."):
        return "release"
    if module in {
        "fundamental_service.publication_codec",
        "fundamental_service.data_releases",
    }:
        return "release-compatibility-contracts"
    if module.startswith(
        ("fundamental_service.fiscal_", "fundamental_service.annual_")
    ):
        return "statements"
    if module.startswith(
        (
            "fundamental_service.automatic_mapping",
            "fundamental_service.equity_",
            "fundamental_service.award_",
        )
    ):
        return "accounting"
    if module.startswith(
        (
            "fundamental_service.source_",
            "fundamental_service.sec_",
            "fundamental_service.ingestion",
            "fundamental_service.arelle_",
        )
    ):
        return "source"
    if module.startswith(
        (
            "fundamental_service.valuation_",
            "fundamental_service.calculator",
            "fundamental_service.enterprise_",
            "fundamental_service.forecast_",
        )
    ):
        return "valuation"
    if module.startswith(
        (
            "fundamental_service.app",
            "fundamental_service.application",
            "fundamental_service.interface",
        )
    ):
        return "application/composition"
    return "shared-or-unclassified"


def build(repo: Path) -> dict[str, object]:
    package = repo / "fundamental-service" / "src" / "fundamental_service"
    guard = runpy.run_path(
        str(repo / "fundamental-service" / "scripts" / "architecture_guard.py")
    )
    modules, runtime_edges, type_edges, all_edges = guard["_graph"](package)
    paths = {
        guard["_module_name"](p, package): str(p.relative_to(repo))
        for p in package.rglob("*.py")
    }
    callers: dict[str, set[str]] = {module: set() for module in modules}
    for source, target in sorted(all_edges):
        callers.setdefault(target, set()).add(source)
    caller_paths = []
    release_module_names = (
        "fiscal_releases",
        "fiscal_release_runtime",
        "fiscal_release_recovery",
    )
    for path in sorted(
        [
            *(repo / "fundamental-service" / "src").rglob("*.py"),
            *(repo / "fundamental-service" / "scripts").rglob("*.py"),
        ]
    ):
        text = path.read_text(encoding="utf-8")
        if (
            "publication_codec" in text
            or any(name in text for name in release_module_names)
        ) and path.name not in {"publication_codec.py", *release_module_names}:
            caller_paths.append(str(path.relative_to(repo)))
    return {
        "protocol": "issue696-fundamental-module-capability-map-v1",
        "package_root": "fundamental-service/src/fundamental_service",
        "owner_classification_method": "Coarse package/path grouping for inventory only. Caller edges are resolved from the current AST graph. The selected release boundary is separately verified from implementation and production callers.",
        "modules": [
            {
                "module": module,
                "path": paths[module],
                "owner": owner_for(module),
                "callers": sorted(callers[module]),
            }
            for module in sorted(modules)
        ],
        "metrics": {
            "modules": len(modules),
            "edges": len(all_edges),
            "runtime_edges": len(runtime_edges),
            "type_only_edges": len(type_edges - runtime_edges),
            "runtime_scc_edges": len(
                guard["_cycle_edges"](
                    runtime_edges, guard["_components"](modules, runtime_edges)
                )
            ),
            "all_scc_edges": len(
                guard["_cycle_edges"](
                    all_edges, guard["_components"](modules, all_edges)
                )
            ),
        },
        "selected_boundary": {
            "from": [
                "fundamental_service.fiscal_releases",
                "fundamental_service.fiscal_release_runtime",
                "fundamental_service.fiscal_release_recovery",
            ],
            "to": [
                "fundamental_service.release.fiscal_releases",
                "fundamental_service.release.fiscal_release_runtime",
                "fundamental_service.release.fiscal_release_recovery",
            ],
            "owner": "release",
            "contracts_owner": "fundamental_service.fiscal_release_contracts remains the shared typed release-contract surface because statement readers and release runtime both consume it.",
            "allowed_dependency_direction": [
                "release runtime/service -> fiscal candidate and projection owners",
                "release runtime/service -> shared fiscal/data release contracts",
                "release runtime/service -> existing persistence/runtime adapters for this incremental slice",
            ],
            "forbidden_dependency_direction": [
                "release implementation -> root compatibility facade for its own moved module",
                "migrated production callers -> root compatibility facade where exact owner imports have moved",
            ],
            "compatibility_facades": [
                "fundamental_service.fiscal_releases",
                "fundamental_service.fiscal_release_runtime",
                "fundamental_service.fiscal_release_recovery",
            ],
            "moved_implementation_modules": [
                "fiscal_releases.py",
                "fiscal_release_runtime.py",
                "fiscal_release_recovery.py",
            ],
            "production_callers_moved": [
                "fundamental_service.fiscal_release_runner",
                "fundamental_service.release_runner",
                "fundamental_service.persistence_recovery",
            ],
            "caller_paths": caller_paths,
            "v76_pinned_compatibility_callers": ["fundamental_service.app"],
            "v76_pinned_caller_reason": "app.py is a V76 executing-source member and keeps its old import path through the compatibility facade. The moved release implementation modules are outside the V76 closure.",
            "graph_before": {
                "modules": 307,
                "edges": 2231,
                "runtime_edges": 2226,
                "all_cycle_edges": 0,
            },
            "graph_after": {
                "modules": 310,
                "edges": 2234,
                "runtime_edges": 2229,
                "all_cycle_edges": 0,
            },
            "release_suite_digest_before": "eafc1f0d59ced39da20573390dcaab1b65d85962fec8fdc15ff6d0d2f4eed370",
            "release_suite_digest_after": "582ba5cfec3f1736a9a31ccf4d33efb98f31c0c43d890fba4782b37bedabf777",
            "prior_slice": {
                "pr": 765,
                "merge_sha": "dfaea1c4feaee3bb3f456c31f453a95b5a720780",
                "moved_module": "fundamental_service.publication_codec",
                "target_owner": "fundamental_service.release",
            },
            "public_characterization": [
                "tests/test_fiscal_release_owner.py",
                "tests/test_fiscal_release_deadline_errors.py",
                "tests/test_fiscal_service_integration.py",
                "tests/test_fiscal_releases.py",
                "tests/test_published_statement_serving.py",
                "tests/test_persistence_recovery_trust.py",
                "tests/test_fiscal_runtime.py",
            ],
            "rollback": "restore the three implementation files and direct callers to their prior paths, remove release-package facades and boundary prohibitions, then restore the prior map/ledger blobs",
            "qualification": "The three moved fiscal release implementation files are outside V76's 92-source annual closure. Preserve app.py's pinned bytes. The global automatic release suite digest changes and requires fresh release trust identity.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repo", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = build(args.repo)
    args.output.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {"modules": len(payload["modules"]), "output": str(args.output)},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
