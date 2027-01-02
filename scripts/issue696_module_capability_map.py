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
    if module.startswith("fundamental_service.capabilities.valuation"):
        return "valuation"
    if module.startswith("fundamental_service.release."):
        return "release"
    if module == "fundamental_service.data_releases":
        return "release-contracts"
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
                "qualification": "At PR #765, V76-pinned app.py used a temporary root facade. PR #771/V77 superseded that path by moving pinned callers and removing the facade.",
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
                "qualification": "At PR #766, V76-pinned app.py used temporary root facades. PR #771/V77 superseded those paths by moving pinned callers and removing the facades.",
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
                "qualification": "At PR #768, none of the three moved implementations was a V76 executing source, and eight pinned callers were temporarily preserved by root facades. PR #771/V77 superseded that state by migrating callers and removing the root facades.",
            },
            {
                "pr": 770,
                "merge_sha": "b6bcb3b9283e5618131638594462a783fba79596",
                "owner": "source",
                "moved_implementation_modules": [
                    "fundamental_service.capabilities.source.providers.bea_source",
                    "fundamental_service.capabilities.source.providers.damodaran_source",
                    "fundamental_service.capabilities.source.providers.macro_series",
                    "fundamental_service.capabilities.source.providers.market_reference",
                    "fundamental_service.capabilities.source.providers.sofr_source",
                    "fundamental_service.capabilities.source.providers.treasury_source",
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
                "qualification": "At PR #770, all six moved implementations were outside V75/V76, while app.py and automatic_data_release.py were temporarily preserved by root facades. PR #771/V77 superseded that state by migrating pinned callers and removing the root facades.",
            },
            {
                "pr": 771,
                "merge_sha": "01f6b0bbd5566fc4bb6949e5240757cd47f83993",
                "owner": "release, source, valuation",
                "moved_implementation_modules": [
                    "fundamental_service.capabilities.valuation.enterprise_projection",
                    "fundamental_service.capabilities.valuation.enterprise_research",
                    "fundamental_service.capabilities.valuation.enterprise_research_api",
                    "fundamental_service.capabilities.valuation.enterprise_research_runner",
                    "fundamental_service.capabilities.valuation.enterprise_sensitivity",
                    "fundamental_service.capabilities.source.providers.bea_source",
                    "fundamental_service.capabilities.source.providers.damodaran_source",
                    "fundamental_service.capabilities.source.providers.macro_series",
                    "fundamental_service.capabilities.source.providers.market_reference",
                    "fundamental_service.capabilities.source.providers.sofr_source",
                    "fundamental_service.capabilities.source.providers.treasury_source",
                ],
                "removed_compatibility_modules": 15,
                "qualification": "PR #771 migrated all in-repository callers and removed the 15 root compatibility facades. V77 candidate and installed replay, exact-head required checks and the merge-tree main push passed.",
            },
        ],
        "selected_boundary": {
            "from": [
                "fundamental_service.publication_codec",
                "fundamental_service.fiscal_releases",
                "fundamental_service.fiscal_release_recovery",
                "fundamental_service.fiscal_release_runtime",
                "fundamental_service.public_source_catalog",
                "fundamental_service.source_capture",
                "fundamental_service.source_evidence",
                "fundamental_service.source_admission",
                "fundamental_service.source_admission_evidence",
                "fundamental_service.bea_source",
                "fundamental_service.damodaran_source",
                "fundamental_service.macro_series",
                "fundamental_service.market_reference",
                "fundamental_service.sofr_source",
                "fundamental_service.treasury_source",
                "fundamental_service.enterprise_projection",
                "fundamental_service.enterprise_research",
                "fundamental_service.enterprise_research_api",
                "fundamental_service.enterprise_research_runner",
                "fundamental_service.enterprise_sensitivity",
            ],
            "to": [
                "fundamental_service.release.*",
                "fundamental_service.capabilities.source.*",
                "fundamental_service.capabilities.valuation.api",
                "fundamental_service.capabilities.valuation.projection_api",
            ],
            "owners": ["release", "source", "valuation"],
            "status": "V77-merged-and-main-verified",
            "public_apis": [
                "fundamental_service.release.fiscal_release_recovery",
                "fundamental_service.release.fiscal_release_runtime",
                "fundamental_service.release.fiscal_releases",
                "fundamental_service.release.publication_codec",
                "fundamental_service.capabilities.source.api",
                "fundamental_service.capabilities.valuation.api",
            ],
            "removed_root_modules": [
                "fundamental_service.publication_codec",
                "fundamental_service.fiscal_releases",
                "fundamental_service.fiscal_release_recovery",
                "fundamental_service.fiscal_release_runtime",
                "fundamental_service.public_source_catalog",
                "fundamental_service.source_capture",
                "fundamental_service.source_evidence",
                "fundamental_service.source_admission",
                "fundamental_service.source_admission_evidence",
                "fundamental_service.bea_source",
                "fundamental_service.damodaran_source",
                "fundamental_service.macro_series",
                "fundamental_service.market_reference",
                "fundamental_service.sofr_source",
                "fundamental_service.treasury_source",
                "fundamental_service.enterprise_projection",
                "fundamental_service.enterprise_research",
                "fundamental_service.enterprise_research_api",
                "fundamental_service.enterprise_research_runner",
                "fundamental_service.enterprise_sensitivity",
            ],
            "production_callers_migrated": [
                "fundamental_service.app",
                "fundamental_service.application.service",
                "fundamental_service.automatic_data_release",
                "fundamental_service.equity_award_evidence",
                "fundamental_service.issuer_classification",
                "fundamental_service.metadata",
                "fundamental_service.preparation_runner",
                "fundamental_service.sec_classification_source",
                "fundamental_service.sec_jurisdiction_source",
                "fundamental_service.statement_issuer_scope",
            ],
            "qualification": {
                "predecessor": "V76",
                "predecessor_manifest": "docs/acceptance/issue-500-evidence/retained-execution-v76/official/qualification-executing-sources.json",
                "predecessor_manifest_entries": 92,
                "changed_pinned_callers": [
                    "app.py",
                    "automatic_data_release.py",
                    "equity_award_evidence.py",
                    "issuer_classification.py",
                    "metadata.py",
                    "preparation_runner.py",
                    "sec_classification_source.py",
                    "sec_jurisdiction_source.py",
                    "statement_issuer_scope.py",
                ],
                "successor_required": True,
                "successor": "V77",
                "candidate_revision": "14e5711f2415b19f8bebc824745642ce2a10c262",
                "installation_revision": "6b91bdbf5d9bcf3ce75bd88487bf4ba87c744979",
                "resource_sha256": "25e89c3b0fc6785f67b83a1d8b317f4ef93ca3167e1c14cc8e219592a175e99f",
                "executing_closure_digest": "d4203540f9555591077b8f8084ecfd6f065e5a11b6cd4d124f48fbb0a5b5f10d",
                "mapping_decisions": 500,
                "mapping_statuses": {"approved": 490, "abstain": 10},
                "historical_publications": 4,
                "historical_classifications": 20,
                "status": "PASS_CANDIDATE_AND_INSTALLED_LOADER",
                "exact_head_required_contexts": 10,
                "service_shards": 16,
                "main_push_run": "53327331382",
                "main_push_status": "success",
                "first_unproved_judgment": "The current symbol clean-cutover candidate needs V78 replay through the authorized retained-input locator.",
            },
            "preserved_behavior": [
                "HTTP routes, OpenAPI schema, request and response serialization",
                "release/source/valuation decisions and artifact digests",
                "source cutoff, terms, security, date and refusal validation",
                "Decimal calculation outputs and sensitivity results",
            ],
            "implementation_import_edges": [
                "cross-owner source callers -> fundamental_service.capabilities.source.api",
                "cross-owner valuation callers -> fundamental_service.capabilities.valuation.api",
                "release callers -> canonical modules under fundamental_service.release",
                "owner-internal callers -> same-owner implementation modules",
            ],
            "release_identity": "The source and valuation cutovers change the automatic-release suite identity. Preserve V76 as an immutable stale-identity control and require a freshly signed V77 identity for new releases.",
        },
        "clean_symbol_cutover": {
            "status": "local-exact-head-replay-passed-pending-pr",
            "objective": "Remove internal symbol re-exports and migrate active callers to canonical contract owners. Preserve HTTP/OpenAPI/CLI product behavior and historical packet bytes.",
            "same_name_reexports_before": 18,
            "same_name_reexports_after": 0,
            "canonical_owner_migrations": {
                "automatic_mapping.AutomaticMappingSourceV1": "automatic_mapping_evidence.AutomaticMappingSourceV1",
                "fiscal_candidate_preparation candidate/read/materialization contracts": "fiscal_preparation_ports",
                "fiscal_projection_builder candidate/materialization contracts": "fiscal_preparation_ports",
                "fiscal_display_admission candidate/read/reader contracts": "fiscal_preparation_ports",
                "fiscal_discovery validation contracts": "fiscal_validation_contracts",
                "fiscal_parser_evidence.fiscal_source_closure_contract_digest": "fiscal_source_closure",
                "operating_scenario_contracts policy values": "operating_scenario_policy",
                "quarterly_capital_fact_set and quarterly_mapping decision/receipt types": "quarterly_accounting_contracts",
                "release.fiscal_releases.assemble_fiscal_result": "fiscal_read_projection",
            },
            "historical_packet_policy": "Keep V44/V49/V75 and other versioned qualification/probe scripts byte-identical at their recorded Git revisions. Their old imports are only executable under those historical source trees and are preserved for replay, not supported by the current Service.",
            "qualification": {
                "predecessor": "V78",
                "predecessor_resource_sha256": "8eab443b84ab6eebe2cef625b88a1bd4709dff1aaf2ceab4c1ad60c584e60fb0",
                "candidate_revision": "bb0f1da867b958872b382732dc1515d71fccbdf3",
                "installation_revision": "096675b3277d0d045c9ea118f688d27abd556a92",
                "resource_sha256": "5ef0dbfc8b31008ba72b8f68404134735939b00eeb71f4ac39361f572e8b476c",
                "executing_source_count": 92,
                "changed_executing_sources": [
                    "automatic_mapping.py",
                    "automatic_mapping_batch.py",
                    "automatic_mapping_runner.py",
                    "quarterly_capital_fact_set.py",
                    "quarterly_mapping.py",
                ],
                "executing_closure_digest": "d3c2548a3a47d47a4df8f1b02db0242792a0d563697cf2d2bb04923008cb01b0",
                "mapping_decisions": 500,
                "mapping_statuses": {"approved": 490, "abstain": 10},
                "historical_publications": 4,
                "historical_classifications": 20,
                "status": "PASS_CANDIDATE_AND_INSTALLED_LOADER",
            },
            "first_unproved_judgment": "Exact-head branch-required CI and independent review have not run for this PR candidate.",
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
