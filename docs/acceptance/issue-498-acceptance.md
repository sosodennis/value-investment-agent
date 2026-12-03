# Issue #498 — reading, statement trends and evidence navigation

Date: 2026-12-03. [Issue #498](https://github.com/sosodennis/value-investment-agent/issues/498), [PR #569](https://github.com/sosodennis/value-investment-agent/pull/569), blocker [#568](https://github.com/sosodennis/value-investment-agent/issues/568). This delivers T06 of #490; the epic remains open.

## Verified outcome

The workspace shows selected evidence first. Browse all evidence starts collapsed and supports text search and owner-declared fact, assumption, node and scenario categories. Search includes original/display values, accession, formula, source and period. A filtered-out selection stays visible with an explanation; an empty search differs from an empty artifact. Selection and browsing reset with the saved result scope.

The three statement tables retain their values and missing entries. Annual, quarterly and TTM reports show compact Revenue, Operating income, Net income and Operating cash flow histories. Every row has a separate **View trend** action. A value or chart point opens the same period's original evidence. Separate dots preserve missing gaps and avoid asserting comparable continuity. Supplied annual comparability limitations remain visible. TTM balance-sheet and cash-boundary values retain their supplied instants.

The first forecast point displays service-provided included/full-period days directly. Full annual Revenue/FCFF and included/discounted future FCFF have distinct labels. Missing timeline coverage is explicit. The frontend adds no financial aggregation or period arithmetic. Navigation reads saved published results through existing authenticated boundaries.

## Commit and runtime

- Tested implementation: `f77690c16e5c30980fee7d11c4bbf4aacc5c2d9a`, branch `codex/issue-498-evidence-navigation`, base `6fdf6bff0b142d492d4214083e3744ffd5f45636`.
- [Canonical runtime tuple](issue-498-runtime.json) records both isolated applications, shared Fundamental dependencies, exact ordered Compose files, env-file paths/digests, ports and browser contexts.
- Frontend image: `sha256:3a2abfc2e51ecdbbe3d63b75252857d18759cd9422cb143bb76e2658ee150490`, built and labeled from `7f36f7e94edaf5ecb56f6691ea99ad936be78286`. Only the live E2E file changed afterward. Production source, configuration and lockfile are unchanged; the source-tree equality and image label were read back.
- Statements: `http://127.0.0.1:24401`, backend `24400`, Compose `value-investment-agent-498-statements`. Valuation: `http://127.0.0.1:24501`, backend `24500`, Compose `value-investment-agent-498-valuation`.
- Frontend, backend, PostgreSQL and Redis were healthy in both issue-owned stacks. Native exact-commit preflight passed for each application and its recorded Fundamental dependency. These are published-result serving checks; SEC acquisition/release readiness was not rerun.

Evidence is retained locally in `/Users/denniswong/.codex/issue-evidence/498/`: command logs, `evidence-index.json`, immutable source dumps, pre-implementation sample matrix, screenshots, image/source proof and independent review. Credentials, session state and screenshots are excluded from this commit and GitHub comments.

## Fixed samples and observed behavior

The [original sample decision](https://github.com/sosodennis/value-investment-agent/issues/498#issuecomment-7364503571) and [statement-chart supplement](https://github.com/sosodennis/value-investment-agent/issues/498#issuecomment-7365085356) preceded their respective implementations. Full envelope SHA-256 values and edition identities are recorded in the tuple.

| Sample | Identity and observations |
| --- | --- |
| Dated valuation | MSFT artifact `bf61ebee-dde6-41ce-ae19-7ceb9e176862`, thread `thread_a7ae7b38-780e-4ca2-9aa9-07710782be7e`, run `65221f25-554e-4ddf-b825-5a4ba13e437e`. First forecast 2027E: full period 2026-07-01 to 2027-06-30, included from 2026-11-24, **219/365 days**. Next period retains **366/366**. Original calculation values, formulas and scenario categories were checked. |
| Coverage unavailable | Legacy artifact `bb6147b4-341c-4cae-a904-c69b18b5207f`, thread `thread_7a3a4b05-00cb-4d0c-9525-4124a2f46a79`, run `cb0bd42e-4580-4671-8513-d7cdfa4c2aaf`. Year 1–5 remain, with explicit service coverage unavailable and no inserted 219/365. |
| Annual statements | MSFT edition `msft-current-a886f9bd`, artifact `f2376db5-01c6-463a-8f7d-96f78b1410dc`, thread `thread_b66290c7-7141-5601-986b-b595f46d038c`. Every point in all four key histories matches the saved table's original value and period. FY2022 revenue is `198270000000`. Source accession `0000950170-24-087843` and official SEC URL remain inspectable. |
| Quarterly statements | Same MSFT edition, original artifact `2a1aeb39-39b1-457d-8b35-15e16a136022`, thread `thread_804ddcb3-cbf8-555e-91eb-e8f70a12e67a`. Actual frequency switching creates a saved read of the same pinned edition. Every key chart point matches its published node. First Revenue `69632000000`, 2024-10-01 to 2024-12-31, 92 days. |
| TTM statements | Same MSFT edition, original artifact `9b9fcc1f-1d7d-424f-a903-f42ed425ac6d`, thread `thread_f3679a66-7b4b-5ecd-9164-9809d049b935`. Every key point matches its published node. First Revenue `293812000000`; on-demand Total assets is **`636351000000`, As of 2025-09-30**. Reported-source lineage reaches 10-Q accession `0001193125-25-256321`, raw `636,351`, scale 6. |
| Real missing | Apple edition `aapl-current-fc869fb6`, artifact `f8115d3c-a75e-483d-8a57-efa3a3f55192`, thread `thread_8eaeecd2-dd5f-59a7-8a28-520f12b42770`. FX remains unavailable with its recorded reasons. Its on-demand trend has no points or invented zero. |

Annual, quarter and TTM on-demand Financing cash flow was checked against the real signed negative values. Unit controls additionally cover zero, a missing middle period, all-missing, missing requested metrics, conflicts, exact decimal preservation and the annual `limited / ANNUAL_DURATION_DIFFERENT` case. Those controls remain identified as contract/synthetic tests.

## Commands and acceptance results

All commands below exited 0. Full arguments and original commit identities are in the runtime tuple.

| Check | Result |
| --- | --- |
| `cd frontend && npm run lint` | Passed at tested implementation. |
| `cd frontend && npm run typecheck` | Passed at tested implementation. |
| `cd frontend && npm run test -- --run` | 69 files / 600 tests passed at `7f36f7e9`. The subsequent change touches only live E2E code, which Vitest excludes. |
| `cd frontend && npm run check:contrast` | All 24 light/dark token pairs passed. Tokens and chart colors are unchanged since this run. |
| Production Docker build / `npm run build` | Passed at `7f36f7e9`; image and unchanged production inputs verified as above. |
| `ACCEPTANCE_MANIFEST=…/runtime/statements-manifest.json scripts/acceptance_preflight.sh` | Passed, exact implementation, clean worktree, Compose/ports/health/readiness. |
| `ACCEPTANCE_MANIFEST=…/runtime/valuation-manifest.json scripts/acceptance_preflight.sh` | Passed with the separate valuation tuple. |
| `EVIDENCE_NAVIGATION_LIVE=1 … npm run test:e2e -- --config e2e/fundamental-report-live.config.ts e2e/evidence-navigation.live.spec.ts` | **4 passed** at `f77690c1`. Authenticated published artifacts; no fabricated success payloads. |
| `git diff --check` | Passed. |

The four live cases establish:

1. Forecast coverage, exact values, formula search, categories, selected-outside-filter state, clear/focus, responsive layout, saved reload, touch and legacy missing coverage.
2. Annual → quarterly → TTM switching, every key chart point's original value/period, negative on-demand cash flow, asset instants, filter reset, saved reload, Apple missing and all-missing trend.
3. Statement chart and separate row-trend controls at **320, 390, 768 and 1440px**; amount wrapping, close/title geometry and restored chart-point focus. Native separator keyboard resizing must measurably reduce report width before narrow-pane assertions. Local screenshots also cover the final dark theme.
4. Actual anonymous 401 and wrong-thread refusal; explicitly injected saved-load 503 with retry and no old values, chart or selected evidence.

Browser requests were observed. Display/focus/search/chart/selection/reload produce reads; the expected frequency/edition operation uses the published statements/read endpoint. No source, parser, candidate or release request was introduced. The unchanged published-serving owner and normal payload parsers continue to enforce access and integrity.

## Non-author review

Both reviewers used **gpt-6.1-sol** and authored no product changes.

- `how_evidence`: code-review PASS at `fca11aca`; 65 focused tests passed. Incremental review PASS at `7f36f7e9` and final applicability PASS at exact `f77690c1`. Reviewed value/period ownership, scopes, missing states, TTM instants, coverage and test gates. Its original #568 finding was fixed and rechecked with real adapters.
- `behavior_review`: independently drove authenticated company/edition selection, accession/formula search, keyboard categories, selected-first and empty-search behavior, TTM asset lineage, saved reload, responsive layouts and touch/focus. Final-image desktop/mobile recheck passed. Full observations, commands, artifact IDs and limits are retained in `independent/review.md`.

The independent reviewer used the actual catalog's newer Apple current edition `aapl-current-3b78c8f5` for the picker path and historical cutoff 2024-11-02. This supplements the frozen saved-artifact checks; it does not relabel the original Apple sample. The author automation supplies exhaustive key-point, quarterly-control, error and legacy-coverage coverage that this focused independent review did not repeat.

## Findings, retained failures and limits

- **#568:** formal mixed inventories combine generic summaries with canonical evidence. Optional provenance partitioning incorrectly hid same-artifact results after selecting a summary. Browsing is now bounded by immutable artifact identity; complete metadata still validates selection and resets scope. The real-adapter regression and independent re-review pass. The linked issue remains open until this PR reaches main.
- Earlier live test attempts are retained in `e2e-initial.log`, `e2e-baseline.log` and `e2e-charts.log`. They exposed incorrect test locators: inventory nesting, modal-hidden background, substring `0 of` matching `10 of`, and the actual shorter FX label. Product expectations were preserved.
- The strengthened resize assertion in `e2e-delivery.log` rejected an offscreen mouse drag that had left the pane unchanged. That attempt does **not** prove narrow-pane acceptance. Final `e2e-complete.log` uses the native keyboard resize action and requires actual width reduction.
- Docker disk exhaustion affected only newly created #498 PostgreSQL copies. Before reset, source dumps were hashed and their restore directories checked. Only the recorded disposable #498 volumes and three newly generated build-cache records were removed; databases were restored into bounded tmpfs. Original services/dumps remain. Twenty protected containers' identities, images, start times and running states were unchanged before delivery; source dump digests were unchanged.
- Touch uses Chromium emulation. Physical-device testing was not performed. This change verifies saved published-result presentation, not new source acquisition, calculation, preparation or release publication. Existing main-line statement coverage and quality limits remain visible.

After normal merge, record the merge SHA, main verification and actual cleanup in #498, close #568 through the same PR, and update only #490's T06 status. Retire the two #498 Compose projects, branch and managed worktree after preserving acceptance evidence and database recovery copies. Shared dependencies, other WIP and original backups remain outside that cleanup.
