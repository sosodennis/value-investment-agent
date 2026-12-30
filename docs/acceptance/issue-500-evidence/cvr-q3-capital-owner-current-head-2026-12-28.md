# CVR Q3 capital owner revalidation at current head

This receipt replays the retained CVR Q3 filing through the current public
owner routes after the PR #684/main merge. It does not publish a capital
release and does not authorize valuation or per-share output.

## Exact identities

- Implementation commit `c33b5b902f845a345fe3d34a5ad3910270673191`.
- Issuer CIK `0000019871`, accession `0000019871-26-000025`, Form 10-Q.
- Measurement date `2026-09-30`, cutoff `2026-12-26T08:30:40.918930Z`.
- Raw filing SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser input SHA-256 `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`.
- Parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Current parser report artifact SHA-256 `4ccd724f2c0ef9f5e190c5c7f0844e1027bc3f364f3c34c0c68195ef69ccdaed`.
- Parser-preparation response SHA-256 `765dbb29d3265e946c3df36031acfb8ea6372ddec78a712279389750e7f5f498`.

## Public owner results

The public preparation and mapping routes returned HTTP 200. Each persisted
decision was reread from PostgreSQL-backed artifact storage and its audit row
matched the accepted outcome.

| Role | Result | Decision artifact | Period | Perimeter |
|---|---|---|---|---|
| `cash_and_equivalents` | approved, USD 633,933 | `quarterly-cash-mapping-decision-v1:5c63b118cc44bb8c533bb77121061a2bff0f92c6925e8d498136234706d4d4bb` | 2026-09-30 | issuer, consolidated |
| `common_shares_outstanding` | approved, 966,132 shares | selected balance-sheet fact, digest `ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e` | 2026-09-30 | CVR security; 2026-11-04 cover-page observation remains unselected |
| operating leases | approved, current USD 106,158 and noncurrent USD 262,787 | persisted decision in runtime result | 2026-09-30 | lease roles |
| `held_for_sale_assets` | approved, USD 179,254 | persisted decision in runtime result | 2026-09-30 | `single_observed_asset` |

Equivalent cash observations collapsed to one eligible observation digest
`ead3076598b2955bcf56f0a1ac557aa4c331ed39d58c84270010f4dda4385a1b`.
The lease result included working-capital overlap evidence for current
operating lease liabilities against total current liabilities. The held-for-
sale result retained row, alias, segment, and current-assets-parent evidence.

## Runtime and retained artifacts

- Compose project `value-investment-agent-denniswong-500-q3-current-head`.
- Service image `sha256:30cee89cd902726e969fd02f3b7210e085801ce6cf628b89d64d47223850d33f`.
- Service container `94325e224940aacff90abeb80b267fe9676d54a8b9948ffb453aa2d0f8eadbe1`.
- Service URL `http://127.0.0.1:19993`, readiness returned HTTP 200.
- Compose config SHA-256 `76b47507ec006003fc66bb7cb120c5e74ceadce4cab4c5bc5b505d44ada52d89`.
- Runtime owner output SHA-256 `c4fe94b58ff21a6838ad70e75b98223807e581bf9602b58ee4220025bd41aff5`.
- Runtime owner output bytes `72,898`.
- Artifact closure count `16`, SHA-256
  `3a5482ab2458b0615396382a3517e32495c64c1ccc7891a245943acc8cd46e88`.
- Retained runtime output and closure are stored at
  `/Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/`.

The compose project, containers, volumes, and network were removed after the
probe. Cleanup exited 0.

## Commands and exits

All commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  config --quiet
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  build fundamental-service
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  up -d --wait --wait-timeout 300 fundamental-service
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/runtime-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  exec -T -e CVR_Q3_SOURCE_REVISION=c33b5b902f845a345fe3d34a5ad3910270673191 \
  fundamental-service python - < docs/acceptance/issue-500-evidence/run-q3-share-cash-owner-probes-v47.py
```

Exit `0`. The runtime environment and overlay files are retained in the
external evidence directory. Their exact content hashes are recorded in the
verification summary.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  down --volumes --remove-orphans
```

Exit `0`.

## Product boundary

The original asset-perimeter blocker now has a source-population decision.
The first unproved product judgment is whether unresolved reported carrying
amounts have model-usable economic-value bounds and a disjoint treatment from
FCFF, tax, and lease roles. The capital fact set remains partial until a
valuation policy and interval propagation admit the dependent bridge.

