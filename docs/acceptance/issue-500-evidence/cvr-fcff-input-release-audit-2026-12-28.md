# CVR annual FCFF input admission

The retained issuer-operating release for the frozen CVR cutoff formally
admits the three aligned annual periods required by `fcff_dcf-v2`. The release
contains all six annual duration roles, including depreciation and cash
capital expenditure, plus the six annual-instant working-capital roles in its
requirements profile.

## Release and source identity

- CIK `0000019871`, security `CVR`, currency USD.
- Model `fcff_dcf-v2`, valuation cutoff `2026-12-26T08:30:40.918930Z`.
- Requirements profile digest
  `090407d0babbd7717639a8fb5f9157c43a95254ff8a2996ee09ee73dbb7cfbef`.
- Release `issue500-cvr-staging-20261226`, manifest digest
  `667c9da1c3659384642490388de305b38ad7fdea253bcada886562ce0abf6c14`.
- Verification digest
  `3ea5abcfe6e8c2b53e190090ba7dd838a4ff49838a1c4225187e682bf0ae7b33`.
- Source snapshot `issuer-operating-2de3e34c9e22db998b085c455ebcfd06d5ca57b8aeb50097922852d0c140d2c7`, with source manifest digest
  `2de3e34c9e22db998b085c455ebcfd06d5ca57b8aeb50097922852d0c140d2c7` and
  fact-set digest
  `dc4a118b7b2fbf4b67e14214a08e31c661cc38761b60f97f0e1ccac75bd592e8`.
- Retained release readback file SHA-256
  `6ba2d750518af9f57d036174e426c84e15ed91b90711b785765f485d0290134c`.
- The release manifest contains 36 canonical facts, 24 approved mapping
  decisions, and 12 required roles with three observations per role. The
  verifier records all eight required issuer-operating gates as passed.

The readback lives at
`/Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/staging-release-readback.json`.
The operating release has issuer-operating scope and establishes no capital
bridge, share denominator, dilution inventory, per-share result, or formal
whole-bridge calculation.

The reconciliation result is retained in
[`cvr-fcff-input-release-audit-2026-12-28.json`](cvr-fcff-input-release-audit-2026-12-28.json), SHA-256
`757fcd02f623747834b62a87bca8a87fe0e265fadeaf9c699c1642d4dfb990cb`. The
checker is
[`verify-retained-cvr-operating-release.py`](tools/verify-retained-cvr-operating-release.py),
SHA-256
`b2d9a5179b5f9677c48741c93f54bf61847f3f10dce0e6dec17ea072141336e7`.

## Aligned annual observations

All values are USD. FY2023 uses accession `0000950170-25-046656`, raw SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`, parser
input SHA-256
`02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226`, and
availability `2025-03-28T19:03:09Z`. FY2024 and FY2025 use accession
`0000019871-26-000004`, raw SHA-256
`570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`, parser
input SHA-256
`59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d`, and
availability `2026-03-24T19:31:53Z`.

| Role | FY2023 | FY2024 | FY2025 |
| --- | ---: | ---: | ---: |
| Revenue | 31,507,722 | 26,986,627 | 27,890,260 |
| Operating income | -5,837,246 | -5,164,054 | -1,196,717 |
| Income before tax | -5,729,012 | -5,043,388 | -1,178,310 |
| Income tax expense | -1,327,428 | 572,226 | -95,096 |
| Depreciation | 1,275,078 | 1,173,476 | 1,217,647 |
| Cash capital expenditure | 1,078,367 | 651,398 | 331,669 |

## Retained readback reconciliation

The read-only retained-artifact checker matched the 18 owner-level annual rows
to release facts by role, period, value, unit, accession, raw filing hash,
availability, parser-input hash, and approved mapping decision. Every release
fact belongs to the declared source snapshot. The source identity observations
were available by the frozen cutoff. The checker pins the previously accepted
release readback and V43 role disposition and reconciles their contents. It
does not reverify the release signature cryptographically.

Three revenue rows use `us-gaap:Revenues` in the current approved release
mappings where the earlier V43 owner disposition recorded
`us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax`. Their periods,
values, accessions, raw bytes, parser inputs, and availability match. The
current release carries its own approved mapping decisions for the revenue
role.

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/tools/verify-retained-cvr-operating-release.py /Users/denniswong/.codex/issue-evidence/500-qualified/cvr-release-preflight.Iapqa0/staging-release-readback.json docs/acceptance/issue-500-evidence/retained-execution-v43/fcff-role-disposition-v43.json
```

Working directory

```text
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync
```

Exit code `0`, status `PASS_RETAINED_FCFF_INPUT_ROLE_ADMISSION`, 18 of 18
period-role rows matched.

The existing D&A and capital-expenditure owner suites passed 35 tests from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service`.

```sh
uv run --frozen --extra dev python -m pytest -p no:cacheprovider tests/test_registered_depreciation.py tests/test_registered_capital_expenditure.py -q --tb=short
```

The next full-valuation gate remains the complete point-in-time capital claims
scope. The retained evidence does not admit an issuer-wide convertible
inventory or all-holder absence witness, and the Q3 carrying-amount bound does
not establish a model-usable economic-value interval. Keep equity and
per-share output refused until those owners admit qualifying evidence.
