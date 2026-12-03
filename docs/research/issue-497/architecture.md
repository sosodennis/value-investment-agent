# Issue #497 architecture grounding

Source checkout: `/Users/denniswong/.codex/worktrees/issue-497-health-overview/value-investment-agent`, base `f6db077e`. This is architecture grounding, not an implementation or verification claim.

## Overview

The Financial Health overview should present Fundamental Service’s published diagnostic metrics and their retained evidence in the workspace. The service already owns formulas, applicability, source selection, Decimal arithmetic, publication and immutable reads. Core owns authenticated access, thread/artifact ownership, transport validation and persistence. Frontend owns decoding, presentation and evidence selection. No health score or valuation approval can be inferred: the result explicitly carries `valuation_eligibility=not_evaluated`.

The current connection ends at Core’s typed `read_health_metrics` client. There is no Core public health route/use case, persisted health artifact contract, generated public frontend health contract, parser or health view model. Existing valuation preparation `historicalMetrics` is a different service result and cannot substitute for published health.

## How the current pieces work

1. An authorized publisher explicitly prepares health from an existing statement manifest, exact scope, cutoff and frequency. `/v1/data/health-metrics/prepare` derives organization from the signed internal principal; the application requires existing release-publisher authorization. The caller supplies no amounts, raw facts, source URLs or mapping choices. The service reads admitted statements/originals and persists an operand bundle and result.
2. `/v1/data/health-metrics` receives a saved result ID and full binding. The organization-namespaced read checks the publication’s status/bytes/schema/result identity/binding. It does not discover publications, rerun preparation, reopen sources or validate against the currently installed policy. There is no list/discovery operation. Missing, withdrawn or corrupt results remain named errors.
3. Core’s existing client sends authenticated principal, correlation and deadline, decodes the generated health DTO, verifies result integrity and requires exact requested result/binding equality. It has no prepare operation today.
4. The standalone statement reader delivered in #498 is the nearest established owner pattern: resolve a statement edition, claim or verify the authenticated user’s organization/thread, obtain an immutable statement projection, save a thread artifact, return a saved artifact reference. It remains the statement-source owner; health must not silently replace its source selection or make a saved statement read recalculate health.
5. Saved artifact GET authorizes organization, thread ownership and run references before payload access. It serves saved bytes without upstream financial revalidation. The new health path must retain this property.
6. Workspace evidence is selected-first: details precede the browsable inventory, selected evidence is scoped by artifact/publication context, and filtered-out selected evidence remains visible. Existing workspace uses a right-hand inspector at 1440px and above and a mobile sheet below that. Health evidence should enter this model with stable identities rather than a parallel inspector.

## Where things live

Paths are relative to the checkout root.

| Responsibility | Evidence |
| --- | --- |
| Explicit preparation/read HTTP boundary | `fundamental-service/src/fundamental_service/app.py:752` and `:779` |
| Publisher authorization and source preparation | `fundamental-service/src/fundamental_service/application/service.py:1402` |
| Separate persisted operand/result artifacts | `fundamental-service/src/fundamental_service/health_publications.py:126` |
| Source-independent org-scoped saved read | `fundamental-service/src/fundamental_service/health_publications.py:162` |
| Service-owned metric catalogue/calculation | `fundamental-service/src/fundamental_service/health_metrics.py:35` |
| Core typed client and binding check | `finance-agent-core/src/agents/fundamental/infrastructure/fundamental_service_client.py:411` |
| Full result identity/evidence DTO | `finance-agent-core/src/agents/fundamental/interface/health_metric_contracts.py:123`, `:282`, `:384` |
| Existing standalone statement persistence use case | `finance-agent-core/src/agents/fundamental/application/statement_reader.py:82`, `:151` |
| Principal-derived public statement boundary | `finance-agent-core/src/agents/fundamental/composition/statement_routes.py:53` |
| Saved GET ownership/access boundary | `finance-agent-core/src/artifacts/interface/routes.py:23` |
| Current artifact payload, lacks health | `finance-agent-core/src/shared/artifacts/artifact_data_models.py:22` |
| Current frontend artifact parser | `frontend/src/types/agents/artifact-parsers.ts:3469` |
| Current valuation-only report variants | `frontend/src/features/workspace/outputs/fundamental-analysis/fundamental-report-model.ts:113` |
| Legacy preparation historical metrics | `frontend/src/features/workspace/outputs/fundamental-analysis/fundamental-report-model.ts:345` |
| Inspector selected-first/details and scope identity | `frontend/src/features/workspace/workspace-evidence-inspector.tsx:141`, `:158`, `:171` |
| Responsive inspector integration | `frontend/src/features/workspace/workspace-page.tsx:238`, `:299` |
| Existing money-specific chart contract | `frontend/src/features/workspace/outputs/fundamental-analysis/fundamental-report-series.ts:7`, `valuation-series.tsx:18` |

