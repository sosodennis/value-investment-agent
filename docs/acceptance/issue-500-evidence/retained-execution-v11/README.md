# Retained replay v11

This successor requalifies the v10 installed retained-mapping execution closure after changes to `original_preparation.py`, `source_acquisition.py`, and `source_plan_contracts.py`. It preserves v10 and all earlier resources. Candidate and installed-loader runs must reproduce the same 500 mapping decisions, four saved statement publications, and 20 issuer classifications. It grants no new filing, publication, or valuation authority.

The source freeze is candidate commit `9a7e6b681d0a772a4911bd141921a96c92c0ec8d`, based on `origin/main` `31ea98590c0b4675e60f1499bc30a51491ec2ebd`. Its 69-file closure digest is `5518bf165c47991343844e3a621013f2c0435de2d855b86317bc21433accb5c8`. The changed files and hashes are in `changed-executing-sources.json`; all predecessor hashes are preserved in the v10 resource.

The replay input locator remains outside Git at `/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json`, SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. It binds the unchanged v10 copies of the retained #495/#621 input identities and the separately retained 78 content objects. It contains local paths and is not committed.

Candidate and installed-loader checks used the same four commands, each exit `0`:

```sh
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v11" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/replay-scripts/candidate-replay.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v11" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/replay-scripts/candidate-historical.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v11" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/replay-scripts/candidate-replay.py --official

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v11" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/replay-scripts/candidate-historical.py --official
```

The candidate and installed loader outputs match: 500 approved/abstained mapping outcomes are byte-identical (490 approved, 10 abstained), and the historical replay reproduces 4 saved publications and 20 issuer classifications. Candidate mapping SHA-256 is `61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`; historical output SHA-256 is `b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`. The official loader ran at `d9dbdcb39f183ff0387c67b0e55b62450e1d981e`; the v10 retained CVR source probe is bound to its own preserved v10 code identity at `0c39b64fb0964ee1075a3aa8b15ce1d96b828813`.

The successor builder, integrity manifest, and bundle verifier completed successfully:

```sh
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/build-qualification.py
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/build-integrity-manifest.py
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v11" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v11/tools/verify-qualification-bundle.py
```

The bundle reports `PASS v11 manifest=73 files mapping=500 approved=490 abstain=10 publications=4 classifications=20`, source cutoff `2026-12-16T13:02:47Z`, and `positive=false`. Its inherited V10 market/source refusal is retained with its original cutoff and runtime identity. V11 itself does not qualify a new filing, issue release authority, or satisfy #500 product acceptance.

The first setup replay failed before evaluating any mapping because the copied v10 root contained its old top-level `code-identity.json`; `write_once` correctly refused to replace it. The exit-1 log and command are in `failed-attempts/`. The original file is preserved under `predecessors/v10/`; a fresh v11 identity was then generated in the required location and all four replays passed.
