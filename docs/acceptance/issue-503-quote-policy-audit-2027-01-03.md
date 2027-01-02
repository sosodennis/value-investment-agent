# #503 quote and market-use policy first-failing-owner audit

Audit baseline is main `f3cd2862f88cf8b8236fed6a63d9cd591e7dd269`.

## Result

`#503` is **NO-GO** at the source-use admission owner for `common_share_quote` in the deployed Service and Workspace path. This is a retained-evidence decision. No general market search or new quote capture was performed.

The existing retained rights screen is:
`docs/acceptance/issue-500-evidence/cvr-massive-quote-rights-screen-2026-12-29.md`.

Its retained source identity is:

- Massive Individual Terms raw SHA-256 `fd53efadbd5f2e6302e770ed4dcd61a642f34f3b4b1159520eacd68b79e1b036`
- Massive Market Data Terms raw SHA-256 `733c02039e99ab70e77a2d353b4a9a2c9633341aed231797a3c76f80b00f4703`
- Massive business terms raw SHA-256 `a9a5da8c694406bced38fb63cf094d65e82bb4ea46094114f653f4376d6c50ce`
- Daily endpoint documentation raw SHA-256 `32c20446ef407638dc2e45bddadb1c44716cf4f0c46f6626ecfbd3e421c8c970`
- Retrieved 2026-12-28 UTC. No CVR price payload was requested or retained.

The Individual Terms limit the free plan to personal, non-business, non-commercial use and prohibit use for an employer or organization or providing a service/application to other users. No business entitlement is held. The terms therefore cannot support the current Service/Workspace intended use.

## Owner matrix

| Consumer/role | Status | Evidence | First missing condition | Next owner action | Stop condition |
| --- | --- | --- | --- | --- | --- |
| Empty award inventory with no price-sensitive consumer | CONDITIONAL | Existing `compute_treasury_stock_dilution` and empty-inventory tests | This path must remain tied to complete issuer-wide claims coverage and signed release | Preserve the existing no-quote branch | Do not generalize it to non-empty awards |
| Price-sensitive award dilution | NO-GO | `quote_providers.py`, `quote_admission.py`, `equity_award_evidence.py` and focused tests | Lawful intended-use terms, retained source bytes, security/date identity, cutoff availability and admitted policy | Quote owner admits a connected source-use rule with all artifacts | No production dilution quote |
| Market-observed WACC weights | NO-GO | `automatic_market_policy.py`, `issuer_market_policy_plan.py`, #503 contract | A lawful quote/policy artifact consumed by the selected model | Admit source policy and replay selection | No market-priced production result |
| Market comparison consumers | NO-GO | #503 issue contract and quote owner docs | Same as above, plus comparison-specific source and security scope | Re-open only with an authorized source | Keep comparison output refused |
| Stale/unavailable/wrong-security/wrong-date/missing-terms/unauthorized use | GO for refusal controls | Existing quote admission/provider tests | None for the existing contract | Keep tests as owner guard | Never weaken source identity or cutoff binding |

## Exact owner and contract paths

- `fundamental-service/src/fundamental_service/quote_providers.py` owns exact source reproduction and identity binding.
- `fundamental-service/src/fundamental_service/quote_admission.py` owns source-use admission, terms artifacts, valuation timestamp and provider selection.
- `fundamental-service/src/fundamental_service/source_admission.py` owns retained source/terms policy and digest checks.
- `fundamental-service/src/fundamental_service/release_runner.py` consumes conditional quotes during release admission.
- `fundamental-service/src/fundamental_service/equity_award_evidence.py` and the treasury-stock dilution path consume price-sensitive awards.
- `fundamental-service/src/fundamental_service/automatic_market_policy.py` and `issuer_market_policy_plan.py` own market-policy evidence for WACC inputs.

Required evidence includes source bytes/content hash, source and terms identities, intended-use rule, security identity, `as_of`, `available_at`, `captured_at`, cutoff comparison, and a configured provider/source profile. A terms URL alone is insufficient.

## Focused verification

From `/tmp/issue503-quote-policy-audit`:

```text
fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q \
  fundamental-service/tests/test_quote_sources.py \
  fundamental-service/tests/test_quote_admission.py \
  fundamental-service/tests/test_yahoo_quote_source.py \
  fundamental-service/tests/test_source_use_deployment.py \
  fundamental-service/tests/test_empty_award_coverage.py
```

Exit `0`, `147 passed in 9.46s`.

These tests verify the existing stale, unavailable, wrong identity, terms/admission and empty-award controls. They do not create an eligible CVR quote and do not override the retained rights NO-GO.

## Readiness separation

- #505 fixed-target solver remains **GO** for test-only characterization.
- #505 production market-priced output remains **NO-GO**.
- #499 global coverage is not imposed as a blanket prerequisite, but selected-model capital roles remain required.
- #696 asset registry unknown remains `0`, while capability-boundary acceptance is incomplete.
- #500 acceptance is unchanged and CVR remains conditional/partial/refusal evidence.

A future restart requires an already-authorized source artifact with terms covering Service/Workspace use, retained CVR security/date bytes, cutoff-bound availability, and a policy admission receipt. Until then, stop quote-source exploration at this owner.

## Retained-artifact revalidation (2027-01-03)

The machine-readable receipt at
`docs/acceptance/issue-503-quote-artifact-revalidation-2027-01-03.json` rechecks
all quote-shaped retained repository artifacts, source-use catalog entries,
terms receipts, connected provider fixtures and prior #361 checkpoints. No
candidate contains all required common-share quote fields. The result is an
explicit no-change **NO-GO** for #503.

The receipt distinguishes macro inputs, synthetic provider bytes, local
personal-use policy and historical evidence from a production quote artifact.
It also records the existing empty-award no-quote branch as conditional on
complete issuer-wide claims coverage and a signed release. That branch does
not authorize non-empty price-sensitive awards, market-observed WACC weights or
market comparisons.

No network capture or new provider was used. The next action remains an
already-authorized Service/Workspace source-use artifact with retained selected-
security quote bytes, `as_of`, `available_at`, `captured_at`, cutoff comparison,
terms digest, intended-use admission and selector replay. Until every
production predicate hard gate is `GO`, production market-priced #505 remains
stopped.
