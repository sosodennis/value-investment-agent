# Issue #583 evidence traversal acceptance

Date: 2026-12-03, Hong Kong. Scope: [#583](https://github.com/sosodennis/value-investment-agent/issues/583). Implementation `1634b9c5d9995d19e3db1bd703225766848860f0`, based on fresh `origin/main` at `b430659e753886f3d806d2930ba8ca007cb138d7`. Later acceptance commits contain metadata only. The [runtime tuple](issue-583-runtime.json) retains exact commands, execution revisions, exit codes, publication identities, and the complete expected and completed sets. Private evidence is under `/Users/denniswong/.codex/issue-evidence/583/`.

## Coverage outcome

The previous live loop derived its population from the projection, skipped an absent operand, period or parent, and selected only the first metric using an input. A failed projection could reduce coverage without failing the suite. Microsoft FY2022 commercial paper is used by both ROIC and net debt. The old first-parent traversal omitted the net-debt relation in each cutoff.

The test now freezes the complete twelve-case cohort before login or UI traversal. It loads each retained formal artifact beside the sample summary, checks its SHA-256 and publication ID, and derives required relations from the published metric `input_ids`, input evidence and every reviewed original. The live saved artifact must match the frozen bytes and health payload. Projection or DOM changes cannot shrink that expectation.

Chain equality uses the sample, publication result ID, metric ID, metric period ID, input ID, reviewed-original artifact ID and original-reference content hash. The resolver requires unique formal projection identities and each relationship. It fails with the missing chain identity instead of skipping. A completion is recorded only after the real metric, missing operand, reviewed original and correct source link are verified. Per-case and final reports compare exact identities, including unexpected and duplicate completions. The helper remains in `frontend/test-support/`; normal Vitest CI includes its tests.

There are six distinct input witnesses and eight metric-to-input-to-original relations across four annual publications. These cover two missing-disclosure categories, not eight independent financial missing-data cases. Apple contributes one annual relation per cutoff. Microsoft contributes three per cutoff because FY2022 commercial paper has two parent metrics. The other eight quarterly and TTM populations are independently fixed as empty.

| Case | Frequency | Fixed publication result ID | Expected / completed |
| --- | --- | --- | --- |
| aapl-current | annual | `c2a2a6a5b125aa2922d460b0af12ed3f4262d7be492fb7b12587f9924b4088f4` | 1 / 1 |
| aapl-current | quarter | `3e7b330595c7931a3fecf584f912202c331940a6944a45bd60bf1a5d54b499d7` | 0 / 0 |
| aapl-current | ttm | `411f5e80ee4522b33865687c8dfbd5108b70f7eccc245864b65bd5477742a894` | 0 / 0 |
| aapl-historical | annual | `575c3baaf9d23288b5dfe6eb1f743b0676370bf1c7cb7bd0a4282e03c042e53e` | 1 / 1 |
| aapl-historical | quarter | `a6a6b240967d47a1168557717485ea979420a02f7e5e4233943caa4df82cef72` | 0 / 0 |
| aapl-historical | ttm | `987081de86a698975a7e47eb3b28c1b21d341a52caeaf17b4108351cf6c2aabd` | 0 / 0 |
| msft-current | annual | `d7118a2fd1073bace7747cd0b9dbd941c9dd0de0d58e6ca9fb14868fee16bff6` | 3 / 3 |
| msft-current | quarter | `46dd8ae70873658eb30f626cde4e3119c0f98bcf006ee354bda4259a484fd39a` | 0 / 0 |
| msft-current | ttm | `bc5a8dac425b227c8fd1bd643b465bf24a281716b0a3a6ae19daec3b8de8464a` | 0 / 0 |
| msft-historical | annual | `8ea3564dbf285d148a185101c626bc1882e2ae757f6c91ec2c8a8c22e0a3697d` | 3 / 3 |
| msft-historical | quarter | `55b4a993eeb6ee33b144485a23469d16c379d79ac7faf532859ee912e6b5fe30` | 0 / 0 |
| msft-historical | ttm | `7e65aba72c3c18e1bb4d5293d09e864dd8cbaecb12aff03262a76675a17028da` | 0 / 0 |

The final exact sets are 8 expected, 8 completed, 0 missing, 0 unexpected and 0 duplicate identities. All 792 metric records across twelve formal saved artifacts retain their states and source selection. `live-1634b9c5/.../expected-review-chains.json`, `all-publications.json` and `review-chain-coverage.json` contain the complete relations. The runtime tuple embeds those identities so they survive local runtime retirement.

## Negative controls

The initial legacy-first-parent reproduction failed with an actual six-versus-eight relation diff. Its two missing entries were `msft-current / net_debt_ex_leases / commercial_paper / 2022-06-30` and `msft-historical / net_debt_ex_leases / commercial_paper / 2022-06-30`. The reproduction and full red output remain in `legacy-first-parent.ts` and `red-legacy-relations.log` outside Git.

Twelve committed focused tests pass. They cover complete relations, exact missing and substituted identities, expected empty populations, incorrectly cleared nonempty traversal, missing operand, parent, period, dates, original link and original, duplicate completions, and multiple originals for a shared input. The repository's `frontend-lint-type-test` job executes `npm run test -- --run`, which includes `test-support/health-evidence-coverage.test.ts`.

Four additional deliberate failure probes exited 1. They reported exactly one missing completed relation, one missing projected operand, one missing parent and three missing relations after clearing a nonempty completion. The resolver errors named `projected operand (found 0)` and `parent metric (found 0)`, with the complete sample/publication/metric/period/input/original identity. The set errors contained the exact missing identities and no unexpected identities. These were predicted coverage disagreements, not timeouts, schema failures or unrelated crashes. `negative-probes.test.ts`, `negative-probes.log` and `negative-controls.json` retain the commands and payloads. The temporary probe was removed before preflight. The committed tests preserve these controls as expected failures in ordinary CI.

## Restored workspace and terminal evidence

Only issue583 Compose projects, named volumes, databases and an APFS content clone were created. The original497 app and Fundamental dump hashes match their retained backup/restore proof. Restored 30 app artifact rows and 5,280 Fundamental artifact references match the original identity/payload digests. All 5,512 retained content files, totaling 4,233,930,425 bytes, matched the original and copied hashes. Sources, old backups, old volumes and the twenty existing containers were preserved.

The first startup exposed the global-role omission in `pg_dump`. The original SELECT-only service role was restored from its existing private configuration and exact backup ACL. The dormant writer role has NOLOGIN. The service reader has no write grants and no superuser, role-creation, database-creation, replication or bypass-RLS privileges. Initial failure logs remain separate. No source acquisition, candidate preparation, release preparation, health calculation, replay or publication operation was needed.

Preflight passed for the application and Fundamental tuple. Backend port 24800, frontend port 24801 and Fundamental port 24810 were derived from current bindings. All six required containers were healthy. 847 Core and 307 Fundamental installed tracked files matched Git. The exact previously verified frontend image was reused with its original 834d8a47 build identity because production source, public assets, config, lockfiles and contracts are unchanged. Its packaged Next rewrite connects from the server to `http://backend:8000` inside this issue's application network. No fresh production-build or financial-source execution is claimed.

The authenticated Playwright suite passed all three tests at implementation 1634b9c5. It exercised twelve saved routes, all required annual review chains, actual period selection, quarterly/TTM/annual navigation, reload, viewports of 320, 390, 768 and 1440 pixels layouts, light/dark themes, keyboard/focus return, charts, actual pane resizing, touch, controlled loading, saved-read 503 and retry, wrong-thread 404 and anonymous 401. The pane narrowed from 645.671875 to 454.3125 pixels. Browser observations recorded no unexpected mutation; retry used reads only.

Every required refusal retained its missing-input state. The test checked actual target dates and concept, original-reference payload, accession/source hash, publication/artifact identities and exact source href. The original remains a reviewed absence, with no numeric fact asserted. Apple targets duration 2023-10-01 through 2024-09-28; Microsoft commercial paper targets instant 2022-06-30. No frontend financial formula was added. External SEC pages were not opened in this run. Correct href and published original identity are established; successful external-browser rendering or renewed independent financial research is not claimed. Historical #497 SEC automation refusals remain under that record's scope.

The first live attempt at 307bf6a5 stopped before UI because quarterly/TTM checked-in fixtures identify older publications than the revised saved artifacts. The corrected loader uses the twelve original revised API snapshots, each checked against the original summary's fixed artifact hash. No snapshot bytes, metric expectations or publication IDs changed. The first failure remains in `live-307bf6a5.log`; the final three-case run is `live-1634b9c5.log`.

## Checks and review scope

Frontend lint and typecheck passed after the final loader change. The complete frontend suite passed 619 tests in 71 files. The helper and unit inputs are unchanged after that run; only Vitest-excluded E2E loading changed. Independent focused checks passed on the final implementation. The runtime tuple preserves each original execution revision rather than relabeling reused evidence. Documentation checks passed 20 tests and checked 88 local references with no errors. Whitespace checks passed. Actual required hosted PR statuses must pass on the final head before merge.

Non-author `/root/independent_review`, `gpt-6.1-sol`, independently inspected the actual diff and all twelve raw snapshots, confirmed the eight relations and eight empty populations, and ran all twelve focused controls. It also independently matched every copied snapshot and summary pin to original #497 bytes. The final review independently joined all twelve raw snapshots to per-case and global live records. It confirmed eight exact completed identities, six unique witnesses, eight empty populations and the four intended negative failure payloads. Its rerunnable `reviewer/check-live-join.py` and final review are retained with the private evidence. Code review and record inspection are distinct from an independent browser operation or financial original-content verification.

The change affects tests and acceptance metadata only. Production build, Core/service suites and new original acquisition are not required by this changed-input map. Prior production financial/source results retain their original497 identities. No health score, rating, financial method, service contract, agent boundary or global gate changed. #497 stays closed and #490 stays open.

## Delivery and retirement

Normal protected PR/main delivery, main tree/check verification, #583 closure and issue-owned cleanup remain pending at this record revision. The final issue/PR comment records the observed merge SHA and cleanup after they occur. Cleanup must preserve source backups/content and other resources. If managed primary-checkout protection prevents removal, retain its clean state and report the restriction.
