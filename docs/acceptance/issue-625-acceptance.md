# Issue 625 annual provider baseline

Status: WIP. [PR #647](https://github.com/sosodennis/value-investment-agent/pull/647) remains draft. [Issue #646](https://github.com/sosodennis/value-investment-agent/issues/646) tracks acceptance-tool integrity findings. Neither issue is delivered by this record yet.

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

Final results, costs, follow-up order, independent approvals, main delivery and cleanup evidence are pending. This WIP record does not satisfy those gates.