The next source-backed capital role is NCI from the same filing. Cutoff-matched
common shares and issuer-wide awards, convertibles, warrants, and rights remain
separate strict gates. Issue #500 remains OPEN and PR #684 remains Draft /
Refs #500.

## Bounded asset and finance-lease owner at the current exact head

The public Service replay ran at 59c3f27c50cec47f40d13964fd07b4fd97fcd51f using the retained CVR 10-Q accession 0000019871-26-000025, raw SHA-256 fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce, parser input SHA-256 f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e, and parser fact digest ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b. The valuation cutoff remains 2026-12-26T08:30:40.918930Z.

The asset-perimeter owner admitted all 13 reported balance-sheet rows and reconciled current assets of USD 12,982,607 and total assets of USD 23,466,419. It recorded a reported carrying-amount interval of USD 0–1,741,353, bound to period 2026-09-30 and iso4217:USD. This is a classification bound on reported carrying amounts. It does not establish net sale proceeds or authorize a scalar non-operating-assets fact.

The Q3 lease owner admitted current and long-term finance leases as confirmed_absent, each USD 0, from the exact Note 7 fact digest c99f2af18eff79a546bb8a9f489a4b39320f7bf16fd320a92a58df30f48501cb. Both roles retain the dated September 30, 2026 passage and reject a parser report that contains finance-lease-liability observations.

The capital fact set is still partial, with complete_capital_claims=false, complete_award_inventory=false, and formal_release_authority=false. It now marks the two finance-lease roles eligible. Missing roles are convertible_instruments, non_operating_assets, noncontrolling_interests, and other_share_classes. Unsupported evidence includes non_operating_assets_point_value_unresolved and same_instant_all_holder_award_and_convertible_inventory.

Independent verification parsed and hash-checked all 16 artifact closure entries, verified the persisted perimeter and lease decisions, rebuilt the partial fact-set JSON canonically, checked both source-bound zero lease facts, and confirmed that no scalar non-operating-assets fact exists. The artifact closure SHA-256 is 4583c4e9e98be2f5b4ba57ea23d9ae5c547fdee5af4bbdb6ef33a90a1f7fe2d3.

Focused verification passed 134 tests. Ruff and mypy passed. The architecture guard passed. The isolated Compose runtime exited 0 and its dedicated project, containers, volumes, and network were removed with cleanup exit 0. The first public replay at 78cca97c7c retained a failed runner assertion for the newly added decision ID. A second replay at 6c02dabf24 retained the real HTML-quotation mismatch. Both cleanup attempts exited 0. The current exact-head replay passed after both owning causes were corrected.

The next owner action is NCI evidence from the same exact Q3 filing. The remaining full per-share gates include a cutoff-matched common-share denominator, issuer-wide same-instant share-claims inventory or complete absence witness, a model-linked economic-value bound and interval propagation for non-operating assets, quote policy, trusted capital release, formal calculation, a whole-bridge Decimal oracle, and Workspace full-result plus partial/refusal controls. Issue #500 remains OPEN and PR #684 remains Draft / Refs #500.


## NCI owner and complete Q3 replay at the current exact head

The exact-head public Service replay ran at 63f3fd7ccd434275799bf298547c48b271e652d3 against retained CVR 10-Q accession 0000019871-26-000025, raw SHA-256 fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce, parser-input SHA-256 f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e, parser fact digest ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b, and cutoff 2026-12-26T08:30:40.918930Z.

The exact Note 1 consolidation fact, digest 46f44fefc2d64db4fb84207c1885a79673a25bde373da33a54359219b56ac3b2, identifies the parent and wholly owned subsidiary. The owner pins that note and parser identity, checks same-instant recognized NCI claims for absence, and reconciles parent equity USD 16,536,798 plus liabilities USD 6,929,621 to assets and liabilities-and-equity of USD 23,466,419. The persisted NCI decision admits USD 0 at September 30, 2026.

The persisted asset decision retains reported carrying-amount bounds of USD 0–1,741,353 and no scalar non-operating-assets fact. The lease owner admits both finance-lease roles as source-backed USD 0 absences. Seventeen retained artifacts form closure SHA-256 5db469dd75ce6b6d9c14fdbffebda27610e0e7a18bf681142fd0bb0a51eea780. Independent readback checked every artifact content hash and canonical payload, the NCI mapping, its accounting rule and Note 1 digest, all three admitted zero roles, and partial capital fact-set state.

