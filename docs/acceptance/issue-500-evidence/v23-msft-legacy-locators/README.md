# V23 MSFT legacy SEC document locators

This bounded source-owner change reuses the five complete SEC submissions already
retained by [V22](../v22-msft-screen/README.md). It does not repeat issuer
search or invent a filename for any submission.

## Locator contract

`SecLegacyDocumentLocatorV1` binds one document body to the complete SEC
submission by accession, sequence, document type, description, canonical
submission URI, complete-submission SHA-256, exact body byte range, and body
SHA-256. The locator also names the parser and visible-text transform versions.
The capture path stores the complete `.txt` response under its accession URL.
It never constructs a URL from a guessed document filename.
The byte range convention includes the start offset and excludes the end offset.

The parser accepts only a bounded ASCII SGML envelope with one matching
`SEC-DOCUMENT` and `SEC-HEADER`, the exact CIK, accession, filing date, and
registered-plan form. It requires `PUBLIC DOCUMENT COUNT` to match every
`DOCUMENT` block, contiguous unique sequence numbers, one `TYPE`, one
`DESCRIPTION`, and one `TEXT` body per block. The legacy route rejects any
`FILENAME` field. Visible-text projection permits only the observed page and
table formatting tags. Unknown markup, unsupported encoding, changed bytes,
missing metadata, or ambiguous ranges remain a refusal.

Every document in each retained submission is projected, including the plan
exhibits. During automatic coverage preparation, the Service also retains each
extracted body as a derived artifact. The derived reference points back to the
complete original and its exact locator. Coverage verification reparses the
complete source and compares every derived body byte-for-byte.

## Frozen source scope

The existing retained submissions and their manifest bind these five
accessions:

| Accession | Filing | Sequence 1 | Plan exhibit retained |
| --- | --- | --- | --- |
| `0000891020-96-001495` | `S-8` | `S-8`, “FORM S-8” | Sequence 2, employee stock purchase plan |
| `0000891020-96-001496` | `S-8` | `S-8 POS`, post-effective amendment | Sequence 2, amended 1991 stock option plan |
| `0001032210-98-000956` | `S-8` | `S-8`, “FORM S-8” | Sequence 2, 1998 special stock award program |
| `0001032210-99-000435` | `S-8` | `S-8`, “FORM S-8” | Sequence 5, Savings Plus 401(k) plan |
| `0001032210-99-001676` | `S-8` | `S-8`, “FORM S-8” | Sequence 4, non-employee director stock option plan |

The retained metadata selects 26 registered-plan filings, 3 proxy filings,
and 8 post-period follow-up filings at the frozen cutoff. Their union contains
37 accessions. Five of the registered-plan filings have blank `primaryDocument`
fields. The Service's source cap rises from 24 to 40 for this bounded automatic
coverage path. The persisted coverage schema allows at most 46 originals: 40
selected filings plus the model's maximum six annual originals. This remains a
bounded source limit. It adds no award instrument class or market-wide coverage.

## Offline owner verification

The checked-in V22 evidence verifier confirms the source bytes and hashes. The
owner tests replay every V22 original, assert the registered-plan exhibits are
visible, and refuse changed body bytes, accession substitution, wrong or
duplicate sequence, missing description, unknown markup, and unsupported
encoding. The frozen V22 metadata screen also verifies that its 37 selected
accessions fit the new bound.

These checks prove locator mechanics over retained source bytes. They do not
prove award absence, a complete capital release, valuation eligibility, or a
positive per-share result.

## Owner verification and retained qualification

The focused owner suite passed **174 tests with one skipped**:

```sh
uv run --frozen --project fundamental-service --extra dev pytest \
  fundamental-service/tests/test_sec_legacy_document.py \
  fundamental-service/tests/test_source_acquisition.py \
  fundamental-service/tests/test_automatic_source_acquisition.py \
  fundamental-service/tests/test_automatic_award_coverage.py \
  fundamental-service/tests/test_empty_award_coverage.py -q
```

The exact command exited `0`. Pinned Ruff checks and formatting also passed:

