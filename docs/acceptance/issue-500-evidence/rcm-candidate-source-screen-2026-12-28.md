# RCM Technologies candidate source screen

Status: **NO-GO on the three retained annual originals**.

RCMT, CIK `0000700841`, remains outside the #500 acceptance cohort. The
frozen cohort is CVR with model `fcff_dcf-v2` at
`2026-12-26T08:30:40.918930Z`.

## Source identities

| Role | Accession | Filing / period | Source or artifact | SHA-256 | Availability judgment |
| --- | --- | --- | --- | --- | --- |
| Annual source | `0001437749-26-011236` | 10-K, report date 2026-01-03 | `rcmt20260103_10k.htm` | `7d92f38efa1dd8e9ddbc99cba040db493ca92b3fc6a8e7bbed0954c9499d5b67` | SEC accepted 2026-04-03T18:39:57Z. Captured 2026-12-28T22:33:45.964534Z. |
| Annual source | `0001437749-25-007557` | 10-K, report date 2024-12-28 | `rcmt20241228_10k.htm` | `d0f4bb723905488bffb18d808446913a6908a23f6d24f7f978c37c5f2379db12` | SEC accepted 2025-03-13T21:13:19Z. Captured 2026-12-28T22:33:49.785409Z. |
| Annual source | `0001437749-24-007884` | 10-K, report date 2023-12-30 | `rcmt20231230_10k.htm` | `3f397e796ffc081908998ce4bb7248b0c78c2b311e551dc4661f507130afc55a` | SEC accepted 2024-03-14T21:25:48Z. Captured 2026-12-28T22:33:54.135421Z. |
| Quarterly share-claims source | `0001437749-26-036337` | 10-Q, report date 2026-10-03, filed 2026-11-12 | retained `primary.htm` | `3a8031b8f52683ca5e7a1919712606cd6c3a17b1518e09d78b451acf7c11ff89` | Filed before the frozen cutoff. Q3 source directory index SHA is `c3e462de7c94b428cb35a924e1a9ce9d1eb16519974421be34131d97740877a8`. |