Focused verification passed 158 tests. Ruff, mypy, architecture guard, isolated Compose health and public-route replay passed. Dedicated Compose cleanup exited 0. The runtime tuple, cleanup receipt and canonical role disposition are retained under /Users/denniswong/.codex/issue-evidence/500-qualified/q3-nci-capital-63f3fd7ccd.

The capital fact set still lacks a model-usable non-operating-assets value, convertibles, and other share classes. The selected 966,132 common-share fact is the 2026-09-30 balance-sheet instant, bound to accession `0000019871-26-000025` and fact digest `ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e`. A 2026-11-04 cover-page observation exists in the same parser report but is not the selected denominator. Same-instant issuer-wide awards, convertibles, warrants, and rights inventory or complete absence witness remain unsupported. The remaining close gates include policy-bound valuation-interval propagation, trusted capital release, formal full calculation, independent Decimal whole-bridge oracle, full and refusal Workspace controls, exact-head CI and final cleanup. Issue #500 remains OPEN and PR #684 remains Draft / Refs #500.

Exact-head CI profiling was independently checked on run `52282951239`, head `c98eca0f3106ed086def194be2a6ea0511288121`. The Fundamental Service gate ran 11:12:55–11:44:50 UTC. Full pytest reported 7,739 passed and 872 skipped in 1,857.32 seconds (30m57s), while the following caller-boundary tests reported 20 passed in 7.50 seconds. The full Service command already uses `--durations=25`, which adds timing output without changing pass/fail semantics. Full pytest consumed about 97% of gate wall time. Keep the complete serial suite as the exact-head pre-merge gate and use affected-owner tests during development. Consider xdist or fixed sharding only after proving worker-level isolation for both PostgreSQL endpoints and deterministic reruns. No parallel-test configuration change is included here.

The later exact-head run `52412849578` passed at `8b27f860cef7bcefecab41875a471e7cb870491d`. The Fundamental Service full suite reported 7,785 passed, 872 skipped, and 6 warnings in 1,304.48 seconds (21m44s); its following caller-boundary suite reported 21 passed in 5.03 seconds. The workflow completed with 13 successful jobs and the conditional `fundamental-release-gate` skipped because no formal complete capital release exists. The slowest 25 report is available in the run log. Its top entries were the multi-process SEC ingestion contender test at 9.26 seconds, a fiscal classification test at 8.95 seconds, and four PostgreSQL artifact restart/restore cases between 6.20 and 6.89 seconds. This gives concrete profiling targets but does not by itself justify parallel execution. Preserve the serial exact-head gate until worker-level database isolation and deterministic reruns are established.

## Retained Q3 economic-value bound screen

The retained original was read from
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220/0000019871-26-000025-cvr-20260930.htm`.
It is accession `0000019871-26-000025`, primary document `cvr-20260930.htm`,
raw SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
The balance-sheet instant is 2026-09-30, currency is `iso4217:USD`, and the
frozen valuation cutoff is `2026-12-26T08:30:40.918930Z`. The retained parser
fact digest is
`ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.

For held-for-sale assets, Note 2 says the assets are “measured at the lower of
their carrying amount or fair value less cost to sell” and the company assesses
fair value less selling costs each reporting period. The balance sheet reports
USD 179,254. MD&A says CVR was taking action to sell certain H&L assets. The
owner decision records the disposal as not completed while the September 30
balance sheet still reports the asset as held for sale. This does not give a
sale price or a finite upper bound on economic proceeds. The fact digest for
the held-for-sale row is
`9dd384799fb87e09bd76a8404e1406f05113fa839e7957e20c0cfdfdc5f6ae22`; the row
overlaps operating working capital.

| Unresolved row | Source fact digest | Instant and unit | Current owner disposition |
| --- | --- | --- | --- |
| Held-for-sale assets, USD 179,254 | `9dd384799fb87e09bd76a8404e1406f05113fa839e7957e20c0cfdfdc5f6ae22` | 2026-09-30, `iso4217:USD` | Present as `held_for_sale_assets`; finite economic-value upper bound unavailable; sale incomplete; overlaps operating working capital. |
| Income taxes receivable, USD 602 | `4a9c2c5dbdda4d60f9a0ca2a814f3d046a573c20230ee1600f36e887918eaf19` | 2026-09-30, `iso4217:USD` | Present, tax classification unresolved. |
| Other current assets, USD 516,285 | `b614c25093fe05f3cd1a4bf85fa5865c1c9ae4f468eb7168fa437ff07c095da7` | 2026-09-30, `iso4217:USD` | Present, composition unitemized; overlaps operating working capital. |
| Deferred income taxes, USD 1,001,242 | `5639bf15e315a888102f43be45e444dfd449f7ff03603e2c91746df0877b2bfb` | 2026-09-30, `iso4217:USD` | Present, realizability unresolved; overlaps cash-tax treatment. |
| Deposits with vendors, USD 43,970 | `acc2af3bdf6ea788835959228566924605b0be651f8d3ee9e3ddd14262af60ee` | 2026-09-30, `iso4217:USD` | Present, recovery and lease overlap unresolved. Note 7 identifies a security deposit but does not establish its current recovery terms. |

