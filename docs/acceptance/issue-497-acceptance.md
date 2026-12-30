# Issue #497 financial health overview acceptance

Date: 2026-12-03. Scope: [#497](https://github.com/sosodennis/value-investment-agent/issues/497), delivered through [PR #580](https://github.com/sosodennis/value-investment-agent/pull/580). Parent #490 remains open. This record covers the application workspace; it does not reuse #496's service-only acceptance profile.

Tested implementation: `834d8a47258f6c057d500cc9210b48285ad2c312`, based on `f6db077ebda59f4228963d0ed539f7370a14ad39`. Later delivery commits may change acceptance metadata only. The [runtime manifest](issue-497-runtime.json) records exact commands, results, Compose projects, env-file paths and digests, ports, browser context, and image identities. Local private evidence is retained under `/Users/denniswong/.codex/issue-evidence/497/`.

## Reading outcome and design choice

The existing `/workspace` Fundamental pane shows all eleven published metrics in six groups. Readers can compare growth and operating profitability, distinguish CFO/net income from a margin, inspect CFO minus cash PP&E CapEx without calling it FCFF, and examine debt, liquidity, interest coverage, capital efficiency, SBC and share measures. Every supported value retains its exact Decimal text, actual period, formula, operands, publication identity and source. Missing inputs and unsupported frequencies remain explicit unavailable states.

The [pre-implementation comparison](https://github.com/sosodennis/value-investment-agent/blob/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/research/issue-497/README.md) used the same twelve real publications and fixed reading tasks for A, a complete grouped table, and B, a summary with collapsed detail. A was selected because the required tasks span the complete catalogue. Its tradeoff is more vertical reading and horizontal comparison in narrow panes. C researched score/checklist prerequisites without assigning a company score. InvestingPro, Simply Wall St and Piotroski references supplied design/method context, not financial inputs or permission to invent a scoring model. No health score, traffic-light rating, peer percentile or investment recommendation was added.

The UI reuses the statement reader, selected period, historical series, complete statements, semantic tokens and shared evidence inspector. Each historical chart has a complete table for the same supplied series. Existing valuation composition remains available. Display formatting distinguishes percentages, multiples and money without changing saved values.

## Frozen inputs and supported coverage

Before production work, [the fixed tasks and twelve result identities](https://github.com/sosodennis/value-investment-agent/issues/497#issuecomment-7373261425) pinned AAPL/MSFT, historical/current cutoffs, annual/quarter/TTM, 792 metric records, expected refusals and original-source locators. The initial complete freeze SHA-256 is `2507f69452ca04f0aae4dc67e378a9e6b741bde9d511d1c3f2c5262858a9394e`. Research data splitting and compacting proved metric equality rather than changing expectations.

Annual histories contain five periods, quarterly histories eight, and TTM histories five. Supplemental source coverage remains four reviewed SEC US-GAAP nonfinancial originals: Apple FY2023/FY2024 and Microsoft FY2023/FY2024. Apple FY2023 retains 371 days. Microsoft retains its June year end. Other annual periods have no implied supplemental coverage. Quarterly/TTM retain four supported metric families and seven annual-policy-only families; unavailable early growth comparisons remain incomparable. TTM current ratio uses the endpoint balance sheet. `supported_history_threshold=null` and `valuation_eligibility=not_evaluated` remain unchanged.

Core materializes an existing organization-scoped health publication while creating a normal authenticated saved statement artifact. It persists the complete payload and pinned frequency references. A health read failure cannot hide successful statements. Saved GET, reload and focus serve those bytes without source access or preparation. Explicit frequency selection reads pinned publications. Authentication, organization/thread ownership, schemas, payload integrity and result/binding validation remain enforced.

## Necessary findings and revised publication

[#578](https://github.com/sosodennis/value-investment-agent/issues/578) captured annual balance-sheet selection losing its matching health period and incomplete chart text alternatives. Production `8c480670` fixed both. Non-author reviewers rechecked the actual fixes, all twenty frozen annual balance endpoints matched uniquely, and live acceptance exercised period selection and complete history tables.

Final audit at `f2b3c68b` found [#581](https://github.com/sosodennis/value-investment-agent/issues/581): important nondisclosure operands had a period/reason but no refusal-specific original link. The initial code review and expert PASS did not establish that missing part of the user outcome. Their original verdicts remain preserved, followed by the gap assessment and explicit [revision decision](https://github.com/sosodennis/value-investment-agent/issues/497#issuecomment-7375838029).

The service now records a no-fact `health_source_review` only for explicitly reviewed absent targets. It names actual admitted originals, URL, primary hash, accession, availability, parser/taxonomy, concept, target dates, unit and mapping digest. It contains no invented value, context or numeric precision. Apple interest uses duration 2023-10-01 to 2024-09-28. Microsoft opening commercial paper uses instant 2022-06-30, rather than the later disclosed 2023-06-30 zero. Unreviewed mapping targets are unsupported. Registered-but-unparsed disclosures remain source failures.

An authorized publisher explicitly prepared twelve new immutable health results using an issue-owned APFS clone of retained content and the isolated PostgreSQL clone. No original was overwritten or acquired again, and no source/candidate/release preparation entered normal reading. Prepare/read/replay/repeat returned the same new result for each case. Independent comparison proved all 792 metric values, statuses, reasons, formulas, periods and source bindings unchanged. Evidence-dependent input/result IDs and policy implementation/mapping digests intentionally changed. Six ledger uses carry the two reviewed targets across four annual publications. Four revised annual fixtures extend the original twelve fixtures.

Old saved artifacts keep their original payloads and pinned frequency references after the new catalogue configuration is admitted. All twelve original and twelve revised artifacts remained byte-identical after a Core restart. The old artifacts were not retroactively given new evidence.

## Dedicated independent AI expert acceptance

The user explicitly replaced the human participant condition with a dedicated independent AI expert and appointed a `gpt-6.1-sol` subagent in this chat. [The issue records that role decision](https://github.com/sosodennis/value-investment-agent/issues/497#issuecomment-7375838029). Ordinary code review alone does not satisfy it. This acceptance is neither author self-testing nor a human usability study.

The non-author expert independently parsed 146 original SEC facts, including contexts, issuer, units, sign, scale and precision. It checked all eleven annual metrics for four annual cases: 42 exact values and two missing results. All four official filing URLs returned HTTP 200 during final configured-contact verification. Fresh online bytes differed from retained bytes; selected facts and contexts agreed, and both hashes were retained. An initial invented contact was rejected during parent review and repeated using existing private monitored configuration. The original attempt remains recorded.

The expert operated the authenticated workspace, completed the fixed growth/margin, cash conversion/FCF, risk/missing-input, frequency/endpoint and issuer/cutoff/edition/period/reload tasks, and independently checked twelve saved artifact identities. The separate #581 extension reopened the two exact retained originals and admission records, independently compared all 792 revised metric semantics, and operated both refusal → missing operand → reviewed original → public source-link chains. It confirmed that Microsoft investments-table commercial-paper assets cannot establish borrowing obligations.

The original expert report and the later #581 extension both record PASS within their stated scopes. SEC's browser popups displayed its automated-tool refusal; the URLs were correct, and independent official HTTP/retained-primary verification supplied the original-content checks. Do not claim successful browser rendering of the SEC filing. Task times are automated Playwright action windows following shared source research, not human comprehension or prompt-receipt-to-answer timings. A single AI expert does not establish population usability. Horizontal scrolling can move metric labels offscreen; no wrong-company/period interpretation was observed in these tasks.

## Engineering and actual workflow checks

The manifest preserves each execution identity instead of relabeling older runs as final-SHA tests. Relevant checks on the final implementation or unchanged inputs passed:

- Frontend lint, typecheck, 607 Vitest tests, production build and the existing 24-pair theme-contrast check. The initial build's security reminder remains recorded; the same command passed on retry without suppression. The deployed build used `BACKEND_INTERNAL_URL=http://backend:8000`.
- Service health and client boundary checks: 18 focused tests. The required hosted service gate runs the full service/PostgreSQL suite, lint, changed-file formatting/types and caller boundary checks. Core hosted contract suite includes 269 tests, including the new health reader, generated client, artifact API, ownership, graphs and saved-read guards. The existing real PostgreSQL statement-reader test remains selected in CI.
- Generated service/Core DTO and portable schema parity, Core public OpenAPI, generated frontend types and statement schema. The single DTO moved to shared for its genuine Fundamental and artifact consumers; no copy/alias remains. Architecture guard passed. All three project architecture skills were inspected and remain current; the graph/topology guidance needed no edit.
- Three actual authenticated Playwright cases: twelve formal artifacts and every displayed metric/state; selected evidence and reviewed-original navigation; period and annual/quarter/TTM controls; reload; 320/390/768/1440px; light/dark; Enter/Escape/close/focus return; complete chart alternatives; touch; controlled loading and saved-read 503 followed by real retry; anonymous 401 and wrong-thread 404. The expert separately operated the two required refusal-original chains. Six ledger witnesses were independently counted in the published payloads; the live test does not report a separate chain counter.
- Real pane resizing changed measured geometry, rather than relying on a successful drag command. API observations and owning-boundary tests found no hidden preparation/replay/source mutation in reading. The service-outage test stopped only #497 Fundamental, authenticated-read all twelve revised saved bytes and passed the actual all-publication workspace case before restoring readiness.
- Installed Core/Fundamental tracked files match Git `834d8a47`; deployed frontend files match its successful standalone build. The source proof includes packaged registry/resources, not only Python files or image labels.
- Both isolated PostgreSQL databases were dumped and restored into new disposable targets. All 30 app artifact identity/payload rows and 5,280 Fundamental artifact-reference rows matched their respective digests. Disposable restore targets were removed. Dumps, content clones, original evidence and named volumes are retained.

Initial failed attempts remain available: prototype large-file/style hooks, wrong evidence-close locator, missing preflight next-step and dirty tree, environment key-index CI failure, backend base-image syntax, initial expert contact, frontend build context and deployment proxy configuration. Each was corrected at its owner. No required expectation, source permission, test selection or security reminder was relaxed.

## Portable evidence and limitations

The [evidence release](https://github.com/sosodennis/value-investment-agent/releases/tag/issue-497-health-overview-v1) retains two separate assets. The release tag identifies the initial pre-merge snapshot; the revised asset and its inventory identify the later tested implementation explicitly.

| Asset | SHA-256 | Contents |
| --- | --- | --- |
| `issue497-health-overview-evidence.tar.gz` | `205ccc9a9efb497bc70c3e2b797d83d3572fe57b8b4ec62927cf9e6e2b35832e` | Original reviews/expert results, source checks and first runtime proofs. |
| `issue497-revised-acceptance-evidence.tar.gz` | `42f3502fdb2b3badcc0179b4fc2bd92ba614cf9fd0da9426b2f5a16e2653411b` | Gap assessment, exact-revision code review, expert extension, 792-record comparison, live logs, images/source equality, outage, restart and backup/restore. |

The revised asset was downloaded from GitHub and its archive digest and all 22 allowlisted payload hashes were independently checked by a script. Credentials, env contents, sessions/cookies, raw traces/screenshots, full SEC HTML and DB dumps remain local. Source HTML, trace files and original failed attempts have not been deleted.

[#579](https://github.com/sosodennis/value-investment-agent/issues/579) owns existing Next.js security advisories. The framework/lockfile are unchanged. Reachability assessment did not establish a new health-specific violation; the upgrade remains an explicit nonblocking foundation follow-up. No score model, whole-market coverage, future filing support, full quarterly original-source re-research, physical-device test or human usability result is claimed. #376, #350 and #339 remain deferred.

## Main delivery and resource retirement

At this acceptance commit, normal exact-head checks and the main merge are the remaining delivery actions. Do not interpret runtime verification as a completed main merge. The final issue/PR comment and release addendum record the observed merge SHA/tree, main checks and resource retirement after they happen.

Only #497-owned app/Fundamental Compose resources may be retired. Preserve the original checkout/WIP, the twenty protected containers, originals, backups, APFS content clone and named volumes. Clean branch/worktree retirement follows merge verification. A managed-worktree protection must be reported rather than bypassed. Only #490's T05 is updated; the epic stays open.
