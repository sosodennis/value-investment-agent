# Independent implementation review for #500

## Reviewed revision and scope

- Reviewed commit: `6b3905c5b097fed72b9c2cbbe303fb0c7b6bf47a`
- Comparison base: `50d98a1b4c09328fed6e28bfef063c81956651d2`
- Worktree: `/Users/denniswong/.codex/worktrees/issue-500-qualified-bridge/value-investment-agent`
- Review mode: independent read-only implementation and boundary review. No repository, GitHub, or Compose changes were made.
- Scope: installed ModelSpec and automatic profile binding; public provisional calculation readiness; private runner scenario caller; and affected retained annual execution closure.

## Verdict

The reviewed implementation boundaries pass. The public calculation route requires an exact Service preparation with provisional readiness before allowing history-limited provisional arithmetic. Runner-owned Monte Carlo has one production caller, `SourcePreparationRunner`, and that path re-prepares and verifies the exact input and bridge binding. Model eligibility maps only the exact automatic role profile for the same model to the installed ModelSpec profile; unknown profiles remain unsupported.

The commit changes `preparation_runner.py`, which belongs to the pinned retained annual execution closure. The checked `issue662-original31b-execution-v1` qualification does not include the new bytes. The official retained annual policy loader directly refuses on that mismatch. This review therefore does not approve final delivery or merge until the owning retained execution qualification is updated and its required mapping and publication replays pass.

No source-complete issuer/model positive was reviewed or established here. This review does not satisfy #500 product-positive acceptance.

## Direct code observations

`prepare_automatic_valuation` sets `ValuationContext.coverage_profile` from the model's exact `valuation_requirements_profile`. `prepare_valuation` loads the matching installed `ModelSpec` from the policy registry. `assess_prepared_valuation` changes the profile only when the request equals that exact automatic role profile for the same model. It then recomputes the input digest, rebinds the capital bridge, and recomputes the preparation digest before evaluating eligibility. Unknown profiles reach `evaluate_eligibility` unchanged and retain `UNSUPPORTED_PROFILE` and refused calculation readiness.

The public `/v1/valuation/calculate` route calls `FundamentalApplication.calculate_valuation`, which reaches `_calculate_valuation` without `allow_service_owned_scenario`. For provisional, nonconditional inputs, the Service repeats preparation for the exact snapshot, release, model, and policy. It requires `_is_exact_service_preparation` and `_is_exact_provisional_preparation`. The exact-preparation predicate checks provisional quality, no missing preparation evidence, complete required and supporting bridge roles, matching input/bridge digest, and the bridge evidence reference in the input trace. The provisional predicate additionally requires the model's bound provisional readiness and only the declared history limitation allowlist.

`_calculate_prepared_scenario` is private and has one production call site, `SourcePreparationRunner`. It accepts only a prepared input. Monte Carlo controls take the runner-only flag into `_calculate_valuation`; the normal path still reproduces automatic preparation and checks the exact input and complete bridge binding. Repository search found no route or other production caller that sets this flag. Public callers cannot authorize this path through Monte Carlo provenance alone.

Released conditional compositions and authenticated retained revisions remain a distinct exact-recomposition path for the existing #361 what-if flow. The source and scenario stay provisional; the bridge remains refused when capital hypotheses or awards are unresolved. The workspace regression asserts that the refused/unsupported case is partial, labels conditional capital limits, and withholds equity, diluted shares, per-share value, and quantiles. This path is not evidence of #500 positive valuation eligibility.

## Retained execution closure finding

`fundamental-service/src/fundamental_service/preparation_runner.py` is listed in `fundamental-service/src/fundamental_service/resources/retained-annual-mapping-31b-execution-662.json`, qualification `issue662-original31b-execution-v1`.

Direct SHA-256 comparison at the reviewed worktree produced:

| Source | Qualified SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `preparation_runner.py` | `1d4d11da95b01e177b669d3d90168e5095849c93f76be6e6e571c2a3623f90a3` | `0728934c4cf64ffcf1ddaa14a6c7b8174459ca2113531f612f495c5a6b2ece66` |

