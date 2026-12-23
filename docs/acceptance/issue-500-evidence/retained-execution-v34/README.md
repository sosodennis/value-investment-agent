# V34 retained annual mapping qualification

V34 replays the existing retained annual mapping and publication set after the
quarterly parser-evidence/mapping owner changed. It preserves V33 and adds no
filing, mapping, release, publication, or valuation authority.

## Frozen identities and result

- Candidate owner commit: `12907cf5028054d33f19430263d65b06c2741613`.
- Predecessor: `issue500-original31b-execution-v33`, resource SHA-256
  `0635c6a842825c3c2e64e451c37b23fcd95dee913e561b767f2875e26398d021`.
- Executing closure: 78 files, digest
  `adaccb621907d5594e4a141c171dafafa58c9e2e6b374f9d5098c552303046e0`.
- V34 resource SHA-256
  `c2635d6c839d5649cc212b161b0a369b4a0a034664b6fd5f9c036e18f9cc36b4`.
- Candidate and installed loader each reproduced 500 decisions: 490 approved,
  10 abstained. Mapping output SHA-256 is
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate historical replay reproduced four publications and 20
  classifications. Candidate output SHA-256 is
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`; installed
  loader output SHA-256 is
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
- `verify-v34.py` returned `PASS_CANDIDATE_AND_INSTALLED_LOADER` with exit 0.

## Verification commands

The final candidate and installed-loader replays ran from detached worktree
`/tmp/issue500-v34-candidate` at exact candidate commit
`12907cf5028054d33f19430263d65b06c2741613`. The installed loader identity was
`5882770ec9236db7734e1cfb578ac41d84de822956fd8f78da3f36508aa44316`. The
external replay locator is local and private; its bytes are hash-bound in the
replay manifest.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v34 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/replay-scripts/candidate-replay.py
```

Candidate mapping replay: exit 0; 500 decisions, 490 approved and 10
abstained.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v34 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/replay-scripts/candidate-historical.py
```

Candidate historical replay: exit 0; four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v34 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/build-candidate-resource.py
```

Resource builder: exit 0; candidate resource SHA-256 matches the installed
resource.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v34 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/replay-scripts/candidate-replay.py --official
```

Installed-loader mapping replay: exit 0; output bytes equal the candidate
mapping output.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v34 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/replay-scripts/candidate-historical.py --official
```

Installed-loader historical replay: exit 0; four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v34/tools/verify-v34.py
```

V34 verifier: exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

A later candidate replay from head `46fc017123feffaef931b452d47eab58b2546287`
was refused with exit 1 because its HEAD did not match the frozen V34 candidate
revision. That expected refusal is retained at
`attempts/post-candidate-head-replay-refusal.json`; it did not produce or
replace any V34 output.

The affected Service/API owner suite was also run from `fundamental-service/`:

```sh
uv run --frozen pytest tests/test_quarterly_mapping_operation.py tests/test_quarterly_current_debt_mapping.py tests/test_cvr_current_debt_mapping.py tests/test_current_debt_mapping.py tests/test_parser_actions.py tests/test_source_acquisition.py tests/test_retained_annual_mapping.py tests/test_api.py -q --tb=short
```

Result: exit 0, 318 passed, 2 skipped, and three existing Pydantic warnings in
parser-action tests. This qualification is not a successful formal CVR Service
mapping run. No current-image parser identity was proven against the retained
V37/V38 action artifacts; release, calculation, workspace waterfall, and
Decimal-oracle acceptance remain unrun.
