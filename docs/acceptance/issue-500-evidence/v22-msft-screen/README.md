# V22 bounded MSFT screen

This record freezes one bounded candidate from the existing SEC provider and
Fundamental Service path. It is not a market-wide search and it does not grant
valuation eligibility.

## Frozen candidate

- Issuer: Microsoft Corporation, CIK `0000789019`, ticker `MSFT`.
- Model: `fcff_dcf-v2`.
- Cutoff: `2026-12-17T00:00:00Z`.
- Required annuals: FY2022 through FY2026.
- SEC metadata screen: five `10-K` submissions, all `isXBRL=1`; five archive
  indexes returned HTTP 200 and each listed XBRL package members.
- The screen only established a candidate. It did not prove canonical facts,
  capital roles, award coverage, market policy, or valuation eligibility.

The retained metadata responses and exact hashes are in `msft-screen.json` and
`msft-annual-index-screen.json`.

## Formal Service preparation

The isolated runtime used Compose project
`value-investment-agent-issue500-v22-msft`, Service port `19911`, PostgreSQL
port `19912`, and source revision `8ed4630db62e2a3885290eda99fdceda7a206256`.
`/readyz` returned HTTP 200 with
`capabilities.identity_resolution_configured=true`. The private env file is not
retained in Git.

The source-plan configuration digest is
`a909c1027dbe0036636c1b866f33349451739ce4d8fc533071f127d7aa8d4e7e`.
The first runner command exited `2` before Service work because the host-only
configuration path was not mounted into the container. Its stderr is retained
as `formal-preparation/attempt-1-stderr.txt` and its exit as
`attempt-1-exit-code.txt`.

After copying the same configuration bytes into the isolated container, the
formal command exited `0` with a classified blocked result. The first
preparation used the old image and reported:

- `DQC_TAXONOMY_RULESET_UNAVAILABLE` for the FY2022 original, because the
  runtime had not declared the existing v18 catalog.
- `HISTORICAL_IDENTITY_MISMATCH` for FY2023–FY2026, because the request used
  the generic `Common Stock` title instead of each filing's DEI title
  `Common stock, $0.00000625 par value per share`.
- `ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING` as the derived compilation refusal.

The second attempt added the existing v18 catalog to the isolated runtime and
used the exact DEI title. It exited `0` but still returned a blocked result on
the old image because valuation preparation still forced one v31 runtime for
all five originals. Its source-plan codes were
`DQC_TAXONOMY_RULESET_UNAVAILABLE` and
`ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING`. The complete stdout, stderr, exit,
lineage, original preparation, validation artifacts, and source-plan compilation
are retained under `formal-preparation/`.

The Service artifacts are stored as deterministic gzip files to keep the
repository record compact. The compressed copies preserve their original
content hashes. The captured submissions and filing indexes, plus all five
formal validation artifacts, pass this verifier. The FY2022 DQC refusal payload
is in the repository. The four larger successful validation payloads remain in
the isolated named volume
`value-investment-agent-issue500-v22-msft_fundamental-service-data`. The runtime
receipt records a passing content-address hash check for each payload. Compose
cleanup keeps this volume. Each original validation artifact records its SEC
filing URIs and content hashes.

```sh
python docs/acceptance/issue-500-evidence/v22-msft-screen/verify-evidence.py
```

## Owner correction

The valuation preparation owner now uses a valuation-specific original request
with one retained validation runtime per filing. It reuses the existing
namespace-based profile selection, so FY2022 can use the pinned v18 DQC catalog
and FY2023–FY2026 can use v31. The statement preparation request remains a
separate purpose. The source-plan compiler selects the runtime for each
validated original and the acquisition boundary accepts only the new valuation
purpose for valuation ingestion.

Focused owner checks after this change:

```text
uvx --from ruff==0.14.10 ruff format --check <four changed Service modules>
exit 0
uvx --from ruff==0.14.10 ruff check <four changed Service modules>
exit 0
uv run --frozen --extra dev --project fundamental-service pytest -q \
  fundamental-service/tests/test_statement_original_preparation.py \
  fundamental-service/tests/test_original_source_plan.py \
  fundamental-service/tests/test_issuer_preparation_runner.py
exit 0: 82 passed
```

The owner change must be rebuilt into the isolated Service image before the
MSFT frozen case is rerun. No release, calculation, workspace waterfall,
per-share value, or Decimal oracle is claimed from the old-image refusals.

## Source-plan profile-contract refusal

After building commit `8c4ff40ef26a8b377041521fdacb655a8819ab94`, I reran the
formal prepare-only command with the same issuer, model, cutoff, five annuals,
source-plan configuration, and exact DEI security title. The child runner
processed the originals, then exited `2` while constructing
`AutomaticSourcePreparationPlanV1`. The saved traceback identifies the
validator that requires every history filing to share the same validation
profile. FY2022 is v18 and FY2023–FY2026 are v31, as selected from the exact
original namespaces. The failure is a contract mismatch after parsing. It is
not a source refusal or an eligibility decision.

The formal stdout is empty. `attempt-3-stderr.txt` retains the public runner
error, and `attempt-3-child-traceback.txt` retains the one-off source-level
traceback. The isolated Service stayed healthy. The runtime is still the V22
project, and its private env remains outside Git.

The run did complete original validation before the plan contract refused it.
The retained Service artifact is
`original-preparation:25cca7d8ff351c48311d3d1a6273cbaf0f01da25d6d50ea29b897fe1385df0e3`,
content hash
`8fa42c4313ac4ae096a4b390590ed317be9e73e3fb2f27773863f3ee9ad9bc9d`. FY2022
accession `0001564590-22-026876` passed the pinned v18 profile. FY2023 through
FY2026 passed v31. All five originals reported `quality_decision=pass`, matched
Microsoft identity, and no issue codes. Their exact validation artifact IDs,
profile digests, fact digests, filing accessions, and source receipt hashes are
in `attempt-3-validation-lineage.json`. The SHA-256 checks for those five
content-addressed objects passed in the isolated named volume; the receipt is
`attempt-3-retained-validation-receipt.json`.

The next owner correction permits mixed filing profiles only when every
component references the same retained original-preparation artifact. It still
requires the same issuer, valuation date, parser version, taxonomy version and
model context. Plans without this history binding remain single-profile.
The owner suite passed 100 tests, and Ruff plus format checks passed. Rebuild
the Service with the new commit, then compile this retained preparation
artifact. The candidate still lacks a source plan and valuation result.
