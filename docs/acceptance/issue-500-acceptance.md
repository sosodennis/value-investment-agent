# Issue #500 EV-to-equity bridge acceptance

## Current status pointer, 2026-12-19

PR #671 remains OPEN and Draft / `Refs #500`. At the start of this continuation,
the pushed head was `784f010cacab9dfecca26a4ca90696c2f7efe734`; its exact-head CI
passed all 14 applicable checks, including `fundamental-service-contract-gate`
and `fundamental-service-release-gate`. The conditional `fundamental-release-gate`
was skipped. The local continuation adds V20 retained annual execution
qualification for the two changed closure sources, `equity_coverage.py` and
`preparation_runner.py`. The candidate and official replays match; bundle
verification passed for 500 decisions, 4 publications and 20 classifications.
The affected Service owner suite passed 298 tests with 5 skipped. The independent
review's composite-workflow finding was checked against actual readiness evidence:
those cases carry `UNSUPPORTED_PROFILE` and must refuse calculation. Regression
tests now verify the refusal and no artifact writes. These checks do not produce
a valuation-positive artifact or satisfy product acceptance.

The current product result is still the V28 formal Service source-preparation
artifact below, which is blocked. After this continuation is committed, pushed,
independently reviewed and checked on its exact head, update this status pointer
with that commit and CI result. Keep #500 open and PR #671 Draft / `Refs #500`.

The V29 bounded source-owner screen inspected the retained SEC submissions without
network or a full Service rerun. The existing selector produced 85, 76, 60 and 49
unique filings for FY2022 through FY2025, respectively; those four
`SEC_SUPPLEMENTAL_SOURCE_LIMIT` results therefore hit the explicit 40 selected-
filing guard. FY2026 produced 37 and did not hit that guard. Its retained annual
index has a unique `msft-20260630.htm` identity, but the supplemental pair that
triggered `SEC_NAMED_INDEX_IDENTITY_UNRESOLVED` is not retained as a uniquely
recoverable source, so no filename was inferred. See the [V29 source-owner
screen](issue-500-evidence/v29-msft-source-owner-screen/README.md) and [evidence
inventory](issue-500-evidence/v29-msft-source-owner-screen/inventory.json).

V28 resumed the current-policy source plan against the same five retained MSFT
annual originals, model `fcff_dcf-v2`, source revision
`2bad057b427de70bb4273e4c933dce4e7719b1bc`, and cutoff
`2026-12-17T00:00:00Z`. After correcting an invalid `/tmp` wrapper invocation,
the formal Service runner exited 0 and published
`source-preparation:16ff28829f8788900b8bceb915559f88fb26f10dd7e1d6203b25ce8c9de99717`
(content hash identical; 78,336-byte payload). The validated artifact is
`blocked`: four annual accessions stop at `SEC_SUPPLEMENTAL_SOURCE_LIMIT`, one
at `SEC_NAMED_INDEX_IDENTITY_UNRESOLVED`, and all 25 required source/capital/share
roles are missing. Market inputs also retain point-in-time and availability
refusals. No award absence was inferred.

The first unproved product judgment is automatic source/role coverage for the
selected MSFT model: the supported award-source filing bound is exceeded on four
years and one annual accession lacks resolved named-index identity. The next
restart requires a source-owner-supported minimal evidence slice for this model
or one new bounded issuer candidate that passes five-year original admission,
required capital/share roles, and market-source cutoff before full preparation.
Do not treat statement completeness, yfinance quotes, or the source-preparation
artifact as valuation eligibility.

The corrected run took 630.298 seconds and its root process recorded
`rchar=31,862,648,585`, `read_bytes=4,096`; `rchar` is not unique SEC bytes and
this trace does not yet attribute that volume to a specific owner. The V28
runtime was stopped with exit 0 after preserving the Service artifact and three
V23 volumes. No trusted release, calculation, EV/equity bridge, diluted shares,
per-share value, workspace waterfall, or real-artifact Decimal oracle exists.
See the [V28 formal Service record](issue-500-evidence/v28-msft-service-preparation/README.md)
for exact commands, identities, traces, outcomes, and cleanup.

Final-head CI and an independent review are required after this evidence update.
Keep #500 open and PR #671 Draft / `Refs #500` until a real valuation-positive
Service artifact passes the workspace waterfall and independent Decimal oracle.
Historical records below remain preserved; this pointer is the sole current
status.

## Current continuation status, 2026-12-15

