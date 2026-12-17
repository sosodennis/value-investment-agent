# V19 SEC candidate screen

This bounded screen looked for a source-backed alternative to CVR without
ranking companies by financial results. It queried SEC full text for three
equity-compensation phrases across 10-K filings dated 2023-01-01 through
2026-12-16. SEC full-text search accepts filing dates and cannot filter hits by
an exact intraday timestamp. We ended the search one day before the exact
cutoff, and use the search only for candidate discovery. The exact requests,
losslessly compressed response bodies, and
SHA-256 values are in [`manifest.json`](manifest.json) and `query-1.json.gz`
through `query-3.json.gz`. Decompress each body and compare it with the
manifest's source `sha256` value. The manifest also records each stored gzip
file's size and SHA-256.

The exact cutoff for GENC original selection was `2026-12-17T05:57:14Z`.
The runner filters annual filings by SEC acceptance timestamp and report date
before selecting the latest three. The reproducible command was:

```sh
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v19-candidate-screen/screen-candidates-v19.py --valuation-cutoff 2026-12-17T05:57:14Z --output-dir docs/acceptance/issue-500-evidence/v19-candidate-screen --user-agent-file ~/.codex/issue-evidence/504/runtime/fundamental.env
```

The command exited 0. SEC returned HTTP 200 for all three queries and for each
of the four retained GENC documents. The runner reads the configured SEC
contact identity without printing or retaining it. One repeated query first
received HTTP 500. The run retained that failed attempt separately, then the
reproducible runner completed the query with HTTP 200 and a matching source
digest.

The exact unqualified phrase "does not have any equity compensation plans or
arrangements" returned four CVR filings and no other issuer. This confirms that
CVR remains the strongest current disclosure candidate. Its latest three
annual filings still include the FY2023 accession
`0001193125-24-080560`, which the official DQC v31.0.3 profile blocked in v18.
The CVR statement therefore does not make a source-complete product positive.

The query for "no equity compensation plans or arrangements" returned GENC
filings. GENC's FY2026 10-K at accession `0001193125-26-495977` limits its
statement to plans or arrangements "previously approved by security holders".
That wording does not establish issuer-wide absence. The same filing reports
12,338,845 Common Stock shares and 2,318,857 Class B Common Stock shares. It
says the classes have equal dividend, preference, and liquidation rights, but
the stated two-class structure is outside the frozen single-security screen.
The latest three original 10-Ks and their identities are preserved in
[`genc-original-screen.json`](genc-original-screen.json). The original HTML
remains losslessly compressed as `.html.gz` files. Extracted text remains
beside each original. The manifest binds each decompressed original's hash and
each extracted text file's hash.

The search is a candidate screen, not a whole-market coverage result. It does
not classify an issuer as eligible from a phrase hit. GENC did not pass the
source-owned absence test, and its annuals have not passed the formal parser,
release, capital-bridge, dilution, or workspace gates. The CVR DQC refusal
remains the earliest unresolved positive-path judgment. Resume after the
source or validation owner supports the latest required CVR originals under the
active profile, or after a separately frozen issuer has a passing latest
original set and source-backed roles under the existing model.
