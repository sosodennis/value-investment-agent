# V66 retained annual execution qualification

## Disposition

The Fundamental Service exact-head run `52549062165` on
`4335f7c019f2ff9c800ef35b887efac8fad823c5` failed 12 tests because its
deployment-owned V64 qualification did not approve the changed
`equity_coverage.py` source. The failures all reported
`retained annual mapping policy is not approved for this deployment`.
The full run reported 7,788 passed and 872 skipped in 1,256.48 seconds.

V66 directly succeeds installed V64. It binds the current 87-source closure,
whose only changed source is `equity_coverage.py`. Candidate and installed
loader replays each reproduce 500 mapping decisions, 490 approved and 10
abstained, plus four historical publications and 20 classifications. Their
mapping digest matches at
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The V65 directory remains untouched. Its source freeze describes candidate
revision `a6532888570fdd6b4c6813e475aee2549dc7e603` and an
`equity_coverage.py` digest that differs from the current owner fix. V66 uses
the installed V64 resource as predecessor and qualifies the current source
closure directly.

This qualification verifies retained annual mapping execution only. It does
not admit a real capital release, create a positive valuation, or check a new
#500 product acceptance item.

## Identity

- Candidate revision `12c40e3c9ba26905376930f9ec3a8de1ccdc3239`
- Installed revision `5c4c44b675b8ef3e6d23f9fe98ddaae7049a5fe8`
- Direct predecessor `issue500-original31b-execution-v64`
- Predecessor resource SHA-256
  `393519932268d82c5481e914c1daaba371a5f829d591ebace9c15f5df235c8b7`
- Executing-source closure digest
  `13d8795af722c0099f0803a9d2c78807bbe3d8d509ff789b5754b5bb334931e3`
- V66 resource SHA-256
  `1ad8f744d519e8d4a00af93ecfbabaa04c3f1176bda4957d3093677c6cce0c88`
- Qualification input digest
  `1d24eec7a9191c7c35df7e2bfdb146d2b56747a04f7cf969e59ae0f156c6b5e8`
- Qualification output digest
  `dcc5b7717f345bd7d4285bfbe4607465ab478133f869b5b19a443d62b27850d7`
- Private replay locator SHA-256
  `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`

The full machine verification receipt is
[`verification-summary.json`](verification-summary.json). The first V66
verification attempt used the candidate worktree revision before the loader
and resource were committed. It refused with
`Installed replay must identify the installation commit`. That receipt is
preserved in `attempts/pre-install-12c/official/`. The installed replay was
rerun from the clean detached `5c4c44b67` worktree and verified against that
commit.

## Replay commands

The candidate worktree was `/private/tmp/issue500-v66-candidate` at candidate
revision `12c40e3c9ba26905376930f9ec3a8de1ccdc3239`. The installed worktree was
`/private/tmp/issue500-v66-installed-5c4c` at installed revision
`5c4c44b675b8ef3e6d23f9fe98ddaae7049a5fe8`. Both worktrees used the
Fundamental Service virtual environment from the main PR worktree.

Candidate freeze exited 0

```sh
cd /private/tmp/issue500-v66-candidate
PYTHONPATH=/private/tmp/issue500-v66-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/freeze-v66.py
```

Candidate mapping replay exited 0 with 500 decisions, 490 approved and 10
abstained

```sh
cd /private/tmp/issue500-v66-candidate
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v66-candidate/docs/acceptance/issue-500-evidence/retained-execution-v66 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v66-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/replay-scripts/candidate-replay.py
```

Candidate historical replay exited 0 with four publications and 20
classifications

```sh
cd /private/tmp/issue500-v66-candidate
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v66-candidate/docs/acceptance/issue-500-evidence/retained-execution-v66 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v66-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/replay-scripts/candidate-historical.py
```

Candidate resource build exited 0 and produced the V66 resource SHA above

```sh
cd /private/tmp/issue500-v66-candidate
PYTHONPATH=/private/tmp/issue500-v66-candidate/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/build-candidate-resource.py
```

Installed loader mapping replay exited 0 with the same 500 decisions

```sh
cd /private/tmp/issue500-v66-installed-5c4c
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v66-installed-5c4c/docs/acceptance/issue-500-evidence/retained-execution-v66 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v66-installed-5c4c/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/replay-scripts/candidate-replay.py --official
```

Installed loader historical replay exited 0 with four publications and 20
classifications. V66 verification exited 0 with
`PASS_CANDIDATE_AND_INSTALLED_LOADER`

```sh
cd /private/tmp/issue500-v66-installed-5c4c
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v66-installed-5c4c/docs/acceptance/issue-500-evidence/retained-execution-v66 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v66-installed-5c4c/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/replay-scripts/candidate-historical.py --official
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v66-installed-5c4c/docs/acceptance/issue-500-evidence/retained-execution-v66 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=/private/tmp/issue500-v66-installed-5c4c/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v66/tools/verify-v66.py
```

The affected Service owner tests passed 82 tests in 2.39 seconds across
`test_retained_annual_mapping.py`, `test_retained_annual_transfer.py`, and
`test_api.py::test_runtime_injects_deployment_data_release_trust_roots`.
Pre-commit Ruff and format checks also passed on the installing commit. The
candidate and installed worktrees were removed after replay. Their paths,
revisions, command exit codes and preserved artifact hashes are in the
[V66 cleanup receipt](cleanup-receipt.json). V57, V63 and the untracked V65
bundle remain untouched.

The fixed local head has not yet received exact-head CI.
