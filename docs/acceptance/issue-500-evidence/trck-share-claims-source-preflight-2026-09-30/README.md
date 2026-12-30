# Track Group September 30, 2026 share-claims preflight

## Decision

**NO-GO for a frozen #500 positive-candidate tuple at the warrants owner.**
Track Group's FY2026 10-K is a timely, detailed source for the September 30
capitalization. It reports 46,065,185 common shares, zero outstanding
preferred shares, and no options under the 2012 or 2022 plans. It also
enumerates a 750,000-share PIPE warrant inventory and a prefunded Chatham
warrant.

The same 10-K gives two different September 30 counts for the Chatham
prefunded warrant. Its narrative says the warrant became exercisable for
1,200,389 shares after the August 21 restricted-stock grants. Its financial
note table labeled as the warrant count outstanding on September 30 reports
1,079,108 shares. The source gives terms for both accounts but does not
reconcile this 121,281-share difference. The public issuer-wide share-claims
owner cannot admit a single exact warrant inventory while the source conflicts.

The first failing required role is `warrants`. This is a useful real-source
negative control for the public owner, but it is not a positive valuation
candidate. No acceptance item is newly checked and no tuple is frozen.

## Role disposition

| Role | Status | Period / unit | Exact source / artifact | Owner disposition |
| --- | --- | --- | --- | --- |
| `common_shares_outstanding` | Present as source fact | 2026-09-30 instant; 46,065,185 shares | Accession `0001437749-26-040556`, `trkg20260930_10k.htm`; SHA-256 `9b958377aae273b9114044395e7c5b2bf488690928570433dea144c0bdc3b53d` | Common-share owner must bind the instant, security, and equity bridge. |
| `convertible_instruments` | Series A absence reported; complete convertible scope unverified | 2026-09-30 instant; 0 issued/outstanding Series A preferred; 1,200,000 authorized/designated | Same 10-K raw source | Public owner must admit the zero balance and other instrument scope. |
| `equity_awards` | Present / non-empty and incompletely classified | 2026-09-30 instant; 4,729,998 restricted stock award shares issued in FY2026; plan options zero at 9/30 | Same 10-K raw source | Award owner must reconcile issued awards to common shares and any still-unvested claims. |
| `other_share_claims` | Outstanding warrant terms reported; source conflict | 2026-09-30 instant; 1,079,108 or 1,200,389 Chatham prefunded shares, plus 750,000 PIPE warrant shares | Same 10-K raw source | First failing category is the Chatham warrant count conflict. Stop positive processing. |
| `other_share_classes` | Preferred zero reported; category scope unverified | 2026-09-30 instant; 20,000,000 authorized preferred, zero outstanding | Same 10-K raw source | Public owner must verify the exact-period class scope. |
| `rights` | Not independently adjudicated after the warrant conflict | 2026-09-30 instant | Same 10-K raw source | Stop at the first failing role. |
| `warrants` | Conflict | 2026-09-30 instant; 1,079,108 versus 1,200,389 Chatham warrant shares | Same 10-K raw source | Public owner must refuse exact inventory until the issuer source reconciles the two counts. |

The nonzero warrant inventory includes 750,000 PIPE warrant shares at USD 0.35
with ten-year terms and Chatham prefunded shares at USD 0.0001. The disclosed
source also states that the prefunded share amount adjusts following equity
grants. That mechanism makes the two reported Chatham counts material to the
diluted-share bridge.

## Source identity

| Filing | Exact identity | Filed / reported date | Raw SHA-256 |
| --- | --- | --- | --- |
| FY2026 Form 10-K | Accession `0001437749-26-040556`, `trkg20260930_10k.htm` | Filed 2026-12-22; fiscal year ended 2026-09-30 | `9b958377aae273b9114044395e7c5b2bf488690928570433dea144c0bdc3b53d` |
| SEC filing index | Accession `0001437749-26-040556`, `index.json` | Captured 2026-12-29 | `68c6e9058623f3b0d027397d23cded7a20e9814afd4b7a5eb6794ad24aa3d497` |
| SEC submissions index | CIK `0001045942` | Captured 2026-12-29 | `fa3ba47ebe348752f8cca5b31ec905a0e3dab0b2e8bbee0395e8b1520d224b50` |

The full raw 10-K, deterministic gzip-retained, is in `originals/`.

## Reproduction

Working directory
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/trck-share-claims-source-preflight-2026-09-30/verify-preflight.py
```

The verifier checks the 10-K and index hashes, exact-date common/preferred
balances, plan options statement, both warrant counts, and their two different
figures. It exits 0 for the reproducible NO-GO result. It does not create a
release or share-claims artifact.
