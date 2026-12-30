# V40 current-build CVR quarterly owner gate

This gate verifies two Service-owned CVR quarterly parser preparations and one
Service-owned current-debt mapping operation. It is a single capital-role
slice, not a valuation-positive case and not a release/calculation acceptance.

## Frozen tuple and source identity

- Worktree: `/Users/denniswong/.codex/worktrees/issue-500-quarterly-map-operation`.
- Branch: `codex/issue-500-quarterly-map-operation`.
- Implementation commit at the run: `17fb91e1eb1971fe62e5f908703c27b31302b251`.
- Qualification: `issue500-original31b-execution-v40`, resource SHA-256
  `c21f0cba48abb701120183ea216f71ae231e15627b8e5e85646d4c6c4e744d80`,
  predecessor V39 SHA-256
  `e1097d2ded33dcccf1d94de44287e175eddf1ef9ef8b228020613bfb8479a02b`,
  79 executing sources, closure digest
  `bddf555aae98b79f7b53eab9a991045c589bbccd84f132666aa151c36b0b75cc`.
- Compose project: `value-investment-agent-denniswong-500-quarterly-v35`.
- Service image: `sha256:c7ab1d7255cff229cb9207218998be4deb244ffda20c5638a978ffdd64566f6c`.
- Service URL: `http://127.0.0.1:19951`; Postgres port: `127.0.0.1:19952`.
- Parser build:
  implementation `99692c2d2254d28d3226c1242ef9595e7dd87d92cfdcedd74dadb13b09eaeb8a`,
  runtime `bb5afa04886d8461ef35dd532c975d795be1c9b9dba99be474e16f9e65953045`,
  output schema `2d0901c856da6b0e3ed317a445a479b47a63fdf003d5f3664f532ceed4b331a7`.
- Cutoff: `2026-12-21T14:15:50.918044Z`; acquisition capture times are
  recorded separately and are later than the cutoff. SEC `accepted_at` is the
  point-in-time availability witness and is before the cutoff for both filings.
- Q2: accession `0000019871-26-000022`, primary `cvr-20260630.htm`, raw primary
  SHA-256 `39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7`,
  accepted `2026-08-06T21:07:25Z`, parser fact digest
  `a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe`, report
  digest `826fcbe917a6e5ba03ba7c7482cdb49b9dc45034ea290f27f07e33a857f7fc9a`,
  response SHA-256 `d67587e4151e4c15f5663e5225e6b951132c136939bea7efffa3e025da7ef355`.
- Q3: accession `0000019871-26-000025`, primary `cvr-20260930.htm`, raw primary
  SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`,
  accepted `2026-11-06T16:31:34Z`, parser fact digest
  `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`, report
  digest `d7315e9483b75c9a3d6c0f6e9a05d36e0efe5619fe42f706a0c41fc7ada1371e`,
  response SHA-256 `8e9a160b66c3c6d08a45a8e3c736384c7c1cd13f6908ecca49ebeca211bf6a4d`.

Each parser preparation returned HTTP 200 and persisted normalized/archive
result, report, delivery and use artifacts. The primary and parser fact hashes
match the previously retained originals; parser reports pass EFM/DQC. The V40
Service build generated fresh action identities. Earlier V39 actions and the
V39 mapping refusal remain preserved; no old action was overwritten.

## Current-debt mapping result

The official `POST /v1/data/quarterly-mappings` call returned HTTP 200 with
`status=approved`, `reason_codes=[]`,
`source_evidence_status=verified`, and 9 eligible observation digests. The
owner selects the single Q3 `us-gaap:OtherLiabilitiesCurrent` observation:
USD 1,500,000 at 2026-09-30, while retaining the parallel dimensional debt
facts as corroboration and transaction/old-facility facts as exclusions. The
Q2 source proves the March 2025 credit facility was paid off/terminated before
the July 2026 related-party term note was entered. The Q3 fair-value sentence's
“June 2026 Related Party Note” label remains recorded as an excluded stale
label; it is not treated as a second claim.

The returned mapping is `quarterly-cvr-current-debt-v1` for
`current_interest_bearing_debt`. Its response SHA-256 is
`b82cfc77deab5b8a4bc30aa3b2f8c0edbcdca09efd791b4f8a46a4a0e810a32b`, request
digest `f1a06ce3a3a2b8a90e271f0fde8f29abf81fbbe92fa3c4b9751986c6f5e1eeec`,
decision ID
`quarterly-current-debt-b57da188e85d73b8408b956784f797182901922193b316a8ee8437bb3708f939`.
It is a mapping decision, not a canonical
fact, trusted release, full capital bridge, or valuation calculation. Other
required FCFF/capital/share/award/market roles remain unproved. #500 therefore
remains open and the delivery remains `Refs #500`.

