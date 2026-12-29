# V60 retained annual execution qualification

V60 is the active retained annual mapping qualification. It directly follows
the installed V59 resource. The execution-source set is unchanged from V59.
Its 87-source closure digest is
`6d261e8a7b7da586ec244cb5e3b540b848c1084e109161dd62f7a02bfa5e073f`.

Candidate revision `0587339d7d57ae0d1e49ebde443500afa4e78bc5` and installed
revision `b2b1d17b6ac52c264a3bbde47a2b65baaec8abca` each reproduced 500
mapping decisions, 490 approved and 10 abstained. Both also reproduced four
retained historical publications and 20 classifications. Candidate and
installed mapping digests match at
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
Candidate historical digest is
`6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`; the
installed historical digest is
`bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The verifier
returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. The resource SHA-256 is
`c89d55a090785bca07fc26ddeaeeb0ff3d58817a589639414a8012ffc397afb3`.

This qualification verifies the retained mapping execution closure. It does
not establish a positive valuation, a trusted capital release, or any #500
acceptance item. The original certificate and retained predecessor resources
remain pinned.

The retained replay locator had SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. The
private locator and content artifacts remain in the #500 qualified evidence
directory.

All commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync` with the
Fundamental Service virtual environment. Each command exited 0.

```sh
export PYTHONPATH="$PWD/fundamental-service/src"
export ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v60"
export ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/freeze-v60.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/build-candidate-resource.py"
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py" --official
fundamental-service/.venv/bin/python "$ISSUE500_QUALIFICATION_ROOT/tools/verify-v60.py"
```

The machine-readable results are in
[`verification-summary.json`](verification-summary.json).
