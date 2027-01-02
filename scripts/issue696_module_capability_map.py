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
        "fundamental_service.bea_source",
        "fundamental_service.damodaran_source",
        "fundamental_service.sofr_source",
        "fundamental_service.treasury_source",
        "fundamental_service.macro_series",
        "fundamental_service.market_reference",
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
        "fundamental_service.issuer_classification",
        "fundamental_service.market_reference_evidence",
        "fundamental_service.public_acquisition",
        "fundamental_service.public_admission",
        "fundamental_service.public_source",
        "fundamental_service.quote_admission",
        "fundamental_service.quote_capture",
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
    if module == "fundamental_service.terminal_growth":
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
                "fundamental_service.bea_source",
                "fundamental_service.damodaran_source",
                "fundamental_service.macro_series",
                "fundamental_service.market_reference",
                "fundamental_service.sofr_source",
                "fundamental_service.treasury_source",
            ],
            "to": [
                "fundamental_service.capabilities.source.providers.bea_source",
                "fundamental_service.capabilities.source.providers.damodaran_source",
                "fundamental_service.capabilities.source.providers.macro_series",
                "fundamental_service.capabilities.source.providers.market_reference",
                "fundamental_service.capabilities.source.providers.sofr_source",
                "fundamental_service.capabilities.source.providers.treasury_source",
            ],
            "owner": "source",
            "status": "implementation-in-progress",
            "public_facade": "fundamental_service.capabilities.source.api",
            "allowed_dependency_direction": [
                "source provider implementations -> same-owner source evidence and provider contracts",
                "non-source callers -> fundamental_service.capabilities.source.api",
                "fundamental_service.capabilities.source.api -> stable typed provider contracts and policy inputs",
            ],
            "forbidden_dependency_direction": [
                "source-owned implementations -> root market-provider compatibility facades",
                "non-V76 production callers -> root market-provider compatibility facades",
                "non-source callers -> private source provider implementations instead of the source API",
            ],
            "compatibility_facades": [
                "fundamental_service.bea_source",
                "fundamental_service.damodaran_source",
                "fundamental_service.macro_series",
                "fundamental_service.market_reference",
                "fundamental_service.sofr_source",
                "fundamental_service.treasury_source",
            ],
            "moved_implementation_modules": [
                "providers/bea_source.py",
                "providers/damodaran_source.py",
                "providers/macro_series.py",
                "providers/market_reference.py",
                "providers/sofr_source.py",
                "providers/treasury_source.py",
            ],
            "production_callers_moved": [
                "fundamental_service.application.service",
                "fundamental_service.free_source_policy",
                "fundamental_service.industry_capital",
                "fundamental_service.issuer_market_policy_plan",
                "fundamental_service.market_policy_deployment",
                "fundamental_service.market_reference_selection",
                "fundamental_service.market_source_selection",
                "fundamental_service.original_source_plan",
                "fundamental_service.public_admission",
                "fundamental_service.release_runner",
                "fundamental_service.terminal_growth",
            ],
            "ownership_adjustment": {
                "symbol": "NominalGdpGrowthCeilingV1",
                "source_module": "fundamental_service.capabilities.source.providers.macro_series",
                "valuation_owner": "fundamental_service.terminal_growth",
                "compatibility_reexport": "fundamental_service.macro_series.NominalGdpGrowthCeilingV1",
                "reason": "This Decimal policy derives a nominal-GDP terminal-growth ceiling and is consumed by terminal-growth selection. Keep the policy with valuation while source vintages, observations and provider selection move with the source capability.",
            },
            "module_map_row_delta_from_baseline": {
                "baseline_commit": "63f2646cb3497cbda5042c411c56f0918ed99d8a",
                "existing_rows_changed": 13,
                "rows_added": 7,
                "rows_removed": 0,
                "changed_caller_rows": 13,
            },
            "v76_pinned_compatibility_callers": [
                "fundamental_service.app",
                "fundamental_service.automatic_data_release",
            ],
            "implementation_import_edges_moved": [
                "fundamental_service.capabilities.source.api -> six typed provider contracts and implementations",
                "fundamental_service.capabilities.source.public_source_catalog -> same-owner providers package",
                "fundamental_service.capabilities.source.source_capture -> providers.macro_series",
                "fundamental_service.capabilities.source.source_admission -> providers.macro_series and providers.market_reference",
                "fundamental_service.capabilities.source.source_admission_evidence -> providers.macro_series and providers.market_reference",
                "all non-V76 production consumers -> fundamental_service.capabilities.source.api",
            ],
            "public_path": "HTTP valuation preparation and public market-policy admission -> application/release consumers -> capabilities.source.api -> provider reproduction of retained source bytes -> existing terms, security, date, cutoff and refusal validation",
            "v75_membership": {
                "manifest": "docs/acceptance/issue-500-evidence/retained-execution-v75/official/qualification-executing-sources.json",
                "manifest_entries": 91,
                "changed_source_intersection": [],
                "successor_required": False,
            },
            "v76_membership": {
                "manifest": "docs/acceptance/issue-500-evidence/retained-execution-v76/official/qualification-executing-sources.json",
                "manifest_entries": 92,
                "moved_implementation_files": "none of bea_source.py, damodaran_source.py, macro_series.py, market_reference.py, sofr_source.py, or treasury_source.py are members",
                "pinned_unchanged_callers": "app.py and automatic_data_release.py retain their original imports and exact V76 manifest SHA-256 values",
                "successor_required": False,
            },
            "graph_before": {
                "modules": 318,
                "edges": 2231,
                "runtime_edges": 2226,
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
            "release_suite_digest_before": "8a491649f417ee3c9fae22d33f3d2814339177385f629c5687b99ae7980f7edd",
            "release_suite_digest_after": "e1620035ec191e7a682de92a9a91caefb3a3480a60eb66796fc1ee92c33b9424",
            "compatibility": "Provider classes, source-use contracts, macro/reference models and selector functions retain object identity through root facades and the source API. The valuation-owned NominalGdpGrowthCeilingV1 remains importable from the legacy macro_series facade. V76-pinned app.py and automatic_data_release.py are unchanged.",
            "public_characterization": [
                "tests/test_source_market_providers_owner.py",
                "tests/test_bea_source.py",
                "tests/test_damodaran_source.py",
                "tests/test_sofr_source.py",
                "tests/test_treasury_source.py",
                "tests/test_macro_series.py",
                "tests/test_market_reference.py",
                "tests/test_market_reference_selection.py",
                "tests/test_market_source_binding.py",
                "tests/test_market_policy_deployment.py",
                "tests/test_public_admission.py",
                "tests/test_source_admission.py",
                "tests/test_source_admission_evidence.py",
                "tests/test_terminal_growth_evidence.py",
            ],
            "rollback": "move the six provider implementations back to their root modules, restore the non-V76 import callers and compatibility facades, remove provider API contract additions, then restore module-map and path-ledger blob pins",
            "release_identity": "Provider relocation changes the automatic-release suite digest. Preserve 8a491649f417ee3c9fae22d33f3d2814339177385f629c5687b99ae7980f7edd as the stale-suite refusal control and require fresh release trust identity for new publications.",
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
