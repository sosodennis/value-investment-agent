# Fundamental engineering runbook

Use the [shared engineering runbook](../../docs/engineering-runbook.md) first. This supplement covers financial-source and calculation decisions that need domain context. The [target state](fundamental-enterprise-grade-target-state.md) owns product contracts. Use the [operations runbook](operations-runbook.md) for commands and recovery procedures.

## Separate source, execution, and publication identities

**When:** A new parser, validation policy, mapping, or build needs to process retained financial evidence.

**Decide and act:** Distinguish the captured original bytes and their hash from the execution inputs and versions, and from the published result. Reuse the exact retained original through its existing source owner. Revalidate the results affected by the changed parser, policy, or mapping, recording a new execution identity and its dependency on the original. Preserve the old result and its verdict.

**Boundary:** Equal source bytes do not prove equal interpretation under a new parser. A build change alone does not require recapturing unchanged bytes. Neither an old passing execution nor a newly fetched URL substitutes for the exact required original. A serving read follows the [published statement contract](fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification); reprocessing belongs to an explicit preparation or audit operation.

**Verify:** Trace one result back through its execution versions to the exact source hash. Change one relevant version and check that the affected derived evidence changes identity while the original stays available. Confirm that reading a published result does not start that execution chain.

## Check periods and values with an independent oracle

**When:** Quarterly, year-to-date, annual, or TTM values disagree, or a mapping appears to fit several contexts.

**Decide and act:** Inspect the original statement, units, sign, dimensions, true fiscal dates, and point-in-time availability. Distinguish a duration from an instant and a standalone quarter from year-to-date values. Derive the expected value using independent Decimal arithmetic from the original evidence, not the production helper being checked. Preserve missing inputs as missing and record source-bound exceptions at the owning accounting policy.

**Boundary:** Calendar labels do not establish a fiscal period. A valid numeric formula does not establish admissibility, source permission, or release eligibility. A real accounting exception needs its own evidence; it does not justify general HTML or CSS interpretation rules.

**Verify:** Compare both the period identity and numeric value, including a normal control and the disputed case. Link the original locations and the independent calculation. Preserve a failed mapping or release verdict until its owning gate passes.

## Recover exact evidence before rebuilding derived work

**When:** Restart, restore, or current-version revalidation cannot find the fixed originals.

**Decide and act:** Follow the retained-source owner and [recovery procedures](operations-runbook.md#recovery-checks). Resolve each required hash to bytes in the durable store or verified backup. Check the restored bytes before rebuilding affected downstream work. Report a missing original explicitly rather than substituting a newer filing or another capture.

**Boundary:** A filesystem path or catalog row alone does not prove recoverability. A matching byte hash does not establish source-use permission, validation, mapping, or release approval. Recovery must preserve those separate states.

**Verify:** Use the supported export and restore path with isolated storage, then resolve the required originals by hash and compare their bytes. Verify references as well as metadata rows. Follow the original issue's full recovery acceptance when required.

## Preserve valuation invariants across refactors

**When:** Deterministic valuation, scenario, or Monte Carlo code changes representation or execution strategy.

**Decide and act:** Compare the zero-shock base case with the deterministic result using the same inputs and policy. Keep reproducible seed and sampler identity for stochastic checks. Check cash-flow and discount-rate consistency, terminal assumptions, and invalid-draw behavior against the [model validation contract](fundamental-enterprise-grade-target-state.md), rather than maintaining a second gate list here.

**Boundary:** Reproducibility does not establish financial validity. A clamp or fallback must not silently change the deterministic base case or conceal ineligibility. Existing agent-hosted calculations retain their own owner until their migration is delivered.

**Verify:** Check base-case equality, repeatability, explicit invalid-input behavior, and the model's required diagnostics. Use an independently derived numeric control where practical.
