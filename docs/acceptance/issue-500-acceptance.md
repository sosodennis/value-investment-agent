# Issue #500 acceptance

## Current status

Issue #500 remains open. PR #671 remains Draft and uses `Refs #500`. The current
branch contains the Fundamental Service bridge, its Core contract/client, and
the report projection. The frontend displays Service artifacts and does not
recompute enterprise value, equity value, or diluted shares.

The current retained annual execution policy is V21. It requalifies the V20
closure after the source-owned automatic award coverage fix and keeps the prior
qualification immutable. The focused owner suite passed 430 tests with 5
skips, including refusal controls for undated empty-award status and negative
preferred claims. These checks preserve refusal semantics and do not produce a
valuation-positive artifact.

The last verified source revision before this evidence cleanup was
`1b350f0ca2e7966660857e94ae226d5357571bc4`. Its Monorepo CI run
[50420621978](https://github.com/sosodennis/value-investment-agent/actions/runs/50420621978)
passed all 14 applicable checks, including `fundamental-service-contract-gate`
and `fundamental-service-release-gate`. The conditional
`fundamental-release-gate` was skipped. CI must run again after this review
packet cleanup.

There is no valuation-eligible positive artifact. No trusted release,
calculation, complete EV-to-equity bridge, diluted-share result, per-share
value, positive workspace waterfall, or real-artifact Decimal oracle exists.
Do not merge or close #500 on the partial and refusal controls.

## Frozen CVR candidate and Service evidence

The bounded candidate is Chicago Rivet & Machine Co., CIK `0000019871`, common
security `CVR`, model `fcff_dcf-v2`, FY2025 ending `2025-12-31`. The V20 formal
source-plan cutoff was `2026-12-16T13:02:47Z`. Its original-preparation,
source-plan, acquisition, and market results are indexed in the
[CVR source-feasibility record](issue-500-evidence/v30-cvr-source-feasibility/README.md).

The retained FY2024 and FY2025 original-validation artifacts pass DQC
`v31.0.3`. Their source payloads contain parser facts with candidate annual
periods FY2023 through FY2025. The FY2023 10-K remains refused under the same
DQC profile. These parser facts have not become canonical valuation roles.
The Service did not publish a source-complete preparation or an admitted
three-of-five annual-history result.

The V20 formal source plan compiled, then stopped during market acquisition.
Damodaran ERP, industry-capital, and terms sources returned `SOURCE_UNAVAILABLE`.
BEA and Treasury captures arrived after the frozen cutoff and returned
`SOURCE_NOT_AVAILABLE_AT_VALUATION`. No source snapshot or release was created.
The 25 role outcomes remain unavailable; the refusal does not establish that
the filings omit those roles. The old source-owner probe remains in the
[retained V20 qualification package](issue-500-evidence/retained-execution-v20/README.md).

A later bounded original revalidation used the pinned DQC `v31.0.3` profile.
Both FY2024 and FY2025 requests ended with `REQUEST_DEADLINE_EXCEEDED`, and the
source plan reported `ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING`. A separate
`DQC_TAXONOMY_RULESET_UNAVAILABLE` result came from an inapplicable 2020–2022
profile and does not count as a valid filing decision. Neither attempt reached
market acquisition or calculation. The exact artifact identities are in the
[V30 CVR source-feasibility record](issue-500-evidence/v30-cvr-source-feasibility/README.md).

The bounded yfinance check confirmed that the existing Core library can return
candidate current-price, market-cap, shares-outstanding, and company-beta
fields. Its `Ticker.info` result lacks the raw response hash, source observation
period, and availability time required by the Fundamental Service. Its latest
history row had no `Close` value. These fields do not replace ERP,
industry-capital, award inventory, or an admitted share denominator. The
[yfinance history refusal](issue-500-evidence/yfinance-share-history-probe.json)
remains unchanged.

## Partial and refusal controls

The actual Tesla workspace partial at
[`workspace-e9bfb90d`](issue-500-evidence/workspace-e9bfb90d/receipt.json)
remains a refusal control from its recorded implementation and runtime. It
does not prove CVR eligibility or current-head positive behavior. The current
MSFT V28 Service preparation and V29 source-owner screen remain blocked by the
source-selection limits and unresolved SEC index identity documented in their
[V28 result](issue-500-evidence/v28-msft-service-preparation/README.md) and
[V29 screen](issue-500-evidence/v29-msft-source-owner-screen/README.md).

## First unproved judgment and restart condition

The first unproved product judgment is whether a current non-root Service build
can turn the CVR FY2024 and FY2025 validated originals into admitted annual and
capital roles, satisfy the provisional history rule from actual mapped
observations, and reproduce the source-owned empty-award decision. The raw
parser facts alone do not establish any of those decisions.

Resume only after the Service can reproduce the retained originals under the
pinned DQC profile and admit the model-required roles. Capture every required
market source before a newly frozen valuation cutoff. If the official
Damodaran source or an already approved alternative remains unavailable, keep
the result refused. Once source preparation succeeds, run the official release
and calculation, inspect the real workspace artifact, and compare every bridge
total and per-share value with an independent Decimal oracle.

Issues #673 and #674 remain linked blockers. The provisional calculation path
does not relax missing-source or incomplete-capital refusals. The CVR award
rule does not claim support for complex awards, convertibles, or multiple
share classes. No #499 full inventory or #376 history study is required for
this bounded case.

## Review packet and historical evidence

The current packet retains only the active V20 qualification bundle, CVR
original diagnostics, source cases consumed by owner tests, the latest MSFT
Service/source results, the actual partial workspace control, and the yfinance
source check. The full pre-cleanup tree and its original failures remain
reachable at [verified commit `1b350f0c`](https://github.com/sosodennis/value-investment-agent/tree/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence).
The archive index records removed paths, tree identities, and the exact commit.
Historical GENC, WHLT, PRSI, and V1–V19 qualification screens remain available
there; this packet does not present them as current positive cases.

The machine-readable summary is
[`issue-500-review-manifest.json`](issue-500-review-manifest.json). Exact-head
CI, review outcome, and the current PR head are recorded in PR #671 and the
latest #500 issue comment after the cleanup commit.
