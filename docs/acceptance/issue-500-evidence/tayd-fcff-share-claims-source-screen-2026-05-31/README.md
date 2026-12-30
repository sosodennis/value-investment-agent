# TAYD annual parser replay

This replay tests the first source-admission owner for the retained TAYD
FY2024–FY2026 filings. It verifies each XBRL archive and primary-document SHA,
loads the complete filing DTS, applies the pinned SEC EFM and DQC v31.0.3
resources, and binds the filing date through the public DQC context helper.
The compressed reports preserve all normalized facts, findings, parser
identity, taxonomy identity, and source-bound filing context.

## Commands

Working directory for every command was
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/parse_retained_original.py 0001376474-24-000456 docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/0001376474-24-000456-parser-report.json.gz
```

Exit 2. The parser returned 541 facts and 42 findings. Active blocking DQC
codes were `DQC.US.0067.7644`, `DQC.US.0081.9278`,
`DQC.US.0154.10068`, and `DQC.US.0170.10103`. Report SHA-256 was
`2421430285341e415dfcb9d6fa802f324d8972293975fa53d5139c5e7f8d33fc` and
gzip SHA-256 was
`1d130eb0111a5c3399339f34f3e2e71aa13abd8d163be77e18ea67932be08125`.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/parse_retained_original.py 0001376474-25-000751 docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/0001376474-25-000751-parser-report.json.gz
```

Exit 2. The parser returned 541 facts and 44 findings. Active blocking DQC
codes were `DQC.US.0005.17`, `DQC.US.0067.7644`, `DQC.US.0081.9278`,
`DQC.US.0154.10068`, `DQC.US.0170.10103`, and `DQC.US.0202.10702`. Report
SHA-256 was
`ccf7e6744fb7ecd7a7009ebb937f68034d602312e1d9aed5fda3a05d2e254d70` and
gzip SHA-256 was
`fd83233d50c05de28850bd92165c542443139d6a551c8dd9c6923dbf958daec2`.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/parse_retained_original.py 0001376474-26-000567 docs/acceptance/issue-500-evidence/tayd-fcff-share-claims-source-screen-2026-05-31/0001376474-26-000567-parser-report.json.gz
```

Exit 2. The parser returned 538 facts and 49 findings. Active blocking DQC
codes were `DQC.US.0041.73`, `DQC.US.0067.7644`, `DQC.US.0079.7657`,
`DQC.US.0081.9278`, `DQC.US.0154.10068`, `DQC.US.0170.10103`,
`DQC.US.0202.10702`, `DQC.US.0220.10748`, and `DQC.US.0221.10749`. Report
SHA-256 was
`34557baf1fb2299d269bb1486208188dba339fbae983e829bf25d0f06faf2580` and
gzip SHA-256 was
`5a393fb7492268091dd4c134eceaf011551f8cdc620886c8d75e882a812312c4`.

The command uses exit 2 when any finding blocks under the filing-date-bound
DQC policy. That status means the evidence is reproducibly refused. It does
not mean parsing failed. The wrapper does not catch parser exceptions, so
resource, archive, hash, timeout, and parser failures keep their nonzero
exception status. A zero exit is possible only when the report has no
blocking finding. The output still reports `formal_release_admission=false`
because this parser screen does not construct trusted release evidence.

## Disposition

All three original DTS packages parse successfully, but each report has
active blocking DQC findings under the installed formal-release policy.
`verify_original_integrity` refuses any report with blocking findings, so
annual owner mapping cannot produce a trusted release from these originals.
No DQC finding was waived or reclassified. TAYD is NO-GO as the #500 positive
tuple on this retained source set. The parser replay is source and regulatory
evidence only. It does not establish annual-role admission, common-share
denominator admission, complete share-claims coverage, or a capital bridge.

The DQC policy digest on each bound report is
`58b4712c9ba643b28f23e98fbf69dc52a206f968522c954daad420808b6fcc94`. The
reports bind filing dates 2024-08-15, 2025-08-15, and 2026-08-18 to their exact
accessions. The first unproved judgment remains the trusted source admission
required before annual role mapping can be released.

## Owner contract check

From the same working directory, the formal release owner refusal case passed:

```sh
fundamental-service/.venv/bin/python -m pytest -p no:cacheprovider 'fundamental-service/tests/test_issuer_operating_release.py::test_signed_release_cannot_replace_original_source_or_regulatory_evidence[blocked_original-DATA_RELEASE_REGULATORY_BLOCKED]' -q
```

Exit 0, 1 passed in 1.10 seconds. This verifies the existing owner contract
that a signed release cannot override a source report with blocking regulatory
findings. It does not admit the TAYD reports.
