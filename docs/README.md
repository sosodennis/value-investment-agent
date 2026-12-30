# Engineering documentation

This index separates coding rules from contracts, decisions, research, and operations. Only the two guides below define general frontend and backend coding standards.

Root [`AGENTS.md`](../AGENTS.md) keeps required boundaries and task-specific reading and skill routes. The [README architecture overview](../README.md#agent-workflow) describes the product agents; the [shared artifact reference](../finance-agent-core/src/shared/artifacts/README.md#traceable-values) describes agent provenance contracts. Read the relevant owner rather than loading every guide for every task.

## Canonical guides

- [Frontend engineering guide](frontend-guideline.md)
- [Frontend UI design guide](frontend-ui-guideline.md) supplements the frontend guide with visual and component rules.
- [Backend engineering guide](backend-guideline.md)
- [Issue and worktree lifecycle](issue-worktree-lifecycle.md) defines parent integration branches, child issue merges, verification, cleanup, and evidence selection for Fundamental PRs.

## Engineering decisions

- [Shared engineering runbook](engineering-runbook.md) guides ownership, investigation, selective revalidation, recovery, capacity, and delivery decisions.
- [Fundamental supplement](../fundamental-service/docs/engineering-runbook.md) adds source identities, financial periods, independent numeric checks, and exact-evidence recovery.
- [Agent refactor decisions](../finance-agent-core/docs/standards/refactor_lessons_and_cross_agent_playbook.md) adds workflow state and projection decisions at its retained path.

## Specialized architecture rules

- [Agent Architecture Standard](../.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md) defines hard dependency and graph rules for agent work.
- [Service architecture review](../.agents/skills/service-architecture-review/SKILL.md) provides a reusable method for independent-service topology, fitness checks, incremental migration, and retained-asset review. Each service's own target contract defines its product-specific topology and behavior.
- [Fundamental service target state](../fundamental-service/docs/fundamental-enterprise-grade-target-state.md) is the single normative source for the isolated service's valuation data, model definitions, calculations, calibration, provenance, and release gates.

## Contracts and service references

- [OpenAPI contract index](../contracts/README.md)
- [LLM Provider contract](llm-provider-contract.md)
- [Model Inference boundary](issue-121-inference-boundary.md)
- [Search Service contract](search-service-contract.md)
- [Internal capability service contract](../finance-agent-core/src/shared/internal_services/README.md)
- [Fundamental Service operations](../fundamental-service/docs/operations-runbook.md)
- [LLM Provider Service operations](../llm-provider-service/README.md)
- [Model Inference Service operations](../model-inference-service/README.md)
- [Model artifact and cache lifecycle](runbooks/model-artifact-cache.md) covers offline startup and worktree cache retirement.
- [Search Service operations](../search-service/README.md)
- [Shared deployment and operating procedures](runbooks/)
- [Client debug capture](runbooks/client-debug-capture.md) describes the runtime-only browser diagnostics channel, event contract, privacy rules, and verification steps.
- [`Organization authorization matrix`](runbooks/authorization-matrix.md) defines the server-side role, relationship, and failure contract for organization actions.
- [`Organization lifecycle`](runbooks/organization-lifecycle.md) defines organization and membership operations, status transitions, ownership invariants, lifecycle events, and verification commands.
- [`Notification inbox and outbox`](runbooks/notification-inbox.md) defines the durable recipient-private inbox, payload safety, action references, delivery boundary, outbox leases, and verification commands.
- [Local staging deployment](runbooks/staging-deployment.md) defines the dedicated `.env.staging` lifecycle, Compose commands, smoke acceptance, and maintenance rules.
- [Organization provider secret lifecycle](runbooks/provider-secret-lifecycle.md) defines organization key ownership, encryption-key rotation, revocation, reset, and retained-data gates.

## Skills and verification

- [Skill governance](../.agents/skills/skill-governance-maintainer/SKILL.md) owns skill placement, provenance, and review templates. Codex discovers shared entries under root `.agents/skills/` and project entries under each project's `.agents/skills/`. The [skill change history](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/finance-agent-core/.agent/skill-change-requests) records earlier locations.
- Follow the commands in the service or contract reference for behavior changes. The [Monorepo Contract Gates workflow](../.github/workflows/monorepo-contract-gates.yml) shows which checks exercise each service and caller.
- Use [GitHub Issues](https://github.com/sosodennis/value-investment-agent/issues) for priorities, delivery status, and acceptance evidence.

## Decisions and research

- [Discussion #130: frontend architecture and UI foundation](https://github.com/sosodennis/value-investment-agent/discussions/130)
- [Discussion #131: SSE transport and recovery](https://github.com/sosodennis/value-investment-agent/discussions/131)
- [Discussion #140: backend guidelines, module boundaries, and SSE](https://github.com/sosodennis/value-investment-agent/discussions/140)
- Accepted architecture decisions include the [Analysis Workspace runtime durability ADR](analysis-workspace-runtime-durability-adr-2026-03-21.md), its [detailed companion](analysis-workspace-runtime-durability-detailed-adr-2026-03-21.md), and the [observability backbone ADR](technical-decision-observability-backbone-adr-2026-03-21.md).
- Current architecture research lives in [research-paper/](research-paper/). Verification scripts write raw benchmark outputs to the ignored root `reports/` directory.

Use the [Fundamental Service target state](../fundamental-service/docs/fundamental-enterprise-grade-target-state.md) for Service requirements. Core retains its own [valuation backtest runbook](../finance-agent-core/docs/fundamental_backtest_runbook.md) and [replay input contract](../finance-agent-core/docs/fundamental_replay_input_contract.md).

ADRs record decisions for a specific system change. Contracts describe a service or data boundary. Reports record evidence and a dated code review. These references do not create a competing general coding standard.

## Archived documents

- [Architecture and XBRL migration records](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/archive) preserve the rollout evidence. The [earlier modularization proposal](https://github.com/sosodennis/value-investment-agent/blob/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/research-paper/refactor-modularization-playbook.md) preserves its templates.
- [March 2026 technical strategy proposals](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/archive/strategy) record earlier options.
- [Core valuation rollout plans](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/finance-agent-core/docs/backlog) and [Technical Agent research](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/reports) preserve earlier decisions and proposals.
- [Closed issue delivery checkpoints](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance) preserve the exact-head and runtime observations of earlier deliveries. Use the [path ledger](acceptance/issue-698/path-decisions.json) for individual archive links.
- [Model inference measurements](https://github.com/sosodennis/value-investment-agent/blob/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/issue-106-model-inference-contract.md) and the [backend inference design](https://github.com/sosodennis/value-investment-agent/blob/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/issue-108-backend-model-inference-design.md) record the original capacity and integration decisions.

## Maintain engineering experience

Keep one shared guide at `docs/engineering-runbook.md`. Add a module supplement only for a different domain decision, at `<module>/docs/engineering-runbook.md`, where `<module>` is an existing top-level code module with tracked files under `src/`. Use the exact lowercase filename with hyphens. Do not add dated, numbered, issue-specific, `final`, or `latest` variants. Existing Agent references keep their established path; do not mass-rename historical files.

Name each decision heading by the action, such as "Recover partial success before retrying". Describe the situation, decision and action, applicability boundary, and verification. Keep short examples only when they distinguish decisions. Do not assign rule IDs or repeat the incident timeline.

Before adding or changing advice:

1. Search the shared guide, relevant supplement, coding guides, and canonical contract. Improve the existing entry if it already covers the decision. If the failure was discoverability or an unenforced existing rule, fix the route or an appropriate check.
2. Add a condition to an existing decision when the action is the same. Add a new decision only when readers need a different action. Use the [finding assessment](issue-worktree-lifecycle.md#assess-findings-before-expanding-scope) when changing scope, gates, or protections.
3. Keep product requirements and mutable budgets with their product or acceptance owner. Keep commands in the operations reference, rationale for a specific system change in its ADR, and dated evidence in its issue or report. Link those owners instead of copying them.
4. Consolidate duplicate active guidance and update incoming links in the same change. Preserve original evidence and historical verdicts. Archive only confirmed superseded guidance with a link to its replacement; low usage alone is not a reason to delete it.
5. Walk through representative tasks to check that the wording leads to the correct owner and action. Maintain advice when reuse exposes drift; ordinary code edits do not require a runbook edit. Do not count new rules or deleted lines as success.

Run the offline documentation checks from the repository root:

```sh
uv venv /tmp/engineering-runbooks-venv
uv pip install --python /tmp/engineering-runbooks-venv/bin/python -r scripts/requirements-engineering-runbooks.txt
/tmp/engineering-runbooks-venv/bin/python -m pytest scripts/tests/test_check_engineering_runbooks.py -q
/tmp/engineering-runbooks-venv/bin/python scripts/check_engineering_runbooks.py
```

The checker validates runbook names and locations, and local Markdown links in the guides and their entry documents. With `--base <commit>`, it also rejects new broken incoming Markdown links to changed or removed documents, including heading changes. Existing unrelated broken links are not a migration prerequisite. It uses markdown-it-py and GitHub heading slugs. Code examples, external URLs, raw HTML links or IDs, and rendered-site routes are outside its link guarantee. It does not assess financial correctness, semantic duplication, or prose quality. Review those through representative decisions and the normal PR process.

The `engineering-runbooks` CI job always reports a result on pull requests and main pushes, including changes with no applicable documents. It has no Docker, database, network-link, or product acceptance step. Historical documents remain outside its full-document scope; there is no repository-wide metadata migration.

This maintenance approach follows [Google's small, maintained documentation sets](https://google.github.io/styleguide/docguide/best_practices.html) and KCS practices to [search before creating](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/030/010) and [review through reuse](https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/040/020).
