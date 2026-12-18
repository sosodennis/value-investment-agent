# Retained annual execution replay v14

V14 requalifies the unchanged annual mapping and publication execution closure after the SEC source owner added accession HTML index capture and sequence/type/description checks. It adds no filing or valuation authority. The V13 interim candidate/installed-loader outputs and exact resource remain under [`predecessors/v13`](predecessors/v13/README.md); V14 supersedes that attempt because its source closure did not include the accession HTML owner.

The candidate revision is `d49ef0b8870c23c7a0cba61db97556cdef85136b`, based on `origin/main` `31ea98590c0b4675e60f1499bc30a51491ec2ebd`. The V13 predecessor resource SHA-256 is `58ba1409e68e0e5ebb36c5b79c21c887c0ec2efd7dfbbed5532effe78bcc3207`. V14 closure digest is `b5a4a3d1865966d6694f013dc4ea070ac2b9d8f91fb6ad82d60935fd44a68501` over 73 Service modules; only `sec_legacy_document.py`, `sec_source.py` and `source_acquisition.py` changed from V13. The exact file map, prior hashes and current hashes are in [`changed-executing-sources.json`](changed-executing-sources.json) and [`executing-sources-frozen.json`](executing-sources-frozen.json).

Candidate and installed-loader replays each reproduced all 500 saved annual mapping decisions, 490 approved and 10 abstained. Both also reproduced four historical statement publications and twenty issuer classifications. Candidate and installed mapping outputs are identical (SHA-256 `61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`); candidate historical output matches the predecessor baseline (SHA-256 `b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`), and the installed-loader output adds the expected deployment-loader identity. The candidate resource is `retained-annual-mapping-31b-execution-500-v14.json`, SHA-256 `3f20e4bce811a988147701ca15999e5bc6624ca017f2845572f24a334cedad13`.

Commands were run serially from the repository root; all four exited `0`:

```sh
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v14" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v14/tools/replay-scripts/candidate-replay.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v14" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v14/tools/replay-scripts/candidate-historical.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v14" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v14/tools/replay-scripts/candidate-replay.py --official

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v14" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v14/tools/replay-scripts/candidate-historical.py --official
```

`build-candidate-resource.py`, `build-qualification.py`, `build-integrity-manifest.py` and `verify-qualification-bundle.py` also exited `0`. The verifier reports 106 integrity-bound files, 500 decisions, 4 publications, 20 classifications, and retained source status `blocked`, `positive=false`. The prior V12 CVR source refusal and V13 interim run are retained without being upgraded to positive valuation evidence.

This replay qualification does not replace the separate formal MSFT Service preparation. That request still must pass the source plan, SEC original and award-role coverage, market policy, trusted release and calculation before a real workspace artifact and independent Decimal oracle can count toward #500.
