# CVR numeric partial valuation and Workspace control

The public Fundamental Service and the normal Workspace run entry returned a
numeric CVR scenario while refusing complete valuation. The measurement was
2026-09-30 and the frozen cutoff was `2026-12-26T08:30:40.918930Z`. The tuple
uses CIK `0000019871`, security `CVR`, and model `fcff_dcf-v2`. Service
executed revision `066f2acc5a40077d3bd2068ad9f262838d13b45e`. Core used the
numeric caller correction at `99084703d9582fcb28bb5d7b62d950e2508e6aa8`.
The browser replay used the display correction at
`ec0c5bb446355cd8129bc0218a5cc7ca82da6201`.

## Sources and product identities

| Evidence | Identity |
| --- | --- |
| Ticker identity snapshot | `snapshot-02c40d87ac4fc02614e6f3545ae8f62e` |
| Issuer-operating snapshot digest | `2669bf38eb9874e810daa774683edc8cb13a31f2c7eca559e459b58b401beb07` |
| Installed parser build | `e6ded2180c92e03a1318c470ba2f684a140f360de771388cec0f87682bfbf35b` |
| FY2024 original, `0000950170-25-046656` | `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503` |
| FY2025 original, `0000019871-26-000004` | `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` |
| Signed operating release manifest | `72b7cc92a6fee5ae2c9c64980646718290f77740c463667e36e1cfdc74413a85` |
| Release verification digest | `a092359183032c85e4ca051b80066f1d87690ed069be3a4ec131042b45aede11` |
| Q3 original, `0000019871-26-000025` | `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce` |
| 966,132-share candidate | `sec-fact-265f98dd9c9f26a523fa3d61` · `c21f39664fb2e9e2a379ddb570325e7e7e60299020cbeea40956d3b5cd60a23a` |
| Partial capital fact set | `quarterly-capital-fact-set-v1:5e0e224f2bb90514224a75142512a0e67f6cde7001328fab3f77cbaffdac5e98` |
| EV research input digest | `1ae5973132e99e51701b985cabb93d71e7cd413736402ee9fef0141de98f47d3` |
| Share scenario input digest | `7f04e6a1da6bde1aad1de775c17ffd0aa15037f931af9d41eb009068e2f97b2a` |
| Service report output digest | `e795ec74aa3d4d65ed1665a59cbcba17f15fa879cf8aef94807021cdf308f260` |
| Service HTTP response SHA-256 | `1471068c09e2c5d825af10e0d092955c7a3ddb3aa81cf8f2fed7104c4c20e9b2` |
| Workspace run and artifact | `949b220a-aa02-4600-ab39-cf6bc202146b` · `684f0fcf-c1d5-41f0-9a69-c456f533c6d1` |
| Workspace artifact SHA-256 | `9767ee67302798ea692ce6b5ddb79117d99820eaa6141c34c21c38e0256f13c1` |

The signed operating release admitted 36 facts and 24 mapping approvals for
FY2023–FY2025. The retained package includes the originals, parser and
validation receipts, mapping inputs and approvals, release verification,
and forecast node sources. The Q3 capital receipt carries the selected
share fact and the partial capital role dispositions.

## Observed results

Workspace saved the Service result through the ordinary run and ticker
selection flow. The artifact GET returned HTTP 200. The serialized Service
result matched on readback and after browser reload. The browser displayed
the values, the explicit adjustment rationale, the unknown roles, the share
source, and the complete-valuation refusal. It also retained the undated EV
scenario as withheld.

| Numeric result | USD |
| --- | ---: |
| Conditional EV | −28,112,580.74 |
| Caller-assumed net equity adjustment | −866,067.00 |
| Conditional scenario equity | −28,978,647.74 |

| Assumed incremental shares | Scenario shares | USD per share |
| ---: | ---: | ---: |
| 0 | 966,132 | −29.99 |
| 10,000 | 976,132 | −29.69 |
| 100,000 | 1,066,132 | −27.18 |

