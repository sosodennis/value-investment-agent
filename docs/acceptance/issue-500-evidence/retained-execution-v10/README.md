# Retained replay v10

This bundle requalifies the installed retained-mapping loader after v9. All 69
executing Service source files and their closure match v9. The successor binds
that predecessor, relocatable replay tooling, original input hashes, and the
current-source diagnostic identity. The loader that selects the qualified
resource is outside this execution closure and is separately bound by the
verified image. This qualification does not authorize a new filing, release, or
valuation.

The independent [source and bridge policy assessment](source-policy-assessment.md)
records the external source research, adopted accounting controls, and the
separate market-source and original-validation refusals.

The local replay package includes the #495 fixture report, record map, release
manifest rows, twenty mapping batches, four operator inputs, the #621 expected
input record, and the two #500 v5 predecessor outputs. The 78 content objects
read by the four-release replay total 438,214,264 bytes and remain in the
separately retained #495 recovery store. The reproducible input contract records
27 external source-file identities, names, sizes and SHA-256 digests, plus the
78 content-object paths, sizes and hashes, in `replay-input-manifest.json`.

To replay from another checkout, copy `replay-input-locator-template.json` to a
private local file, replace each placeholder with the corresponding retained
path, and pass the file in `ISSUE500_REPLAY_INPUT_LOCATOR`. Keep the locator
outside Git: it contains local paths, while the checked-in manifest binds every
external file and content object by identity, size and hash. The scripts reject
missing, added, duplicated or changed inputs before replay. They do not depend
on the original workstation path.

The v12 formal Service refusal is a current-source probe at
`2026-12-16T13:02:47Z` for CIK `0000019871`, security `CVR`, and `fcff_dcf-v2`.
It is not evidence for the separately screened historical `2026-04-15` case.
The verifier binds it to the copied Service result, source-plan request,
acquisition artifact, and capture timestamps. Damodaran country ERP,
industry-capital, and terms were unavailable. BEA, Treasury, and terms captures
were after that cutoff.

The fresh v16 Service reprobe used the same issuer and model at
`2026-12-16T17:37:00Z`, with the matching SEC DQC v31 profile. Both selected
originals, FY2025 accession `0000019871-26-000004` and FY2024 accession
`0000950170-25-046656`, returned `REQUEST_DEADLINE_EXCEEDED` during original
validation. The Service also returned
`ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING`; the reason for that separate identity
issue is unproved. It did not reach market acquisition, release, calculation,
or workspace publication. This request
included only two originals, below the model's three-of-five candidate history
rule, so it could not qualify a provisional calculation even if validation had
passed. The v15 DQC v18 run is retained as a failed profile control because that
catalog does not cover these two filing years. The earlier v12 market refusal
and this v16 validation timeout are distinct outcomes at different stages.

The existing Yahoo Finance adapter remains usable for its supported latest
session equity close and share-dilution inputs. It does not supply the required
country ERP, industry beta, or industry-capital evidence. No Yahoo price was
substituted for those roles.

The four commands in `replay-command-receipts.json` record candidate and
deployment-loader runs, exit codes, stdout sizes and hashes. Candidate and
official mapping outputs are byte-identical. Historical outputs also match
exactly except for the explicit identity value
`candidate_execution_source_snapshot` versus `deployment_loader`.
The deployment-loader runs used commit
`0c39b64fb0964ee1075a3aa8b15ce1d96b828813` and
`retained_annual_mapping.py` SHA-256
`bf537cece032bafbecfe6d58714e9dd212426cf15b2ed0ce00b19e8b6c812281`.

`runtime/source-reprobe-v10.json` binds the installed image, configuration,
source-plan identity, commands, output hashes, and classified outcomes. The
v16 command exited 0 because the Service returned a classified `blocked`
response. A zero runner exit does not mean preparation, release, or valuation
succeeded. The bundle verifier checks the v12 and v16 outcomes separately.
An independent Codex CLI review of commit `c196511a48e56f29a63780cac1f8aeb4ab629a4e`
found that the verifier did not bind the recorded runner `--source-revision` to
the outer runtime commit. The verifier now checks the parsed runner arguments,
the nested source revision, and the frozen CVR request identity. A negative
control changed the nested revision, rebuilt the bundle manifest, and confirmed
that verification failed with
`v10_probe_source_revision_and_request_binding`. The full review output, fix,
and negative-control result are in
[`source-revision-binding-c196511a.md`](reviews/source-revision-binding-c196511a.md).
The negative-control harness first requires the untampered bundle to pass. It
then rejects nested revision mismatch, wrong module invocation with a trailing
runner token, and an equals-form source revision override. A rollback probe
restored the earlier token-search logic in a disposable bundle and confirmed
that the module-invocation control failed under that regression. A nonexistent
locator also stops at the baseline check without printing any control result.

Set `ISSUE500_QUALIFICATION_ROOT` to this checkout's v10 bundle and
`ISSUE500_REPLAY_INPUT_LOCATOR` to a private locator that follows
`replay-input-locator-template.json` before rerunning the commands. The manifest
binds each external path's content by size and hash; a locator file itself is
local configuration and is not committed.