The sum of these five unresolved carrying amounts is USD 1,741,353. This is the
asset owner's approved source-population carrying-amount upper bound. It does
not establish an economic-value upper bound. Materiality-bounded admission
requires source-supported finite economic bounds and disjoint or explicitly
bounded tax, lease, and operating-working-capital overlaps. The bridge must
propagate each attributable bound through equity and per-share values and
compare the maximum impact with a frozen, model-specific tolerance and
qualitative triggers. No universal percentage is a pass rule. A supported
range may be shown as an explicitly labeled range or partial result. An
unbounded row, unresolved overlap, or impact outside the frozen policy keeps
the dependent complete output refused. The current source-backed screen
remains NO-GO because no retained evidence supports finite economic bounds for
these unresolved rows. The strict same-instant share-claims gate is unchanged.
Issue #500 remains OPEN and PR #684 remains Draft / Refs #500.

## Period-end common-share denominator owner slice

The source is accession `0000019871-26-000025`, primary document
`cvr-20260930.htm`, raw SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`. The
pinned parser report artifact SHA-256 is
`3fa0c7c4b5fcbd02bffd32a5ca77a3781167ae8ab6d6822fb65705e6c1490483`, and the
parser fact digest is
`ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.

The same retained parser report contains an issuer-level
`us-gaap:CommonStockSharesOutstanding` fact for CIK `0000019871`, value
966,132, unit `xbrli:shares`, instant 2026-09-30, no dimensions, decimals
`INF`, consolidated scope, and unspecified security scope. Its fact digest is
`ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e`. The
report also contains 1,138,096 `us-gaap:CommonStockSharesIssued`, digest
`e291ce7b03a55b0e608b95a9f188bcfb49e28d22bdf5147e29be3156d66ddea7`, and
171,964 `us-gaap:TreasuryStockCommonShares`, digest
`e09b0a5339d18599d7996db15e0bdbbbf5f520929c573cf9e489712c33ccac53`.
`1,138,096 - 171,964 = 966,132` exactly. The filing's DEI cover-page fact
reports the same 966,132 shares on 2026-11-04, digest
`7cdefab49cf5473cec443e6cb0ab0b02c4275dc8a4c1973f43911dcd58b9beb1`.

The Q3 common-share owner now prefers the exact balance-sheet instant fact and
binds it to the DEI-listed CVR common security identity. The same parser report
retains the unselected November 4 observation, which reports the same count at
a later date. The owner refuses conflicting issuer-level 2026-09-30
observations and refuses when the issued-share count less treasury shares does
not reconcile to outstanding shares. The quarterly fact-set owner test verifies
the selected 2026-09-30 observation rebuilds as `common_shares_outstanding` for
security `CVR`.

The initial red owner run from the Fundamental Service directory was

```sh
.venv/bin/python -m pytest -q tests/test_q3_common_stock_mapping.py::test_q3_common_shares_select_period_end_statement_fact_over_later_cover_fact tests/test_q3_common_stock_mapping.py::test_q3_common_shares_refuse_conflicting_period_end_statement_facts
```

It exited 1 because the owner selected the November 4 cover-page fact and
approved conflicting September 30 statement counts. A second red run used

```sh
.venv/bin/python -m pytest -q tests/test_q3_common_stock_mapping.py::test_q3_common_shares_refuse_statement_issued_treasury_reconciliation_error
```

It also exited 1 because the owner approved a one-share issued/treasury
mismatch. After the owner fix, the affected mapping and fact-set suite used

```sh
.venv/bin/python -m pytest -q tests/test_q3_common_stock_mapping.py tests/test_quarterly_capital_fact_set.py tests/test_quarterly_mapping_operation.py
```

It exited 0 with 58 tests passed.

