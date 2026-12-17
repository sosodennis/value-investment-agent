# V20 WHLT candidate screen

This screen followed the frozen SEC phrase search with one candidate, Chase
Packaging Corp. (CIK `0001025771`, ticker candidate `WHLT`). The frozen model
was `fcff_dcf-v2`, cutoff `2026-12-17T08:22:00Z`, and latest three annual
periods `2025-12-31`, `2024-12-31`, and `2023-12-31`. The query used SEC filing
dates from 2023-01-01 through 2026-12-16. It is candidate discovery only.

Run the capture with:

```sh
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v20-candidate-screen/capture-whlt-v20.py --valuation-cutoff 2026-12-17T08:22:00Z --output-dir docs/acceptance/issue-500-evidence/v20-candidate-screen --user-agent-file ~/.codex/issue-evidence/504/runtime/fundamental.env
```

The runner exited 0. SEC returned HTTP 200 for the search, submissions record,
and three annual originals. The [manifest](manifest.json) binds the date-bounded
search response, submissions data, original filing bytes, extracted text, and
their compressed storage hashes. Reproduce the checks by decompressing each
`.gz` source and comparing the source and stored hashes.

The latest three originals are:

- FY2025 accession `0001477932-26-001702`, accepted 2026-03-30.
- FY2024 accession `0001477932-25-002339`, accepted 2025-04-01.
- FY2023 accession `0001477932-24-002131`, accepted 2024-04-15.

The original 2025 10-K at
[`whlt-2025-12-31-10k.html.gz`](whlt-2025-12-31-10k.html.gz) says the company
liquidated the assets from its former packaging business in 1997. It says the
company has no operations or revenue and that management seeks a merger partner
or acquisition. That issuer archetype does not fit the frozen FCFF DCF case.
The candidate was rejected before parser validation, source preparation,
capital coverage, release, calculation, or workspace acceptance.

The same 10-K says, "There are no equity compensation plans which have been
approved by the Company's stockholders." That statement does not establish
that the company has no equity arrangements. The filing also reports 6,909,000
warrants outstanding at December 31, 2025, with a stated exercise price of
USD 0.15 and scheduled expiration in March 2026. Because the valuation cutoff is
after that expiration date, the annual original does not establish the exact
valuation-date warrant status. No warrant amount was inferred at the cutoff.

The frozen criteria and rejection are recorded in
[`freeze.json`](freeze.json). This candidate does not replace CVR as the first
unresolved positive-path judgment. CVR FY2023 accession
`0001193125-24-080560` remains blocked by the active DQC profile before the
source-owned coverage evaluator. Restart the CVR path if the source or
validation owner supports the latest required originals under the active
profile, or freeze another issuer whose operating model, latest originals,
capital evidence, and dated share scope meet the existing requirements.
