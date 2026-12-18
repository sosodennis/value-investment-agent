# V28 MSFT formal source-preparation result

This is a formal Service result, not a valuation-positive acceptance. It records a
bounded resume over the five retained MSFT annual originals after the V27 owner
fixes and the current-policy source-plan recompile.

## Pinned inputs and runtime

- PR branch `codex/issue-500-qualified-bridge`, source commit
  `84d2cd36bdcc6c943932e9e93809bebce5eb5d3d`.
- Issuer CIK `0000789019` (MSFT), model `fcff_dcf` / `fcff_dcf-v2`, valuation
  timestamp `2026-12-17T00:00:00Z`, source revision
  `2bad057b427de70bb4273e4c933dce4e7719b1bc`.
- Five retained annual accessions: `0001564590-22-026876`,
  `0000950170-23-035122`, `0000950170-24-087843`,
  `0000950170-25-100235`, and `0001193125-26-323660`.
- Recompiled source plan: artifact
  `original-source-plan:1917b13d2a18926a54f282cf1ab5b1831e6a76ab145ed698333d85fd5ddc0bcd`;
  compiled plan digest
  `a7aad5eb975dfaf05812da57bde486c6dcc4a8cead6cdc21301b0f6688b0be3c`; its five entries pin mapping policy
  `de6d53cf44ab7d44bc9a3ba3a198b36008546c87985f000a0c4dc8d37af0413c`.
  The official preparation input is
  `source-preparation-plan-v28.json`, 20,851 bytes, SHA-256 / plan digest
  `f2f3988f4b5d838b0aac90c8583b0016727d56a38cdb14b3a75832b08e70d34e`.
- The source-plan compiler consumed original-preparation artifact
  `original-preparation:55c1940e60a3b1ff7cee5e6f77eb5eb0f963e19596c3183c605f0e3bf1df3d19:617557c81001e0e3ec16337f6fce81b8302736172a92bc70b6b6de1a9378d431`
  (content hash `ceda32bb3d2450574d38affb9e71033a0b8c4d41b9e6501723983391cd497cd3`).
- Isolated Compose project `value-investment-agent-denniswong-500-v23-msft`,
  Service/Postgres ports `19931`/`19932`, Service UID `10001`, image
  `sha256:a4a1b0344234da194a71a9697cd47a9e58f71ba7a1ecac503a259f453677fe5d`,
  trust-root SHA-256
  `240fb32b9c440a43b513b22b485a40b8ff73774d364195324bd7832abda860ec`.
  `/readyz` returned 200 and identity resolution was configured.

## Execution and result

The first attempt used a wrapper file under `/tmp`; the parser owner refused it
with `PARSER_ACTION_EVIDENCE_INVALID: current parser build is unavailable`
(exit 2; root process `rchar=667,286,890`, `read_bytes=0`). A minimal probe
showed the exact cause: the wrapper's `/tmp` directory was present in
`sys.path`, so the immutable parser-build guard raised
`IncompleteParserClosure: Python import path escapes the image closure`. This
was an invalid invocation control, not a source eligibility result. The guard
was not changed.

The runner was then invoked using the recorded stdin form from `/app`, keeping
`sys.path` inside the immutable image boundary:

```sh
docker exec -i -w /app value-investment-agent-denniswong-500-v23-msft-fundamental-service-1 \
  /app/.venv/bin/python - < process-tree-wrapper-v28.py
```

The wrapper's runner arguments are retained in `runner-command.json` and the
process trace. The Service runner command was
`fundamental_service.preparation_runner --plan /tmp/issue500-source-preparation-plan-v28.json --plan-digest f2f3988f4b5d838b0aac90c8583b0016727d56a38cdb14b3a75832b08e70d34e --runtime-source-revision 2bad057b427de70bb4273e4c933dce4e7719b1bc --actor codex-issue500-v28-msft --organization issue500-msft --machine-private-key /tmp/issue500-automatic-mapping-machine-key.pem --prepare-only --timeout-seconds 900`.

The runner exited `0` after 630.298 seconds and published
`source-preparation:16ff28829f8788900b8bceb915559f88fb26f10dd7e1d6203b25ce8c9de99717`.
The retained payload is 78,336 bytes; its SHA-256 equals the artifact content
hash above. The artifact is reloaded from the Service artifact owner, checked
against `SourcePreparationEvidenceV1`, and saved as
`source-preparation-artifact-v28.json`.

The artifact status is `blocked`. Four annual accessions refused with
`SEC_SUPPLEMENTAL_SOURCE_LIMIT`; the 2026 accession refused with
`SEC_NAMED_INDEX_IDENTITY_UNRESOLVED`. No acquisition snapshot or manifest was
published for those ingestions. The artifact reports all 25 required
capital/share/source roles missing. It also records
`BEA_CURRENT_GDP_SOURCE_INVALID`, `SOURCE_NOT_AVAILABLE_AT_VALUATION`, and
`SOURCE_UNAVAILABLE` among the market-input failures. In particular, the BEA
and Treasury evidence captured after the pinned valuation cutoff was not
admitted as if available on 2026-12-17, and the unavailable Damodaran source was
not replaced with a guess.

This first unresolved product owner is the bounded award/source role selector
for the selected MSFT model: the current automatic SEC award-source selection
exceeds its supported filing limit on four years, while one filing's named
index identity remains unresolved. The evidence does not prove award absence.
The market-source/cutoff failures are additional blockers. No trusted release,
calculation, EV/equity bridge, diluted-share total, per-share value, workspace
waterfall, or real-artifact Decimal oracle was produced. The V28 artifact is a
formal blocked result, not an estimate eligible for presentation as complete.

## Read trace and cleanup

The corrected runner's process-tree trace records root process
`rchar=31,862,648,585` over 630.298 seconds, `read_bytes=4,096`, and 14 short-lived
children not observed reading payload bytes. `rchar` is the process syscall
counter, not unique source bytes; it includes repeated local/runtime reads and
must not be called the original SEC payload size. Docker block I/O and database
read bytes were not measured in this run, so the trace does not attribute the
31.86 GB to one owner. The first `/tmp` invocation's 667 MB is a separate
invalid control and must not be added to the corrected run as unique input.

The dedicated runtime was stopped after evidence extraction with the recorded
Compose `down --rmi local` command (exit `0`). No project containers or network
remain; the three named V23 volumes remain preserved. The source originals and
plan inputs were not modified. `runtime-cleanup-v28-final.json` records the
observed cleanup.

## Evidence files

- `source-preparation-runner.stdout`, `source-preparation-runner.stderr`,
  `source-preparation-runner.exit-code.txt`: exact runner output and status.
- `process-tree-v28.json`: sampled process-tree counters, command and exit.
- `source-preparation-artifact-v28.json`: payload read back from formal Service.
- `original-preparation-v28.json`, `original-source-plan-v28.json`,
  `source-preparation-plan-v28.json`: upstream official preparation/plan inputs.
- `retained-validation-outcomes.json` and `new-retained-artifacts.txt`: retained
  validation identities and V28 preparation references; original payloads
  remain in the preserved data volume.
- `issuer-preparation-process-tree.json.xz`: compressed trace from the earlier
  V28 900-second issuer-preparation deadline attempt.
- `parser-build-probe-v28.py`: diagnosis of the invalid `/tmp` wrapper path.
- `invalid-wrapper-control-v28.json`: compact refusal and read-counter record for
  that invalid invocation.
- `runtime-identity.json`, `runtime-cleanup-v28-final.json`: runtime identity
  and cleanup.
