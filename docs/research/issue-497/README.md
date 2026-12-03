# Financial health overview design comparison

Date: 2026-12-03. Base: `f6db077ebda59f4228963d0ed539f7370a14ad39`. This is pre-implementation research for #497, not product acceptance. The fixed tasks and twelve publication identities are recorded in [the issue freeze](https://github.com/sosodennis/value-investment-agent/issues/497#issuecomment-7373261425).

## Choose the complete grouped table

A exposes all eleven metrics and their unavailable states immediately. B exposes four flow/liquidity observations and collapses the full table. Both preserve identical values and source inspection. We select A because the required cash-CapEx, debt-service, capital-efficiency and share-basis tasks span the full catalogue. We accept more vertical reading in exchange for keeping these metrics visible. Use six product groups: growth, operations, cash quality, capital efficiency, SBC and shares, debt/liquidity/coverage. Grouping has no calculation.

C illustrates unscored method prerequisites. No company score, grade, traffic light or pass count is assigned. An actual scoring policy needs an independently approved owning-service method and data.

The author inspected A at 390px light and B at 320px dark, with actual document widths equal to viewport widths and pane widths 366px and 296px. The 1440px split view showed both table density and hidden-detail tradeoffs. This is a low-fidelity container, not the resizable production workspace. The source dialog opened Apple FY2024 CFO-minus-cash-CapEx, expression `operating_cash_flow - cash_capex`, value `108807000000`, inputs `118254000000` and `9447000000`, and the saved SEC source URLs. Quarter selection retained all seven policy-unsupported families. No timing or success-rate study was conducted.

The initial prototype truncated decimals and duplicated operand ledgers. Before comparison, it changed to decimal-string HALF_UP display and one input ledger per case. The original 13.7MB freeze remains retained outside Git; its digest is in the issue. `compact-comparison.json` proves all 792 complete metric records and publication bindings/identities unchanged. Prototype amount line breaks and verbose reason codes remain design findings: production uses the existing compact exact-decimal formatter and plain-language status, with full codes in evidence.

## Reuse existing decisions

[#475](../issue-475/README.md) recommends continuous sections, while its data baseline predates the new metrics. [Discussion #130](https://github.com/sosodennis/value-investment-agent/discussions/130#discussioncomment-19148652) adopts source-owned shadcn and semantic tokens. [#498 acceptance](../../acceptance/issue-498-acceptance.md) supplies the selected-first inspector, real statement trends and responsive workflow. Its money-only chart cannot label ratios without explicit presentation semantics.

## Public method references

| Reference | Verified description | Reuse and limits |
| --- | --- | --- |
| [InvestingPro Financial Health](https://www.investing-support.com/hc/en-us/articles/360017731357-InvestingPro-s-Financial-Health) | Browser-read 2026-12-03. Five 1–5 sector-relative checks, weighted average: relative value, price momentum, cash flow, profitability, growth. | Borrow grouped detail/history. Current single-company statements cannot provide peer rankings or market momentum. |
| [Simply Wall St Snowflake](https://support.simplywall.st/hc/en-us/articles/360001740916-How-does-the-Snowflake-work) | Browser-read 2026-12-03. Five axes with six binary checks each: valuation, future growth, past performance, financial health, dividends. | Borrow inspectable dimensions. The whole snowflake is not pure financial health; a low dividend score is not necessarily bad quality. |
| [CFI Piotroski calculator](https://corporatefinanceinstitute.com/resources/financial-modeling/piotroski-f-score-calculator/) | HTTP 200 read 2026-12-03. Nine binary factors across profitability, leverage/liquidity and operating efficiency. | Borrow factor explanations. It requires a separate canonical method and inputs, not a sum of our eleven metrics. Secondary wording is not authoritative policy. |

These references support UI/method research only, not project data sourcing or permission. Direct HTTP returned 403 for the first two; the browser supplied readable official pages.

## Architecture and acceptance

[Architecture grounding and candidate judgment](architecture.md) record both shapes, reduced model diversity, exact bindings, schema ownership and rejected DB/discovery additions. Production uses existing statement selection and saved artifacts, a private organization-scoped publication locator configuration and isolated optional-health failures. Ordinary reads never prepare or replay. Service calculations remain unchanged.

The user superseded the human external-analyst condition on 2026-12-03: user-arranged dedicated AI experts independently search sources and verify the fixed tasks. Ordinary AI review or author testing cannot substitute, and results must not be described as human usability research. Their execution remains pending.

## Reproduce the comparison

Run `python3 docs/research/issue-497/build-prototype.py --output /tmp/issue497-prototype.html`, then serve that directory with a local HTTP server. The builder verifies every split case hash in `sample-index.json`. With the retained inputs available, add `--verify-input-directory /Users/denniswong/.codex/issue-evidence/496/saved-after-restart`. It validates the original HTTP file hashes without recalculating metrics. `prototype-manifest.json` records the original scratch generator run; `split-comparison.json` records the equivalent committed case split. Generated HTML stays outside Git.

## Implementation reconciliation

The implementation uses private `FUNDAMENTAL_STATEMENT_HEALTH_PUBLICATIONS_V1` configuration rather than adding organization locators to the public edition catalogue. The exact matching publication references are saved inside the composite statement artifact, which pins frequency navigation across later deployment changes. This preserves the selected design's immutable identity and avoids exposing another organization's locators. Core does not add service discovery or a new database relation. Health calculation and source policy remain unchanged.

The health wire DTO now has two actual feature consumers: the Fundamental client and the Artifact registry's saved-payload validator. It moved once to shared with its generator and callers; the former sole-consumer placement remains correct historical evidence for #575. The three project skills were checked through architecture-skill-maintainer: extractor, debug-review and architecture-enforcer guidance remain current because their discovery paths and boundary rules are unchanged. No skill edits were needed.