The adjustment assumes reported cash less disclosed debt and holds other
adjustments at zero in the scenario. The incremental counts are stress inputs
under `conditional-share-scenario-v1`. The zero row is the basic-share case.
The same negative equity residual is divided by each scenario denominator,
so the reported value moves toward zero as the denominator grows. Actual
diluted shares, convertibles, other share classes, and the economic
non-operating-asset value remain unknown. The asset carrying-value interval
was excluded from scenario equity.

The discount policy `issue500-illustrative-discount-v1` uses declared scenario
rates and weights. The scenario consumes no security quote or market-observed
capital weight. Market policy authority and quote entitlement remain
unestablished. The operating forecast retains
`HISTORY_THRESHOLD_UNVALIDATED`, `HISTORY_WINDOW_PARTIALLY_UNAVAILABLE`, and
`supported_history_threshold=null`. The share scenario reports
`refused_complete_valuation`. Publishing a source-complete control belongs to
[#674](https://github.com/sosodennis/value-investment-agent/issues/674).

## Reproduction receipts

Run commands from the worktree `/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.
The local evidence directory is
`~/.codex/issue-evidence/500-qualified/cvr-numeric-control-066f2acc5/final-runtime`.
Its `SHA256SUMS` covers the retained artifacts. The protected environment
inputs and signing credentials stay outside the evidence copy.

| Check | Command or retained entrypoint | Exit |
| --- | --- | ---: |
| Parser and operating release assembly | `sh "$scratch/run-current-parser.sh"` and `sh "$scratch/current-release.sh"` | 0 |
| Scoped signing and verification | `sh "$scratch/sign-current-release.sh"` | 0 |
| Public release, readback and numeric Service API | `python3 "$scratch/probe-current-http.py"` | 0 |
| Workspace run, save, readback and browser reload | `ISSUE500_PLAYWRIGHT="$PWD/frontend/node_modules/playwright" node "$scratch/workspace-run-final.cjs"` | 0 |
| Independent EV oracle | `python3 "$evidence/check-cvr-conditional-ev-decimal.py" "$evidence/http/numeric-scenario.json"` | 0 |
| Independent scenario oracle | `python3 "$evidence/check-cvr-numeric-decimal.py" "$evidence/http/numeric-scenario.json" "$evidence/q3-capital-fact-set.json" "$evidence/workspace-artifact.json"` | 0 |
| Architecture guard | `python3 scripts/architecture_guard.py` | 0 |

Here `scratch` is `/tmp/issue500-cvr-numeric-066f2acc` and `evidence` is the
local evidence directory. The redacted runtime tuple records the Docker context,
image IDs, Compose inputs and endpoints. Service and Workspace used isolated
projects `issue500-cvr-numeric-service` and `issue500-cvr-numeric-workspace`.
Their localhost ports were 24967 for Service, 24966 for the Workspace API,
and 24969 for the browser.

The two oracles import only Python's standard library. Decimal-50 recomputed
all 22 EV nodes. The scenario check read the partial capital evidence,
reconciled issued less treasury shares, added the caller adjustment to EV,
and divided equity by each scenario denominator. It checked cent rounding,
the matching persisted payload, and the completeness refusal. Public
controls also returned HTTP 422 for the unselected November 4 share
measurement and withheld the undated EV scenario. The retained failures
include stale release policy pins and the original Core JSON-number
projection rejection.

The affected API, Core caller, and frontend suites passed 41, 56, and 116
tests respectively. Frontend TypeScript and the production image build also
passed. The browser showed EV text overlapping the status column. The component test
reproduced the unformatted amount before the correction. Check [PR #684][pr] for the
exact-head CI and [#500][issue] for the merge and cleanup receipt.

[pr]: https://github.com/sosodennis/value-investment-agent/pull/684
[issue]: https://github.com/sosodennis/value-investment-agent/issues/500
