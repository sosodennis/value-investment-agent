# CVR market source admission at the frozen cutoff

Status: **partial — seven source admissions reproduce; complete market-policy
selection is refused**.

The frozen tuple is CIK `0000019871`, security `CVR`, model
`fcff_dcf-v2`, valuation cutoff `2026-12-26T08:30:40.918930Z`. This check
uses the exact source and terms originals retained on 2026-11-15 in
`/Users/denniswong/Desktop/Project/value-investment-agent-issue-361-replay-evidence/.audit/issue-361-current-issuer-service/c0deac0d-independent-market-url-preflight/`.
The source admission policy is `free-market-source-use-v5`, digest
`e6b7b31dfd37f8d7c5b7c3547b4cccf86b24029db609ba05689e344b3fd2b597`.

## Reproduced source admissions

Each original was SHA-256 checked against its typed source artifact. The
existing macro or reference provider then reproduced the admission at the
frozen valuation cutoff. All seven admissions were admitted with no issue
codes.

| Required input | Source artifact SHA-256 | Captured at UTC | Terms artifact SHA-256 | Admission output digest |
| --- | --- | --- | --- | --- |
| Nominal GDP | `a920921a004910f973021dc89236f11fca5120fadefcaba4a8e1ff55f7625e2d` | 2026-11-15 18:58:54.045072 | `70f8cbdf0faa46c4fcba6b11cc4ea3d3a0d6b94948cffd25b226b063053fd78b`, `be9a8a2918c3f674506e80087565ce9f5479ea358394313daf02e3aa0a1491ba` | `d6024d006d3a77d0e59859fde6a9e2a6bbe22c5af6820f8208e1accea1ee9e72` |
| USD 10-year Treasury par yield | `dc2c387162af0013c4da3fc4c597524578be3d4d23f1e9c6ee6e0a49c1e9a8f6` | 2026-11-15 18:58:52.770814 | `be9a8a2918c3f674506e80087565ce9f5479ea358394313daf02e3aa0a1491ba` | `8b6e2ac673740f2b27c5550591910f2a64dc76b37481c9115b896b958a89ab4c` |
| Country equity risk premium | `b5200e8abcb09f55a4a56c9493657d7556af30ede0d10928c403e352627109c9` | 2026-11-15 18:58:55.148843 | `6d8ccb3d77715d951c8fa1ccf76654396fbf4f4bbcf8cb87487ac26656bb04aa` | `ca6b9151936d36d3815c319a18cddb1cfc7a4e8c616d0d9c2a4171efedea67b3` |
| Industry beta | `d38b149c731bba6847d077ef67c9a4bfa0a54f947ba480b2f9ea89f5451d39a6` | 2026-11-15 18:58:55.486618 | `6d8ccb3d77715d951c8fa1ccf76654396fbf4f4bbcf8cb87487ac26656bb04aa` | `762f9a1594dc45a40642791d86475e0b1c5930022f55f377fcc0a88538a38723` |
| Industry pre-tax cost of debt | `d38b149c731bba6847d077ef67c9a4bfa0a54f947ba480b2f9ea89f5451d39a6` | 2026-11-15 18:58:55.486618 | `6d8ccb3d77715d951c8fa1ccf76654396fbf4f4bbcf8cb87487ac26656bb04aa` | `741f19545365d7eb5d4b6fdafa292276088bb09269a9f63a199f950c87e4ebaf` |
| Industry debt weight | `d38b149c731bba6847d077ef67c9a4bfa0a54f947ba480b2f9ea89f5451d39a6` | 2026-11-15 18:58:55.486618 | `6d8ccb3d77715d951c8fa1ccf76654396fbf4f4bbcf8cb87487ac26656bb04aa` | `d0bf5153641de86eb1987671cf6513aebe5cd09c492590809753f43332973be5` |
| Industry equity weight | `d38b149c731bba6847d077ef67c9a4bfa0a54f947ba480b2f9ea89f5451d39a6` | 2026-11-15 18:58:55.486618 | `6d8ccb3d77715d951c8fa1ccf76654396fbf4f4bbcf8cb87487ac26656bb04aa` | `b5f55c53528c0be4e016e354b483d37b938c7a28335f0c6ef930e750fd1692a0` |

The exact source identities are `bea-nipa-current` /
`bea-current-nipa-gdp-capture-v1`, `treasury-yields` /
`treasury-par-yield-xml-10y-v1`, and `damodaran-reference` with the
registered country-current and US-industry-capital profiles. The receipts
were originally produced at
`2026-11-15T18:58:55.486618Z`; the final replay used the frozen
`2026-12-26T08:30:40.918930Z` cutoff. Result-set digest:
`f9ce134034b36f6708089894929f35b7421abbecd41d74af2ff3cd070b265460`.

## Selection refusal

Source admission alone does not establish that a market observation is fresh
at valuation. The existing `select_market_rate` owner refuses the retained
Treasury vintage with `MARKET_RATE_SOURCE_STALE` at the frozen cutoff. The
captured Treasury series ends on 2026-11-13, outside the seven-day
`USD_RISK_FREE_POLICY` age limit. Therefore this evidence does not produce
an approved market policy or authorize calculation.

The BEA terms page was captured again on 2026-12-29 and its scoped article
digest changed from `fa84365aa8063550b72f95fd50735201d26bd736fe7e13ee4da8cfd8a2bc721c`
to `718e392ab45ebdc2ff69a117022e7c2e8438ee3cf6bcf66a94fdc72517cead51`.
That later capture cannot establish the page contents at the 2026-12-26
cutoff. The implementation keeps the V5 policy available for its historical
receipts and can construct an explicit V6 policy for later source decisions.
It does not backdate the new terms or change the frozen cutoff.

## Reproduction

Working directory:
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

Command:

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python \
  .audit/issue500-prospective-market/replay-retained-november.py
```

Exit code: `0`. The verifier reads the seven retained admission JSON files
and their SHA-addressed `.bin` originals, checks all source hashes, rebuilds
the typed retained sources, and calls the existing macro/reference admission
owners at the frozen cutoff. No network call is made by this replay. The
market-rate selector was run separately against those admissions and refused
with `MARKET_RATE_SOURCE_STALE`.

This is source-admission evidence only. CVR's industry classification has not
been mapped to an admitted Damodaran industry row, and no complete
`MarketPolicyInputsV1`, trusted capital release, formal calculation,
per-share result, or Workspace positive artifact exists.
