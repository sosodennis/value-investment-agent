# V37 retained annual mapping qualification

V37 is the installed-loader successor after the quarterly mapping source
closure reached its final V36 owner code. It preserves V36 and does not grant
filing, release, publication or valuation authority.

## Frozen identities

- Candidate code head: `7a742d64c040483de0b61288bed6e97925b61b6c`.
- Predecessor: `issue500-original31b-execution-v36`, resource SHA-256
  `ddffcd699fd2d72392665e4f99daced034a50c620531e1a7fd5eab8747dab5ca`.
- Execution closure: 78 files, digest
  `8046c90fb060a64f2556788ade462678fdeb32175d29e3238c1a82b488da80ec`.
- V37 resource SHA-256
  `fb8c9d8e1f7c528f100ff4f8b4f398743487734e10c4ba4a9f0a6fb73f6dfed4`.
- Mapping output SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`:
  500 decisions, 490 approved and 10 abstained.
- Candidate historical output SHA-256
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`;
  installed historical output SHA-256
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
  Both cover four publications and 20 classifications.
- V37 verifier status: `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

## Commands and exits

Commands ran from the quarterly operation worktree root. The private replay
locator remains outside Git and is hash-bound by the retained replay manifest.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v37 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/replay-scripts/candidate-replay.py
```

Candidate mapping replay: exit 0, 500 decisions, 490 approved and 10 abstain.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v37 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/replay-scripts/candidate-historical.py
```

Candidate historical replay: exit 0, four publications and 20 classifications.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v37 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/build-candidate-resource.py
```

Resource builder: exit 0; candidate resource SHA matches the installed resource.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v37 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/replay-scripts/candidate-replay.py --official
```

Installed-loader mapping replay: exit 0, output equal to the candidate.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v37 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/replay-scripts/candidate-historical.py --official
```

Installed-loader historical replay: exit 0, four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v37/tools/verify-v37.py
```

Verifier: exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The V36 pre-install attempt remains preserved under `attempts/`. It failed
because the candidate V36 resource had not yet been installed. V37 is the
verified installed-loader successor; V36 and all earlier resources remain
immutable.

No valuation-positive Service artifact, release, calculation, workspace
waterfall or Decimal oracle is established by this historical qualification.
