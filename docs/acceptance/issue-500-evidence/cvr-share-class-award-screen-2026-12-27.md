# CVR share-class and award source screen

This screen compared the retained CVR Q3 report with the issuer's retained
FY2025 10-K and 2026 proxy. It records what those sources can support under
the current owners.

## Exact source identities

- Q3 10-Q accession `0000019871-26-000025`, filed 2026-11-06, report period
  `2026-09-30`, raw SHA-256
  `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Retained Q3 parser input SHA-256
  `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`.
- V62 Q3 parser report artifact
  `sec-parser-action-report-v1:34939ee819d9e614424f7a7ad457d81a315bc6abaab4de0af470bedf0464a5e5`.
- FY2025 10-K accession `0000019871-26-000004`, accepted
  `2026-03-24T19:31:53Z`, primary `cvr-20251231.htm`, SHA-256
  `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` for
  the exact retained Service source.
- 2026 DEF 14A accession `0000019871-26-000010`, accepted
  `2026-04-02T23:35:29Z`, filed `2026-04-03`, primary `cvr-20260402.htm`,
  SHA-256
  `3755a669035667172bf0a17d0cf47569861eea63f8ddf80d1b875470f75febf6`.
- Capture manifest for the FY2025 10-K and 2026 proxy bundle SHA-256
  `37a43c76fe1779a470db608635d0cd8b61656bc56fe5db3579d17c00b30fb8c3`.
- The bundle's separate local 10-K mirror hashes to
  `3946b35c4be7da8d87e5331a545f165bf91aaa7f633547ca54c83f93c654b0ad`, which
  differs from the exact retained Service-source hash above. The mirror is
  excluded from source-bound claims. The exact-source convertible text review
  confirms no explicit all-holder absence witness.
- SEC issuer submissions response decoded SHA-256
  `b8a0400ba113c2cd3c1bddd0b8ff212eb61eb20f15f3907c6f8b8838ea817cf4`.
  The response was captured on 2026-12-27 and is retained as a retrospective
  filing-discovery receipt.

## Share-class evidence

The 2026 proxy reports 966,132 common shares outstanding on its
`2026-03-13` record date and explicitly says no shares of any other class of
capital stock were outstanding on that date. Its management compensation
section says the company does not provide stock awards, option awards, other
long-term incentive plan awards, or related benefits to executive officers
and directors.

The Q3 filing reports 966,132 common shares in the filing-cover observation
dated `2026-11-04`. Its balance sheet reports common-stock counts and zero
preferred shares at `2026-09-30`. The later common-share instant does not carry
the proxy's other-class inventory witness.

The local mirror text says the company has no equity compensation plans or
arrangements and no stock-based awards or agreements have been issued,
awarded, or granted since 1999. Because that mirror is not byte-identical to
the exact retained Service source, those sentences are not used as source-bound
admission evidence. The exact-source review did not find a complete dated
issuer-wide award and share-claim witness at the selected Q3 common-share date.
The proxy award statements apply to officers and directors and do not provide
that witness at `2026-11-04`.

The submissions response contains no S-8/S-8/A/S-8 POS filing and no issuer
filing after the 2026-11-20 8-K through the stated cutoff. Because that feed
capture occurred after cutoff, it remains a retrospective screen and does not
serve as a cutoff-time Service artifact.

## Owner disposition

| Role | Status | Evidence boundary |
| --- | --- | --- |
| `preferred_shares_outstanding` | present and eligible in V62 | Zero preferred shares at 2026-09-30 with a same-context authorized-shares and preferred-value witness. |
| `preferred_claims` | present and eligible in V62 | Separate USD-zero preferred claims witness. |
| `other_share_classes` | missing | The proxy proves zero other classes at 2026-03-13. The current Q3 owner does not bind that complete class inventory to the 2026-11-04 common-share date. |
| `equity_award_inventory` | missing / unsupported | No issuer-wide all-holder outstanding-award witness at the selected Q3 common-share date. |
| `convertible_instruments` | missing / unsupported | No complete same-date instrument inventory or explicit absence witness. |

The V62 role results are tied to source revision
`935530e24995f1507425f4a39d1f42c04f9f8bba`, not the current branch head.
They remain partial retained evidence.

## Owner correction

The CompanyFacts role map previously assigned
`us-gaap:PreferredStockSharesOutstanding` to `other_share_classes`. That
generic CompanyFacts feed has no class and rights dimensions. The denominator
role is common-equivalent shares, while preferred claims are a separate
EV-to-equity deduction. The role map is now versioned as
`sec-companyfacts-role-candidates-v2` and leaves `other_share_classes`
unsupported without class/rights-aware evidence. A focused regression test
proves a preferred-shares observation cannot populate that denominator role
while preserving the separate `preferred_claims` candidate.

## Reproduction commands

All commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-q3-capital-completeness`.

- Python `HTMLParser` extraction of the retained SEC 10-Q equity table and
  hash verification, exit 0.
- Python SEC-submissions query for CVR filings through the cutoff, exit 0.
- `uv run --project fundamental-service --extra dev pytest fundamental-service/tests/test_companyfacts_observations.py::test_companyfacts_preferred_shares_do_not_fill_common_equivalent_share_role -q --tb=short`, first run exit 1 as expected because the existing owner admitted the preferred-share count as `other_share_classes`.
- `uv run --project fundamental-service --extra dev pytest fundamental-service/tests/test_companyfacts_observations.py fundamental-service/tests/test_equity_bridge.py -q --tb=short`, exit 0 with 36 passed.
- `uv run --project fundamental-service --extra dev pytest fundamental-service/tests/test_api.py::test_valuation_preparation_embeds_pinned_companyfacts_role_evidence -q --tb=short`, exit 0 with 1 passed.
- Pinned Ruff 0.14.10 check and format, Mypy 1.19.1, architecture guard, and `git diff --check`, exit 0.

A V51 annual successor freeze attempt exited 1 because
`companyfacts_observations.py` is outside the V50 retained-annual execution
closure. No V51 qualification was created. The V50 qualification remains the
current retained-annual closure receipt.
