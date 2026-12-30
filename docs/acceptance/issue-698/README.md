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

## Run the paired AI workflow check

The qualification recovery pair checks Git archive and packaged resource evidence.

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

The [archive index](../issue-500-evidence/archive-index.json) records the recovered V44 loader and the Git snapshots for V41, V47, V48, V50–V52, V60–V62, V67, and V68. Their original verifiers regenerated their exact summaries in scratch. Follow the [retained mapping recovery procedure](../../../fundamental-service/docs/retained-annual-mapping.md#archive-a-superseded-qualification).

Recover the [V22 qualification bundle](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance/issue-500-evidence/retained-execution-v22) from the same main revision, together with its V21 and V22 packaged resources. Overlay those resources on the V22 candidate source and run `verify-v22-bundle.py` from the extracted root with the Service Python environment. The archived verifier passed its 73-source closure and confirmed 500 mapping decisions, four publications, and 20 classifications.

Recover the [V42](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance/issue-500-evidence/retained-execution-v42), [V43](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance/issue-500-evidence/retained-execution-v43), and [V46](https://github.com/sosodennis/value-investment-agent/tree/9ee43fa17e41b1587d9298c9224c515fe5f54068/docs/acceptance/issue-500-evidence/retained-execution-v46) bundles from this main revision. For these three versions, use that revision for the bundle, installed resource, and predecessor resource. Keep the candidate source and loader revisions recorded in the audit. The original verifiers regenerated all three summaries byte for byte from those archives. The [V43 role disposition](../issue-500-evidence/retained-execution-v43/fcff-role-disposition-v43.json) remains local for the retained release readback.

Issue receipts retain their original recorded status and revision. The path ledger routes them to the owning GitHub issue and, for runtime manifests, the validator that reads the issue-numbered file. For issuer preflights, the ledger points to the archived verifier or exact source digest. Ten local preflight verifiers passed, including three that regenerated their tracked receipts byte for byte in scratch copies. These checks preserve the bounded source evidence and the failed role decisions.

The V24 MSFT fallback verifier confirmed the tracked source and the original `handoff_only` decision. The #475 design prototype regenerated byte for byte. The #497 prototype read 12 pinned cases and rendered 792 metric records at the recorded HTML digest. Recover the inputs, screenshots, reports, and prototype builders from the pinned [research archives](../../README.md#archived-documents).
