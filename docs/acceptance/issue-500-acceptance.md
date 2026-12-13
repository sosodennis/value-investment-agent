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
`18080`, and PostgreSQL port `18501`. Image identity recorded at startup was
`sha256:bdbd97b6863a8fe4f10cb414be2f4d207753f26ce945479479312eee049d2e6687f`.
The live Service returned `{"contract_version":"internal.v1","status":"ok"}`.
Readiness returned `ready` and
`identity_resolution_configured=false`. This runtime did not install an issuer
snapshot.

The official `POST /v1/valuation/prepare` request used issuer `0001318605`,
security `TSLA`, model `fcff_dcf`, snapshot
`snapshot-2c3526d005743b715251256f9e5b8d40`, and release digest
`d81cbdd6e2a3f91b33bde24d6e06aee84ca2f27d36617ca50d889aeb8656d3ff`. At
`2026-12-13`, command
`PYTHONPATH=finance-agent-core:fundamental-service/tests uv run --python 3.12 --project fundamental-service python /tmp/issue500_official_prepare_final_auth.py`
exited `0` after observing HTTP `404 SNAPSHOT_NOT_FOUND`, non-retryable, with
correlation `issue500-tesla-fy2023-refusal-001`. This proves the runtime's
missing-snapshot response. It does not prove a capital-role refusal or a
successful bridge calculation.

The app Compose configuration validated with
`docker compose -p value-investment-agent-denniswong-500-app --env-file /tmp/issue500-runtime-values.env config --quiet`
(exit `0`). The formal app/workspace startup command
`docker compose -p value-investment-agent-denniswong-500-app --env-file /tmp/issue500-runtime-values.env up -d --build backend frontend`
exited `1`: BuildKit could not connect to the shared Docker daemon at
`/Users/denniswong/.docker/run/docker.sock`. No app container started, and no
workspace inspection or interaction was completed. The earlier `node:22` image
metadata timeout remains a separate preserved failed attempt.

The first unproven judgment therefore remains whether an installed
issuer/model/snapshot artifact carries a valuation-eligible capital-role
decision bound to the same calculation input. Resume positive acceptance only
after the Service installs such a result for the frozen issuer, security,
model/version, period, cutoff, and consumer-required roles. Then inspect the
bridge in the formal workspace and record its exact artifact and runtime
identities.

## Full-gate status, review, and cleanup

The final full Service command collected 8,141 tests and was interrupted with
exit code `130` at 27% after the shared Docker daemon stopped:

```sh
FUNDAMENTAL_TEST_DATABASE_URL=postgresql+asyncpg://fundamental:fundamental@127.0.0.1:18502/fundamental_test \
FUNDAMENTAL_TEST_TRACKING_OFF_DATABASE_URL=postgresql+asyncpg://fundamental:fundamental@127.0.0.1:18503/fundamental_tracking_off_test \
PYTHONHASHSEED=0 \
uv run --frozen --extra dev --project fundamental-service pytest fundamental-service/tests -ra
```

Its retained PostgreSQL-backed authority test failed to read an artifact after
the database connection was lost. This run is incomplete and is not a passing
gate. An earlier full Service attempt recorded 7,228 passed, 875 skipped, and
38 failed before the bridge revision-binding fix; those failures and their log
remain at `/tmp/issue500-service-full-final.log`. The affected revision,
asset, Decimal, preparation, and scenario tests subsequently passed in focused
owner runs.

Independent review completed on final code and documentation head
`2ddbb2d6462b8c4af36b010ad02524d5182fcfdb`. Reviewer `/root/issue500_independent_review`
read the committed diff and the exact source links. The review confirmed the
base-revenue node-to-assumption-to-fact chain, the material supporting-role
gate, and input-digest rebinding through manual and conditional revisions. No
P1 or P2 findings remain. The reviewer ran no tests. The earlier pre-fix review
was at base `9da96b66f6d3ca0396b7ba6d64fa3ef89ef0ffb2` and its findings were
fixed before this review.

The feature code head `2ddbb2d6462b8c4af36b010ad02524d5182fcfdb` passed GitHub CI
run `49118690590` on PR #668. The `fundamental-service-contract-gate` completed
with 7,270 passed, 872 skipped, and 6 warnings. Its caller boundary had 19
passed. Service lint, changed-file formatting, and mypy passed. The release gate,
frontend tests/build, backend lint/tests, contract codegen, PostgreSQL
integration, and all other applicable jobs passed. The conditional
`fundamental-release-gate` was skipped by workflow configuration. This run
remains the first final-code CI receipt.

The final documentation head
`958d758267d2128055fb3cc048bd1efd7c380fa8` passed GitHub CI run
`49122461249`. Its full Fundamental Service suite completed with 7,270 passed,
872 skipped, and 6 warnings in 2,007.26 seconds. The caller boundary completed
with 19 passed and 1 warning. Service lint, changed-source formatting and mypy
passed. Frontend lint, typecheck, all 668 tests, and the production image build
passed. Contract codegen, backend tests, PostgreSQL integration, offline
fixture contracts, release verifier, and all other applicable jobs passed.
The configured conditional `fundamental-release-gate` was skipped. `gh pr
checks 668 --repo sosodennis/value-investment-agent` exited `0` with 14 passing
checks and one workflow skip.

The documentation-only commit that adds this receipt will create a new PR head
and requires another final-head CI run. Formal workspace inspection remains
unverified. Issue-owned Compose cleanup remains incomplete because Docker was
unavailable. Temporary probe scripts and the app env file were removed. No app
containers were started. Since no real eligible positive case passed, use
`Refs #500` and leave the issue open.
