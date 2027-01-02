#!/usr/bin/env python3
"""Build a reproducible Fundamental Service module/caller ownership map."""

from __future__ import annotations

import argparse
import json
import runpy
from pathlib import Path


def owner_for(module: str) -> str:
    if module == "fundamental_service.capabilities":
        return "capability-namespace"
    if module.startswith("fundamental_service.capabilities.source"):
        return "source"
    if module in {
        "fundamental_service.public_source_catalog",
        "fundamental_service.source_capture",
    }:
        return "source-compatibility-facade"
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
    return {
        "protocol": "issue696-fundamental-module-capability-map-v1",
        "package_root": "fundamental-service/src/fundamental_service",
        "owner_classification_method": "Coarse package/path grouping for inventory only. Caller edges are resolved from the current AST graph. Each selected boundary is separately verified from implementation and production callers.",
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
        "completed_boundaries": [
            {
                "pr": 765,
                "merge_sha": "dfaea1c4feaee3bb3f456c31f453a95b5a720780",
                "owner": "release",
                "moved_implementation_modules": [
                    "fundamental_service.publication_codec",
                ],
                "production_callers_moved": [
                    "fundamental_service.application.service",
                    "fundamental_service.fiscal_published",
                    "fundamental_service.fiscal_release_recovery",
                    "fundamental_service.fiscal_releases",
                    "fundamental_service.persistence_recovery",
                    "fundamental_service.release_runner",
                ],
                "qualification": "V76's pinned app.py remains a compatibility caller. The moved implementation module is outside its 92-source closure.",
            },
            {
                "pr": 766,
                "merge_sha": "b862939bd0111cd0194362d5ae62270e0c995f16",
                "owner": "release",
                "moved_implementation_modules": [
                    "fundamental_service.fiscal_releases",
                    "fundamental_service.fiscal_release_runtime",
                    "fundamental_service.fiscal_release_recovery",
                ],
                "production_callers_moved": [
                    "fundamental_service.fiscal_release_runner",
                    "fundamental_service.persistence_recovery",
                    "fundamental_service.release_runner",
                ],
                "qualification": "V76's pinned app.py remains a compatibility caller. The moved implementation modules are outside its 92-source closure.",
            },
        ],
        "selected_boundary": {
            "from": [
                "fundamental_service.source_capture",
                "fundamental_service.public_source_catalog",
            ],
            "to": [
                "fundamental_service.capabilities.source.source_capture",
                "fundamental_service.capabilities.source.public_source_catalog",
            ],
            "owner": "source",
            "public_facade": "fundamental_service.capabilities.source.api",
            "allowed_dependency_direction": [
                "source capability internals -> other source-owned modules and stable shared contracts",
                "source and application callers -> fundamental_service.capabilities.source.api",
                "source capability API -> its source-owned registration and capture implementations",
            ],
            "forbidden_dependency_direction": [
                "source capability implementations -> root compatibility facades",
                "production callers -> root compatibility facades after migration",
                "cross-capability callers -> private source implementation modules instead of the source API",
            ],
            "compatibility_facades": [
                "fundamental_service.source_capture",
                "fundamental_service.public_source_catalog",
            ],
            "moved_implementation_modules": [
                "source_capture.py",
                "public_source_catalog.py",
            ],
            "module_map_row_delta_from_baseline": {
                "existing_rows_changed": 10,
                "rows_added": 5,
                "rows_removed": 0,
                "changed_production_caller_rows": 4,
            },
            "production_callers_moved": [
                "fundamental_service.public_acquisition",
                "fundamental_service.public_source",
                "fundamental_service.quote_capture",
                "fundamental_service.governance",
            ],
            "production_import_edges_moved": [
                "fundamental_service.public_acquisition -> fundamental_service.capabilities.source.api",
                "fundamental_service.public_source -> fundamental_service.capabilities.source.api",
                "fundamental_service.quote_capture -> fundamental_service.capabilities.source.api",
                "fundamental_service.governance -> fundamental_service.capabilities.source.api",
            ],
            "implementation_import_edges_moved": [
                "fundamental_service.capabilities.source.api -> fundamental_service.capabilities.source.source_capture",
                "fundamental_service.capabilities.source.api -> fundamental_service.capabilities.source.public_source_catalog",
                "fundamental_service.capabilities.source.public_source_catalog -> fundamental_service.capabilities.source.source_capture",
            ],
            "public_path": "typed PreparationRunner service path -> PublicSourceAcquisition and PublicSourceAdapter -> capabilities.source.api -> capture profiles and source registration catalog",
            "v76_membership": {
                "manifest": "docs/acceptance/issue-500-evidence/retained-execution-v76/official/qualification-executing-sources.json",
                "moved_implementation_files": "none of source_capture.py or public_source_catalog.py are members",
                "pinned_unchanged_caller": "fundamental-service/src/fundamental_service/source_acquisition.py",
                "successor_required": False,
            },
            "graph_before": {
                "modules": 310,
                "edges": 2234,
                "runtime_edges": 2229,
                "all_cycle_edges": 0,
            },
            "graph_after": {
                "modules": len(modules),
                "edges": len(all_edges),
                "runtime_edges": len(runtime_edges),
                "all_cycle_edges": len(
                    guard["_cycle_edges"](
                        all_edges, guard["_components"](modules, all_edges)
                    )
                ),
            },
            "openapi_digest_before": "7567f54a266c367816539d11487814b7ddb292519deff998bd6b0426c0183f4a",
            "openapi_digest_after": "7567f54a266c367816539d11487814b7ddb292519deff998bd6b0426c0183f4a",
            "release_suite_digest_before": "582ba5cfec3f1736a9a31ccf4d33efb98f31c0c43d890fba4782b37bedabf777",
            "release_suite_digest_after": "8f54c21a5497593fe24415db4d317e4ddf71b903574e1162f9365f4a9f3169e7",
            "compatibility": "Source dataclasses, profile implementations, registration objects and public catalog function retain their existing class/object identity through root facades. No HTTP or OpenAPI contract is changed.",
            "public_characterization": [
                "tests/test_source_capability_owner.py",
                "tests/test_public_source.py",
                "tests/test_public_acquisition.py",
                "tests/test_public_admission.py",
                "tests/test_source_coverage.py",
                "tests/test_quote_preparation.py",
                "tests/test_preparation_runner.py::test_required_public_source_runs_before_formal_preparation_and_reuses_report",
                "tests/test_preparation_runner.py::test_required_public_source_after_cutoff_blocks_even_existing_release",
                "tests/test_preparation_runner.py::test_public_source_failure_retains_all_required_sources_and_stable_report",
            ],
            "rollback": "restore source_capture.py and public_source_catalog.py to the root package, restore the four production callers to the root modules, remove capabilities/source and the associated forbidden edges, then restore the prior map and path ledger blobs",
            "release_identity": "Public module relocation changes the automatic release suite digest. Preserve stale-suite refusal and require a fresh release trust identity for new publications.",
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
