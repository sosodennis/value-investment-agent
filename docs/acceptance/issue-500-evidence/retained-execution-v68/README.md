# V68 retained annual execution qualification

## Result

V68 is the direct successor to V67. Its 87-source execution closure changes
only `equity_coverage.py`, with closure digest
`2f145e681649fbd8fc1dd66200674781f2d74ba3b36a90807401854d1f958d7f`. Candidate
and installed-loader replay produced identical 500 mapping decisions, with 490
approved and 10 abstained. Historical replay reproduced four publications and
20 issuer classifications. The verifier returned
`PASS_CANDIDATE_AND_INSTALLED_LOADER`.

This qualifies retained annual mapping execution only. It does not admit a
real capital release, establish a positive valuation, or check a new #500
product acceptance item.

## Identities

- Candidate source commit `7840ea3d959637bb619dc18771d19f60c0eba295`
- Installed-loader commit `c32ea9ef0e69fa762bf96c6c527ee3ef1413c1d0`
- Direct predecessor `issue500-original31b-execution-v67`
- Predecessor resource SHA-256
  `34a632c43464b7fc2218718897c43da3548f4b29c61d3cb8fca890d554895422`
- V68 resource SHA-256
  `27a3f26c33e6c3902ebf9680d77785ff5fad528a2f84511666d8c5b0e8f3565c`
- Qualification input digest
  `d038ca7ecd09b028f0a7ad587fd083ecc87ed60d7364aeac36efd99468db2961`
- Qualification output digest
  `50df9d9d30a4bb514a9e4e990f929e59367aad79dc5543431341c3cd5e5a2876`
- Candidate/installed mapping output SHA-256
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`
- Candidate historical output SHA-256
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`
- Installed historical output SHA-256
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`
- Private replay locator SHA-256
  `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`

The machine-readable result is in
[`verification-summary.json`](verification-summary.json). Candidate and
installed code identities, replay outputs, inputs and source closure are
retained alongside it.

## Replay commands and results

Candidate replay used the PR worktree at candidate commit
`7840ea3d959637bb619dc18771d19f60c0eba295`, with the Fundamental Service
virtual environment from that worktree. The candidate freeze, mapping replay,
historical replay and resource build each exited 0. The mapping result was 500
exact decisions, 490 approved and 10 abstained. Historical replay produced
four publications and 20 classifications.

```sh
cd /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/freeze-v68.py
ISSUE500_QUALIFICATION_ROOT=/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/docs/acceptance/issue-500-evidence/retained-execution-v68 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/replay-scripts/candidate-replay.py
ISSUE500_QUALIFICATION_ROOT=/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/docs/acceptance/issue-500-evidence/retained-execution-v68 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/replay-scripts/candidate-historical.py
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/build-candidate-resource.py
```

The installed-loader replay used `/private/tmp/issue500-v68-installed`,
installed commit `c32ea9ef0e69fa762bf96c6c527ee3ef1413c1d0`, and the same retained
input locator. It returned the same 500 mapping decisions and status counts,
then four publications and 20 classifications. The exact-head verifier
returned `PASS_CANDIDATE_AND_INSTALLED_LOADER` with exit 0.

```sh
cd /private/tmp/issue500-v68-installed
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v68-installed/docs/acceptance/issue-500-evidence/retained-execution-v68 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/replay-scripts/candidate-replay.py --official
ISSUE500_QUALIFICATION_ROOT=/private/tmp/issue500-v68-installed/docs/acceptance/issue-500-evidence/retained-execution-v68 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/replay-scripts/candidate-historical.py --official
ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json PYTHONPATH=fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync/fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/retained-execution-v68/tools/verify-v68.py
```

The final verifier was also rerun from the PR worktree after the official
receipts were copied back. It exited 0 with the same
`PASS_CANDIDATE_AND_INSTALLED_LOADER` summary.

## Affected owner verification

The share-claims, bridge, award evidence, valuation preparation, provisional
preparation and retained annual mapping suites passed together after V68
loader integration. The exact command and result were

```sh
cd /Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync
PYTHONPATH=fundamental-service/src:finance-agent-core fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_issuer_share_claims_coverage.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_equity_award_evidence.py fundamental-service/tests/test_valuation_preparation.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_retained_annual_mapping.py
# exit 0, 236 passed in 8.92s
```

Ruff 0.14.10 check and format verification exited 0 for the four changed
Service source/test files. Mypy 1.19.1 exited 0 for
`equity_coverage.py` and `retained_annual_mapping.py`. `python3
scripts/architecture_guard.py` exited 0. The retained SCIA FY2025 source
verifier exited 0 and reports `equity_awards` as the first unproved product
role. These owner and source checks do not create a valuation result.

## Preserved attempts

- The first V68 freeze ran against a copied V67 root containing frozen V67
  root outputs. `freeze-v68.py` exited 1 rather than overwriting them. The
  V68 working bundle was rebuilt with V67 material only under
  `predecessors/v67`. The failure is recorded in
  [`attempts/pre-clean-freeze.txt`](attempts/pre-clean-freeze.txt).
- The first installed-loader attempt used the V67 loader and refused the V68
  resource with `RETAINED_ANNUAL_MAPPING_POLICY_UNAVAILABLE`. Adding the V68
  digest and successor-chain verification to the existing loader owner and
  installing the resource resolved the refusal. The original attempt is
  preserved under `attempts/pre-loader-install/`.
- The first verifier invocation omitted the retained replay locator. A second
  invocation used a venv path relative to the installed worktree and exited
  127. The successful invocation used the PR worktree venv by absolute path.
  These attempts are in
  [`attempts/pre-verifier-env.txt`](attempts/pre-verifier-env.txt).

V57, V63, V65, V66 and V67 bundles remain preserved and unmodified.
