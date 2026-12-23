# V42 retained annual execution qualification

V42 preserves V41 and qualifies the current CVR annual mapping owner closure at
candidate commit `2f065d6160ded0a1443aa732331a3ebbc4b0e977`. It includes the
filing-snapshot issuer scope fix and the exact-original registration for CVR
short-term investments. It grants no filing, release, calculation, publication,
or valuation authority.

## Identities

- Predecessor `issue500-original31b-execution-v41`, resource SHA-256
  `54109162894467c0b234af24bfd6d8b1d5aeaaf8f020cf7e2adbf7b7e9b436ca`.
- V42 resource SHA-256
  `55de5cf1715bdf6b5226cb2f6db4f036dd87761a8063b5e2c49942076314223f`.
- Execution closure has 80 files and digest
  `0ea81db4c893363916ffa3d48fa8272d0ef5f9a2eaa4c430dfb631a701d2bfb2`.
- Installed retained annual loader SHA-256
  `0ab16cade2fee8e5a88914889064497f6f9de9c4ac9f5e59db85a8eb39ecbde4`.
- Exact FY2024 and FY2025 CVR raw filings remain the retained originals with
  SHA-256 `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`
  and `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`.

## Qualification results

- Candidate mapping replay exited 0 with 500 saved decisions, 490 approved,
  and 10 abstained.
- Candidate historical replay exited 0 with four annual publications and 20
  issuer classifications.
- Installed-loader mapping replay exited 0 with the same 500 decisions and
  status counts.
- Installed-loader historical replay exited 0 with the same four publications
  and 20 classifications.
- `verify-v42.py` exited 0 with `PASS_CANDIDATE_AND_INSTALLED_LOADER`.
- The focused owner suite exited 0 with 432 passed and 1 skipped.

The old V42 scratch and the predecessor-copy verifier refusal are preserved in
`attempts/pre-v42-refresh/`. Its earlier `PASS` summary had inconsistent
resource and predecessor identities and is superseded by this exact V42
receipt. The earlier V41 closure refusal remains in
`../retained-execution-v41/attempts/stale-v41-after-issuer-snapshot-fix/`.

## Aligned annual FCFF history

The retained originals provide aligned FY2023, FY2024, and FY2025 annual
observations for revenue, operating income, pretax income, income tax expense,
depreciation, and cash capex. Each duration is January 1 through December 31
and uses USD. The FY2023 pretax role uses the registered domestic concept from
the FY2024 filing. FY2024 and FY2025 pretax use the filing's direct total
pretax concept.

| Role, USD | FY2023 | FY2024 | FY2025 |
| --- | ---: | ---: | ---: |
| Revenue | 31,507,722 | 26,986,627 | 27,890,260 |
| Operating income | -5,837,246 | -5,164,054 | -1,196,717 |
| Income before tax | -5,729,012 | -5,043,388 | -1,178,310 |
| Income tax expense | -1,327,428 | 572,226 | -95,096 |
| Depreciation | 1,275,078 | 1,173,476 | 1,217,647 |
| Cash capex | 1,078,367 | 651,398 | 331,669 |

