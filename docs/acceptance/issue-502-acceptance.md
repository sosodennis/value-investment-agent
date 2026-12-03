# Issue502 segment and business-driver acceptance

The Fundamental statement workspace now attaches reviewed annual segment analysis to saved, authenticated organization-scoped reports. Users can inspect revenue, issuer-defined operating income, shares/margins/reconciliation, attributed business explanations, risks and research judgments through the existing evidence inspector. Every available number retains its original fact identity, definition, dates, source and full-precision Decimal value.

Implementation: `188d62ad9eb7d76db0ed5810a9d8cbfe76f3ba28`. Earlier product candidate `1dddc3ae` was independently reviewed; `f2828e9d` and `c39dae9c` narrowed Apple wording to its pinned citation, and188d62ad adds configuration documentation. Later delivery commits change acceptance metadata only. The [runtime manifest](issue-502-runtime.json) records original execution identities, inputs, commands, images and checks. [PR594](https://github.com/sosodennis/value-investment-agent/pull/594) tracks final-head CI and normal delivery. [Evidence archive](https://github.com/sosodennis/value-investment-agent/releases/tag/issue-502-segments-drivers-v1) retains raw outputs and failures; private env, credentials and DB backups remain local.

## Bounded coverage

| Scope | Verified behavior |
| --- | --- |
| Apple FY2023/FY2024 | Five geographically managed reportable segments, Services product/service revenue, corporate/R&D adjustments, complete-set reconciliation and attributed drivers/risks. FY2023 has371 days and FY2024 has364: no direct or normalized YoY growth is supplied. |
| Microsoft FY2023/FY2024 | Three business reportable segments, Server products/cloud services product revenue, same-disclosure company comparatives, segment growth/margins and attributed consumption narrative. Product category is not standalone Azure revenue. |
| Original versions and definitions | FY2023 originals remain separate from FY2024 company comparative columns. Matching axis/member names cannot bridge original definitions. Basic subscriber addition to Microsoft365 Consumer supplies the concrete definition-change refusal; the generic recast statement does not prove segment reclassification. |
| Missing and unsupported | Retention, ARR and unit economics have bounded absence reviews and no number. Quarterly/TTM and other annual editions retain statements/health and display explicit segment coverage limits. `supported_history_threshold=null`. |

Source/expected scope was frozen before product changes in [the issue decision](https://github.com/sosodennis/value-investment-agent/issues/502#issuecomment-7386986047) and committed fixture SHA256 `d137f1a48bcc53481e0d3ad12a050c369b72659e2c9e7babd5adb71653dfd92e`. There are75 required numeric witness identities,10 narrative locators,20 bounded absence searches,2 SIC identities and47 independently calculated expectations. No sample was dropped after a failure.

## Original acceptance criteria

| Criterion | Implementation and evidence |
| --- | --- |
| SEC originals/dimensions and valid source use; no fabricated trend | Service mapping requires original QName/context/entity/unit/scale/dimensions, admission identity and source hashes. Independent source/payload tools verify all75 identities. Original/recast versions,52/53-week periods, definition changes and incomplete adjustments have explicit refusal states. SEC is sufficient; no IR provider, Twelve Data or paid-source entitlement added. |
| Appropriate KPI; no invented retention/ARR/unit economics | Services and cloud product/service measures keep separate scope. All six issuer/KPI missing chains were operated through bounded original review; no proxy/zero. Missing registered parser facts fail as source defects. |
| Facts, calculations and judgments separate and cited in time | Service owns Decimal formulas and result contracts. Core authenticates/pins artifacts; UI has separate sections and inspector chains. Four claims per issuer retain period, historical evidence cutoff, retrospective author time and limitations.75 numeric and16 judgment/missing/refusal chains independently operated. |
| Permitted industry classification | SEC SIC3571/7372 retained with original evidence; no proprietary GICS assumption. |
| Cohort/coverage and expected outcomes fixed beforehand | Source-freeze commit predates implementation. Original raw oracle negative controls fail on missing/wrong-identity/wrong-context/arithmetic changes. The temporary independent-checker aggregate error was invalidated and repaired with per-file results plus explicit issuer-set enforcement; preserved real408 control fails. |
| Matching tests, independent review and formal workspace verification | Hosted implementation CI:6792 Service tests passed/863 environment skips; typed boundary/lint/types, Core contracts,625 frontend tests and production Docker build passed. Actual login to issue496;12 statement/health paths and two segment attachments verified. Main and non-author browser checks cover numbers, chains, refusals, reload and four widths. Seven Core auth/ownership/corrupt-selection refusals; optional Service corruption preserves exact published health/statements. Actual DB restore/restart, Service outage and missing original files preserve saved payloads. |
| Main delivery and owned-resource retirement | Acceptance is complete for the recorded implementation. PR final-head checks, merge/main identity, closure/parent update and actual mount/backup cleanup evidence are recorded in the linked issue/PR after delivery; this report does not predeclare those steps complete. |

## Runtime and review qualifications

The isolated application project is `value-investment-agent-502-app` (backend25020/frontend25021); Fundamental is `value-investment-agent-502-fundamental` (Service25030). Both databases and all writable content belong to502. Actual installed source equality covers848 Core files,312 Service files and1467 frontend packaged files. The frontend build used `BACKEND_INTERNAL_URL=http://backend:8000`; its source inputs are unchanged from the retained original build.

Non-author reviewer: requested `gpt-6.1-sol`, agent `implementation_review`. Reviews identify exact source SHAs and distinguish independently executed source/Decimal/browser checks from author-executed raw recovery/negative/isolation results inspected afterward. The citation P3 is resolved and no blocking finding remains. The design arena was not counted as final implementation review.

The original local full-suite contender failure, first packaging failure, startup/preflight failures, operation timeout, harness mismatches and invalid independent aggregate report remain preserved. Hosted final implementation full Service suite passed; no failure was hidden or treated as a successful product test. Explicit publication uses a recorded120s operation configuration; ordinary reads do not prepare/replay/capture/revalidate.

[Blocker593](https://github.com/sosodennis/value-investment-agent/issues/593) records the observed copied external-volume first start. No restore or product SQL writes occurred there. The owning pre-start guard now refuses that declaration. Independent raw SQL comparison supports identical retained logical data (28 tables/15902 rows); physical PostgreSQL/WAL identity was not established. Current actual mounts and configured least-privilege runtime role were checked. The blocker remains open until the fix merges and delivery is verified.

Both original source links were actually clicked from the inspector; SEC rejected automated browser access. Original bytes, hashes, fact identities and source locators were checked independently in retained content. This is not a new EFM/DQC admission run. Whole-market coverage, all KPI disclosure, quarterly segment coverage, human analyst usability and investment/valuation eligibility are not established. Deferred339/350/376, quotes, peers and new valuation models remain outside this change.
