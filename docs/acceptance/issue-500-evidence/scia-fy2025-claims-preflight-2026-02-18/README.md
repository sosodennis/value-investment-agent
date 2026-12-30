# SCIA FY2025 share-claims source preflight

## Disposition

SCI Engineered Materials is not selected as the complete positive control on
this source set. The audited 2025 Form 10-K provides an exact December 31,
2025 common-share statement, says no preferred shares were outstanding, and
says the expired 2011 stock-option plan had no outstanding options. Its
non-condensed balance sheet also supports the structural one-common-class
owner rule.

The existing public share-claims passage matcher now recognizes the paired
dated statements of no debt and no preferred shares as an absence witness for
`convertible_instruments`. Replaying the retained original advances the first
unproved category to `equity_awards`. The filing reports no outstanding stock
options and an expired stock-option plan. It does not provide a complete
explicit all-holder absence witness for every award type.
The formal release-bound share-claims entrypoint has not been run, so this
remains a source preflight and is not admission evidence.

## Candidate scope reviewed

- Issuer: SCI Engineered Materials, Inc., CIK `0000830616`, SIC `3620`
- Model candidate: `fcff_dcf-v2`
- Proposed measurement date: `2025-12-31`
- Proposed cutoff used only for this source screen: `2026-02-18T08:30:00Z`
- Candidate tuple: not frozen

The 2025 Form 10-K was accepted by SEC on `2026-02-17T13:04:26Z`, before the
proposed cutoff. Its cover reports 4,483,407 common shares outstanding on
February 16, 2026. The annual report's separate December 31, 2025 holder
statement reports 4,483,407 shares issued and outstanding at that measurement
date. Its balance sheet reports 4,583,407 shares issued and 100,000 treasury
shares. The filing states that no preferred shares were outstanding at
December 31, 2025 and that no stock options were outstanding then. The option
plan had expired. These disclosures support a source lead, but they do not
complete all seven share-claims categories.

## Source identity

- Filing: Form 10-K, accession `0001104659-26-015820`
- SEC URL: <https://www.sec.gov/Archives/edgar/data/830616/000110465926015820/scia-20251231x10k.htm>
- Original SEC response SHA-256:
  `30d11ae510211a37c780d7d6d3745c941335e97bf68e1ba276e8104f8d715ed4`
- Retained gzip SHA-256:
  `1068af94f46d02d3b3f54d1cec1b4f2f5680c050f181f628ca733abadda54982`
- SEC submissions response captured 2026-12-29 SHA-256:
  `39c0780f9bdbf9c77d2b7ba7eff33b43e5a9363710e7d785068d2e5b39ebdfd0`

The submissions index lists a February 10 8-K and its February 10 amendment,
the February 13 Schedule 13D/A, and the February 17 10-K before the proposed
cutoff. The 8-K amendment corrects a press-release title. The 13D/A reports one
beneficial owner's sales and holdings and is not an issuer-wide claims
witness. Their SEC response hashes are `d57906e00d186be0e33ee1e8a7a78d1ceb24b6b865ef77ee67fc785a4ef940d8`,
`f785ac083feed9933511c81f7088be6f8cdd28c97d70bd34b6a0b77706143d28`, and
`e193791fcef6e5ef550d14daaed94dcb82a4f80cc4d66435c26af61cb3451248`,
respectively. These three filing bodies were inspected in memory and are not
retained source-admission artifacts.

## Reproduction

Run from the PR worktree root

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/scia-fy2025-claims-preflight-2026-02-18/verify-scia-fy2025-preflight.py
```

The verifier decompresses the retained original, checks its raw SHA-256,
extracts the dated balance-sheet and option/preferred disclosures, and calls
the existing owner passage matcher. It reports paired no-debt/no-preferred
absence witnesses, then identifies `equity_awards` as the first unproved
category and exits 0 for the reproducible NO-GO preflight. It does not perform
Arelle parsing, source release admission, a capital calculation, or Workspace
acceptance.

The verifier command exited 0 from the PR worktree root. The five affected
Service suites also passed 198 tests in 8.96 seconds after the share-class
owner change. The engineering-runbook test suite passed 20 tests in 3.46
seconds, its checker found 100 local references with 0 errors, and
`git diff --check` exited 0. These results do not admit this candidate's
missing convertible-instrument category.

## Owner correction retained at PR #684

The public owner previously treated the comparative EPS table's `5,945`
options for 2024 as a current-year conflict for December 31, 2025. The owner
now recognizes the current-year zero in that table while preserving conflicts
for a current-year positive count. It also ignores plan-authority language such
as an expired plan or permission to grant options when no outstanding count is
stated. This correction does not admit SCIA. The exact-date all-holder award
absence witness is still missing, and the candidate remains NO-GO at
`equity_awards`.
