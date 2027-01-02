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
    for path in sorted(
        [
            *(repo / "fundamental-service" / "src").rglob("*.py"),
            *(repo / "fundamental-service" / "scripts").rglob("*.py"),
        ]
    ):
        text = path.read_text(encoding="utf-8")
        if "publication_codec" in text and path.name != "publication_codec.py":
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
            "from": "fundamental_service.publication_codec",
            "to": "fundamental_service.release.publication_codec",
            "owner": "release",
            "compatibility_facade": "fundamental_service.publication_codec",
            "production_callers": sorted(
                callers.get("fundamental_service.release.publication_codec", set())
            ),
            "caller_paths": caller_paths,
            "v76_pinned_compatibility_callers": [
                "fundamental_service.app",
                "fundamental_service.automatic_data_release",
                "fundamental_service.metadata",
            ],
            "v76_pinned_caller_reason": "These three source files are in the V76 executing-source closure and remain on the original compatibility import path in this slice. Their bytes are unchanged, and the compatibility module delegates to the release-owned implementation.",
            "graph_before": {
                "modules": 305,
                "edges": 2230,
                "runtime_edges": 2225,
                "all_cycle_edges": 0,
            },
            "graph_after": {
                "modules": 307,
                "edges": 2231,
                "runtime_edges": 2226,
                "all_cycle_edges": 0,
            },
            "direct_caller_edges_moved": [
                "fundamental_service.application.service",
                "fundamental_service.fiscal_published",
                "fundamental_service.fiscal_release_recovery",
                "fundamental_service.fiscal_releases",
                "fundamental_service.persistence_recovery",
                "fundamental_service.release_runner",
            ],
            "implementation_dependencies_moved": [
                "fundamental_service.data_releases",
                "fundamental_service.fiscal_release_contracts",
                "fundamental_service.serialization",
            ],
            "release_suite_digest_before": "49650b536c50b049f29cbf8a1f79a8a476a6597a0f0cdc4072e1c3c012356cb8",
            "release_suite_digest_after": "eafc1f0d59ced39da20573390dcaab1b65d85962fec8fdc15ff6d0d2f4eed370",
            "public_characterization": [
                "tests/test_fiscal_releases.py",
                "tests/test_published_statement_serving.py",
                "tests/test_persistence_recovery_trust.py",
                "tests/test_publication_codec_owner.py",
            ],
            "rollback": "restore direct imports and remove release/publication_codec.py and its facade prohibition before merge",
            "qualification": "V76 annual executing closure unchanged because publication_codec.py is not a pinned executing source; release suite digest changes and requires fresh release trust identity",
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