## Gotchas

- Full identity is result ID plus source kind, manifest digest, source-result digest, scope, cutoff and frequency. Ticker, year or edition alone is insufficient. There is no existing service discovery API from which a workspace can ask for “latest health”; result selection must have an explicit owner.
- Preparation has stronger authorization than reads. A normal workspace user cannot be assumed to have publisher permission. A read failure cannot authorize a hidden prepare fallback.
- Four catalogue metrics support annual/quarter/TTM: revenue YoY growth, operating margin, CFO/net income and current ratio. Seven are annual-only: CFO less cash capex, diagnostic ROIC, SBC cash-flow addback/revenue, period-end common share YoY, diluted weighted-average share YoY, net debt excluding leases and EBIT/gross interest. Quarterly/TTM display must retain the supplied explicit unavailable/applicability outcome for the remaining metrics.
- Ratios are decimal fractions or multiples, while two metrics are currency amounts. `SeriesChart` currently accepts a currency-only `ReportSeries`, formats every value as money, and labels the axis “currency billions” (`valuation-series.tsx:29–32`). It cannot accept health ratios unchanged. Presentation semantics must be explicit before choosing to extend it or build an owning health chart.
- Keep exact decimal text for display/evidence; use a separate finite coordinate for charts. Core rejects numeric JSON amounts and non-finite values; converting to floats during persistence would violate the boundary (`health_metric_contracts.py:291–309`).
- Available and unavailable metrics are discriminated variants. Preserve refusal reason codes and required inputs; never convert absent operands to zero or connect trend points across refused observations without an explicit presentation decision.
- Preserve expression, input IDs, operand ledger, policy identity, source references and complete fiscal observation/node graph. Shared agent `TraceableField` is not the Fundamental Service provenance model (`finance-agent-core/src/shared/artifacts/README.md`, traceable-values section).
- Point-in-time cutoffs, comparison period IDs, fiscal periods and share-role distinctions belong to the supplied service result. Frontend must not rederive them from labels or substitute later cover-page shares.

## Owner decisions needed before implementation

1. Define how the workspace selects an existing published health identity for a statement edition/frequency, and where that selection is persisted. The service currently offers exact reads only; do not assume an unimplemented catalogue or latest-result lookup.
2. Decide the authorized preparation lifecycle: who invokes the existing publisher-only command and how its output becomes available to workspace reads. Preserve explicit preparation versus saved-serving semantics.
3. Define the Core-owned saved artifact/public API contract and its association with the standalone statement artifact, authenticated thread and optional run. Update owning schemas, public OpenAPI/generated frontend types, parsers and fixtures together.
4. Define the frontend health model’s metric unit/display semantics, unavailable states, trend comparability and evidence identity. Reuse the workspace inspector flow while keeping health separate from valuation preparation history.

## Evidence and verification anchors

Real #496 post-restart full HTTP payloads are available under `/Users/denniswong/.codex/issue-evidence/496/saved-after-restart/` for AAPL/MSFT, historical/current annual/quarter/TTM, plus missing/auth/org-denied cases. `/Users/denniswong/.codex/issue-evidence/496/public-evidence/published-result-summary.json` records publication identities, source bindings and policy. These are source evidence for realistic contract/UI fixtures, not proof that #497 works. The summary records reuse of unchanged service source/resource trees and post-restart Core reads.

Existing meaningful coverage: `fundamental-service/tests/test_health_metrics.py:322` precision/context stability, `:340` idempotent org-scoped source-independent reads, `:409` signed HTTP without prepare/source factory; `scripts/tests/test_health_client_boundary.py:22` real service HTTP to typed Core client and wrong-binding rejection; `finance-agent-core/tests/test_fiscal_artifact_current_read.py:107`, `:130`, `:150` cheap saved GET and ownership-before-payload controls. No tests or Docker were run for this grounding.

For #497 acceptance, the user allows a user-arranged dedicated AI expert to independently search and verify financial facts/formulas. Ordinary code/model review alone still does not satisfy independent financial verification. Keep that acceptance evidence distinct from schema tests, frontend rendering and existing #496 publication evidence.

# #497 arena judgment

Read all six files in `/tmp/issue497-design-a/` and `/tmp/issue497-design-b/`, checked against `/tmp/issue497-grounding.md` and the current source. Both candidates used gpt-6.1-sol under the user restriction; model diversity is reduced. Scores below are ordinal design judgments (1 weakest, 5 strongest), not measured user success or implementation verification.

