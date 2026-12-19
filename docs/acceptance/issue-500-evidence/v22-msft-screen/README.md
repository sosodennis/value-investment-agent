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

The owner change was rebuilt into the isolated Service image and the frozen
MSFT case was rerun. The subsequent results are below. No release, calculation,
workspace waterfall, per-share value, or Decimal oracle is claimed from the
refused source preparation.

## Mixed-profile source plan and award-metadata refusal

The mixed-profile owner correction was committed as
`85220fff31bb2eb5555846d4ca5b3096f4fa2ed2`. The official annual original
preparation then passed for all five filings: FY2022 accession
`0001564590-22-026876` used the pinned v18 DQC profile; FY2023–FY2026 used v31.
The official source-plan compiler exited `0`, produced a plan, and bound all
five annuals to the same retained preparation artifact
`original-preparation:5b840e3c00c60891403f7634d6010347a582e33b94b6ad53e7fc5c247c8655c6`
(content hash
`358aa8b0c79f3bfea68884a5ae872ba3176e4d0e9e8e7f298ff49c6ec7a79366`).
The source-plan artifact is
`original-source-plan:f966c89174b22c8c34aaff4ecf79732b5b99f57e535dd5fc43567801c9051209`
(content hash
`876d1ff16328b84b3d1abdf1483f8205e42f8fe0c6940f5cc51f4bedbb827957`).

The first execution after source-plan compilation exited `2` because the
deployment machine key and executable policy did not match the configured
trust roots. The exact error is retained in `formal-preparation/attempt-5-stderr.txt`.
That was an execution-trust refusal, not an award or source judgment. The
following run used the isolated deployment trust roots and reached the award
source selector. It exited `2` with `FILING_METADATA_INVALID` before release,
calculation, or report creation. The traceback is retained in
`formal-preparation/attempt-6-child-traceback.txt`.

The formal selector's reproducible source rows are in
`award-metadata-analysis.json`. Registered-plan scope refused on exactly five
historical SEC filings whose submissions metadata has an empty
`primaryDocument`: `0000891020-96-001495`, `0000891020-96-001496`,
`0001032210-98-000956`, `0001032210-99-000435`, and
`0001032210-99-001676`. The same owner selector successfully selected the
cutoff-relevant 10-Q/8-K follow-up rows. No missing plan was inferred.

I captured and hash-checked each accession's complete SEC submission text,
SEC `-index.html`, and archive ZIP. All five complete submissions contain a
single sequence-1 `S-8` or `S-8 POS` document. Each SEC HTML index identifies
sequence 1's type and description but leaves the `Document` cell blank. The
archive ZIP contains only the complete `.txt` and index JSON; its sequence-1
`file-href` is `undefined`. The complete submission text has no `<FILENAME>`
tags. These source records therefore prove a primary *sequence* and filing
type, but do not prove a unique document filename. The source owner must not
invent a name from the filing accession or infer complete award coverage from
the empty `primaryDocument` field.

The SEC fetch commands used the configured Service User-Agent from the private
runtime environment and the existing `SecEdgarSourceAdapter` request policy;
the value is not retained. Captured uncompressed and compressed SHA-256 values,
HTTP status, media type, response time, URL, and byte count are recorded in the
three manifests. The local deterministic check is:

```sh
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v22-msft-screen/analyze-msft-award-metadata.py
exit 0
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v22-msft-screen/verify-evidence.py
exit 0
```

The first unproved positive-path judgment is now exact: the SEC source owner
must resolve a registered-plan original with blank `primaryDocument` through
accession-bound evidence that supplies a verifiable document identity, or a
new bounded issuer must pass the same source and capital-role path. The five
retained originals do not contain that filename evidence, so this candidate
does not qualify. Restart only after one of those source-backed conditions is
met. This bounded attempt did not establish a real release, calculation,
workspace waterfall, or artifact Decimal oracle.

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

## V11 owner-closure and current-code Service rerun

The new valuation request now has a distinct purpose type from statement
preparation while sharing the per-filing runtime model. That avoids statement
only `isinstance` behavior and preserves the existing discriminator literals.
The updated Service owner suite passed 100 tests, changed-source mypy passed for
five source files, and pinned Ruff/format and the architecture guard passed.
The retained annual execution closure then correctly refused five tests against
stale v10; the v11 successor replays are recorded in the sibling
[`retained-execution-v11`](https://github.com/sosodennis/value-investment-agent/blob/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence/retained-execution-v11/README.md) record.

To verify the frozen MSFT case against current code, I built a second isolated
runtime with fresh Postgres and Fundamental named volumes rather than reusing
the old image/data. Its tuple is `runtime-attempt-5.json`: project
`value-investment-agent-denniswong-500-v22b-msft`, Service `127.0.0.1:19921`,
Postgres `127.0.0.1:19922`, Service commit
`d9dbdcb39f183ff0387c67b0e55b62450e1d981e`, image
`sha256:aa3d58ce2a36901acfbdb8aa0d8943598e6b94ecb3715b9ded058c2241ad0535`, and
`/readyz` HTTP 200 with `identity_resolution_configured=true`. Compose config
validation and build/start both exited `0`. Its private env file SHA-256 is
`aba94ffd4789a8144f6555cdd16720475d5f7a7ccb1c1ddf31b3038453497b04`; the v22b
port overlay SHA-256 is
`7f9cb8d10a855c3bf14895accfe4aafb9bc937968b629e886246aee9e744cd79`.

The exact prepare-only request retained in `formal-preparation/attempt-7-command.json`
uses the same issuer, model configuration, cutoff, five annuals, security title
and typed configuration digest as the earlier attempts, with the source
revision set to the Service code commit above. Its first fresh-volume execution
exited `2` at the 900-second issuer-preparation deadline. I preserved its empty
stdout, stderr and exit file; it did not produce a source or eligibility
decision. A single retry on the same isolated runtime reached the existing
award selector and exited `2` with
`SEC award filing metadata is incomplete or invalid`; its empty stdout, exact
stderr, command and exit are retained as attempt 8. This current-code Service
result is independently supported by `award-metadata-analysis.json`, which
replays the owning selector over the exact retained submission bytes and
refuses precisely the five blank-primary S-8 rows. The five SEC original,
index and ZIP captures still pass the evidence verifier.

No role absence was inferred from the refused metadata. The execution stopped
before award coverage completed, market acquisition, release, calculation,
workspace waterfall and Decimal comparison. The first unproved decision is
still the SEC source owner's identity for historical registered-plan documents
whose filing metadata and archived indexes omit a filename. Restart only when
the owner can resolve that original by a verifiable accession-bound sequence
identity, or when a bounded operating issuer passes current five-year XBRL and
required capital/share admission. No complete product positive is claimed.

## Runtime cleanup

Both Compose projects were stopped using their recorded ordered file lists and
`docker compose ... down`; both commands exited `0`. A follow-up
`docker compose ... down --rmi local` also exited `0` for each project. The
containers, default networks and project-local images are absent; all three
named volumes for each project remain preserved. After shutdown I removed the
private env file, both port overlays and the temporary trust-roots file. The
exact command arguments, exit codes, post-cleanup inventories, env-file hash
and preserved volume names are in `formal-preparation/runtime-cleanup.json`.
