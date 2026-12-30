# Issue #500 acceptance

## Current close criteria

[#500](https://github.com/sosodennis/value-investment-agent/issues/500)
covers a real numeric partial valuation and incomplete-evidence control
through the public Fundamental Service and normal Workspace entry.
The acceptance uses CIK `0000019871`, security `CVR`,
model `fcff_dcf-v2`, measurement date `2026-09-30`, cutoff
`2026-12-26T08:30:40.918930Z`, and the retained source set. The two verified
foundations are the three-year operating release with the 966,132-share
denominator, and the existing conditional EV artifact with Workspace readback.
Both must be exercised in the final acceptance.

1. Produce a real Service artifact with conditional EV, assumption-labeled
   equity value, and a basic-share per-share scenario. Retain the issuer,
   security, model, cutoff, source, release, input and output identities,
   admitted role lineage, versioned assumptions, and applicable market policy.
2. Use real incomplete evidence to show that verified eligibility is refused
   while a numeric scenario and meaningful dilution sensitivity remain
   available under explicit permitted assumptions. Preserve unknown claims
   without zero-filling. Identify which endpoints have evidence bounds and
   which represent assumptions. Keep input, release and calculation guards.
3. Save the official results through the normal Workspace entry and check
   persisted readback and browser display for both the scenario and the
   incomplete-evidence control. Compare values, assumptions, unknowns,
   sensitivity and labels with the Service response.
4. Independently recompute EV, equity, share denominator, per-share value,
   sensitivities and rounding with Decimal from the real scenario inputs.
5. Record affected owner and contract tests, independent machine review, the
   applicable exact-head CI, runtime tuple and cleanup. Merge after the
   controls and the current GitHub acceptance checklist pass. Keep #500 open
   and #684 Draft with `Refs #500` while an acceptance criterion remains open.

[#674](https://github.com/sosodennis/value-investment-agent/issues/674)
owns the source-complete diluted per-share control, including its own frozen
inputs, reconciliation of capital roles and share claims, trusted calculation, saved
Workspace result and independent bridge oracle. The earlier 7-of-17
checklist and issuer screens below document the historical scope.
`supported_history_threshold=null` and the #376 deferral still apply.

The [numeric CVR Workspace control](issue-500-evidence/cvr-numeric-workspace-control.md)
records the public Service result, saved Workspace artifact, and independent
Decimal replay for the current scope.

## Historical status, 2026-12-29

Issue #500 remains OPEN. PR #684 remains OPEN, Draft, and `Refs #500`. The
issue still has 7 of 17 acceptance items checked. The most recent completed
exact-head run was Monorepo Contract Gates `52576201191` on
`12742091dd6ba8a43e179bcc954efb8572358a04`. Fundamental Service reported
7,803 passed and 872 skipped in 1,453.10 seconds. The typed caller boundary
reported 21 passed in 5.02 seconds. `fundamental-release-gate` was conditionally
skipped because no complete formal capital release exists. This run does not
establish a new #500 product acceptance item.

## Precision Optics debt-lineage screen, 2026-12-30

The retained POCI packet now includes ten Main Street Bank debt and waiver
originals from accessions `0001683168-21-004762`, `0001683168-23-003966`,
`0001683168-24-006760`, and `0001683168-26-007462`. Their raw hashes pass the
source verifier. A lexical screen found no `convertible`, `conversion`,
`convert into`, or `exchangeable` wording in those contract bodies. That result
does not prove issuer-wide absence. The Q3 filing cites a May 17, 2022 first
amendment that is missing from the retained packet, so the debt contract chain
is incomplete. The current share-claims owner also refuses enumerated
`instrument_refs` because the owner contract has no calculation owner for those
contract instruments. POCI remains NO-GO at `convertible_instruments` and no
#500 checklist item is newly checked. The detailed hashes, owner diagnostics,
commands, and stop condition are in the [POCI source preflight](issue-500-evidence/poci-share-claims-preflight-2026-09-30/README.md).
The source verifier and affected share-claims suite passed 38 tests; exact-head
CI for the recorded audit head was pending.

Nocopi Technologies (`NNUP`, CIK `0000888981`) was preflighted against retained
2026 Q2/Q3 originals and its May 18 purchase-agreement exhibit. Its September
30 10-Q reports 11,906,664 common shares, 20,000 unvested RSUs, and zero issued
preferred shares. The only broad claims-absence statement is in an unexecuted
`FORM OF STOCK PURCHASE AGREEMENT` dated May 18. The first unproved category is
`convertible_instruments` at September 30. NNUP is NO-GO and its positive tuple
is unfrozen. The exact original hashes and source-owner disposition are in
[`nnup-share-claims-source-preflight-2026-09-30`](issue-500-evidence/nnup-share-claims-source-preflight-2026-09-30/README.md).
Electro-Sensors (`ELSE`, CIK `0000351789`) was then screened using its executed
merger agreement, 2025 10-K, and March 31 Q1 10-Q. The agreement and Q1 report
3,532,423 common shares, 110,000 options, and 52,500 RSUs at March 31. The
agreement's no-other-rights wording is dated April 20, and its referenced
complete Schedule 3.2(a) is absent from the SEC filing index. The first
unproved category is `convertible_instruments`; exact option grant terms are
also missing. Electro-Sensors is NO-GO, with no tuple frozen and no new #500
acceptance item checked. Its originals and receipt are in
[`electro-sensors-share-claims-source-preflight-2026-03-31`](issue-500-evidence/electro-sensors-share-claims-source-preflight-2026-03-31/README.md).
The targeted SEC capitalization screen then identified Track Group (`TRCK`,
CIK `0001045942`) as a same-date source candidate. Its FY2026 10-K, accession
`0001437749-26-040556`, raw SHA-256
`9b958377aae273b9114044395e7c5b2bf488690928570433dea144c0bdc3b53d`, reports
46,065,185 common shares, zero preferred shares, no options, and exact PIPE
warrant terms. It conflicts on the Chatham prefunded warrant count at
2026-09-30: 1,200,389 in the narrative and 1,079,108 in the financial-note
table. Track Group is NO-GO at the `warrants` owner, and no positive tuple is
frozen. Its source and conflict receipt are in
[`trck-share-claims-source-preflight-2026-09-30`](issue-500-evidence/trck-share-claims-source-preflight-2026-09-30/README.md).

Exact-head Monorepo Contract Gates run `52527313797` completed successfully on
that head with all 13 applicable jobs passing. Fundamental Service reported
7,794 passed and 872 skipped in 1,825.59 seconds; the typed caller boundary
reported 21 passed in 7.18 seconds. `fundamental-release-gate` was conditionally
skipped because no complete formal capital release exists. Engineering runbooks
run `52527313754` passed. These checks do not establish a real-issuer complete
valuation or authorize issue closure.

The current local owner slice narrows the single-common-class absence rule to
non-condensed balance sheets after checking SEC Regulation S-X. Its five
focused Service suites passed 198 tests in 8.96 seconds. The retained SCIA Q3
original verifier records an XBRL share-count conflict and a NO-GO candidate
disposition. SCIA FY2025 source preflight stops at the first unproved
`convertible_instruments` category.

The SCIA FY2025 retained source was later replayed through the current
share-claims owner. Its comparative EPS table reports zero options for 2025
and 5,945 for 2024. The owner now scopes that table to the selected year and
does not treat expired-plan or grant-authority language as outstanding award
evidence. The focused owner suite passes 43 tests. SCIA remains NO-GO at
`equity_awards` because a complete issuer-wide award absence witness has not
been admitted. No #500 acceptance item changed.

Exact-head Fundamental Service run `52549062165` on PR head
`4335f7c019f2ff9c800ef35b887efac8fad823c5` failed 12 tests after 7,788 passed
and 872 skipped. The common failure was a stale V64 deployment qualification
after `equity_coverage.py` changed. Commit `5c4c44b675b8ef3e6d23f9fe98ddaae7049a5fe8` installed V66 as a direct
successor to V64. V66 candidate and installed-loader replays matched 500
mapping decisions (490 approved, 10 abstained) and four historical
publications with 20 classifications. V67 is now prepared as a direct
successor to V66 with the same 87-source execution closure. Its candidate
mapping and historical replays passed with the same 500 decisions and four
publications / 20 classifications. The V67 loader owner suites passed 83 tests
in 1.91 seconds, and Ruff plus format checks passed. Installed mapping and
historical replays passed on clean commit
`77841dca2e937f9e4d7230e8ee4a7c6b9126f1a1`. The verifier returned
`PASS_CANDIDATE_AND_INSTALLED_LOADER` for resource SHA
`34a632c43464b7fc2218718897c43da3548f4b29c61d3cb8fca890d554895422`. The
affected Service owner set passed 83 tests in 2.54 seconds on that installed
worktree. Exact-head Monorepo Contract Gates run `52564486113` completed
successfully on `fa194405fae7ff3ef9b3fdbdf201c4f07aa5c49b`. The Fundamental
Service suite reported 7,803 passed and 872 skipped in 1,286.19 seconds. The
typed caller boundary reported 21 passed in 5.14 seconds. Every applicable
check passed. `fundamental-release-gate` was conditionally skipped because no
complete formal capital release exists. This run verifies the V67 engineering
head and checks no new #500 product acceptance item.

At checkpoint `4e3f48f0dbb9b46667f6ecef9f0660bbdd462e6`, the focused Service
owner/API set passed 380 tests with 5 skips in 32.86 seconds. After the SCIA
share-claims owner change and V64 installation, the affected Service set
passed 383 tests with 5 skips in 34.36 seconds, including the retained loader
suite. The Core caller suite passed 44 tests in 1.78 seconds, and the Workspace
output suite passed 25 tests in 2.91 seconds. The runbook checker tests passed
20 tests and the reference scan checked 127 local references with 0 errors.
Ruff, format-check, mypy on `equity_coverage.py` and
`retained_annual_mapping.py`, the active retained-verifier tests (13 passed in
111.61 seconds), and `git diff --check` passed. The full Service suite was not
run on this local head.

The previous checkpoint head was `5da371fa32d1eff4ad6ebad6c5d8791761ba7ec6`; its
Monorepo Contract Gates run `52253910772` completed successfully, with the
separate `fundamental-release-gate` conditionally skipped. That run predates
the share-claims owner change documented below and does not verify it. The
first share-claims implementation was pushed at
`68213a25b73bef6944973ff97c7b23c5a8dbdfdf`. Its exact-head CI run
`52262930220` failed 16 Fundamental Service tests because it also disabled the
established history-provisional calculation path. The owner contract was
corrected to preserve provisional calculations with the missing share-claims
role explicitly retained, while verified eligibility and calculation
readiness still refuse. The corrected owner was later covered by exact-head
runs `52327133817` and `52334272374`, which passed all applicable jobs.
`fundamental-release-gate` remains conditionally skipped because a complete
formal capital release has not been produced.

The frozen CVR operating release now admits three aligned annual FCFF periods,
including D&A and cash capex, with 18 annual period-role rows reconciled to
retained originals. The retained Q3 owner path also has a source-bound
September 30 common-share observation of 966,132, reconciled as 1,138,096
issued less 171,964 treasury shares. These owner results do not establish a
complete same-date issuer-wide inventory of awards, convertibles, warrants,
rights, and other share classes. The Q3 fact set remains partial and has no
formal capital-release authority.

The retained Q3 asset evidence bounds reported carrying amounts at USD 0 to
1,741,353. It does not establish an economic-value upper bound. A local
prototype report demonstrated typed missing-role/cutoff refusal and Decimal
interval endpoint propagation against synthetic bridge inputs. It did not
exercise the trusted release repository, a retained complete capital bridge,
or a formal calculation, so it is feasibility evidence only.

Candidate interval replay now reconstructs both endpoint inputs from one base
input and the asset bound. The readback tests recompute an upper endpoint
with a different WACC or diluted-share denominator and reject the resulting
artifact even when it has matching input and calculation digests. A normal
range survives JSON readback and matches the independent Decimal calculation
at both endpoints. The tests use synthetic inputs. A source-supported formal
range still requires a trusted release that admits its source-bound economic-
value decision and required share-claims coverage. Separately, every partial,
range, or refused result must expose a clearly labeled assumption-based numeric
scenario while those owners remain unresolved.

The interval calculation checks the role declarations against the FCFF
requirements before using row status. Removing a declaration and its row
previously let the caller compute candidate endpoints despite a missing role.
Five public calculator regressions exercise omitted current debt, convertibles,
issuer-wide coverage, award inventory, and quote. All five reproduced the bypass
before the fix. With commit `98be2f5ac7c191a525017fc1743846e83411cb2c`, the
interval, bridge, award evidence, non-operating asset, and provisional preparation
suites passed 106 tests in 7.16 seconds. The existing evidence-backed quote
`not_applicable` path remains eligible for the candidate calculation. The
retained annual executing-source closure excludes the changed interval module.

From `/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`, run:

```sh
fundamental-service/.venv/bin/python -m pytest -p no:cacheprovider -q fundamental-service/tests/test_capital_bridge_interval.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_equity_award_evidence.py fundamental-service/tests/test_non_operating_assets.py fundamental-service/tests/test_provisional_preparation_gate.py
```

The command exited 0. CI-pinned Ruff check, format check, and mypy on
`capital_bridge_interval.py` also exited 0.

The typed share-claims owner now has synthetic release-bound tests through the
existing generic data-release manifest, canary, and capital-bridge role. The
first unresolved requirement for the full positive control is a separate
issuer whose original sources can establish complete same-date share-claims
coverage. Use frozen CVR for the conditional EV and refusal controls. The
positive control also needs its own complete capital evidence, market policy,
trusted release, formal calculation, and Workspace readback.

The `issuer_wide_share_claims_inventory` bridge role now blocks verified
eligibility when no all-holder inventory or complete absence witness exists.
The existing history-provisional calculation path remains available only with
that missing role and limitation preserved in its typed bridge evidence. It
does not produce verified calculation readiness. The zero-scalar regression
proves that `convertible_instruments=0` and `other_share_classes=0` do not
satisfy complete claims coverage.

The new `EquityDilutionEvidenceV3` owner path carries a typed, source-bound
all-holder category disposition in the existing `DataReleaseManifestV1` artifact
references. Admission replays the exact common-share fact, all retained filing
bytes, dated category passages, the SEC submissions index, every indexed history
shard, and every filing from the selected share date through the valuation
cutoff. A missing original, stale submission scope, passage/date mismatch, or
conflicting present-claim disclosure refuses. Complete coverage with a present
claim lacking supported bridge arithmetic keeps the bridge role `unsupported`.
The existing signed empty-award review is still verified independently.
The SEC submissions index and history shard identities also have to be
available and captured by the frozen cutoff.

At the prior V53 checkpoint, the owner suite passed 374 tests with 5 skips.
The new share-claims tests use
synthetic inputs and include the public `DataReleaseCanaryRunner` path. They do
not establish CVR source coverage, a trusted real capital release, a complete
calculation, diluted per-share value, Workspace acceptance, or #500 closure.
Ruff, formatting, mypy, and diff checks passed. No full Service suite, exact-head
CI, Service release, calculation, or Workspace run was performed for this
owner slice. The V53 installed-loader successor replay also passed its 500
mapping decisions and four historical release replays. It requalifies the
retained execution closure that changed in the share-claims owner slice, but
does not establish CVR share-claims source completeness or any full valuation
output.

The V54 source closure was frozen from implementation revision
`12c9221ffaefa9e42978fb7c90cb4f7a831c6086`.
V54 is now the active retained annual execution qualification and directly
preserves V53 as its predecessor. Its resource SHA-256 is
`4e3ed9f6103479862a7a52f7cb0d8b3b1863a34a9661d39a5fb60b9ff29d82b8`, with
87-source closure digest
`395a693c7f0ce1b282974e05c1e31031ae73c4a35a52e8a5a822fd76e1db5e7e`.
The V54 verifier reproduced 500 mapping decisions, 490 approved and 10
abstained, plus four historical publications and 20 classifications.

The current-deployment verifier test now exercises V54 only. Its prior V53
positive case ran the archived verifier against the active V54 loader and
refused because V53 is no longer the approved current deployment. V53 remains
covered by predecessor and refusal checks. The affected owner suite passed 437
tests with 5 skips. Mypy, Ruff, format, and the V54 verifier passed.

At the historical V55 checkpoint, implementation head `b47e94432ff20e422e8edca883db2011e4955d12` passed 454 affected owner tests with 5 skips. Exact-head run `52407025973` completed all 14 applicable jobs successfully in 36m18s. The full release gate was conditionally skipped because no formal complete capital release existed.

The quote source screen found that Massive's free Stocks Basic plan is labeled for individual use. Its captured Individual Terms prohibit employer or organizational use and providing a service or application to other users. This cannot support quote admission in the current Service and Workspace deployment. The Business plan is a paid route outside the existing #493 public-free source scope. No quote data was captured. The exact rights and endpoint receipt is in [the CVR quote rights screen](issue-500-evidence/cvr-massive-quote-rights-screen-2026-12-29.md). This rules out one source for the current deployment and leaves the 2026-12-24 close and approved quote admission missing.

Quote admission is consumer-dependent. A complete issuer-wide empty award
inventory may use the existing `empty-award-inventory-no-quote-v1` path, which
marks `valuation_date_common_share_quote` not applicable while retaining the
source-bound WACC and terminal-value inputs required by the approved market
policy. Any nonempty award inventory continues to require a qualifying quote
for treasury-stock dilution. A quote is also required when the selected model
or policy consumes a market price directly. This clarification does not relax
the cutoff, rights, or source-identity requirements and does not create a new
zero-price award policy. #503 remains the owner for market-comparison and
price-consuming paths.

V64 is the active retained annual execution qualification. It directly
preserves installed V63 and revalidates the 87-source closure with
`equity_coverage.py` as the only changed executing source. Candidate and
installed-loader replay each reproduced 500 mapping decisions, 490 approved
and 10 abstained, plus four historical publications and 20 classifications.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER` with resource SHA
`393519932268d82c5481e914c1daaba371a5f829d591ebace9c15f5df235c8b7` and
closure digest `cad0da5a3c29af448d0b261c7d0fd6870ea696aa5433ed5b39c2e572d4f61e83`.
The [V64 replay receipt](issue-500-evidence/retained-execution-v64/README.md)
records exact commands, identities, digests, and installed resource.

V63 preserved installed V62 and changed only `equity_coverage.py`; its
qualification resource SHA is
`0c50a56a3880e1fadcd4b532661d75d7689f46c8a45ede8346df4caf3a60f944`. V64 is
the active successor because its conflict scan distinguishes weighted-average
EPS dilution activity from an as-of instrument inventory.
The copied V57 working packet has a mismatched predecessor identity and source
hashes, so it remains unqualified and is not used by the runtime loader.
Neither retained annual qualification is a positive valuation result or a
#500 acceptance item. CVR remains the conditional EV and refusal control.
Positive preflight still requires an eligible issuer-wide share-claims source
package, an economic asset disposition, and the market evidence consumed by
the selected model and output.

The implemented numeric share scenario currently covers the narrow automatic
preparation case where `HISTORY_THRESHOLD_UNVALIDATED` is present and
`issuer_wide_share_claims_inventory` is the only missing supporting role. It
uses the selected common-share fact plus observed/admitted award and other
share-class inputs, then reports an explicit zero-to-one additional-share
sensitivity. It does not establish full dilution or a source-supported bound.
Other partial, range, or refusal states still need their own numeric scenario
inputs or an explicit versioned policy before they satisfy the calibrated
output contract. The public API and Workspace readback for this narrow
share-claims scenario are verified. Broader scenario coverage and real-issuer
formal release/calculation remain unchecked.

SCIA source preflight remains a no-go candidate, not an approved positive
control. Its retained Q3 accession `0001104659-26-119901` has a balance-sheet
row reporting 4,600,003 common shares issued at September 30, 2026, and 150,000
common shares held in treasury. The comparative 4,583,407 issued shares belong
to December 31, 2025. The filing's inline XBRL also assigns 4,583,407 to a
September 30, 2026 `CommonStockSharesOutstanding` fact, while the cover reports
4,450,003 outstanding at October 28, 2026. The resulting same-date share-count
conflict is unresolved. The later cover fact cannot replace a September 30
denominator. The exact source and fact-level conflict are recorded in the
[SCIA share-class preflight receipt](issue-500-evidence/scia-share-class-preflight-2026-09-30/README.md).

The filing states that no stock options or other potentially dilutive
securities were outstanding during the three- and nine-month periods ended
September 30, 2026. A dated-absence owner rule recognizes that passage for the
corresponding claims categories, while preserving 2025-only historical options
as out of period. The balance-sheet structure does not independently establish
absence of other share classes because the filing labels its statements
condensed. Regulation S-X § 210.10-01(a)(2) permits interim balance sheets to
show only major captions and permits some captions to be combined. The
class-specific disclosures in §§ 210.5-02(28) and (29) therefore do not make an
omitted class in this condensed statement a complete absence witness. The
owner now reserves the single-common-class structural rule for non-condensed
balance sheets. No candidate tuple is frozen, and no capital or market-policy
roles have been admitted.

SCIA FY2025 was screened as a separate annual-cutoff candidate using its
non-condensed 2025 Form 10-K, accession `0001104659-26-015820`, raw SHA-256
`30d11ae510211a37c780d7d6d3745c941335e97bf68e1ba276e8104f8d715ed4`. The
proposed measurement date is 2025-12-31 and the proposed cutoff is
`2026-02-18T08:30:00Z`, not a frozen tuple. The filing directly states
4,483,407 common shares issued and outstanding at the measurement date, no
preferred shares outstanding, and no stock options outstanding. Its full
balance sheet supports the structural other-share-class rule. The source owner
passage screen stops at the first remaining required category,
`convertible_instruments`, because the 10-K does not provide an explicit
issuer-wide inventory or absence witness for that category. The candidate
remains NO-GO. Its retained original, SEC submission timing, owner screen, and
reproduction command are recorded in the [SCIA FY2025 source preflight
receipt](issue-500-evidence/scia-fy2025-claims-preflight-2026-02-18/README.md).

The retained November 15 market-source originals reproduce all seven source
admissions at the frozen CVR cutoff under their recorded V5 source-use policy.
The separate risk-free-rate selector still refuses the 2026-11-13 latest
Treasury observation as stale at the 2026-12-26 cutoff. This is admission
evidence, not complete `MarketPolicyInputsV1` or release authority. The
[market-source replay receipt](issue-500-evidence/cvr-market-source-admission-2026-12-26.md)
records the exact hashes and output digests. A later BEA terms capture on
December 29 cannot be backdated to this cutoff.

The policy owner now preserves the exact V5 policy digest for historical
replay and can construct an explicit V6 policy with the newly observed BEA
article digest. V6 does not establish what the BEA page contained at the
frozen cutoff, and it does not activate a complete CVR market policy.

A source-only review of NVE Corporation (`NVEC`, CIK `0000724910`, SIC 3674)
found three annual filings with FY2024-FY2026 operating-income, tax, D&A and
cash-capex observations, plus a September 30, 2026 common-share fact and
marketable-securities facts in the Q3 10-Q. The original filing hashes and
values are in the retained [NVEC source preflight receipt] at
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/nvec-fy2026-marketable-assets-preflight-20261229/preflight-receipt.json`.
These raw observations have not passed annual mapping, investment-asset
admission or release. The Q3 10-Q reports stock options granted and exercised
but supplies no complete same-instant all-holder option inventory or absence
witness. Its FY2026 10-K reports 40,000 options outstanding at March 31 and
the Q3 filing reports 7,500 grants and 16,500 exercises through September 30.
The apparent 31,000 remainder is not admitted because the Q3 disclosure does
not report forfeitures or an exact-date outstanding balance. Its fair-value
hierarchy distinguishes USD 4,697,185 of Treasuries and USD 35,721,427 of
corporate bonds from USD 3,663,146 of money-market funds. The latter must be
reconciled against reported cash before the investment-asset owner admits a
bridge amount. No proposed-candidate cutoff or quote policy has been approved.
NVEC remains a conditional source lead, not a positive valuation.

At the earlier `52443457519` checkpoint on `fd0233ff70ba6495a29e71e4a2d9b5624324c462`, the Fundamental Service suite reported 7,802 passed and 872 skipped in 1,594.62 seconds, and caller-boundary tests reported 21 passed. This historical run predates the current scenario fix, V64 qualification, and retained-verifier test correction. The current verified head and run are recorded above.

The NVEC positive-candidate preflight stopped at issuer-wide share-claims
coverage. NVEC's September 30 common-share fact is present, but the Q3 filing
reports option grants and exercises as period activity without an exact-date
outstanding option balance. Its March 31 balance of 40,000 options cannot be
carried forward as a September 30 balance. The arithmetic remainder of 31,000
assumes no forfeitures, which the filing does not establish. No retained
same-instant all-holder inventory or complete absence witness covers options,
awards, convertibles, warrants, rights and other claims. The source verifier
and exact stop decision are retained in the [NVEC preflight evidence
directory](/Users/denniswong/.codex/issue-evidence/500-qualified/research/nvec-fy2026-marketable-assets-preflight-20261229/).
The Q3 source is accession `0001376474-26-000664`, raw SHA-256
`8a64515a3bb48af8e2c2d7aef9064f9c159117ad0732d4312dfe0d91db53f085`. Its
September 30 common-share observation is 4,844,079 shares. The six-month
option activity is 7,500 granted and 16,500 exercised. These facts do not
establish September 30 options outstanding, and the filing provides no
all-holder witness for the other required claims categories. This was the
first failing owner for NVEC. Keep its tuple unfrozen
until its public share-claims entrypoint admits complete coverage. The focused
share-claims and award-evidence suites pass 56 tests, which confirms existing
owner behavior but does not admit NVEC's missing source evidence.

NewMarket's current-period candidate preflight uses the September 30, 2026
Form 10-Q, accession `0001282637-26-000020`, raw SHA-256
`71e7a73ab20d0bd433e4f2bb82225612cb4d2ef2b1384092739f8f500507f408`. It
reports 9,196,910 common shares and 36,943 nonvested restricted shares at the
measurement date. The same-date debt note identifies three outstanding debt
classes, but no dated all-holder convertible-instrument absence witness or
source-bound terms disposition. NewMarket is NO-GO at
`convertible_instruments`; the tuple is unfrozen and no acceptance item was
added. Raw filing, index and submission hashes, source anchors, verifier and
stop condition are retained in the [NewMarket Q3 preflight
receipt](issue-500-evidence/neumarket-share-claims-source-preflight-2026-09-30/README.md).

The full NVEC Q3 XBRL archive for accession `0001376474-26-000664` has SHA-256
`3bc4264c41e90f1b40f27209921782a76457279088411a5563a8b4adf2862e8a`.
The archive primary has SHA-256
`b100accca86b2d19ab6884080c3b8d380db2aa1b6d33f3406f22759978529f88`.
Removing the appended website script and final newline from the direct SEC
response reconciles it to the archived primary. With the gate bound to the
October 21 filing date, the pinned EFM/DQC replay produced 533 facts and 19
findings. Active codes `DQC.US.0108.9564`, `DQC.US.0179.10151`, and
`DQC.US.0220.10748` block source admission. The fair-value observations
remain raw source observations. The report SHA-256 is
`02093390187482183f562a51116c80d0c525c4438d51a82d742319ab98c8db29`.
The archive, report, and verdict are retained in the
[NVEC DTS receipt](/Users/denniswong/.codex/issue-evidence/500-qualified/research/nvec-q3-dts-admission-20261229/replay-receipt.json).
From the dedicated worktree,
`PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/research/nvec-q3-dts-admission-20261229/replay.py`
exited 2 at source admission. A March 31 alternative also has unresolved
option scope. The FY2026 10-K (`0001376474-26-000348`) reports 40,000
options outstanding. The proxy (`0001376474-26-000455`) reports 37,500
shares issuable under the plans on that date. The 2,500 difference needs an
issuer reconciliation before either figure can support a complete inventory.

For high-frequency feedback, the affected source and public owner checks were
also run without pytest's cache provider and without PostgreSQL URLs, alongside
the Core caller boundary suite. From
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`,
`fundamental-service/.venv/bin/python -m pytest -p no:cacheprovider fundamental-service/tests/test_source_admission.py fundamental-service/tests/test_bea_source.py fundamental-service/tests/test_issuer_share_claims_coverage.py fundamental-service/tests/test_provisional_preparation_gate.py -q`
exited 0 with 99 passed in 2.23 seconds. In parallel,
`finance-agent-core/.venv/bin/python -m pytest -p no:cacheprovider finance-agent-core/tests/agents/fundamental/test_fundamental_service_cutover.py -q`
exited 0 with 44 passed in 1.77 seconds. Together they cover 143 focused
checks in 3.70 seconds of wall time. Use diff-selected owner and caller focused
checks for each daily slice, with a three-minute feedback target. The 35-minute
full PostgreSQL suite must not delay retained-source verification, candidate
screening, or an independent next owner slice. For changes to schema,
migrations, permissions, persistence, or restore behavior, run the affected
database integration tests before proceeding. Before delivery, verify the
final SHA with all applicable full and exact-head CI, then complete formal
release, Workspace, and independent recalculation acceptance. The local
measurements above are not CI timings. The current workflow still runs the
full Fundamental Service/PostgreSQL suite and has not yet split out a fast CI
owner job. Focused checks do not replace that final gate. Run `52451830498`
remains in progress on head `ae61cbb2a074cb4018d06f45f3ba6e9b03dc76b2`.
From `/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`,
`fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/research/nvec-fy2026-marketable-assets-preflight-20261229/verify-preflight.py`
exited 0 and rechecked all five original hashes, fifteen annual facts, four
Q3 facts, and the marketable-securities sum. This verifier does not admit
annual mappings or share-claims coverage. The NVEC tuple remains unfrozen.

The SEC issuer submissions index was checked for NVEC filings from March 31
through December 29, 2026. The subsequent issuer 8-Ks—accessions
`0001376474-26-000663`, `0001376474-26-000513`, and
`0001376474-26-000547`—contain no option, warrant, convertible, award,
restricted-stock or dilution disclosure. This check found no source that
changes the share-claims disposition. Their raw SHA-256 values are
`2258884dfe3314ee6e524e86c43a0a76607621e5f87c56e6cc4e4e0ce77b9624`,
`cd9a5e3231d64daf0a623fd89d1d540b268a9c47be2bf618f3640b60a3a724e5`, and
`d02cc9c41661cd5dd9bd880743db6faa2ab7b612de9af0270116f7a3eb5781c5`, in
the same order. Absence of these topics from those filings does not establish
an all-holder witness at September 30. These three 8-K response bodies were
inspected in memory and were not added to the retained evidence bundle, so
they do not count as source admission evidence.

## OFLX September 30, 2026 candidate source stop

The OFLX source preflight retained the Q3 10-Q and the two directly relevant
plan documents. The 10-Q accession `0001493152-26-049387`, raw SHA-256
`31761d01c41443feb881e39504cd20b0741a73f41b84cca20850c39df9a14e20`, reports
10,153,633 parent common shares issued and 10,094,322 outstanding at
September 30, 2026. The October 30 cover observation is also 10,094,322.
The Phantom Plan, accession `0001493152-22-030807`, SHA-256
`2594864cbe344c4a43952abb3f6f41189b1c4f1b0ecabf28b2fe55c993f18661`, is
cash-settled compensation tied to the parent stock price and denies rights to
own or acquire parent shares. The Flex-Trac plan, accession
`0001493152-25-009512`, SHA-256
`0445717b717c597fff57949341f2accea7e22055bc5091678ad2fbab48b54783`, supports
370,000 already-issued subsidiary restricted shares and 448,458 available
subsidiary plan shares. The filing identifies the restricted shares as a
noncontrolling interest. These are relevant capital claims and cannot be
added to the parent common-share denominator.

OFLX is NO-GO for a complete diluted-share denominator on this retained
source set. The 2005 amended and restated Articles and 2020 common-stock
description authorize 5,000,000 preferred shares and permit the board to set
series terms, including conversion rights. Their hashes are
`959c1713f39ccbf10fe0249f33aa14c45ee4e6f90d91b898728831f5f1598950` and
`a0ba64061c1232fd06bacf7e3be20f484e49324c7c65ad90c0c9d9bb03580221`. The
2026 Q3 10-Q does not state whether preferred shares were issued or outstanding.
It contains no convertible, subscription-right, or securities-warrant term.
The four textual `warrant` hits describe customer product warranties. The Q3
filing index has no charter or security-description exhibit, and the FY2026
10-K index has no charter exhibit. The current charter and complete amendment
chain, and a complete same-date all-holder inventory for preferred, other
classes, convertibles, warrants, rights, and other claims, remain unproved.
Filing silence is not an absence witness.

The exact source table, per-category disposition, hashes, reproduction command,
and stop condition are in the [OFLX share-claims preflight receipt](issue-500-evidence/oflx-share-claims-preflight-2026-09-30/README.md).
No owner code was changed because these originals do not establish complete
coverage for the public share-claims entrypoint to admit. The next owner action
is to retain the current charter and complete amendment chain plus any
applicable security descriptions, then resolve preferred outstanding status
and submit source-bound all-holder coverage. Stop OFLX if those records or a
complete dated issuer witness are
unavailable. Do not freeze an issuer/model/cutoff tuple before this gate
passes.

The SEC submissions response captured on 2026-12-29, raw SHA-256
`47b4e7713a5e3721ee78398cd658356773bf6c319a4371cfce7ee45216f6d78d`, lists
the October 28 8-K, October 30 10-Q, November 19 S-8 POS and Form 15,
December 4 8-K, and December 9 Form 4 after the September 30 measurement
date. The S-8 POS deregisters unsold securities from the 401(k) Plan's
100,000-share common-stock registration after the common-share fund stopped
accepting new contributions on November 2. Existing participant balances may
remain invested. The Form 15 covers only 401(k) Plan interests and reports
approximately 18 record holders for those interests. The December 4 8-K
declares a USD 0.34 per-share dividend for holders of record on December 18.
The December 9 Form 4 reports one 275-share common-stock purchase at USD
21.48 through a corporation. These are plan-specific or individual facts,
not an issuer-wide inventory or absence witness. Exact accessions, hashes,
and owner dispositions are retained in the [OFLX preflight receipt](issue-500-evidence/oflx-share-claims-preflight-2026-09-30/README.md).
The first unproved judgment remains exact-date preferred-share status and
complete all-holder coverage for convertibles, warrants, rights, and other
claims. No positive criterion is newly checked.

## PCSV current-quarter source stop

The PCSV 2026 Q3 filing was retained as a more current source lead than the
FY2026 10-K. Accession `0001493152-26-051599` (raw SHA-256
`31981fbc8bde4c7bde705b733f8dfa31f96f5bcb163b235cfe1348e2dc10106d`) reports
9,484,430 common shares and no preferred shares at 2026-09-30. Its November 13
cover page reports 9,475,497 common shares. The Q3 source does not provide a
same-date all-holder claims inventory or complete absence witness. The Q2
statement of no outstanding dilutive instruments applies to 2026-06-30. The
FY2026 10-K's no-options/no-warrants statement is dated 2026-03-31. Neither
statement proves the September 30 scope. The annual report also describes
quarterly restricted common-share compensation for a director, which must be
reconciled to issued shares and award scope.

The exact filing sources, raw and retained hashes, owner dispositions, and
stop condition are in the [PCSV source screen](issue-500-evidence/pcsv-share-claims-source-screen-2026-11-13/README.md).
PCSV is NO-GO at the first required owner, same-date issuer-wide share-claims
coverage. No owner code changed and no positive #500 criterion changed.

## TAYD retained annual admission stop

The retained TAYD FY2024–FY2026 originals provide another concrete source
screen. Full-DTS replay returned 541, 541, and 538 normalized facts for the
three exact accessions. After binding each SEC filing date to the pinned DQC
policy, all three are refused with 4, 6, and 9 active blocking DQC codes. The
formal integrity verifier rejects reports with blocking findings, so annual
roles cannot enter a trusted release. The FY2026 10-K says 4,295,765 shares
were issued and reports 1,070,762 treasury shares at May 31, 2026, implying
3,225,003 non-treasury shares. Its `CommonStockSharesOutstanding` XBRL fact
repeats the issued count. The cover reports 3,225,015 shares outstanding on
August 18, a 12-share difference from the arithmetic net. It also reports
382,445 outstanding and exercisable options at May 31 and lists Preferred
Stock Purchase Rights. The retained 2018 rights agreement remains effective
until October 5, 2028 unless earlier redeemed. TAYD is NO-GO and no acceptance
criterion is newly checked. Exact parser reports, hashes, and dispositions
are in the [TAYD source screen](issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31.md)
and its [replay receipt](issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/README.md).

## NPK share denominator and restricted-stock source stop

National Presto Industries (`NPK`, CIK `0000080172`) is unfrozen.
At December 31, 2025, the 10-K (`0001437749-26-008214`, SHA-256
`1dc420264a567d9233ed179e6cdfe7005e78d39a8766fd7f78e9919d95558838`)
reports 7,123,717 common shares in the visible balance sheet. Issued
7,440,518 less treasury 316,801 and the SEC-filed annual report
(`0001437749-26-012244`, PDF page 20, SHA-256
`8aabd51308be30cf51593dc39ae379d22665371c031176e5938ae07aa1947054`)
agree. The same 10-K's base-context
`us-gaap:CommonStockSharesOutstanding` fact reports 7,123,116 shares
with `decimals=INF`. The retained submissions index lists no FY2025
10-K/A. The 601-share difference leaves the exact annual denominator
in conflict.

The 10-K reports 30,265 nonvested restricted shares with dividend and
voting rights. The DEF 14A (`0001437749-26-012242`) lists zero shares
issuable upon exercise of options, warrants, and rights in the plan table.
Its table of outstanding awards covers named executives. The Q3 10-Q
(`0001437749-26-036864`) gives a rounded October 4 amount of 7,138 thousand
shares in the statement of equity and an exact November 13 cover amount of
7,138,094 shares. It does not reconcile the inclusion of all unvested awards
in a denominator at either date. None of these filings establishes all
issuer-wide claims at a selected measurement date.

NPK is NO-GO at source preflight. Reopen the annual route with an official
reconciliation of the share count and source evidence linking all restricted
shares to the denominator. Require the remaining all-holder claims before
fixing a tuple. The exact captures, hashes, and cross-check are in the
[NPK evidence directory](/Users/denniswong/.codex/issue-evidence/500-qualified/research/npk-share-claims-preflight-20261229/).
From the dedicated worktree,
`uv run --no-project --with lxml --with pypdf --with fonttools python /Users/denniswong/.codex/issue-evidence/500-qualified/research/npk-share-claims-preflight-20261229/verify-preflight.py`
exited 0 after verifying the five source hashes and reproducing the
601-share conflict. This exit code records a successful source cross-check.

### Dated capitalization exhibits

A targeted SEC full-text screen found four 8-K exhibits matching the exact
options, warrants, and other rights phrase. The two TRAK and SGRP filings
describe the same SPAR Group exchange. Section 7.1.3 dates the 28,398,560
common shares to August 6, 2026 and excepts instruments disclosed in SEC
reports. Section 3.5 requires a closing capitalization schedule for the
Series C convertible preferred and warrant shares. The agreement supplies
neither a TRAK claims inventory nor a common measurement instant for SGRP.
TMGI's clause describes its acquisition target, CSTI. The HROW purchase
agreement defers the issuer's capitalization and exceptions to its offering
memorandum. The CLFD credit agreement excepts employee and director options
and is dated December 11. Its September 30 10-K gives 13,537,530 common
shares, 291,286 unvested restricted shares, and separate options and
performance awards. That combination still needs date-matched instrument
terms and scope across the full claims inventory.

The [SEC query receipts and original exhibits](/Users/denniswong/.codex/issue-evidence/500-qualified/research/issuer-capitalization-witness-targeted-20261229/)
preserve accession, capture time, HTTP status, and raw SHA-256. No exhibit
in this screen changes a candidate to eligible. A more specific source must
name the valued issuer and supply the same-date share count, the complete
claims representation, and any schedules that the representation excepts.

Run `52407025973` used the Fundamental Service command with `--durations=25`, as configured in the existing workflow. Its page reports 36m18s total workflow duration. The earlier exact-head timing breakdown remains the measured basis for the 97% full-pytest share. This run confirms that full serial CI remains a material iteration cost. It does not establish that parallel workers are isolated or deterministic, so the serial exact-head gate remains in place.

V55 qualified retained annual execution after the preferred
stock conflict check changed `equity_coverage.py`. The retained Q3 text
reports zero outstanding preferred shares for the listed class. Inline tags
split the word “none” in the visible text and caused a false conflict. The
owner now recognizes that row while still requiring a separate dated witness
for the complete issuer-wide claims population. The current V55 result
therefore leaves the convertible and all-holder coverage judgments open.
The [V55 qualification](issue-500-evidence/retained-execution-v55/README.md)
records the candidate and installation commits, exact commands, refusals and
the installed-loader replay.

Exact-head run `52318294798` on `b8d959d5ac29f0105c458e21672fa435dfcd2ed5`
passed 7,766 tests and skipped 872, with two failures in
`test_preparation_and_calculation_reuse_postgres_artifacts_after_restart_and_restore`
when `empty_awards=True`. Recovery correctly rejected a backup whose snapshot
referenced the SEC submissions artifact while the test release fixture omitted
that artifact reference and bytes. Commit
`a875e331fe19324b2d92f6f24eef9b1f48dde595` adds
`empty-award-submission-scope-v1` to the candidate reference set and persists
its bytes in the recovery fixture. All four recovery parameterizations then
passed, and the complete `test_preparation_runner.py` suite passed 80 tests
locally. Ruff and formatting passed.

Exact-head Monorepo Contract Gates run `52327133817` and Engineering Runbooks
run `52327133754` passed on `a875e331fe19324b2d92f6f24eef9b1f48dde595`.
`fundamental-release-gate` was skipped by its workflow condition because there
is no complete formal capital-release artifact. This retained-mapping
qualification and recovery-fixture correction do not establish real-source
all-holder share coverage, economic asset bounds, a full capital bridge,
formal calculation, per-share result, or Workspace positive acceptance.

### Conditional EV and Workspace stage

The retained public Service result is CIK `0000019871`, security `CVR`,
`fcff_dcf-v2`, cutoff `2026-12-26T08:30:40.918930Z`, security snapshot
`snapshot-02c40d87ac4fc02614e6f3545ae8f62e`, and release manifest
`667c9da1c3659384642490388de305b38ad7fdea253bcada886562ce0abf6c14`. It uses
36 retained source facts across the three aligned annual periods. The declared
illustrative scenario produced conditional EV
`-28112580.741481415310260997355688699473835607075143` USD. The undated
scenario abstained with `ENTERPRISE_SCENARIO_EVIDENCE_UNDATED`. The report has
scope `conditional_enterprise_value_only` and records
`supported_history_threshold=null`.
The report explicitly leaves `capital_claim_completeness`,
`complete_award_inventory`, `common_equity_value`, and `per_share_value`
unestablished, along with market-policy authority and model suitability.

An independent Decimal-50 replay matched all 22 EV nodes and the service
report digest `91a29136a006f65391c735e24d0d2f8810b0d881a164227e72a7425722ebb037`.
It did not compute a whole equity bridge. The normal Workspace flow saved the
result, and the Artifact API returned HTTP 200 with artifact SHA-256
`842002a5e7b369394e5184836e054c2086cbc8fa623f7af5f85bed55311e6375`. Its
retained readback covers 36 facts and records
`positive_and_refusal_match_service=true`.

The focused current-worktree Service route suite passed 20 tests, the Core
conditional-artifact suite passed 10 tests, and the frontend report model/output
suite passed 108 tests. Each command exited `0`.

```sh
# working directory fundamental-service
.venv/bin/python -m pytest -q tests/test_enterprise_research_api.py

# working directory finance-agent-core
uv run --frozen --project . pytest -q tests/agents/fundamental/test_conditional_enterprise_artifact.py

# working directory frontend
pnpm exec vitest run src/features/workspace/outputs/fundamental-analysis/fundamental-report-model.test.ts src/features/workspace/outputs/fundamental-analysis/fundamental-analysis-output.test.tsx src/types/agents/fundamental-service-facts.test.ts
```

The independent EV checker is retained at
`/Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/check-cvr-conditional-ev-decimal.py`.
It recomputed the exact report's 22 nodes under Decimal precision 50 and
exited `0`.

```sh
fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/check-cvr-conditional-ev-decimal.py /Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/staging-http-verified/staging-enterprise-research.json
```

The runtime tuple and external readbacks are preserved under
`/Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/`.
The Service report and Workspace artifact ran at commit
`7a35837632d76f3f3b453821af34e746e8de6b6a`. The conditional-research route,
Workspace flow, and frontend report rendering are unchanged after that commit.
At that checkpoint, exact parent head `5da371fa32d1eff4ad6ebad6c5d8791761ba7ec6`
passed Monorepo Contract Gates run `52253910772`, while the newer share-claims
owner change still needed its own exact-head run. The later V54 and final-head
CI results are recorded above. The conditional stage does not admit equity
value, diluted shares, or per-share value.

The public Q3 owner routes subsequently replayed the balance-date common-share
decision at service revision `68213a25b73bef6944973ff97c7b23c5a8dbdfdf`.
They persisted 966,132 `xbrli:shares` for CVR at `2026-09-30`, reconciled as
1,138,096 issued less 171,964 treasury shares. The 17-artifact closure and
runtime tuple are recorded under
`/Users/denniswong/.codex/issue-evidence/500-qualified/q3-share-owner-2026-12-28-68213a25/`.
The separate same-date all-holder share-claims gate remains NO-GO, so the
diluted-share/per-share acceptance checkbox stays open.

## Historical status, 2026-12-19

Issue #500 remains open. PR #671 remains Draft and uses `Refs #500`. The
reviewed product code and source-comparison head is
`188ccb7043b946e74f2133b1a8afe369aea5851e`. Exact-head CI is complete for this
head. The V33 Service runtime executed at source commit
`51e40c4fec03e41aaa787efc88c29866337eab2e`; later branch changes do not
replace that refusal result.

Exact-head Monorepo Contract Gates run
[50570446603](https://github.com/sosodennis/value-investment-agent/actions/runs/50570446603)
passed all 14 applicable checks, including `fundamental-service-contract-gate`
and `fundamental-service-release-gate`. The separate conditional
`fundamental-release-gate` was skipped. Engineering runbooks run
[50570446594](https://github.com/sosodennis/value-investment-agent/actions/runs/50570446594)
also passed. PR #671 remains OPEN, Draft, and `Refs #500`.

The retained annual deployment policy is V24, preserving the qualified V22
replay and V23 predecessor while binding the final current common-share,
standard-accounting, and composite-debt source closure. The official retained
replay matches 500 mapping decisions (490 approved, 10 abstained), four
publications, and 20 classifications. V24 adds no filing, mapping, release, or
valuation authority. The V22 historical replay evidence is in
[archived V22 qualification record](https://github.com/sosodennis/value-investment-agent/blob/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance/issue-500-evidence/retained-execution-v22/README.md).

The current composite-debt/common-share owner changes exposed a stale
deployment closure: exact-head run `50523879577` failed ten retained annual
mapping/transfer/API tests with `retained annual mapping policy is not approved
for this deployment`, after 7,455 tests passed. V23 now preserves V22 and adds
the current `common_stock_mapping.py`, `standard_accounting_representations.py`,
and new `composite_debt_mapping.py` hashes. Its official retained replay passed
500 mapping decisions (490 approved/10 abstained), four historical publications,
and 20 classifications using the current worktree. A subsequent type-only
closure update produced V24, preserving V23 and binding the final
`common_stock_mapping.py` bytes. The qualification grants no
new filing, release, or valuation authority; the affected owner suite passes
206 tests locally. A fresh exact-head CI is required after this closure fix.

A read-only CompanyFacts-to-original check is recorded in
[the #669 source-owner finding](https://github.com/sosodennis/value-investment-agent/issues/669#issuecomment-7865007619).
The retained CompanyFacts response has one FY2023 cash observation for accession
`0001628280-24-002390`. The retained 10-K has two matching Inline XBRL
occurrences (`f-41` and `f-619`) in context `c-5`. Both report USD 16,398
million, but CompanyFacts does not preserve the source occurrence or its
selection decision. The source snapshot also lacks resolved fiscal periods, and
the Service has no CompanyFacts-to-canonical-fact admission producer. The
observation remains a candidate; no release or valuation input was created.

The direct #507 Arelle refusal is tied to its own source hash and parser input.
The separate #625 statement execution used the Service's registered terminal
SEC script normalization: raw source hash `44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`
and parser input hash `7118ce954b12dd5f43597f3939f0be4500b23f37086b2bd845653d9fb308f7ed`,
which matches the retained SEC XBRL ZIP member. Its inactive statement
publication selected cash occurrence `f-41` and remains
`valuation_eligibility=not_evaluated`. This proves that the #507 direct refusal
does not describe every approved source path. It still does not admit a
CompanyFacts candidate as a canonical valuation fact. The next owner check must
reuse this exact normalization/parser lineage and bind both duplicate cash
occurrences to the selected statement witness. See [the #669 normalization
lineage finding](https://github.com/sosodennis/value-investment-agent/issues/669#issuecomment-7869220970).

A follow-up Decimal comparison found that this cash value already exists as a
canonical fact in the retained #625 statement release input. Fact
`sec-fact-ff50b39703e64e80787087ff` uses mapping decision
`automatic-mapping-429f9d1c3d004ac7885bdd82db5c44b3dbeae2e349143ae498089048be0b4971`,
accession `0001628280-24-002390`, original hash `44669…`, instant
`2023-12-31`, USD unit, and `decimals=-6`. Its value exactly matches the single
CompanyFacts row at USD 16,398,000,000. This establishes that CompanyFacts
admission is unnecessary for this cash role. The statement publication remains
inactive and `valuation_eligibility=not_evaluated`; the comparison does not
qualify any other required role or create a valuation input. The source-owner
receipt is in [#669 comment 7870457838](https://github.com/sosodennis/value-investment-agent/issues/669#issuecomment-7870457838).

The share-role owner also had a concrete source-shape defect. Tesla's retained
`CommonStockSharesOutstanding` fact is an unsegmented issuer fact with exact
XBRL precision `decimals=INF`. The selector previously rejected every `INF`
value before mapping. It now accepts `INF` only for the unsegmented issuer
shape; segmented or class-specific components retain the previous refusal.
The owner suite passes 45 tests, and the retained normalized Tesla report now
selects 3,185,000,000 shares at `2023-12-31`. This is a source-role fix, not a
valuation positive. The remaining capital, award, FCFF, market, release, and
workspace gates still apply.

The debt owner also now recognizes a generic composite disclosure shape. Some
issuers report `LongTermDebtAndFinanceLeasesCurrent` or
`LongTermDebtAndFinanceLeasesNoncurrent` instead of the standard debt concept.
The new source-bound selector subtracts the matching finance-lease liability
once, retains both original facts, and refuses missing, conflicting, or
negative residuals. On the retained Tesla normalized report it reproduces
current debt `2,373 - 398 = 1,975` million and noncurrent debt
`2,857 - 175 = 2,682` million. Focused composite-debt, common-stock, and
current-debt and automatic-mapping tests pass 162 cases. The selector does not bypass the SEC parser
quality gate and does not authorize a release by itself.

A bounded SEC screen then inspected Ennis, Inc. (EBF, CIK `0000033002`) across
five annual originals (`0000950170-22-008563`, `0000950170-23-021681`,
`0000950170-24-057691`, `0000950170-25-070268`, and
`0001193125-26-213764`). All five originals returned HTTP 200 and were bound by
accession and primary document. The filings disclose non-empty stock-option,
restricted-stock, and RSU scope, including unvested quantities, so this
candidate is refused before formal Service preparation. The compact result is
in [v34-ennis-screen](issue-500-evidence/v34-ennis-screen/README.md), with raw
source bytes and result hash retained outside the repository. This screen does
not infer zero awards, promote parser facts, or create a valuation input.

Review of the retained FY2026 Ennis original narrowed this refusal to an
unsupported conditional-award producer boundary. At 2026-02-28 it reports
39,560 options, 40,061 unvested restricted shares, 67,976 time-based RSUs and
198,827 performance-based RSUs, plus an estimated 55,037 additional RSUs at
maximum achievement. Performance payout ranges from 0% to 130%; its measurement
period ends 2027-02-28 and the committee deadline is 2027-03-15, both after the
V34 cutoff. Time RSUs may convert conditionally to common shares and options
for employees who have not met share-ownership requirements. The current
Service inventory owner cannot represent that conditional scope, so Ennis is
refused before formal preparation. Exact source identity and excerpts remain
in the external V34 result JSON. The bounded candidate search is closed; #674
must support cutoff-bound conditional performance awards and RSU-to-option
conversion before Ennis can be reconsidered. Existing CVR evidence also fails
the exact measurement-date award-status requirement and is not a positive.

There is no valuation-positive Service artifact, trusted release, calculation,
complete EV-to-equity/share bridge, workspace waterfall, or real-artifact
Decimal oracle. The first unproved owner decision is now #674's generic
source-owned admission for conditional performance awards and time-RSU-to-
option conversion at a fixed cutoff. Until that owner supports and qualifies
the exact conditional terms, there is no eligible candidate in the bounded
retained set. Restart only on that generic producer capability, then use an
issuer with complete dated capital/share/award roles and approved market inputs.
Retain duplicate, conflict, missing and unsupported refusals; do not infer zero
awards or claim full #499 coverage. The current bounded decision is recorded in
[#500 comment 7878955614](https://github.com/sosodennis/value-investment-agent/issues/500#issuecomment-7878955614).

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

## Historical complete-control gaps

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

These gaps applied to the historical complete-control gate. The current #500
close criteria are above.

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
[archived V20 qualification package](https://github.com/sosodennis/value-investment-agent/blob/747c4a08bf7816825c70264cf3606f95a4e62907/docs/acceptance/issue-500-evidence/retained-execution-v20/README.md).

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

## Numeric output when evidence is partial or refused, 2026-12-29

The evidence state describes what the product can claim about an estimate.
When eligible inputs and model-permitted assumptions support a calculation,
Service/API and Workspace must preserve a non-empty numeric scenario result
with its issuer, security, model, cutoff, input digest, evidence state and
assumptions. If calculation cannot proceed within the model and trust
boundaries, retain a typed abstention with its reason.

- `complete` means the required inputs passed their source, scope, cutoff,
  mapping, and calculation owners. A complete point or source-supported range
  may be labeled verified.
- `partial` means some roles passed and at least one role is missing,
  conflicting, or unsupported. Return numeric results for supported
  components and an assumption-labeled scenario for downstream values that can
  still be calculated.
- `range` returns numeric endpoints and records whether each endpoint comes
  from a source-supported interval or an explicit assumption/sensitivity
  scenario. An assumption-based range is never represented as a source bound.
- `refusal` refuses a claim of complete source admission or a verified final
  point estimate. It still returns an assumption-labeled numerical scenario or
  range, the blocking reasons, unresolved roles, and the sensitivities those
  roles affect. If the common-share denominator is verified but share claims
  are not, a basic-share scenario may be returned with its denominator and
  unmodeled-claims limitation visible. Missing dilution must not be described
  as a fact that dilution is zero.

Scenario assumptions come from explicit caller input or a versioned,
machine-authorized model policy. The artifact keeps those assumptions separate
from admitted source facts. A full share-claims inventory remains necessary to
label diluted shares and per-share output complete or fully verified. This
evidence gate controls the claim and confidence label, while scenario output
remains available under partial/range/refusal.

### Acceptance effects

The CVR partial/refusal control must produce and persist a numeric estimate
from eligible inputs and explicit model-permitted assumptions. Keep the
assumption, its numerical impact or sensitivity, and the reason for refusing
verified eligibility visible through Service and Workspace. The source-complete
EV-to-equity-to-diluted-shares-to-per-share control belongs to #674. See the
current close criteria above for the checks required to close #500.
