# v18 formal-source diagnostics

This evidence is a continuation of the CVR `fcff_dcf-v2` attempt. It records the
exact Service outcome and preserves the preceding v17 invalid-cutoff control.
It does not extend or rewrite retained annual mapping qualification v10; its
files are kept outside `retained-execution-v10/`.

## Frozen request and runtime

- Issuer: Chicago Rivet & Machine Co., CIK `0000019871`, common security `CVR`.
- Model: `fcff_dcf-v2`; valuation cutoff `2026-12-17T00:54:00Z`.
- Source configuration digest: `277f7def767133c3da19820163bed3e90e356694b183355990b562728a36d401`.
- Source revision declared to the Service: `0c39b64fb0964ee1075a3aa8b15ce1d96b828813`.
- Original count: three, the current candidate minimum for the provisional route.
- Parser profile: `sec-efm-us-dqc-v31.0.3`, taxonomy manifest
  `issue612-sec-ad77a4354c95`, taxonomy digest
  `ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`.
- Exact runtime tuple: [runtime-v18.json](runtime-v18.json). The initial cleanup
  query used a mismatched project name. The corrected scoped cleanup is in
  [runtime-cleanup-v19.json](runtime-cleanup-v19.json).

The retained annual discovery selected 2025, 2024, and 2023 originals. The
first two validations passed. The FY2023 original at accession
`0001193125-24-080560` produced no original identity: the official SEC EFM/DQC
validation recorded 48 findings, 18 blocking across five active DQC codes. Its
retained rejection artifact is
`sec-ingestion-rejection-000119312524080560-86e8f913b3aca9eb344e62bca59bf03564f6b07913a62d7336e9e073a01222c2`.
It binds raw response SHA-256
`c2621ab5c53efabbb9a8f7b0bee8c39201286e4729e825c5c78ac9f805359d78`, the
accession-matched archive member / parser input SHA-256
`405c67db81cf8015601c5fac98031d578bc5aea82b04fde9d51e1509a372fbff`, and 479
normalized facts. Blocking codes and counts are in
[artifact-diagnostics-v18.json](artifact-diagnostics-v18.json).

## Observed Service stages

The v18 `issuer_preparation_runner` command exited 0 because the Service
returned a classified blocked outcome. `original-preparation` contains the two
validated period identities and the blocked 2023 validation. The source-plan
compiler wrote an `original-source-plan` artifact with `plan=null`. It reports
`ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING` and `PARSER_VALIDATION_BLOCKED`.
Therefore v18 stopped after source-plan compilation. It did not prepare
accounting roles, evaluate the #674 coverage producer, acquire market-policy
sources, publish a release, calculate a bridge, or reach the workspace. It is neither a capital-role refusal nor a market-source
refusal.

The v17 attempt used `2026-12-17T01:00:00Z` and exited 2 with
`ANNUAL_VALUATION_TIME_INVALID`; it is an invalid harness cutoff and is not a
Service source result. Both v17 and v18 outputs, stderr files, and command
receipts are kept in this directory.

The authenticated read script
[`read-v18-artifact-diagnostics.py`](read-v18-artifact-diagnostics.py) uses the
Service artifact GET route and emits no tokens or raw validation payloads. The
actual run made 14 artifact GETs for the annual-discovery, preparation,
source-plan, three validation, and parser-rejection artifacts; each returned
HTTP 200. Every content hash matched its service metadata. The script also
checks the preparation-to-annual and preparation-to-validation references, the
FY2023 failure-evidence reference to the parser rejection, and the source-plan
reference back to preparation against dependency hashes. The output retains
each checked edge.

A second direct parse staged the complete accession-matched XBRL ZIP (the HTML
member plus issuer schema and calculation/definition/label/presentation
linkbases) and applied the pinned filing-date applicability context. It exited
0. The independent report matched the Service artifact's normalized fact
semantic digest exactly (`e92694f1…cc88`), all 48 finding count, and the exact
18 active blocking findings by code and multiplicity. The unique active rules
cover: five calculation-weight findings in cash-flow reconciliation; one
restricted-cash opening/closing balance finding; four mixed ASC 605/606
customer-advance facts; five concentration-risk dimension omissions; and three
lease transition-tag findings. The [parser report replay](parser-report-replay-v18.json)
retains individual rule messages, the fact semantic digest, filing context,
profile, source hashes, and independent and official parser-action replay
digests. The direct report's full parser replay digest does not match either
official digest, so this is a source/fact/finding reproduction, not an exact
parser-action replay identity. It does not replace the official Service
refusal or authorize a positive valuation.

## First unproved judgment and restart condition

The first unproved judgment is whether a three-original identity set for this
issuer/model/cutoff can pass the installed source validation owner. The latest
formal Service result stops before there is a complete identity set; its
blocking DQC errors must not be waived by the frontend, a status flag, an old
statement publication, a Yahoo quote, or a manual reviewer key. No evidence in
v18 supports a claim that CVR lacks any capital role. The plan output is a
source-identity/parser refusal, not a capital-role refusal.

Restart after the owning source or validation policy resolves or supports this
cutoff-bound three-original set without waiving applicable DQC errors, or a
different issuer/model has a source-backed eligible set already allowed by the
declared filing policy. Then resume the named source plan. Only if that run
proves a required capital role unavailable should the existing #674 owner slice
be extended. After source-owned coverage, market inputs, release and provisional
calculation readiness pass, produce the actual workspace result and compare
every official EV/equity/share/per-share amount with the independent Decimal
oracle. Keep #500 and its blockers open until that positive flow and every
remaining acceptance item pass.
