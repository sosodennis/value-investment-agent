# TAYD FY2026 source screen

Status: **NO-GO for a frozen #500 positive tuple**. This screen uses the
already retained SEC originals and does not claim formal Service admission.

## Retained source identities

| Accession | Filing period | Retained artifact | SHA-256 |
| --- | --- | --- | --- |
| `0001376474-24-000456` | FY ended 2024-05-31 | XBRL archive | `6418d805a5a0b781e61d455f8fe65bac7fd5533a263bb26df9f36fa56bbb17fa` |
| `0001376474-24-000456` | FY ended 2024-05-31 | Primary `tayd-20240531.htm` | `bad7e896597e76e0dfe9223f80ac304c2eb21bf1b05a85e4c21d3e419a97339f` |
| `0001376474-25-000751` | FY ended 2025-05-31 | XBRL archive | `9622e60a26f306c1e7b724e43b898656dfb8f51e3c00b75da89db87d6c9ac803` |
| `0001376474-25-000751` | FY ended 2025-05-31 | Primary `tayd-20250531_10k.htm` | `5779e2206c618d4d16b9ac83942135e92451652c5742d8c4816f38ca06bf3967` |
| `0001376474-26-000567` | FY ended 2026-05-31 | XBRL archive | `e2444b55d77261df0e7235ed6e30b0960fc3d0f93aecec1e324882acb5e45aae` |
| `0001376474-26-000567` | FY ended 2026-05-31 | Primary `tayd-20260531_10k.htm` | `3ecb5c365071acb4db86af64f7c3969fe9d5e0492b7d40a4a3e4abbbd7848d20` |
| `0000096536-18-000024` | Rights agreement filed 2018-10-05 | `form8a2018.htm` | `ae3aa3b5f700e0081c2afed358420dbbe71dc75996a239dc8115656e58ef08ef` |

The source bundles and capture receipts remain in
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/tayd-annual-history-originals-20261228/`
and
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/tayd-rights-agreement-20181005/`.
The three annual periods align consecutively from 2023-06-01 through
2026-05-31. Candidate fact extraction is not release admission. The corrected
full-DTS replay parses all three originals, then refuses each report on active
DQC findings under its filing-date-bound policy. Exact report hashes and the
replay commands are in the [parser replay receipt](tayd-fcff-share-claims-source-screen-2026-05-31/README.md).

## Required-role evidence

| Role | Evidence | Disposition |
| --- | --- | --- |
| Historical operating roles | The retained candidate extraction reports USD revenue, operating income, income tax, and D&A for each of the three fiscal years. FY2024 has USD 1,149,388 PP&E purchases and a separate USD 300,000 intangible-asset purchase. | Present candidate evidence; not admitted. The parser report is not an approved annual mapping. Capex component selection and semantic admission remain unproved. |
| Common shares | FY2026 10-K's equity statement says 4,295,765 shares issued at 2026-05-31 and 1,070,762 treasury shares, implying 3,225,003 non-treasury shares. Its XBRL `us-gaap:CommonStockSharesOutstanding` fact in context `I260531` repeats 4,295,765. The cover reports 3,225,015 shares outstanding in context `I260818`. | Conflict. The XBRL outstanding fact reproduces issued shares despite the separately reported treasury shares. The arithmetic net differs by 12 shares from the August cover count. No valuation cutoff or freshness policy has been selected, so neither count is an admitted denominator. |
| Awards | The 2026-05-31 option table reports 382,445 outstanding and exercisable options, plus 232,350 options available for future grants. | Present nonempty option inventory for 2026-05-31. No approved cutoff-bound dilution calculation exists. Any future positive route consumes a qualifying quote under the current treasury-stock contract. |
| Preferred purchase rights | The FY2026 10-K lists Preferred Stock Purchase Rights as a registered class. The retained rights agreement says rights expire at close of business 2028-10-05 unless earlier redeemed. | Present instrument requiring explicit share-claims and capital disposition. It is not evidence of an empty claims inventory. |
| Other claims and capital bridge | The retained source screen has no admitted issuer-wide category disposition or complete capital-role release. | Missing. No all-holder coverage, cash/debt/lease/preferred/NCI disposition, or duplicate/overlap review has passed its owner. |
| Market policy and quote | No TAYD policy bundle or quote artifact is in these retained source packages. | Missing. |
| Formal result | No TAYD release, calculation, Workspace artifact, or independent Decimal oracle exists. | Missing. |

The first failing owner judgment is trusted annual source admission. The
full-DTS parser returns the normalized facts, but active DQC findings make the
formal integrity verifier refuse all three originals. Their FCFF facts cannot
enter a trusted three-period release. Even if that owner passes,
TAYD still needs a selected cutoff and security scope and a date-eligible
common-share denominator. The common-share XBRL conflict also needs an owner
disposition. It needs complete all-holder claims coverage including the active
rights agreement, capital-role dispositions, and the market inputs consumed
by a nonempty-option calculation.

Do not freeze TAYD as the #500 positive tuple from this evidence. The next
owner action is to run the retained three annual originals through the current
SEC parser and annual-role public entrypoint with the correct pinned
transformation and DQC profile. Stop TAYD if the parser cannot admit the
required roles or if the 2026-05-31 and 2026-08-18 share observations cannot
be reconciled to a chosen measurement date without assuming no intervening
claims activity.

## Parser replay attempt

From `/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`, the
retained parser preflight was invoked with:

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/research/tayd-annual-history-originals-20261228/dts-preflight/parse-tayd-sec.py /Users/denniswong/.codex/issue-evidence/500-qualified/research/tayd-annual-history-originals-20261228/parse-only-probes/0001376474-24-000456-tayd-20240531.htm /tmp/tayd-2024-full-parser.json
```

The original wrapper process exited 0 but printed
`ArelleParserError loaded US GAAP taxonomy has no unique pinned DQC ruleset`.
The wrapper catches parser exceptions and returns normally, so that shell
exit code is not a parser pass. `/tmp/tayd-2024-full-parser.json` was not
created. This failure came from passing the isolated primary HTML without its
extension schema and linkbases. The corrected replay uses the full retained
XBRL archive, verifies both archive and primary hashes, binds exact filing
dates to the DQC policy, preserves compressed parser reports, and exits 2 on
an active blocking finding. All three archives parse, but the reports remain
rejected by the formal integrity owner. See the [replay receipt](tayd-fcff-share-claims-source-screen-2026-05-31/README.md).
