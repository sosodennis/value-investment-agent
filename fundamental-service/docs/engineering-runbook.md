# Fundamental engineering runbook

Use the [shared engineering runbook](../../docs/engineering-runbook.md) first. This supplement covers financial-source and calculation decisions that need domain context. The [target state](fundamental-enterprise-grade-target-state.md) owns product contracts. Use the [operations runbook](operations-runbook.md) for commands and recovery procedures.

## Separate source, execution, and publication identities

**When:** A new parser, validation policy, mapping, or build needs to process retained financial evidence.

**Decide and act:** Distinguish the captured original bytes and their hash from the execution inputs and versions, and from the published result. Reuse the exact retained original through its existing source owner. Revalidate the results affected by the changed parser, policy, or mapping, recording a new execution identity and its dependency on the original. Preserve the old result and its verdict.

When a change affects a qualified historical replay, identify its approved scope and executing dependencies before editing. Preserve the original certificate. Qualify changed execution separately through the owning approval process, using the exact retained inputs and expected outputs. Freeze executing bytes during qualification. A changed dependency requires a new qualification run; refreshing its hash alone is not evidence.

**Boundary:** Equal source bytes do not prove equal interpretation under a new parser. A build change alone does not require recapturing unchanged bytes. Neither an old passing execution nor a newly fetched URL substitutes for the exact required original. A serving read follows the [published statement contract](fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification); reprocessing belongs to an explicit preparation or audit operation.

**Verify:** Trace one result back through its execution versions to the exact source hash. Change one relevant version and check that the affected derived evidence changes identity while the original stays available. Confirm that reading a published result does not start that execution chain.

Test historical replay availability separately from ordinary saved reads and new admission. A safe replay refusal preserves a protection, but does not satisfy a promise that the qualified replay remains available. Neither a saved-read pass nor a historical replay qualification authorizes a new filing.

## Verify retained originals before adopting parser evidence

**When:** A new preparation or admission consumer uses observations from retained original-validation evidence.

**Decide and act:** Trace the observation through its parser action and document members to the captured original. At the source adapter, reuse `verify_original_integrity` and `verify_original_bytes` from the [existing integrity owner](../src/fundamental_service/issuer_release_evidence.py). Check the complete capture set required by the owning contract, including record multiplicity, URI, accession and content hash, before deduplicating or projecting observations. The [original jurisdiction adapter](../src/fundamental_service/sec_jurisdiction_source.py) demonstrates this path without adding a normalization policy.

**Boundary:** A fetched primary document and its embedded submission member can legitimately have different bytes. Matching each stored file to its claimed hash does not establish the relationship between those files. Use the existing byte policy to verify that relationship. This check belongs to preparation or explicit audit; ordinary saved reads follow the [published statement contract](fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification).

**Verify:** Exercise the affected caller with an unchanged source that uses the supported normalization and substituted source or parser evidence after recomputing outer digests. Confirm that the caller accepts the control and refuses substitutions. Test missing, duplicate, wrong-URI and wrong-hash capture records separately. A refusal caused only by a stale outer hash does not establish that the original-to-parser relationship is checked.

Before a signed candidate producer reads manifest-referenced evidence, facts, or mappings, verify the candidate signature and its deployment trust chain for the workflow, suite, and mapping approvals. In the refusal regression, use an invalid signature and guarded readers to prove that none ran. Keep a valid signed candidate control that reaches assembly.

## Check periods and values with an independent oracle

**When:** Financial values or their required disclosure identities disagree, a mapping appears to fit several contexts, or a new interpretation needs taxonomy-edition review.

**Decide and act:** Inspect the original statement, units, sign, dimensions, true fiscal dates, and point-in-time availability. Distinguish a duration from an instant and a standalone quarter from year-to-date values. Derive the expected value using independent Decimal arithmetic from the original evidence, not the production helper being checked. Preserve missing inputs as missing and record source-bound exceptions at the owning accounting policy.