The qualified implementation is `0ddaa20cf6f4005d51cdc0286ab8c30e32959018`.
Its [CI run](https://github.com/sosodennis/value-investment-agent/actions/runs/49481365520)
passed every applicable check, including `fundamental-service-contract-gate`.
The complete Service/PostgreSQL suite passed 7,312 tests with 872 skips and
6 warnings. The typed caller boundary passed 19 tests with one warning. Lint,
changed-file formatting, mypy over all 12 changed Service modules, contract
code generation, frontend checks, backend checks and the independent calculator
release gate passed. The conditional `fundamental-release-gate` was skipped.
The separate engineering-runbooks workflow passed at the same commit.

The actual workspace partial/refusal control was rerun on images built from
`0ddaa20c`. The configured run `fab77f70-dd24-4489-a03f-532dbe875eb5` in thread
`thread_b76242da-2960-47cf-aa65-e0a665668516` completed and saved artifact
`be010693-4210-4254-959b-8491226bf1e9`. It exposes 18 capital roles, ten missing
required roles, cash USD 16,398,000,000, `partial`, `supporting_status=missing`,
and both readiness and eligibility `not_evaluated`. It skips calculation and
shows no complete waterfall, equity, diluted-share total or per-share value.
The cash inspector displays the selected accession, original source URL, instant,
unit, currency, availability, cutoff, mapping decision and source hash. The
saved workspace URL reloads the same result. The root verifier directly
operated those browser controls and opened the authenticated artifact GET.

The existing ArtifactService then read the saved artifact without writing it.
Every automatic-preparation field equals the direct official Service response.
An independent Decimal check against the retained original confirms cash
occurrences `f-41` and `f-619`, instant 2023-12-31, USD, scale 6 and exact value
16,398,000,000. Preparation digest is
`8fb0e7a817143aeef546c49f26592ad792767bbbeffe271517a7876325c48b08`;
bridge evidence digest is
`5a1fa4a43db8b9981bbce77c0555f0f2c7b4049fa3d652748823680a954e25c2`.
The direct fixed FY2023 selector still refuses `FISCAL_PERIODS_UNAVAILABLE`.
The workspace Start analysis request uses its actual current timestamp and
resolves the retained historical snapshot whose own cutoff is 2024-03-01.
It is not relabeled as an explicit frozen-date request or a new valuation release.

The runtime tuple uses projects
`value-investment-agent-denniswong-500-final-app` and
`value-investment-agent-denniswong-500-final-service`, app ports 18780-18785,
and Service/PostgreSQL ports 18791/18792. It reuses only the four retained #500
local data volumes. Exact-commit preflight passed with SEC identity resolution
required. Installed source comparisons matched 278 Service and 836 backend
Python files. Service image is
`sha256:ff30d25889ff77d79870dc7aafba687930f9fb2f8a541d2b0f6a082dcaebe3b9`;
backend image is
`sha256:18b0d1eedb36032645d29a0b30bfcb90e64c81334e0e676bf44846a739e480b9`.
The browser was Codex IAB session
`01a26e7d-8ed9-7ff1-baac-f0013a0dc1d0`, configured workspace tab 11 and artifact
tab 12, at `http://127.0.0.1:18781/workspace`.

Runtime attempts remain separate. The first Service startup mixed a taxonomy
path and a different pin and correctly refused. The corrected tuple uses the
durable #612 resource paths and their matching pins. An early startup health
timeout preceded successful direct readiness and a passing Compose retry.
The app initially lacked its new project-specific LLM image, which was built.
The first workspace run `5479c3f3-d655-40e3-83f4-6cc52b9f461d` reported
`SERVICE_NOT_CONFIGURED`; the corrected runtime loads the prior recorded
release profile, coverage and source-selection policy. The initial direct
prepare request exceeded the default 5,000 ms Service budget. A separate retry
used the explicit 120,000 ms runtime maximum and returned the unchanged
abstention. These changes affect runtime configuration, not financial facts,
source permissions, parser policy or the Git implementation.

The frozen local complete-suite attempt stayed on clean `0ddaa20c` but failed
and was interrupted after 2,418 seconds at approximately 32 percent. It is not
a full-suite pass. A separate probe that preserved the owner operation deadline demonstrated a 4.16-second
child import before the test's operation deadline, beyond its 2.5-second parent
allowance. After import, the FIFO owner refused in 0.00036 seconds. The host had
load average 44.52 on 10 CPUs. Registry setup errors did not emit their original
tracebacks before interruption, so their root cause remains unproved. The
recovery, registry, metadata and related test modules have no #500 diff. No test
timeout was increased. The complete CI success above is a separate result in
its recorded Linux environment.

The exact commands, exit codes, runtime inputs, artifact identities, preserved
failures, independent reviews and cleanup are in the continuation entry of the
[runtime record](issue-500-runtime.json). The complete positive Service result,
positive workspace and its EV/equity/per-share Decimal oracle remain unexecuted.
PR #671 remains draft with `Refs #500`, `Refs #674`, and the other open blockers.
The four task-owned Compose `down` commands each exited 0. Follow-up queries
returned no containers or networks for the app, Service, tracking-on test DB
or tracking-off test DB projects. Six named volumes remain, verified by
`docker volume inspect`; no image or cache was deleted. Task runtime env files
and overlays were removed. The general daemon-wide mount scan was interrupted
because it traversed thousands of unrelated stopped containers. The retained
replacement inventory covers the ten exact project containers and makes no
global claim about other mount references. Volumes were preserved throughout.
The branch and worktree remain available for the open draft.

This report does not authorize merge or issue closure. The [durable continuation receipt](https://github.com/sosodennis/value-investment-agent/issues/500#issuecomment-7727371003) records final acceptance-only head checks and cleanup after they complete.

The implementation revision is `6b3905c5b097fed72b9c2cbbe303fb0c7b6bf47a`.
PR #671 remains draft and uses `Refs #500`. A real source-complete calculation
and positive workspace result remain unproved. The current owner decision permits
a complete provisional estimate when the declared history limitation is the only
remaining limitation. Verified history is not a global prerequisite. #376 remains
deferred and `supported_history_threshold=null` is unchanged.

The latest implementation fixes the installed ModelSpec/profile binding and
keeps public provisional calculation behind exact Service re-preparation and
readiness checks. The runner's existing Service-owned scenario route has one
private production caller. The independent implementation review passed 159
Service tests with 5 skips, 23 UI tests, lint, formatting, types and architecture.
The [review and direct observations](issue-500-evidence/retained-execution/implementation-review.md)
also retain the closure failure described below. This is code review and focused
verification, not positive product acceptance.

### Retained execution qualification

`preparation_runner.py` is one of the 66 retained annual execution sources.
Changing its private scenario call changed its SHA-256 from `1d4d11da...3f90a3`
to `0728934c...2ece66`. The existing #662 loader correctly refused
`RETAINED_ANNUAL_MAPPING_POLICY_UNAVAILABLE`. Earlier reports that the historical
closure was unchanged apply to their recorded revisions, not this implementation.

The separate `issue500-original31b-execution-v1` qualification pins the new
66-source closure `09a61fd3dd0504de05b405ed6b179b5703015b181f9136b0613f39fbc291d7de`.
Its resource SHA-256 is
`b1980666218f1e58c25f541f95b7e3d98574c29df04d139ceb502da1f1581134`.
All nine retained resource files, including the original certificate, remain unchanged.
The candidate and actual deployment-loader replays each reproduced all 500
mapping decisions, including 490 approved and 10 abstained, four saved annual
publications, and 20 classifications. Mapping output bytes equal the committed
#662 output. Saved statement and classification bytes also match, with only the
declared replay execution identity differing.

All four replay commands exited 0. The exact commands, environment, frozen source
hashes, input/output digests, compressed replay tools and logs are retained in
the [qualification receipt](issue-500-evidence/retained-execution/summary.json)
and its integrity manifest. Ordinary saved reads forbade network, parser, current
policy, classification reproduction and full release-membership work. The replay
grants no authority to new sources, filings, publications or valuation releases.
The owning retained mapping/transfer tests passed 45 tests. Formatting initially
reported one test file requiring reformatting; it was formatted and rechecked.
The prior drift refusal and this repair remain distinct evidence.

The earlier full Service run was performed while implementation files changed.
It cannot qualify the final head, regardless of its test count. A complete suite
and final-head CI must run on the frozen delivered revision after this
qualification update.

### Positive discovery and the first unproved judgment

The [discovery results](issue-500-positive-discovery-results.json) retain two
source-screen failures. SEC responses were decoded before text inspection, and
the record distinguishes compressed wire hashes from decoded original hashes.
The first Python text-inspection attempt lacked its optional parser package.
It made no source judgment. The corrected standard-library reader inspected
decoded bytes and retained the resulting observations.

NWPX FY2025 discloses 229,797 unvested RSUs/PSAs, including approximately 172,000
PSAs at target with a 0-200 percent payout range. BWEN FY2025 says no options are
outstanding but discloses 717,266 pooled RSUs/PSUs. BWEN's USD 2.28 grant-date fair
value is not an exercise price. Neither case proves a complete exact inventory
at the frozen common-share date. The BWEN case was [frozen](issue-500-bwen-candidate-freeze.json)
before fetching its original and retains the correction to the earlier NWPX
selection order. No source-screen rejection is relabeled as a formal parser,
mapping, release or calculation result. No filing-wide absence is inferred.

Independent source-owner review also confirms that retained NVE has nonzero
options and only aggregate strikes. Its zero-debt-role evidence does not establish
award absence. The current dilution owner refuses unresolved aggregate strikes
and performance conditions. The source files, relevant notes and identities are
recorded in [#674](https://github.com/sosodennis/value-investment-agent/issues/674).

The first unproved judgment is source-owned completeness and admitted absence
for the required award, convertible and other-share scope. Existing typed
inventory validation, mapping signers and release loaders validate supplied
evidence but do not create that missing semantic judgment. Setting
`complete_inventory=True`, reusing EPS weighted-average shares, or treating a
no-options phrase as no-awards would assert the missing premise. #674 records the
minimum source-owner slice under #499; #669 remains the separate CompanyFacts
canonical-admission issue. This continuation does not implement the complete
#499 inventory or claim all-company support.

Restart with a named issuer/model/cutoff whose qualified original scope supports
the required roles, source-owned coverage decision and exact share date. Then
produce the official Service calculation, inspect it in the actual workspace,
compare every bridge total with an independent Decimal oracle, review the
result, and pass the final head checks. Until then positive calculation,
positive workspace, and its complete numerical oracle remain unexecuted.

## Source verification and zero-role correction, 2026-12-14

PR #671 remains draft and #500 remains open. Follow-up implementation
`8d15d357abb4b8220777ec3eaf40260a5347aa4d` fixes the source-backed false refusal
tracked in [#672](https://github.com/sosodennis/value-investment-agent/issues/672).
It does not establish a positive valuation. The original workspace run below
remains evidence for `ea7d0d53`; it was not rerun or relabeled at this commit.

### Proven zero claims retain their evidence

Current selectors and normalization reproduced four capital roles from each of
two retained NVE originals, accessions `0001376474-23-000283` and
`0001376474-24-000214`. Their exact exhaustive liability partitions establish
zero current/noncurrent debt and finance-lease principal. Independent Decimal
arithmetic verified all eight period/partition results. For FY2024 these include
`1211516 - 1035741 - 175775 = 0` and
`1035741 - 127154 - 729215 - 179372 = 0`, in USD.

The overlap policy mistook their shared positive subtotal proof dependencies
for repeated economic deductions. Two new selector-to-canonical regression
cases failed before the fix with two unexpected overlap entries each. The
policy now omits exact finite Decimal zero contributions when comparing capital
roles. Source evidence remains intact. Positive, negative and nonzero small
amounts retain overlap checks; value/sign guards remain separate. The shared
non-operating-asset overlap helper was not changed. Existing partition guards
still refuse missing, nonzero, conflicting and unsupported evidence.

The installed Service image
`sha256:3d12298f8450d70c1f501e70092a78a9133ea8895e6ad49e93ca53533d635452`
replayed both original-backed cases with the exact committed policy bytes.
The isolated project was `value-investment-agent-denniswong-500-zero-policy`,
Service port 18981 and PostgreSQL port 18982. Both containers were healthy;
`/readyz` returned 200. This retained-source policy check did not acquire SEC
sources, publish a release or exercise a new workspace valuation. SEC identity
resolution was not configured for this narrow run.

`zero-runtime.json` retains all commands and exit codes. Compose config, build,
start, installed-source replay and shutdown exited 0. No project containers or
networks remain. Two project volumes were preserved; the original four #500
volumes and shared images/cache remain. Temporary env and overlay files were
removed. Unrelated running container identities were unchanged.

### External references support bounded decisions

All eight known reference URLs returned HTTP 200. Raw bytes, capture timestamps,
hashes and the independent oracle are retained under
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/`.
The requester identity came from existing authorized runtime configuration.
Initial local parsing attempts did not send HTTP requests; the corrected parser
preserved the complete configured User-Agent. No contact was invented.

| Reference | Adopted conclusion and limit |
| --- | --- |
| [SEC EDGAR API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | CompanyFacts aggregates non-custom, whole-entity facts. Candidate discovery and comparison do not establish custom/dimensional/relationship closure or canonical admission. Frames require exact period checks. |
| [XBRL Calculations 1.1 guidance](https://www.xbrl.org/guidance/adopting-calc1-1/) and [final specification](https://www.xbrl.org/Specification/calculation-1.1/REC-2023-02-22/calculation-1.1-REC-2023-02-22.html) | Totals, duplicate consistency and rounding checks do not prove completeness. The guidance is a review draft; the linked specification is the final 2023-02-22 Recommendation. |
| [Tesla FY2023 original](https://www.sec.gov/Archives/edgar/data/1318605/000162828024002390/tsla-20231231.htm) | Primary debt-and-finance-lease balances include the finance leases. Eight numeric occurrences and two statement-location classifications were independently checked. The current capture has its own identity and does not replace the frozen source or authorize publication. |
| [Stout ASC 842 valuation discussion](https://www.stout.com/en/insights/article/asc-842-impact-business-valuation) | Lease deductions must agree with FCFF, rent/reinvestment and WACC treatment. This supports inspecting the existing model policy; no formula or policy was imported. |
| [Damodaran enterprise-value discussion](https://aswathdamodaran.blogspot.com/2013/06/a-tangled-web-of-values-enterprise.html) | Operating/non-operating scope, consolidated claims and measurement basis require consistent treatment. Historical tax and off-balance-sheet commentary was not adopted as current accounting policy. |
| [IAS 33 official summary](https://www.ifrs.org/issued-standards/list-of-standards/ias-33-earnings-per-share/) | EPS uses period-weighted denominators and reconciles dilution. It does not authorize using diluted EPS shares as the valuation-date denominator. |
| [Arelle XULE documentation](https://arelle.readthedocs.io/en/2.48.0/plugins/popular/xule.html) | Reuse existing XBRL/DQC owners. Validator success does not grant valuation admission. |

Tesla's source oracle reads primary `f-79`/`f-83`, lease-note
`f-1171`/`f-1175`/`f-1177` and operating-lease witnesses at context `c-5`,
2023-12-31, USD scale 6. Finance lease liabilities reconcile to USD 573 million,
operating leases to USD 4,343 million. Tagged classifications `f-1170` and
`f-1173` locate finance leases in the inclusive statement debt lines. Current
automatic debt mapping excludes those inclusive custom concepts. No reachable
automatic double deduction of those Tesla totals was demonstrated. No new
containment engine, per-ticker mapping or pure-debt transform was added.

These rules can be reused across supported disclosures; this evidence does not
establish cross-company positive valuation coverage. Tesla and Microsoft remain
seen research cases. NVE is a source-backed development regression, not an
unseen holdout or a qualified positive.

### The positive gate is also blocked by current quality policy

The earlier source/capital refusal remains the first failure for the frozen
Tesla request. A separate code-path review found that changing issuer cannot
supply a verified automatic positive under current policy. `annual_history.py`
returns `HISTORY_THRESHOLD_UNVALIDATED` and provisional quality even with
complete history. Historical metrics preserve provisional quality, as do the
input, manual revisions and calculation artifact. The bridge assessment and
report require verified quality for the complete verified waterfall.

Direct calculation accepts caller quality but does not create a qualified
automatic preparation or eligible bound bridge. Filling in `verified` would
assert the missing premise. The real MSFT #361 what-if is also provisional and
uses conditional capital/award assumptions. Neither is a substitute positive.

Restart requires a qualified source/capital release for the selected consumer
and a formally supported quality/eligibility path. Source completion alone is
insufficient. No history threshold, model quality floor or UI gate was relaxed;
`supported_history_threshold=null` and #376 deferred remain unchanged. This
records the current blocker; it does not restart #376 or make its fixed-100
research a newly imposed prerequisite. A different product quality path would
need an explicit owner decision and its own source and runtime proof.

The historical 66-source execution certificate excludes the changed policy and
remains unchanged. The all-module automatic release suite digest changes. No
new signer qualification or release publication is claimed. The runtime
manifest's `source_verification_followup` records current tests, independent
review, evidence hashes and final CI separately from the earlier workspace run.


## Current continuation, 2026-12-14

Issue #500 is still blocked and is not merged. Draft [PR #671](https://github.com/sosodennis/value-investment-agent/pull/671)
integrates #668 with `origin/main` at `baefe4c0e798f9fca654e9b1a7cf801c199550d0`.
The dedicated worktree is
`/Users/denniswong/.codex/worktrees/issue-500-qualified-bridge/value-investment-agent`,
branch `codex/issue-500-qualified-bridge`. The integration commit is
`d7d7687c250ae9959547782097f07ea191d86023`. Verified implementation commit is
`ea7d0d536b49714a62c49ccd33fa00a8d6c01473`. PR #671 retains `Refs #500` and
`Refs #669`. It does not close either issue or claim a positive valuation.

The [current runtime manifest](issue-500-runtime.json) contains the canonical
runtime tuple, exact source and artifact identities, independent review,
commands, exit codes, CI receipt, failures and cleanup. Its `prior_receipt`
retains the earlier #668 record without relabeling those runs. The remainder of
this document preserves the earlier investigation and acceptance history.

### Formal eligibility now reaches the bridge

Fundamental Application calls the existing `policies.evaluate_eligibility`
after preparing an input with the installed exact model. The bridge records its
report, eligibility-policy identity and model-specification digest. Its evidence
digest enters the input trace before the final input digest is calculated.
Core carries that typed artifact. The frontend parses and presents the result,
including its rationale and model/policy provenance in the inspector.

No new financial formula was added. Blocked preparations retain
`not_evaluated`. Rejected assessments retain `not_eligible` and their missing
fields, forbidden conditions and issue codes. A source-complete bridge does not
promote provisional history or a missing release. The independent review found
that a permissive model quality floor could otherwise mark a provisional input
eligible. The correction preserves `QUALITY_NOT_VERIFIED`; the counterexample
and verified unit-only control remain in the owner suite. The latter is not
product acceptance. `supported_history_threshold` remains null, and deferred
#376 is not restarted.

### Source recovery corrects the earlier global parser inference

The #507 raw-page EFM refusal remains valid for its original execution. Its
harness overwrote the archive entrypoint with the captured page containing a
terminal SEC edge script. Formal ingestion already uses the existing strict
`sec_integrity.assess_filing_response` owner to prove the raw-to-archive
representation before parsing normalized and archive bytes.

The recovered #504 FY2023 validation object is
`63624218c540b397585f7a62c0f39f2129144d650e642ed67b89e578df20405b`.
Current production integrity owners verified its ten required byte objects,
`matched` identity, `pass` quality, 1,696 facts and no blocking findings, in a
network-disabled container. Normalized archive HTML is
`7118ce954b12dd5f43597f3939f0be4500b23f37086b2bd845653d9fb308f7ed`.
The raw #504 and #507 captures retain different hashes. Their identical
normalized bytes do not make their execution or publication identities equal.
The replay receipt is retained at
`/Users/denniswong/.codex/issue-evidence/500-qualified/issue504-original-integrity-replay-receipt.json`,
SHA-256 `02bc869e7c8015e5a8960d458944d2e6b816d2a2f5461500128738a2ac741a92`.

This proves source recovery and integrity feasibility. It is not a current
parser-action qualification, valuation-purpose preparation or valuation release.
The supported source owner refuses a statement-purpose preparation reference on
a valuation request with `ORIGINAL_PREPARATION_PURPOSE_MISMATCH`.

The source-role review also preserves meaningful Tesla limits. Custom debt
subtotals include finance leases, so deducting those balances again would double
count. The D&A-like custom concept includes impairment. The options disclosure
uses an aggregate weighted-average exercise price and plan dimensions, and the
filing contains convertible-share observations. Existing exact dilution policy
refuses those unsupported representations. No full awards, conversions or
multi-class support was added. CompanyFacts candidates remain diagnostic and
cannot supply canonical facts or override these boundaries.

### Installed workspace partial and refusal controls

The final Service and app images were built from the verified implementation.
All 278 Service and 834 Core Python source files matched the worktree. The
Service image is `sha256:bfa54ddaba1ebe83ea09883bab5ce4b150d6f0bb8b7c55dc435a2e97fc4fba24`;
Core is `sha256:331cf17450e98a5069348b393093589466c9ad18885eb96dd21814ae43888e47`.
The app project was `value-investment-agent-denniswong-500-qualified-app`.
The Service project was `value-investment-agent-denniswong-500-qualified-service`.
The manifest records ordered Compose files, their hashes, the env-file hash,
ports, container identities and actual bindings. The SEC overlay was included;
`/readyz` reported `identity_resolution_configured=true`.

Exact-commit `scripts/acceptance_preflight.sh` passed with
`REQUIRE_SEC_IDENTITY_RESOLUTION=1`. The first workspace run was retained as a
runtime authorization failure, `IDENTITY_RESOLUTION_NOT_AUTHORIZED`, run
`7e036e5e-dd4b-4b3f-bc9d-1f7b1b90ee55`. The corrected disposable runtime
allowlist contains only the actual workspace organization. This configuration
repair does not grant source or valuation qualification.

Using the normal workspace ticker and Start analysis flow produced:

- Thread `thread_5bc3021c-6d2f-46c8-9ae1-f0b3cf766a14`.
- Run `9b2c4c43-fcbd-42e9-a3e5-42b5b3545864`.
- Saved report artifact `fbe1d1b5-b9fe-441b-8d3c-aa894d59a720`.
- Model `fcff_dcf-v2`, retained snapshot
  `snapshot-2c3526d005743b715251256f9e5b8d40`, cutoff `2024-03-01T00:00:00Z`.
- Preparation `ae4c950404b7d6d10c86464ea83f00a5803328831f66ffb6cdb9ce6e4c888b71`.
- Bridge `99194ab55c4c3de9b60ba72a3959597b5dfdccf95ad321302059b24e582f4e76`.

The official preparation is `abstained`, bridge `partial`, supporting evidence
`missing`, and eligibility `not_evaluated`. It has 18 capital-role rows. Cash
is present and ten required capital roles are missing. The UI says calculation
was skipped and withholds EV, equity, diluted-share and per-share totals.
The normal ticker flow did not submit an explicit fiscal selector. It is a
partial reading control, not the frozen positive request.

The user flow inspected cash, selected its filing candidate and expanded
Technical identity. It displayed accession `0001628280-24-002390`, instant
`2023-12-31`, unit `iso4217:USD`, availability `2024-01-27T02:00:20Z`, cutoff,
source hash `44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`
and its exact mapping decision. Reopening the saved run URL and selecting
Fundamental in fresh IAB tab 9 preserved the partial result and artifact.

The separate frozen FY2023 explicit selector returned HTTP 422,
`FISCAL_PERIODS_UNAVAILABLE`. Its response SHA-256 is
`de8b835f6c79717e2cc6b70e9330e931f6050eb46bb25d4fcdb6bcd65d4e5248`.
The retained-snapshot prepare returned HTTP 200 with an abstention, SHA-256
`941b598539b86f6761db9b9309a9f34f83830084c77c5c00e04cced1ec4f7e1d`.
These outcomes are not interchangeable. Neither is positive acceptance.

The independent source oracle read the exact retained original, verified its
hash and matched both cash occurrences without dimensions, `f-41` and `f-619`,
context `c-5`, to USD 16,398,000,000 using Decimal scale 6. It checked issuer,
instant, unit, accession, availability and cutoff against the selected bridge
witness. Every official preparation field equaled the persisted workspace
report. Missing role values stayed null. There is no official EV or per-share
arithmetic to compare because calculation was withheld.

The reproducible commands, all exit 0, were:

```sh
PYTHONPATH=finance-agent-core uv run --frozen --project fundamental-service python /Users/denniswong/.codex/issue-evidence/500-qualified/service-controls.py
uv run --frozen --project fundamental-service python /Users/denniswong/.codex/issue-evidence/500-qualified/source-and-report-oracle.py
```

### Verification and cleanup

The final owner/Decimal/revision/retained suite passed 197 tests at the verified
implementation. Independent review passed 127 owner/API/revision tests, 95
frontend parser/report tests and a Service-to-Core binding/idempotence probe.
It reported no remaining findings. Frontend lint/type checks, generated contract
checks, changed-file formatting/types, Ruff and architecture checks passed.
The earlier full frontend run passed 670 tests before the final parser
regression was added. Exact implementation CI includes that regression.

[CI run 49248626508](https://github.com/sosodennis/value-investment-agent/actions/runs/49248626508)
passed all 14 applicable checks at `ea7d0d53`, including
`fundamental-service-contract-gate`: 7,294 passed, 872 skipped, six warnings.
The typed caller boundary passed 19 with one warning. The conditional
`fundamental-release-gate` was skipped by workflow conditions. A later commit
contains acceptance metadata only and requires its own final-head CI receipt.

None of the changed Service modules belong to the historical 66-file retained
execution closure. Its certificate and executing bytes remain unchanged.
The all-module `automatic_release_suite_digest()` changes. No new mapping,
parser-action or signer qualification was executed, and no new release is
claimed. Retained statement publication and read authority do not authorize a
new valuation publication. Source, parser, mapping, qualification and execution
closure boundaries remain separate.

The architecture skill maintenance check compared all three project agent
skills with the implemented transport and Service change. Ownership, topology,
workflow and runtime boundaries remain current. No skill update was needed.

Both project-specific Compose `down` commands exited 0. Label queries confirmed
no issue-owned containers or networks remain. All four retained named volumes
were inspected and preserved. Temporary env and task-specific overlay files
were removed. Shared images/cache and unrelated projects were preserved.
The dedicated worktree and branch remain because PR #671 is open. No merge or
issue closure is reported.

### Remaining gate and restart

The first unproved decision is still a valuation-purpose, qualified source set
for the frozen issuer/model, with complete applicable operating, capital,
share-scope, award and quote evidence. Recovering originals or a statement
profile does not supply that decision. Use the existing original-preparation,
source-plan, mapping and release owners to bind the smallest required standard
role slice. Preserve unsupported Tesla awards and convertibles. Do not expand
#500 into their full inventory or use conditional hypotheses as exact claims.

Restart the positive workspace and Decimal bridge acceptance only when a
qualified installed release returns an eligible artifact bound to the exact
input digest. Otherwise keep the partial/refusal evidence and leave #500 open.
The Apple partial source control was not rerun in this continuation. No new
parser execution, CompanyFacts admission, valuation release or real-positive
bridge arithmetic is claimed. Deferred #339, #350 and #376 remain deferred.

## Historical record before this continuation

Status: WIP. No valuation-eligible positive case was found in the latest
retained Service evidence. This record preserves the first unproven judgment
and the refusal evidence. It does not claim that the statement-complete Tesla
case is a complete valuation.

## Frozen cases

The case manifest is [issue-500-cases.json](issue-500-cases.json). It selects
`fcff_dcf`. The consumer-required roles are cash, non-operating assets, current
and long-term debt, operating and finance lease liabilities, preferred claims,
non-controlling interests, and ordinary shares. Enterprise value, equity value,
diluted shares, and per-share value remain calculation artifact outputs.

The current `fcff-valuation-requirements-v4` Service profile also returns
convertible, extra share-class, award, inventory, and quote evidence as
supporting roles. The bridge contract reports required-role status separately
from supporting-role status. These supporting inputs stay inspectable when
present; their full #499 coverage is not a global prerequisite for this output.

The positive candidate is Tesla FY2023 accession `0001628280-24-002390`, from
2023-01-01 through 2023-12-31, with valuation timestamp and availability cutoff
`2024-03-01T00:00:00Z`. The #625 installed execution is
`f150c08f-a8a7-4ce1-b782-5d9f028750c3`. Its outcome is `correct_complete` for
the bounded 25-row statement profile and its statement quality is `verified`.
The publication is inactive and valuation eligibility is `not_evaluated`.
The frozen expected product outcome is refusal with no complete per-share
waterfall.

Apple FY2024 is the retained partial source control. Its #625 installed
execution `806c2de7-b20f-4751-8de1-049417b3cd15` is `correct_partial`, the
publication is inactive, and valuation eligibility is `not_evaluated`. The
independent source review records that separate FX is unavailable and full FX
and cash composition remain unresolved. This remains a partial source control,
not a valuation result.

## Eligibility finding and restart condition

The first unproven judgment is whether any installed issuer/model artifact
binds a positive valuation-eligibility decision to its exact snapshot, model,
capital-role profile, valuation date, and calculation input digest. The latest
#625 result file has 16 fixed issuer-year outcomes: one statement
`correct_complete`, six `correct_partial`, and nine `correct_refusal`. All
valuation eligibility values are `not_evaluated` where a publication exists.
The Tesla control therefore remains ineligible even though its statement row
profile passed.

Resume the positive acceptance only when the Fundamental Service produces an
installed eligible result for the same issuer, security, model and version,
snapshot, consumer-required role set, period, and valuation timestamp, with
every required role bound to source facts or an explicit assumption. Supporting
long-tail gaps must stay visible and must not be described as complete. A test
fixture may verify arithmetic and report behavior. It cannot satisfy this
product acceptance condition.

## Retained evidence

The source accession, period, cutoff, primary source identity, execution IDs,
statement outcomes, and expected partial/refusal behavior are frozen in the
manifest. The full #625 results and independent review remain in
[issue-625-results.json](issue-625-results.json) and
[issue-625-acceptance.md](issue-625-acceptance.md). No #625 source result is
relabelled by this issue.

## Implementation and arithmetic evidence

Feature source commit: `2ff0e7d55ea870e0f6172b875cecf95011692928`, based on
`origin/main` at `9da96b66f6d3ca0396b7ba6d64fa3ef89ef0ffb2`.

The bridge lives in Fundamental Service preparation and calculation contracts.
It binds its evidence digest to the prepared input digest and exposes required
roles separately from supporting roles. Agent Core validates and carries the
contract. The frontend projects Service artifacts and withholds equity,
diluted-share, and per-share totals unless the bridge is eligible and matches
the calculation identity.

The independent review found that the FCFF base-revenue calculation node had
no exact source link. The Service now records `assumptions.forecast.base_revenue`
with the selected revenue fact ID and source hash. The calculation node points
to that assumption, and the report links the assumption to the raw fact in the
evidence inspector. The same review identified a defense-in-depth gap for
supporting capital roles. The report now withholds eligible totals when any
supporting role that affects debt or share count is missing, conflicting,
unsupported, or refused. Annual diagnostic gaps do not trigger that guard.

An independent Decimal oracle recomputes
`equity = enterprise value + cash + non-operating assets - debt - preferred
- finance leases - non-controlling interests` and
`per-share value = equity / diluted shares` at precision 50. It compares each
result with the Service artifact nodes and verifies units. Positive and negative
equity cases, missing roles, conflicts, wrong identity, future evidence,
currency/unit mismatch, negative debt, overlapping observations, and
share-period mismatch are retained in the owner tests. The final focused run
after the independent review passed 177 tests. Its exact command was:

```sh
uv run --python 3.12 --frozen --extra dev --project fundamental-service pytest \
	fundamental-service/tests/test_equity_bridge.py \
	fundamental-service/tests/test_valuation_preparation.py \
	fundamental-service/tests/test_calculator.py \
	fundamental-service/tests/test_verification.py \
	fundamental-service/tests/test_enterprise_research.py \
	fundamental-service/tests/test_decimal_context.py \
	fundamental-service/tests/test_conditional_revision.py -q
```

Exit code: `0`. The full frontend suite passed 668 tests across 74 files with
`npm run test -- --run --pool=forks --maxWorkers=1 --no-file-parallelism`
from `frontend/`. `npm run typecheck && npm run lint` also exited `0` from
`frontend/`. The Agent Core caller tests exited `0` with 152 passed and 1
skipped:

```sh
uv run --project finance-agent-core pytest \
	finance-agent-core/tests/agents/fundamental/test_fundamental_service_client.py \
	finance-agent-core/tests/agents/fundamental/test_valuation_revisions.py \
	finance-agent-core/tests/agents/fundamental/test_fundamental_service_cutover.py \
	finance-agent-core/tests/agents/fundamental/test_service_request_producer.py -q
```

The caller-boundary tests exited `0` with 19 passed. They require the shown
`PYTHONPATH`; the first invocation without it failed collection with exit `2`.

```sh
PYTHONPATH=finance-agent-core:fundamental-service/tests \
uv run --python 3.12 --frozen --extra dev --project fundamental-service pytest \
	scripts/tests/test_fundamental_preparation_boundary.py -q \
	scripts/tests/test_health_client_boundary.py \
	scripts/tests/test_segment_client_boundary.py \
	scripts/tests/test_cash_client_boundary.py \
	scripts/tests/test_check_isolated_storage.py
```

TypeScript, ESLint, Fundamental Service Ruff, changed-source mypy, formatting,
architecture guard, generated contract comparison, and pre-commit passed with
exit `0`.

The backend source checks were:

```sh
uvx --from ruff==0.14.10 ruff format --check \
	fundamental-service/src/fundamental_service/operating_projection.py \
	fundamental-service/src/fundamental_service/enterprise_projection.py \
	fundamental-service/src/fundamental_service/calculator.py \
	fundamental-service/src/fundamental_service/verification.py \
	fundamental-service/src/fundamental_service/valuation_preparation.py \
	fundamental-service/tests/test_enterprise_research.py \
	fundamental-service/tests/test_equity_bridge.py \
	fundamental-service/tests/test_decimal_context.py
uvx --from ruff==0.14.10 ruff check fundamental-service
python scripts/architecture_guard.py
uv run --project fundamental-service --with mypy==1.19.1 mypy \
	--no-incremental --follow-imports=silent --ignore-missing-imports \
	fundamental-service/src/fundamental_service/operating_projection.py \
	fundamental-service/src/fundamental_service/enterprise_projection.py \
	fundamental-service/src/fundamental_service/calculator.py \
	fundamental-service/src/fundamental_service/verification.py \
	fundamental-service/src/fundamental_service/valuation_preparation.py
```

Each command exited `0`. The contract command was
`bash scripts/generate-contracts.sh`; it exited `0`, emitted matching
Service/Core fiscal schemas, and regenerated OpenAPI and TypeScript contracts.
The independent Service release verifier exited `0` with decision `pass`, 10
engineering positive cases and 11 abstain/degraded cases. Those fixtures prove
arithmetic and release-gate behavior only. They are not issuer product
acceptance.

The final local release-verifier report is
`/tmp/issue500-verification-final-4.json` with SHA-256
`7ca188275de985f22316a6ccf726714c244c84c2db64abe9eab116662c6a0068`. Its
source records are Apple FY2024 accession `0000320193-24-000123`, Tesla FY2023
accession `0001628280-24-002390`, and Tesla FY2024 amended accession
`0001104659-25-042659`. These are the release-gate fixture cases, not the
installed Tesla FY2023 statement publication.

The verifier command was
`uv run --python 3.12 --frozen --extra dev --project fundamental-service python -m fundamental_service.verification_gate --cohort fundamental-service/tests/fixtures/verification/golden_cohort.json --report /tmp/issue500-verification-final-4.json`
from the repository root. It exited `0`.

## Formal Service and workspace attempts

The dedicated Service project is
`value-investment-agent-denniswong-500-acceptance`, using
`compose/verification/docker-compose.issue280-operations.yml`, Service port
`18080`, and PostgreSQL port `15481`. The first Service image was
`sha256:bdbd97b6863a8fe4f10cb414be2f4d207753f26ce945479312eee049d2e6687f`.
The live Service returned `{"contract_version":"internal.v1","status":"ok"}`.
Readiness returned `ready` and
`identity_resolution_configured=false`. This isolated runtime has no issuer
snapshot.

The official `POST /v1/valuation/prepare` request used issuer `0001318605`,
security `TSLA`, model `fcff_dcf`, snapshot
`snapshot-2c3526d005743b715251256f9e5b8d40`, and release digest
`d81cbdd6e2a3f91b33bde24d6e06aee84ca2f27d36617ca50d889aeb8656d3ff`. At
`2026-12-13`, command
`PYTHONPATH=finance-agent-core:fundamental-service/tests uv run --python 3.12 --project fundamental-service python -`
sent an authenticated official request and exited `0` after observing HTTP
`404 SNAPSHOT_NOT_FOUND`, non-retryable, with correlation
`issue500-tesla-fy2023-refusal-001`. This proves the runtime's missing-snapshot
response. It does not prove a capital-role refusal or a successful bridge
calculation. The same request was repeated after rebuilding Fundamental from
the issue branch; that result is recorded below.

The app Compose configuration validated with the three ordered files and the
private runtime env file. Its first build attempt exited `1` when BuildKit
could not connect to the shared Docker daemon at
`/Users/denniswong/.docker/run/docker.sock`; no app container started during
that attempt. The Docker daemon later recovered without a restart. The app
stack then built and started with exit `0`, and the Fundamental Service image
was rebuilt from this issue branch with exit `0`. A `docker compose ps`
immediately after that rebuild again exited `1` during a transient daemon
disconnect; subsequent health checks and the exact acceptance preflight passed.
The earlier `node:22` image metadata timeout remains a separate preserved
failed attempt.

The first unproven judgment therefore remains whether an installed
issuer/model/snapshot artifact carries a valuation-eligible capital-role
decision bound to the same calculation input. Resume positive acceptance only
after the Service installs such a result for the frozen issuer, security,
model/version, period, cutoff, and consumer-required roles. Then inspect the
bridge in the formal workspace and record its exact artifact and runtime
identities.

## Full gates and independent review

The final local full Service run collected 8,141 tests and was interrupted with
exit code `130` at 27% after the shared Docker daemon stopped. Its retained
PostgreSQL-backed authority test lost its database connection. An earlier full
Service attempt recorded 7,228 passed, 875 skipped, and 38 failed before the
bridge revision-binding fix; the original log remains at
`/tmp/issue500-service-full-final.log`. The affected revision, asset, Decimal,
preparation, and scenario tests passed in focused owner runs. The dedicated
GitHub final-head gate later completed successfully.

Independent review covered the final code and documentation through
`ed1e1c3ca439297a78274986778b05b935b17b0a`. The reviewer traced the
base-revenue calculation node through its assumption to the exact source fact,
checked the supporting-role gate, and verified input-digest rebinding through
manual and conditional revisions. No P1 or P2 findings remain. The reviewer
did not run tests. The earlier pre-fix review findings were resolved. The
`architecture-skill-maintainer` workflow also checked the
`agent-implementation-extractor`, `agent-debug-review-playbook`, and
`architecture-standard-enforcer` entrypoints; no agent topology or guidance
change was needed. Source acquisition, parser qualification, and retained
execution qualification closures were not changed by this issue.

GitHub Actions run `49126263404` passed on exact head
`ed1e1c3ca439297a78274986778b05b935b17b0a`. The
`fundamental-service-contract-gate` passed its complete Service suite; its
typed caller boundary had 19 passed and 1 warning. Frontend lint, typecheck,
tests and production build passed, as did backend checks, contract codegen,
release verification, offline fixture contracts, PostgreSQL integration, and
all other applicable jobs. The configured conditional
`fundamental-release-gate` was skipped. `gh pr checks 668 --repo
sosodennis/value-investment-agent` exited `0` with 14 passing checks and that
one workflow skip. This receipt is for the exact head above; the acceptance
metadata commit that adds this record requires its own final-head CI.

## Initial Service and workspace attempt before source recovery

The exact runtime tuple is retained in
[issue-500-runtime.json](issue-500-runtime.json). It pins the worktree, branch,
commit, ordered Compose files, env-file path and digest, ports, browser tab,
container and image identities, and cleanup. The private runtime file
`/tmp/issue500-runtime-values.env` had SHA-256
`4be211638b9abc53ef2c33a91ac56ae31ebe4101c65b82ccdabad0c40ccbf4a8`. It used a
locally generated Fernet key as directed by the repository docs; no FRED key
or external provider credential was configured.

The app project was
`value-investment-agent-denniswong-500-app`, with ordered Compose files
`docker-compose.yml`, `docker-compose.override.yml`, and
`compose/verification/docker-compose.issue325-app-fundamental.yml`. Backend,
frontend, LLM provider, PostgreSQL, and Redis published ports were `18512`,
`18515`, `18513`, `18510`, and `18511`. The Fundamental project was
`value-investment-agent-denniswong-500-acceptance`, using
`compose/verification/docker-compose.issue280-operations.yml`; Service and
PostgreSQL ports were `18080` and `15481`. Fundamental readiness was `ready`
with `identity_resolution_configured=false`.

The app startup command exited `0` after the earlier daemon failure:

```sh
docker compose -p value-investment-agent-denniswong-500-app \
  --env-file /tmp/issue500-runtime-values.env \
  -f docker-compose.yml -f docker-compose.override.yml \
  -f compose/verification/docker-compose.issue325-app-fundamental.yml \
  up -d --build backend frontend
```

The Fundamental Service was rebuilt from this worktree and started with exit
`0`. Its final image identity was
`sha256:9ab8bb5498fd24232339eaa8954976c9294d217bca6ee72dd904bf06e3bc8b15`.
The backend and frontend image identities were `sha256:1186db64604387482c79c98d5123beb8731cde79434e0599df5a28d2ed4ebea6` and
`sha256:d359796fd440a26fd234779dc98ac82b8e839e8a072f4413d60e315d02e244e4`.
The app and Fundamental Compose `config --quiet` commands exited `0`.

The repo acceptance gate ran against exact commit
`ed1e1c3ca439297a78274986778b05b935b17b0a` and exited `0`:

```sh
ACCEPTANCE_MANIFEST=docs/acceptance/issue-500-runtime.json \
  scripts/acceptance_preflight.sh
```

The gate verified Git cleanliness and ancestry, both Compose input sets,
environment digests, current published ports, backend `/health`, and
Fundamental `/readyz`. It does not establish valuation eligibility.

Using the rebuilt Service image, an authenticated official
`POST /v1/valuation/prepare` for the frozen Tesla FY2023 snapshot and
`fcff_dcf` model returned HTTP `404 SNAPSHOT_NOT_FOUND`, `retryable=false`,
with correlation `issue500-tesla-fy2023-refusal-001`; the probe command exited
`0` after asserting that expected response. The request did not reach
capital-role evaluation. It is missing-snapshot refusal evidence, not a
capital-role refusal.

The actual packaged workspace accepted a disposable local registration
(`POST /api/v1/auth/register`, HTTP 201) and sign-in. Browser tab 2 opened
`http://127.0.0.1:18515/workspace`; Activity showed no workflow activity and
the Fundamental statement reader had no selectable company or edition. The
workspace status was `Disconnected`. No saved Fundamental calculation report
or bridge artifact was available to inspect. An eligible analysis was not
started. The retained Apple FY2024 #625 result remains partial with an inactive
publication; it was not installed in this isolated Service, so an official
Apple valuation read was not run.

The first unproven judgment remains whether any installed artifact binds a
positive valuation-eligibility decision to the exact issuer, security,
model/version, snapshot, required capital roles, valuation date, and
calculation input digest. Tesla's #625 `correct_complete` outcome covers its
bounded statement row profile only; publication remains inactive and
valuation eligibility `not_evaluated`. Resume positive acceptance only after
the Service installs a digest-bound eligible result for the frozen case, with
source or explicit-assumption provenance for every consumer-required role.
Then inspect the actual saved report in the connected workspace and run the
partial/refusal controls. Do not treat the test fixtures as product acceptance.

## Recovered Service and workspace outcome

I restored the hash-verified Tesla source objects and the isolated #625
database copy. The original #625 files remain untouched. The retained SEC
filing is
`/Users/denniswong/.codex/issue-evidence/625/cohort/metadata/tesla_fy2023-original.htm`,
SHA-256 `44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`.
The Tesla-only database dump hash is
`fd7dad6c077d17ad7b320e68776bb246221e2729d79ec40269e288ed6f94f994`. Its
content archive hash is
`908a588253345aaf094c2b4dcb43bac3c7fa68ab384b52530202daa131fc731f`; all 131
retained content hashes matched the archive manifest.

The isolated Service installed one snapshot with 64 facts and one data
release. The active annual release profile is
`annual-statements:0d3630cc13f229a73eabb1fa9bedc5f8fd8e22fc1b83ad23b4f02e63d0e146a9`,
manifest digest
`d81cbdd6e2a3f91b33bde24d6e06aee84ca2f27d36617ca50d889aeb8656d3ff`,
activation revision `1`, timestamp `2026-12-13T18:08:54.612044Z`. The annual
read response at `/tmp/issue500-tesla-annual-read.json` has SHA-256
`50a1e3bd9edbf28a963636883ae92741d70230cad6030187e6b9e857b8a2f7e8`.

In workspace tab 3 at `http://127.0.0.1:18515/workspace`, I selected Tesla,
Inc. FY2023 and read the Annual statement. The report showed CIK `0001318605`,
TSLA, USD, cutoff `2024-03-01T00:00:00Z`, and statement quality `verified`.
It also said valuation eligibility had not been evaluated. The annual tables
contained 7 income rows, 11 balance-sheet rows, and 7 cash-flow rows. The UI
describes these rows as a supported main-line-item subset, not a complete
statement. The read artifact ID was
`845d5084-53da-46f7-8e04-ad3aefc55a72`.

The authenticated official `POST /v1/valuation/prepare` returned the frozen
Tesla `fcff_dcf` role-level refusal. The exact response is saved at
`/tmp/issue500-tesla-prepare-after-restore.json`, SHA-256
`d712ed7ce203f17023ceac8ca75cb6a17751ed8a1a67f0b8c2f8c21d7f66a70a`. It used
correlation `issue500-tesla-fy2023-restored-prepare-001`, snapshot
`snapshot-2c3526d005743b715251256f9e5b8d40`, snapshot manifest digest
`6c6b2f89828727c1efb224c5243f22184ae5c067ce29014cd261c1b7095adf68`, release
digest
`d81cbdd6e2a3f91b33bde24d6e06aee84ca2f27d36617ca50d889aeb8656d3ff`, and
valuation timestamp `2024-03-01T00:00:00Z`.

The Service returned model `fcff_dcf`, version `fcff_dcf-v2`, status
`abstained`, quality `abstain`, issue `VALUATION_REQUIRED_FACTS_MISSING`,
bridge status `partial`, and eligibility `not_evaluated`. Cash was the only
present required role: USD 16,398,000,000 from accession
`0001628280-24-002390`, period end `2023-12-31`, available at
`2024-01-27T02:00:20Z`, source hash
`44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`, selected
with policy `pit-v1`. Ten other required capital roles were missing:
non-operating assets, current and long-term interest-bearing debt, current and
long-term operating leases, current and long-term finance leases, preferred
claims, non-controlling interests, and common shares. Supporting roles for
convertibles, other share classes, awards, award inventory, and the valuation
date quote were missing. FCFF preparation also lacked capex, depreciation and
amortization, contract assets, accrued operating liabilities, and deferred
revenue. The result had no prepared input or calculation nodes. It reported no
enterprise value, equity value, diluted-share count, or per-share value.

The workspace first returned `IDENTITY_RESOLUTION_NOT_AUTHORIZED` for run
`fc6e96a1-925d-424a-940f-543ef8dbb545`. The task-specific Service overlay now
supplies the documented SEC User-Agent. Its
`FUNDAMENTAL_SERVICE_INGESTION_ORGANIZATIONS` value contains only the local
workspace organization ID `d368ca71-a748-4d49-954e-ba4222d4b8f5`. The Service
uses this allowlist for both identity resolution and SEC ingestion. No
`POST /v1/data/ingestions` request ran. Service readiness returned `ready` with
`identity_resolution_configured=true`. Source acquisition, parsing, mapping
qualification, and retained execution qualification closures did not change.

The first C1 workspace run was `5387287d-e0a1-4907-a68d-837131c522b6`, thread
`thread_e5ea6efd-3be9-441e-866c-bbda5e4fdaec`, report artifact
`a1396e5f-b8fe-4a45-a174-b5cc1e841e63`. Core selected `reit_ffo` with no
financial reports. `service_request_producer` raised
`VALUATION_MODEL_UNAVAILABLE` before it sent a valuation request to the
Fundamental Service. The report showed `Preparation digest: Unavailable` and
no waterfall. This initial caller refusal is preserved as a failed integration
attempt. The model-selection repair and the post-fix Service artifact are
recorded below.

The SEC parser overlay was not used. The source `.env` still names taxonomy,
EDGAR, XULE, and DQC assets under deleted `/private/tmp` paths. The current
runtime did not parse or ingest a filing. It served the retained #625 source
objects and resolved the issuer through SEC identity lookup. The exact
identity, image, and port tuple is in [issue-500-runtime.json](issue-500-runtime.json).
The final `scripts/acceptance_preflight.sh` attempt used
`REQUIRE_EXACT_COMMIT=0 ACCEPTANCE_MANIFEST=docs/acceptance/issue-500-runtime.json`
and exited `1` before health checks. The manifest validator requires
`docker-compose.issue312-sec-ingestion.yml` when SEC identity is required. That
overlay's taxonomy, EDGAR, XULE, and DQC paths are unavailable. No parser or
ingestion result is claimed.

The first unproven judgment remains whether the installed source set can
produce an eligible valuation for this issuer and model. Tesla's #625
`correct_complete` outcome covers only its bounded statement row profile. Its
publication remains inactive and eligibility remains `not_evaluated`. The
workspace model-selection blocker is resolved by the post-fix run below. Resume
positive acceptance only after the Service installs a digest-bound eligible
result with provenance for every required capital role and required FCFF input.
The retained Apple FY2024 case remains a #625 partial source control and was
not installed for a Service valuation read. Test fixtures do not satisfy
product acceptance.

## Workspace retest after model-selection repair

Commit `138605c36d8d2397f39e361018e91eb7a6d50a59` excludes specialist models
when the issuer classification does not match. The named Tesla workspace
consumer now selects `fcff_dcf`; the previous `reit_ffo` caller refusal remains
in the history above.

The first post-fix C1 workspace report was created at `2026-12-13T21:02:40Z`
on the rebuilt app and Fundamental Service stacks. Browser tab 3 opened
`http://127.0.0.1:18515/workspace` as `issue500-local@example.test`. Thread
`thread_f0dbb4a9-5e07-42b3-86d8-64880124b1bf` contains run
`de132024-116e-43f5-aed7-d21662157205` and report artifact
`3fdb275e-b1d2-48e5-8f1b-043e3403d1a3`. The saved artifact was read through
`/api/v1/artifacts/3fdb275e-b1d2-48e5-8f1b-043e3403d1a3?run_id=de132024-116e-43f5-aed7-d21662157205`.

The report carries the official Service preparation for issuer `0001318605`,
security `TSLA`, model `fcff_dcf-v2`, profile
`fcff-valuation-requirements-v4`, snapshot
`snapshot-2c3526d005743b715251256f9e5b8d40`, and valuation timestamp
`2024-03-01T00:00:00Z`. Its preparation digest is
`ae4c950404b7d6d10c86464ea83f00a5803328831f66ffb6cdb9ce6e4c888b71`; bridge
evidence digest is
`99194ab55c4c3de9b60ba72a3959597b5dfdccf95ad321302059b24e582f4e76`.

The Service returned `status=abstained`, bridge `partial`, and eligibility
`not_evaluated`, with issue `VALUATION_REQUIRED_FACTS_MISSING`. Cash is the only
present required capital role: USD `16398000000`, accession
`0001628280-24-002390`, instant `2023-12-31`, available at
`2024-01-27T02:00:20Z`, unit `iso4217:USD`, source SHA-256
`44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`, and
mapping decision
`automatic-mapping-429f9d1c3d004ac7885bdd82db5c44b3dbeae2e349143ae498089048be0b4971`.
The workspace evidence inspector exposed the source filing URI, XBRL concept,
period, currency, unit, point-in-time policy, source availability, and mapping
identity for this row.

The Service marked ten required capital roles missing: non-operating assets,
current and long-term debt, current and long-term operating leases, current and
long-term finance leases, preferred claims, non-controlling interests, and
common shares. Seven supporting roles were missing: convertibles, other share
classes, equity-award quantity, unrecognized compensation, exercise price,
award inventory, and valuation-date quote. Preparation also lacked five FCFF
inputs: capex, depreciation and amortization, contract assets, accrued
operating liabilities, and deferred revenue. The artifact had no prepared
input or calculation nodes. The report showed the cash source and missing-role
reasons, then stated that calculation was skipped. It rendered no EV, equity,
diluted-share total, or per-share value.

This run resolves the workspace integration blocker: Core sent the frozen
`fcff_dcf` request and the report rendered the role-level Service refusal. It
does not establish a valuation-eligible positive case. No source parser,
ingestion, accounting mapping, release qualification, or retained execution
closure changed. The #507 parser evidence remains separate from valuation
eligibility.

### #499 source-role decision

The Service result proves that the installed Tesla snapshot lacks ten required
capital roles and five FCFF inputs. It does not prove that the filing omits
those facts. The #625 publication covers a bounded statement-row profile, and
its `candidate_evidence` does not admit the missing valuation roles.

The retained #507 parser result for the same accession has calculation
qualification `PARSER_VALIDATION_BLOCKED` with
`EFM.5.02.05.disallowedElement`; its accounting semantics are
`not_evaluated_by_parser_evidence`. Those observations cannot support a new
capital-role mapping or an eligibility decision. This run therefore does not
start a #499 role slice. Reopen that work when a parser result for the exact
filing passes its owning qualification, or when a separately approved source
path yields role-bound evidence for the frozen issuer, security, model, and
cutoff. Then select only the consumer-required roles and preserve explicit
missing, conflict, unsupported, and refusal outcomes.

### Fresh workspace operation

I entered `TSLA` in the same workspace and clicked **Start analysis**. The run
completed as `b2147c26-cc57-409c-985b-61b2451b560b` in thread
`thread_30dc7d3d-82b7-434c-947b-4a9ac401cfab`. The report artifact is
`68a0579e-2a43-48fe-adaf-21f52c51dbb7`. The workspace viewport was 1280 by 720.
The report again selected `fcff_dcf-v2`, showed the cash source and missing
roles, and skipped calculation. It displayed no EV, equity value, diluted-share
total, or per-share value. The evidence inspector linked the cash row to the
same source accession, instant, cutoff, unit, and mapping decision recorded
above.

The earlier `reit_ffo` run, the first post-fix run, and this fresh run remain
separate records. The latest report completes the real workspace partial and
refusal control. No positive valuation-eligible case is available in the fixed
#625 outcomes or the isolated Service snapshot.

The final runtime tuple used implementation commit
`138605c36d8d2397f39e361018e91eb7a6d50a59`. The app Compose project was
`value-investment-agent-denniswong-500-app`, with ordered files
`docker-compose.yml`, `docker-compose.override.yml`, and
`compose/verification/docker-compose.issue325-app-fundamental.yml`. It used
`/tmp/issue500-runtime-values.env`, SHA-256
`aee5d66d3b011b90d3add73782398c3a14dd8d5f3692d9fee418259ae0fcdbd6`, and ports
18512 for the backend, 18515 for the frontend, 18513 for the LLM provider,
18510 for PostgreSQL, and 18511 for Redis. The Fundamental project was
`value-investment-agent-denniswong-500-acceptance`, with ordered files
`compose/verification/docker-compose.issue280-operations.yml` and
`compose/verification/issue-500-tesla-fy2023.yml`. It used the same env-file
digest and ports 18080 for the Service and 15481 for PostgreSQL. The backend
image was `sha256:a1376db959e124f7d8bcac84d5e2e2209367f2f82bc135284d0a5b1397e4d656`;
the Fundamental Service image was
`sha256:9ab8bb5498fd24232339eaa8954976c9294d217bca6ee72dd904bf06e3bc8b15`.

Both Compose configuration commands exited `0`:

```sh
docker compose --env-file /tmp/issue500-runtime-values.env -p value-investment-agent-denniswong-500-app -f docker-compose.yml -f docker-compose.override.yml -f compose/verification/docker-compose.issue325-app-fundamental.yml config --quiet
docker compose --env-file /tmp/issue500-runtime-values.env -p value-investment-agent-denniswong-500-acceptance -f compose/verification/docker-compose.issue280-operations.yml -f compose/verification/issue-500-tesla-fy2023.yml config --quiet
curl -fsS http://127.0.0.1:18512/health
curl -fsS http://127.0.0.1:18080/livez
curl -fsS http://127.0.0.1:18080/readyz
```

Every command exited `0`. The preflight reported all three app Compose inputs
and both runtimes ready. Its exact command was
`REQUIRE_EXACT_COMMIT=0 ACCEPTANCE_MANIFEST=docs/acceptance/issue-500-runtime.json scripts/acceptance_preflight.sh`.
It exited `0` and reported implementation commit `138605c36d8d2397f39e361018e91eb7a6d50a59`.
The manifest sets `sec_identity_required=false` because this run reads the
retained Tesla snapshot and does not resolve identity from SEC, acquire or
ingest a filing, parse a source, or qualify a new release. Readiness still
reported `identity_resolution_configured=true`.

The workspace was in Codex IAB session
`01a26e7d-8ed9-7ff1-baac-f0013a0dc1d0`, tab 3. App containers for the backend,
frontend, LLM provider, PostgreSQL, and Redis were healthy. Both Fundamental
containers were healthy. The current runtime cleanup is recorded in the
machine-readable manifest.

The Service bridge tests passed 177 tests. Core model-selection and caller
tests passed 60 tests. Ruff check and format, and the architecture guard,
passed. The final-head GitHub checks are recorded after they finish.

## Runtime cleanup

The app project shutdown used the recorded env file and ordered Compose files.
`docker compose ... down` exited `0`. The Fundamental project shutdown used its
recorded Compose files and also exited `0`. Neither command used `--volumes`.
Post-shutdown container and network queries returned no resources for either
project. `docker volume inspect` exited `0` and confirmed that all four
project-owned PostgreSQL, Redis, and Fundamental data volumes remain. The
temporary env file `/tmp/issue500-runtime-values.env` was removed, and a
follow-up filesystem check confirmed that it no longer exists. No image, build
cache, or other Compose project was removed. The issue branch and worktree stay
available for PR review.

## Delivery status

Before the final C1 cleanup, `python scripts/docker/inspect_project_mounts.py
--project value-investment-agent-denniswong-500-app` exited `0` and reported 9
containers, 2 named volumes, and no query errors. The Fundamental inventory
command with project `value-investment-agent-denniswong-500-acceptance` exited
`0` and reported 2 containers, 2 named volumes, 2 read-only bind mounts, and no
query errors. The app inventory included three restarting optional services:
`search-service`, `model-inference-fls`, and `model-inference-news`. The backend,
frontend, LLM provider, PostgreSQL, Redis, and Fundamental Service health checks
passed. The C1 workspace run completed.

The app and Fundamental `docker compose down` commands exited `0`. They removed
their containers and networks without the `--volumes` flag. Follow-up Docker
queries returned no containers or networks for either project. `docker volume
inspect` confirmed that all four app and Fundamental named volumes remain. The
project images and shared BuildKit cache remain. No other Compose project was
changed.

The env file `/tmp/issue500-runtime-values.env` had mode `0600` and SHA-256
`152ab5248ec18e263315cabcb49385ddf6ac6ac32f34def036d3d5c2065025cc` before
cleanup. The private env file and the stale temporary runtime manifest were
removed after the runtime evidence was recorded. The app, Fundamental, and test
PostgreSQL projects from the earlier attempt were also cleaned up as recorded
above. Their named volumes remain.

The issue worktree remains attached to draft PR #668 for review. Keep the PR on
`Refs #500`, leave issue #500 open, and do not claim the positive valuation or
per-share UI acceptance until the restart condition above is met.

## Provisional calculation-readiness slice — 2026-12-15

The owner decision in #500 now allows a source-complete provisional estimate
when the candidate history rule is the only remaining limitation. This slice
implements that decision at the Fundamental Service contract and application
owners.

`FundamentalCapitalBridgeEvidenceV1` now separates `calculation_readiness` from
`valuation_eligibility`. The Service marks a bridge `provisional` only when all
required and supporting roles are complete, the model assessment is an explicit
`INSUFFICIENT_QUALITY` abstention, the input remains provisional, and the only
quality limitation is `HISTORY_THRESHOLD_UNVALIDATED`. A partially unavailable
history window remains refused. The exact automatic preparation is loaded again at
calculation time and its input digest, model, policy, release, bridge evidence,
and trace are compared before provisional arithmetic is allowed. Monte Carlo
calculation uses the same exact-preparation digest check. `calculate_with_policy`
cannot use a caller override to authorize provisional arithmetic. Existing
Service-owned provisional scenario runs remain available only when their full
input exactly matches a fresh Service preparation. Their bridge stays refused
when capital evidence is incomplete, so the #500 workspace still withholds
equity, shares, and per-share output.

The uncertainty endpoint refuses provisional caller controls. Its provisional
MC, scenario, and sensitivity inputs are not promoted by caller provenance. The
supported provisional product route remains the exact Service `calculate` path
after re-preparation. Legacy bridge payloads without readiness remain refused
in both Core and the workspace, even when their old eligibility field said
`eligible`.

Core and the frontend carry the new fields. The report labels this result
`Provisional per-share estimate` and shows its limitations. It keeps equity,
diluted shares, and per-share values withheld for incomplete, conflicting,
unsupported, refused, unevaluated, or legacy artifacts whose outer quality does
not prove verified readiness. Legacy bridge payloads receive conservative
readiness defaults and are not rewritten in the persisted artifact.

The contract implementation is in
`337866d7935e1d9bf236c8cbfe765aaeda8f50b9`, the authorization hardening in
`a73ea93a1abaf5b130209c34fc15deece947a292`, and the partial-refusal
preservation fix in `d67a5630ed076fc4be633f8643cdcd6f2612bc3f`. The changed-owner
checks exited 0:

```text
uv run --frozen --project fundamental-service python -m pytest -q fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_valuation_execution.py fundamental-service/tests/test_automatic_release_model.py fundamental-service/tests/test_composite_source_preparation.py fundamental-service/tests/test_terminal_forward_review.py fundamental-service/tests/test_release_artifact_validity.py fundamental-service/tests/test_working_capital_preparation.py  # 149 passed
uv run --frozen --project finance-agent-core python -m pytest -q tests/test_fundamental_bridge_artifact_migration.py tests/agents/fundamental/test_fundamental_service_client.py tests/agents/fundamental/test_service_request_producer.py  # 66 passed
npm exec -- vitest run src/types/agents/fundamental-service-facts.test.ts src/features/workspace/outputs/fundamental-analysis/fundamental-report-model.test.ts src/features/workspace/outputs/fundamental-analysis/fundamental-analysis-output.test.tsx  # 103 passed
npm run lint && npm run typecheck
uvx --from ruff==0.14.10 ruff check fundamental-service/src/fundamental_service/application/service.py fundamental-service/src/fundamental_service/equity_bridge.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py
uvx --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/application/service.py fundamental-service/src/fundamental_service/equity_bridge.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py
python3 scripts/architecture_guard.py --exceptions-dir scripts/architecture_guard_exceptions
bash scripts/generate-contracts.sh
git diff --check
python scripts/validate_acceptance_manifest.py --path docs/acceptance/issue-500-runtime.json --expected-issue 500
```

Final-head CI run 49419955516 exposed 154 Service failures. The new readiness
validator rejected partial bridges marked `refused` because it required every
role to be complete. The change now applies the completeness requirement only
to `verified` and `provisional`; refusal retains incomplete roles and its reason.
The affected Service regression set above passes 149 tests after the fix.
Final-head CI must rerun on the updated head. The earlier formal workspace and
Tesla refusal controls were not rerun under this contract change.

This slice still has no real source-complete issuer/model workspace positive.
Tesla FY2023 remains the retained refusal control. Its explicit request first
returns `FISCAL_PERIODS_UNAVAILABLE`, and the retained preparation has ten
missing required capital roles. The CompanyFacts observations remain
candidate diagnostics, not a canonical release. MSFT #361 remains a
conditional, incomplete what-if and cannot satisfy this slice's source-complete
role requirement. Therefore PR #671 remains draft with `Refs #500`; the issue
stays open. A positive restart still requires a qualified source/capital
release, a real workspace result, and an independent Decimal bridge oracle.

## Source-owned empty-award coverage and manual-plan producer — 2026-12-15

This change closes the producer gap recorded in #674 for a narrowly reviewed
empty inventory. The Service now accepts a signed coverage statement only when
it binds the exact issuer, security, currency, inventory instant, valuation
cutoff, parser/integrity identities, every retained filing original and
amendment, and source-hashed visible disclosure passages. A named plan must
occur in its cited award-term or exhibit passage, and an issuer-wide
compensation-scope passage is required. The review identity is authenticated
through configured reviewer trust roots. Nonempty awards, unresolved terms,
convertibles and other share classes remain outside this coverage statement.

The existing manual `SourcePreparationPlanV2` runner now produces the official
`EquityDilutionEvidenceV1` bundle after it verifies that review against the
exact snapshot and fact set and replays one admitted quote. The preparation
artifact exposes the coverage, original, quote admission, quote source, terms
and dilution references for the existing signed release candidate flow. A
candidate that omits any required evidence still fails source-plan matching or
the release canary. If an admitted quote is absent, the manual plan remains
`release_required` and publishes no dilution bundle. The existing automatic
release producer uses the same owner function.

The real SEC source screen selected Bridgford Foods (`CIK 0000014177`, `BRID`)
for FY2024, accession `0001493152-25-004182`, period end **2024-11-01**, with a
historical valuation cutoff **2025-03-01T00:00:00Z**. Those identities were
frozen before examining its filing and proxy. The FY2024 10-K SHA-256 is
`50cc3fb40fabd5eb8682544bc522e4dc75feac9a58058a2dcd069e276c14fce9`; the proxy
accession `0001493152-25-008406` SHA-256 is
`c014a283802808b83dede2c326b09d72a31633efd08b8c55a6890abdac99000e`; the S-8
post-effective amendment accession `0001437749-10-000622` SHA-256 is
`31494aeb88b2f3ee8fb9279703af760c08ba601e9ac25dea03559eb08c751e11`. The
source review supports 9,076,832 common shares at 2024-11-01 and a reviewed
empty inventory for the modeled option/RSU/PSU scope at that same instant,
based on the 10-K's issuer-wide compensation disclosure, its no-new-agreements
statement, the proxy and the S-8 POS's explicit no-future-shares-reserved and
plan-termination language. It does not establish absence of convertibles,
warrants or every possible capital claim.

The historical case does not have a quote available by its 2025 cutoff. A
separate current BRID screen found FY2025 accession `0001493152-26-004079`,
accepted `2026-01-28T22:27:59Z`, but the issuer's original XSD binds
`xbrldt:hypercubeItem` without importing the XBRL Dimensions namespace. The
official offline parser therefore retains `PARSER_VALIDATION_BLOCKED`. Its
source archive SHA-256 is
`720c9548efeff8561647e26cfbc4982fdc85cd0e257e1d0decaf3f354d125572`; the exact
XSD SHA-256 is `695939fe75c8df848e5d8bde386caad481790972373f204d73bfed0d9f480c28`;
the parser report SHA-256 is
`a67d2f48e27170c5293d9482f80eb0a70fb2cbe77747b2a007b878769ef88867`. The
parser's pinned taxonomy cache contains the standard XBRL Dimensions schema;
this refusal is caused by the original filing taxonomy, not a missing local
parser resource. No local XSD patch or waiver is admitted.

The new owner tests use synthetic fixture bytes to exercise signing, manual
plan production, quote replay, release candidate canary and activation. They
prove the Service path and refusal controls; they do not count as a product
positive. Independent review instantiated the signed plan/citation contract
with the retained BRID 10-K, proxy and S-8 passages. Its scope and hashes are in
the private evidence root
`/Users/denniswong/.codex/issue-evidence/500-qualified/coverage-closure/`:
`empty-award-independent-review-final.md`,
`manual-plan-producer-independent-review.md`, and
`coverage-owner-policy-review.md`.

The project already has Core `YahooFinanceProvider` and Fundamental Service
`YahooDailyCloseProvider`. The BRID FY2024 source review found an empty modeled
award inventory. The Service's quote-free dilution path supports a
`not_applicable` quote role for a signed coverage artifact, so a new quote
vendor or API key is not required for this case.

The candidate has not run through a real BRID release and workspace
calculation. It has no official valuation result or independent Decimal
EV-to-equity-to-share/per-share oracle. PR #671 stays draft with `Refs #500`
while the signed source coverage, source-backed capital/model roles and real
workspace positive remain incomplete. After the exact coverage statement is
signed by a configured human reviewer, publish and activate the release through
the owning canary, then run the official calculation, workspace flow and
independent Decimal oracle.

## Architecture decision: quote-free reviewed empty awards

The Fundamental Service owns `EquityDilutionEvidenceV1` production and the
treasury-stock consumer. It now emits the versioned
`equity-dilution-evidence-v2` artifact only when a signed, source-bound coverage
artifact proves the exact modeled award inventory is empty and no quote applies.
The existing v1 schema, artifact role, and quote-required reader path remain
valid for retained releases. Nonempty inventories still require an eligible
quote before the calculator can produce dilution evidence. The valuation bridge
marks the quote role `not_applicable` only for the reviewed empty case and cites
the coverage artifact and its filing originals. Missing or unresolved
inventories remain partial or refused.

The dependency path is source acquisition and original validation, independent
award coverage review, the immutable dilution artifact, valuation preparation,
and the existing bridge report. Core and the frontend keep consuming the
existing official bridge roles and statuses. No new HTTP route, shared
cross-service contract, UI calculation, or financial formula was added. The
Service persists coverage and dilution artifacts through the existing release
path. Invalid scope, signature, source bytes, or nonempty awards without a quote
fail closed. Owner tests cover quote-free empty inventory, nonempty quote
refusal, release production, activation, and the `not_applicable` report row.

## Yahoo and yfinance source check for 2026-12-15

At the user's direction, the existing Core `YahooFinanceProvider` was called
once for BRID. It returned `current_price`, `shares_outstanding`, and
`market_cap` as `yfinance` `MarketDatum` values. The provider exposes floats and
sets `as_of` to request time. It does not retain the response bytes, a content
hash, or the exact measurement date for `shares_outstanding`, so these values
cannot serve as source-qualified Service bridge inputs.

Fundamental Service already has a bounded `YahooDailyCloseProvider` that
reproduces the raw chart response and binds security identity, currency,
observation date, capture time, and content hash. The frozen BRID FY2024 case
has a source-reviewed empty modeled award inventory, so the official dilution
artifact can mark its quote `not_applicable`. No Yahoo chart capture or
yfinance datum was added to the bridge artifact.

## Historical yfinance share count probe for 2026-12-16

I called the installed yfinance `0.2.58` `Ticker.get_shares_full` method for
the retained Tesla and BRID source periods. The probe received HTTP 200 from
Yahoo's `fundamentals-timeseries` endpoint. The raw response hashes, byte counts,
request ranges, and parsed result identities are in the
[yfinance share history receipt](issue-500-evidence/yfinance-share-history-probe.json).
I captured the bytes with
`uv run --project finance-agent-core python docs/acceptance/issue-500-evidence/capture_yfinance_share_history_probe.py`
(exit 0), then ran
`uv run --project finance-agent-core python docs/acceptance/issue-500-evidence/validate_yfinance_share_history_probe.py`
(exit 0). The capture script confirms that `get_shares_full` returns the same
dated values as each retained raw response.

The BRID response reports `shares_out=9,076,830` on `2024-11-01`. The retained
FY2024 10-K, accession `0001493152-25-004182`, reports `9,076,832` common shares
issued and outstanding on its consolidated balance sheet for the same instant.
The filing was available by the frozen `2025-03-01T00:00:00Z` cutoff. The two
share conflict remains unresolved. The Tesla response has ten local dates with
duplicate `shares_out` observations; on `2024-02-01` it returns both
`3,257,910,016` and `3,184,790,016`. Its `2024-03-01` point is `3,184,790,016`.

The timeseries exposes common `shares_out`, without an SEC accession, filing
context, disclosure availability time, or diluted-share meaning. The existing
Core `.info` provider still records a request-time float without retaining its
response bytes or the exact share measurement date. These observations can be
shown as candidate comparisons, but they cannot qualify the formal diluted
share denominator or replace source-bound Service evidence. The exact raw
responses and SEC filing identity are retained in the [yfinance share history
receipt](issue-500-evidence/yfinance-share-history-probe.json). Run the
[independent response verifier](issue-500-evidence/validate_yfinance_share_history_probe.py)
to check both response hashes and reproduce the dated values. The verifier
compares the BRID amounts with Decimal arithmetic, exits 0, and writes
`yfinance-share-history-verification.json`. None of these observations is in a
valuation artifact.

An independent review found that the initial receipt did not contain Tesla's
March 1 observation. I retained the raw timeseries response and added the
verifier before making that dated claim. The verifier now reproduces the value
from the retained bytes.

## Human review authority remains unavailable for 2026-12-16

The BRID FY2024 original, proxy, and S-8 POS passages were independently
reviewed and bind an empty inventory for the modeled option, RSU, and PSU scope.
The production Service producer and quote-free dilution result pass the owner
tests. The official source coverage still requires a signature by an identity
configured in `mapping_reviewers`.

The deployed issue-612 and issue-625 trust roots have no IDs in
`mapping_reviewers`. The issue-625 root used by the workspace has SHA-256
`83a2b0a69f2ebf95252d0d946073377e21a485e00e4f480f41c9a14b560068fa`. The
issue-612 root has SHA-256
`7ee25f1b8104e08b38d15309bd9d667676e1fbc58531a0dc4a29f5355117ee44`. The
available `mapping.pem` matches the automatic mapping evaluator. The operations
runbook prohibits using that machine identity to attest a human review.
`sign_empty_award_coverage` therefore refuses with
`DILUTION_COVERAGE_REVIEWER_UNTRUSTED` before signing. Development fixture keys
do not satisfy product acceptance.

This is the first unproved judgment in the positive path. No BRID coverage
artifact, release candidate, official positive calculation, workspace positive,
or real-data Decimal oracle was produced. The earlier Tesla partial/refusal and
BRID parser refusal remain unchanged. Restart after an authorized human reviewer
completes the independent source review, their public key is added to the
deployment trust root under `mapping_reviewers`, and their private key is
available outside Git. Then sign the exact source-backed BRID coverage
statement, publish and activate its release through the owning canary, run the
official calculation and workspace flow, and compare each bridge amount and
per-share result with the independent Decimal oracle.

## Retained execution successor after source-plan producer changes — 2026-12-15

Before the source-owned coverage work was replayed, the formal retained annual
mapping loader refused its installed certificate. The earlier qualification
did not include the current bytes of `contracts.py`, `preparation_runner.py`,
and `source_plan_contracts.py`. Its retained-execution test run exited 1 with
5 failed and 11 passed. That failure is preserved as the trigger for this
successor.

The source owner froze the 66-file execution closure at candidate commit
`08bf59f5603cb2a8151f8aef116b821b156dad6e`, based on `origin/main`
`baefe4c0e798f9fca654e9b1a7cf801c199550d0`. The closure digest is
`6f6572c197127fd11b4fd010119220032fc95167b7a587fb997fdf4f743a991a`. It adds
the current hashes for the three changed owner files while preserving the
earlier issue 500 qualification resource unchanged. The versioned successor
`issue500-original31b-execution-v2` has resource SHA-256
`4d315a42c1ed0918e9036ff4ef943427dcb48a4b0d9736557f471b36969944ff`.

The candidate and deployed loader each replayed the same 500 mapping decisions:
490 approved and 10 abstained. The candidate output SHA-256
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4` is
byte-identical to the deployed-loader output. The historical replay reproduced
the four Apple and Microsoft current and historical publications plus all 20
submission-header classifications. Candidate and official results matched
except for the replay identity field. These runs do not authorize a new filing,
release, or valuation.

Exact candidate and official commands, code identity, closure inputs and
outputs, original failure, and SHA-256 manifests are retained in the
[execution successor receipt](issue-500-evidence/retained-execution-v2/summary.json)
and its compressed replay evidence. The focused owner suite exited 0 with 17
passed. Ruff check and formatting, changed-file mypy, and `git diff --check`
passed. This repairs the retained-loader gap; it does not change the blocked
positive valuation finding below.

The installed-loader replay was then rerun from exact worktree HEAD
`93d95bb6c3c35812e8b8a32acd3b87e7106a90dd`. Its generated code identity binds
that revision and the unchanged 66-file execution closure. All 500 mapping
decisions passed with 490 approved and 10 abstained. The four saved Apple and
Microsoft publications and 20 filing classifications passed again. Candidate
and installed mapping outputs are byte-identical. Historical output matches
apart from the explicit candidate-versus-deployment replay mode. Both official
commands exited 0, and the retained-loader owner test exited 0 with 17 passed.
Exact-head command logs, outputs and hashes are in the same receipt. The earlier
08bf59f5 installed replay remains preserved under
`official-at-08bf59f5/`; it is not evidence for this head.

## Retained execution successor v3 after the empty-award producer change

The first `test_retained_annual_mapping.py` run at candidate revision
`eeea6496c6ff66315b588fbeb2020e5672f71b77` exited 1 with 5 failed and 12
passed. The installed v2 policy rejected the updated `preparation_runner.py`
hash. I preserved that failure and the v1 and v2 resources.

The owner froze the same 66-file execution closure. Its digest is
`7a0f2d27fb565a7f8381f284a8d99aeb78da8c12fc7c90991f5ede803dd8e294`. Only
`preparation_runner.py` changed from v2. Its prior SHA-256 was
`f098df811a849084cc3a24561ce638d21d89f801f8696e534025d9875da4e053`; its
current SHA-256 is
`4b29dfa5b27bbda5c4d382bc5c23e9d91912029bee3a2c90e117e0ed4a35c421`. The
v3 resource has SHA-256
`d47b3410219186692ea51a94a58dd6d3f3f1b42b9aff9e3e19d26269be1b3843`.

Candidate and installed-loader replays each reproduced 500 decisions, with 490
approved and 10 abstained. The output SHA-256 is
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`. Both
historical replays reproduced four saved Apple and Microsoft publications and
20 submission-header classifications. The historical output SHA-256 is
`b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`. The
candidate and deployed-loader outputs match byte for byte.

The owner test `uv run --frozen --project fundamental-service --extra dev
pytest fundamental-service/tests/test_retained_annual_mapping.py -q` now exits 0
with 17 passed. Candidate and installed replay commands also exit 0. The first
candidate harness attempt and first installed replay against the stale v2
resource name exited 1. Both failures are retained in the v3 receipt with the
corrected private harness identity. No replay grants authority to a new filing,
release, or valuation.

The exact submitted commit, deployed-loader revision, command exit codes, hashes,
and CI receipts are in the [v3 qualification receipt](issue-500-evidence/retained-execution-v3/summary.json).

## Exact-head retained refusal and workspace report for 2026-12-15

At commit `e9bfb90d7bdd92722192db0124eefd1e4abf2f82`, I rebuilt the official
Fundamental Service and app containers from this worktree. The runtime used the
retained #625 Tesla snapshot and release from its original project volumes.
The release is profile
`annual-statements:0d3630cc13f229a73eabb1fa9bedc5f8fd8e22fc1b83ad23b4f02e63d0e146a9`,
manifest `d81cbdd6e2a3f91b33bde24d6e06aee84ca2f27d36617ca50d889aeb8656d3ff`,
snapshot `snapshot-2c3526d005743b715251256f9e5b8d40`, and snapshot manifest
`6c6b2f89828727c1efb224c5243f22184ae5c067ce29014cd261c1b7095adf68`.

The workspace route was `/workspace` at 1280 by 720. I entered `TSLA`, started
the analysis, waited for all workflow branches to complete, opened Fundamental,
and inspected the cash source row. The run is `8edac045-7cc0-4327-ade0-3e2b478f1170`
in thread `thread_faf18f41-393c-4e8c-9d87-3ac1e0e66c3c`. Its official Service
preparation artifact is `56df76a8-265a-4479-90c4-07554e8b68a7` with SHA-256
`6d2e3554a81868826477e1501dd558378707b3804be1b0eede2645dbe455da12`.

The report shows `status=abstained`, `quality_status=abstain`, bridge status
`partial`, `calculation_readiness=not_evaluated`, and
`valuation_eligibility=not_evaluated`. All 18 bridge roles remain visible. Ten
required roles are missing, and seven supporting roles remain unestablished.
The report explicitly skips calculation and shows no equity value, diluted
share total, or per-share value.

The cash row is `USD 16,398,000,000`, concept
`us-gaap:CashAndCashEquivalentsAtCarryingValue`, from Tesla FY2023 accession
`0001628280-24-002390`, instant `2023-12-31`, using unit `iso4217:USD`. The
original filing content hash is
`44669c793cbd649e0f55fc3e395d5b5a2a2beaa162eb135f807470c12d86ce39`. The
parser input hash is
`7118ce954b12dd5f43597f3939f0be4500b23f37086b2bd845653d9fb308f7ed`. The
source was available at `2024-01-27T02:00:20Z`, before the valuation cutoff
`2024-03-01T00:00:00Z`. The report links the SEC original, selected mapping
decision `automatic-mapping-429f9d1c3d004ac7885bdd82db5c44b3dbeae2e349143ae498089048be0b4971`,
parser version `2.47.4`, taxonomy `us-gaap-2020-2026`, and selection reason
`latest_available_then_highest_xbrl_decimals`. It also shows that the older
`2022-12-31` cash candidate is rejected as superseded.

The independent Decimal check compared the source value with the official
artifact value: `Decimal("16398000000") == Decimal("16398000000")`. No EV to
equity or equity to per-share arithmetic ran because the required inputs are
missing. This is a real formal partial control, not a positive valuation.

The workspace artifact, exact runtime tuple, container identities, Compose
inputs, active release, user actions, provenance, and preserved failed attempts
are in the [workspace receipt](issue-500-evidence/workspace-e9bfb90d/receipt.json)
and [saved official artifact](issue-500-evidence/workspace-e9bfb90d/official-preparation-artifact.json).
The run's market/news branches completed with degraded results because the
configured LLM provider returned `502 Bad Gateway`. Fundamental preparation
and refusal remained source-bound and available.

The first workspace attempts remain preserved. An empty ticker showed a
disconnected badge and did not start. One run was refused because the test
organization was not in the Service identity-resolution allowlist. Another
used `sec-pit-v1`, while the snapshot contract requires `pit-v1`; the Service
returned `invalid_request`. I corrected the local runtime to the contract value
and limited the disposable Service identity allowlist to the exact Personal
organization ID used by the test account. The release publish and activation
allowlists stayed unchanged. No product contract or eligibility rule changed.

The existing Core yfinance provider and Service Yahoo daily-close provider were
rechecked. Core's yfinance `info` values are floating-point `MarketDatum` values
with request time, without retained response bytes or a precise shares
measurement date. They cannot replace source-qualified historical share or
capital facts. The Service Yahoo capture can retain a raw chart response and
reproduce its exact traded day, but a 2026 quote cannot satisfy the frozen
2024 valuation cutoff. The Tesla case remains a refusal without requiring any
quote; this uses the existing Yahoo integration without inventing a new data
path.

The preserved local full Service attempt on implementation
`e9bfb90d7bdd92722192db0124eefd1e4abf2f82` reported 7,336 passed, 876 skipped
and two failures in
`test_preparation_and_calculation_reuse_postgres_artifacts_after_restart_and_restore`
for `[False-True]` and `[True-True]`. Both failures came from the test fixture
routing new award-coverage artifacts through the release-evidence store. The
recovery test now routes v2 dilution, reviewed empty-award coverage and its
original to the fixture artifact store. The original full-run command output
was not retained in this worktree, so that attempt remains a documented failure
and is not counted as validation.

At exact test commit `40ea6472c809f4c44af814fbc5b1e14a376c1fbf`, the focused recovery command
`uv run --frozen --project . --extra dev pytest tests/test_preparation_runner.py::test_preparation_and_calculation_reuse_postgres_artifacts_after_restart_and_restore -q`
ran from `fundamental-service` against the task-owned PostgreSQL service on
`127.0.0.1:18992`. It passed all four parameter combinations in 93.07 seconds.
The test cleanup check found zero `issue361_recovery_*` databases and zero
`issue532_runtime_*` roles. The [recovery receipt](issue-500-evidence/recovery-route-test-40ea6472.json)
records the runtime and exit codes. The original full-suite failure remains
preserved separately from CI. At final implementation head
`0597a5c99a2471e52de2398713d98954dd56c7c1`, the complete
`fundamental-service-contract-gate` passed: 7,342 passed, 872 skipped, and six
warnings. The typed caller boundary passed 19 tests with one warning, and mypy
reported no issues in 19 changed Service source files. All 14 applicable
Monorepo Contract Gates and Engineering runbooks passed. The conditional
`fundamental-release-gate` was skipped. The [final-head CI receipt](issue-500-evidence/final-head-ci-0597a5c9.json)
records the exact runs and commands.

After the workspace control, I stopped the five #500 Compose projects and
removed their containers and networks. I preserved 11 named volumes and removed
the temporary env and overlay files. The [cleanup receipt](issue-500-evidence/compose-cleanup-40ea6472.json)
records the exact commands and remaining resource counts. The cleanup commands
did not request volume removal.

## Automatic award coverage follow-up

The current #602/#605 decision makes source-owned automatic admission the normal
path. `sec-equity-award-coverage.v3` now selects SEC award evidence from the
retained submissions index and every historical submissions shard through the
valuation cutoff. It includes all historical S-8, S-8/A, and S-8 POS filings,
the applicable DEF 14A and its later amendments, plus 10-K/A, 10-Q, and 8-K
filings from the measured share date through cutoff. Missing history indexes,
conflicting accession metadata, future evidence, and source limits refuse.
Callers cannot provide a per-company accession list for this policy.

The Fundamental Service producer creates immutable coverage only after it
matches the exact snapshot, a verified common-share instant and its annual
accession, all validated annual originals, the complete retained submissions
index, and the filings selected by the installed rule. Coverage records the
source and parser identities, accession, form, period, cutoff, capture and
availability times, exact cited passage hashes, rule ID, evaluator ID, policy
digest, modeled award classes, and plan disposition. The release canary reloads
the submission index, checks each history shard, repeats filing selection, and
replays the source rules before accepting the dilution artifact. The frontend
receives only this official Service artifact.

Nonzero or conflicting award facts, undisclosed plans, unclosed registration
plans, missing current proxies, later equity-compensation disclosures without a
supported negative disposition, and hidden award passages remain refused. The
automatic scope covers stock options, restricted stock, RSUs, and performance
stock awards. It does not admit convertibles, multi-class claims, complete
market-wide award support, or arbitrary absence from missing XBRL facts.
The evaluator also refuses a source when hidden HTML or Inline XBRL text
mentions an award class, so a hidden no-award sentence cannot establish
coverage.

The real BRID FY2024 candidate was checked against retained SEC originals.
Accession `0001493152-25-004182` (10-K; primary SHA-256
`50cc3fb40fabd5eb8682544bc522e4dc75feac9a58058a2dcd069e276c14fce9`), accession
`0001493152-25-008406` (DEF 14A; primary SHA-256
`c014a283802808b83dede2c326b09d72a31633efd08b8c55a6890abdac99000e`), and
accession `0001437749-10-000622` (S-8 POS; primary SHA-256
`31494aeb88b2f3ee8fb9279703af760c08ba601e9ac25dea03559eb08c751e11`) support
the existing narrow no-current-plan, no-new-agreement, no-option, and
terminated-plan rules. A direct source-rule replay over those originals exits
0 only because it preserves the expected classified refusal:
`DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED`. The source set does not contain one
issuer-wide statement establishing that all modeled equity award classes are
absent for all holders at the common-share date. The proxy's “no outstanding
options or stock awards” statement applies to named executive officers. The
separate no-grant and no-expense disclosures do not prove a complete current
RSU/PSA inventory. The automatic service therefore withholds the empty
inventory; it does not use the older human statement as machine approval.

Reproduce the direct source-policy check from the repository root:

```sh
PYTHONPATH=fundamental-service/src uv run --frozen --project fundamental-service python /Users/denniswong/.codex/issue-evidence/500-qualified/retained-v4/brid-auto-refusal.py
```

Exit code 0 preserved the expected refusal. The receipt is at
`/Users/denniswong/.codex/issue-evidence/500-qualified/retained-v4/brid-auto-refusal-receipt.json`
(SHA-256 `162a569a6d65fef42a312c5bf401a397e31d5cc7710e1d080258989bce0cc0fb`).
The source bytes, capture receipts, and prior human review are retained under
the private issue-evidence root.
This direct policy replay is not a formal release, calculation, or workspace
acceptance.

The first unproved judgment is a complete issuer-wide inventory for all
modeled award classes at BRID's FY2024 common-share instant. Restart this
positive attempt when a retained issuer original, available by the cutoff,
provides an unqualified current no-award statement or a complete award schedule
for every holder and modeled class, with any plan terms, amendments, and
subsequent filings captured by the automatic source selector. If the evidence
does not resolve the scope, keep the Service result partial or refused.

## Current qualification and delivery state

The #602/#605 decision makes deterministic source-owned admission the normal
path when retained evidence and reusable rules prove the required scope. The
v4 implementation does not require a configured human reviewer key for the
empty-award path. Ambiguous source scope still produces a classified refusal.

The v4 retained execution qualification is installed at
`fundamental-service/src/fundamental_service/resources/retained-annual-mapping-31b-execution-500-v4.json`,
SHA-256 `01bf078c597833c6f3cede2f372aed31b846d23aff1139cab8cb4b1095a80eb3`.
It binds 69 executing Service sources to closure digest
`2b03beeb1486b06143e08cadc8af046accc45d1bb9122940d165627b5f82dd9e` and
preserves the v3 qualification. Candidate replay produced the same 500 saved
mapping decisions as the retained qualified output, 490 approved and 10
abstained, with output SHA-256
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`.
The deployment loader replay independently passed those same 500 decisions.
Both candidate and deployment-loader historical replays passed for four saved
publications and 20 classifications; historical output SHA-256 is
`b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`. These
retained results grant no authority to new filings, statement publications,
valuation releases, or calculations.

The packaged evidence and integrity manifest are in
[retained execution v4](issue-500-evidence/retained-execution-v4/integrity-manifest.json).
The qualification builder exited 0. The official commands
`ISSUE500_QUALIFICATION_ROOT=/Users/denniswong/.codex/issue-evidence/500-qualified/retained-v4 uv run --frozen --project fundamental-service --extra dev python /Users/denniswong/.codex/issue-evidence/500-qualified/retained-v4/replay-scripts/candidate-replay.py --official`
and the equivalent `candidate-historical.py --official` command both exited 0.
They loaded the installed deployment policy; the mapping replay ended with
`PASS_SAVED_CANONICAL_500`, and historical replay ended with `PASS`.

The targeted command
`uv run --frozen --project fundamental-service --extra dev pytest fundamental-service/tests/test_retained_annual_mapping.py fundamental-service/tests/test_retained_annual_transfer.py fundamental-service/tests/test_source_acquisition.py fundamental-service/tests/test_award_proxy_history.py fundamental-service/tests/test_empty_award_coverage.py -q`
passed 174 tests. The loader-only 19-test rerun also passed. Ruff check,
format, mypy for the changed loader, and `git diff --check` passed. The previous
full-suite attempt on the pre-qualification revision remains preserved at
7,333 passed, 875 skipped, and 10 failed: nine retained mapping/transfer tests
and one API test refused the obsolete v3 execution closure. That attempt is not
relabeled as a pass.

No valuation-eligible positive has been produced. The BRID FY2024 automatic
source-policy replay retains `DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED`: the
10-K's no-agreement statement and terminated-plan evidence do not prove that
all modeled stock award classes are absent for every holder at the common-share
date. The proxy's no-award statement covers NEOs. The refusal receipt and
source-rule script are preserved in the v4 evidence package. The existing
Tesla FY2023 workspace run remains the real partial/refusal control and does
not count as a positive.

The full Fundamental Service/PostgreSQL suite after v4 installation exited 0:
7,347 passed, 876 skipped, and six warnings in 2,773.69 seconds. The command was
`FUNDAMENTAL_TEST_DATABASE_URL=postgresql://fundamental:fundamental@127.0.0.1:24991/fundamental_test uv run --frozen --project fundamental-service --extra dev pytest fundamental-service/tests -q`.
This run used the tracking-on #500 database; the tracking-off control is run
separately with both database URLs. The branch head was `11fc005a` with the
resource, loader digest, two resource-mutation controls, and acceptance-only
changes described above uncommitted. It is a frozen-source local run, not a
final-head CI receipt. Final-head CI, an independent review, and fresh workspace
verification remain required before delivery. There is no
official complete EV/equity/share/per-share artifact and no Decimal oracle
against a real complete result. PR #671 remains draft with `Refs #500`; #500
and blockers #669, #672, #673, and #674 remain open until their owning gates
and the original product acceptance pass.


## Automatic coverage review and v5 qualification, 2026-12-16

Owner fix `de7fceaee1cdd5255209e7a1b05c64ad523f4337` preserves source scope
through the automatic empty-award producer and release verifier. Independent
review reproduced hidden stylesheet text, an unrelated negative clause hiding a
positive award exception, and an absolute-cutoff filing omitted by local date
filtering. The Service now refuses unresolved stylesheet visibility, recognizes
only the supported negative clause, preserves exception conflicts and specific
refusal codes, and selects availability by SEC acceptance instant. Both v2 proxy
history and v3 complete-history acquisition retain potentially eligible shards.
Synthetic producer/verifier controls cover accepted scope and hidden/excepted,
omitted-plan, omitted-submission and changed-cutoff refusals. These controls do
not establish a product positive.

The focused source/award suite passed 192 tests before the final three verifier
controls. Those three plus the producer controls separately passed all six
cases. Service Ruff, source mypy, architecture guard and diff checks passed.
The first regression bracket remains five failures and 31 passes. The first
broader rerun retained one failure because the old test used filing date as the
availability cutoff. Its replacement asserts eligible acceptance with a later
filing date; future acceptance remains refused.

The committed v4 resource remains unchanged. New v5 resource SHA-256 is
`633db66a70484f2541cc17aa4a5b33fe86ad571738e167c36aacdf3391a287e1`;
its 69-source closure is
`f2e784cc604f7008c1833ac524401f7238049af332d7be66316e5c4a8fc41a6d`.
Candidate and installed-loader mapping replays each passed 500 exact decisions
(490 approved, 10 abstain), with identical output SHA-256
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`.
Both historical replays passed four publications and 20 classifications. Their
outputs differ only in the declared replay mode. The loader suite passed 20
tests. Initial installation omitted v5 from the qualification Literal and failed
five tests; the initial official replay refusals and corrected results remain
separate. This qualification grants no new filing or valuation authority.

Exact private replay commands use
`ISSUE500_QUALIFICATION_ROOT=/Users/denniswong/.codex/issue-evidence/500-qualified/retained-v5`
with `uv run --frozen --project fundamental-service --extra dev python` and the
retained `candidate-replay.py` or `candidate-historical.py`, with `--official` for
the installed loader. Each corrected command exited 0. The source freeze, input,
output, scripts and logs are packaged in the [v5 manifest](issue-500-evidence/retained-execution-v5/integrity-manifest.json).

The BRID 1999 S-8 was separately fetched from accession
`0000892569-99-001617`, SHA-256
`4bc7e8b38583087fc8aa2cb1f08783f5cd0fe572f747c0ec86e80d7f1e6c40ca`.
Its ten-year option term does not establish issuer-wide RSU/PSA absence. The
existing BRID refusal remains. New bounded GENC, MAYS, UG, TAYD, CVR and ULH
screens retain every scope outcome. GENC has multiple common classes; TAYD and
ULH disclose actual nonempty instruments; MAYS and UG have unresolved all-holder
scope. The first attempted CVR CIK was Bandag and was excluded before financial
adoption; corrected issuer `0000019871` comes from retained SEC ticker data.
Corrected CVR annual and proxy evidence is under independent scope review and
actual Service original validation. No screen is a canonical admission or a
valuation result. Full positive release, workspace and complete Decimal bridge
acceptance remain unexecuted. PR #671 remains draft with `Refs #500`.

## Automatic issuer-wide award rule and v6 qualification, 2026-12-16

The direct award rule admits only the exact unqualified issuer-wide Item 12
sentence in the annual original. It requires a retained current proxy, complete
filing scope through the cutoff, and no registered-plan originals, positive
award evidence, or conflicting plan disclosures. Officer and director proxy
statements corroborate the direct statement; they do not establish issuer-wide
absence. Unsupported visibility and wording remain refused. A reviewer key is
not a default prerequisite. #602/#605 automatic source admission remains the
normal path.

An independent regression first reproduced three unsafe acceptances: a current
employee equity compensation plan, a current equity compensation arrangement,
and an equity incentive plan. The Service owner now detects those plan terms in
the direct branch. The expanded owner suite passed 158 tests, including source
producer/verifier, source-plan compiler, empty inventory, and dilution controls.
Ruff, changed-source mypy, architecture guard, and diff checks passed. The
compiler uses existing TreasuryStockPolicyV1 to select v3 source acquisition
and carries it to the existing preparation plan. Configuration cannot assert
absence. Omitted configuration preserves v2 behavior and serialization.

The v6 retained execution binds 69 sources with closure digest
878c019b56f676ce27c95601fe5529efd936d9cabbfd9859269bdc1ea6110a85. The only
changed closure source is equity_coverage.py, SHA-256
5b0f79a5a02f05ee03a0a8891a1917b252d711a5a40292a5c9b604e4b08e2e1f. Resource
SHA-256 is 6655ef6dd340476e426efa124e7e87c19d097d36215ddb4efd37a519fe112a4c.
Candidate and installed-loader replays each reproduce 500 mapping decisions,
490 approved and 10 abstained, with output SHA-256
61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4. Both
historical replays reproduce four publications and 20 classifications with
output SHA-256
b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74. The
qualification covers the retained historical mapping and release execution.
It grants no authority to a new filing, coverage decision, publication, or
valuation.

The real CVR FY2025 original is accession 0000019871-26-000004, accepted
2026-03-24T19:31:53Z, original SHA-256
570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1. Its
current proxy is accession 0000019871-26-000010, accepted
2026-04-02T23:35:29Z, original SHA-256
54f05cd467a6fc3515d395e14be5512bfc56d5e6a553ac06577fbda48d4b3c18. The
source-policy probe admits the direct no-arrangements sentence for modeled
award classes. This is not a formal producer, release, preparation, calculation,
or workspace positive.

The separate CVR FY2023 10-K accession 0001193125-24-080560 remains refused by
active DQC findings. The parser gate remains in force. The supported FY2025 and
FY2024 originals contain candidate FY2023, FY2024, and FY2025 comparative
duration facts. Model selection and required source coverage must pass the
normal Service requirements. An earlier candidate screen found cash, operating
lease values, common shares, and current line of credit. The line of credit
fact is us-gaap:LinesOfCreditCurrent, while the current debt selector directly
recognizes LongTermDebtCurrent and ShortTermBorrowings. Formal source accounting
must resolve that distinction. Missing preferred, NCI, non-operating, and other
share-class evidence is not set to zero by inference.

There is still no official source-complete calculation, full Decimal EV/equity
and per-share oracle, or positive workspace waterfall. The Tesla partial and
refusal control is retained. The actual formal CVR Service source plan, required
roles, preparation result, and user workflow are the next evidence gate.
Statement completeness, comparative periods, the source-policy probe, and the
v6 qualification do not establish valuation eligibility. PR #671 remains draft
and must retain Refs #500 until every original acceptance criterion passes.

## Earlier formal award-source preparation refusal, 2026-12-16

The updated Service image was built from commit `81028d52fcec2332f6c885aa7bad17a81f8c0af3`.
The isolated Compose project
`value-investment-agent-denniswong-500-cvr-source` was healthy on service image
`sha256:ca2df1fe9ed2678276419316c01301c6b0990e93fb2a5e31d81363acdd63d8e3`.
The runtime used ports 19891 and 19892, the SEC overlays, the pinned #612
parser resources, and a worktree-only trust root with evaluator
`issue500-cvr-mapping-machine`. The evaluator key matched policy digest
`fc0e20c009cdbb6f998a80075fb22fe3801c71a693bed41f60125643b35d527a`.

The formal `issuer_preparation_runner` command used CIK `0000019871`, valuation
cutoff `2026-04-15T00:00:00Z`, model `fcff_dcf-v2`, the v3 source plan, two
verified annual originals, the machine key, actor `issue500-service-acceptance`,
organization `issue500-cvr`, and `--prepare-only`. The separate attempts
preserved exit 2 with these results:

- `machine key and executable policy must match deployment trust roots`;
- `source-plan configuration digest differs`;
- `SEC award filing metadata is incomplete or invalid`.

The trusted run passed the machine trust boundary and reused the two valid annual
originals. The source owner still refused the award follow-up selection. The
retained database audit records the failed acquisition attempts with empty source
hash lists. No snapshot, release, calculation artifact, or per-share waterfall
was published.

The source selector regression filters filings before the annual period before
validating primary-document metadata. The initial CVR run still returned the
metadata refusal. The later source-owner regression passed, and the subsequent
formal source plan moved past this refusal before reaching the market-source
block recorded below. The FY2023 original's active DQC refusal remains preserved
and no DQC rule was disabled. There is no formal CVR EV-to-equity calculation,
Decimal bridge oracle, positive workspace result, or merge authorization. PR
#671 remains draft with Refs #500.

## Canonical retained-execution qualification and source refusal, 2026-12-16

The branch now includes current `origin/main` commit
`31ea98590c0b4675e60f1499bc30a51491ec2ebd` through merge commit
`6ff47a5a34ee1c614bd0cc724b677d988df1b62e`. The merge only changed documentation
and policy guidance. The retained execution closure has 69 sources and digest
`e039d5a85acc46783ef17111007d68fe1a51a2a3854a0e74ecc2d0279bbf6ebf`. Only
`equity_coverage.py` and `source_acquisition.py` differ from the committed v6
predecessor.

The earlier v7/v8 qualification attempts remain preserved but are not used by
the loader. V7 named modified worktree v6 bytes as its predecessor. The committed
v6 resource is SHA-256
`6655ef6dd340476e426efa124e7e87c19d097d36215ddb4efd37a519fe112a4c`, while the
modified worktree file used for v7 was
`c75c07253142089dd4bf8f4c04fba72eb5a689a7c77a2f61e37e8161914802e0`. V8's own
manifest verifies, but its v7 predecessor carries that incorrect root. I built
v9 directly from the committed v6 bytes and retained the two rejected attempt
identities in the lineage review.

The v9 candidate and installed-loader replays each reproduced 500 saved mapping
decisions, 490 approved and 10 abstained. Candidate and installed-loader
historical replays reproduced four saved publications and 20 classifications.
The mapping output SHA-256 is
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`.

The exact replay commands all exited 0:

```sh
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v9" uv run --python 3.12 --frozen --project fundamental-service python docs/acceptance/issue-500-evidence/retained-execution-v9/tools/replay-scripts/candidate-replay.py
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v9" uv run --python 3.12 --frozen --project fundamental-service python docs/acceptance/issue-500-evidence/retained-execution-v9/tools/replay-scripts/candidate-historical.py
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v9" uv run --python 3.12 --frozen --project fundamental-service python docs/acceptance/issue-500-evidence/retained-execution-v9/tools/replay-scripts/candidate-replay.py --official
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v9" uv run --python 3.12 --frozen --project fundamental-service python docs/acceptance/issue-500-evidence/retained-execution-v9/tools/replay-scripts/candidate-historical.py --official
cd fundamental-service && uv run --python 3.12 --frozen --project . pytest -q tests/test_retained_annual_mapping.py
cd fundamental-service && uv run --python 3.12 --frozen --project . pytest -q tests/test_source_acquisition.py -k award_followup_selection
```

The owner tests passed 21 tests and 1 selected test. The second run reported 96
deselected. V9 resource SHA-256 is
`81f6616d9678837052d60d608f32634bcb4955723c4567516f8a80dd3f33054e`. The
[lineage review](issue-500-evidence/retained-execution-v9/qualification-lineage-review.json)
and [integrity manifest](issue-500-evidence/retained-execution-v9/integrity-manifest.json)
bind the predecessor, closure, commands, outputs, and replay tools. This retained
history replay grants no authority to a new filing, award coverage, release, or
valuation.

### The named CVR source plan still has no eligible market-policy capture

The formal issuer-preparation run used CIK `0000019871`, security `CVR`,
`fcff_dcf-v2`, and cutoff `2026-04-15T00:00:00Z`. Its compiled source plan had no
plan issues. The formal run returned `status=blocked`,
`current_source_issue_codes=["SOURCE_UNAVAILABLE"]`, and no preparation, release,
snapshot, calculation artifact, or per-share result. The runner process exited
0 because the Service returned a classified blocked outcome.

The current-source attempt is
`current-source-preparation-attempt:dc7eb9a5973059d190c018ca9e9d55c2cff5dc95b813de5197813c029a2fe612`.
The acquisition artifact is
`source-preparation-acquisitions:15d1963dacc864faca801c9d58b5d6ab1a67a1a49ed8b4af84f08bb31b15acc3:ee7d8992b6f05754df4e37b53edf1f44c6ee521fad45614c9f78be5c4d5358ef`.
Damodaran country ERP, industry capital, and terms captures returned
`SOURCE_UNAVAILABLE` with null `available_at` and no content hash. BEA GDP,
Treasury yields, and their terms were captured after the frozen cutoff and
correctly returned `SOURCE_NOT_AVAILABLE_AT_VALUATION`.

I repeated the three official `pages.stern.nyu.edu` endpoint checks with
`curl --connect-timeout 5 --max-time 10`; each timed out during TLS with exit 28.
`www.stern.nyu.edu` returned 301 to the same unavailable
`people.stern.nyu.edu` host. `www.damodaran.com` returned 302 to a malformed
legacy `people.stern.nyu.edu` path. Neither route supplied workbook bytes. The
[availability receipt](issue-500-evidence/retained-execution-v9/market-source-availability.json)
and [formal Service refusal](issue-500-evidence/retained-execution-v9/market-source-formal-service-refusal.json)
preserve the URLs, profiles, identities, statuses, hashes, runtime, and
availability results.

Yahoo's existing Service adapter supports a latest-session daily close for
share-price and treasury-stock dilution roles. It cannot supply country ERP or
industry-capital evidence. The run did not substitute Yahoo values into those
roles or add a second calculator. The CompanyFacts, parser, and statement
completeness candidates remain unadmitted unless their owning release path
qualifies them. Tesla FY2023's active parser refusal remains in the record.

The first unproved judgment is whether this named issuer and model have a
complete, valuation-eligible source set after market-policy inputs are admitted.
The current run stops earlier at market acquisition, so it has not judged CVR's
full capital bridge or per-share readiness. Restart after the formal Service can
retain the required source bytes and terms with publication and availability no
later than a prospectively frozen valuation cutoff. Then rerun source planning,
qualification and release; inspect the official capital/share evidence; and
complete the workspace result plus an independent Decimal bridge oracle. If the
first eligible issuer is not CVR, freeze that issuer, model, period, cutoff, and
expected roles before calculation. Keep long-tail #499 awards, convertibles, and
multiple share classes outside the minimum slice unless the selected issuer
requires them.

PR #671 remains draft with `Refs #500`; issue #500 remains open. The earlier
partial/refusal workspace result remains evidence for its recorded head. There is
still no source-complete positive, complete EV/equity/share/per-share oracle,
positive workspace result, independent review of this continuation, or
final-head CI for this continuation. Do not merge or close #500 on retained
replay success or a classified refusal.

## V10 retained replay and market-source refusal, 2026-12-17

V10 repairs the replay contract and requalifies the deployment-owned annual
mapping loader from the canonical v9 resource. The original v10 source freeze
uses candidate commit `e6fa46816ac924a2dc1276eb3c7da81b7e7589fe` and main base
`31ea98590c0b4675e60f1499bc30a51491ec2ebd`. Its execution source map contains
69 files with closure digest
`e039d5a85acc46783ef17111007d68fe1a51a2a3854a0e74ecc2d0279bbf6ebf`, unchanged
from the v9 predecessor resource SHA-256
`81f6616d9678837052d60d608f32634bcb4955723c4567516f8a80dd3f33054e`.

The source map excludes `retained_annual_mapping.py` by design. The owner loader
checks the v10 qualification resource SHA-256
`5abca02b40217addf99397b56517b887fa9e4da052f85b27733f8591d35c47d5`, preserves
the canonical v9 predecessor, and returns a policy bound to all 69 source
hashes. `finish()` rechecks the complete source map. The package image identity
must bind both the loader and resource bytes. The new qualification authorizes
only reproduction of the prior retained annual evidence. It grants no new
filing, mapping, publication, release, or valuation authority.

Portable replay input checks now bind 27 external files and 78 retained content
objects totalling 438,214,264 bytes. They validate fixture report, record map,
release-manifest table, all 20 mapping batches, all four operator inputs, and
each read content object before the replay starts. The private locator is outside
Git and its SHA-256 is recorded in the command receipts. Earlier replay failures
remain in [the v10 failure receipts](issue-500-evidence/retained-execution-v10/replay-tool-failures.json).

The candidate replay reproduced 500 mapping decisions, 490 approved and 10
abstained. Its mapping output SHA-256 is
`61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`. The
candidate historical replay reproduced four saved publications and 20 source
classifications. Each saved result, release envelope, and classification matched
the retained predecessor. The official deployment loader repeated both runs.
The official mapping result is byte-identical to the candidate. The historical
outputs match apart from their explicit identity field
`candidate_execution_source_snapshot` versus `deployment_loader`. All four
commands exited 0; stdout hashes, sizes, and exact scripts are in
`issue-500-evidence/retained-execution-v10/replay-command-receipts.json`.
The deployment-loader reruns use repository commit
`0c39b64fb0964ee1075a3aa8b15ce1d96b828813`; the verifier binds that source
identity, the `retained_annual_mapping.py` hash, and all five executing module
hashes separately from the 69-file historical execution qualification.

The verifier binds the retained formal Service probe to CIK `0000019871`,
security `CVR`, model `fcff_dcf-v2`, valuation timestamp
`2026-12-16T13:02:47Z`, source-plan digest
`15d1963dacc864faca801c9d58b5d6ab1a67a1a49ed8b4af84f08bb31b15acc3`, and the
corresponding source-acquisition artifact. The outcome remains `blocked` with
`SOURCE_UNAVAILABLE`. The three Damodaran ERP, industry-capital, and terms
captures have no availability timestamp or content hash. BEA, Treasury, and
terms evidence captured after the cutoff remain refused as
`SOURCE_NOT_AVAILABLE_AT_VALUATION`. This probe is not the separately screened
historical CVR candidate at `2026-04-15T00:00:00Z`.

The [source and bridge policy assessment](issue-500-evidence/retained-execution-v10/source-policy-assessment.md)
records the SEC CompanyFacts, XBRL calculation, original Tesla lease, Damodaran,
IAS 33, Arelle, and yfinance findings. It adopts source-occurrence identity,
accession and cutoff binding, overlap evidence, and model-consistent lease
treatment. It rejects statement completeness, calculation consistency, Yahoo
equity prices, and EPS weighted-average shares as substitutes for valuation
eligibility or source-backed role admission.

## Current product gate

V10 completed the retained execution qualification and reproduced the prior
mapping and publication evidence. It did not produce a positive EV-to-equity
calculation. The provisional readiness contract now permits calculation only
when the model's candidate three-of-five history rule passes and every other
required source, capital, and share gate is complete. Such a result stays
provisional; it does not change verified model eligibility or claim calibration.

The v16 formal Service attempt used CIK `0000019871`, security `CVR`,
`fcff_dcf-v2`, valuation timestamp `2026-12-16T17:37:00Z`, and the installed
Service image `sha256:c5169adec88987d55a44744013bfaab55c728413ccd26ec8602448d1e1300a4c`.
It exited 0 with `status=blocked` and
`source_plan_issue_codes=["ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING",
"REQUEST_DEADLINE_EXCEEDED"]`. Original validation timed out for both FY2025
accession `0000019871-26-000004` and FY2024 accession
`0000950170-25-046656`. Neither produced a validated original identity. The
reason for the separate `ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING` issue remains
unproved. The attempt did not reach market-source acquisition, release,
calculation, or workspace publication. It requested two originals, below the
three-of-five history rule.
The complete command, source plan, image and container identity, output hashes,
and validation diagnostics are in
[`source-reprobe-v10.json`](issue-500-evidence/retained-execution-v10/runtime/source-reprobe-v10.json).

Keep the v16 original-validation timeout separate from the v12 market-source
refusal at `2026-12-16T13:02:47Z`. V12 reached market acquisition and returned
`SOURCE_UNAVAILABLE` for Damodaran country ERP, industry capital, and terms.
BEA, Treasury, and terms evidence captured after that cutoff was correctly
refused as `SOURCE_NOT_AVAILABLE_AT_VALUATION`. The existing Yahoo Finance
adapter supports the roles declared by its profile, including its supported
latest-session close. A Yahoo quote cannot fill ERP or industry-capital roles.
The [source-policy assessment](issue-500-evidence/retained-execution-v10/source-policy-assessment.md)
records the external evidence and these limits.

The earlier actual Tesla workspace report remains a partial/refusal control for
its recorded commit: ten required capital roles were missing, calculation was
skipped, and no complete waterfall or per-share value appeared. The v16 probe
created no report to inspect, so it does not replace or relabel that workspace
run. No source-complete official artifact contains EV, equity, diluted shares,
or per-share totals for an independent Decimal bridge oracle. The v13/v14
runner setup errors and v15 wrong-year DQC profile remain preserved as failed
attempts, not product outcomes.

The first unproved judgment in the latest installed-Service path is whether the
selected originals can be validated and bound to source identities within the
supported execution budget. After that, the named consumer still needs a
complete source set at the frozen cutoff, including the minimum candidate
history, capital coverage, and market inputs. Restart with a frozen issuer,
security, model, period, cutoff, and at least three eligible annual originals;
complete source acquisition and release through the official Service; then
inspect a new workspace artifact and compare every bridge total and per-share
value with an independent Decimal oracle. Keep the #499 slice to only the
capital roles that issuer and model require.

PR #671 remains draft with `Refs #500`; issue #500 and blockers #673/#674 remain
open. The real positive, workspace waterfall, and independent Decimal oracle
remain unproved. The current verifier review is recorded below, and final-head
CI is pending. Do not merge or close #500 on retained replay success or a
classified refusal.

### Verifier review and source identity control

Independent Codex CLI review of commit
`c196511a48e56f29a63780cac1f8aeb4ab629a4e` found that the v10 verifier checked
the runtime receipt's outer commit but did not bind the nested probe
`source_revision` or the runner command's `--source-revision`. The finding,
review identity, and remediation are retained in
[`source-revision-binding-c196511a.md`](issue-500-evidence/retained-execution-v10/reviews/source-revision-binding-c196511a.md).

The first fix in commit `174ebfcf` parsed the runner argv and bound its
identity-bearing options, nested source revision, and request fields to the
recorded commit and frozen CVR request. A second independent review found that
the module invocation shape and equals-form duplicate option were still
bypassable. The verifier now requires the exact Docker exec and Python module
prefix, parses the full allowed option set, and rejects missing, duplicate,
abbreviated, equals-form, and unknown options. Both review rounds and the
remediation are recorded in
[`source-revision-binding-c196511a.md`](issue-500-evidence/retained-execution-v10/reviews/source-revision-binding-c196511a.md).

The negative-control tool copies the bundle, applies each attack, rebuilds the
integrity manifest, and confirms that all three cases fail with their expected
verifier codes. The normal v10 verifier passes with 74 files, 500 mapping
decisions, 490 approved, ten abstained, four publications, and 20
classifications. The harness requires the clean bundle to pass first. A
nonexistent locator exits at the baseline check without reporting controls as
passed. A rollback probe restored the prior token-search implementation in a
disposable bundle, rebuilt its manifest, and confirmed that the module
invocation control fails against that regression. Exact reviewer output,
negative controls, rollback result, and failure behavior are retained in
[`source-revision-binding-c196511a.md`](issue-500-evidence/retained-execution-v10/reviews/source-revision-binding-c196511a.md).
The independent final review of commit `a7a7f742` found no defects in the
source-revision verifier or the three negative controls.

The focused owner command
`uv run --frozen --project fundamental-service python -m pytest -q fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_valuation_execution.py fundamental-service/tests/test_automatic_release_model.py fundamental-service/tests/test_composite_source_preparation.py fundamental-service/tests/test_terminal_forward_review.py fundamental-service/tests/test_release_artifact_validity.py fundamental-service/tests/test_working_capital_preparation.py`
passed 152 tests. Ruff lint, format, `git diff --check`, and commit hooks also
passed. Final-head CI must rerun after this verifier correction; the prior
`c196511a` final-head run is retained as the preceding result, not attributed to
the corrected head.

## V17/V18 formal source re-probe, 2026-12-17

V17 was an invalid-input control, not a source result: its cutoff
`2026-12-17T01:00:00Z` was later than the runner's allowed valuation time. The
runner exited 2 with `ANNUAL_VALUATION_TIME_INVALID`; stdout was empty. Its
original command, stderr and hashes remain in
[`v18-source-diagnostics`](issue-500-evidence/v18-source-diagnostics/).

V18 then used CIK `0000019871`, security `CVR`, `fcff_dcf-v2`, three required
annual originals, cutoff `2026-12-17T00:54:00Z`, and the configured
`sec-efm-us-dqc-v31.0.3` profile. The source-plan configuration digest was
`277f7def767133c3da19820163bed3e90e356694b183355990b562728a36d401`; declared
Service source revision was `0c39b64fb0964ee1075a3aa8b15ce1d96b828813`. The
formal `issuer_preparation_runner` exited 0 and returned `status=blocked`.
FY2025 accession `0000019871-26-000004` (period end 2025-12-31, 722 facts) and
FY2024 accession `0000950170-25-046656` (2024-12-31, 664 facts) validated.
FY2023 accession `0001193125-24-080560` (2023-12-31) produced no identity and
was blocked by the official parser profile.

The parser rejection artifact is
`sec-ingestion-rejection-000119312524080560-86e8f913b3aca9eb344e62bca59bf03564f6b07913a62d7336e9e073a01222c2`.
It contains 48 findings, including 18 blocking findings under DQC v31.0.3:
`DQC.US.0043.7488` (5), `DQC.US.0057.9728` (1),
`DQC.US.0067.7644` (4), `DQC.US.0109.9566` (5), and
`DQC.US.0121.9581` (3). The finding applicability dates were active at filing
date 2024-03-28. The normalized and archive parser inputs agree on 479 facts;
the artifact binds the raw response, SEC XBRL archive, matched filing member,
normalized bytes, taxonomy and parser input hashes. Full identities and hashes
are in [the official Service artifact diagnostics](issue-500-evidence/v18-source-diagnostics/artifact-diagnostics-v18.json).

The preparation artifact preserves the two validated years and the blocked
FY2023 validation. The source-plan compiler wrote an `original-source-plan`
artifact with `plan=null`. It reports `ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING` and
`PARSER_VALIDATION_BLOCKED`. The run stopped before role preparation, source-
owned award coverage evaluation, market acquisition, release, calculation, or
workspace. These parser findings do not establish missing capital roles or a
capital-coverage refusal. In particular, this run did not test whether the CVR
no-equity-arrangements disclosure passes the automatic #674 producer and
verifier. It also did not test the #673 provisional-calculation route.

I read annual discovery, preparation, source plan, all three validation
artifacts, and the bound SEC rejection through authenticated Service artifact
GETs. All 14 GETs returned HTTP 200. Each content body matched its metadata
hash. The reader also verifies every preparation-to-source, validation-to-
rejection, and source-plan-to-preparation reference against dependency hashes.
The reproducible GET summarizer and its
hash-checked receipt are retained in
[`v18-source-diagnostics`](issue-500-evidence/v18-source-diagnostics/README.md).

I then replayed the accession-matched SEC XBRL archive in the same Service
image, with the issuer schema/linkbases and the exact pinned parser profile.
The direct report's normalized and archive fact semantic digests exactly match
the official Service digests (`e92694f1...cc88`), and its 48 findings / 18 blocking findings match the
official code counts: 5 cash-flow calculation-weight findings, 1 restricted-
cash balance-tag finding, 4 mixed ASC 605/606 customer-advance findings, 5
customer-concentration dimension findings, and 3 lease transition-tag
findings. This establishes reproducibility of the source facts and classified
DQC findings under the pinned parser profile. The independently computed full
parser replay digest does not match either Service parser-action digest; the
report and limitation are retained in
[`parser-report-replay-v18.json`](issue-500-evidence/v18-source-diagnostics/parser-report-replay-v18.json)
and [`parser-report-replay-v18-run.json`](issue-500-evidence/v18-source-diagnostics/parser-report-replay-v18-run.json).
No full parser-action replay identity is claimed.

The first unproved judgment remains whether the chosen issuer/model/cutoff has a
supported three-original set that can pass current source validation. Two years
validated, and the FY2023 original is refused under the official active DQC
profile. Those filing-level DQC findings are not capital-role evidence and do
not establish missing capital. No rule was waived and no source policy was
changed. Restart after the source or validation owner supports this set without
waiving applicable rules, or a different issuer/model has a source-backed
eligible set already within the declared policy. Resume the named source plan,
let the automatic coverage owner decide whether its bounded evidence is
sufficient, then require the official release/calculation, real workspace
display, and complete independent Decimal bridge oracle. Keep Yahoo quotes
restricted to their declared quote/share roles; do not treat them as ERP,
industry capital, or source eligibility. The #499 full inventory and
unsupported awards/convertibles remain outside the minimal consumer slice.

The v18 runtime used the existing isolated project
`value-investment-agent-denniswong-500-v10-fundamental`, Service port 18782,
PostgreSQL port 18783, image `sha256:c5169adec88987d55a44744013bfaab55c728413ccd26ec8602448d1e1300a4c`,
and authenticated `/readyz` HTTP 200. Compose was validated with the same
ordered files and private environment file used by the run. Cleanup for this
continuation is recorded separately in
[`runtime-v18.json`](issue-500-evidence/v18-source-diagnostics/runtime-v18.json).

The initial v18 cleanup query used the wrong Compose project name. On
2026-12-17, direct Docker label inspection found the live project
`value-investment-agent-denniswong-500-v10-fundamental` with two healthy
containers. The earlier empty query used the mismatched project name and did
not prove that these containers had stopped. I validated the exact six-file
configuration, ran `docker compose ... down` for the labeled project, and
queried that project again. Both Compose commands exited 0. The post-cleanup
queries found no containers or networks. Direct volume inspection found all
three project volumes still present. The exact commands, file hashes, container
IDs, and corrected project name are in
[`runtime-cleanup-v19.json`](issue-500-evidence/v18-source-diagnostics/runtime-cleanup-v19.json).

PR #671 remains draft / `Refs #500`. #500, #669, #673 and #674 remain open.
There is still no valuation-eligible official positive, workspace waterfall,
or complete Decimal oracle. This continuation does not meet the merge or issue-
closure gate.

## Provisional-history boundary and v19 candidate screen, 2026-12-17

The current #500 decision allows a source-complete provisional estimate only
when `HISTORY_THRESHOLD_UNVALIDATED` is the remaining limitation. The Service
previously also allowed `HISTORY_WINDOW_PARTIALLY_UNAVAILABLE`. I added a
regression at `test_partially_unavailable_history_cannot_use_the_provisional_bridge_path`
and ran it before the owner fix. It failed because the bridge reported
`calculation_readiness=provisional`. The fix narrows the allowlist in
`equity_bridge.py` to `HISTORY_THRESHOLD_UNVALIDATED`. The Service calculation
gate now refuses the partial-window control. The #500 history-window partial
remains refused; this does not promote `valuation_eligibility` or change the
null supported history threshold. The red control, green owner suite, exact
commands, and lint or format results are recorded in
[`v19-service-readiness.json`](issue-500-evidence/v19-service-readiness.json).

The SEC candidate screen fixed an original-selection cutoff of
`2026-12-17T05:57:14Z` and ran three explicit full-text queries over filing
dates from 2023-01-01 through 2026-12-16. SEC full-text search is date-bounded,
so the query cannot enforce that exact intraday cutoff. The runner uses
accepted timestamps to select the GENC originals by the frozen cutoff. Search
hits remain candidate discovery only. One query first returned HTTP 500, then
returned HTTP 200 on replay. Both outcomes are retained. The
reproducible runner, raw query responses, SHA-256 manifest, GENC original
filings, and scope decision are in
[`v19-candidate-screen`](issue-500-evidence/v19-candidate-screen/README.md).
All three SEC search requests returned HTTP 200. The exact unqualified
"does not have any equity compensation plans or arrangements" query returned
four filings, all CVR. CVR remains the leading disclosure candidate, but its
latest three annuals still require FY2023 accession `0001193125-24-080560`,
which v18 shows the official active DQC profile blocks.

GENC matched the weaker "no equity compensation plans or arrangements" query.
Its 2026 10-K accession `0001193125-26-495977` limits that statement to plans
previously approved by security holders. The original also reports both Common
Stock and Class B Common Stock. These facts do not establish issuer-wide award
absence or pass the frozen single-security screen. GENC has not run through the
formal parser, release, capital bridge, or workspace.

The first unproved positive-path judgment remains source validation for a
supported latest-original set. The #674 v3 source-plan route is present, but
v18 stopped before its award-coverage evaluator. No SEC search hit or statement
profile has been treated as source-owned absence. Restart when the source and
validation owner accepts the latest required originals under the active DQC
profile, or when another frozen issuer has a passing latest set and
source-backed roles under the current model. Then rerun the formal source plan,
release, provisional calculation, real workspace report, and independent
Decimal bridge oracle. Keep PR #671 draft with `Refs #500` until those product
criteria pass.

## V20 WHLT candidate screen, 2026-12-17

I checked Chase Packaging Corp. (CIK `0001025771`, ticker candidate `WHLT`)
because its 10-K appeared in the SEC phrase query "no equity compensation
plans." I froze `fcff_dcf-v2`, cutoff `2026-12-17T08:22:00Z`, and the latest
three expected periods before retrieving the annual originals. The compressed
SEC search/submissions responses, three original filings, extracted text,
source/storage hashes, and candidate freeze are in
[`v20-candidate-screen`](issue-500-evidence/v20-candidate-screen/README.md).
Every original was accepted before the cutoff, but the candidate does not fit
the FCFF positive scope.

The latest annual original says the company liquidated its former packaging
operations in 1997, reports no operations or revenue, and seeks an acquisition.
It therefore cannot supply a supported operating FCFF case. Its equity-plan
statement excludes only plans approved by stockholders. The same FY2025 filing
reports 6,909,000 warrants at year end with scheduled expiration in March 2026.
That year-end disclosure does not establish their exact status at the
December 2026 valuation cutoff. I rejected WHLT before parser validation,
canonical admission, source-owned coverage, market preparation, release,
calculation, or workspace acceptance. No current warrant balance or empty
award inventory was inferred.

WHLT supplies no alternate positive. CVR FY2023 original validation under the
active DQC v31.0.3 profile remains the first unresolved positive-path
judgment. Keep #500 open until that source path or another frozen operating
issuer/model passes the official Service and workspace gates plus the
real-artifact Decimal oracle.

## V19 implementation verification and current blockers

The v19 owner change is commit `63bdb172445d98ee41c0efd73c66700f04e6bb6c`.
Its final-head Monorepo Contract Gates run
[49997937199](https://github.com/sosodennis/value-investment-agent/actions/runs/49997937199)
and Engineering runbooks
[49997937218](https://github.com/sosodennis/value-investment-agent/actions/runs/49997937218)
completed successfully at that exact SHA. The Monorepo run passed all 14
applicable checks. `fundamental-service-contract-gate` passed 7,395 tests with
872 skips and six warnings. Its typed caller boundary passed 19 tests with one
warning. Ruff, changed-file formatting, and mypy over 21 Service source files
passed. The independent `fundamental-service-release-gate` passed. The separate
conditional `fundamental-release-gate` was skipped.

Local verification passed 154 tests across the eight affected Service owner
modules. The new public `calculate_valuation` regression confirms that a
partial-history input raises `PROVISIONAL_CALCULATION_NOT_PREPARED` before the
calculator executes. Ruff, format, mypy on three changed Python files, the
architecture guard, all applicable pre-commit hooks, evidence JSON and
SHA-256 checks, and `git diff --check` passed. The independent final diff
review found no blocking issues. Comment review found no deletions or
`MUST KILL` findings.

The source-positive gate remains open. The latest CVR three-filing set includes
FY2023 accession `0001193125-24-080560`, refused by the active DQC profile.
GENC did not pass the bounded source screen. Its no-plans sentence is limited
to plans approved by security holders, and it has Common Stock and Class B
Common Stock. Neither candidate has produced a formal positive release,
calculation, or workspace result. No Decimal oracle has been run against a
real source-complete Service artifact.

Issue #676 records a separate test-cost follow-up. Issue #677 records a future
Service/Core/UI readiness-owner alignment investigation. Neither issue changes
this acceptance decision or substitutes for the missing positive. PR #671
remains draft with `Refs #500`, and no merge is requested. Commit `91bd598e`
passed all applicable checks at its final head. The V20 acceptance record below
is a newer documentation commit and requires another final-head CI run.

## V20 WHLT candidate screen, 2026-12-17

I checked Chase Packaging Corp. (CIK `0001025771`, ticker candidate `WHLT`)
because its 10-K appeared in the fixed SEC phrase search for "no equity
compensation plans." The candidate was frozen with `fcff_dcf-v2`, cutoff
`2026-12-17T08:22:00Z`, and the latest three periods before I retrieved the
annual originals. The capture script, SEC response, submissions, original
filings, extracted text, and raw/stored hashes are in
[`v20-candidate-screen`](issue-500-evidence/v20-candidate-screen/README.md).

The latest annual original changes the candidate assessment. Chase Packaging
liquidated its former packaging operations in 1997, reports no operations or
revenue, and seeks an acquisition. That is outside the frozen FCFF DCF issuer
case. The reported equity-plan statement says only that no plans were approved
by stockholders. Its FY2025 original reports 6,909,000 warrants at
December 31, 2025, scheduled to expire in March 2026. That original does not
establish their status at the December 2026 cutoff. I rejected WHLT before
parser validation, canonical admission, source-owned coverage, market
preparation, release, calculation, or workspace acceptance.

This screen therefore supplies no alternate positive. The first unresolved
CVR path remains FY2023 original validation under the active DQC v31.0.3
profile. Do not infer a current warrant balance, or an empty award inventory,
from the WHLT filing. Resume after the validation owner supports the latest
required CVR originals without waiving DQC, or freeze another operating
issuer/model whose latest originals, source-owned capital roles, and
valuation-date share scope pass the existing criteria.

## V21 bounded discovery and PRSI formal source refusal, 2026-12-17

I ran a fixed eight-query SEC discovery round for `fcff_dcf-v2` and retained all
responses, request URLs, result counts, and compressed and raw SHA-256 values
in [`v21-candidate-screen`](issue-500-evidence/v21-candidate-screen/README.md).
All eight requests returned HTTP 200. Four responses contain only the first
100 matches. The round is candidate discovery, not a market-wide screen.
EACO FY2026 accession `0001104659-26-129592` was rejected for this single-
common-security case because its original reports convertible preferred stock
and 40,000 potential common shares.

I froze PRSI, CIK `0000079661`, `Common Stock`, `fcff_dcf-v2`, and cutoff
`2026-12-17T00:00:00Z`. The retained original is FY2026 accession
`0001493152-26-044485`, SHA-256
`1920578f00f04feb576c7428c8ca76b768068efdb0248144bf5488aec462a403`. It is an
operating hotel company. Item 11, Item 12, and Note 1 report dated
company-wide equity-award, plan, and potentially-dilutive-security status.
The annual contains Part III and the submissions history contains current
proxy accession `0001493152-26-015685`. These findings make PRSI a credible
candidate for the existing source-owned coverage rule; they do not establish
admission. Its OTC Pink market status also requires the existing model and
source-use policy to decide eligibility.

Before changing any owner, I retained the five latest annual originals and the
cutoff-relevant latest proxy, one 10-Q, and four 8-K originals. All 11 source
requests returned HTTP 200. The source manifest records period, accession,
accepted time, source URI, response hash, stored hash, and extracted-text hash.
The direct SEC submission record identifies FY2023 accession
`0001493152-23-037255` as `is_xbrl=false`. I then fetched the official archive
index and filing ZIP, each with HTTP 200. The nine ZIP members are the index,
submission text, primary 10-K HTML, and four exhibits. None is an XBRL instance,
schema, or linkbase. The index, ZIP, and source bytes are retained and
hash-checked by `verify-evidence.py`.

The actual isolated Fundamental Service run used project
`value-investment-agent-issue500-v21-prsi`, Service port `19901`, PostgreSQL
port `19902`, and source revision `456c34422d7d428be668fb202b39525b0ab7377e`.
The isolated env file stayed private; its recorded SHA-256 is
`7c28a230b0db5a7243875635d5c6475db2cd10d510e97e7230f59b02f568913c`. Compose
configuration validation and startup both exited 0. Both containers were
healthy. `/readyz` returned HTTP 200 and reported identity resolution as
configured. The exact Compose files, file hashes, image and container IDs,
ports, Service command, and artifact identities are in `runtime-prsi.json` and
`service-issuer-preparation-command.json`.

The official preparation requested five annual originals and exited 0 with a
classified blocked result. The annual selector returned
`ANNUAL_XBRL_UNAVAILABLE`. The source-plan compiler returned
`ANNUAL_XBRL_UNAVAILABLE` and `ORIGINAL_SOURCE_PLAN_FILINGS_MISSING`, with no
plan. The result is bound to the retained annual-discovery, original-
preparation, and original-source-plan artifacts in
`service-source-artifacts.json`. The flow stopped before original validation,
role preparation, award coverage, market acquisition, release, calculation,
workspace, and Decimal comparison. It proves this source refusal only. It does
not establish that PRSI lacks any capital role, and no missing value was
treated as zero.

Independent read-only review of the staged V21 evidence caught a false
failed-attempt byte receipt: an exit-2 harness error had been paired with the
exit-0 Service output. I removed the mismatched stdout, stderr, and exit files.
The receipt now says those first-attempt bytes are unavailable, and the
evidence verifier rejects those misleading sibling files. The reviewer then
checked the corrected receipt, all 68 retained file-manifest entries, and the
V21 acceptance diff and found no remaining concrete findings. The review record
is `independent-review.json`.

The first harness attempt supplied the raw source-plan file SHA-256 instead of
the typed configuration digest. It exited 2 with
`source-plan configuration digest differs` before preparation. Its temporary
stdout, stderr, and exit files were overwritten by the corrected attempt before
retention. `failed-attempt-config-digest.json` preserves the observed command,
exit, and error text, but marks the original output bytes unavailable. It is
not evidence of a Service source result.

The standalone evidence verifier command
`./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/verify-evidence.py`
exited 0 with `verified_refusal_evidence`. Ruff check and format check passed
for the six V21 Python capture, manifest, and verification scripts. The exact
Service stdout, stderr, exit code, retained source artifacts, search responses,
SEC originals, refusal, and runtime receipt are included in this directory.

The first unproved positive-path judgment is now whether a selected issuer's
five required annual originals pass the existing XBRL validation profile.
Restart with another frozen operating issuer whose five-year originals and
necessary roles pass current source admission, or when the source owner
supports an eligible FY2023 PRSI source without weakening that admission. Then
evaluate the required PRSI share and award evidence, point-in-time market
inputs, capital roles, official release/calculation, report UI, and independent
Decimal oracle. Yahoo remains limited to its declared quote/share source roles.
The archive and market-data candidates alone do not establish admission.

No valuation-eligible positive, official waterfall, or Decimal oracle against a
real calculation artifact exists. The existing Tesla partial/refusal control
remains the only formal report control for this task. The #500 issue and PR
remain open; PR #671 stays draft with `Refs #500`. Blockers #669, #673, and
#674 remain separate and unresolved. The PRSI source refusal does not close or
replace them. This V21 evidence commit requires final-head CI.

## V22 bounded MSFT preparation, 2026-12-17

I selected one bounded operating candidate from the existing SEC provider:
Microsoft Corporation, CIK `0000789019`, ticker `MSFT`, `fcff_dcf-v2`, and
cutoff `2026-12-17T00:00:00Z`. The metadata screen retained five annual
`10-K` submissions for FY2022 through FY2026. All five submissions are marked
XBRL and their SEC archive indexes returned HTTP 200 with XBRL package members.
This was a candidate screen only. It did not establish canonical admission,
capital roles, award coverage, market eligibility, or a valuation positive.
The complete record is in
[`v22-msft-screen`](issue-500-evidence/v22-msft-screen/README.md).

The first formal preparation attempt exited 2 before Service work because the
host-only configuration path was not mounted in the container. The corrected
command used the same configuration bytes and typed digest
`a909c1027dbe0036636c1b866f33349451739ce4d8fc533071f127d7aa8d4e7e` and exited
0 with a classified blocked result. The old image reported missing v18 DQC
catalog configuration for FY2022, generic `Common Stock` identity mismatch for
FY2023–FY2026, and the derived
`ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING` refusal. I retained the exact stdout,
stderr, exit codes, source-plan lineage, original validation artifacts, and
source hashes. No release, calculation, workspace report, or Decimal oracle ran.

The Service owner correction adds a valuation-specific original preparation
purpose with one validation runtime per filing. It reuses the existing
namespace-based v18/v31 profile selection and keeps statement preparation as a
separate purpose. The source-plan compiler now selects the runtime for each
validated original. Focused owner checks passed: 82 tests, Ruff format, and
Ruff check. Subsequent v11 request-purpose corrections and final-code MSFT
runtime results are recorded below.

At commit `8c4ff40ef26a8b377041521fdacb655a8819ab94`, I rebuilt the isolated
Service with both exact DQC catalogs. The official runner validated all five
annual originals under their selected DQC profiles and reached source-plan
contract construction. FY2022 accession `0001564590-22-026876` passed v18;
FY2023 through FY2026 passed v31. Each original produced matched Microsoft
security identity and zero validation issue codes. The retained preparation
artifact is `original-preparation:25cca7d8ff351c48311d3d1a6273cbaf0f01da25d6d50ea29b897fe1385df0e3`, content hash
`8fa42c4313ac4ae096a4b390590ed317be9e73e3fb2f27773863f3ee9ad9bc9d`.

Source-plan construction then exited `2`
with `ANNUAL_DISCOVERY_INPUT_INVALID`; the retained Python traceback shows
`AutomaticSourcePreparationPlanV1` rejecting the different, filing-specific
v18 and v31 profile IDs under its shared-runtime validator. No source plan,
release, calculation, workspace report, or per-share artifact was produced.
The outer command and child traceback are in
[`v22-msft-screen/formal-preparation`](issue-500-evidence/v22-msft-screen/README.md).

The next Service owner change permits mixed validation profiles only when all
history components bind the same retained automatic original preparation.
Issuer, valuation date, parser version, taxonomy manifest/version, model and
other shared source-plan context remain equal. Plans without that exact
original-history binding continue to require one profile. An owner test checks
both the allowed v18/v31 history and refusal of unbound or parser-version
mismatch cases. The owner suite passed 100 tests with Ruff and format checks.

The updated Service was rebuilt and the same frozen MSFT preparation was
rerun. The source-plan compiler exited `0` with a plan bound to the retained
five-filing original-preparation artifact. The official source preparation
then exited `2` with `FILING_METADATA_INVALID` before release or calculation.
The selected SEC submission-history shard contains five S-8/S-8 POS rows with
blank `primaryDocument` values. They are accessions `0000891020-96-001495`,
`0000891020-96-001496`, `0001032210-98-000956`, `0001032210-99-000435`, and
`0001032210-99-001676`.

I retained the full SEC submission text, accession HTML index and archive ZIP
for each row, with accession-bound URLs, capture times, HTTP status, media type,
byte counts, and compressed/uncompressed SHA-256 hashes. The original text has
sequence-1 S-8 form content but no `<FILENAME>` tags. The official index records
sequence and type while its Document cell is blank; the ZIP contains only the
submission text and index JSON, whose sequence-1 `file-href` is `undefined`.
Therefore the original SEC evidence cannot uniquely recover the primary
document filename. Service refusal is the correct fail-closed result. The
source owner must not manufacture a filename or treat the blank metadata as
proof that no registered plan exists.

The fixed source selector is independently replayed by
`analyze-msft-award-metadata.py` (exit `0`): registered-plan scope refuses the
same five rows with `FILING_METADATA_INVALID`; eligible post-period 10-Q/8-K
follow-ups are selectable. The deterministic source verifier checks all five
original, index and ZIP identities and the Service decision (exit `0`):

```sh
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v22-msft-screen/verify-evidence.py
```

The full record, scripts and source bytes are in
[`v22-msft-screen`](issue-500-evidence/v22-msft-screen/README.md).

The first unproved positive-path judgment is now explicit: an owner-supported
accession/document identity for SEC history rows whose `primaryDocument` is
blank, or a new bounded issuer whose full required capital/share evidence
passes the same official source path. The five retained originals do not
provide the missing filename. This one-candidate screen therefore produced no
valuation-eligible positive, release, calculation, workspace waterfall, or
real-artifact Decimal oracle. The exact next operation is to resume after that
source evidence becomes supportable; do not widen the search or weaken source
identity checks.

The #500 issue remains open and PR #671 remains draft with `Refs #500`. The
source finding is within the existing registered-plan coverage question in
#674; it does not add company coverage or authorize a source-acquisition
workaround. The product acceptance criteria are still incomplete.

## V11 retained execution qualification and current-code MSFT refusal

The V22 source-plan owner changes modified three files in the active 69-file
retained annual execution closure. The prior v10 loader therefore failed closed
in `test_retained_annual_mapping.py` before qualification. I preserved v10 and
created the v11 successor from its exact SHA-256
`5abca02b40217addf99397b56517b887fa9e4da052f85b27733f8591d35c47d5`. The
candidate source revision is
`9a7e6b681d0a772a4911bd141921a96c92c0ec8d`; its closure digest is
`5518bf165c47991343844e3a621013f2c0435de2d855b86317bc21433accb5c8`. The three
changed module identities and predecessor hashes are in
[`retained-execution-v11`](issue-500-evidence/retained-execution-v11/README.md).

Candidate and installed-loader replay both passed: all 500 saved mapping
decisions matched byte for byte (490 approved, 10 abstained), and all four
saved statement publications and 20 issuer classifications were reproduced.
The owner loader tests passed 23 cases. Current V22 original preparation
coverage passed 100 tests; pinned Ruff/format, mypy on five changed source files,
and the architecture guard passed. The v11 bundle verifier exited `0` with
`PASS v11 manifest=73 files mapping=500 approved=490 abstain=10 publications=4 classifications=20`.
It keeps the V10 CVR market refusal at its original cutoff and grants no new
filing or release authority.

To check the V22 case against the corrected request-purpose code, I built a
fresh isolated Fundamental runtime at commit
`d9dbdcb39f183ff0387c67b0e55b62450e1d981e`, Compose project
`value-investment-agent-denniswong-500-v22b-msft`, Service port `19921`, and
Postgres port `19922`. Both containers were healthy, and `/readyz` returned
HTTP 200 with SEC identity resolution configured. The first prepare-only run
exited `2` at its 900-second workflow deadline before returning a source result.
One retry with the identical issuer/model/cutoff/input configuration exited
`2` with `SEC award filing metadata is incomplete or invalid`. Both outcomes
are retained separately in the V22 evidence directory; the second refusal is
reproduced by the formal Service award selector on the captured SEC submissions.

The exact five filing identities are MSFT S-8/S-8 POS accessions
`0000891020-96-001495`, `0000891020-96-001496`, `0001032210-98-000956`,
`0001032210-99-000435`, and `0001032210-99-001676`. Their original SEC text,
accession HTML indexes and ZIPs prove a unique sequence-1 S-8 document but
omit its filename (`primaryDocument=""`, blank `Document` cell, and
`file-href=undefined`). The records do not prove a filename, so the automatic
Service refusal is correct and establishes neither zero plans nor complete
award coverage. This bounded one-candidate result did not reach role admission,
market policy, release, calculation, workspace waterfall, or the real-artifact
Decimal oracle.

The first unproved judgment and restart condition are now source-specific: the
SEC original/source owner must resolve these historical plan documents through
accession-bound document identity supported by retained original evidence, or a
new bounded issuer must pass the same five-year source and capital/share-role
path. Until then the positive workspace waterfall and independent Decimal
bridge oracle remain unproved. Keep #500 open and PR #671 draft with `Refs #500`;
do not merge or close it.

Both V22 Compose projects were stopped with exit `0`; their containers and
networks are absent, their three named volumes each remain preserved, and the
project-local images were removed. The private env file, two port overlays, and
temporary trust-roots file were deleted after shutdown. Exact receipts are in
`v22-msft-screen/formal-preparation/runtime-cleanup.json`.

The pre-commit EOF hook would append newlines to 11 immutable, byte-bound JSON
source/replay artifacts and invalidate their retained digests. I restored those
files from the staged evidence, ran the EOF hook successfully on the other 124
staged paths, then skipped only that hook for the evidence commit. The remaining
pre-commit hooks passed.

## V25 MSFT formal Service preparation, 2026-12-18

I reran the compiled MSFT plan through the installed Fundamental Service image
at code revision `2bad057b427de70bb4273e4c933dce4e7719b1bc`. The frozen request
remains CIK `0000789019`, `fcff_dcf`, five FY2022–FY2026 annual originals, and
cutoff `2026-12-17T00:00:00Z`. The source-plan configuration digest is
`a909c1027dbe0036636c1b866f33349451739ce4d8fc533071f127d7aa8d4e7e`; the
compiled plan digest is
`ab8e1db0a344267bc03aead4b29a5acc8b24a67fe285e8cee8b364d66a0b8752`.

The isolated Service was ready at `http://127.0.0.1:19931/readyz` with SEC
identity resolution configured. It ran in Compose project
`value-investment-agent-denniswong-500-v23-msft` on image
`sha256:f211eb2827bc3e87312d149fb898dd925a633b45b7f13280dbefca2abaec1113`.
The direct `fundamental_service.preparation_runner` command used
`--prepare-only --timeout-seconds 600` and exited `2` with
`SEC retry delay exceeds the request deadline`. The exact command, environment
and overlay hashes, readiness response, artifact IDs, stderr, and exit code are
in [`v25-msft-service-preparation`](issue-500-evidence/v25-msft-service-preparation/README.md).

PostgreSQL contains four new source-acquisition audit rows for this correlation.
Three report `failed`; the terminal row reports `REQUEST_DEADLINE_EXCEEDED`.
All four have empty source-hash sets. No new SEC ingestion acquisition or source
preparation artifact exists. The failure record does not retain the HTTP status
or retry header. It therefore does not identify a filing, complete an award
coverage decision, or establish an absence. No release, calculation, workspace
waterfall, or real-artifact Decimal check ran. The earlier V14 issuer-runner
timeout and the V22 missing-primary source refusal remain preserved as distinct
results.

The first unproved judgment is whether the SEC acquisition owner can finish this
plan within its configured request deadline after its retained-original checks.
Resume only when a bounded run can retain the failed response metadata and
complete source acquisition without repeating the same requests. If it reaches
role evidence, inspect that artifact and the market-policy result before
attempting release, calculation, workspace, or the Decimal oracle. Keep #500
open and PR #671 draft with `Refs #500`; no product positive is established.

## V25 read amplification and retry diagnostics

I instrumented the source owner's `_restore_original_sources()` against the
same five retained MSFT validation artifact IDs and source hashes. The original
method read 228,046,233 content bytes in 46 calls. The operation-local archive
memo reads the same five source sets in 33 calls and 221,739,390 bytes. Each
accession's parent XBRL ZIP changed from `N_DTS_members + 1` complete reads to
one. Corrupt parent and member controls still refuse with
`ORIGINAL_PREPARATION_INVALID`. The no-DTS control is unchanged. This measured
fix saves 6,306,843 bytes per five-original restore pass. It does not explain
the 17,877,317,072-byte process `rchar` observed during V25. The earlier
`retained_input_loader_reads` receipt reports 814,318,232 bytes across 100
reads, but that collector also counted restore passes and negative controls.
It is not a one-time preparation-artifact load.

I then ran a bounded process-rchar comparison over the same five retained
validations. The source-check stage replays `read_validation()` references
from the actual validation JSONs and reads those source bytes from the V23
volume mounted read-only. It does not invoke a full
`OriginalPreparation.read_validation()` artifact read. The separate owner test
exercises that method and its close check. The restore stage calls the current
`_restore_original_sources()` method directly. The probe makes no network
requests and starts no database. The worktree is mounted read-only into the
helper container; the existing image provides only the Python environment. See
the [process-rchar result](issue-500-evidence/v25-msft-service-preparation/process-read-experiment-result.json)
and [attempt and cleanup receipt](issue-500-evidence/v25-msft-service-preparation/process-read-experiment-attempts.json).

The experiment found 53 source references and 33 unique `(hash, media_type)`
identities in the five validations. The baseline performed 53 source reads and
33 required close-verification reads. It returned 654,879,182 bytes of process
`rchar`. The scoped owner change reduced the source phase to 33 reads and kept
all 33 close checks. The combined result fell to 66 reads and 443,478,984 bytes
of `rchar`, a 211,400,198-byte or 32.3% reduction in that source-content path.
Both runs checked the same unique identity digest. The retained close check
still rereads and rehashes each unique dependency. Standalone validation reads
still check every reference. The scoped operation keeps no source-byte cache.

The probe reports `read_bytes=0`, because the files were in the page cache. It
does not measure PostgreSQL, artifact-store reads, parser work, SEC socket reads,
or repeated outer calls in the earlier V25 process. Its result establishes a
real, bounded source-reference amplifier and a local reduction. It does not
identify the cause of the 17.88 GB lifetime `rchar` sample. The ZIP memo's 2.8%
gain and this 32.3% replayed source-path gain cannot be added to claim that they
explain the full process counter.

The experiment command mounted the V23 data and worktree read-only, used
`--network none`, and exited `0`. The empty volume from a mistyped mount was
checked to contain no files or attached containers, then removed with exit `0`.
The V23 Service, Postgres, and parser-scratch volumes remain preserved. A prior
probe-harness attempt exited `1` because its hash wrapper returned a string in
place of a hash object. The corrected harness passed its output-digest,
identity-set, no-DTS, and corrupted-source checks. The exact command and failed
attempts are recorded in the linked receipts.

The owner checks after the final test edit were:

```sh
cd fundamental-service
./.venv/bin/pytest tests/test_original_preparation_reads.py tests/test_original_preparation.py tests/test_statement_original_preparation.py tests/test_original_source_plan.py tests/test_prepared_original_materialization.py tests/test_parser_actions.py -q
```

The broader run exited `0` with 203 passed, two skipped, and three existing
Pydantic serializer warnings. The newly added scoped-read test also ran after
its final edit and exited `0` with one passed. Ruff, formatting, mypy, the
architecture guard, and `git diff --check` exited `0`:

```sh
uvx --from ruff==0.14.10 ruff check fundamental-service
uvx --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/original_preparation.py fundamental-service/tests/test_original_preparation_reads.py docs/acceptance/issue-500-evidence/v25-msft-service-preparation/process-read-experiment.py
uv run --frozen --project fundamental-service --with mypy==1.19.1 mypy --no-incremental --follow-imports=silent --ignore-missing-imports fundamental-service/src/fundamental_service/original_preparation.py
python scripts/architecture_guard.py
git diff --check
```

The SEC transport now attaches source URI, HTTP status, attempt number, exact
`Retry-After` value, parsed delay, observation time, and scheduled retry time to
the deadline error. Schema v3 writes these fields in the append-only SEC source
audit diagnostics column while preserving the existing outcome code. The SEC
transport test passes a 429 with a 3,600-second retry delay against a 60-second
deadline and verifies the exact diagnostics without reading the response body.
A disposable PostgreSQL test confirms that the JSONB audit persists them. The
V25 request is not repeated because its pre-migration audit cannot recover the
status or header. A later bounded run must use the new receipt before retrying
the failed source operation.

Changed owner tests pass: 38 SEC source tests, 103 source acquisition tests,
and 35 Inline XBRL restore tests. The Postgres diagnostics test passed one case.
The V25 process experiment does not create a source acquisition or valuation
artifact. The V22 legacy-document source owner has not yet produced an
accession-bound SEC original artifact for the MSFT filings, and the V25 SEC
deadline failure has not been repeated with the new audit diagnostics. A
valuation-eligible positive, trusted release, calculation artifact, workspace
waterfall, and real-artifact Decimal oracle remain unproved. Retained-execution
v15 qualification, independent review, and final-head CI also remain
outstanding. Keep PR #671 Draft with `Refs #500`; do not merge or close #500.

## V26 current-head Service resume and parser read trace

After commit `568326bf`, I rebuilt the isolated Service image and validated the
same V23 Compose tuple. `/readyz` returned HTTP 200 with
`identity_resolution_configured=true`; Postgres and Service were healthy on
ports 19932 and 19931. The source plan still contains five MSFT annual
ingestions, all with source revision `2bad057b427de70bb4273e4c933dce4e7719b1bc`
and automatic mapping policy digest
`7c804eb9f5a3d2001bec015b9048901f3a5d2371c0ae43634ef4c3f219f34335`.

The first run used the current commit as `--runtime-source-revision` and
exited `2` with `MAPPING_AUTOMATIC_RUNTIME_MISMATCH`. It measured 634,291,911
bytes of child-process `rchar`, with zero `read_bytes`, before this owner
refusal. A root-only retry exited `2` with
`PARSER_ACTION_EVIDENCE_INVALID: current parser build is unavailable`; it is
retained as a control failure because the immutable parser boundary rejects a
root process.

The non-root retry used the exact plan revision and the same machine key. It
exited `2` with
`PARSER_ACTION_EVIDENCE_INVALID: parser delivery binding differs`. Its
same-process trace reports 1,412,345,011 bytes of `rchar`, zero `read_bytes`,
80,298 read syscalls, 8,226 write syscalls, 656,893 `wchar`, and 4,096
`write_bytes` over 14.471 seconds. The trace shows a large retained-evidence
and parser-closure execution window before the first current-head refusal.

The Service did not create a new `sec_ingestion_acquisitions` row or a new
source audit for these retained-input attempts. It created no source
preparation, trusted release, calculation, equity bridge, diluted-share, or
per-share artifact. The existing V25 SEC retry-deadline refusal and V22 MSFT
legacy-document refusal remain unchanged. The exact commands, image/runtime
identity, sampled counters, first refusal, and limits are in
[`v26-msft-service-preparation/attempts.json`](issue-500-evidence/v26-msft-service-preparation/attempts.json)
and its three trace files.

The V26 Compose project was then stopped with `down --rmi local`, exit code
`0`. Its containers, network, and local image are absent. The three named V23
volumes remain preserved. The cleanup receipt is
[`v26-msft-service-preparation/runtime-cleanup.json`](issue-500-evidence/v26-msft-service-preparation/runtime-cleanup.json).

This current-head run establishes a new owner blocker: the retained parser
delivery binding is not qualified for the rebuilt runtime. Requalifying the
parser action closure is required before a formal source-preparation result
can be judged. The build identity and source provenance stay fail-closed. The
1.41 GB trace localizes an expensive parser and retained-evidence window but
does not explain the full 17.88 GB V25 lifetime `rchar`; no further full SEC
run is justified until that qualification and stage attribution are resolved.
