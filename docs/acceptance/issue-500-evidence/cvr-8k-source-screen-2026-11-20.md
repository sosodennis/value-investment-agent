# CVR 8-K source screen at the retained cutoff

This bounded source screen checked the issuer submissions feed for filings
after the retained Q3 10-Q and before the retained cutoff. It does not grant a
valuation or release authority.

## Source identity

- Issuer CIK `0000019871`.
- SEC submissions feed URL `https://data.sec.gov/submissions/CIK0000019871.json`.
- Decoded submissions JSON SHA-256
  `b8a0400ba113c2cd3c1bddd0b8ff212eb61eb20f15f3907c6f8b8838ea817cf4`.
- Wire response SHA-256
  `478639016e378837240917e77ba7876031183cab9261ca853aa05bf4b2151474`.
- SEC submissions feed identified 8-K accession `0000019871-26-000028`,
  filed `2026-11-20`, primary document `cvr-20261120.htm`.
- Retained capture manifest SHA-256
  `e430e09785662cce73ffd0e50b8f58d44a512ec71e02668e4f4b9e75dc37c34b`.
- Primary 8-K SHA-256
  `c4ebcc003e3d44ab31d97649956d6f5cebf2f2d41716c6c729d75cb11da80bdc`.
- Submission text SHA-256
  `8c9121f4dbaf4a290cf3fb1416e66607fcbad00f03f6601d31be6f1e97f8f20d`.

## Disposition

The 8-K reports the planned April 1, 2027 CEO departure. It contains no
statement of shares outstanding, preferred or other share classes, awards,
options, warrants, convertibles, debt, lease liabilities, or capital terms.
It does not change the Q3 role disposition. The source remains retained as a
bounded negative screen and cannot satisfy the cutoff-bound denominator or
issuer-wide award/instrument inventory requirements.

The retained 10-Q remains accession `0000019871-26-000025`, raw SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, with
period `2026-09-30` and cutoff `2026-12-26T08:30:40.918930Z`.

## Command

The capture was performed from the Q3 capital completeness worktree with a
bounded Python `urllib` script. The SEC submissions request, filing index, and
all 14 documents listed by the filing index returned HTTP 200. No market
search was used.