| Criterion | A | B | Judgment |
| --- | --- | --- | --- |
| Exact publication identity / immutable reload | 4 | 4 | Both pin complete bindings and save exact results. B must distinguish a new explicit frequency selection from an existing saved GET; saved GET cannot re-resolve a locator. |
| No prepare on reads / publisher authorization | 4 | 4 | Both exclude service prepare from reader lifecycle. A correctly means materialize an existing publication despite its misleading Prepare label; B overstates that A necessarily exposes publisher authority. |
| Natural analyst path, no opaque IDs, all 11 discoverable | 3 | 4 | B extends the normal statement selection. A adds another action/state/lookup surface. B’s grouped summary plus complete 11-row disclosure works only if unavailable rows remain visible/discoverable. |
| Ownership / small interface / no needless DB relation | 2 | 3 | A adds a durable relation and two endpoints without a demonstrated need. B avoids it, but neither resolves artifact schema ownership and B proposes unnecessary service admission scope. |
| Practical reuse of statement reader, artifact, evidence and tests | 3 | 4 | B composes directly into the existing statement artifact path. A reuses saved GET but duplicates a reader lifecycle and incorrectly proposes a new inspector. |

## Base and grafts

Use B as the base, with a smaller concrete owner plan: optional operator-admitted per-frequency health locators on the existing immutable statement edition configuration; a typed health attachment materialized while the existing explicit `/statements/read` operation creates a new saved statement artifact; unchanged source-independent saved GET thereafter. This is a design deviation from B’s proposed service publication/admission API and A’s relation/endpoints, to explain before implementation.

The existing config loader already admits typed editions through `FUNDAMENTAL_STATEMENT_EDITIONS_V2` (`finance-agent-core/src/agents/fundamental/infrastructure/statement_reader_config.py:12–18`). `StatementEditionV2` carries scope/cutoff/annual and fiscal manifests (`src/shared/artifacts/statement_read_artifact.py:25–38`). Extending that admitted selection with exact result locators is smaller than a new service lookup/index or Core DB relation. Do not duplicate formula/amount data in config. Organization eligibility must be explicit: the current edition config is global, while service results are organization-scoped. Whether config entries are scoped to an authorized org or privately resolved per authenticated org must be decided and tested; never infer it from a browser organization ID.

Graft A’s strict locator validation, exact source-result digest check, immutable saved policy identity and explicit not-published state. Graft B’s ratio-versus-multiple-versus-money registry, existing inspector integration, all 11 metric coverage and scope-reset behavior. Keep A’s insight that Core materialization of an already published result does not require publisher-only service preparation. Reject the additional user “Prepare health overview” ceremony for this path: the existing explicit statement selection already owns artifact creation.

A new explicit company/edition/frequency selection may call only the existing published statement and health reads and persist a new composite artifact. This is not a service preparation command. Reload/focus/saved GET read the existing composite bytes only. Existing statement artifacts must never be mutated to attach health. Older artifacts remain statement-only; do not add legacy-data shims solely to preserve disposable development records.

## Required schema ownership correction

Both designs miss a concrete import boundary. Artifact contract registration is currently static: `finance-agent-core/src/artifacts/contracts/specs.py:27` imports `FinancialReportsArtifactData` from shared, and its financial_reports entry uses that model. The registry immediately parses through this table (`contracts/registry.py:16`, `:51`); there is no feature-registration injection seam today. The composite model is `src/shared/artifacts/statement_read_artifact.py`, imported by shared `artifact_data_models.py:19`.

The generated `HealthMetricsV1` currently belongs to `agents/fundamental/interface/health_metric_contracts.py`. Its only production importers are Fundamental’s service port and service client. The generator explicitly writes there (`scripts/generate-health-wire-contract.py:13–16`). Shared statement/artifact models cannot import that private agent interface. A’s “decode into a saved artifact boundary model” risks a duplicate DTO; B leaves the actual dependency unresolved. Do not implement either as written.

For the selected composite design, moving the single generated consumer contract to `src/shared/artifacts/` is justified by a new real second feature consumer: Fundamental’s transport client/port plus the artifact feature’s typed payload validation/serving. The ownership fitness test explicitly follows shared-contract dependency edges to feature consumers (`tests/test_artifact_ownership_fitness.py:80–124`), so artifact_data_models → statement contract → health DTO makes the artifact consumer real; this is not a token unused import to satisfy a count. The prior #575 sole-consumer move remains correct for its then-current architecture. New usage changes that premise.

Recommended correction: move the generated consumer contract once, change the generator output/header/imports, migrate all client/port/tests to the shared path, and remove the old module. Keep Fundamental Service as authoritative owner of the wire schema, formulas and publication. No copied health DTO, alias, re-export compatibility module or formulas in shared. Add only workspace attachment/binding policy in the owning workspace artifact contract. Verify architecture guard, import consumers, generator parity and artifact ownership tests.

Feature-owned schema registration at composition is architecturally viable but larger here: specs/registry/API schema generation currently consume a static model table; introducing injected registries changes a shared artifact mechanism for one composite addition. Use that only if feature ownership requires a broader registration redesign, not to dodge moving a legitimately shared transport contract. A separate health kind is not sufficient by itself: its statically registered feature schema would still need a deliberate public registration/import boundary.

