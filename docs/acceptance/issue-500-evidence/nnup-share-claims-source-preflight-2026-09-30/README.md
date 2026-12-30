# Nocopi Technologies September 30, 2026 share-claims preflight

## Decision

**NO-GO as the #500 positive candidate on the retained source set.** The
September 30 Form 10-Q reports 11,906,664 common shares and 20,000 unvested
RSUs under the 2024 Plan. It reports no preferred shares issued or outstanding.
The filing does not provide a complete same-date inventory or absence witness
for convertible instruments, warrants, subscription rights, and other claims.

The strongest apparent absence source is Exhibit 10.1 to the May 21, 2026 8-K,
accession `0001079973-26-000713`. Its purchase agreement says no options,
warrants, other acquisition rights, or convertible/exchangeable/exercisable
securities were outstanding. The document is explicitly titled `FORM OF STOCK
PURCHASE AGREEMENT`. Its representations are not an executed issuer
certification. It is dated May 18, 2026 and cannot establish September 30
status. This contract does not satisfy the public issuer-wide coverage owner.

The first unproved claims category is `convertible_instruments` in the
public-owner category order. The RSU count is an enumerated September 30
observation, not proof that all equity-award classes are exhausted. No
positive-candidate tuple is frozen, and no #500 acceptance item is newly
checked.

## Retained source identities

| Source | Exact identity | Measurement / date | Share-claims evidence | Raw SHA-256 | Owner |
| --- | --- | --- | --- | --- | --- |
| 8-K Exhibit 10.1 | Accession `0001079973-26-000713`, `ex10x1.htm` | Form dated 2026-05-18; filed 2026-05-21 | Contract form says 11,081,509 common shares, no preferred shares, and no outstanding options, warrants, acquisition rights, or convertible securities. It is a form, not an executed representation. | `6f3432f29b858cd1aab08f68bb83363a1768fa26071ab782718c7d312ab836ff` | Issuer-wide share-claims owner |
| Form 10-Q | Accession `0001079973-26-001085`, `nnup_10q-063026.htm` | Balance sheet 2026-06-30; filed 2026-08-13 | 11,743,364 common shares; 41,930 unvested RSUs under the 2024 Plan; none of 3,000,000 authorized preferred shares issued/outstanding. No complete all-holder instrument inventory. | `a33c07283dccd63fb1d4a1d617d39db6e427cd319fac17ed26a104a87d4cbe52` | Common-share and share-claims owners |
| Form 10-Q | Accession `0001079973-26-001472`, `nnup_10q-093026.htm` | Balance sheet 2026-09-30; filed 2026-11-12 | 11,906,664 common shares; 20,000 unvested RSUs under the 2024 Plan; none of 3,000,000 authorized preferred shares issued/outstanding. No complete all-holder instrument inventory. | `0ccff77c815f75e00258e77c87791ced30550a0618810515429d3d5b2495108b` | Common-share and share-claims owners |
| SEC submissions index | CIK `0000888981`, captured 2026-12-29 | Filing history through 2026-12-15 | Identifies the Q2/Q3 reports and intervening issuer filings. Filing silence does not extend the form purchase agreement's May 18 representation to September 30. | `477f92876fcf6c64424c950b6529d797f31fb003bfc435b0d1f450162bc610c3` | Filing-scope owner |

The deterministic verifier rechecks the four raw hashes, the agreement's `FORM
OF` status, and the exact-period Q3 share/RSU/preferred observations. It exits 0
for the reproducible NO-GO disposition. It does not create a release or
coverage artifact.

## Role disposition

| Role | Status | Period / unit | Exact source / artifact | Owner disposition |
| --- | --- | --- | --- | --- |
| `common_shares_outstanding` | Present as a source observation; owner admission not run | 2026-09-30 instant; 11,906,664 shares | `SEC:0001079973-26-001472:nnup_10q-093026.htm`; SHA `0ccff77c815f75e00258e77c87791ced30550a0618810515429d3d5b2495108b` | Common-share owner must bind the 10-Q fact and security scope through the public entrypoint. |
| `convertible_instruments` | Missing / unsupported | 2026-09-30 instant; instrument count / terms | No exact-date source. May 18 Exhibit 10.1 is an unexecuted form. | First abstaining required claims category. Stop positive-candidate processing here. |
| `equity_awards` | Present but incomplete | 2026-09-30 instant; 20,000 RSUs | `SEC:0001079973-26-001472:nnup_10q-093026.htm`; same raw SHA above | Award owner needs a complete inventory across the category, including options and other awards. The RSU count is not an absence witness. |
| `other_share_claims` | Unsupported | 2026-09-30 instant | No executed issuer-wide source | Share-claims owner cannot inherit the form's May 18 wording. |
| `other_share_classes` | Preferred absence reported; category-wide admission unverified | 2026-09-30 instant; 3,000,000 authorized preferred, zero issued/outstanding | `SEC:0001079973-26-001472:nnup_10q-093026.htm`; same raw SHA above | Public owner must admit the exact balance-sheet evidence and determine whether other classes are fully covered. |
| `rights` | Unsupported | 2026-09-30 instant | No executed issuer-wide source | Share-claims owner cannot inherit the form's May 18 wording. |
| `warrants` | Unsupported | 2026-09-30 instant | No executed issuer-wide source | Share-claims owner cannot inherit the form's May 18 wording. |

## Reproduction

Working directory
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/nnup-share-claims-source-preflight-2026-09-30/verify-preflight.py
```

The Q2/Q3 SEC originals are retained as deterministic gzip files in `originals/`; the verifier decompresses them and validates the raw-source SHA-256 values above. Their URLs are
[the May 21 8-K exhibit](https://www.sec.gov/Archives/edgar/data/888981/000107997326000713/ex10x1.htm),
[the June 30 10-Q](https://www.sec.gov/Archives/edgar/data/888981/000107997326001085/nnup_10q-063026.htm),
[the September 30 10-Q](https://www.sec.gov/Archives/edgar/data/888981/000107997326001472/nnup_10q-093026.htm),
and [the SEC submissions index](https://data.sec.gov/submissions/CIK0000888981.json).
