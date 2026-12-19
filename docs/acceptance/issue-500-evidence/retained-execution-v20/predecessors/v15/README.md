# Retained annual execution replay v15

V15 requalifies the unchanged annual mapping and publication execution closure after current source owners changed. It adds no filing or valuation authority. The qualified V14 resource is in the [archived V14 evidence](https://github.com/sosodennis/value-investment-agent/blob/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence/retained-execution-v14/README.md).

The candidate revision is `a7b8b5d597d1f6b08c1e0577f6385840db84c827`, based on `origin/main` `31ea98590c0b4675e60f1499bc30a51491ec2ebd`. The V14 predecessor resource SHA-256 is `3f20e4bce811a988147701ca15999e5bc6624ca017f2845572f24a334cedad13`. V15 closure digest is `6c6f971e7dfbfa13452d4a0abae19151a2596474b53ec48ff093c2d5c6620163` over 73 Service modules; only `original_preparation.py`, `sec_source.py` and `source_acquisition.py` changed from V14. The exact file map, prior hashes and current hashes are in the [archived V15 file map](https://github.com/sosodennis/value-investment-agent/blob/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence/retained-execution-v15/changed-executing-sources.json) and [archived V15 source closure](https://github.com/sosodennis/value-investment-agent/blob/1b350f0ca2e7966660857e94ae226d5357571bc4/docs/acceptance/issue-500-evidence/retained-execution-v15/executing-sources-frozen.json).

Candidate and installed-loader replays each reproduced all 500 saved annual mapping decisions, 490 approved and 10 abstained. Both also reproduced four historical statement publications and twenty issuer classifications. Candidate and installed mapping outputs are identical (SHA-256 `61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`); candidate historical output matches the predecessor baseline (SHA-256 `b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`), and the installed-loader output adds the expected deployment-loader identity. The candidate resource is `retained-annual-mapping-31b-execution-500-v15.json`, SHA-256 `fb4a0c0279542e076badba7e6931ad7fbcddb76f176e421f0f027211102be46e`.

Commands were run serially from the repository root; all four exited `0`:

```sh
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v18" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v18/tools/replay-scripts/candidate-replay.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v18" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v18/tools/replay-scripts/candidate-historical.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v18" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v18/tools/replay-scripts/candidate-replay.py --official

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v18" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v18/tools/replay-scripts/candidate-historical.py --official
```

`build-candidate-resource.py`, `build-qualification.py`, `build-integrity-manifest.py` and `verify-qualification-bundle.py` also exited `0`. The verifier reports 107 integrity-bound files, 500 decisions, 4 publications, 20 classifications, and retained source status `blocked`, `positive=false`. The prior V12 CVR source refusal and V13 interim run are retained without being upgraded to positive valuation evidence.

V15 replay qualification does not replace the separate formal MSFT Service preparation. That request still must pass the source plan, SEC original and award-role coverage, market policy, trusted release and calculation before a real workspace artifact and independent Decimal oracle can count toward #500.


The v15 deployment qualification is bound to the current source closure and remains fail-closed on any source, predecessor, identity, or digest drift; it does not broaden admission or valuation authority.