Calling `retained_annual_mapping_policy()` against the installed qualification raised `DataReleaseError` with code `RETAINED_ANNUAL_MAPPING_POLICY_UNAVAILABLE`. This is an expected owner refusal after a closure change. I did not alter the qualification resource or attempt a mapping or publication replay. Root must update the qualification through its owner and run the required replay before merge.

## Commands and observed exit codes

Commands ran from the issue worktree unless noted.

| Command | Exit | Observed result |
| --- | ---: | --- |
| `git rev-parse HEAD` | 0 | `6b3905c5b097fed72b9c2cbbe303fb0c7b6bf47a` |
| `git diff --check 50d98a1b..6b3905c5` | 0 | No whitespace errors |
| `rg -n "_calculate_prepared_scenario\\(|def calculate_valuation|async def calculate_valuation" fundamental-service/src/fundamental_service` | 0 | Private scenario method has one production caller, `preparation_runner.py`; public API calls `calculate_valuation` |
| Retained qualification command below | 1 | Exact resource comparison found one mismatch: `preparation_runner.py`; official loader returned `RETAINED_ANNUAL_MAPPING_POLICY_UNAVAILABLE` |
| `uv run --frozen --extra dev --project fundamental-service pytest -q fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_conditional_capital_composer.py fundamental-service/tests/test_conditional_revision.py fundamental-service/tests/test_preparation_runner.py` | 0 | 159 passed, 5 skipped |
| `npm exec -- vitest run src/features/workspace/outputs/fundamental-analysis/fundamental-analysis-output.test.tsx` from `frontend/` | 0 | 23 passed |
| `uvx --from ruff==0.14.10 ruff format --check fundamental-service/src/fundamental_service/application/service.py fundamental-service/src/fundamental_service/preparation_runner.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_conditional_capital_composer.py fundamental-service/tests/test_conditional_revision.py` | 0 | Seven files already formatted |
| `uvx --from ruff==0.14.10 ruff check fundamental-service/src/fundamental_service/application/service.py fundamental-service/src/fundamental_service/preparation_runner.py fundamental-service/src/fundamental_service/valuation_preparation.py fundamental-service/tests/test_equity_bridge.py fundamental-service/tests/test_provisional_preparation_gate.py fundamental-service/tests/test_conditional_capital_composer.py fundamental-service/tests/test_conditional_revision.py` | 0 | All checks passed |
| `uv run --frozen --project fundamental-service --with mypy==1.19.1 mypy --follow-imports=skip --ignore-missing-imports --no-incremental fundamental-service/src/fundamental_service/application/service.py fundamental-service/src/fundamental_service/preparation_runner.py fundamental-service/src/fundamental_service/valuation_preparation.py` | 0 | No issues in 3 source files |
| `python3 scripts/architecture_guard.py` | 0 | No boundary violations |
| `git status --short --branch` | 0 | Reviewed branch was one commit ahead of origin; an unrelated untracked `docs/acceptance/issue-500-bwen-candidate-freeze.json` was present and left untouched |

The retained qualification mismatch remains an open delivery gate even though the focused behavior, lint, type, architecture, and UI checks pass.

### Exact retained qualification command

```sh
PYTHONPATH=finance-agent-core:fundamental-service/tests uv run --frozen --project fundamental-service python - <<'PY'
from hashlib import sha256
from pathlib import Path
import json
from fundamental_service.data_releases import DataReleaseError
from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy
root=Path('fundamental-service/src/fundamental_service')
qualification=json.loads((root/'resources/retained-annual-mapping-31b-execution-662.json').read_text())
mismatches=[{'path':name,'expected':digest,'actual':sha256((root/name).read_bytes()).hexdigest()} for name,digest in qualification['executing_sources'].items() if sha256((root/name).read_bytes()).hexdigest()!=digest]
print(json.dumps({'qualification_id':qualification['qualification_id'],'mismatches':mismatches},indent=2))
try:
    retained_annual_mapping_policy()
except DataReleaseError as error:
    print(json.dumps({'code':error.code,'message':str(error)}))
    raise
PY
```

Exit code: `1`. The command printed the exact `preparation_runner.py` expected and actual hashes above, then surfaced the owner refusal.
