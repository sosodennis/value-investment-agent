# V70 retained annual execution qualification

V70 qualifies the empty-award review command migration in
[#696](https://github.com/sosodennis/value-investment-agent/issues/696).
The operator entrypoint remains `python -m fundamental_service.equity_coverage`.
The entrypoint dispatches to `empty_award_coverage_runner.py` only during module
execution. The runner owns argument parsing, the app lifespan, and artifact
publication. The accounting module owns signing and source verification.

V70 changes only `equity_coverage.py` within the 87-source closure. The CLI
runner is outside that closure. The [machine receipt](verification-summary.json)
binds candidate commit `b61e485e28d814542e486d99798ca3e14efe62bf` and
installed-loader commit `a267c7d9b103f2b58fca219bbea148c44445e165` to the
V69 predecessor. The V70 resource SHA-256 is
`f299d129c7d7c9abfc972079d63e5c43045f6310f1aac56f737976c9959f4073`.
The closure digest is
`d18bb343cddbae035a7a82b2bbb95b450dbf2d89dcaddc258570fce2b31d5322`.

Candidate and installed replay both reproduced the V69 decision digest
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`
for all 500 decisions (490 approved, 10 abstained). Both historical runs
reproduced the V69 outputs for their respective modes, with four saved
publications and 20 classifications. V70 qualifies retained execution.

## Replay

Run from the repository root. Set `SERVICE_PYTHON` to the absolute path to a
Fundamental Service Python environment. Set `ISSUE500_REPLAY_INPUT_LOCATOR`
to the retained input locator. Its SHA-256 is
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.

Run candidate replay against the candidate commit using a fresh V70 working
bundle containing the pinned tools, inputs and predecessor copies.

```sh
export PYTHONPATH=fundamental-service/src
export ISSUE500_QUALIFICATION_ROOT="${V70_WORKING_BUNDLE:?set the absolute V70 working directory}"
export ISSUE500_REPLAY_INPUT_LOCATOR
tools_path="$ISSUE500_QUALIFICATION_ROOT/tools"
"$SERVICE_PYTHON" -B "$tools_path/freeze-v70.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

All four commands exited 0. In a detached checkout of the installation commit,
point `ISSUE500_QUALIFICATION_ROOT` to its V70 directory and reset `tools_path`.
Run the loader preflight, then replay both modes through the installed loader.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v70.py"
```

All four commands exited 0. The verifier returned
`PASS_CANDIDATE_AND_INSTALLED_LOADER`. The V69 preflight before installation
exited 1 because the changed accounting module failed its executing-source
hash check. The first V70 installation preflight also exited 1 because its
qualification ID was missing from the loader's literal allowlist. The
installation commit adds the exact V70 ID.

## Architecture and operator contract

Run `python3 fundamental-service/scripts/architecture_guard.py` at the baseline
and at the candidate. Both exited 0. The repository moved from 297 modules
and 2,199 static edges to 298 and 2,204. The cycle count fell from seven
components with 60 modules and 146 edges to six with 40 modules and 106
edges. The exact `equity_coverage → app` import is absent. The guard's
`--self-test` exited 0. Restoring `from .app import app` in a temporary copy
and passing that copy to `--root` exited 1 with the forbidden edge.

The existing module command returned the same argument help. The focused
suite exercised canonical signed-review readback, dependency hashes,
lifespan, bad revision, invalid input and untrusted reviewer exits. It also
covered approved, unsupported and contradictory source-coverage controls.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core "$SERVICE_PYTHON" -B -m pytest -p no:cacheprovider -q fundamental-service/tests/{test_empty_award_coverage,test_automatic_award_coverage,test_issuer_share_claims_coverage,test_equity_award_evidence,test_equity_bridge,test_valuation_preparation,test_provisional_preparation_gate,test_retained_annual_mapping,test_empty_award_inventory}.py
```

The run exited 0 with 315 passed in 17.01 seconds. Its CLI success case uses a
synthetic signed-review fixture and a test app lifespan with the real
artifact store and accounting owner.
