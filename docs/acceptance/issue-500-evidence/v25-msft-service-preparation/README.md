# V25 MSFT formal Service preparation

This attempt reran the saved Microsoft source plan through the installed Fundamental Service image after the accession-index source-owner changes. It used CIK `0000789019`, model `fcff_dcf`, ticker `MSFT`, cutoff `2026-12-17T00:00:00Z`, and the five FY2022–FY2026 annual originals. The source-plan configuration digest is `a909c1027dbe0036636c1b866f33349451739ce4d8fc533071f127d7aa8d4e7e`; the compiled plan digest is `ab8e1db0a344267bc03aead4b29a5acc8b24a67fe285e8cee8b364d66a0b8752`.

The Service was ready at `http://127.0.0.1:19931/readyz` with SEC identity resolution configured. The isolated Compose project was `value-investment-agent-denniswong-500-v23-msft`, using the seven Compose files and private environment file listed in [`runtime-identity.json`](runtime-identity.json). The Service image was `sha256:f211eb2827bc3e87312d149fb898dd925a633b45b7f13280dbefca2abaec1113`.

The command ran `fundamental_service.preparation_runner` directly inside that image with the exact plan digest, source revision `2bad057b427de70bb4273e4c933dce4e7719b1bc`, the task's machine-key file, `--prepare-only`, and a 600-second deadline. It exited `2` with `SEC retry delay exceeds the request deadline`. The Service audit contains three failed SEC acquisition attempts and one terminal `REQUEST_DEADLINE_EXCEEDED`; those rows have no captured source hashes. The exact HTTP status and retry header were not retained.

