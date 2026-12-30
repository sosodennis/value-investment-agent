---
name: service-architecture-review
description: Review and plan internal architecture changes for an independently deployed service while preserving its actual product and runtime contracts.
---

# Service architecture review

Use this skill for an independent service's module boundaries, dependency cycles, internal package moves, architecture fitness checks, or code and evidence cleanup. Read the service's existing canonical target contract before proposing a topology. For Fundamental, the normative contract is `fundamental-service/docs/fundamental-enterprise-grade-target-state.md`. Use the repository's `architecture-standard-enforcer` only for agent and shared-agent-graph changes. The generic planner lives at `finance-agent-core/.agent/architecture-modification-planner/SKILL.md` and turns findings into a phased, file-specific migration plan.

## Establish the current state

1. Start from the exact current `origin/main` commit. Keep the worktree and branch status with the receipt. Do not use a stale or dirty checkout as the baseline.
2. Inventory runtime entrypoints, actual callers, composition roots, package scripts, public schemas, build files, dynamic imports, and dependency injection paths. Trace both static imports and the public workflow that executes each important behavior.
3. Generate a reproducible internal import graph. Record exact source and destination edges, strongly connected components, fan-in and fan-out, and the scanner's known limits. Mark static edges as observed source relationships, not runtime frequency.
4. Build a reference inventory for source files, resources, fixtures, generated outputs, tests, CI selectors, release bundles, retained evidence, and documentation. Include loaders, package-data rules, dynamic paths, hashes, predecessor links, and archive indexes.
5. Classify proposed architecture rules as repository-wide, reusable across independent services, or specific to the service's product contract. Keep each rule with its canonical owner.

## Decide ownership and direction

Map capabilities and their callers from the service's current behavior. Name one owner and a stable public API for each boundary. Record allowed and forbidden dependencies among contracts, deterministic policy, application use cases, infrastructure adapters, interfaces, and composition roots.

Choose a modular-monolith package layout only when the existing service contract and ownership evidence support it. Do not impose the Agent `workflow/` and `capabilities/` topology on every service. Do not split by file size alone. Prefer the smallest boundary that removes a real cycle or coordinates independently owned changes.

Separate findings by evidence strength. A parsed static edge is direct import evidence. An invocation, call frequency, stale file, dynamic loader, or ownership boundary may need separate tracing. Record unknowns instead of converting an incomplete search into a deletion claim.

## Design a fitness check

Start with a pure, repeatable check that runs below three minutes. Prefer the existing standard-library tooling when it can enforce the agreed rules. Use Import Linter only if declared package boundaries cannot be checked reliably by existing tools.

The check must name its owner, exact CI entrypoint, runtime budget, baseline and exception format. It must detect new dependency cycles and prohibited edges. Each retained exception names the exact edge, owner, issue, and removal condition. Fail on stale exceptions.

Add a positive control and a negative control. Verify that CI selects the check after a relevant path change and that a deliberately introduced violation fails. The fast check supplements owning-layer tests and release verification. It never replaces service behavior, database, persistence, calculation, Workspace, or independent numeric acceptance.

Track SCC count, fan-in and fan-out hotspots, exception count, and changed-owner fan-out as trends. Do not use LOC or cyclomatic complexity as a single quality pass/fail rule.

## Migrate and retain safely

Before a code move, add a failing test at the owning public boundary. Move one dependency or capability at a time. Remove old imports with migrated callers. Preserve wire schemas, generated callers, artifact and release digests, installed entrypoints, persistence semantics, and typed refusal behavior. Define rollback for each stage and run the affected owner tests plus one normal public workflow.

Before archiving or deleting an asset, verify code loaders, runtime package data, test and CI references, dynamic loading, qualification manifests, receipts, hashes, and predecessor/recovery consumers. A text-search miss is not proof of disuse. Reproduce required historical outputs and refusals from retained bytes. Keep unknown assets until their owner and replacement are established.

Keep product-specific financial, regulatory, security, or persistence requirements in the service's canonical contract and owner tests. This skill supplies review method and migration hygiene. It does not create another normative service contract.

## Report

Give the baseline commit, worktree, exact commands and exit codes. For each finding, list file and line evidence, owner, impact, evidence class, first executable slice, dependencies, objective acceptance, rollback, and unknowns. Separate architecture-check results from product-correctness and release results. List each removed asset with its former and replacement consumer, digest, replay, and cleanup receipt.
