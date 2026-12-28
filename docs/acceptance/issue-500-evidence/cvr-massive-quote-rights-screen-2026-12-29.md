# CVR quote source rights screen

## Decision

Massive documents an end-of-day daily ticker summary and lists a free Stocks
Basic plan. Its Individual Terms limit Information to the subscriber's own
personal, non-business and non-commercial use. They prohibit sharing
Information with another person, developing or providing a service or
application to other users, use for an employer or organization, and
professional or commercial use. The observed free plan therefore cannot
support a quote admitted into the deployed Fundamental Service and Workspace
flow. Its availability through a public endpoint does not grant that use.

Massive separately offers business plans. That route is outside the existing
#493 source rule, which limits this scope to public, free sources permitted for
their actual use. No business plan was purchased or activated. A business
contract would also need separate review of its provider terms, data retention,
display, and user access before admission.

No CVR price was requested or captured in this screen. The endpoint's
documentation describes the daily `close` field and an end-of-day availability
option. A future eligible source would still need to provide CVR's exact
exchange and security, unadjusted or otherwise policy-approved price basis,
2026-12-24 close, capture availability no later than the frozen
`2026-12-26T08:30:40.918930Z` cutoff, retained original bytes, and the
configured quote-source policy admission. The current screen supplies none of
those quote facts.

## Retained source identities

The source pages were retrieved on 2026-12-28 UTC. Raw bytes and the response
receipt are retained under
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/massive-quote-rights-screen-20261229/`.
The dates below are the UTC conversion of the recorded local file times.

| Source | Retrieved at UTC | SHA-256 | Use in decision |
|---|---|---|---|
| [Massive Individual Terms](https://massive.com/legal/individuals-terms-of-service) | 2026-12-28 23:20:49 | `fd53efadbd5f2e6302e770ed4dcd61a642f34f3b4b1159520eacd68b79e1b036` | Personal, non-business, non-commercial restriction and service-to-other-users restriction. |
| [Massive Market Data Terms](https://massive.com/legal/market-data-terms-of-service) | 2026-12-28 23:21:22 | `733c02039e99ab70e77a2d353b4a9a2c9633341aed231797a3c76f80b00f4703` | Information license, provider terms, and deletion obligation after license end. |
| [Massive for Businesses Terms](https://massive.com/legal/businesses-terms-of-service) | 2026-12-28 23:20:51 | `a9a5da8c694406bced38fb63cf094d65e82bb4ea46094114f653f4376d6c50ce` | Separate business-use agreement exists. No business entitlement is held. |
| [Massive pricing](https://massive.com/pricing) | 2026-12-28 23:20:53 | `4d6ba1191075ea8f23cd680707dbcefb8afa68c40327ee6a141a4a95718614b9` | Stocks Basic is listed with end-of-day data and individual-use labeling. |
| [Daily Market Summary endpoint documentation](https://massive.com/docs/rest/stocks/aggregates/daily-market-summary) | 2026-12-28 23:20:55 | `6c0a81761a174825e287f57f43bfffa776805de7d1df23817d97ae755185f5f1` | Documents daily aggregate close and split adjustment parameter. |
| [Daily Ticker Summary endpoint documentation](https://massive.com/docs/rest/stocks/aggregates/daily-ticker-summary) | 2026-12-28 23:21:25 | `32c20446ef407638dc2e45bddadb1c44716cf4f0c46f6626ecfbd3e421c8c970` | Documents daily close and end-of-day, delayed, or real-time recency options. |

The companion `market-data-and-endpoint-receipt.json` has response URLs,
statuses, capture times, byte lengths, and hashes for the Market Data Terms and
Daily Ticker Summary page. SHA-256 values above were independently recalculated
from every retained HTML file before recording this screen.

## Owner disposition

| Required role | Status | Reason |
|---|---|---|
| `common_share_quote` for current Service and Workspace use | unsupported | Free individual terms prohibit use for an employer or organization and providing a service or application to other users. No matching public-free deployment license or configured rule exists. |
| 2026-12-24 CVR close | missing | No eligible quote original was requested or retained. |
| Cutoff-bound quote availability | missing | The page documents an end-of-day product option but supplies no CVR observation captured and available by the frozen cutoff. A later history response cannot establish prior availability. |
| Quote-source admission | missing | Existing `QuoteSourceProviderPort` and `SourceUsePolicyV1` require a configured rule and retained terms suitable for the actual deployment use. The public page and endpoint do not install that rule. |

This closes the Massive individual-plan feasibility question for this
deployment path. It does not close #503, admit a market observation, or authorize
a calculation. Continue the quote owner only when an existing public-free
source has retained permission that covers the Service and Workspace use, or
the user's scope explicitly supplies a different already-authorized source.
Issue #500 remains OPEN and PR #684 remains Draft / `Refs #500`.
