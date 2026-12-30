# Issue 501 conditional enterprise value sensitivity

[Issue #501](https://github.com/sosodennis/value-investment-agent/issues/501) · [PR #694](https://github.com/sosodennis/value-investment-agent/pull/694) · [Frozen expectations](https://github.com/sosodennis/value-investment-agent/issues/501#issuecomment-8211639627) · [Installed runtime result](https://github.com/sosodennis/value-investment-agent/issues/501#issuecomment-8212252204)

The authenticated Fundamental Service evaluates the named scenario with a fixed
WACC × terminal-growth grid. Its cells reuse the same operating cash flows and
Decimal discount calculation as the conditional enterprise value. Core
persists the Service result, and Workspace reads and inspects those saved cells.
Mouse and keyboard actions inspect the result under existing run permissions.

## Runtime and retained source

- Implementation `c5555601dea72af7271cad3fd91b95cb12f966b5` on
  `codex/issue-501-enterprise-sensitivity`, verified from the dedicated worktree.
- Chicago Rivet & Machine Co., SEC issuer `0000019871`, CVR common,
  `fcff_dcf-v2`, USD, cutoff `2026-12-26T08:30:40.918930Z`. The signed
  operating release admits FY2023–FY2025 and the scenario models five relative
  end-of-year periods. The result retains `supported_history_threshold=null`
  and the conditional EV evidence label.
- FY2024 accession `0000950170-25-046656`, raw SHA-256
  `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`.
  FY2025 accession `0000019871-26-000004`, raw SHA-256
  `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`.
- Fundamental Service image
  `sha256:e30707e3579e23f5e24bb0382bd6a7e5780ae15b0e48ffd817027550269273ec`.
  Both originals validated with parser build
  `012ef61e2c9078d62a3a6bded4c2d3d488d9ba7443f9bfe4f0061364858a675d`.
  The machine release passed with 36 canonical facts and 24 approved mappings.
  Manifest `38a7bce32785252d1f1b434d6bc9b8c72492915d5572fe30f13318796af894d1`.
  Release readback artifact
  `issuer-operating-release-ebf8089ac4325e525a1f443ca2dfac6139ffbb9d053b2d6da3319e143a95d3ab`.
- Workspace backend image
  `sha256:0915e1ca269c707a6f2a8262cf9121377bb454411e3a00ff5cca8c95a445316f`
  and frontend image
  `sha256:1f5433d162733edd96e8d3b699543db8f066a3ea112098a8e4a8abe864ed9a28`.
  Disposable Compose projects `issue501-cvr-sensitivity-service` and
  `issue501-cvr-sensitivity-workspace`. Service
  `http://127.0.0.1:25167`, backend `http://127.0.0.1:25166`, browser
  `http://127.0.0.1:25169`, viewport 1440 × 1150.

## Product results

| Control | Verified result |
| --- | --- |
| Computed Service and Workspace | WACC shocks −100, 0 and +100 bp crossed with growth shocks −50, 0 and +50 bp. Nine cells match independent Decimal arithmetic, including the exact center EV of USD `-28112580.741481415310260997355688699473835607075143` and terminal PV of USD `-20090146.762748141074936408474210241940299862057932`. Terminal dependence is withheld for nonpositive EV. The table confirms every hover value, keyboard focus and Enter selection. The saved payload matches the authenticated response after reload. |
| Discount boundary | At the −100 bp WACC row, growth shocks 0 and +50 bp yield WACC equal to and below growth. The Service retains both coordinates and returns `DISCOUNT_RATE_INVALID` without numeric values. The center and −50 bp growth cell still compute. |
| Undated evidence | The saved report retains `ENTERPRISE_SCENARIO_EVIDENCE_UNDATED` and zero sensitivity cells. It reads back unchanged after reload and shows the refusal in Workspace. |
| Terminal dependence sign policy | Owner tests cover a zero denominator, negative EV, negative terminal PV, zero terminal PV and a ratio above 100%. |

Computed output digest
`8ef01b696561fac76e3a005b8ad7ccd7ecadb8de364716ac4bc914de493d1b69`,
input digest
`d5c5ba9899e19dffb0a1b9edf1e8ae7c0b3e0d357bb3de9159a9a0aba744ce14`.
The computed Workspace run is `bdbe5b4c-0ab4-4878-9c64-ea4bc6d405c3` and its
artifact ID is `5b211b6c-1b9c-4f99-aca1-4823212be34c`. The abstained run is
`0820e396-c13e-440a-be9f-12124a45a5a7` and its artifact ID is
`b7f836b6-1bb5-4675-bc19-d0d9536c169a`. Workspace uses
`/workspace?thread_id=<thread-id>&run_id=<run-id>`; the artifact API
is `/api/v1/artifacts/<artifact-id>?run_id=<run-id>`.

## Reproduction and delivery

Run from the `issue-501-enterprise-sensitivity` worktree. The local evidence
directory `~/.codex/issue-evidence/501-qualified/cvr-ev-sensitivity-preflight-20261230`
preserves the scripts, exact requests and responses, saved Workspace artifacts,
screenshots, release package, runtime tuple and checksums. The original CVR
baseline remains in the [#500 product receipt](issue-500-evidence/cvr-numeric-workspace-control.md).

| Check | Command | Exit |
| --- | --- | --- |
| Runtime tuple | `ACCEPTANCE_MANIFEST="$evidence/installed-runtime/runtime-tuple.json" scripts/acceptance_preflight.sh` | 0 |
| Assemble and sign | `sh "$proof/current-release.sh"` and `sh "$proof/sign-current-release.sh"` | 0, 0 |
| Formal Service publish, readback and computed/undated results | `PYTHONPATH="$PWD/finance-agent-core" python3 -B "$proof/probe-service.py"` | 0 |
| Formal Service discount boundary | `PYTHONPATH="$PWD/finance-agent-core" python3 -B "$proof/probe-discount-boundary.py"` | 0 |
| Browser computed and abstained | `ISSUE501_PLAYWRIGHT="$PWD/frontend/node_modules/playwright" node "$proof/workspace-grid.cjs" computed`, repeated with `abstained` | 0, 0 |
| Independent Decimal oracle | `python3 -B "$evidence/verify-delivered-grid.py" "$proof/http/numeric-scenario.json" "$proof/computed-workspace-artifact.json" "$prior"` | 0 |

`proof` refers to the isolated scratch directory recorded in the local
evidence. `prior` is the original accepted CVR numeric response, SHA-256
`1471068c09e2c5d825af10e0d092955c7a3ddb3aa81cf8f2fed7104c4c20e9b2`.
Retained failures include the historical revision assertion, old staging
verification-suite digest and read-only import lock. The final attempts use
the installed revision and verification suite and copy the signed package to
a writable import directory while preserving its source bytes.

[Implementation CI](https://github.com/sosodennis/value-investment-agent/actions/runs/52692345770)
and the [delivery issue](https://github.com/sosodennis/value-investment-agent/issues/501)
carry the exact-head checks, review, merge and cleanup disposition.

The independent review of the initial implementation found one issue. Dated v3
sensitivity reported the end-of-year policy despite using dated cash flows.
Implementation `4a82da81da1507b33e2cef27bc08c4567743c65e` takes both report policy fields from the
resolved model. The public API regression reproduced two failures on the
initial implementation, and the affected Service suite passed 106 tests
after the fix. The CVR receipts above identify their original runtime
revision. Final runtime and delivery receipts are linked from the issue.
