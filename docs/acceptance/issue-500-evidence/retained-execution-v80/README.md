# V80 retained annual execution qualification

V80 records the remaining internal owner-import cutover. All current Service,
test, and command callers use the defining owner for these contracts and
helpers. V79 remains immutable. Its 92-source execution closure changed at
eight source paths in V80. The closure digest is
`adb182069fa87c1e896ec17ab6bf19533270397bac1bb760b31d25af1d0cb35c` and the
installed resource SHA-256 is
`7ab1e4c3a2fc58dffb54b95a8a1bb29d19c26196397952a899a99b65810c665f`.

## Replay result

Candidate and installed-loader replay returned the same 500 decisions, with
490 approved and 10 abstained. The mapping output SHA-256 is
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
Historical replay returned four publications and 20 classifications. The
candidate historical output SHA-256 is
`6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`; the
installed output SHA-256 is
`bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The
outputs differ only in their retained-reprojection label. The verifier
returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The source cutover moves internal callers in the application, accounting,
release, metadata and evidence paths to each symbol's defining owner. The
architecture guard rejects imports through retired module paths and checks
that those old attributes are absent at runtime.

Candidate revision is `e7612231ad24b1e1087f2e8d25db76ade5576e61`.
Installation revision is `61867c8b01dcd9b6f60a3c85dc018bd8525542f2`. The
private replay locator SHA-256 is
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.

## Candidate commands

Run these commands from
`/private/tmp/issue696-v80-candidate` with the authorized replay locator.
Each command exited `0`.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/freeze-v80.py
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/replay-scripts/candidate-replay.py
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/replay-scripts/candidate-historical.py
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/build-candidate-resource.py
```

## Installed-loader commands

Run these commands from
`/Users/denniswong/.codex/worktrees/issue696-symbol-clean-cutover` at
installation revision `61867c8b01dcd9b6f60a3c85dc018bd8525542f2`. Each command
exited `0`.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core uv run --project fundamental-service --python 3.12.12 --locked python -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/replay-scripts/candidate-replay.py --official
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/replay-scripts/candidate-historical.py --official
PYTHONPATH=fundamental-service/src:finance-agent-core ISSUE500_QUALIFICATION_ROOT=docs/acceptance/issue-500-evidence/retained-execution-v80 ISSUE500_REPLAY_INPUT_LOCATOR=/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json uv run --project fundamental-service --python 3.12.12 --locked python -B docs/acceptance/issue-500-evidence/retained-execution-v80/tools/verify-v80.py
```

The loader printed `92`. `verification-summary.json` records both code
identities, the predecessor V79 resource, output hashes, and the exact
candidate and installation revisions.

## Focused owner checks

From the repository root, the retained-loader tests exited `0` with 101
passed. The public Service API suite exited `0` with 59 passed. Architecture
guard and publication-owner tests exited `0` with 152 passed.

```sh
fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_retained_annual_mapping.py fundamental-service/tests/test_retained_annual_transfer.py
fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_api.py
fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_architecture_guard.py fundamental-service/tests/test_publication_codec_owner.py
```

Four controls passed for supported V80 bytes and stale V77, V78, and V79
identities. The canonical OpenAPI output remains 47 paths with SHA-256
`7567f54a266c367816539d11487814b7ddb292519deff998bd6b0426c0183f4a`. Both
affected CLI help outputs match the V78 baseline byte-for-byte.

Historical probes that still use former module paths remain byte-preserved
with their source identities. V45 is bound to
`1bfe986b3c4b48c83a3eac128702d9ff00836481`, V47 to
`bb341a367673fb4053bc68ea59a27bde468e622e`, and V48 to
`66ba0a633dc1bfed4dc510aca5ca3523db56a188`. The V18 parser diagnostic is bound
to its recorded container image and runner SHA. These historical tools do not
provide imports through current Service modules.

The separate Q3 V49 fact-set README records a prior saved pass whose exact
source replay currently fails on a preferred decision missing its required
reason code. Its saved result is retained and is not counted as a successful
current replay.

V80 grants no new release, publication, calculation, valuation, or source
authority. Exact-head delivery checks are recorded on PR #772.
