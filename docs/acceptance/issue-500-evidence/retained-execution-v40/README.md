# V40 retained execution qualification

V40 is the installed-loader successor to V39. It preserves its predecessor
resource and replays the same retained annual mapping/history set. The
qualification grants no new source, mapping, publication, release, or valuation
authority.

## Exact identities

- Candidate implementation commit: `17fb91e1eb1971fe62e5f908703c27b31302b251`.
- Predecessor: `issue500-original31b-execution-v39`, resource SHA-256
  `e1097d2ded33dcccf1d94de44287e175eddf1ef9ef8b228020613bfb8479a02b`.
- V40 resource SHA-256
  `c21f0cba48abb701120183ea216f71ae231e15627b8e5e85646d4c6c4e744d80`.
- Execution closure: 79 files, digest
  `bddf555aae98b79f7b53eab9a991045c589bbccd84f132666aa151c36b0b75cc`.
  Relative to V39, only `accounting_roles.py` and `current_debt_mapping.py`
  changed inside the execution closure.
- Mapping output SHA-256
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`:
  500 decisions, 490 approved and 10 abstained.
- Candidate history SHA-256
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`;
  installed history SHA-256
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
  Both cover four publications and 20 classifications.
- Verifier: exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

## Commands and outcomes

All commands ran from the quarterly operation worktree root. The private
replay-input locator remains outside Git and its SHA is bound in the retained
manifest.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src \
ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v40 \
ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json \
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v40/tools/replay-scripts/candidate-replay.py
```

Candidate mapping replay: exit 0, 500 decisions, 490 approved / 10 abstain.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src \
ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v40 \
ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json \
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v40/tools/replay-scripts/candidate-historical.py
```

Candidate historical replay: exit 0, four publications / 20 classifications.
After installing the exact V40 resource and updating the retained loader, the
same two commands with `--official` both exited 0 with matching outputs.

```sh
PYTHONPATH=fundamental-service/src \
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v40/tools/verify-v40.py
```

Verifier: exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

V40 verifies retained qualification/refusal behavior only. It is not a
valuation-positive Service artifact, release, calculation, waterfall, or
per-share Decimal oracle.