```sh
uvx --from ruff==0.14.10 ruff check \
  fundamental-service/src/fundamental_service/contracts.py \
  fundamental-service/src/fundamental_service/equity_coverage.py \
  fundamental-service/src/fundamental_service/sec_source.py \
  fundamental-service/src/fundamental_service/snapshots.py \
  fundamental-service/src/fundamental_service/source_acquisition.py \
  fundamental-service/src/fundamental_service/sec_legacy_document.py \
  fundamental-service/tests/test_source_acquisition.py \
  fundamental-service/tests/test_sec_legacy_document.py
uvx --from ruff==0.14.10 ruff format --check \
  fundamental-service/src/fundamental_service/contracts.py \
  fundamental-service/src/fundamental_service/equity_coverage.py \
  fundamental-service/src/fundamental_service/sec_source.py \
  fundamental-service/src/fundamental_service/snapshots.py \
  fundamental-service/src/fundamental_service/source_acquisition.py \
  fundamental-service/src/fundamental_service/sec_legacy_document.py \
  fundamental-service/tests/test_source_acquisition.py \
  fundamental-service/tests/test_sec_legacy_document.py
uv run --frozen --project fundamental-service --with mypy==1.19.1 mypy \
  --follow-imports=skip --ignore-missing-imports --no-incremental \
  fundamental-service/src/fundamental_service/contracts.py \
  fundamental-service/src/fundamental_service/equity_coverage.py \
  fundamental-service/src/fundamental_service/sec_source.py \
  fundamental-service/src/fundamental_service/snapshots.py \
  fundamental-service/src/fundamental_service/source_acquisition.py \
  fundamental-service/src/fundamental_service/sec_legacy_document.py
python3 scripts/architecture_guard.py
uv run --frozen --project fundamental-service --extra dev python \
  docs/acceptance/issue-500-evidence/v22-msft-screen/verify-evidence.py
```

Each command exited `0`. The mypy check reported no issues in six Service
source files. The architecture guard found no boundary violations. The V22
source evidence verifier reported
`verified_v22_msft_screen_and_service_source_refusal`.

The V23 Service changes modify files in the v11 retained annual-mapping
execution closure. The exact loader check therefore fails closed against stale
v11 hashes until its v12 successor is qualified. The preserved result is in
[`v11-closure-refusal`](v11-closure-refusal/). Do not omit this owner gate or
reuse a V22 CI result as evidence for the V23 head.

The first V12 candidate historical replay also failed with
`STATEMENT_RESULT_DIGEST_MISMATCH`. The new optional locator tuple was being
serialized as empty in legacy statement source records. The owner now excludes
that field only when empty, preserving the old canonical digest while retaining
nonempty locators in new artifacts. The original failure remains in
[`candidate-historical.log`](../retained-execution-v12/logs/candidate-historical.log).
The retry then correctly refused because the frozen candidate closure had not
yet been refreshed after the owner fix. V12 must rerun the frozen closure and
historical replay from the amended code commit.

The reproducing command was:

```sh
uv run --frozen --project fundamental-service --extra dev pytest \
  fundamental-service/tests/test_api.py::test_runtime_injects_deployment_data_release_trust_roots -q
```

It exited `1` because `retained_annual_mapping_policy()` rejected the changed
v11 execution closure before `annual_reads()` could run.
The exact stdout and stderr are preserved in
[`output.txt.gz`](v11-closure-refusal/output.txt.gz). Its compressed SHA-256 is
`2172f061552e347c251d035ddd2fe40d07c4bfaf5b582b30b8f592aca1491c6f`; the
decompressed output SHA-256 is
`7897e7162e75d61d71b6e7d219a46d5d856d3fb82f5348d325458ef49e1ce426`.

Independent `codex review --uncommitted` exited `0` and reported one P1:
requalify the pinned closure before enabling the change. The review output
identified the same `test_runtime_injects_deployment_data_release_trust_roots`
failure recorded above. V12 is the required resolution; rerun independent
review after installing and verifying the successor.

Formal MSFT Service preparation has not yet been rerun against V23. A source
locator pass will expose the actual plan documents to the existing coverage
producer. Any award or unsupported-scope finding remains a refusal or partial
result; the locator does not establish that awards are absent.
