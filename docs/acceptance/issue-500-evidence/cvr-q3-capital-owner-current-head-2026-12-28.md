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
| `common_shares_outstanding` | approved, 966,132 shares | persisted decision in runtime result | 2026-11-04 | CVR security |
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

The capital fact set still lacks a model-usable non-operating-assets value, convertibles, and other share classes. The 966,132 common-share fact is dated November 4, 2026. Same-instant issuer-wide awards, convertibles, warrants, and rights inventory or complete absence witness remain unsupported. The remaining close gates include policy-bound valuation-interval propagation, trusted capital release, formal full calculation, independent Decimal whole-bridge oracle, full and refusal Workspace controls, exact-head CI and final cleanup. Issue #500 remains OPEN and PR #684 remains Draft / Refs #500.
