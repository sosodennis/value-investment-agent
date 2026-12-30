# PCSV share-claims source screen

## Decision

**NO-GO for issuer-wide share-claims coverage.** PCSV has a recent common-share
observation and an explicit preferred-share zero at 2026-09-30. Its 2026 Q3
filing does not provide an exact-date, all-holder inventory or absence witness
for equity awards, convertibles, warrants, rights, and other share claims.
The Q2 statement that no dilutive instruments were outstanding applies to
2026-06-30 and cannot be carried forward to September 30. The public
share-claims owner has not admitted this candidate.

The 2026 Q3 10-Q reports 9,484,430 common shares outstanding at September 30,
2026 and 9,475,497 shares on its November 13 cover page. It reports no
preferred shares issued or outstanding at September 30. Equal basic and
diluted weighted-average EPS inputs are not an all-holder absence witness.
The FY2026 10-K also describes quarterly awards of 1,667 restricted common
shares to a director after the reverse split. Those issued or pending shares
need to reconcile to the denominator and do not establish the status of other
holders or instruments.

The first unproved judgment is the complete same-date all-holder inventory
for equity awards and the remaining share-claim categories at 2026-09-30.
Stop this candidate unless an exact-date source can change that disposition.

## Retained sources

| Source | Accession / identity | Filed / reported date | Relevant evidence | Raw SHA-256 | Owner |
| --- | --- | --- | --- | --- | --- |
| PCSV Form 10-Q | `0001493152-26-051599`, `form10-q.htm` | Filed 2026-11-13; balance sheet 2026-09-30; cover shares 2026-11-13 | 9,484,430 common shares outstanding and no preferred shares issued/outstanding at 2026-09-30; 9,475,497 common shares on 2026-11-13 cover; no complete all-holder claims statement | `31981fbc8bde4c7bde705b733f8dfa31f96f5bcb163b235cfe1348e2dc10106d` | Common-share owner; share-claims owner remains unpassed |
| PCSV Form 10-Q | `0001493152-26-038113`, `form10-q.htm` | Filed 2026-08-14; balance sheet 2026-06-30 | Says no outstanding dilutive instruments at 2026-06-30 and 2025-06-30; does not bind 2026-09-30 | `3d7bc1437eb4ab6dd0f452c3f9c4bcf4c1d4d0191dbf78f1c446433e8d750eb9` | Share-claims owner |
| PCSV Form 10-K | `0001493152-26-030242`, `form10-k.htm` | Filed 2026-06-26; balance sheet 2026-03-31 | Reports no preferred shares and no outstanding warrants or options at 2026-03-31; later describes quarterly restricted common-share compensation for a director | `d7c014015437b3cc78aadf5c413a754076294ea10716f75dc71deb60ab3bb828` | Share-claims and equity-award owners |
| PCSV SEC submissions index | CIK `0001122020` | Captured 2026-12-29 | Lists issuer filings through 2026-11-13, including the Q3 filing | `5fc374630a3a6c06fca41b4e4471bca1124e126fd95deed4948d8b3eaa382b82` | Filing-scope owner |

The compressed retained Q3 10-Q SHA-256 is
`6e79c48a13ed5d98592734ba325af2e1e1e8ced1e04393896ad82b2913a0dd7e`.
The compressed retained FY2026 10-K SHA-256 is
`106aa36e680d63a05ff69be4677c843fa7c5fcfb3d42b778cbe8edf5417e6992`.

## Reproduction

Working directory:
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

The originals were retrieved from SEC with Python `urllib.request`,
`User-Agent: Valuation Research contact research@openai.com`,
`Accept-Encoding: identity`, and a 15-second timeout. Each HTTP response was
200. The raw source hashes above were checked before deterministic gzip
retention. The originals are retained in
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/pcsv-share-claims-20261229/originals`.
[Q3 10-Q](https://www.sec.gov/Archives/edgar/data/1122020/000149315226051599/form10-q.htm),
[Q2 10-Q](https://www.sec.gov/Archives/edgar/data/1122020/000149315226038113/form10-q.htm),
[FY2026 10-K](https://www.sec.gov/Archives/edgar/data/1122020/000149315226030242/form10-k.htm),
[SEC submissions](https://data.sec.gov/submissions/CIK0001122020.json).

```sh
pcsv_originals=/Users/denniswong/.codex/issue-evidence/500-qualified/research/pcsv-share-claims-20261229/originals
shasum -a 256 "$pcsv_originals"/*
gzip -dc "$pcsv_originals/0001493152-26-051599-form10-q.htm.gz" | shasum -a 256
gzip -dc "$pcsv_originals/0001493152-26-030242-form10-k.htm.gz" | shasum -a 256
```

The retained-file and decompressed-raw checks exited 0 and matched the digests
above. The SEC submissions index is a December 29 capture. No cutoff was
frozen for this preflight.

The owner's absence matcher recognizes the dated comparative warrants/options
sentence for `warrants` on both dates stated in the sentence. It does not
recognize a complete `equity_awards` absence from that sentence. The source
check used the matcher and did not submit a PCSV coverage artifact. The
focused public-verifier case passed five synthetic tests in 1.70 seconds.

The owner requires a September 30 all-holder witness for the remaining
categories, plus reconciliation of the director's restricted-share issuances
against the common-share denominator. An earlier measurement date, equal
basic and diluted EPS, or a director-only disclosure leaves those conditions
unresolved.
