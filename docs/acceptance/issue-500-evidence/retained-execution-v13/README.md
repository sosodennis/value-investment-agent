# Retained replay v12

V12 preserves canonical v11 and qualifies the exact 72-file annual execution closure used by the accession-bound SEC legacy-document path. It adds only `sec_source.py`, `snapshots.py`, and `sec_legacy_document.py` to the retained source map. The changed predecessor files are `contracts.py`, `equity_coverage.py`, and `source_acquisition.py`. V12 authorizes no new filing, publication, mapping approval, or valuation release.

Candidate source revision: `17b711fa9d0b408e957b22c27b359f617480a6e3`. Base: `origin/main` `31ea98590c0b4675e60f1499bc30a51491ec2ebd`. The closure digest is `50205ba398ff36e42f9bde21f11f5173c68bb85ffe6c0ff4942bdcb555c0726f`. The predecessor resource SHA-256 is `7e537f1d4dca3a4a40b5513958e3ffff80a4f13cdc10c13a9b6ac884dade6706`. V12 resource SHA-256 is `cb8319b15931b90a5a681bbe40a259dc36670c95b146da54928aae4802dc95d9`.

The candidate and installed deployment loader each reproduced 500 annual mapping decisions with 490 approved and 10 abstained. Their mapping output SHA-256 is `61962fc248ecc61f9ee8f397c1c7559c552277ef851add61e8ce681e36c8c6b4`. Both historical replays reproduced four publications and twenty classifications with historical output SHA-256 `b31249a542dbdb7769f06653c57664346ae33900db7216dfaa253d140c511b74`. The installed loader ran from commit `3a569037b7a2aec5ea61d1df3e699ab11c0399b4`; its source SHA-256 is `523471082b2a828009446751dcc759bfa3843fd611d8fc6cbbc02587e78aaed8`.

The private replay input locator remains `/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json`, SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. It resolves the same retained #495/#621 inputs and 78 content objects as V11. Locator contents remain outside Git.

The candidate commands ran serially and exited `0`:

```sh
ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v13" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v13/tools/replay-scripts/candidate-replay.py

ISSUE500_QUALIFICATION_ROOT="$PWD/docs/acceptance/issue-500-evidence/retained-execution-v13" \
ISSUE500_REPLAY_INPUT_LOCATOR="/Users/denniswong/.codex/issue-evidence/500-qualified/research/replay-input-locator-v10.json" \
uv run --frozen --project fundamental-service python \
  docs/acceptance/issue-500-evidence/retained-execution-v13/tools/replay-scripts/candidate-historical.py
```

The installed-loader commands used the same environment and each added `--official`; both exited `0`. Logs and output hashes are listed in `replay-command-receipts.json`. `build-qualification.py` created the successor with status `PASS_CANDIDATE_500_AND_FOUR_AND_20_CLASSIFICATIONS`. The integrity manifest contains 82 files. The bundle verifier exited `0` and reported `PASS v12`, 500 decisions, four publications, twenty classifications, source status `blocked`, and `positive=false`.

The retained v11 market/source refusal remains unchanged and still grants no valuation authority. V12 only repairs the pinned execution closure. The separate MSFT Service preparation must still pass source and capital roles, market policy, release, calculation, workspace display, and the Decimal oracle before #500 can close.

## Preserved failed attempts

The initial V23 Service test failed closed against the stale v11 closure. Its raw output and exit code are preserved in [`v23-msft-legacy-locators/v11-closure-refusal`](../v23-msft-legacy-locators/v11-closure-refusal/).

During V12 qualification, the first historical candidate run found `STATEMENT_RESULT_DIGEST_MISMATCH` because the new empty locator tuple changed legacy serialization. The fix excludes the tuple only when empty; the passed candidate and installed historical replays then matched all retained outputs. The observation and disposition are preserved in [`candidate-historical-digest-refusal.json`](attempts/pre-freeze-refresh/candidate-historical-digest-refusal.json).

A first replay also reused the predecessor's candidate identity and correctly refused overwrite. The stale candidate closure then refused after its contract hash changed. A subsequent candidate attempt reproduced all 500 decisions but failed at the write-once witness. These distinct outcomes and their dispositions are retained under [`attempts/pre-freeze-refresh`](attempts/pre-freeze-refresh/).
