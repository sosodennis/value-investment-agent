# V61 retained annual execution qualification

V61 directly follows the active V60 resource. It requalifies the updated
`valuation_preparation.py` source used to construct numeric share scenarios.
The candidate and installed closures each contain 87 executing sources. Their
closure digest is
`b1f830e123ef9d61a43c655bf5a112a2de4c1341ad1f5e8290283d8dc7aa4fa5`.

Candidate revision `e97e8d64035acc219968934d518fbb21a81c7bad` and installed
revision `47eea3954d98007c02584b3311cb6ec01046ac26` each reproduced 500
mapping decisions, 490 approved and 10 abstained. Both reproduced four
retained historical publications and 20 classifications. Candidate and
installed mapping digests match at
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
Candidate historical digest is
`6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa` and
installed historical digest is
`bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. Resource
SHA-256 is
`78a4fd43c850d7b62c318a3920a5a00d4f994a5edf0186b1aedccdf1e760f32a`.

The retained replay locator had SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. Its
private locator and content artifacts remain in the #500 qualified evidence
directory.

All commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync` with the
Fundamental Service virtual environment. Each command exited 0.

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v61"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/freeze-v61.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/build-candidate-resource.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/verify-v61.py"
```

The machine-readable replay results are in
[`verification-summary.json`](verification-summary.json). This qualification
is a retained mapping replay receipt. It is not a positive valuation result or
a #500 acceptance item.
