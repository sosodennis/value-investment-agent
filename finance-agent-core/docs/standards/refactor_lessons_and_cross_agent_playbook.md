# Agent refactor decisions

Scope: `finance-agent-core/src/agents/*`.

Start with the [shared engineering runbook](../../../docs/engineering-runbook.md) for ownership, investigation, retries, capacity, and delivery. The [backend guide](../../../docs/backend-guideline.md) owns general coding constraints. The [Agent Architecture Standard](../../../.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md) owns hard agent dependency and graph rules. This retained path provides agent-specific decisions without another copy of those standards.

## Normalize workflow state at its owner

**When:** A workflow entry receives heterogeneous state, or a refactor changes context fields and readers.

**Decide and act:** Keep the framework boundary explicit and normalize raw values in the owning state reader before calling typed application logic. Compare each context field with its writer and consumer in the same slice. Store the orchestration fields and artifact references that the workflow needs; leave display details in the artifact. Use typed decision fields for control flow, not narrative or log strings.

**Boundary:** Heterogeneous workflow input does not justify broad untyped internal ports. An absent optional intermediate value can be recoverable; malformed required state needs an explicit failure. Do not convert both into an unexplained `None`. Do not mirror another agent's canonical context into a root shortcut.

**Verify:** Exercise missing, malformed, and valid state through the public agent entrypoint. Check writer-reader-consumer alignment and confirm that checkpoint state does not duplicate full artifact payloads.

## Keep projections separate from persistence and orchestration

**When:** Preview mappers, repositories, or use cases start importing one another's private output shapes.

**Decide and act:** Locate the projection and its consumer in the [architecture standard](../../../.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md). Keep transport preview formatting at its interface owner and artifact I/O at its repository adapter. Put domain aggregation with the domain owner and orchestration with the application owner. Inject typed runtime ports through the composition root when shared lifecycle resources are needed.

**Boundary:** Similar function signatures do not establish shared ownership. A single entity's pure rule does not need a new service wrapper. Avoid turning this guidance into a fixed filename requirement for every capability.

**Verify:** Review dependencies and exercise the public entrypoint with fake adapters. Run the architecture guard and the focused state, preview, and artifact tests for the changed owner. Confirm that a missing artifact remains a failure rather than an empty success.

## Preserve calculation meaning during an agent refactor

For changes touching existing agent-hosted valuation, use the [valuation invariant decision](../../../fundamental-service/docs/engineering-runbook.md#preserve-valuation-invariants-across-refactors). Do not treat an agent refactor or a shared runbook as approval to move calculation ownership.

## Deliver and maintain a refactor slice

Use the [issue lifecycle](../../../docs/issue-worktree-lifecycle.md#deliver-an-issue-to-main) for scope, checks, review, and main delivery. Record decisions and evidence in the issue or PR and keep the task checklist in GitHub or Codex. No separate blueprint or tracker is required.

Before adding an agent-specific lesson, apply the [documentation maintenance rules](../../../docs/README.md#maintain-engineering-experience). Merge a condition into an existing decision when it leads to the same action. Move a truly shared decision into the shared runbook and link it here.