The owner now has the source-bound September 30 common-share denominator. The
separate same-instant issuer-wide awards, convertibles, warrants, rights, and
other-share-class inventory or complete absence witness still does not pass.
No diluted-share or per-share output is admitted by this slice. Issue #500
remains OPEN and PR #684 remains Draft / Refs #500.

## Retained Q3 share-claims scope screen

The retained primary filing was read from
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220/0000019871-26-000025-cvr-20260930.htm`.
It is accession `0000019871-26-000025`, filed for the September 30, 2026
period, and its raw SHA-256 is
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.

The visible-text search found no use of `convertible`, `restricted stock`,
`performance stock`, `equity compensation`, or `outstanding award`. The three
`warrant` matches refer to product warranty claims. The `right` matches refer
to operating lease right-of-use assets. This search is a source screen only.
The filing does not state that all holders have no outstanding awards,
convertibles, warrants, rights, or other share classes as of September 30,
2026. Silence in this original remains unknown and cannot produce a zero.

Command, from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`:

```sh
fundamental-service/.venv/bin/python - <<'PY'
from hashlib import sha256
from pathlib import Path
from lxml import html
import re
path = Path('/Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220/0000019871-26-000025-cvr-20260930.htm')
raw = path.read_bytes()
print('path=' + str(path))
print('bytes=' + str(len(raw)))
print('sha256=' + sha256(raw).hexdigest())
text = ' '.join(html.fromstring(raw).itertext())
text = re.sub(r'\s+', ' ', text)
patterns = [r'convertible', r'warrant', r'rights?', r'options?', r'restricted stock', r'performance stock', r'equity compensation', r'outstanding awards?']
for pattern in patterns:
    matches = list(re.finditer(pattern, text, re.IGNORECASE))
    print(f'\n[{pattern}] count={len(matches)}')
    for match in matches[:10]:
        start, end = max(0, match.start()-190), min(len(text), match.end()+260)
        print(text[start:end])
PY
```

Exit code `0`. The source-screen result is NO-GO for same-instant issuer-wide
share-claims admission.

## Other retained CVR share-claims sources

The retained definitive proxy is accession `0000019871-26-000010`, primary
`cvr-20260402.htm`, raw SHA-256
`5651f0b557a8c0db37f201c7afbd9724fd5252b5ad5592a926b7788f8f67b246`. Its
record date is 2026-03-13. It reports 966,132 common shares and says no other
class was outstanding on that record date. Its no-award language concerns
named executive officers and directors for FY2025/FY2024, not all holders at
2026-09-30. The retained source is `docs/acceptance/issue-500-evidence/v32-cvr-proxy-screen/proxy.html.gz`.

The retained November 20 8-K is accession `0000019871-26-000028`, primary
`cvr-20261120.htm`. The V32 source-screen copy has raw SHA-256
`c4ebcc003e3d44ab31d97649956d6f5cebf2f2d41716c6c729d75cb11da80bdc`; the
December 20 follow-up copy has raw SHA-256
`abb2338c035f189a7dcef6840d61d5779b8e3381818012e934612a08c5794ace`. They
have different bytes but the same 4,994-character visible text. It reports a
planned CEO departure and contains no equity-claim disclosure.

The retained Q1 and Q2 10-Qs are accessions `0000019871-26-000014` and
`0000019871-26-000022`, with raw SHA-256 values
`19583c0a9478a93bfc91fa09fbdb5b9effead04a0aaf93dbd6e693e642c5fb8b` and
`39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7`. Their
visible-text search found no convertible, stock-option, equity-award,
restricted-stock, performance-stock, equity-compensation, or outstanding-award
terms. Their `warrant` references are product warranty claims and their
`right` references are lease right-of-use assets. These filings do not state
complete all-holder absence.

The proxy's March record-date statement and management-only award statements,
the 8-K's CEO transition, and Q1/Q2/Q3 filing silence do not establish issuer-
wide share-claim scope at the Q3 balance date or frozen cutoff. The first
unproved judgment is source coverage, not XBRL fact selection. No retained CVR
source in the screened set provides the required same-date full inventory or
complete absence witness.

The bounded loan and convertible source preflight is recorded in
[cvr-convertible-source-preflight-2026-12-29.md](cvr-convertible-source-preflight-2026-12-29.md).
It confirms the retained Q2 and Q3 descriptions of the July 2026 CRM Funding
loan and the USD 1.5m September 30 balance. Neither 10-Q includes the executed
loan agreement. The official SEC submissions response has no separate 8-K in
the checked July 1–August 15 window. The loan evidence supports the admitted
debt fact only. It does not resolve the issuer-wide share-claims gate.

