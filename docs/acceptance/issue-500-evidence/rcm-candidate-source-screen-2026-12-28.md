# RCM Technologies candidate source screen

Status: **CONDITIONAL research candidate — not admitted into #500**.

This screen records a specific retained-source path that could be considered
only through a transparent frozen-tuple scope revision. It does not change the
current CVR issuer, model, cutoff, PR acceptance, or release state.

## Source identities

| Role | Accession | Filing / period | Source or artifact | SHA-256 | Availability judgment |
| --- | --- | --- | --- | --- | --- |
| Annual source | `0001437749-26-011236` | 10-K, report date 2026-01-03, filed 2026-04-03 | `rcmt20260103_10k.htm` | `7d92f38efa1dd8e9ddbc99cba040db493ca92b3fc6a8e7bbed0954c9499d5b67` | Filed before the frozen 2026-12-26 cutoff. Three-year annual FCFF role admission is not yet performed. |
| Annual source | `0001437749-25-007557` | 10-K, report date 2024-12-28, filed 2025-03-13 | `rcmt20241228_10k.htm` | `d0f4bb723905488bffb18d808446913a6908a23f6d24f7f978c37c5f2379db12` | Filed before the frozen cutoff. Retained for source-scope review only. |
| Annual source | `0001437749-24-007884` | 10-K, report date 2023-12-30, filed 2024-03-14 | `rcmt20231230_10k.htm` | `3f397e796ffc081908998ce4bb7248b0c78c2b311e551dc4661f507130afc55a` | Filed before the frozen cutoff. Retained for source-scope review only. |
| Quarterly share-claims source | `0001437749-26-036337` | 10-Q, report date 2026-10-03, filed 2026-11-12 | retained `primary.htm` | `3a8031b8f52683ca5e7a1919712606cd6c3a17b1518e09d78b451acf7c11ff89` | Filed before the frozen cutoff. Q3 source directory index SHA is `c3e462de7c94b428cb35a924e1a9ce9d1eb16519974421be34131d97740877a8`. |

The annual bytes were captured on 2026-12-28 for this research screen. Their
SEC filing dates precede the frozen cutoff, but the captures have not been
converted into the repository's retained source closure, parser identity,
validation profile, or trusted release artifacts.

## Share-claims observations

The retained RCM Q3 original reports 7,131,213 common shares outstanding at
2026-10-03. It separately reports 212,727 time-based restricted stock awards,
254,000 performance-based restricted stock awards, 177,930 shares reserved for
the employee stock purchase plan, and no outstanding stock options for the
period. It names the Employee Stock Purchase Plan, 2014 Omnibus Equity
Compensation Plan, and 2025 Omnibus Equity Compensation Plan. The source also
reports preferred-stock status and basic/diluted share calculations.

These observations are **present research evidence**, not an admitted
cutoff-bound issuer-wide inventory. The Q3 measurement date differs from the
current CVR frozen date and requires a new issuer/security/model/cutoff tuple.
The Q3 source must still be checked for convertibles, warrants, rights, other
share classes, source completeness, and exact owner semantics.

## RCM disposition

| Required area | Status | First missing proof |
| --- | --- | --- |
| Three aligned FCFF annual roles | `unsupported` | No parser-backed annual role release or owner mapping has been built from the three originals. |
| Common shares | `present research evidence` | No public Service owner admission exists for this candidate. |
| Awards / employee purchase rights | `present research evidence` | Exact issuer-wide inventory and cutoff-bound dilution calculation are not admitted. |
| Convertibles / warrants / rights / other classes | `missing` | The retained Q3 screen does not yet prove all categories with typed owner evidence. |
| Capital bridge and non-operating assets | `missing` | No source-bound capital role release or economic-value bounds exist. |
| Market quote and policy | `missing` | No approved cutoff-bound quote source and policy bundle exists. |
| Trusted release / formal calculation / Workspace / Decimal oracle | `missing` | No candidate artifact exists. |

A focused quote-source probe for ticker `RCMT` used the existing Nasdaq
historical-close profile at
`https://api.nasdaq.com/api/quote/RCMT/historical` for the relevant October
2026 date range and returned no response bytes. The HTTP/2 request exited `92`
and the HTTP/1.1 retry exited `28` after the bounded timeout. The filing's
`$42.01` closing-price disclosure for 2026-10-02 remains a filing observation,
not a reproduced market-provider response. It therefore does not satisfy the
quote source, availability, or age policy for a formal valuation artifact.

**Decision:** RCM is a conditional source lead, not a positive #500
candidate. A scope revision would be justified only after the source owner
builds the complete retained filing closure, parser-backed annual role release,
cutoff-bound share-claims inventory, capital bridge, quote policy, and formal
calculation path. Until then, the frozen CVR path and its refusal controls remain
authoritative.
