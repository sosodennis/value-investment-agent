---
name: architecture-modification-planner
description: Produce implementation-ready architecture modification plans without writing code. Use when converting requirements and review findings into phased refactor plans, impacted-file maps, dependency and risk analysis, validation strategy, and clear execution sequencing for multi-file or cross-layer changes.
---

# Architecture Modification Planner

## Purpose

Turn requirements and review findings into a deterministic, no-code implementation plan.
Keep scope explicit, risks visible, and sequencing executable.

## Inputs

Collect these inputs before planning:
- User requirement and success criteria.
- Current constraints (time, compatibility, rollout expectations).
- Findings from architecture review (recommended: `$architecture-standard-enforcer`).
- The exact current-main baseline, relevant code, public callers, affected module boundaries, and runtime composition roots.
- Ownership decisions needed for moved contracts/ports (domain vs application vs interface).
- The service's target topology, chosen from its own canonical contract and observed ownership. Do not assume one directory layout across independent services.
- Static and dynamic dependency evidence, test/CI selectors, and a reference/retention inventory for resources, fixtures, generated files, releases, and documentation.

## Workflow

1. Normalize scope and goals.
- Split requirements into objective, constraints, and non-goals.
- Resolve ambiguities by stating assumptions explicitly.

2. Build impact map.
- Trace imports, actual callers, entrypoints, composition roots, public wire contracts, package-data, tests, CI selection, release and replay consumers. Mark static imports separately from runtime call behavior.
- Identify directly changed files and indirectly impacted dependencies. Record the exact baseline commit and scanner limits.
- Map boundary crossings against the selected service's existing ownership and layer contract.
- Identify stable capability boundaries and cross-capability orchestration owners only when the dependency and caller evidence supports them.
- Inventory every resource or document proposed for removal, including dynamic loaders and retained hashes/predecessors. Treat an unreferenced search result as unknown until its owner and replacement are verified.
- Identify over-fragmented clusters and deep import paths; plan consolidation and facade exports.

3. Design phased execution plan.
- Sequence changes into low-risk phases with clear entry/exit criteria.
- Prefer atomic migration per slice when feasible.
- Include legacy removal steps in the same slice as call-site migration.

4. Define risk and rollback strategy.
- List functional, runtime, and migration risks.
- Define fallback or rollback checkpoints per phase.

5. Define validation strategy.
- Specify lint/tests/contracts/log checks needed per phase.
- Specify what cannot be validated yet and why.
- Include import hygiene and legacy-path sweep checks when paths move.
- Define a fast fitness gate with baseline, exact edge exceptions, positive and negative controls, CI path selection, and an under-three-minute budget. Keep owning-layer, service behavior, persistence, release, numerical, and Workspace gates that the product path requires.

6. Produce final planning document.
- Keep language precise and implementation-oriented.
- Do not output source code.
- Record ownership decisions and rationale for any contract relocation.

## Output Contract

Use this structure:
- `Requirement Breakdown`
- `Technical Objectives and Strategy`
- `Involved Files`
- `Layer Topology and Shared Kernel Placement`
- `Detailed Per-File Plan`
- `Old → New Mapping`
- `Cohesion/Facade Plan`
- `Risk/Dependency Assessment`
- `Validation and Rollout Gates`
- `Assumptions/Open Questions`

## Reference Templates

- One-click review + planning prompt:
  - `references/one-click-audit-plan-prompt-template.md`

## Guardrails

- Do not generate code.
- Tie every proposed change to a requirement or finding.
- Prefer minimal and maintainable sequencing over large-batch rewrites.
- Do not propose compatibility shims unless explicitly approved as a constraint.
- Do not introduce deep imports without a facade/export plan.

## Ownership Decision Rubric (Boundary Placement)
- `domain`: deterministic business concepts/policies; no I/O.
- `application`: use-case ports and orchestration boundaries.
- `interface`: boundary DTOs/serializers/projections and prompt specs.
- `infrastructure`: adapters, providers, repositories, wiring only.

## Subdomain Split Criteria (When to Split)
- **Capability boundary**: a coherent capability has a stable API and can evolve independently.
- **Dependency boundary**: distinct external dependencies or data sources justify a separate subdomain.
- **Pipeline boundary**: multi-stage pipelines (fetch/extract/map/score/postprocess) benefit from stage grouping or subdomain split.
- **Ownership boundary**: different teams or lifecycles need isolated changes and tests.
- **Cohesion signal**: 4+ tightly-coupled owner modules in one area that change together repeatedly.
- **Do not split** if it only reduces LOC or increases indirection without clear boundary value.
