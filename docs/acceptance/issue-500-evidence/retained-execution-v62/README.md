# V62 retained annual execution qualification

V62 directly follows the installed V61 resource. Its only changed executing
source is `valuation_preparation.py`. The frozen closure contains 87 sources
and has digest
`7fe1d8a6f47afbddf669bd8ed8afdfda9aff25c28e8bbf51ba6df9eaeeb4be65`.

Candidate revision `bc90322940d0ecd529e069567024dfc732312b2a` and installed
revision `4e3f48f0dbb9b46667f6ecef9f0660bbdd462e6e` each reproduced 500
mapping decisions, 490 approved and 10 abstained. Candidate and installed
mapping digests match at
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`. Both
also reproduced four retained historical publications and 20 classifications.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. The installed
resource SHA-256 is
`d5ad728ef9c1250de31239222d7011b0ae51a046a453ca475fd185b131aafe6d`.

This verifies the retained annual mapping execution closure. It does not
establish a positive valuation, trusted capital release, or any #500 product
acceptance item. The numeric share-claims scenario and this retained-mapping
qualification remain separate evidence.

The private replay locator has SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. Its
contents and the retained artifacts remain in the #500 qualified evidence
directory. The commands below ran with the Fundamental Service virtual
environment. Candidate commands ran from
`/private/tmp/issue500-v62-candidate`, a detached checkout of the pinned
candidate revision, after the V62 evidence directory was copied there. The
official replay and verifier ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

Candidate mapping replay and historical replay exited 0:

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v62"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py"
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py"
```

The pinned candidate worktree was prepared with:

```sh
git worktree add --detach /private/tmp/issue500-v62-candidate bc90322940d0ecd529e069567024dfc732312b2a
cp -R docs/acceptance/issue-500-evidence/retained-execution-v62 /private/tmp/issue500-v62-candidate/docs/acceptance/issue-500-evidence/
```

Installed-loader mapping replay and historical replay exited 0. The verifier
exited 0:

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v62"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py" --official
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py" --official
/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/verify-v62.py"
```

The verifier receipt is
[`verification-summary.json`](verification-summary.json). The candidate
qualification and V61 predecessor bytes remain pinned.
