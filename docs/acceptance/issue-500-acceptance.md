# Issue #500 EV-to-equity bridge acceptance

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

The final C1 workspace run was `5387287d-e0a1-4907-a68d-837131c522b6`, thread
`thread_e5ea6efd-3be9-441e-866c-bbda5e4fdaec`, report artifact
`a1396e5f-b8fe-4a45-a174-b5cc1e841e63`. Core selected `reit_ffo` with no
financial reports. `service_request_producer` raised
`VALUATION_MODEL_UNAVAILABLE` before it sent a valuation request to the
Fundamental Service. The report showed `Preparation digest: Unavailable` and
no waterfall. This verifies the workspace's explicit caller-side model refusal
and withholding behavior. It does not render the role-level Service response
above. That is the remaining workspace integration blocker for the frozen
`fcff_dcf` consumer.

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

The first unproven judgment remains whether an installed artifact binds an
eligible valuation decision to the exact issuer, security, model version,
snapshot, capital-role profile, valuation date, and calculation input digest.
Tesla's #625 `correct_complete` outcome covers only its bounded statement row
profile. Its publication remains inactive and eligibility remains
`not_evaluated`. Resume positive acceptance only after the named product
consumer selects `fcff_dcf` in the real workspace and the Service installs a
digest-bound eligible result with provenance for every required capital role.
Then inspect the same saved report in the workspace. The retained Apple FY2024
case remains a #625 partial source control and was not installed for a Service
valuation read. Test fixtures do not satisfy product acceptance.

## Runtime cleanup and delivery status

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
