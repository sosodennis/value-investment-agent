# CVR source feasibility

This read-only check distinguishes parsed source facts from admitted annual
valuation roles. It does not establish a positive valuation or change an
existing Service artifact.

## Frozen candidate

| Field | Value |
| --- | --- |
| Issuer | Chicago Rivet & Machine Co., CIK `0000019871` |
| Security | `CVR`, common stock, USD |
| Model | `fcff_dcf-v2` |
| Period | FY2025, ending `2025-12-31` |
| Formal source-plan cutoff | `2026-12-16T13:02:47Z` |

The V18 original-preparation artifact is
`original-preparation:13b63311cd576209a45ef8d77f29265ca22fdf23a5552087bf5f028503841fc3`,
content SHA-256
`0d4231cc6342ea3b04cf2a9a08c026e1dea8e41450abc595364b0cfc52120a49`.
It reports FY2025 and FY2024 as validated under DQC `v31.0.3`, with 722 and
664 facts. FY2023 accession `0001193125-24-080560` remains blocked by the same
DQC profile. Its validation artifact is
`original-validation:65397389b03db784f82eed223cc2e50f09406f4656577a917aa2cae8cc95eba1`.

I recovered the V20 CVR validation payloads by content hash from the preserved,
read-only service volume
`value-investment-agent-denniswong-500-cvr-source-v9_fundamental-service-data`.
The database artifact references bind FY2024 accession `0000950170-25-046656`
to validation `original-validation:7a5c0056ac9632fd4f0482de35d71980fe88ed32d3616009f29f438703fdbcdf`,
payload SHA-256
`0e1986df970365a76a0dbdbc5489bf539efcf61d6225dcce0d66bfd4e6f1ae51`, and
source SHA-256 `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`.
The FY2025 accession `0000019871-26-000004` binds to validation
`original-validation:b2a7d28118e365aa2e2f07e4bc849921fcb2bceeb0f21d2addf9181f5dc7df0a`,
payload SHA-256
`68b335514d20dc51b7b71c2e056b638d6973f66755505f94c2812e10a0a06a6e`, and
source SHA-256 `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`.
Both payload hashes matched their retained bytes. Both parser decisions were
`pass` under DQC `v31.0.3`.

The parsed annual duration facts from the FY2024 and FY2025 originals include
candidate revenue, operating-income, and tax observations for FY2023 through
FY2025. These are parser facts. The Service did not admit them as canonical
valuation observations, so this check does not satisfy the provisional
three-of-five history rule. The current empty-award source statement and
share-scope evidence also have no source-complete coverage artifact.

## Formal Service result

The frozen V20 run used original-preparation artifact
`original-preparation:6bc54e2d9f39642f0d9a49b86c29b4602a646cd25189821739d90767d52100cb`,
source-plan artifact
`original-source-plan:70070f7d4a7f6a9ffd36bb4e4dcf406e808bb5cba5822ce8ae836aa68f1168f2`,
and acquisition artifact
`source-preparation-acquisitions:15d1963dacc864faca801c9d58b5d6ab1a67a1a49ed8b4af84f08bb31b15acc3:ee7d8992b6f05754df4e37b53edf1f44c6ee521fad45614c9f78be5c4d5358ef`.
The source-plan compiler completed. Acquisition returned `SOURCE_UNAVAILABLE`
for the Damodaran ERP workbook, industry-capital workbook, and terms page.
BEA and Treasury sources were captured after the frozen cutoff and correctly
returned `SOURCE_NOT_AVAILABLE_AT_VALUATION`. No source snapshot, release,
calculation, bridge, diluted-share result, or per-share value was produced.
The recorded source outcomes mark all 25 required roles missing because no
eligible source snapshot was registered. They do not prove that the filings
omit those roles.

## Original-revalidation controls

A bounded revalidation at `2026-12-16T17:37:00Z` used source revision
`0c39b64fb0964ee1075a3aa8b15ce1d96b828813`, profile
`sec-efm-us-dqc-v31.0.3`, and the FY2025 and FY2024 accessions above. The
Service wrote attempt
`original-preparation-attempt:f6963807cd570f864288802b35a457cb24e3c1fd74f394928cd655e6809e0316`.
Both validations ended with `REQUEST_DEADLINE_EXCEEDED`, and the source plan
also reported `ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING`. The attempt did not reach
market-source acquisition, release, or calculation. Its captured result and
lineage are in
[`source-reprobe-v10.json`](https://github.com/sosodennis/value-investment-agent/blob/747c4a08bf7816825c70264cf3606f95a4e62907/docs/acceptance/issue-500-evidence/retained-execution-v20/runtime/source-reprobe-v10.json).

A separate wrong-profile control selected
`sec-efm-us-dqc-v18-xule30055-build-v1`, whose rule catalogue covers 2020–2022.
It returned `DQC_TAXONOMY_RULESET_UNAVAILABLE` for the FY2024 and FY2025
originals. This is an inapplicable-profile refusal, not a valid DQC decision
about those filings. The control remains in the same source-reprobe record.

## Yahoo feasibility check

The project lockfile pins yfinance `0.2.58`. A bounded `Ticker("CVR").info`
request returned candidate current-price, market-cap, shares-outstanding, and
beta fields. The Core provider records these as request-time floats without
the raw response bytes, source content hash, observation period, or availability
timestamp required by the Fundamental Service. The value called `beta` is also
not the Service's configured industry-equity-beta reference. A bounded
`Ticker("CVR").history(period="5d", auto_adjust=False, actions=True,
timeout=8)` request returned five rows, but the latest row had `Close = NaN` and
reported `dataGranularity = "1h"`.

The Service's credential-free Yahoo daily-chart endpoint returned HTTP 429.
The official NYU `pages.stern.nyu.edu` dataset and terms endpoints, plus the
official `people.stern.nyu.edu` HTTPS aliases, timed out during TLS. No workbook
bytes or valid source vintage were retained by these probes.

Yahoo's existing integration therefore remains candidate-only for this case.
It cannot replace the Service's required ERP, industry capital, or validated
share-count evidence. The product must keep the result blocked until its
source owners can admit those roles under a point-in-time policy.

## Restart condition

Resume after the current non-root Service build can reproduce the retained
FY2024 and FY2025 validations under the pinned DQC profile, admit the required
annual and capital roles, and produce a source-owned empty-award decision for
the named CVR security. Use a valuation cutoff after every market-source
capture. Then run the official release and calculation, inspect the real
workspace artifact, and compare every bridge total and per-share value with
the independent Decimal oracle. Keep missing and refused roles visible.

The original wide evidence tree, including the previous failed attempts, remains
at commit
[`1b350f0ca2e7966660857e94ae226d5357571bc4`](https://github.com/sosodennis/value-investment-agent/tree/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence).
The [V20 qualification package](https://github.com/sosodennis/value-investment-agent/blob/747c4a08bf7816825c70264cf3606f95a4e62907/docs/acceptance/issue-500-evidence/retained-execution-v20/README.md) is archived. The tested
V22/V24 source cases remain in the checkout for the parser regression tests.
