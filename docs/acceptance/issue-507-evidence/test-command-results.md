# Issue #507 test and validation results

Implementation source commit: `9afebe924c6b4abbfd1580067869d84aca525261`. Evidence metadata commit: `2ba7be2f86c3d022b73a094f901ba77c4449407c`. Runtime-identity hardening commit: `078bf22caaa004c5d1dac5e1fea3347ae602425b`. The source and test files are unchanged from the implementation commit; the later commits add and harden evidence receipts.

## Final full service suite

Command:

```sh
env FUNDAMENTAL_TEST_DATABASE_URL=postgresql://fundamental:fundamental@127.0.0.1:15591/langgraph \
  uv run --python 3.12 --project fundamental-service --extra dev \
  pytest fundamental-service/tests -q
```

Exit code 0. Result: 7,247 passed, 876 skipped, 0 failed, 0 errors, 6 warnings, in 2,161.29 seconds. Runtime: Python 3.12.12, pytest 9.2.0, Pydantic 2.14.2, Arelle 2.47.4. PostgreSQL ran in Compose project `value-investment-agent-denniswong-507-tests`, container `96a10b45c903d5a6be5c7c122ff5417591f41d57374842d2d24a54dd428e1bff`, image `postgres:16-alpine` with ID `sha256:c54a696c68013b2f8f42f479e00a2b6ad24c5ef10ee31cdfb8972cec3dad7eb7`, host port 15591. The database identity probe returned role `fundamental` and `track_commit_timestamp=on`.

An earlier run with database role `postgres` completed with 7,229 passed, 876 skipped, and 18 failures in fiscal registry and source producer tests. Those test orders require role `fundamental`. The failed run remains recorded and is not combined with focused reruns. A second run stopped at about 25% after source changes and has no result. The complete run above used unchanged implementation and test files.

## Focused, lint, type, and architecture checks

| Check | Result |
| --- | --- |
| Issue #507 evidence, staging-package, and architecture tests | 30 passed, exit 0 |
| Full Fundamental Service Ruff 0.14.10 | All checks passed, exit 0 |
| Ruff format on 8 issue #507 files | All formatted, exit 0 |
| Mypy 1.19.1 on 7 issue #507 scripts | No issues found, exit 0 |
| Python compileall on issue #507 scripts and test | Exit 0 |
| Architecture guard | No boundary violations, exit 0 |
| Engineering runbook references | 98 checked, 0 errors, exit 0 |
| `git diff --check origin/main` | Exit 0 |

## Retained parser evidence

Parser command: see `parser-command.stdout.json`. It used source revision `078bf22caaa004c5d1dac5e1fea3347ae602425b`, image `sha256:c4acfec35c905d43ceba333beb3a1dc07c1e4cd6b206a3726d4aa3ff87b31c8a`, Docker network `none`, and cache `ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`. Exit code 0. It read 1,420 FY2023 standard QName/context occurrences; 1,338 values matched and 82 markup/textBlock values are explicitly unsupported. The Part III amendment read all 37 standard occurrences and preserved `amendment_scope=unknown`.

Result file `results.json.xz` SHA-256: `43664abd4772b65fabaf49d225495f39bd445f94843a5067ab6f0228e575348d`. Parser and replay receipts carry this same hash. The self-test records the same input hash and confirms that result bytes were unchanged.

## Replay and qualification

Retained replay exited 0 with 0 parser calls, 0 network calls, and 0 evidence rewrites. It preserved source and cache bytes. Mutation checks reject altered amendment metadata, out-of-cohort and duplicate cases, inconsistent refusal records, outside-bundle inventory paths, internal and root symlinks, and tampered runtime image/network/version/source/profile/Compose/port/resource-limit declarations.

A disposable replay with parent accession `0001628280-25-003063` appended to the result failed with the canonical cohort error, exit 0 from the mutation probe. The exact command and output are in `excluded-parent-replay-command.json`.

The existing #632 qualification resource and all 66 source hashes still match. This evidence change does not alter the qualified execution closure. The typed-dimension defect remains tracked in blocker #662 and keeps FY2023 coverage partial.

## Delivery state

PR #663 remains draft. The earlier remote head `ed11ec081cb9cd3e9f1a58fd98ad10067e919379` passed every applicable check, including `fundamental-service-contract-gate` in run `48998616233`; the corrected staging commit requires a new CI run. The independent follow-up review passed. #507 and blocker #662 remain open. No merge, accounting qualification, calculation, or publication is claimed.