Bind each expected amount and precision to the required source occurrence. For a primary statement check, require an exact primary witness before comparing narrative or supplemental occurrences. A shared QName and context do not make those occurrences equally precise. Preserve their identities and follow the [reported-precision policy](accounting-role-evidence.md#direct-observations-at-reported-precision) for secondary observations. Compatible rounding neither replaces the primary value nor resolves a source-selection conflict.

When continuing operations report a loss, equal basic and diluted weighted-average shares do not establish award absence at the share measurement date, since potentially dilutive instruments can be excluded from diluted EPS as antidilutive. Require a dated issuer-wide inventory or complete all-holder absence witness matching the denominator's measurement date, security and holder perimeter, and instrument scope.

For an unavailable row, record source disclosure and admission separately. Inspect the retained occurrence and primary-selection evidence before describing an input as undisclosed. A logical statement can disclose a value in a continuation outside the admitted physical table. Preserve the disclosed value as unadmitted, with its source reference and unresolved dependent checks. A lookup limited to the selected table cannot establish absence from the filing.

When a required original witness differs from a selected later comparative, retain both disclosure identities. Review their periods, scope, units and definitions at the owning preparation or mapping boundary before recording a relationship. Preserve legitimate source selection and the fixed original expectation. Record unsupported relationships explicitly.

When introducing or changing a taxonomy mapping, compare the complete official schema and documentation for the exact namespaces and supported editions before choosing its scope model. A concept can retain its local name while its definition adds or removes an inclusion qualifier. Keep independently varying qualifiers separate and preserve an unstated scope as unknown. Use the [canonical accounting contract](fundamental-enterprise-grade-target-state.md#10-xbrl-and-accounting-validation) for the required semantics; this review does not grant mapping or release approval.

For share-class roles, a Company Facts candidate for one class cannot establish a complete inventory or absence witness for other classes. A class-specific concept also cannot be remapped to common-equivalent shares merely because both use the `shares` unit. For example, `us-gaap:PreferredStockSharesOutstanding` does not establish the `other_share_classes` denominator role. Keep that role unsupported until the original filing evidence establishes the complete class and rights perimeter, including overlap disposition.

**Boundary:** Calendar labels do not establish a fiscal period. A valid numeric formula does not establish admissibility, source permission, or release eligibility. A real accounting exception needs its own evidence; it does not justify general HTML or CSS interpretation rules.

**Verify:** Compare both the period identity and numeric value, including a normal control and the disputed case. When disclosure versions differ, check equal amounts with different source identities. Matching numbers cannot substitute for the required accession, context or original hash. Check the original and selected evidence separately, including any supported relationship. Link the original locations and the independent calculation. Preserve a failed mapping or release verdict until its owning gate passes.

For an edition-dependent mapping, include a changed-definition case and an unchanged-definition control where available. Derive their expected qualifiers from the official definitions independently of the production mapping. Verify both the scope values and the relations they permit; equal reported amounts do not establish that the definitions stayed equivalent.

When an issuer-specific registered selector introduces a source concept outside
the normalized field's default concept, verify the entire automatic-mapping
path. A selector test can pass while proposal generation, dispatch predicates,
or generic candidate filtering still rejects or drops its observations. Add a
public-entrypoint regression for the registered original that checks the
selected concept, approved or abstained decision, eligible observation digests,
rejection reasons, and final candidate set. Include a changed-identity or
competing-total refusal control. Keep an unchanged issuer/default-concept case
to show the registration did not widen other issuers' semantics.

When verifying source reproduction for a reconciled set of financial components, test a coordinated change that keeps every reconciliation equation balanced. Confirm that the owning preparation or release boundary rejects the changed evidence against the retained original, while the unchanged control passes and retained publications stay unchanged. A balance check alone cannot detect that substitution.

## Preserve holdout meaning after a failed attempt

**When:** Evaluating a financial rule on a new company or year, or repairing a failed holdout run.

**Decide and act:** Before tuning the rule, freeze the development and holdout cases, original witnesses, expected values, denominator, and success criteria. If a holdout informs a financial rule or company exception, retain its failure, relabel it as development, and select a fresh holdout before further tuning.

If selection includes eligibility or admission screening, declare those conditions before reading financial answers. Retain every screened or attempted case and its outcome stage. Distinguish a refusal before the target accounting rule runs from a failed comparison under that rule. Report whether the passing case is an unseen issuer or an unseen year of a seen issuer, and which accounting representations it exercises.

When a terminal error names a later stage, inspect retained evidence from the preceding owners to find the first unresolved decision on that path. A release error can follow an unresolved security identity even when the original validates. Retain both the terminal diagnostic and the owning-stage refusal. Check the supported contract before classifying the refusal as correct or faulty. The error code alone establishes neither. Record later accounting checks as unexecuted.

**Boundary:** A general deployment repair may preserve semantic holdout status only when it does not tune admission or accounting from the holdout result. For example, completing a pinned official taxonomy dependency is a deployment change; adding a company-specific mapping is rule development. Record the exact change and have a nonauthor check that distinction against the evaluation contract. Preserve the original failed attempt and identify a successful retest under the repaired runtime. Do not claim first-pass success or reuse that sample as an unseen holdout in later work.

Selection conditioned on supported representations or admission does not establish random sampling, a population success rate, or coverage of untested representations. A case refused before the target accounting rule runs provides no verdict on that rule, but remains evidence about end-to-end availability.

**Verify:** Compare the rule, configuration, and oracle diffs, then rerun the required cases under one declared runtime. Report failed attempts, retests, and company-specific additions separately. Count issuer clusters as well as issuer-years; repeated years from one issuer do not establish independent company coverage.

## Trace source use through served evidence

**When:** Citations, explanations or provenance from retained research become part of an API response, saved artifact or evidence inspector.

**Decide and act:** Consult the [source-use owner](source-use-coverage.md#讀取結果), then trace each intended use through the served payload, saved data and inspector. Include nested citations and serialized evidence. Keep permission to retain or analyze an original separate from permission to display its contents. Apply output restrictions at the owning Service projection or serialization boundary, preserving internal originals and permitted source references or authored summaries.

**Boundary:** Source access, ingestion and a terms reference do not authorize every downstream use. Hiding text in the frontend leaves it in the served or saved payload. This check applies the established source-use decision; it does not grant permission or replace the source policy.

**Verify:** Inspect the actual API response, saved artifact and inspector against the admitted uses. For a scope that permits derived observations but excludes narrative display, use an allowed observation and an internal source excerpt as controls. Check that excluded narrative is absent from the output, unsupported fields are rejected at the owning boundary, and permitted provenance remains usable. Link the owning boundary test and distinguish this check from source acquisition or financial validation.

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
