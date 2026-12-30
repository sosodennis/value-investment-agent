# V64 retained annual execution qualification

V64 directly follows installed V63. The only changed executing source is
`equity_coverage.py`. Its 87-source closure digest is
`cad0da5a3c29af448d0b261c7d0fd6870ea696aa5433ed5b39c2e572d4f61e83`.

Candidate revision `e792f26ebf693f6fc7c84edc13769ad5ad32f5df` and installed
revision `e117571456c298d5dc9f707c9db050afd71ab8b6` each reproduced 500
mapping decisions, 490 approved and 10 abstained, plus four retained historical
publications and 20 classifications. Candidate and installed mapping digests
match at `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. Resource SHA-256
is `393519932268d82c5481e914c1daaba371a5f829d591ebace9c15f5df235c8b7`.

This qualification verifies retained annual mapping execution only. It does
not establish a positive valuation, trusted capital release, or any #500
product acceptance item.

The private replay locator has SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. Candidate
replays ran from detached revision `e792f26ebf693f6fc7c84edc13769ad5ad32f5df`
in `/private/tmp/issue500-v64-candidate` after copying this evidence directory
there. Installed-loader replays and verification ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync` with the
Fundamental Service virtual environment. All listed commands exited 0.

Candidate commands:

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v64"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/freeze-v64.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/build-candidate-resource.py"
```

The candidate worktree was created with:

```sh
git worktree add --detach /private/tmp/issue500-v64-candidate e792f26ebf693f6fc7c84edc13769ad5ad32f5df
cp -R docs/acceptance/issue-500-evidence/retained-execution-v64 /private/tmp/issue500-v64-candidate/docs/acceptance/issue-500-evidence/
```

Installed-loader commands:

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v64"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/verify-v64.py"
```

The verifier receipt is
[`verification-summary.json`](verification-summary.json). The V63 resource and
replay outputs remain pinned as the direct predecessor.
