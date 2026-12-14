# Issue #669: CompanyFacts candidate evidence for #500

PR [#670](https://github.com/sosodennis/value-investment-agent/pull/670) delivers
an opt-in source diagnostic for blocked valuations. It does not deliver canonical
fact admission, a valuation-eligible positive case, or completion of #669 or
#500. Both issues remain open. PR #668 retains `Refs #500`.

Implementation commit: `6782edc35ebb333620bf4b3f3d5467f7addae013`.
The [runtime manifest](issue-669-runtime.json) records exact source, image,
container, Compose, port, request and saved-report identities. Later acceptance
metadata commits do not change the implementation.

## Ownership and behavior

Fundamental Service captures SEC CompanyFacts through the existing SEC adapter,
retains the response bytes, and produces role observations for the selected
model. The artifact preserves response hash, CIK, accession, concept, source
occurrence, period, unit, filing date, capture time and cutoff. Context and
dimensions remain explicitly unavailable. The role map identifies candidate
selection. It is not an approved canonical mapping.

Core passes `include_companyfacts_candidates` from strict caller intent. The
option defaults to false and has no issuer or date predicate. Existing source
organization authorization, rate limits and deadlines still apply. The Service
skips this diagnostic for prepared results, and its result schema rejects a
candidate supplement on a prepared valuation. Calculation and revision inputs
therefore retain their existing identities. The frontend displays the Service
artifact without calculating equity, dilution or per-share values.

The Core artifact projection accepts the JSON timestamps and arrays that its
saved-report owner actually receives. Decimal strings, literal states, digest
patterns and extra-field rejection remain enforced. A complete artifact round
trip is covered at the caller boundary.

## Frozen source and observed limits

The named consumer remains Tesla CIK `0001318605`, security `TSLA`, model
`fcff_dcf-v2`, FY2023 accession `0001628280-24-002390`, and valuation cutoff
`2024-03-01T00:00:00Z`. The exact CompanyFacts response is 3,700,279 bytes,
SHA-256 `c951e0ae2402dd8cf8f39319928adccc4196b997941fe40b0d4d6b8060802db1`.
The response is retained under
`/Users/denniswong/.codex/issue-evidence/500/companyfacts/`.

The installed source snapshot has no resolved fiscal periods and no retained
filing date. Its filing timestamp is `2024-01-27T02:00:20Z`, while CompanyFacts
states filing date `2024-01-29`. This run preserves both records. It does not
rewrite the old snapshot or claim that its timestamp proves SEC acceptance.
Every returned observation has null `filed_at` and `available_at`, rejected
status, and `COMPANYFACTS_AVAILABILITY_UNBOUND`. The original witness displays
its retained timestamp with the label `date unbound`.

An independent script compares every returned observation with the raw SEC
response using its concept, unit and source occurrence index. All 50 values,
periods, accession numbers, forms and filing dates match. Numeric comparison
uses Python `Decimal` without importing production parsers or valuation
helpers. The script also verifies that all 50 observations remain rejected,
no preparation input exists, and eligibility remains `not_evaluated`.
The script and result are retained at:

- `/Users/denniswong/.codex/issue-evidence/669/source-oracle.py`
- `/Users/denniswong/.codex/issue-evidence/669/source-oracle-results.json`

The manifest pins their hashes. This comparison proves the diagnostic source
projection only. It does not prove accounting scope or valuation eligibility.
CompanyFacts absence is not filing nondisclosure. Custom D&A, contract-asset and
accrued-liability evidence, valuation-date shares, awards and quote evidence
remain unresolved. No full #499 awards, convertibles or multi-class inventory
is claimed.

## Formal workspace acceptance

The application uses project `value-investment-agent-denniswong-669-app`,
backend port 18530 and frontend port 18531. Fundamental uses project
`value-investment-agent-denniswong-669-acceptance`, Service port 18690. The
manifest lists the exact ordered Compose files, environment-file hash, all
container/image identities and source-module comparisons. The temporary env
file has mode `0600`. Its contents are not recorded.

Runtime values came from the documented local environment and retained
resources. The earlier missing-key startup concern is resolved. The source
resources use `/Users/denniswong/.codex/issue-evidence/612/runtime/resources`,
with the SEC ingestion overlay included. This run captures CompanyFacts but
does not run SEC filing ingestion, Arelle, a new mapping qualification or a new
valuation release.

The canonical runtime preflight exited 0 with `REQUIRE_EXACT_COMMIT=0` because
the acceptance metadata was being written. Its output reports the actual
implementation SHA. Separate installed-source comparisons match all four
changed Service modules and the changed Core artifact contract against the
worktree. This is not a claim that the preflight ran in exact-commit mode.

An authenticated POST to `/api/v1/threads/{thread_id}/runs` supplied the frozen
model and cutoff with an explicit FY2023 selector. Run
`15998680-3008-4363-aab3-9ed947756e43` in thread
`thread_571f7914-356c-4106-ba53-ff2d5a7fd643` completed with saved artifact
`c09dbf5c-5dda-4dae-899b-aa22ba36c68b`. The Service refused with
`FISCAL_PERIODS_UNAVAILABLE`. This original failure is preserved.

A separate diagnostic request used the same issuer, model and cutoff with the
existing latest-complete selector. That request does not establish an explicit
FY2023 period. Run `b06715f9-8736-4895-a4df-dcdce6c654fd`, thread
`thread_c9deda25-2fb4-47a2-ba3c-107401bca0c9`, saved artifact
`32e07504-ace2-4deb-8525-2d157216d8cd`. Its exact report SHA-256 is
`53e43f2daa62d31be87aa293c154f423eec74afeef4a1850ba81dcc5a7f8bc2a`.
The Service preparation digest is
`44298bb436227009b020d4c573589bf5dfc18c5f1761d04588715bf90872ac4c`;
CompanyFacts artifact digest is
`9d110d7c11eb86f38df191a4671ed941323edcdbe5a56988e3d41e5f256b0a4a`.

In fresh IAB tab 7 at viewport 1280 by 720, I signed in to the isolated local
account, opened the exact thread/run route, selected **Fundamental**, expanded
**Sources & method**, inspected the cash and capital rows, reloaded, and
repeated the report selection. The page retained the same artifact and hashes.
It displayed `Preparation abstained`, `Calculation skipped`, 25 role results,
50 rejected observations and `eligibility not_evaluated`. Cash USD
16,398,000,000 and capex USD 8,898,000,000 retain their exact source identities.
The UI shows unbound availability and explicit missing-role reasons. It shows
no EV, equity total, diluted-share denominator, per-share output or complete
waterfall.

The earlier run `014a004c-1ab9-4a4c-9093-06ec2b221038` exposed JSON artifact
validation errors and produced degraded artifact
`bdb97f6b-17f6-42d4-9cd2-2c0d7e724ae1`. Commit `6782edc3` fixes that Core
contract defect. Its original result is retained separately in
`workspace-json-decode-failure.json`; the successful diagnostic run above does
not replace it. The default-timestamp Start analysis run and its earlier
absence of candidate evidence also remain separate historical attempts.

## Validation and review

All commands below exited 0 unless noted. Focused runs preceded the final Core
JSON fix; tests affected by that fix ran again. The full local Service suite
began before the final NCI and Core fixes and is retained under its original
scope. Final-head CI and focused retests supply the final revision checks.

The exact changed-source mypy command was:

```sh
MYPYPATH=finance-agent-core uv run --frozen --project fundamental-service --with mypy==1.19.1 mypy --no-incremental --follow-imports=silent --ignore-missing-imports fundamental-service/src/fundamental_service/app.py fundamental-service/src/fundamental_service/companyfacts_observations.py fundamental-service/src/fundamental_service/source_acquisition.py fundamental-service/src/fundamental_service/valuation_preparation.py
uv run --frozen --extra dev --project fundamental-service python -m fundamental_service.architecture_guard
uvx --from ruff==0.14.10 ruff check fundamental-service
uvx --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/app.py fundamental-service/src/fundamental_service/companyfacts_observations.py fundamental-service/src/fundamental_service/source_acquisition.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_api.py fundamental-service/tests/test_companyfacts_observations.py fundamental-service/tests/test_valuation_preparation.py
```

Each exited 0. The installed-source comparison's exact Docker argument lists
are in the runtime manifest. Its retained replay script is
`/Users/denniswong/.codex/issue-evidence/669/compare-installed-source.py`.
The original equivalent inline comparison ran before cleanup. The retained
script was not rerun after the containers were removed.

| Command | Result |
| --- | --- |
| `uv run --frozen --extra dev --project fundamental-service pytest fundamental-service/tests/test_companyfacts_observations.py fundamental-service/tests/test_api.py fundamental-service/tests/test_valuation_preparation.py -q` | 139 passed before final NCI retest |
| `uv run --frozen --extra dev --project fundamental-service pytest fundamental-service/tests/test_companyfacts_observations.py -q` | 16 passed at final NCI commit |
| `uv run --directory finance-agent-core pytest tests/agents/fundamental/test_service_request_producer.py tests/agents/fundamental/test_valuation_revisions.py tests/agents/fundamental/test_fundamental_service_client.py -q` | 115 passed, 1 skipped |
| `uv run --directory finance-agent-core pytest tests/agents/fundamental/test_service_request_producer.py tests/agents/fundamental/test_valuation_revisions.py tests/agents/*/test_subgraph_entrypoint.py -q` | 100 passed, 1 skipped before Core JSON fix |
| `npm run lint`, `npm run typecheck`, `npm run test -- --run` in `frontend` | 660 tests passed, lint and types passed |
| `bash scripts/generate-contracts.sh` | Contract generation and Service/Core fiscal equivalence passed |
| `python3 scripts/architecture_guard.py` and Service architecture guard | Passed |
| Changed-source mypy with CI flags and `MYPYPATH=finance-agent-core` | 4 source files passed |
| Ruff check and changed-file format checks with CI pin `0.14.10` | Passed |
| `uv run --frozen --extra dev --project fundamental-service pytest fundamental-service/tests/test_retained_annual_mapping.py fundamental-service/tests/test_automatic_data_release.py fundamental-service/tests/test_valuation_preparation.py -q` | 113 passed |
| Typed preparation, health, segment, cash and isolated-storage boundaries | 19 passed, 1 warning |
| `python -m fundamental_service.verification_gate --cohort fundamental-service/tests/fixtures/verification/golden_cohort.json --report /tmp/issue669-verification-final.json` under the frozen Service environment | Passed |
| `python3 /tmp/issue669-source-oracle.py` | 50 observations match the retained SEC response; valuation withheld |
| `python3 scripts/validate_acceptance_manifest.py --path docs/acceptance/issue-669-runtime.json` | Passed |
| `REQUIRE_EXACT_COMMIT=0 ACCEPTANCE_MANIFEST=docs/acceptance/issue-669-runtime.json scripts/acceptance_preflight.sh` | Passed |

The Service/PostgreSQL command used isolated test ports 25490 and 25491,
`FUNDAMENTAL_TEST_DATABASE_URL`, `FUNDAMENTAL_TEST_TRACKING_OFF_DATABASE_URL`,
and `PYTHONHASHSEED=0`. Its full local suite passed 7,272 tests, with 875 skipped
and 6 warnings, in 2,652.95 seconds. Skipped source tests retain their missing
`ISSUE494_SEC_EVIDENCE_DIR` reason. Final-head results are recorded separately
when CI completes.

Read-only independent reviews covered `cf5d5819`, `0862c28d`, `2b953a9b` and
`6782edc3`. They found and verified fixes for availability, the issuer-specific
switch, prepared-result revision identity, rejected-period NCI conflict and
JSON artifact persistence. The final review reported no remaining findings in
the candidate-only diff. It explicitly withheld canonical admission and
positive valuation claims. The comment review found no suppressions or required
removals; the redundant issuer-switch docstring disappeared with that function.

## Independent original date check

A read-only follow-up compared the retained original and SEC submissions index.
The source identities and field values were:

- Original `submission.txt`, accession `0001628280-24-002390`, SHA-256
  `3de152d6410563c8e1d94e4457a3e50b9dbb6f6359f14ce31489e7321130c176`:
  `ACCEPTANCE-DATETIME: 20240126210020`, `FILED AS OF DATE: 20240129`.
- Retained SEC submissions response, SHA-256
  `bc12dadffa2195acf1e6ecfbe88d657d923bd256115cdc776de559dd3b540cb5`:
  the same accession has `acceptanceDateTime=2024-01-27T02:00:20.000Z` and
  `filingDate=2024-01-29`.

The source contract binds `filed_at` to the UTC acceptance timestamp and
`filing_date` to the separately reported SEC date. They may differ. The final
implementation removes only the erroneous equality checks. It retains exact
CompanyFacts row-to-witness comparison and rejects mismatched or unbound dates.
A regression case accepts this real date pair while rejecting a CompanyFacts
row whose filing date is Jan 30. The test joined the 75-passed final owner/API
run. The exact installed image was also run in a network-disabled, CPU/memory-
bounded container against a diagnostic snapshot built from that retained
witness. It returned cash USD 16,398,000,000 with the acceptance timestamp and
filing date distinct, while preserving `partial` status and `not_evaluated`
eligibility. This diagnostic did not publish a snapshot or release and is not
product positive acceptance. The image, command, script hash and output are in
the manifest. The installed image was also run in a network-disabled diagnostic container
against an unqualified snapshot built from the retained witness. It returned
cash USD 16,398,000,000 with `filed_at` Jan 27 UTC and `filing_date` Jan 29,
while eligibility remained `not_evaluated`. The probe published no snapshot or
release and is not #500 positive product acceptance. Its exact command, image,
script hash and output are in the runtime manifest. This fix does not admit a
canonical fact or change valuation eligibility.

## Qualification and restart conditions

No changed Service module belongs to the retained 66-file execution closure in
`retained-annual-mapping-31b-execution-662.json`. Existing retained policy tests
pass without changing that certificate. Source bytes, parser resources,
accounting mappings, canonical facts and the #507 refusal remain unchanged.
The same-source parser qualification remains `PARSER_VALIDATION_BLOCKED` with
`EFM.5.02.05.disallowedElement`. Accounting semantics remain unevaluated.

`automatic_release_suite_digest()` includes every Service Python module, so
this change alters the suite identity for new machine publication. No new
publication or signer qualification ran. A new valuation release requires its
own matching qualification. Refreshing a trust-root hash alone is not evidence.

The first unproved judgment is that the installed source set supplies an
eligible period and model-required capital/FCFF/dilution inputs. Resume #500
positive acceptance only after exact original context, fiscal dates,
availability and applicable role semantics are admitted through the owning
source/mapping/release path, with eligibility bound to the calculation input
digest. Then run the same issuer/model workspace, independent EV-to-equity and
per-share Decimal checks, and inspect its complete official artifact. The
inactive #625 `correct_complete` statement profile does not satisfy this gate.

The architecture skill maintenance check compared all three project agent
skills with the implemented transport change. Ownership, graph topology and
cross-agent responsibilities are unchanged. No stale skill path or rule
required an update.

## Runtime cleanup and delivery

All three issue-owned Compose `down` commands exited 0. Follow-up Docker
queries found no containers or networks for the app, Fundamental or test
projects. No command used `--volumes`. The four reused #500 data volumes and
the two #669 test volumes remain, with successful `docker volume inspect`.
Images and shared build cache remain. The temporary runtime env file and local
acceptance credential files were removed. No unrelated Compose project changed.

The final implementation owner/API retest passed 74 tests, and the typed
boundary retest passed 19 with one warning. The implementation review at
`6782edc3` has no remaining findings. Final-head CI is recorded after this
acceptance metadata commit. The manifest remains `BLOCKED` for #669 admission
and #500 positive valuation acceptance. This bounded diagnostic uses `Refs`
and does not close either issue.
