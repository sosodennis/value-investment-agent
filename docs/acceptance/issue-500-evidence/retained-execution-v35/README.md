# V35 retained annual mapping qualification

V35 replays the retained annual mapping and publication set after narrowing
`MappingInputReader` back to the common `get`/`read` contract. It preserves V34
and adds no new filing, mapping, release, publication, or valuation authority.

## Frozen identities and result

- Candidate owner-fix commit: `46fc017123feffaef931b452d47eab58b2546287`.
- Predecessor: `issue500-original31b-execution-v34`, resource SHA-256
  `c2635d6c839d5649cc212b161b0a369b4a0a034664b6fd5f9c036e18f9cc36b4`.
- Executing closure: 78 files, digest
  `950eb1902ed5b45eb7f25b06798273ca70265b4fd76319a8b93c28eff94b762e`.
- V35 resource SHA-256
  `b79febf796b03090200f8215317be5713d614607be8d3c304f82840bcd6fcb1a`.
- Candidate and installed loader each replayed 500 decisions: 490 approved,
  10 abstained. Mapping output SHA-256 is
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Installed historical replay returned `PASS` for four publications and 20
  classifications. `verify-v35.py` returned
  `PASS_CANDIDATE_AND_INSTALLED_LOADER` with exit 0.

## Verification commands

Commands ran from the quarterly operation worktree root. The replay locator is
private and local; its contents are hash-bound by the replay manifest.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v35 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/replay-scripts/candidate-replay.py
```

Candidate mapping replay: exit 0; 500 decisions, 490 approved and 10
abstained.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v35 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/replay-scripts/candidate-historical.py
```

Candidate historical replay: exit 0; four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v35 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/build-candidate-resource.py
```

Resource builder: exit 0; candidate and installed resource SHA-256 values
match.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v35 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/replay-scripts/candidate-replay.py --official
```

Installed-loader mapping replay: exit 0; output bytes equal the candidate
mapping output.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src ISSUE500_QUALIFICATION_ROOT=$PWD/docs/acceptance/issue-500-evidence/retained-execution-v35 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/replay-scripts/candidate-historical.py --official
```

Installed historical replay: exit 0; four publications and 20
classifications.

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/retained-execution-v35/tools/verify-v35.py
```

V35 verifier: exit 0, `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The closure-qualified owner suite is run separately after installing V35.
Neither V34 nor V35 proves a valuation-positive result. Current parser-image
identity against the retained V37/V38 Q2/Q3 parser artifacts, trusted release,
calculation, workspace waterfall, and real-artifact Decimal oracle remain
unproved or unrun.

## Owner checks and preserved failure

After V34, the shared `MappingInputReader` protocol briefly required
`read_content`, which broke readers used by parser and annual mapping owners.
Mypy exposed five protocol incompatibilities; the V34 loader also refused its
changed execution closure. V35 removes that non-common requirement, keeps the
quarterly owner’s content-store read optional, and records its exact 78-file
closure. The failure was not fixed by weakening the retained loader.

From `fundamental-service/`, the final affected Service/API owner suite passed
with exit 0: 318 passed, 2 skipped, and three existing Pydantic warnings in
parser-action tests.

```sh
uv run --frozen pytest tests/test_quarterly_mapping_operation.py tests/test_quarterly_current_debt_mapping.py tests/test_cvr_current_debt_mapping.py tests/test_current_debt_mapping.py tests/test_parser_actions.py tests/test_source_acquisition.py tests/test_retained_annual_mapping.py tests/test_api.py -q --tb=short
```

The changed production modules passed focused mypy with exit 0:

```sh
uvx --offline --from mypy==1.19.0 mypy --ignore-missing-imports src/fundamental_service/quarterly_mapping.py src/fundamental_service/mapping_input_storage.py src/fundamental_service/retained_annual_mapping.py
```

Ruff check, format check, architecture guard, contract generation, and
`git diff --check` each returned exit 0. No release, calculation, workspace, or
Decimal-oracle run occurred.