The attempt produced no `sec_ingestion_acquisitions`, source-preparation result, release, calculation, bridge artifact, or per-share value. It does not establish an award refusal or absence. The existing source-plan and original-preparation artifacts remain identified in `runtime-artifact-index.json`. The earlier 900-second issuer-runner timeout in the [archived V14 MSFT runtime record](https://github.com/sosodennis/value-investment-agent/tree/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence/retained-execution-v14/runtime/msft) remains separate and unchanged.

The first unproved judgment is whether the SEC acquisition stage can complete under the configured request deadline after the retained-original checks for this same plan. Resume only after the owner can retain the failed HTTP response metadata and a new bounded run can complete SEC acquisition without repeated identical retries. Then inspect the official role and market-policy artifacts before attempting release, calculation, workspace, or Decimal checks. The existing V22 award-source refusal remains the prior source result; V25 does not replace it.

## Read-count probe

I used the five real retained MSFT validation artifacts from the V23 service volume and called only the owning `_restore_original_sources()` method. The probe made no network request and wrote nothing to the volume. The before and after receipts bind the same preparation artifact, five validation artifact IDs and content hashes. Run `instrumented-dts-restore-probe.py` inside an image with the service dependency set, the same retained volume mounted read-only, and the current worktree source mounted read-only. Run `dts-read-probe-verification.py` to compare the receipts.

Before the change, the five restores made 46 content-store `get()` calls and read 228,046,233 payload bytes. Afterward, they made 33 calls and read 221,739,390 bytes. The reduction is 13 reads and 6,306,843 bytes per restore pass. Each accession has one parent archive read plus one additional parent archive read for every DTS member before the fix. Afterward, each parent archive is read once. The no-DTS control remains 20 calls and 211,400,198 bytes. Corrupting either a parent archive or a DTS member still returns `ORIGINAL_PREPARATION_INVALID`.

The earlier `retained_input_loader_reads` receipt reports 814,318,232 bytes across 100 reads. Its collector also counted the later restore passes and corruption controls, so those totals are not a one-time artifact load. The process-rchar experiment below separates the initial artifact load from source reads.

The earlier process observation recorded 17,877,317,072 bytes of process `rchar`, 4,206,592 bytes of process `read_bytes`, and rounded cumulative Docker block I/O of 596 MB read. It did not sample counters at process start or separate parser, network, artifact-store, PostgreSQL, and source-file reads. The [process I/O record](process-io-observation.json) keeps these metrics separate. The DTS fix removes 6.31 MB from the measured restore pass. It does not explain the 17.88 GB process counter.

## Process-rchar experiment v3

I used the five retained MSFT validation artifacts from the V23 service volume.
Their parent preparation is `original-preparation:55c1940e60a3b1ff7cee5e6f77eb5eb0f963e19596c3183c605f0e3bf1df3d19`, with content hash `4fb5fb3311d8c1af1457c1abca64de96bd21f93c96bc218056abaab6b2c0862b`.
The [result receipt](process-read-experiment-result.json) binds all five validation artifact IDs and hashes. The [attempt receipt](process-read-experiment-attempts.json) preserves the failed harness runs and cleanup.

The successful command ran with exit code `0`:

```sh
docker run --rm --name value-investment-agent-500-v25-process-read-experiment --network none --read-only --cap-drop ALL --security-opt no-new-privileges --cpus=2 --memory=2g --tmpfs /tmp:rw,noexec,nosuid,size=64m --mount type=volume,src=value-investment-agent-denniswong-500-v23-msft_fundamental-service-data,dst=/var/lib/fundamental,readonly --mount type=bind,src=/Users/denniswong/.codex/worktrees/issue-500-qualified-bridge/value-investment-agent,dst=/worktree,readonly value-investment-agent-issue500-v21-prsi-fundamental-service:latest /bin/sh -lc 'PYTHONPATH=/worktree/fundamental-service/src /app/.venv/bin/python /worktree/docs/acceptance/issue-500-evidence/v25-msft-service-preparation/process-read-experiment.py' > docs/acceptance/issue-500-evidence/v25-msft-service-preparation/process-read-experiment-result.json
```

The source volume and worktree were mounted read-only. The container had no
network or database and used the existing image only for its Python environment.
The current worktree source was mounted separately. This run did not start a
Service, request SEC data, or invoke Arelle or another financial parser.

The initial input stage read the preparation artifact and five validation JSON
files in six reads. It returned 97,371,993 payload bytes, with a process
`rchar` delta of 97,372,093 bytes. The extra 100 bytes are counter-sampling
overhead. `read_bytes` remained zero because the files were in the page cache.
This supersedes the old description of 814 MB as an input-loader pass. That
older total aggregates the loader, restore passes, and negative controls.

The actual `_restore_original_sources()` path read 228,046,233 payload bytes in
46 gets before the parent-ZIP memo. The current owner code read the same
five-source outputs in 33 gets and 221,739,390 bytes. Process `rchar` fell from
228,046,334 to 221,739,491 bytes. The 6,306,843-byte reduction is 2.8% of that
restore pass. All five restored-source output digests matched. The no-DTS
control was unchanged, and corrupt parent and member controls still returned
`ORIGINAL_PREPARATION_INVALID`.

The source-check comparison replays `OriginalPreparation.read_validation()`
references and parser-content hashes from the five actual validation JSONs.
It found 53 references to 33 unique `(hash, media_type)` identities. One
unique-set close verification remained in both runs. The baseline used 53
source gets plus 33 close gets, for 86 gets and 654,879,182 bytes of process
`rchar`. The candidate used 33 source gets plus the same 33 close gets, for 66
gets and 443,478,984 bytes of `rchar`. That saves 211,400,198 bytes, or 32.3%
within this measured source-content path. Hash work fell from 1,309,757,956 to
886,957,560 bytes. The unique identity digest stayed
`9075cab31c7a31181a09196b8b5e5d43558c0e488a18768c64dbeae229d460a3`.

The owner change skips repeat checks only inside one scoped validation read,
where `OriginalPreparationReads` records the consumed identity for a full hash
check at close. Standalone validation reads still check every reference. The
change retains the close-time content and metadata checks and stores no source
payload cache. A targeted test confirms both behaviors, including one close
read per consumed identity.

The restore phase invokes the current source-owner method on real retained
bytes. The source-check phase replays its reference loop over the actual
validation JSONs; it does not invoke `OriginalPreparation.read_validation()` as
a full artifact read. The owner test exercises that actual method and its close
verification. The probe does not count artifact-store reads, PostgreSQL I/O,
SEC socket reads, parser actions, or repeated outer calls in the V25 service
process. It therefore proves a bounded, reproducible read amplifier and its
local reduction. It does not attribute the earlier 17,877,317,072-byte process
`rchar` sample to this owner or explain that total. The V25 SEC-deadline refusal
remains unchanged.

The Python source-read experiment records `parser_invocations_in_probe: 0`.
The 17.88 GB process observation and this bounded probe remain separate
measurements. Do not add process `rchar`, process `read_bytes`, Docker block I/O,
and PostgreSQL reads as if they measured the same bytes.

## SEC retry diagnostics

The source owner now carries the failed request URI, HTTP status, attempt number, raw `Retry-After` value, parsed delay, scheduled retry timestamp, and observation timestamp on `SecSourceError`. The SEC ingestion audit stores those diagnostics in an additive JSONB column while retaining its existing outcome code. A separate disposable PostgreSQL check passed and removed its test volume; see [retry-diagnostics-postgres-test.json](retry-diagnostics-postgres-test.json).

The V25 attempt predates that schema and does not contain the status or retry header. No automatic waiting or retry was added. A later bounded attempt must use the retained diagnostic to wait for the SEC window and resume the failed source stage without claiming that the earlier failed request produced evidence.

The V23 Service, Postgres, and parser-scratch volumes were preserved. The project containers and network were stopped after evidence collection; the cleanup receipt is [`runtime-cleanup.json`](runtime-cleanup.json).

The current-head follow-up is recorded under
[`v26-msft-service-preparation`](../v26-msft-service-preparation/attempts.json).
It used the same V23 volumes and source-plan digest after rebuilding the Service
image from the current branch. The plan and automatic mapping trust root remain
bound to source revision `2bad057b427de70bb4273e4c933dce4e7719b1bc`, so the
first attempt was refused before acquisition when the runner was incorrectly
given the new commit. A corrected non-root run reached the retained
parser-action evidence and stopped with
`PARSER_ACTION_EVIDENCE_INVALID: parser delivery binding differs`.

That run sampled the same Service process at one-second intervals. It exited
`2` after 14.471 seconds with `rchar=1,412,345,011`, `read_bytes=0`,
`syscr=80,298`, `syscw=8,226`, `wchar=656,893`, and `write_bytes=4,096`.
The parser build and delivery controls stayed fail-closed. No new SEC
acquisition audit or ingestion acquisition was written, and no release,
calculation, bridge, or per-share artifact was produced. The trace shows that
the current-head retained-evidence path can consume over a gigabyte before its
parser delivery refusal, but it does not prove that this one bounded run
explains the earlier 17.88 GB V25 lifetime counter. The next owner step is a
separately qualified parser-action delivery for the current runtime, followed
by stage attribution. Do not weaken the build identity or reuse old parser
evidence by digest alone.
