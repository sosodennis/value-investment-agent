# Repository instructions

Use pstack for exploration, design, implementation, and review. Load only guidance relevant to the task. Product architecture is described in the [README](README.md#agent-workflow); engineering decisions are indexed in [docs](docs/README.md).

## Read for the task

| Task | Guidance |
| --- | --- |
| Backend code | [Backend guide](docs/backend-guideline.md) |
| Frontend code or UI | [Frontend guide](docs/frontend-guideline.md), [UI guide](docs/frontend-ui-guideline.md), and applicable frontend instructions |
| Fundamental contracts or calculations | [Canonical service target state](fundamental-service/docs/fundamental-enterprise-grade-target-state.md) |
| Shared provenance contracts | [Artifact contracts](finance-agent-core/src/shared/artifacts/README.md#traceable-values) |
| Investigation or change decisions | [Engineering runbook](docs/engineering-runbook.md), then its relevant module supplement |
| Document maintenance | [Placement, naming, consolidation, and checks](docs/README.md#maintain-engineering-experience) |
| Issues, worktrees, verification, or delivery | [Issue lifecycle](docs/issue-worktree-lifecycle.md) |

## Required boundaries

- Keep agent reasoning separate from deterministic financial calculations. Use approved data tools and providers for facts. Preserve provenance and explicit failures; model knowledge is not source evidence.
- Use deterministic machine policies for supported source mapping and release checks by default. Caller choices are separate from release approval.
- Use human review only for material ambiguity that automation cannot resolve. Human review cannot replace missing evidence or waive a failed gate.
- Before expanding scope, making a finding a delivery blocker, or removing robustness code or tests, apply [finding impact assessment](docs/issue-worktree-lifecycle.md#assess-findings-before-expanding-scope). Synthetic cases alone do not establish production impact; rare severe risks still require protection.
- Immediately record compromises against acceptance criteria, canonical contracts, security, ownership, or architecture in a linked issue labeled `blocker`. Resolve them at the owning layer; a workaround or UI concealment does not resolve them.
- Do not mark blocked work `VERIFIED`, merge, or close its issue until the actual diff and applicable checks pass, including Docker health and end-to-end behavior when required by the change.
- For refactors, rebuild verified disposable data in the target shape instead of preserving obsolete data through compatibility code. Follow the [reset procedure](docs/issue-worktree-lifecycle.md#reset-disposable-data-during-refactors). Never implicitly delete production or explicitly retained staging data.
- Keep task plans and checklists in Codex or GitHub. Do not introduce repository-local task trackers or another task-management protocol.

## Select the relevant skill

| Work | Skill |
| --- | --- |
| Agent implementation deep dive | `agent-implementation-extractor` |
| Broader subsystem walkthrough | pstack `how` |
| Agent failures or regressions | `agent-debug-review-playbook`; use pstack debugging for other work |
| Agent architecture changes or review | `architecture-standard-enforcer`, the single entry to the canonical agent standard |
| Independent service architecture review or migration | `service-architecture-review`; read the service's canonical target contract and use the generic architecture planner for a phased change plan |
| Phased architecture change plan | `architecture-modification-planner` |
| Execute an approved agent refactor | `agent-refactor-executor` |
| Repository skill changes | `skill-governance-maintainer` |
| Implemented changes to agent topology, ownership, workflow/state contracts, runtime boundaries, or cross-agent responsibilities | `architecture-skill-maintainer`; proposals and routine edits do not trigger it |
| Docker configuration, execution, or cleanup | `docker-development` |

For Docker work, inspect the current Compose files. Give each active worktree a unique Compose project and published ports. Start a stack only when the checks require it.