## Health failure must not destroy usable statements

B’s orchestration must isolate optional health retrieval from successful statement retrieval. Persist a typed attachment outcome: published exact payload; not published/no admitted locator; or a bounded named health failure. A timeout, withdrawn result, wrong health binding or malformed health response must never make a successfully validated statement disappear. Wrong health data must not be shown as available. Authentication/thread failures still fail the whole request before either upstream call. Keep service result status/refusal variants separate from request failures. A quarter/TTM unsupported metric is a valid published result, not an attachment fetch failure.

Choose an absolute deadline budget that leaves room to save usable statements when health exhausts its allotted read budget; do not blindly use the entire statement-request budget on optional work. Cancellation follows the established reader lifecycle. Retry is explicit new materialization, not a hidden saved-GET retry/reprepare.

## Reject / reconcile before production

- Reject A’s new relation/lookup endpoints unless a demonstrated cross-artifact query requirement appears. The saved composite already records source and health association.
- Reject A’s separate `HealthEvidenceInspector`; reuse the selected-first existing workspace inspector and extend typed health evidence as needed.
- Reject B’s requirement for a new Fundamental Service admission API for a finite approved edition catalogue. The existing operator-admitted Core catalogue can pin exact locators, provided org authority is explicit and validated. Service discovery can remain future scoped work.
- Reject B’s claim that A’s materialization necessarily grants financial publisher authority; A explicitly calls only saved read. This is terminology/UX overhead, not that security violation.
- Reject any hidden service prepare, publication discovery assumption, current-policy substitution, float persistence, synthetic score, truncated evidence, null-to-zero conversion or ratio in money-only SeriesChart.
- Reconcile all schema/contract version changes, generated contracts and fixture regeneration in one implementation. Do not preserve obsolete aliases for disposable pre-release data.

## Gates for the selected design

Prove exact locator/source binding for all twelve retained #496 payloads; deny cross-user/thread/org before upstream reads; exercise real Core client-to-service HTTP; use forbidden-call tests for prepare/replay/source parsers and saved-GET upstream calls. Test missing/malformed/withdrawn health while statements remain usable, and saved composite reload with Fundamental unavailable. Test optional health parsing, complete Decimal/evidence payload, all 11 rows across frequencies, unavailable reasons, exact percent/multiple/money formatting, stale-response selection, and selected-first responsive inspector. Generate/validate OpenAPI, health DTO parity, artifact registry and ownership fitness checks. Run required real authenticated Docker/browser/restart flow during implementation, not this design review.

The user permits a user-arranged dedicated AI expert independently searching/reopening financial sources and checking the actual fixed outputs as acceptance. Ordinary code review is not that financial verification. Keep this evidence separate from the ordinal design scores above.

## Refusal-original evidence revision (#581)

Final acceptance at `f2b3c68b` exposed a required gap: reviewed nondisclosure operands retained a reason but discarded the original association. The independent engineering assessment and dedicated expert contract review retain the earlier verdicts and limit their refusal-original acceptance. The [revision decision](https://github.com/sosodennis/value-investment-agent/issues/497#issuecomment-7375838029) precedes updated acceptance.

Two shapes were assessed. A attaches a `health_source_review` variant only to unavailable-input evidence. B adds a root review ledger keyed by input IDs. A preserves old null evidence serialization and avoids a new consumer join. B would add a root default to old result serialization or require a separate result version. Use A. The service owns preparation, exact target review and source metadata. Core transports the evidence and frontend projects links in the existing inspector.

The source registry now explicitly records only two reviewed absent targets: Apple gross-interest duration 2023-10-01 to 2024-09-28 in its FY2024 original and Microsoft commercial-paper instant 2022-06-30 in its FY2023 original. A same-date positive fact no longer establishes nondisclosure. Declared-but-unparsed facts remain source failures. Unreviewed targets remain unsupported. A review has concept, actual target dates, unit, mapping digest and nonempty admitted original identities, URL, primary hash, accession, available-at, parser and taxonomy. It has no numeric fact, context or value. The nullable start follows the existing fact-period convention: null is an instant, supplied start is a duration. Result validation binds opening endpoints, currency, policy, original refs and cutoff.

Usage is the existing selection chain: refused metric → missing input → explicitly reviewed original → supplied original URL. The input displays the exact target and the bounded review conclusion. No claim covers every possible disclosure. Old saved publications and artifacts keep their exact IDs and bytes. An explicit publisher operation on the isolated cloned content and DB creates a new revision. All 792 metric values, statuses, formulas, periods and bindings must compare equal before new locators are admitted. New evidence and implementation/mapping digests intentionally change input/result IDs. The twelve original fixtures remain. Four annual revised fixtures extend acceptance.