## MVP boundary and next integration contract

A local MVP prototype report exercised `CapitalBridgeEvidenceV1`-shaped
source-bound roles and the existing Decimal calculator with a synthetic
non-operating-asset interval. It reported admission of 13 roles, refusal when
`convertible_instruments` was removed, refusal on a cutoff mismatch, and exact
Decimal propagation of the interval through equity and per-share endpoints.
Its source and parser hashes were placeholders. It did not use the trusted
release repository, a retained complete capital snapshot, production release
signatures, or the public Service/Workspace path. It is technical feasibility
evidence only and creates no #500 release or calculation evidence.

The synthetic owner integration now carries a typed share-claims artifact
through the existing generic signed-release manifest and snapshot-bound bridge
consumer. The current `QuarterlyCapitalFactSetV1` remains partial and grants no
release or all-holder inventory authority. The first unproved product judgment
remains whether the exact retained CVR sources supply a cutoff-bound all-holder
witness and the unresolved economic-value evidence. No real CVR share-claims
release is admitted by this synthetic owner test.

The owner change was committed as `9c23a194696e733a06719919d9538e88cc4b6e55`.
The V53 retained annual execution successor pinned resource SHA-256
`99c07357334674f88edad40e3cbe3ab084d358c6ca40ac3b2a6e14be2202fc94` and
verified all 87 executing sources. Candidate and installed-loader replay both
reproduced 500 mappings (490 approved, 10 abstained), four saved publications,
and 20 classifications. Receipt details are under
`docs/acceptance/issue-500-evidence/retained-execution-v53/`. This qualification
protects the shared annual mapping behavior. It grants no share-claims, release,
calculation, dilution, or Workspace authority.

## Evidence-lineage invariant

The source chain for each admitted role runs from exact issuer/accession/raw
SHA-256 through parser build and taxonomy/profile/report digest, fact
concept/context/period/unit/dimensions, owner rule version/sign/rationale/
disposition, and final admission. The trusted boundary validates parser
identity and report digest once. Each owner verifies the facts it consumes.
Qualification and release replay the full retained source and report. This
keeps exact evidence reusable across owner slices without weakening the final
release check.

The formal bridge owner now emits a missing
`issuer_wide_share_claims_inventory` role when the complete source-bound
inventory or absence witness is missing. A verified scalar zero for
`convertible_instruments` or `other_share_classes` cannot fill this role. The
affected preparation remains a candidate and formal eligibility plus verified
calculation readiness remain refused. Existing history-provisional arithmetic
may still run only with this role preserved as missing and the
`ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING` limitation recorded. This preserves
the Service's established provisional path without promoting it to a complete
per-share result. The owner change is covered by the zero-scalar regression in
`tests/test_equity_bridge.py` and the preparation/readiness checks in
`tests/test_provisional_preparation_gate.py`.

