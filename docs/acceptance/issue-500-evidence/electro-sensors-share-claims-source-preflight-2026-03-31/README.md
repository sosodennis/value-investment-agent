# Electro-Sensors March 31, 2026 share-claims preflight

## Decision

**NO-GO for a frozen #500 candidate tuple on the retained SEC sources.** The
merger agreement contains a precise March 31 capitalization statement. It
reports 3,532,423 common shares, no treasury shares, 110,000 options with a
USD 4.19 weighted-average exercise price, and 52,500 shares underlying RSUs.
The Q1 10-Q corroborates the common shares and award counts. The 2025 10-K
reports 160,000 options at December 31 and the Q1 filing reports 50,000 option
exercises, reconciling to 110,000 options at March 31.

The agreement says its undisclosed Schedule 3.2(a) contains the complete
award-by-award list, including grantee, share count, plan, grant date, vesting,
each option's exercise price, and expiration. The SEC filing index lists no
Schedule 3.2(a). Aggregate option count and weighted-average strike do not
establish the exact option tranches required by the dilution owner.

The agreement also contains a broad no-other-rights representation, but it is
dated April 20, 2026. It does not bind all-holder absence to the March 31
measurement instant. The first unproved claims category at March 31 is
`convertible_instruments`. Separately, exact `equity_awards` terms remain
unresolved. This is the strongest concrete contract source screened in this
pass. It does not establish a positive valuation. No #500 acceptance item is
newly checked.

## Role disposition

| Role | Status | Period / unit | Exact source / artifact | Owner disposition |
| --- | --- | --- | --- | --- |
| `common_shares_outstanding` | Present as a source observation | 2026-03-31 instant; 3,532,423 shares | Merger agreement Exhibit 2.1, accession `0000897101-26-000148`, SHA `b6073f04e448d928a1d2e1be025e717937b38c0e8a6412ed06b33c6ccfc428ad`; Q1 10-Q, accession `0001554855-26-001042`, SHA `5be1da62b1866ac6d426cc8efbb273efd9c92447d10393c4631d0d8038342eb4` | Common-share owner must admit the selected fact and security scope. |
| `convertible_instruments` | Unsupported at exact measurement date | 2026-03-31 instant; instrument count and terms | Merger agreement's broad no-other-rights clause is as of April 20. No same-date absence witness was retained. | First unproved issuer-wide claims category. Stop positive-candidate processing. |
| `equity_awards` | Present but incomplete | 2026-03-31 instant; 110,000 options and 52,500 RSUs | Merger agreement Exhibit 2.1 and Q1 10-Q above. Agreement says Schedule 3.2(a) contains the complete per-award inventory and option terms, but the schedule is not in the SEC filing index. | Dilution owner lacks exact grant-level terms. Aggregate count and weighted-average strike are insufficient. |
| `other_share_claims` | Unsupported at exact measurement date | 2026-03-31 instant | Agreement's broad representation is dated April 20. | Share-claims owner cannot backdate the later statement. |
| `other_share_classes` | Common-only capitalization reported | 2026-03-31 instant; 10,000,000 common authorized; no treasury shares | Merger agreement Exhibit 2.1, same SHA above. | Public owner must admit the exact-period class scope. |
| `rights` | Unsupported at exact measurement date | 2026-03-31 instant | Agreement's no-rights wording is dated April 20. | Share-claims owner cannot backdate the later statement. |
| `warrants` | Unsupported at exact measurement date | 2026-03-31 instant | Agreement's no-warrants wording is dated April 20. | Share-claims owner cannot backdate the later statement. |

## Retained source identities

| Source | Exact identity | Filed / report date | Raw SHA-256 |
| --- | --- | --- | --- |
| SEC submissions index | CIK `0000351789`, captured 2026-12-29 | Captured 2026-12-29 | `a5b50ced6ea7fe7ff82d03143d88fc77c17db65e935acfd21a46961114f40aa2` |
| 2025 Form 10-K | Accession `0001554855-26-000455`, `else-20251231.htm` | Filed 2026-03-30; year ended 2025-12-31 | `d570e63e89572d9c75792d0be10a80b0ae55312b41f561191001623811ab8c08` |
| Initial merger 8-K | Accession `0001554855-26-000735`, `else-20260420.htm` | Filed 2026-04-24; report date 2026-04-20 | `bf0b03a09176109c2c105620f91a200016b462980101f3c90878b9bd3e75026a` |
| Merger agreement Exhibit 2.1 | Accession `0000897101-26-000148`, `a04242026_ex2-1.htm` | 8-K/A filed 2026-04-27; agreement dated 2026-04-20 | `b6073f04e448d928a1d2e1be025e717937b38c0e8a6412ed06b33c6ccfc428ad` |
| 8-K/A filing index | Accession `0000897101-26-000148`, `index.json` | Filed 2026-04-27 | `64d91442b49a92f5f5b1f60f71d7ea891558bc038d519d2578a690b3268d6919` |
| Voting agreement Exhibit 10.1 | Accession `0000897101-26-000148`, `a04242026_ex10-1.htm` | Filed 2026-04-27; form has blank date/signature fields | `abbb5dc5b40468ddcd8004536eef1d221b48fa1db8d8e0bed782a3b80b9d4582` |
| Q1 Form 10-Q | Accession `0001554855-26-001042`, `else-20260331.htm` | Filed 2026-05-14; balance sheet 2026-03-31 | `5be1da62b1866ac6d426cc8efbb273efd9c92447d10393c4631d0d8038342eb4` |

The Q1 filing index lists the merger agreement and a voting agreement. It does
not list Schedule 3.2(a). The voting agreement is itself a form with blank
shareholder and award fields.

## Reproduction

Working directory
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/electro-sensors-share-claims-source-preflight-2026-03-31/verify-preflight.py
```

The verifier decompresses the deterministic gzip originals, validates each
raw-source SHA-256, checks the March 31 shares and awards, confirms the missing
Schedule 3.2(a) in the filing index, and records the first unproved category.
It exits 0 for the reproducible NO-GO result. It does not create a release or
issuer-wide claims artifact.
