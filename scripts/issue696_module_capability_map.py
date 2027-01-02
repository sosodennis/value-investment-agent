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
        "fundamental_service.source_evidence",
        "fundamental_service.source_admission",
        "fundamental_service.source_admission_evidence",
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
    if module in {
        "fundamental_service.bea_source",
        "fundamental_service.damodaran_source",
        "fundamental_service.issuer_classification",
        "fundamental_service.macro_series",
        "fundamental_service.market_reference",
        "fundamental_service.market_reference_evidence",
        "fundamental_service.public_acquisition",
        "fundamental_service.public_admission",
        "fundamental_service.public_source",
        "fundamental_service.quote_admission",
        "fundamental_service.quote_capture",
        "fundamental_service.sofr_source",
        "fundamental_service.treasury_source",
    }:
        return "source"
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
            {
                "pr": 767,
                "merge_sha": "401ce291d66772c752266f83db82f38ebb932a77",
                "owner": "source",
                "moved_implementation_modules": [
                    "fundamental_service.capabilities.source.source_capture",
                    "fundamental_service.capabilities.source.public_source_catalog",
                ],
                "production_callers_moved": [
                    "fundamental_service.public_acquisition",
                    "fundamental_service.public_source",
                    "fundamental_service.quote_capture",
                    "fundamental_service.governance",
                ],
                "qualification": "Neither moved source implementation nor its migrated callers are members of V76's 92-source closure.",
            },
            {
                "pr": 768,
                "merge_sha": "1ca67f1374629f8fa9c0c4591007041141085f69",
                "owner": "source",
                "moved_implementation_modules": [
                    "fundamental_service.capabilities.source.source_evidence",
                    "fundamental_service.capabilities.source.source_admission",
                    "fundamental_service.capabilities.source.source_admission_evidence",
                ],
                "production_callers_moved": [
                    "fundamental_service.application.service",
                    "fundamental_service.automatic_market_authority",
                    "fundamental_service.automatic_market_policy",
                    "fundamental_service.automatic_market_policy_evidence",
                    "fundamental_service.free_source_policy",
                    "fundamental_service.issuer_market_preparation",
                    "fundamental_service.market_policy_deployment",
                    "fundamental_service.market_reference_evidence",
                    "fundamental_service.market_reference_selection",
                    "fundamental_service.market_source_selection",
                    "fundamental_service.public_acquisition",
                    "fundamental_service.public_admission",
                    "fundamental_service.quote_admission",
                    "fundamental_service.quote_capture",
                    "fundamental_service.release_runner",
                    "fundamental_service.sec_classification_snapshot",
                    "fundamental_service.segment_inputs",
                    "fundamental_service.source_use_deployment",
                    "fundamental_service.terminal_growth",
                    "fundamental_service.terminal_growth_evidence",
                ],
                "qualification": "None of the three moved implementations is a V76 executing source. All eight V76-pinned callers retain their exact manifest SHA through root compatibility facades.",
            },
        ],
        "selected_boundary": {
            "from": [
                "fundamental_service.source_evidence",
                "fundamental_service.source_admission",
                "fundamental_service.source_admission_evidence",
            ],
            "to": [
                "fundamental_service.capabilities.source.source_evidence",
                "fundamental_service.capabilities.source.source_admission",
                "fundamental_service.capabilities.source.source_admission_evidence",
            ],
            "owner": "source",
            "status": "completed",
            "pr": 768,
            "merge_sha": "1ca67f1374629f8fa9c0c4591007041141085f69",
            "public_facade": "fundamental_service.capabilities.source.api",
            "allowed_dependency_direction": [
                "source-owned providers and evidence internals -> source evidence implementation contracts",
                "non-source callers -> fundamental_service.capabilities.source.api",
                "fundamental_service.capabilities.source.api -> source evidence, admission, and release-evidence implementations",
            ],
            "forbidden_dependency_direction": [
                "source evidence/admission implementations -> root compatibility facades",
                "non-V76 callers -> root compatibility facades after migration",
                "non-source callers -> private source evidence/admission implementation modules instead of the source API",
            ],
            "compatibility_facades": [
                "fundamental_service.source_evidence",
                "fundamental_service.source_admission",
                "fundamental_service.source_admission_evidence",
            ],
            "moved_implementation_modules": [
                "source_evidence.py",
                "source_admission.py",
                "source_admission_evidence.py",
            ],
            "production_callers_moved": [
                "fundamental_service.application.service",
                "fundamental_service.automatic_market_authority",
                "fundamental_service.automatic_market_policy",
                "fundamental_service.automatic_market_policy_evidence",
                "fundamental_service.free_source_policy",
                "fundamental_service.issuer_market_preparation",
                "fundamental_service.market_policy_deployment",
                "fundamental_service.market_reference_evidence",
                "fundamental_service.market_reference_selection",
                "fundamental_service.market_source_selection",
                "fundamental_service.public_acquisition",
                "fundamental_service.public_admission",
                "fundamental_service.quote_admission",
                "fundamental_service.quote_capture",
                "fundamental_service.release_runner",
                "fundamental_service.sec_classification_snapshot",
                "fundamental_service.segment_inputs",
                "fundamental_service.source_use_deployment",
                "fundamental_service.terminal_growth",
                "fundamental_service.terminal_growth_evidence",
            ],
            "module_map_row_delta_from_baseline": {
                "baseline_commit": "401ce291d66772c752266f83db82f38ebb932a77",
                "existing_rows_changed": 23,
                "rows_added": 3,
                "rows_removed": 0,
                "changed_caller_rows": 12,
            },
            "v76_pinned_compatibility_callers": [
                "fundamental_service.app",
                "fundamental_service.automatic_data_release",
                "fundamental_service.equity_award_evidence",
                "fundamental_service.issuer_classification",
                "fundamental_service.preparation_runner",
                "fundamental_service.sec_classification_source",
                "fundamental_service.sec_jurisdiction_source",
                "fundamental_service.statement_issuer_scope",
            ],
            "implementation_import_edges_moved": [
                "fundamental_service.capabilities.source.source_admission -> fundamental_service.capabilities.source.source_evidence",
                "fundamental_service.capabilities.source.source_admission_evidence -> fundamental_service.capabilities.source.source_admission",
                "fundamental_service.capabilities.source.source_admission_evidence -> fundamental_service.capabilities.source.source_evidence",
                "fundamental_service.capabilities.source.api -> all three source implementations",
            ],
            "public_path": "HTTP valuation preparation / typed application service -> source admission and release verification -> capabilities.source.api -> original evidence reproduction and source-use policy evaluation",
            "v76_membership": {
                "manifest": "docs/acceptance/issue-500-evidence/retained-execution-v76/official/qualification-executing-sources.json",
                "moved_implementation_files": "none of source_evidence.py, source_admission.py, or source_admission_evidence.py are members",
                "pinned_unchanged_callers": "app.py, automatic_data_release.py, equity_award_evidence.py, issuer_classification.py, preparation_runner.py, sec_classification_source.py, sec_jurisdiction_source.py, statement_issuer_scope.py retain their old imports",
                "successor_required": False,
            },
            "graph_before": {
                "modules": 315,
                "edges": 2236,
                "runtime_edges": 2231,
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
            "release_suite_digest_before": "8f54c21a5497593fe24415db4d317e4ddf71b903574e1162f9365f4a9f3169e7",
            "release_suite_digest_after": "8a491649f417ee3c9fae22d33f3d2814339177385f629c5687b99ae7980f7edd",
            "compatibility": "Source evidence/admission models and release-loader functions retain their existing object identity through root compatibility facades. V76-pinned callers remain on those facades without changing their bytes.",
            "public_characterization": [
                "tests/test_source_evidence_admission_owner.py",
                "tests/test_source_capability_owner.py",
                "tests/test_public_admission.py",
                "tests/test_public_acquisition.py",
                "tests/test_source_admission.py",
                "tests/test_source_admission_evidence.py",
                "tests/test_market_policy_deployment.py",
                "tests/test_market_reference_evidence.py",
                "tests/test_terminal_growth_evidence.py",
            ],
            "rollback": "restore source_evidence.py, source_admission.py, and source_admission_evidence.py to the root package, restore non-V76 callers to the root imports, remove API boundary contract rules, then restore map and path-ledger blobs",
            "release_identity": "Implementation relocation changes the automatic-release suite digest. Preserve the immediate prior digest as a stale-suite refusal control and require fresh release trust identity for new publications.",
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