An independent Decimal check read the persisted Q3 parser report bytes by the
report content hash and selected the emitted observation by its canonical fact
digest. Report SHA-256 `d7315e9483b75c9a3d6c0f6e9a05d36e0efe5619fe42f706a0c41fc7ada1371e`
contained exactly one matching fact, digest
`e014ff111c5151975a4bc50c057fdd308b9d5ad658bb46dfb7322d6779cd6e0e`, context
`C_4b135620-fb04-4b6e-9306-6dcd7cbea6b7`, instant `2026-09-30`, unit
`iso4217:USD`, value `1500000`. `Decimal("1500000")` matched the selected
accounting classification value. This checks only the current-debt role and is
not an EV-to-equity/share/per-share Decimal oracle.

## Commands and outcomes

- V40 candidate mapping replay: exit 0, 500 decisions (490 approved, 10
  abstain).
- V40 installed-loader mapping replay: exit 0, same 500 decisions/statuses.
- V40 candidate historical replay: exit 0, 4 publications / 20
  classifications.
- V40 installed-loader historical replay: exit 0, same 4 / 20.
- `PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v40/tools/verify-v40.py`:
  exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`. Restore the historical
  verifier and its inputs using the [archive index](archive-index.json).
- Focused owner/API tests:
  `uv run --frozen --project fundamental-service pytest fundamental-service/tests/test_retained_annual_mapping.py fundamental-service/tests/test_api.py fundamental-service/tests/test_quarterly_current_debt_mapping.py fundamental-service/tests/test_quarterly_mapping_operation.py fundamental-service/tests/test_cvr_current_debt_mapping.py fundamental-service/tests/test_current_debt_mapping.py fundamental-service/tests/test_accounting_roles.py fundamental-service/tests/test_standard_debt_mapping.py fundamental-service/tests/test_composite_debt_mapping.py fundamental-service/tests/test_registered_liability_residuals.py -q --tb=short`:
  exit 0, 522 passed / 18 skipped.
- Focused source type check: mypy 1.19.1 over the ten changed Service source
  paths: exit 0, no issues.
- Ruff 0.14.10 check and format check over the changed Service source/test
  paths: exit 0. `python3 scripts/architecture_guard.py`: exit 0.
- Compose `config --quiet` and `up -d --build fundamental-service`: exit 0.
- `GET /readyz`: exit 0, identity resolution configured.
- Q2 parser preparation `issue500-cvr-q2-parser-preparation-v49-v40`: HTTP 200,
  exit 0, 89.8s.
- Q3 parser preparation `issue500-cvr-q3-parser-preparation-v50-v40`: HTTP 200,
  exit 0, 86.8s.
- Quarterly mapping `issue500-cvr-quarterly-map-v52-v40-final`: HTTP 200, approved,
  verified, 9 eligible observations.

The first mapping attempt with newly prepared artifacts abstained because its
request paired the normalized result/delivery with the archive use artifact.
The original refusal remains in the execution log. The corrected request
paired each normalized result, report, delivery and use by the persisted
`action_key` and `delivery_binding_digest`; this pairing passed the Service
owner verifier. No caller-supplied facts were used.

## Remaining acceptance

No trusted valuation data release, calculation artifact, user workspace
waterfall, complete EV-to-equity-to-diluted-shares-to-per-share result, or
independent Decimal oracle exists. Product acceptance and #500 closure are not
met. The prior CVR V36 refusal remains the formal whole-model refusal control.
