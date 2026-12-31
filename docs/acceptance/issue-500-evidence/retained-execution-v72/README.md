# V72 retained annual execution qualification

V72 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
quarterly capital accounting contract move. The quarterly accounting
contract owns the current-debt decision, its evidence package, and the
shared decision union. The mapping and fact-set modules reference the same
classes. Mapping still calls the builder, and the architecture contract
forbids the reverse import.

The [machine receipt](verification-summary.json) pins candidate commit
`ae1cc3bf22ef56e5509983862f8b59d6147ed47c` and installed-loader commit
`fe03a39e5150dd29a5cce8fb571199da90eed6e1`. The closure adds
`quarterly_accounting_contracts.py` and updates `quarterly_mapping.py` and
`quarterly_capital_fact_set.py`. The source count increases from 89 to 90.
The resource SHA-256 is
`ffd0484e6f4d48c85c7041f5080cdd8eeb83a348559700f1de570aa8177e3fd5`.
The executing-source closure digest is
`c1b64bbe2ef1eec18898696702d37b067b0f75b1e5287acadeed0d276b7b4eb3`.

Candidate and installed-loader replays reproduce all 500 V71 decisions,
including 490 approved and 10 abstained, plus four publications and 20
issuer classifications. The mapping output from both replays has SHA-256
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
Each historical output matches the corresponding V71 output.

## Replay

Run from the repository root at the indicated Git commit. Set
`SERVICE_PYTHON` to the absolute path of a Fundamental Service Python
environment. Export `ISSUE500_REPLAY_INPUT_LOCATOR` for the authorized
local inputs with SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.
At the candidate commit, copy the packet to a fresh working directory and
set `ISSUE500_QUALIFICATION_ROOT` to its absolute path.

```sh
export PYTHONPATH=fundamental-service/src
tools_path="$ISSUE500_QUALIFICATION_ROOT/tools"
"$SERVICE_PYTHON" -B "$tools_path/freeze-v72.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

All four commands exited 0. To run the installed checks, use the installed
commit and the same working packet. Keep `PYTHONPATH` and the two exported
paths set.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v72.py"
```

All four commands exited 0. The preflight checked 90 source hashes. The
verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER` and checked the
candidate commit's loader bytes against the candidate identity. The
summary SHA-256 is
`1fcd848a07345383ff6d5f79bccc2c7d5d30820032f8dc916c683b0a3e31370f`.

## Public prepare and import controls

The Service test runs `POST /v1/data/quarterly-capital-fact-sets` through
`SecAcquisitionUseCase`, the retained decision reader, and the builder.
The test supplies a parser package fixture at the package-read boundary.
It verifies a USD 633,933 cash fact, result readback, and refusal when the
decision revision differs. HTTP returns its existing redacted
`500/internal_failure`. The owner reports
`QUARTERLY_MAPPING_DECISION_IDENTITY_MISMATCH`.

A separate local probe used the saved CVR Q3 filing, parser report, and
decisions from accession `0000019871-26-000025`. The probe injected the saved
build identity at `ParserBuildChecks` and exercised the normal package
verification, mapping decision reads, fact-set builder, and store. It
reproduced 12 facts, eight decisions, and 71 evidence references, plus
the same revision-mismatch refusal. The result matched the retained
`quarterly-capital-fact-set-v1:5e0e224f2bb90514224a75142512a0e67f6cde7001328fab3f77cbaffdac5e98`.
The full canonical OpenAPI SHA-256 on the baseline and candidate is
`7567f54a266c367816539d11487814b7ddb292519deff998bd6b0426c0183f4a`.

The architecture guard reported four strongly connected components with
cycles, 36 participating modules, and 102 cyclic edges. The baseline at `26b0f0524cea564619a3fc4d8a34cadb89a079f2`
had five such components, 38 participating modules, and 104 cyclic edges.
The first test for shared class and union identity exited 1 before the
new contract existed. After the move, the quarterly mapping tests passed.
An installed-loader preflight with V71 still selected exited 1 because
the two changed source hashes no longer matched. V72 adds the new owner
to the executing-source tamper controls.