The first red test was run from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service`:

```sh
.venv/bin/python -m pytest -q tests/test_equity_bridge.py::test_zero_scalar_claims_do_not_replace_issuer_wide_coverage
```

It exited `1` because the formal assessment returned `eligible` even though
convertible and other-share-class scalar facts were zero and no issuer-wide
share-claims witness existed.

The focused affected-owner command, from the same working directory, was

```sh
.venv/bin/python -m pytest -q tests/test_equity_bridge.py tests/test_provisional_preparation_gate.py tests/test_equity_award_evidence.py tests/test_valuation_preparation.py tests/test_capital_bridge_interval.py tests/test_api.py::test_valuation_evidence_read_uses_profile_roles_and_abstains_on_missing_facts
```

The final run after the API assertion exited `0` with 144 tests passed.

Exact-head CI run `52262930220` on implementation commit
`68213a25b73bef6944973ff97c7b23c5a8dbdfdf` found 16 failures in existing
Service workflows. They shared one root cause: adding the missing share-claims
role had also disabled history-provisional calculations that were previously
available under the Service's provisional contract. The owner contract now
keeps the missing role and `ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING`
calculation limitation visible in those provisional results. Verified
eligibility and verified readiness still require complete claims coverage.
The exact affected current/award/market-policy tests passed 3/3 locally, the
four preparation/public-admission/quote owner suites passed 140 with 6 skips,
and the 500 bridge/preparation/interval owner suite passed 144. A fresh
exact-head CI run remains pending for the corrected commit.

Ruff check and formatting used the repository's CI-pinned version from the
worktree root and both exited `0`:

```sh
uvx --from ruff==0.14.10 ruff check fundamental-service/src/fundamental_service/equity_bridge.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_valuation_preparation.py fundamental-service/tests/test_capital_bridge_interval.py
uvx --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/equity_bridge.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_valuation_preparation.py fundamental-service/tests/test_capital_bridge_interval.py
```

The changed service-owner modules passed mypy, exit `0`, from the worktree
root:

```sh
MYPYPATH=finance-agent-core uv run --frozen --project fundamental-service --with mypy==1.19.1 mypy --no-incremental --follow-imports=silent --ignore-missing-imports fundamental-service/src/fundamental_service/equity_bridge.py fundamental-service/src/fundamental_service/valuation_preparation.py
```

The first unproved source judgment is whether the frozen retained source set
contains a cutoff-matched all-holder inventory or complete absence witness.
The retained Q3 filing screen remains NO-GO. The new owner verifies typed
coverage against source-bound filing bytes, the SEC submission index and all
history shards, plus every indexed filing from the selected share date through
cutoff. A missing original or a present claim inconsistent with an absence
disposition refuses. Submission indexes first captured after the cutoff also
refuse, regardless of their filing-date contents. Synthetic public-canary and bridge tests passed, but no
retained CVR artifact populates this coverage. Full diluted-share/per-share
admission remains refused until this source gate and every other #500 criterion
pass.

## Public Q3 9/30 common-share owner replay

The current public Service owner replay was executed against implementation
commit `68213a25b73bef6944973ff97c7b23c5a8dbdfdf`, branch
`codex/issue-500-ev-only-entrypoint`, using an isolated Compose project
`value-investment-agent-denniswong-500-q3-share-owner-68213a25` and host ports
19943/19944. The replay used CIK `0000019871`, accession
`0000019871-26-000025`, raw SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, parser
input SHA-256
`f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`, parser
fact digest
`ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`, and
cutoff `2026-12-26T08:30:40.918930Z`.

The public route persisted approved `common_shares_outstanding` of 966,132
`xbrli:shares` at the balance-sheet instant 2026-09-30 for security `CVR`.
Selected observation digest
`ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e` is the
exact-period `us-gaap:CommonStockSharesOutstanding` fact. The parser report
also independently reconciles 1,138,096
`us-gaap:CommonStockSharesIssued` (digest
`e291ce7b03a55b0e608b95a9f188bcfb49e28d22bdf5147e29be3156d66ddea7`) less
171,964 `us-gaap:TreasuryStockCommonShares` (digest
`e09b0a5339d18599d7996db15e0bdbbbf5f520929c573cf9e489712c33ccac53`) to
966,132. The later DEI fact at 2026-11-04 remains unselected and is not treated
as the balance-date denominator.

The persisted decision is
`quarterly-common-shares-decision-v1:a064443af29b1f06abff0e8b61cbc299bb3e708bbf475b28c1b31ac9003fc2d4`.
All five public owner results and all audit rows matched. The 17-artifact
closure SHA-256 is
`e2101fbb67e1d9b93fba01f8921fbb0fda4ca06ad2be75073c894b80bf06bede`.
Independent closure verification checked every retained body against its
artifact record, the selected share fact, the reported value/period/unit, and
the issued-minus-treasury arithmetic.

The runtime tuple, owner output, closure, command receipt and cleanup log are
preserved under
`/Users/denniswong/.codex/issue-evidence/500-qualified/q3-share-owner-2026-12-28-68213a25/`.
Compose cleanup exited 0. Post-clean verification found no project, containers,
volumes, network, or port listeners owned by this run. The independent
readback command, from the worktree root, exited 0:

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/verify-q3-share-owner-v49.py /Users/denniswong/.codex/issue-evidence/500-qualified/q3-share-owner-2026-12-28-68213a25
```

The aggregate Q3 capital fact set remains partial and has not been rebuilt from
this current public decision. The all-holder award/instrument gate remains
NO-GO, so no diluted-share or complete per-share output is admitted.

## Public Q3 partial fact-set rebuild at the current bridge-gate head

The public owner chain now replays the Q3 current-debt, cash, common-share,
operating-lease, preferred-share, NCI, held-for-sale and asset-perimeter
owners through the existing `/v1/data/quarterly-capital-fact-sets` route. It ran
at service code commit `84176708b49f2bbcb1a02a7bc7a5074363814077` for the same
CVR accession, raw SHA, parser input SHA, parser fact digest, and cutoff above.
The retained current debt decision is USD 1,500,000 at 2026-09-30, artifact
`quarterly-current-debt-decision-v1:9c6eba66f5670652a22073c14f3b20eee257b8c3d68c1c1924923e746e1dc08f`.

