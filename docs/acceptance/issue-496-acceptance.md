# #496 versioned financial health metrics acceptance

Status: VERIFIED for pre-merge acceptance; main delivery remains pending. PR [#574](https://github.com/sosodennis/value-investment-agent/pull/574) targets `main`. This record does not close #496, #572, #573 or #575 before delivery. Parent #490 and #497 remain outside this issue's completion scope.

## Delivered behavior

Fundamental Service owns a versioned catalogue and immutable result publication.
It exposes publisher-authorized preparation, organization-scoped saved reads and
explicit replay. Core's generated Fundamental interface DTO and typed client
consume the result without financial formulas. Existing statement and valuation
release bytes remain unchanged.

The eleven metric IDs and complete policies are defined in
[financial-health-metrics.md](../../fundamental-service/docs/financial-health-metrics.md).
They cover revenue YoY growth, operating margin, CFO/net income, CFO-minus-cash-PP&E
FCF, reported-tax book ROIC excluding leases, cash-flow SBC intensity, separate
fiscal-end outstanding and diluted-average share changes, net debt excluding
leases, EBIT/gross interest expense and current ratio. Ratios remain Decimal
fractions/multiples; amounts remain base currency units. ROIC uses reported ETR,
average opening/closing capital and expensed R&D. This diagnostic policy does not
alter valuation SBC, dilution or tax treatment. No health score or dashboard is
included.

## Fixed inputs and coverage

The source expectations were committed before production implementation in
`420dc34da84d9bf702a35ea0cd72d112b6aa3cd0` (resolve the full commit from the
repository if comparing abbreviated records). The fixture was not changed to fit
results. It fixes Apple FY2023/FY2024 (53/52 weeks) and Microsoft FY2023/FY2024
(June year end), raw values/units/sign/scale/precision/context, primary hashes,
SEC acceptance times and independent expected arithmetic.

Four annual and four quarter/TTM published case bindings were consumed from the
complete #495 backup `84a39bca25b6cabfc0c65f7bd4d8eae88a1b9ce6bd350b6155642ae60b85b73f`.
The official restore imported to a new #496 database/content root; all 5,463
objects and 4,157,584,906 bytes were independently checked. No source was fetched
or re-parsed. Original acquisition/admission/release evidence retains its own
identity. This issue verifies new metric interpretation and serving, not a new
SEC validation run or valuation qualification.

All eleven families have positive real-source samples. The reviewed supplemental
mapping profile is limited to the four originals; it contains approved context
bindings rather than expected amounts. Other annual periods retain existing
statement-only metrics and explicit supplemental limitations. Quarter/TTM supports
published flow ratios and comparable YoY growth plus endpoint current ratio;
seven annual supplemental metrics have named frequency-policy refusals. The first four periods in each quarterly and TTM result lack a year-earlier
comparison and retain incomparable growth (32 entries across eight results). No balances are summed over TTM.

Fixed refusals hold: Apple FY2024 has no reviewed gross-interest disclosure;
Microsoft FY2023 lacks an affirmed opening FY2022 commercial-paper input for ROIC.
The explicitly zero Microsoft FY2023 commercial paper is admitted only after the
FY2024 comparative disclosure's acceptance. Unknown is never zero. Financial
issuers remain outside the upstream nonfinancial statement publication profile;
the domain also represents not-applicable status explicitly. History threshold
remains null and valuation eligibility remains not_evaluated.

## Exact implementation and runtime

Final implementation: `454acc65cb70d1e5fd7a4795ff49815fc1836e5c`.
The [runtime manifest](issue-496-runtime.json) pins the worktree, branch, Compose
project, ordered configuration, private env paths/digests, ports, resource identity,
image and 260 source/resource hashes. Image
`sha256:6dc7600de7315b9cd8b5ee8e08a718c830faef857fa0049c3a58de842954fa37`
was built from `2165d579446073987092413b40acabca7f27838b`. Its Fundamental
source/resources equal the final implementation; later production changes moved
only Core DTO ownership, with tests/CI and preflight tooling. Python 3.12.16,
Arelle 2.47.4 and Pydantic 2.14.2 are recorded. Health preparation uses the
restricted INSERT-only artifact writer, not a maintenance database owner.

The service-only preflight passes on the final implementation and checks the
health mapping registry as well as Python. Report SHA:
`b263339b820ae25e408f876b202485de9db949566abb1582a857eede4174efd0`.
SEC identity is deliberately unconfigured because this runtime consumes already
admitted publications. The new acceptance profile is restricted to #496; legacy
SEC/valuation profiles and their gates remain enforced.

## Direct service and independent evidence

All four cases × three frequencies executed authenticated prepare, saved read,
explicit replay and identical prepare retry: 48 HTTP 200 responses with complete
result equality, including Decimal operands, formulas, periods, policy, source
and result identity. Another twelve saved reads and twelve real Core typed-client
reads matched before restart and again after restart. Unauthorized, wrong
organization, missing result and mismatched binding refused explicitly.

A non-author financial reviewer independently reopened the four primary HTMLs,
checked raw contexts/units/sign/scale/precision and recomputed Decimal results.
The review passed 638 arithmetic/status/period/raw checks and 328 evidence checks.
It directly compared all twelve lifecycle response groups and twelve full saved
results across restart. The oracle's original execution revision is
`9a3f78debf72d2d55742b4b146a97256f1dd83d2`; git comparison establishes that the
entire Fundamental source/resource tree is identical through final implementation.
Core ownership/client checks and final runtime preflight were executed separately.
This selectively reuses the original evidence without relabeling its execution.

A separate controlled ASGI helper ran the normal authenticated runtime with a
true SELECT-only login and read-only content mount. It blocked 193 preparation,
calculation, source and parser paths; twelve complete saved HTTP payloads matched
with zero forbidden calls. This is a controlled in-process verification, not a
claim that the live network was disabled. The actual service also had no SEC
configuration. Only #496's service was restarted; its container/image and
PostgreSQL/data identity were retained. All 23 other running containers were
unchanged.

Non-author code reviews cover the actual diff at `2165d579`, the resource identity
fix at `9a3f78de`, and final Core/CI ownership changes at `454acc65`. Final review
has no actionable findings and records 54 passing focused checks. The financial
review covers actual original/HTTP evidence and states its limits. Author tests
are not presented as independent review.

## Checks and original failures

Commands were run from the recorded worktree. Applicable checks include:

- Service formula/serving/valuation focused tests: 90 passed before the Core test
  was moved to the owning cross-boundary suite; final service/guard/client focused
  invocation: 40 passed. Core ownership/client/entrypoint invocation: 34 passed;
  wider Core reader/client/entrypoint invocation: 109 passed. Required cross-owner
  preparation and health client invocation: 5 passed.
- Acceptance manifest/preflight tests: 25 passed. Synthetic controls separately
  exercise zero/negative denominators, negative CFO/CapEx, invalid tax/capital,
  missing opening capital, conflict/precision, period/unit/scope mismatch and
  financial not-applicable status; they do not represent real occurrence rates.
- Pinned Ruff 0.14.10 lint/format, mypy 1.19.1 for eight changed service source
  modules, generated health contract/schema parity, architecture guard and
  `git diff --check`: exit 0. Contract-codegen CI also covers unchanged public API
  and generated frontend contracts; no frontend implementation changed.
- Full service suite with both real PostgreSQL configurations: 6,780 passed,
  863 skipped, 5 warnings at `454acc65`, exit 0. [Final implementation CI](https://github.com/sosodennis/value-investment-agent/actions/runs/47047451056)
  completed successfully; all applicable jobs passed and the manual-only calibration
  gate was skipped as designed. The 863 resource/platform conditions do not replace
  this issue's real-source and PostgreSQL acceptance.
  The initial local full run was 6,777 passed, 866 skipped and one failure: a new
  Core integration test was in the service tests, violating the existing service
  import guard. The test was moved to `scripts/tests`, not exempted. Resource
  skips do not substitute for the separate real-source/restore/API evidence.

Original failures remain retained: first operator request denied because the new
runtime lacked its publisher allowlist; Compose v5.3 raw YAML hash normalization
mismatch; the checker initially required current HEAD instead of its exact tested
revision; the controlled helper initially lacked the normal import path and
TestClient dependency. Corrected executions have their own results. No financial
expected value, acceptance threshold, auth guard or source requirement was lowered.

Necessary findings were linked immediately: #572 fixed precision and compatibility,
#573 specialized exact service-only preflight, #575 moved the sole-consumer Core
DTO/test to their owners. Their final closure awaits main delivery.

## Remaining delivery

The final complete service suite, required implementation CI and non-author
reviews have passed. [Portable evidence](https://github.com/sosodennis/value-investment-agent/releases/tag/issue-496-health-metrics-v1)
contains nineteen allowlisted reports/tools plus inventory; archive SHA-256
`232df8b11072e1b97993a3a649e9f6d49002b7af3271ba5d4ddb229713109bc6`.
A non-author reviewer independently downloaded the GitHub asset and checked the
archive hash and all member hashes/sizes. The immutable original package retains
its preparation-time WIP/full-suite-pending wording; this record and the separate
final CI summary supply the later pass without rewriting that evidence.

Run necessary metadata-head checks, then merge normally through branch protection. Verify the main commit/tree and
applicable checks, close #496 and its resolved blockers, update only #490 T04 and
clean only #496 resources. Preserve original sources, backups and other engineers'
services/WIP.
