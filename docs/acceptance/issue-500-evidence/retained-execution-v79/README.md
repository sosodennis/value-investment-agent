# V79 retained annual execution qualification

V79 follows the clean internal symbol cutover. It moves all active in-repository
callers to their contract owners and removes same-name re-exports from the
automatic mapping, fiscal preparation/discovery, parser evidence, operating
scenario, quarterly accounting and release projection modules. HTTP/OpenAPI/CLI
contracts and retained decision outputs remain unchanged. Historical verifier
scripts stay at their original Git revisions so their recorded imports remain
replayable.

V78 is the immutable predecessor. The V79 execution closure retains the same
92 source names and changes five pinned hashes: `automatic_mapping.py`,
`automatic_mapping_batch.py`, `automatic_mapping_runner.py`,
`quarterly_capital_fact_set.py` and `quarterly_mapping.py`. Its closure digest is
`d3c2548a3a47d47a4df8f1b02db0242792a0d563697cf2d2bb04923008cb01b0`.
The V78 resource SHA-256 is
`8eab443b84ab6eebe2cef625b88a1bd4709dff1aaf2ceab4c1ad60c584e60fb0`.

## Replay inputs

Use the authorized locator at
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json`.
Its SHA-256 is
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. The
locator file is local qualification input and is not included in this packet.

## Candidate replay

The candidate revision is `bb0f1da867b958872b382732dc1515d71fccbdf3`. From the
repository root at
`/Users/denniswong/.codex/worktrees/issue696-symbol-clean-cutover`, Python
3.12.12 ran each command below with exit code 0.

```sh
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/freeze-v79.py
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/replay-scripts/candidate-replay.py
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/replay-scripts/candidate-historical.py
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/build-candidate-resource.py
```

The candidate replay reproduced 500 mapping decisions, 490 approved and 10
abstained, with SHA-256
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`. Historical
replay passed with four publications and 20 classifications at SHA-256
`6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Both
outputs match V78. The candidate resource SHA-256 is
`5ef0dbfc8b31008ba72b8f68404134735939b00eeb71f4ac39361f572e8b476c`.

## Installed-loader replay

Installation revision is
`096675b3277d0d045c9ea118f688d27abd556a92`. From the same repository root and
Python 3.12.12, the installed loader printed `92`. The official mapping and
historical replay commands and verifier exited 0.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/replay-scripts/candidate-replay.py --official
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/replay-scripts/candidate-historical.py --official
ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v79 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v79/tools/verify-v79.py
```

Installed mapping returned `PASS_SAVED_CANONICAL_500`, 500 decisions with 490
approved and 10 abstained, at SHA-256
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
Historical replay returned `PASS`, four publications and 20 classifications,
at SHA-256
`bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The V79
verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. The installed resource
SHA-256 is
`5ef0dbfc8b31008ba72b8f68404134735939b00eeb71f4ac39361f572e8b476c`.
`verification-summary.json` stores the exact candidate and installation
revisions, closure and resource hashes, output digests and locator digest.

V78 and V77 stale-identity refusal controls passed at the installed revision
with the supported V79 resource check. The command exited 0 with three passed
tests.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --extra dev --python 3.12.12 --locked python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_retained_annual_mapping.py::test_v79_resource_uses_a_supported_qualification_id fundamental-service/tests/test_retained_annual_mapping.py::test_v77_execution_identity_refuses_symbol_cutover_sources fundamental-service/tests/test_retained_annual_mapping.py::test_v78_execution_identity_refuses_alias_cutover_sources
```

The public contract checks preserve the canonical OpenAPI output at 47 paths
with SHA-256
`7567f54a266c367816539d11487814b7ddb292519deff998bd6b0426c0183f4a`. Both
affected CLI `--help` outputs matched V78 byte-for-byte. Each current command
exited 0, and each `cmp` exited 0.

```sh
uv run --project fundamental-service --python 3.12.12 --locked fundamental-approve-mapping --help
uv run --project fundamental-service --python 3.12.12 --locked fundamental-data-release-canary --help
```

The `fundamental-approve-mapping --help` output has SHA-256
`9728f95c4c9ffc31ef7b8d3ecfefd307b3b0f51caeffde450d0a65146850b7fe` and 15
lines. The `fundamental-data-release-canary --help` output has SHA-256
`ca6ce54d481e6e5177edf5df198b09e657de8a522229caa195fc0867259d53d4` and 22
lines. V78 baseline outputs were captured at
`/private/tmp/issue696-v78-installed`.

## Failed probes and correction

The first V79 resource owner test was run before the resource was installed. It
exited 1 with `FileNotFoundError` for
`retained-annual-mapping-31b-execution-500-v79.json`, which supplied the red
control before installing the candidate resource. After installation, the
loader preflight exited 1 because the qualification model's supported-ID
`Literal` ended at V78. The V79 ID was added to that owner contract. The same
loader preflight then printed `92`, and the affected test suite passed 608 with
795 skipped in 52.37 seconds. These failures were local owner-contract gaps;
the source-bound refusal behavior remained intact throughout.