The aggregate artifact is
`quarterly-capital-fact-set-v1:5e0e224f2bb90514224a75142512a0e67f6cde7001328fab3f77cbaffdac5e98`.
It includes the 966,132-share 2026-09-30 candidate mapped to the exact
outstanding-fact digest. The aggregate is `partial`, with
`formal_release_authority=false`, `complete_capital_claims=false`, and
`complete_award_inventory=false`. It explicitly retains
`convertible_instruments`, `non_operating_assets`, and `other_share_classes`
as missing and retains `non_operating_assets_point_value_unresolved` plus
`same_instant_all_holder_award_and_convertible_inventory` as unsupported.
There is no scalar non-operating-assets fact. The 17-artifact closure SHA-256
is `4f6ced221266bdf8f48447114a9d1288e826f0f2dccc0c661f0e6a0e14f75530`.

Independent readback verified each closure body against its retained artifact
record, matched the aggregate body to its stored digest, checked the 9/30
common-share fact and its observation digest, and confirmed all partial/no-
authority flags and missing claims. The verifier exited `0`:

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/verify-q3-capital-fact-set-v63.py /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-factset-2026-12-28-84176708
```

The verifier also checks that every referenced decision, current-debt,
asset-perimeter, parser-report, and aggregate artifact is present in the
closure; it rechecks the persisted summary digest and exact source-file hashes.
A negative probe removed the referenced asset-perimeter artifact, recomputed
the closure count and digest, and confirmed that the verifier exits `1` while
the aggregate still references the omitted decision. The original verifier
accepted that malformed closure, so this check closes a concrete evidence-
lineage gap.

The current-debt mapping, aggregate route response, runtime tuple, exact
commands, artifact closures, cleanup log, and post-clean verification are
retained under
`/Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-factset-2026-12-28-84176708/`.
Compose cleanup exited `0`, and the project, containers, volumes, network, and
port listeners are absent. The first current-head debt-owner invocation
exited `1` because a replay helper returned a tuple instead of its established
parser-package contract. The helper API was corrected and the retry passed.

The public rebuild proves the mapped common-share role reaches the existing
partial aggregate owner without changing any hard gates. The remaining first
unproved bridge integration is a trusted capital-release owner that binds
these source-bound observations to a release/snapshot and refuses the current
missing all-holder claim inventory and unresolved economic-value bounds.

An independent local CI experiment for the same baseline commit `c98eca0f3106ed086def194be2a6ea0511288121` compared serial pytest with xdist and 16-way isolated PostgreSQL shards. The environment was macOS 10-core, Python 3.12.12, pytest 9.2.0, PostgreSQL 16. Eight xdist workers sharing PostgreSQL took 474.56 and 483.28 seconds across two runs, each with one failure. One failed on concurrent creation of `snapshot_facts` (`pg_type_typname_nsp_index`); another saw a reversed history observation clock, while serial rerun passed. Shared-database xdist is therefore unsuitable as a required gate without isolation.

Two 16-shard runs used a distinct PostgreSQL primary per shard. Duration-based chunks took 455.26 seconds and had four failures; least-duration chunks took 470.37 seconds and had one failure. The latter collected the same 8,611 test IDs as the full suite, with no duplicate or missing IDs. Failures were authority/recovery timing-window or subprocess timeout cases and passed on low-load isolated rerun. Local runs had 875 skips versus 872 in the GitHub baseline. This supports a load-sensitivity hypothesis and demonstrates collection coverage for one local run, but does not establish stable GitHub-hosted runner behavior or a 10x speedup. Keep the existing exact-head serial gate required.

The next informative performance experiment is an isolated GitHub Actions benchmark at a fixed commit, using Linux full-suite durations to form 16 weighted shards with one PostgreSQL per runner and the required tracking configuration. Compare collected IDs and actual pass/skip results to the full suite, and record slowest shard, queue-inclusive wall time, runner-minutes, and repeat stability. Keep the existing required exact-head gate running until the benchmark demonstrates stable correctness. Q3 common-share owner tests (58 passed in 3.14 seconds) and NYSE quote planning tests (20 passed in 3.47 seconds) remain suitable high-frequency focused feedback.
