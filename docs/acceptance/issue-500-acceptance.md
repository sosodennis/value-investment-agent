# Issue #500 acceptance

## Current status, 2026-12-19

Issue #500 remains open. PR #671 remains Draft and uses `Refs #500`. The
reviewed implementation/evidence head is `d2eab5337b36ab443bc8923cc11b0d88fabd7ace`; the V33 Service runtime executed at source commit `51e40c4fec03e41aaa787efc88c29866337eab2e`.
Later commits on the branch update acceptance evidence and the review packet.

The Monorepo Contract Gates run
[50441266565](https://github.com/sosodennis/value-investment-agent/actions/runs/50441266565)
passed all 14 applicable checks at the implementation head. This includes
`fundamental-service-contract-gate` and `fundamental-service-release-gate`.
The conditional `fundamental-release-gate` was skipped. Engineering runbooks
passed at the same head in
[50441266690](https://github.com/sosodennis/value-investment-agent/actions/runs/50441266690).
The retained annual execution policy is V21. The focused owner suite passed 430
tests and skipped 5. It includes controls for undated empty-award statements and
negative preferred claims. V21 changes the coverage decision to require dated,
source-backed evidence before it admits an empty award inventory.

## Bounded CVR source-owner screen

The candidate remains Chicago Rivet & Machine Co., CIK `0000019871`, security
`CVR`, model `fcff_dcf-v2`, FY2025, with the V20 cutoff
`2026-12-16T13:02:47Z`. Retained SEC submissions select one current proxy,
accession `0000019871-26-000010`, filed April 3, 2026. The existing source
selection owners produce six unique filings: one proxy, no S-8 plan filings,
and five quarterly or current-event followups. This is below the 40-filing
limit.

The original proxy, accession index JSON, and accession index HTML were
captured with the Service's `SecEdgarSourceAdapter`. All three returned HTTP
200. Both indexes uniquely bind primary document `cvr-20260402.htm`. The proxy
reports 966,132 common shares and no other class as of its March 13, 2026
record date. It says the company did not provide stock or option awards to
named executives or directors for the periods shown. The FY2024 and FY2025
10-Ks say that the company has no equity compensation plans or arrangements.

These disclosures do not state that no awards remained outstanding at
`2025-12-31` or at the December 2026 valuation cutoff. They also do not make
the March 2026 common-share count current at the December valuation date. The
source-owner verifier found no dated, explicit outstanding-award statement.
The result is insufficient for complete award and share-role admission. The
full source identities and the verifier are in the [V32 CVR proxy screen](issue-500-evidence/v32-cvr-proxy-screen/README.md).
The independent review found no evidence or verification findings. Its result
is recorded in [`review.txt`](issue-500-evidence/v32-cvr-proxy-screen/review.txt).

CVR has no valuation-positive Service artifact. The FY2024 and FY2025 originals
pass DQC `v31.0.3`, but the Service has not admitted their parser facts as
canonical valuation roles. FY2023 remains refused by DQC. The previous formal
run also lacked approved market inputs. Damodaran ERP, industry-capital, and
terms sources were unavailable. Its BEA and Treasury observations arrived after
the frozen cutoff. A current-cutoff, source-owned preparation has not run.

## Current acceptance gaps

No trusted release, calculation, complete EV-to-equity bridge, diluted-share
result, per-share value, positive workspace waterfall, or real-artifact Decimal
oracle exists. The actual Tesla workspace partial remains a refusal control.
MSFT V28 remains blocked by the 40-filing limit for four annual periods and an
unresolved FY2026 supplemental identity. The V29 screen attributes those
limits; it does not resolve them.

The first unproved judgment for CVR is whether the Service can admit canonical
annual, capital, and share roles and source-complete award coverage from these
originals. The retained proxy does not establish dated zero outstanding
awards. The next bounded step requires an original that states the full
issuer/security award scope as of the measurement date, or source-backed
coverage evidence that proves that scope without assuming zero. A new cutoff
must follow every market-source capture. If those inputs pass, run the official
Service release and calculation, inspect the real workspace artifact, and
compare each bridge row and total with an independent Decimal oracle.

Until those gates pass, do not change the PR to `Closes #500`, merge it, or
close the issue.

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

## V33 new-cutoff CVR formal refusal

The V33 bounded slice used the same named CVR issuer/model but a new cutoff
`2026-12-19T06:06:00Z`. Four newly captured SEC originals (submissions,
accession JSON/HTML indexes, and DEF 14A proxy) passed raw hash and primary
identity verification. The source selector returned one proxy, zero plan
filings, five followups and six unique filings. The proxy still has no dated
statement that awards remained absent at the measurement date, so the V21
empty-award rule remains refused.

An isolated Service runtime then executed the official issuer preparation. The
five-annual attempt blocked with `FILING_RUNTIME_INCOMPATIBLE` and
`ORIGINAL_SOURCE_PLAN_FILINGS_MISSING`. One bounded two-annual rerun first
exposed a stale deployment trust root; after the runtime root was updated to the
current V21 mapping digest, the same rerun reached source acquisition and
returned `status=blocked`. Its two annual outcomes were `quality_status=abstain`
with DQC/EFM/mapping refusals and missing canonical capital/share roles. No
release, calculation, bridge, workspace waterfall or Decimal oracle was
produced. The exact commands, stdout, artifact digest and cleanup are in the
[V33 packet](issue-500-evidence/v33-cvr-cutoff/README.md).

V33 therefore supplies a formal refusal control at the new cutoff; it is not a
positive case and does not change the first unproved judgment: source-owned
canonical capital/share admission plus dated complete award/security scope.

## Review packet and historical evidence

The active packet retains the V21 qualification, CVR source diagnostics and
proxy originals, the MSFT V28 and V29 results, the actual Tesla partial
workspace control, and the yfinance source check. V20 remains an immutable
predecessor. The full pre-cleanup tree and its original failures remain
reachable at [verified commit `1b350f0c`](https://github.com/sosodennis/value-investment-agent/tree/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence).
The archive index records removed paths, tree identities, and the exact commit.
Historical GENC, WHLT, PRSI, and V1 through V19 qualification screens remain
available there. This packet does not present them as positive cases.

The machine-readable summary is
[`issue-500-review-manifest.json`](issue-500-review-manifest.json). Exact-head
CI at implementation head `51e40c4fec03e41aaa787efc88c29866337eab2e` passed
all 14 applicable checks before this V33 packet. The V33 evidence update requires
a new exact-head CI run. The manifest records the current implementation head,
current source disposition, and the checks that remain unrun.
