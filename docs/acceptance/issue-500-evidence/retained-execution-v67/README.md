# V67 retained annual execution qualification

## Result

V67 is a direct successor to V66. Its frozen 87-source execution closure has
no changed mapping sources relative to V66. Candidate and installed-loader
replays produced the same 500 decisions, with 490 approved and 10 abstained.
Historical replay reproduced four publications and 20 classifications. The
verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

This qualifies retained annual mapping execution only. It does not admit a real
capital release, establish a positive valuation, or check a new #500 product
acceptance item.

## Identities

- Candidate revision `5c4c44b675b8ef3e6d23f9fe98ddaae7049a5fe8`
- Installed revision `77841dca2e937f9e4d7230e8ee4a7c6b9126f1a1`
- Direct predecessor `issue500-original31b-execution-v66`
- Predecessor resource SHA-256
  `1ad8f744d519e8d4a00af93ecfbabaa04c3f1176bda4957d3093677c6cce0c88`
- Executing-source closure digest
  `13d8795af722c0099f0803a9d2c78807bbe3d8d509ff789b5754b5bb334931e3`
- V67 resource SHA-256
  `34a632c43464b7fc2218718897c43da3548f4b29c61d3cb8fca890d554895422`
- Qualification input digest
  `5c06ee52b7430b465ad894a1a8f25e40727833ae5889bbf47115f9ca142264b8`
- Qualification output digest
  `880c7b2d97d6bba42436928788d01e8b471b03c9d7d7945918dc3bc5b98c7a04`
- Private replay locator SHA-256
  `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`

The machine-readable result is in
[`verification-summary.json`](verification-summary.json). The candidate and
official code identities and replay outputs are retained alongside it.

## Replay commands

Candidate worktree `/private/tmp/issue500-v67-candidate` was frozen at
`5c4c44b675b8ef3e6d23f9fe98ddaae7049a5fe8`. The installed worktree
`/private/tmp/issue500-v67-installed` used `77841dca2e937f9e4d7230e8ee4a7c6b9126f1a1`.
Commands used the Fundamental Service virtual environment from the PR worktree.

Candidate freeze exited 0. Candidate mapping replay exited 0 with 500 decisions,
490 approved and 10 abstained. Candidate historical replay exited 0 with four
publications and 20 classifications. Resource build exited 0 and produced the
V67 SHA above.

```sh
cd /private/tmp/issue500-v67-candidate
PYTHONPATH=/private/tmp/issue500-v67-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/freeze-v67.py
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v67-candidate/docs/acceptance/issue-500-evidence/retained-execution-v67 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v67-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/replay-scripts/candidate-replay.py
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v67-candidate/docs/acceptance/issue-500-evidence/retained-execution-v67 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v67-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/replay-scripts/candidate-historical.py
PYTHONPATH=/private/tmp/issue500-v67-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/build-candidate-resource.py
```

Installed mapping replay exited 0 with 500 decisions. Installed historical
replay exited 0 with four publications and 20 classifications. Verification
exited 0 with `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

```sh
cd /private/tmp/issue500-v67-installed
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v67-installed/docs/acceptance/issue-500-evidence/retained-execution-v67 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v67-installed/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/replay-scripts/candidate-replay.py --official
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v67-installed/docs/acceptance/issue-500-evidence/retained-execution-v67 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v67-installed/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/replay-scripts/candidate-historical.py --official
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v67-installed/docs/acceptance/issue-500-evidence/retained-execution-v67 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v67-installed/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v67/tools/verify-v67.py
```

The affected Service owner tests passed 83 tests in 2.54 seconds on the clean
installed worktree. Ruff, pinned Service Ruff, and format checks passed on the
installing commit.

## Preserved attempts

The first freeze attempt used the old sibling-directory predecessor path and
exited 1 with `FileNotFoundError`; V67 tools were corrected to read the frozen
`predecessors/v66` bundle. The first pre-commit attempt reformatted the V67
verifier and was rejected by the hook. Its complete candidate inputs, outputs,
and freeze hashes are preserved in [`attempts/pre-ruff`](attempts/pre-ruff).
The V67 qualification was then frozen and replayed again using the formatted
verifier. One initial installed replay was invoked from the PR worktree instead
of the installed worktree and exited 1 on the repository import-root check. The
rerun from `/private/tmp/issue500-v67-installed` passed. These invocation errors
did not change the product mapping outputs or authorize additional behavior.

V57, V63, V65, and V66 bundles remain preserved and unmodified.
