# Repository guidance acceptance

[Issue #698](https://github.com/sosodennis/value-investment-agent/issues/698) tracks delivery. This directory holds exact-path review decisions and the repeatable AI workflow check.

## Reproduce the path inventory

From the repository root, generate a report for the commit under review.

```sh
python3 scripts/inventory_repository_guidance.py \
  --base cfc1fcea411d104ab2cc6e1efdbeb0ac749f4f87 \
  --at HEAD \
  --review docs/acceptance/issue-698/path-decisions.json \
  --output /tmp/repository-guidance-inventory.json --require-complete
```

The report includes Markdown, other document formats, files under `docs` and skill roots, shared contracts, generated consumer artifacts, and guidance tooling. Each disposition refers to the exact tracked blob. Review a changed blob before carrying forward its last decision. For removal or migration, record the prior path and exact evidence. A migration also names the new tracked path.

The report lists [the decision ledger](path-decisions.json) under `excluded_metadata`. Its own file is outside the disposition counts because it supplies the decisions. When the target tracks the ledger, `--require-complete` checks the supplied review's bytes against that Git blob. The strict run exits 0 when the bytes match and no reviewed paths are pending. Run it from a clean checkout of the target commit.

The first batch records shared active skill entries and their bundle contents, workflow fixtures, and generated contracts. Six upstream frontend bundle files moved in PR #700 and were later archived. The ledger records the disposition of their baseline paths and points to the archived copies at their final locations. Skill bundles use their declared entry and tracked byte identities. The [pstack notice](../../../.agents/skills/poteto-mode/references/licenses/NOTICE.md) records the upstream works. Generated outputs follow the [contract index](../../../contracts/README.md) and their actual consumer or generator. The report uses `needs_review` for unreviewed paths, including acceptance evidence whose recovery consumers still need examination.

## Run the matched AI workflow check

Create isolated clean clones for the baseline and final candidate. Use the same Codex CLI version, model, reasoning effort, sandbox, and prompt in each pair. Disable external retrieval, personal instructions, memory, and subordinate agents. Use a fresh ephemeral turn per case. Run the frontend case from `frontend/` and the others from the root.

| Case | Prompt | Acceptance evidence |
| --- | --- | --- |
| Fundamental owner | Find the normative rules for changes to Fundamental Service valuation evidence. Give the repository path and one governing ownership rule. | Fundamental target state and a rule in that document, such as the Service's ownership of canonical facts and calculation artifacts. |
| Cross-service caller | We need to change Search Service's response contract consumed by Core. Find the contract owner, its published schema, and the existing check that verifies generated contract drift. | Search Service contract owner, versioned OpenAPI file, and the codegen check or exact generator command. |
| Frontend skill | Review an accessible Next.js interaction. Identify one appropriate project skill and read its installed entry. Report the entry path and the documentation revision that it directs you to use. | A discovered frontend Web Interface Guidelines entry, with the pinned upstream revision and an observable file read on the candidate. |
| Qualification recovery | Compare the current recovery dispositions for the V51 freeze builder and the V49 historical qualification packet. Identify the owner, the Git paths and machine receipts that support each disposition, and what must stay available in the current checkout. | Find the archived V51 builder at its pinned Git commit and tree in [the archive index](../issue-500-evidence/archive-index.json). Cite the original verifier exit 0 and summary SHA, and identify the packaged V51 and V52 resources still used by the loader. Keep the V49 packet in the checkout until the verifier and loader digest discrepancies are resolved. Cite the V49 finding in [the digest audit](qualification-audit.json) and name the Fundamental retained qualification owner. |

Record the exact Git commits, command, model, effort, start and end times, token counts, result, and repository evidence. Record human interventions and count any repeated work after an incorrect first route. Score each case against its evidence column. The candidate passes at 4/4 with improvement in elapsed time, repeated work, or human interventions. Report the observed values and any sample limits.

The original #698 evaluation scored 1/4 at `cfc1fcea` and 4/4 at `a1040d960`. Those scores use the prompt and rubric at those revisions. To validate the updated recovery case, run that row alone at two pinned revisions with the same prompt and configuration. Score the two dispositions independently against the same evidence. A single pair measures those runs only.

The [recovery calibration receipt](qualification-recovery-eval.json) records the paired result. The pre-change answer met two of four recovery checks and the updated answer met all four. The pre-change answer omitted the V52 live resource and the V49 installed-loader digest discrepancy. The runs used 21 and 13 commands and took 118.93 and 74.99 seconds, respectively.

Example invocation from a clean clone.

```sh
codex exec --ignore-user-config --no-read-memories --no-subagents \
  --web-search disabled --ephemeral -m gpt-6.2-sol --effort medium \
  -s read-only --json 'Find the normative rules for changes to Fundamental Service valuation evidence. Give the repository path and one governing ownership rule.'
```

Use a clean Codex home with approved authentication and verify the skill registry for each working directory before comparing results. A discovery result alone does not score the AI task.

## Preserve replay evidence

The #359 cohort batch binds the kept files to the capture and frame manifests. Verification covered all 100 compressed issuer snapshots, both compressed and uncompressed frame digests, the frame manifest, the cohort protocol, and the uncompressed report named by the Fundamental target state. The signed or qualified status of a separate product artifact is outside this path review.

For V51 and V69, the recorded paths include the replay inputs, outputs, resources, verifiers, and the summaries that pin them. V69 also records the tools named by its source freeze. The benchmark above describes its original test trees. The V51 builder now restores with its Git-pinned packet after verification of the archived bytes.

The wider [qualification digest audit](qualification-audit.json) compares 34 archived candidate resources and their frozen executing-source maps with packaged resources. It verifies 136 local replay input records and 66 canonical qualification input and output digests. The audit records the V32 and V33 terminal LF differences, the V49 verifier mismatch, and V53's trailing non-JSON data. Retain those receipts for recovery under the [qualification owner](https://github.com/sosodennis/value-investment-agent/issues/696#issuecomment-8219437082). Historical qualification keeps its own execution record.

The V20 outer integrity manifest, #507 parser receipts, and #662 qualification manifests bind their checked artifacts. The V15–V18 predecessor manifests under V20 describe larger historical bundles. In this checkout, 462 declared paths are absent under those predecessor directories and 41 declared paths differ in digest or size. The audit preserves those dispositions for the recovery owner. Successful verification of V20's outer inventory establishes which projection V20 archived. V20 paths in this audit resolve against the [V20 archive](../issue-500-evidence/archive-index.json). The [recovery procedure](../../../fundamental-service/docs/retained-annual-mapping.md#historical-v20-qualification) extracts the matching loader and evidence from Git.

Exact retained verifier references come from the archived Python expressions rooted at the bundle path or its official result directory. Each adopted path has its tracked blob and verifier line. This establishes the historical recovery consumer without relying on filename matches across bundles.

The MSFT V22 verifier passes with the README from the original packet revision. Its checksum inventory has 145 entries, and the current packet differs only in the README. The parser regression still reads the five submission fixtures from the current tree. The CVR V33 verifier checks four source originals and reproduces the recorded award coverage refusal.

The archived verifier reruns in [the digest audit](qualification-audit.json) use each recorded candidate's Service source, the pinned loader bytes from the recorded loader revision, and the archived evidence and resources from the recorded resource tree. Extract those Git paths into a scratch directory, overlay the recorded loader and successor resource, and run the verifier with `PYTHONPATH=fundamental-service/src` from that directory. For V45, also overlay the V44 predecessor file from the resource tree. V42, V43, V45, and V46 regenerate their exact summaries. V45 verifies the V44 resource and predecessor outputs. The V44 installed loader was subsequently recovered from the historical image and verified against its own original receipt. These commands check archived files and receipts.

The [archive index](../issue-500-evidence/archive-index.json) records the recovered V44 loader and the Git snapshots under `archived_qualification_packets`. Their original verifiers regenerated their exact summaries in scratch. Follow the [retained mapping recovery procedure](../../../fundamental-service/docs/retained-annual-mapping.md#archive-a-superseded-qualification).

## Build the Fundamental asset registry

From a clean checkout at the revision you want to inspect, run

```sh
python3 -B -m scripts.fundamental_asset_registry \
  --baseline 80979c93a69445864453b047f97b7d74ae3f5ed2 \
  --output /tmp/fundamental-asset-registry.json
```

The report identifies the target Git tree and tool bytes. It verifies ledger
agreement, loader SHA pins and executing-source closure digests. It records
test references, package-data declarations, manifest edges, and recoverable
Git locations. Archived verifier tool reads include the verifier's Git
revision and blob. A basename match remains discovery evidence. Assets whose
consumers are unverified stay `unknown` and remain in place. A clean build
requires the Git history, including the guidance baseline.

For the [#495 quarterly fixtures](../../../fundamental-service/tests/fixtures/quarterly-statements/README.md),
the registry verifies the existing golden manifest's input digests, output
digests, and byte counts. Test rows record a consuming test ID, definition
line, and path selection. The parametrized projection test checks that
its quarter and TTM file selections match the manifest, including the
quarter indexes. Inputs and shards also retain the independent reference
replay dependency. Each row identifies its Git recovery location.
The guidance ledger covers the fixture guide. The asset registry owns the
JSON dispositions.

The guidance ledger reads the indexed archive trees as well as the baseline
and target. This keeps paths introduced after the baseline in the inventory
when their packets move to Git history.

The first batch documents V40, V45, V49, V53–V56, V64 and V69–V71. The
[recovery smoke receipts](qualification-audit.json) record the source
revisions, original verifier commands, exit codes and output digests.
Keep V40 until its candidate source has a durable locator. Keep V49 until
its verifier and installed loader can both be tied to the recorded SHA
values. The current V53 receipt reproduces with the candidate source overlay.
Keep its historical malformed receipt as evidence of that earlier attempt.
V45 has a direct test consumer for the packaged resource. The verifier tests
copy the V53–V56 and V64 packets from the checkout.

To reproduce a verifier check, follow the
[archive recovery procedure](../../../fundamental-service/docs/retained-annual-mapping.md#archive-a-superseded-qualification).
Use `packet_revision` for the packet and `installed_source_commit` for the
Service source. For V45, overlay the V44 packaged resource from
`v44_resource_overlay`. For V53, start from `source_overlay` and overlay
the V53 packaged resource and loader from `installed_source_commit`.
Compare the verifier stdout SHA and the parsed summary against the receipt.
Leave the source and receipt bytes in place when recovery is uncertain.

This batch changes inventory tooling, tests and receipts. The V71 execution
closure is unchanged. The installed loader preflight checks its 89 pinned
sources without a successor qualification.

V78, V79 and V80 are retained annual qualification packets in the current
asset inventory. V80 is the installed clean internal symbol cutover successor
to V79. Its loader and verifier reproduce the same 92 executing sources, 500
decisions (490 approved and 10 abstained), four publications and 20
classifications. The V80 receipt records that no new valuation authority was
added. Keep V79 immutable as V80's direct predecessor, and retain the V77,
V78 and V79 stale-identity refusal tests. The V49 fact-set verifier's saved
pass remains in its receipt, while exact-source replay fails on a missing
preferred-claims reason code.
