# Precision Optics September 30, 2026 source preflight

This is a bounded source preflight for Precision Optics Corporation (`POCI`,
CIK `0000867840`, SIC `3845`). It is not an admitted share-claims artifact,
trusted release, formal calculation, or positive #500 result.

## Proposed tuple

- Measurement date: `2026-09-30`
- Security: `POCI`
- Model candidate: `fcff_dcf-v2`
- Q3 common shares: `10,994,430`

## Retained originals

| Source | Accession / period | Raw SHA-256 | Use |
| --- | --- | --- | --- |
| FY2024 10-K | `0001683168-24-006760`, 2024-06-30 | `13eceda51d13d7ff96c105a518d88e862086c8a3c298fe05cdaedda97abf54ac` | Annual FCFF source screen |
| FY2025 10-K | `0001683168-25-007305`, 2025-06-30 | `5b2c1a0867bc5b49201536cfb67fb02b37468a34258b2c9b2abc27991cdaea5c` | Annual FCFF source screen |
| FY2026 10-K | `0001683168-26-007462`, 2026-06-30 | `40c0836d77f763461409f8297bc1a8a6e5d2007aa819c995ef1535a6a70fe0cc` | Annual FCFF source screen |
| Q3 10-Q | `0001683168-26-008853`, 2026-09-30 | `1c2b3834e41c9985459a58585a5edfff0e4b7e9b262174cf0d801d587b466234` | Common shares, awards, warrants, Q3 financial facts |

## Role disposition at September 30, 2026

| Required role | Status | Source observation | Disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present | Balance sheet reports `10,994,430` issued and outstanding shares at 2026-09-30. | Candidate fact only. Public automatic mapping and release admission have not run. |
| `equity_awards` | Present and non-empty | Q3 option roll-forward reports `1,709,909` options outstanding, weighted-average exercise price `$4.81`, and weighted-average contractual life `6.50 years`. | Strong candidate inventory evidence. Grant-level terms and public dilution admission remain unverified. |
| `warrants` | Present and non-empty | Q3 reports `159,722` underwriter warrants, exercise price `$4.21`, expiration March 27, 2031, and all outstanding/unexercised at 2026-09-30. | Strong candidate inventory evidence. Public owner admission remains unverified. |
| `convertible_instruments` | Unresolved | Q3 does not provide a dated issuer-wide absence witness or convertible-instrument inventory. | First unproved required role. Do not infer zero from silence. |
| `rights` | Unresolved | No complete same-date rights disposition is established by this source. | No absence inferred. |
| `other_share_claims` | Unresolved | No complete all-holder disposition is established. | No absence inferred. |
| `other_share_classes` | Candidate single-class evidence | Balance sheet presents one common-stock class and no preferred-stock line. | Structural evidence only. Public class-scope admission remains unverified. |

The Q3 source is stronger than an empty-award candidate because it gives exact
same-period options and warrants quantities and terms. It still cannot be
frozen as a positive tuple until the public share-claims owner admits every
required category, especially convertible instruments, rights and other
claims. A non-empty award inventory will also require an eligible quote under
the existing treasury-stock dilution policy.

The three annual filings contain operating cash-flow statements for the
FY2024-FY2026 history window. This preflight does not claim that the FCFF
roles have passed annual mapping, tax, capex, D&A, market policy or release
owners.

## Reproduction

```sh
fundamental-service/.venv/bin/python \
docs/acceptance/issue-500-evidence/poci-share-claims-preflight-2026-09-30/verify_preflight.py
```

Expected output begins with `PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO`. The
verifier checks all four raw and compressed hashes and the Q3/annual source
anchors. It does not call Service, release, calculation, Workspace or Decimal
entrypoints.

## Next owner action and stop condition

Run the retained Q3 source through the public issuer-wide share-claims and
award-evidence entrypoints. Preserve exact fact IDs, grant/warrant terms,
source hashes, periods and cutoff. Stop the candidate if convertible
instruments, rights or other claims cannot be admitted without inferring
absence. If share claims pass, independently verify the quote policy, three
annual FCFF roles, capital bridge, market policy and release before freezing a
positive tuple.