All three annual captures postdate the CVR cutoff. The retained SEC
submissions feed supplies the exact acceptance times. Its SHA-256 is
`d668a2b7a66be17329b7d633555acb83c6f05cbd3a78837f923a856533eeca03`.
[SEC submissions for CIK 0000700841](https://data.sec.gov/submissions/CIK0000700841.json)

## Annual source owner replay

The accession-specific XBRL ZIP supplies the extension schema and linkbases
that the standalone HTML probe lacked. The SEC integrity owner reproduced
the exact ZIP primary from the direct response and retained complete
submission using `sec-edgar-submission-html-line-padding-v1`. Arelle 2.47.4
produced nonempty reports with SEC EFM and DQC execution evidence.

The replay applies the pinned DQC v31.0.3 filing-date policy to the official
filing date. `evaluate_original_issuer` matched all three originals. The
first required role in the `fcff_dcf` requirements profile is `revenue`.
For all three annual originals, `parsed_facts_to_candidates` refused it with
`PARSER_VALIDATION_BLOCKED`. `issuer_release_evidence` also requires the set
of blocking parser codes to be empty.

| Accession | Parser input SHA-256 | Parser report SHA-256 | Facts | Blocking codes after date binding |
| --- | --- | --- | ---: | --- |
| `0001437749-24-007884` | `0e635b6442294f81b6ab50074b7147f2e8bfc420d5620741ecdf8f91a5fac30b` | `c6f158c9658278b1b98501bdce3d87ca6f7ec3e60820e00adaaee43298e5083f` | 1,492 | `DQC.US.0137.9838`, `DQC.US.0145.9867`, `EFM.6.08.05.firstLetter` |
| `0001437749-25-007557` | `174f4b6e701c6edf9da06eb36c423e0198709214ab12b2084e00eafcb5ca7e33` | `6d6b3620c7dc397d0afa3ad591fd9dafb324ab71a2159083b1f36778a27a6f98` | 1,095 | `DQC.US.0170.10129`, `EFM.6.08.05.firstLetter` |
| `0001437749-26-011236` | `3695a2e6948471b5a04ca4dc0d389a560f9599d2cab0d1439f0112d0590ec5f8` | `845def3b978eaf338ed45d0d678064932b93c55b0da369ef63d1a8bb7dc58803` | 1,046 | `EFM.6.08.05.firstLetter` |

EFM flags the lowercase first letter of the same issuer extension concept in
the three filings, `rcmt:statement-statement-note-1-summary-of-significant-accounting-policies-disaggregation-of-revenue-details`.
The error persists after applying the dates. The retained rule code in
Arelle EDGAR `validate/DTS.py` emits `ERROR-SEMANTIC` for this condition.
[Arelle EDGAR plugin](https://github.com/Arelle/EDGAR)

The consolidated statement labels the base-context row Revenue and tags it
`us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax`. Note 1
describes collecting Canadian sales tax and recording the uncollected
amount in prepaid and other current assets. The equivalence to the existing
`ExcludingAssessedTax` selector remains unproved.

| Accession | Duration | Revenue in `iso4217:USD` | Observation digest | Disposition |
| --- | --- | ---: | --- | --- |
| `0001437749-24-007884` | 2023-01-01 to 2023-12-30 | 263,237,000 | `cb1ede2226d284b56f26ce0ce1c1862af3761a9d690949990d7e541165f8d909` | Present. Fact rebuild refused. |
| `0001437749-25-007557` | 2023-12-31 to 2024-12-28 | 278,380,000 | `33fc6cfee7737a675dda3198d4d1dcc524e7ff85dfe5b1b694455282fdd915b6` | Present. Fact rebuild refused. |
| `0001437749-26-011236` | 2024-12-29 to 2026-01-03 | 319,404,000 | `cac9c627db6d7df81ee9a743508769f98a0f6c7f38a5cf9062271c10b45a2709` | Present. Fact rebuild refused. |

The annual role gate stops at revenue. Other duration and year-end roles
have no admission judgment from this run.

## Amendments leave the annual refusal in place

The SEC submissions feed lists four amendments for the three report dates.
CompanyFacts contains 392 US-GAAP observations for
`0001437749-25-010202`, accepted at `2025-03-31T20:17:43Z`, across 200
concepts. For `0001437749-24-013713`, `0001437749-25-013134` and
`0001437749-26-014678`, the response contains only DEI observations.
The March 31 amendment includes common share observations at
2023-12-31 and 2024-12-31, while the original report dates are
2023-12-30 and 2024-12-28. CompanyFacts response SHA-256 is
`de3f2cc1f161d49b266af24926f61fbe57193c566d2a0d09abb8f3a0a05ca12f`.
[SEC CompanyFacts for CIK 0000700841](https://data.sec.gov/api/xbrl/companyfacts/CIK0000700841.json)

The existing SEC adapter with the configured requester identity retrieved all
four amendment primaries with HTTP 200. Direct curl requests had returned
HTTP 403, and the issuer's embedded filings script had returned HTTP 410.
The March 31 amendment's index, complete submission, and XBRL ZIP checked
against the retained primary. Its explanatory note and
`dei:AmendmentDescription` limit the revision to correcting the
independent auditor's report. The parser confirms a 2024-12-28 report date
and 7,602,113 `xbrli:shares` in a 2024-12-31 context.
[March 31 amendment](https://www.sec.gov/Archives/edgar/data/700841/000143774925010202/rcmt20241228_10ka.htm)

The March 31 raw primary SHA-256 is
`49f64820e0edc230c1970117584ed8f4881fa7c101860b3aaf0379a3b95b58e9`.
The normalized ZIP primary SHA-256 is
`abb1e019dca7a453db5fb85053e471efbef1ee496bb149859769fc0faa0ed018`.
The offline report has 1,094 facts and SHA-256
`db1595287439df2e734a79a649cdbe38ed6a4ec0fc1914d57068368b9cf28ae5`.
The DQC date-bound report still blocks on `EFM.6.08.05.firstLetter`.

The explanatory notes in `0001437749-24-013713`,
`0001437749-25-013134`, and `0001437749-26-014678` limit each
amendment to Part III Items 10–14 and Part IV Item 15. They retain the other
items from their respective original filing. Their primary hashes and exact
acceptance times are in `other-annual-amendment-scopes.json`, SHA-256
`d7043e8766ec7a34eb09e4d94899de24baf5d62d6e46d574b5a6e43dfde698da`.

## Share-claims observations

The retained RCM Q3 original reports 7,131,213 common shares outstanding at
2026-10-03. It separately reports 212,727 time-based restricted stock awards,
254,000 performance-based restricted stock awards, 177,930 shares reserved for
the employee stock purchase plan, and no outstanding stock options for the
period. It names the Employee Stock Purchase Plan, 2014 Omnibus Equity
Compensation Plan, and 2025 Omnibus Equity Compensation Plan. The source also
reports preferred-stock status and basic/diluted share calculations.

These observations are **present research evidence**, not an admitted
cutoff-bound issuer-wide inventory. The Q3 measurement date differs from the
current CVR frozen date and requires a new issuer/security/model/cutoff tuple.
The Q3 source must still be checked for convertibles, warrants, rights, other
share classes, source completeness, and exact owner semantics.

## RCM disposition

| Required area | Status | First missing proof |
| --- | --- | --- |
| Three aligned FCFF annual roles | `unsupported` | The three retained originals fail canonical fact rebuild. The March 31 amendment retains the EFM finding. The other amendments leave the financial statement items unchanged. |
| Common shares | `present research evidence` | No public Service owner admission exists for this candidate. |
| Awards / employee purchase rights | `present research evidence` | Exact issuer-wide inventory and cutoff-bound dilution calculation are not admitted. |
| Convertibles / warrants / rights / other classes | `missing` | The retained Q3 screen does not yet prove all categories with typed owner evidence. |
| Capital bridge and non-operating assets | `missing` | No source-bound capital role release or economic-value bounds exist. |
| Market quote and policy | `missing` | No approved cutoff-bound quote source and policy bundle exists. |
| Trusted release / formal calculation / Workspace / Decimal oracle | `missing` | No candidate artifact exists. |

A focused quote-source probe for ticker `RCMT` used the existing Nasdaq
historical-close profile at
`https://api.nasdaq.com/api/quote/RCMT/historical` for the relevant October
2026 date range and returned no response bytes. The HTTP/2 request exited `92`
and the HTTP/1.1 retry exited `28` after the bounded timeout. The filing's
`$42.01` closing-price disclosure for 2026-10-02 remains a filing observation,
not a reproduced market-provider response. It therefore does not satisfy the
quote source, availability, or age policy for a formal valuation artifact.

Reopen the RCMT annual role gate when a scoped original or correction can
pass the required parser checks for three aligned periods. Any proposal to
revise the frozen cohort also needs cutoff-bound common shares, issuer-wide
claims and an eligible quote path.

## Replay receipt

Working directory `/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`
at `a22864c365571258b608f4b461cd35711e44eb3c`. Absolute paths below refer to
the retained research evidence.

```sh
research_dir=/Users/denniswong/.codex/issue-evidence/500-qualified/research/rcm-annual-closed-sources-20261228
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python "$research_dir/replay-annual-owner-gate.py"
fundamental-service/.venv/bin/python -m pytest -q fundamental-service/tests/test_sec_rebuild.py fundamental-service/tests/test_dqc_applicability.py fundamental-service/tests/test_capital_bridge_interval.py
fundamental-service/.venv/bin/python -m pytest -q fundamental-service/tests/test_retained_execution_verification.py
```

All three commands exited 0. The replay asserts the three expected
refusals. The focused suites passed 51 and 21 tests respectively. The
`annual-owner-gate.json` receipt has SHA-256
`9f91afadfa6df95666516ce9723ba9173b62d80b8eb76176c7ae94f5b5e06d34`.
The `amendment-catalog-probe.json` receipt has SHA-256
`ceb6f57929f03776eba00c582b99af98af9ddde2ae4e4971c8b53aeb9a8b085c`.

The March 31 scope and parser checks used the same source code at
`296ae9aea`. Both capture and parse commands exited 0. The saved report
still carries the EFM refusal.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python "$research_dir/capture-march31-amendment.py"
amendment_dir="$research_dir/0001437749-25-010202"
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python /tmp/parse_rcm_sec.py "$amendment_dir/xbrl-package/rcmt20241228_10ka.htm" "$amendment_dir/parser-report.json"
```

The `amendment-closure.json` receipt has SHA-256
`d8b5d657481af19a4f36ae53af291fc36be823e22830331cfdbb09369165f767`.
The date-bound `march31-amendment-validation.json` receipt has SHA-256
`456ad66ae738671259312d092b2b55bf9b03b7798278ecb3c9b4c16c356c9ac7`.
