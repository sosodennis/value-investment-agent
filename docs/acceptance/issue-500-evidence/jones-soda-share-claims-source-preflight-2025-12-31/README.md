# Jones Soda FY2025 share-claims source preflight

This is a bounded source preflight for Jones Soda Co., CIK `0001083522`, SIC
`2080`, common stock `JSDA`. It is not a Service admission, trusted release,
formal calculation or positive #500 result.

## Retained source identity

| Source | Identity | Raw SHA-256 | Availability |
| --- | --- | --- | --- |
| Form 10-K/A primary | Accession `0001493152-26-025082`, period end `2025-12-31`, filed `2026-05-22` | `d4795428121e06ca696178f8ed603240e1eed486d73b520cc4bd7ca7d34edf06` | SEC accepted before the preflight cutoff |
| Accession index JSON | Same accession | `9b20cf4df416afd74ef0c4e8109bbf27734329d89cedb3305c1c6ca852a6c90d` | Retained filing identity |
| SEC submissions response | CIK `0001083522` | `7338f720c3f2965d86e89397e9045581a3552181902f67d21080bbfcda1c5d3f` | Retained filing-history scope |

Capture time was `2026-12-29T19:33:50.511308Z`. The exact capture and
compressed hashes are in `originals/manifest.json`.

## Role disposition at 2025-12-31

| Required role | Status | Exact source observation | Owner disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present in source | Consolidated balance sheet reports `118,227,478` issued and outstanding common shares at 2025-12-31. | Candidate fact only. Public common-share owner admission has not run. |
| `equity_awards` | Present and non-empty | 10-K/A reports `15,373,243` outstanding stock options and `553,439` outstanding vested RSUs at 2025-12-31. | Non-empty award evidence exists. Exact grant-level facts and public dilution admission remain unverified. |
| `warrants` | Present and non-empty | The EPS note reports `6,945,400` outstanding warrants at 2025-12-31. | Non-empty warrant evidence exists. Exact warrant terms and public owner admission remain unverified. |
| `convertible_instruments` | Missing / unresolved | The retained filing has no dated issuer-wide absence witness for convertible instruments. Generic accounting-standard discussion of convertible debt is not an issuer inventory. | **First abstaining required role. Stop this candidate.** Do not infer zero from no qualifying phrase. |
| `other_share_claims` | Missing / unresolved | No complete all-holder disposition is established in this preflight. | Do not infer absence. |
| `other_share_classes` | Candidate single-class wording only | The filing identifies common stock as the registered class, but this preflight has not run the public class-scope owner. | Not admitted as complete class coverage. |
| `rights` | Missing / unresolved | No same-date complete rights disposition is established. | Do not infer absence. |

The filing provides a materially stronger non-empty inventory than an empty
award candidate. It does not satisfy the first hard gate because the
convertible category remains unresolved, and no formal source-bound inventory
has yet been built from its individual instrument facts and terms.

## Verification boundary

The verifier recomputes all three retained raw hashes and checks the common,
option, warrant and RSU anchors in the retained HTML. It also confirms that no
explicit dated “no convertible instruments” witness is present. This is a
source-text check only. It does not create a snapshot, parser report,
`IssuerWideShareClaimsCoverageV1`, release, calculation or Workspace artifact.

Exact command from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`:

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/jones-soda-share-claims-source-preflight-2025-12-31/verify_preflight.py
# exit 0
# PASS 3 raw source hashes and Jones Soda common/award/warrant anchors
```

## Stop condition

Do not freeze Jones Soda as the positive tuple until the public owner admits
the exact common-share fact, complete non-empty award and warrant inventory,
and all remaining issuer-wide categories at the same measurement date. The
first unproved judgment is a source-bound convertible-instrument inventory or
absence witness. If that evidence cannot be obtained, retain this candidate as
a refusal control and continue with another candidate.