The FY2023 observations use accession `0000950170-25-046656`, raw SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`, parser
input SHA-256
`02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226`, and
complete fact digest
`abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405`. The
original was available at `2025-03-28T19:03:09Z`.

FY2024 and FY2025 use accession `0000019871-26-000004`, raw SHA-256
`570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`, parser
input SHA-256
`59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d`, and
complete fact digest
`650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1`. The
original was available at `2026-03-24T19:31:53Z`, before the candidate cutoff
`2026-12-16T13:02:47Z`.

The FY2023 direct facts include pretax digest
`a6cd8699137ef9c6ebcd2c95c1c02f8e321dcc3d46f39af5076ef2e6c3a3906a`,
depreciation digest
`6c57c9b829cd4415d576b408e988a7a7f2cf1b492bd7e3923c382860c32cc4e9`, and
cash capex digest
`edb6d0e040c2954b8f8704532e64af0dfb62ec1567f263599e505973509f9fa1`. The
FY2024 and FY2025 source is admitted through mapping batch artifact
`automatic-mapping-batch-decision-462796f6e6266560dcc5dd52ae8fd49cb4f7c923a2897a0723ae8cb576560223`.
The FY2023 source is admitted through
`automatic-mapping-batch-decision-055cfb8872109cac9134b7a69066d93d17ce513aab3355f1ab8e225557bf1077`.
The preparation envelope is
`source-preparation:087f6465c995e19642dd07d9fbf65941f54bd129bdf5cfb37993dff2726dab97`.

`automatic_mapping.evaluate_automatic_mapping()` owns direct annual role
admission. `select_registered_depreciation()` and
`select_registered_capital_expenditure()` own the source-specific D&A and
capex registrations. The focused tests for these paths passed as part of the
432-test owner suite. These observations establish mapping-level history. No
canonical valuation release or formal FCFF calculation was produced.

## CVR source-preparation limit

The exact-head owner-only source preparation artifact is
`source-preparation:087f6465c995e19642dd07d9fbf65941f54bd129bdf5cfb37993dff2726dab97`.
It is `blocked` with `HISTORY_ORIGINAL_UNAVAILABLE`, no release, and no
calculation. FY2025 still lacks convertible instruments, current finance lease,
current debt, long-term finance lease, long-term debt, NCI, other share classes,
and preferred claims. FY2024 has those gaps plus current and long-term
operating lease liabilities. This receipt does not prove every underlying
filing omits those facts. It proves the current source and mapping owners do
not admit a complete role set.

V42 therefore remains a retained replay qualification. The candidate still
lacks cutoff-bound common shares and issuer-wide award or convertible scope at
one shared measurement instant, a cutoff-eligible market quote and policy, a
trusted valuation release, calculation, complete EV-to-equity-to-per-share
artifact, workspace positive and refusal controls, and a real-artifact Decimal
oracle.

## Final #500 acceptance disposition

| #500 criterion | Status | Evidence |
| --- | --- | --- |
| Cutoff/security-bound common shares | NO-GO | The retained DEF 14A accession `0000019871-26-000010`, raw SHA-256 `5651f0b557a8c0db37f201c7afbd9724fd5252b5ad5592a926b7788f8f67b246`, reports 966,132 shares on `2026-03-13`. The frozen cutoff is `2026-12-16T13:02:47Z`. Annual 966,132 counts at FY ends do not bind that cutoff. |
| Same-instant issuer-wide award/convertible scope | NO-GO | The proxy's no-award statements cover named officers and directors. The FY2024/FY2025 Item 12 wording says no equity compensation plans or arrangements but does not assert that no awards remained outstanding on the common-share measurement date. No complete convertible scope is admitted. |
| Formal three-year FCFF series | PARTIAL | FY2023–FY2025 annual roles in the table above are present and eligible at the automatic-mapping owner. V43 source preparation remains blocked before a canonical release, so no formal valuation FCFF series exists. |
| Complete capital roles | NO-GO | The FY2025 source-preparation outcome lacks convertibles, current debt, current and long-term finance leases, long-term debt, NCI, other share classes, and preferred claims. FY2024 has the same gaps plus current and long-term operating leases. FY2025 does disclose `LinesOfCreditCurrent` of USD 500,000 at `2025-12-31`, observation digest `06b873b33b5e248e921c17c3b0846a054db1f9656bc3aedcd98a350ad186b885`, but the annual role is not admitted and does not prove debt at the frozen cutoff. |
| Quote and market policy | NO-GO | The retained V20 market result records Damodaran ERP, industry-capital and terms as unavailable. BEA and Treasury observations arrived after cutoff. The retained Yahoo history probe has no latest-session `Close` and lacks a source receipt bound to the frozen valuation instant. |
| Trusted release and formal calculation | NO-GO | The V43 source-preparation artifact is blocked with `HISTORY_ORIGINAL_UNAVAILABLE`, `preparation=null`, and `calculation=null`. |
| Workspace positive and refusal controls | NO-GO | No complete official valuation artifact exists to render a positive bridge. Existing partial/refusal controls do not satisfy the positive case. |
| Independent Decimal whole-bridge oracle | NO-GO | There is no real calculation artifact to compare. |
| Exact-head CI, runtime tuple and cleanup | NOT RUN | This owner closure is not ready for final-head CI or product runtime acceptance. The V42 replay and focused owner tests are recorded above. |

All eight rows in `bounded-candidate-role-matrix-v1.md` remain NO-GO. The V42
owner progress changes the annual history disposition and admits retained
short-term investments. It does not change the first unproved product
judgment, which is a cutoff-bound common-share denominator and complete
issuer-wide award/convertible disposition at that same instant.

One next owner action is to establish that shared measurement instant from
the retained CVR proxy and annual originals with complete all-holder award and
convertible scope. Stop the candidate if those originals cannot support it.
Do not prepare a valuation release, calculation, workspace positive, or
Decimal oracle while that judgment is unresolved. Keep #500 OPEN and any PR on
`Refs #500` until every acceptance row passes.

