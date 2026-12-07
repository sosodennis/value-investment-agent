# Issue 625 annual provider baseline

Status: VERIFIED against implementation `1c6d8531b5d84ba7f4e3de639e5a2c0b1e84543b`. All sixteen installed outcomes, twenty manifest gates, independent reviews and required implementation checks pass. [PR #647](https://github.com/sosodennis/value-investment-agent/pull/647) must pass its final head checks before normal merge. [Issue #646](https://github.com/sosodennis/value-investment-agent/issues/646) records the corrected acceptance-tool findings and stays open until delivery.

The baseline measures eight SEC US-GAAP nonfinancial issuers across sixteen fixed annual originals. It records usable publications, limitations, refusals, faults and uncertainty. It does not estimate market success or promise complete valuation coverage.

## Fixed inputs and source review

The [cohort](../../fundamental-service/tests/fixtures/provider-baseline/issue625-cohort.json) was frozen before new financial executions, SHA-256 `2d8a3aeba197efdfb78d9c0ca9e09501d02f869f99a2637b670c8109b19dec10`. Apple, Microsoft, Tesla, GM, Netflix, Walmart and Costco use FY2023 and FY2024. Uber uses FY2024 and FY2025. Each target requires all25 current-period row outcomes. Comparative columns remain in complete saved payloads but are outside this numeric oracle claim.

The [literal oracle index](../../fundamental-service/tests/fixtures/provider-baseline/oracle/index.json) binds independent original-source Decimal expectations. It preserves source occurrence, namespace, issuer, accession, exact period, unit, precision and physical location. Public fixtures contain factual observations and authored findings. Original filing bytes and prose remain in the private source evidence area.

Known controls and failures remain seen data. Apple and Microsoft FY2023 already occurred in fixtures. Uber FY2025 is seen after #622. GM and Netflix FY2024 are prior development or refused attempts. Walmart and Costco are unseen only within the checked acceptance, fixture and evidence history. No claim places this cohort freeze before the #621 or #622 rules. No target was replaced after execution.

The manifest's `financial_values_screened=false` and `production_results_screened=false` describe this metadata selection pass. They do not erase prior exposure to the named regression and development cases.

Independent source review checked all16 cases and400 row slots. The source-only census has368 numeric rows and32 bounded lookup gaps. These are source observations, not product publication counts. Supplemental fixed-zero and namespace-year scope evidence remains separate from the original oracle freeze.

The [relation expectations](../../fundamental-service/tests/fixtures/provider-baseline/relations/index.json) export the independent source review into the existing cash and equity comparator formats. They preserve amounts, scope, precision, nil, zero, absence and unresolved relations. These supplemental exports follow the installed-result review; they are not presented as an earlier complete-proof preregistration. Their index retains the original400-row oracle identity. No financial rule or original expectation changed after execution.

## Responsibility and execution boundaries

The [caller](../../fundamental-service/scripts/provider_baseline.py) owns experiment identities, command capture, batch recovery, external input validation and reports. The [observer](../../fundamental-service/scripts/provider_baseline_observer.py) runs the installed `fundamental-prepare-statements` console script and the existing ordinary reader. Explicit source audit invokes the existing integrity owner, including the complete capture set and raw-to-parser-member relationship.

Source acquisition, parser, accounting, mapping, quality, signing, publication and serving remain in their original Service owners. Production source, contracts and dependency locks are unchanged from `ea3608aeebf96a40b7da7067437130a176766459`. Cohort identifiers and locators are evidence, never production admission lists.

The [runtime tuple](issue-625-runtime.json) records the dedicated Service and PostgreSQL project. There is no unrelated application stack or browser workflow in this CLI baseline. Earlier and final executions retain their actual revision, image, helper, source and publication identities. Later tool changes recheck affected evidence without relabeling earlier financial runs.

## Rerun and investigate

Configure the installed Service through the existing [annual preparation commands](../../fundamental-service/docs/operations-runbook.md#主要年度三表). Use task-owned keys, policy, trust roots, source identity, resource pins and isolated storage. Never copy a retired token or write facts, mappings or publications to manufacture success.

The caller runtime JSON has `commit`, `image_id`, `container_id`, `compose_command`, `config_files`, `config_sha256` and `cli_flags`. `config_files` lists the exact env, statement policy and public trust files in hash order. `config_sha256` hashes their concatenated bytes. `cli_flags` holds the installed mapping evaluator, mapping version, key paths, release policy, actor, organization and timeout arguments. The runner rehashes actual configuration before each phase.

Run the fixed cohort with the installed caller:

```sh
python fundamental-service/scripts/provider_baseline.py run \
  --cohort fundamental-service/tests/fixtures/provider-baseline/issue625-cohort.json \
  --runtime /private/runtime/caller.json --output /private/evidence/runs
```

Use `--case <case_id>` for a targeted rerun. It creates a new financial store and preserves earlier attempts. Resume missing or failed read/audit phases from a completed case selection without repeating a successful cold execution:

```sh
python fundamental-service/scripts/provider_baseline.py resume \
  --cohort fundamental-service/tests/fixtures/provider-baseline/issue625-cohort.json \
  --runtime /private/runtime/caller.json \
  --selection /private/evidence/runs/<batch>/selection.json \
  --output /private/evidence/runs
```

Keep the cold request, revision, image, policy, configuration and storage unchanged. Every resumed phase receives a new execution directory. An unfinished `started.json` without a final receipt remains an interrupted attempt. Original stdout, stderr, metrics, helper bytes and receipts are never replaced.

Verify actual bytes against the fixed oracle and independent case reviews:

```sh
python fundamental-service/scripts/provider_baseline.py verify \
  --cohort fundamental-service/tests/fixtures/provider-baseline/issue625-cohort.json \
  --oracle fundamental-service/tests/fixtures/provider-baseline/oracle/index.json \
  --selection /private/evidence/runs/<batch>/selection.json \
  --review-index /private/evidence/review/case-review-records.json \
  --report /private/evidence/report.json --output /private/evidence/runs
```

The normal verifier refuses missing targets and returns exit2 for incomplete acceptance. `--allow-incomplete` explicitly produces a WIP report. A success-looking JSON with a nonzero process exit cannot establish a publication. A refusal before accounting does not receive a financial-rule pass.

The verifier defaults to `relations/index.json` beside the cohort manifest. Use `--relations <index.json>` for another explicitly reviewed relation oracle. It calls the existing cash and equity comparators after the exact original and publication identities pass. Missing relation expectations remain an unmet verification requirement.

Inspect the actual receipt and terminal output first. Confirm the case, phase, command, exit and byte hashes before investigating the owning refusal. Follow source validation and primary-scope references through the explicit audit. Preserve missing, nil, numeric zero, unsupported, conflict, unexecuted, fault and unknown states. A source-disclosed continuation endpoint outside the admitted physical table remains disclosed but unadmitted.

Export a failed case's retained classification, original validation and primary-scope evidence through their existing owners:

```sh
python fundamental-service/scripts/provider_baseline.py inspect-failure \
  --cohort fundamental-service/tests/fixtures/provider-baseline/issue625-cohort.json \
  --runtime /private/runtime/caller.json \
  --receipt /private/evidence/runs/<batch>/<case>/<execution>/receipt.json \
  --output /private/evidence/failure-investigations
```

The inspection runs against the failed command's store, preserves the actual request, helper, exit and output bytes, and performs no admission or publication. Add its `failure_audit` execution path to the selected case record. A reviewed correct refusal requires that bound investigation. A source acquisition or parser failure can stop before an original exists; retain that stage and its evidence instead of supplying an accounting verdict.

## Measurement limits

Each selected path records one observation. Earlier attempts remain separate. `wall_seconds` covers the docker-exec observer command, including Python and app lifecycle. It excludes database setup, helper and input copy, metrics retrieval, image build and stack startup. Saved-read command time is not steady HTTP latency. The observer separately records setup, the actual read method, payload serialization and app close. Startup verifies configured parser resources. An independent code-object probe confirms ordinary reading and returned-payload serialization make no resource or build-verification calls. Stage spans overlap and must not be added. HTTP and HTTPS transport counters can observe the same request. The SEC opener counter is reported separately.

Linux CPU measures the observer and waited children. Separate process and child maximum RSS values are not a simultaneous total or necessarily parser memory. Retries, external cost, manual minutes, active engineering time and CI or external waiting remain unknown where unmeasured. Shared pinned taxonomy and plugins are warm read-only resources; new financial stores perform actual source acquisition. Retained-source replay is identified separately when used.

## Observed product results

The [factual results](issue-625-results.json) contain all sixteen outcomes, every required current-period row, source/oracle references, publication and execution identities, costs and all 61 retained installed-phase attempts. The private complete verifier exits 0 with `complete=true`. The denominator is eight issuers and sixteen issuer-years. Seven issuer-years across four issuers published and completed exact repeat/read/source-audit checks.

| Issuer | First selected year | Second selected year | Independently reviewed limitation |
| --- | --- | --- | --- |
| Apple | FY2023: correct partial, 24/25 reported | FY2024: correct partial, 24/25 | Separate FX is unavailable; full FX and cash composition remain unresolved. |
| Microsoft | FY2023: correct partial, 25/25 | FY2024: correct partial, 25/25 | Four cash scope/composition relations remain unresolved despite reported row values. |
| Tesla | FY2023: correct complete, 25/25 | FY2024: correct refusal | FY2023 passes the declared row profile, five cash and four balance checks. FY2024 submission-header DE conflicts with exact-original DEI TX; accounting does not run. |
| GM | FY2023: correct refusal | FY2024: correct refusal | Source operating income is revenue minus `OperatingExpenses`, outside the admitted direct `CostsAndExpenses` representation. |
| Uber | FY2024: correct partial, 14/25 | FY2025: correct partial, 19/25 | FY2024's three cash activity anchors span physical tables 35/36, so all seven cash rows are unadmitted. FY2025 admits five cash values in table 36; opening/closing balances disclosed in continuation 37 remain unadmitted. Cost/gross profit, inventory and PPE also remain unavailable. |
| Netflix | FY2023: correct refusal | FY2024: correct refusal | FY2023 needs a five-child expense frontier. FY2024 first stops on duplicate eligible income anchors in operations table 32 and Note 12 table 75. These are distinct limitations. |
| Walmart | FY2023: correct refusal | FY2024: correct refusal | FY2023's document-set scan hits the existing XML depth bound in a nonfinancial exhibit, before taxonomy selection. FY2024 leaves net sales versus total revenue unresolved; USD642,637m net sales plus USD5,488m other income equals USD648,125m total revenue. |
| Costco | FY2023: correct refusal | FY2024: correct refusal | Exact originals validate, but `$.005` in the security title is outside automatic title matching. Underlying `HISTORICAL_SECURITY_SELECTION_REQUIRED` precedes accounting. Terminal `STATEMENT_RELEASE_ORIGINALS_MISMATCH` is misleading; no wrong original or canonical fact was established. |

Counts are one correct complete publication, six correct partial publications and nine correct conservative refusals. Independently adjudicated wrong acceptance, wrong refusal, system fault and unverified counts are each zero within these sixteen cases. These observations do not establish a zero-error guarantee or market success rate. The complete claim covers the declared current-period row profile; it does not cover all capital claims or valuation. Every publication remains inactive and valuation `not_evaluated`; only Tesla FY2023 has verified statement quality.

No company-specific production code, manually supplied financial value, direct fact/mapping/publication write or financial-policy change was used. A new company/year requires source/case metadata and compatible pinned resources. A later filing may introduce another unsupported representation; this cohort does not guarantee automatic support for the next year. Neither unreviewed financial rules after a refusal nor comparative numeric columns receive a PASS.

## Actual cost observations

Each selected phase has one observation. HTTP below is the SEC opener count; parser counts include the observed parser bindings. The seven repeats and reads each perform zero HTTP/parser work. Repeats still execute other expensive preparation/reproduction work; output idempotence does not imply a fast repeat.

In these repeats the inclusive release-verification span ranges from 93.651 to 1,055.511 seconds and contains substantial primary-selection/proof work. Those nested spans explain why avoiding HTTP/parser work still leaves a long repeat. They overlap and are not an exclusive CPU breakdown or an optimization estimate.

| Case | Cold exit | Cold command s | HTTP/parser | Repeat command s | Saved-read command s | Reader method ms |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Apple FY2023 | 0 | 543.364 | 7/2 | 351.686 | 4.798 | 68.065 |
| Apple FY2024 | 0 | 569.725 | 7/2 | 363.495 | 5.742 | 81.781 |
| Microsoft FY2023 | 0 | 1552.751 | 7/2 | 1108.464 | 5.688 | 140.095 |
| Microsoft FY2024 | 0 | 1409.756 | 7/2 | 1031.363 | 4.986 | 67.152 |
| Tesla FY2023 | 0 | 790.567 | 7/2 | 531.630 | 6.345 | 105.429 |
| Tesla FY2024 | 2 | 133.271 | 7/2 | not reached | not reached | not reached |
| GM FY2023 | 2 | 453.308 | 7/2 | not reached | not reached | not reached |
| GM FY2024 | 2 | 484.976 | 7/2 | not reached | not reached | not reached |
| Uber FY2024 | 0 | 318.046 | 7/2 | 125.920 | 5.335 | 48.805 |
| Uber FY2025 | 0 | 960.104 | 7/2 | 619.716 | 6.719 | 66.691 |
| Netflix FY2023 | 2 | 227.397 | 8/2 | not reached | not reached | not reached |
| Netflix FY2024 | 2 | 286.771 | 8/2 | not reached | not reached | not reached |
| Walmart FY2023 | 2 | 10.373 | 5/0 | not reached | not reached | not reached |
| Walmart FY2024 | 2 | 247.892 | 7/2 | not reached | not reached | not reached |
| Costco FY2023 | 2 | 91.693 | 6/2 | not reached | not reached | not reached |
| Costco FY2024 | 2 | 105.895 | 6/2 | not reached | not reached | not reached |

The JSON retains overlapping stage times, caller/child CPU, separate RSS peaks, startup/method/serialization/close spans, explicit audit costs and all receipt/control digests. Seven saved reads return the exact full saved response with all fifteen forbidden counters zero. Eleven exact helper versions have successful bounded cold controls, including actual parser aliases. Startup resource verification is separately demonstrated; ordinary read and serialization do not repeat it. Retries, paid external cost, manual minutes, active engineering minutes and CI/external waiting were not measured and remain unknown. A nonzero exit's short duration is not a financial correctness result.

## Follow-up order and cost assumptions

Start with [#639](https://github.com/sosodennis/value-investment-agent/issues/639). Its boundary directly limits two Uber years in this cohort. Next assess [#648](https://github.com/sosodennis/value-investment-agent/issues/648), then [#632](https://github.com/sosodennis/value-investment-agent/issues/632). This is a proposed implementation order, not an implementation commitment.

The estimates below are planning judgments, not measured engineering costs. One engineering day means eight active hours and excludes CI/external waiting. They assume the existing parser, integrity, proof, release and read owners remain in place, independent source fixtures can be reused, and work remains limited to a generic representation with conflict/refusal controls. Review the first source-proved design after one active day; re-estimate if those assumptions fail.

| Order / owner | Observed affected samples and benefit | Protection, risk and restart condition | Initial / continuing estimate |
| --- | --- | --- | --- |
| 1. #639: primary/cash proof owners | Uber FY2024/FY2025: 2 years, 1 issuer. Potentially admits seven plus two disclosed cash rows. Dependent relations still require separate scope/composition proof; other unavailable rows remain. | Existing physical-table refusal prevents unsupported joins. Risk is combining unrelated tables or incompatible cash scopes. Proceed when generic continuation identity can be proved; stop if it needs issuer/table/hash exceptions. | 3–6 engineering days; 0.5–1.5 days per newly encountered continuation shape or relevant resource/profile change. Frequency and actual maintenance effort are unknown. |
| 2. #648: registered revenue/accounting representation owner | GM FY2023/FY2024: 2 years, 1 issuer. May clear the direct operating-expense-total boundary. Downstream publication and quality are still unexecuted. | Current refusal protects cost meaning. Admit the source-proved two-child representation without reinterpreting expense totals as cost of revenue. Restart with literal original/Decimal and conflict negatives. | 2–4 days; 0.25–1 day per relevant representation/profile change. No measured cost yet. |
| 3. #632: primary statement selection owner | Netflix FY2024: 1 year, 1 issuer. Can remove the operations-versus-note ambiguity. Netflix's expense frontier remains an independent possible next refusal; publication benefit is conditional. | Current ambiguity guard is correct. Risk is choosing a note or duplicate by first success/numeric equivalence. Restart with generic role/statement-boundary evidence and an independent new case. | 2–5 days; 0.5–1 day per new duplicate/continuation shape or resource/profile change. No measured cost yet. |

Other observed limits remain deferred here. Netflix FY2023's expense frontier and Walmart FY2024's net-sales/other-income representation belong to the registered revenue/accounting representation owner. Walmart FY2023's exhibit scan belongs to inline document-set selection. Costco's title spelling belongs to original identity selection, and its terminal-error attribution belongs to the statement release builder. Tesla FY2024's conflict belongs to jurisdiction classification. Apple/Microsoft cash scope limits belong to primary/cash proof owners. All retain their source/attempt evidence and independent assessment. Their implementation and maintenance cost are unknown until scoped; budget 0.5–1 active day for an owning-layer design and affected-consumer assessment before a delivery estimate. Reopen only for a concrete provider need and generic contract-supported fix. Preserve current fail-closed behavior and existing publications. No issue-specific exception, arbitrary extension interpretation or financial-sector expansion is proposed.

Walmart FY2023 stops before namespace/runtime selection because an unrelated exhibit exceeds the document-set depth bound. It does not establish a missing DTS resource. [#507](https://github.com/sosodennis/value-investment-agent/issues/507) remains a separate retained-source/resource acceptance issue, with its previously delivered overlap preserved. Deferred #339, #350 and #376 are unchanged.

## Verification and independent review

The comparator rejects absent inputs, error-only/mixed outputs, nonzero exits pretending success, wrong case/phase/execution/bytes, equal-count identity swaps, incomplete/duplicate source witnesses, changed commands/storage/containers, missing counters, incomplete or altered failure artifacts and mismatched refusal reviews. Actual complete, partial, absent-cash-proof, disclosed-continuation and refusal controls pass. The focused tool/policy run has 51 passing tests with actual retained controls enabled. CI can skip only the explicit private-evidence controls; their installed local receipts remain required evidence.

Independent reviewer evidence, retained privately under `issue-evidence/625/review/`:

- `final-source-review-v1.md`, SHA-256 `92d1401fb488e929451d2dd1f6680f077cf038f863b130d4ca73a2a3251afad8`: original/Decimal, scope and all sixteen classifications.
- `tools-final16-acceptance.md`, SHA-256 `7f8f23ba5e2e742a01d0af078caa27626ba58a54a3a88d230b87523d61aee919`: full comparator/receipt/review-index consistency and #646 corrections.
- `measurement-final-v2.md`, SHA-256 `718ab850cd5e36d0c9aeba66e9879c1edb58c0dd00df8d832e543a36b87d13dd`: exact phase bytes, all sixteen cost slots, helper controls and unknown costs.
- `recovery-independent-review.md`, SHA-256 `3240e8c26bff2cdad5cfbf029a7aeef7b20da5b76bcbca836f449578262e3001`: twenty database restores, both volume archives, seven exact readbacks and removal of temporary restore resources within the stated same-cluster scope.

Production source, SQL, contracts and locks remain byte-identical to `ea3608aeebf96a40b7da7067437130a176766459`. Actual financial commands keep revision `4fd62cc71f15845c1d655a5a412ebc395f70d773` and their original helper/image/config identities. Later offline-tool checks revalidate actual retained bytes. The 334-file installed inventory proves the broader installed tree; canonical preflight checks its declared 276 Python files. This avoids relabeling old runs as new executions.

New owner/consumer checks pass 152 tests with two explicit skips. Earlier full Service CI passed 7,109 tests with 868 skips; its unchanged production/replay inputs remain applicable only through the recorded changed-input assessment. New tool inputs, fixtures and policy routes have their own focused checks. Final required CI must pass on the delivered PR head. Historical #612/#613/#621/#622 replay receipts retain their original version and outcome identities and do not count toward these sixteen new cold executions.

## Recovery and retirement

The private recovery record `recovery/fac6c9bb-3b01-4128-8588-62e9e13c3a4d/report.json` verifies logical dumps/restores of all twenty task-owned databases, complete row counts/content hashes for every restored user table, and exact ordinary saved reads for all seven selected publications with fifteen forbidden counters zero. Both Service-data and parser-scratch archives were extracted and every regular file rehashed. Roles are separately backed up privately; restore testing retains the same cluster's original roles and ACLs and does not claim blank-cluster role recreation.

Preserved recovery setup failures include a read-only destination, copied-file ownership and an interrupted Docker connection. The corrected recovery uses a dedicated temporary content subtree and temporary databases; it never replaces original case stores. All temporary restore databases and the content subtree are removed after verification. Actual mount ownership and the original bystander inventory are retained. Only the dedicated two-container project, its three volumes/network, owned image tag, branch and worktree may be retired after main delivery. Shared #612 parser resources and other projects remain retained.

Main merge, issue closure and resource retirement are recorded in [#625](https://github.com/sosodennis/value-investment-agent/issues/625) and [PR #647](https://github.com/sosodennis/value-investment-agent/pull/647) after they occur. This record establishes implementation acceptance; the final head checks remain a merge gate.
