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

The candidate packet is complete. Installed-loader acceptance and the V78
stale-identity refusal control remain pending.