## First required-role gate after cleanup

The exact V43 owner-only source preparation remains the controlling source
receipt. Its first missing role is `convertible_instruments`, so the bounded
role walk stops there.

| Period/source | Present | Eligible | Missing | Conflict | Unsupported | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| FY2023, accession `0000950170-25-046656`, validation artifact `original-validation:4fe81400623c8316cfa64e6be6fee58e6a6c0f23368746f5981094105fad400a:9f6c4048986cd43778266a58d3f6eecf7f154a340ff69c188151928e6c45f806`, artifact SHA `ef512e03ffab5c462c6e3379b15d2083e39359e7e238415158a91da2d62b260f`, raw SHA `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503` | No qualifying convertible observation | No | `convertible_instruments` | None observed | The retained parsed fact set has zero concepts containing `convert` | automatic mapping source admission and `valuation_preparation` capital bridge gate |
| FY2024/FY2025, accession `0000019871-26-000004`, validation artifact `original-validation:0c20c1aab05b6e1d12b49cbbade611337057939ead9513608143731180a53f13:9f6c4048986cd43778266a58d3f6eecf7f154a340ff69c188151928e6c45f806`, artifact SHA `f2714ea64dc396ab5aac8d746edca9c623c1f31940a0087e5f85cb52aac2f223`, raw SHA `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` | No qualifying convertible observation | No | `convertible_instruments` | None observed | The retained parsed fact set has zero concepts containing `convert` | automatic mapping source admission and `valuation_preparation` capital bridge gate |

Both originals are USD filings available before the frozen cutoff, but absence
of a convertible concept does not prove issuer-wide absence. No zero or empty
convertible rule is registered for CVR. The stop condition is therefore met.

## Git cleanup receipt

The shared Git common directory had one temporary object and one stale worktree
`gc.log`. Both were moved without deletion to
`work/git-gc-quarantine-82a2a12/`, with SHA-256 recorded in its manifest. A
cruft repack used `git repack -ad --cruft --cruft-expiration=never`.

The post-cleanup receipt records `garbage: 0`, 17,610 unreachable objects both
before and after, unchanged 39-worktree inventory, and all worktree HEADs
available. No `git prune`, worktree removal, reset, checkout, or cleanup of the
Desktop checkout was performed.

## Commands

Commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-cvr-pretax-owner` unless a
different working directory is shown. The replay locator is local retained
evidence. No live filing fetch, full Service run, release, calculation,
workspace operation, or CI run was performed.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v42 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json /Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation/fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v42/tools/replay-scripts/candidate-replay.py
```

Exit 0. Candidate mapping replay.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v42 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json /Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation/fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v42/tools/replay-scripts/candidate-historical.py
```

Exit 0. Candidate historical replay.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v42 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json /Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation/fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v42/tools/replay-scripts/candidate-replay.py --official
```

Exit 0. Installed-loader mapping replay.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v42 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json /Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation/fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v42/tools/replay-scripts/candidate-historical.py --official
```

Exit 0. Installed-loader historical replay.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v42 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json /Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation/fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v42/tools/verify-v42.py
```

Exit 0. Candidate and installed-loader verification.

The focused owner tests ran from
`/Users/denniswong/.codex/worktrees/issue-500-cvr-pretax-owner/fundamental-service`
with the current worktree source on `PYTHONPATH` and the isolated pytest
environment from `issue-500-quarterly-map-operation`. The exact test module
list and exit status are recorded in `command-receipts.txt`.
