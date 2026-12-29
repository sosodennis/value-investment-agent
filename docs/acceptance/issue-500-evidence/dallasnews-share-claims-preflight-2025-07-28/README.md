# DallasNews July 28, 2025 share-claims source preflight

This is a bounded source screen for DallasNews Corporation (`DALN`, CIK
`0001413898`). It is not an admitted share-claims coverage artifact, trusted
release, formal calculation, or positive #500 result.

## Proposed source tuple

- Proposed measurement date: `2025-07-28`
- Security: Series A and Series B Common Stock
- Q2 10-Q cover shares: `5,352,490` at July 28, 2025
- Class split: `4,739,025` Series A and `613,465` Series B
- Merger amendment date: July 27, 2025

## Retained originals

| Source | Identity | Raw SHA-256 | Role |
| --- | --- | --- | --- |
| Q2 Form 10-Q | Accession `0001413898-25-000042`, report date `2025-06-30`, filed `2025-07-30` | `d9e7d167ee7807827337da2b733cc9d63552213da32414fbe0ccda2138f233df` | Common-share count, class split, EPS award disclosure |
| Merger Agreement Amendment | Accession `0001193125-25-165887`, Exhibit 2.1, filed `2025-07-28` | `b11269da6a99699f90206126a7cb1bd23015cafb63468afc0c31b3752f4fff0d` | Issuer representation on securities and awards |
| Rights Agreement | Same accession, Exhibit 4.1, filed `2025-07-28` | `bf74b7e1640c9fcd24807239b62a2b3ec8421c60c65e24b3a9832314d4ae9214` | One-right-per-common-share terms and exercise mechanics |

The original response bodies are retained as deterministic gzip files under
`originals/`. `originals/manifest.json` records raw and compressed hashes and
capture metadata.

## Role disposition

| Required role | Status | Evidence | Disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present | Q2 cover reports 5,352,490 shares on July 28, split between Series A and B | Candidate fact only. Public automatic mapping and release admission have not run. |
| `other_share_classes` | Present but requires class-aware treatment | Series A and Series B are separate common classes. The amendment also lists authorized preferred stock. | Cannot collapse classes into one denominator. Preferred issued/outstanding status at the proposed date remains unproved. |
| `equity_awards` | Candidate absence near the date | Q2 says no options or RSUs were outstanding as of June 30, 2025. The amendment says no stock-based awards had been granted since its capitalization date. | The passages do not state the proposed July 28 instant in the public owner’s accepted format. No absence admission is claimed. |
| `convertible_instruments` | Candidate absence with date gap | The July 27 merger amendment says no outstanding securities convertible or exchangeable into Company equity and no voting debt. | One-day date gap to July 28 requires explicit owner date policy. No admission is claimed. |
| `warrants` / `rights` | Rights exception is explicit | The amendment excludes the Rights Agreement from its no-rights representation. The Rights Agreement issues one right per common share and provides contingent share or preferred-stock exercise mechanics. | Rights must be modeled or explicitly disposed. They cannot be inferred absent. |
| `other_share_claims` | Unresolved | The agreement representation is subject to the Rights Agreement and does not replace an issuer-wide public owner submission. | First failing owner for the proposed tuple. |

The source set is materially stronger than a keyword-only filing screen, but it
still does not provide a same-instant, public-owner-admitted complete claims
artifact. The one-day gap between the Q2 cover date and the July 27 amendment,
the Series A/Series B denominator, preferred authorization, and the Rights
Agreement prevent freezing a positive tuple.

## Reproduction

From the PR worktree, run

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/dallasnews-share-claims-preflight-2025-07-28/verify_preflight.py
```

Expected output begins with `PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO`. The
verifier checks all retained raw and compressed hashes and all source anchors.
It does not call the Service, release, calculation, Workspace, or Decimal
entrypoints.

## Next owner action and stop condition

Submit the three retained originals through the public issuer-wide
share-claims entrypoint with an explicit measurement-date policy and a
class-aware common-share denominator. Require a source-bound Rights Agreement
role disposition and preferred-share status. Stop this candidate if the owner
cannot resolve the one-day date gap and the Rights Agreement exception without
inferring absence.
