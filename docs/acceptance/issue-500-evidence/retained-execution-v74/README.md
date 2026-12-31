# V74 retained annual execution qualification

V74 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
change to the mapping computation input type. Only `mapping_computation.py`
changes in the 91-source execution closure. The computation owns its input
protocol and the public mapping request keeps its existing fields.

The [machine receipt](verification-summary.json) binds candidate
`13b351f3848f0909156b43d87355bf9189919c5c` and installed loader
`d305d94c2e5776f63247779aa02b2e830cff10e8`. The resource SHA-256 is
`06c018739079d114a7fd882849b58c987d987502d92d3df52a4b4f115130cb02`.
The closure digest is `308b94a01269875014166153243be0b1d4830b74b6c460152fb8a354ac7714ca`.

The verifier reads the [V73 packet](../retained-execution-v73/README.md).
Both V74 replays match its 500 mapping decisions, including 490 approvals
and 10 abstentions, four saved publications, and 20 classifications.
These replays qualify retained annual execution.

## Replay

Use an isolated checkout at the indicated revisions. Copy this packet to a
fresh working directory. Set `ISSUE500_QUALIFICATION_ROOT` to that directory.
Set `SERVICE_PYTHON` to the absolute path of the Service's Python 3.12
environment. Set `ISSUE500_REPLAY_INPUT_LOCATOR` to the authorized local
locator with SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.

At the candidate commit, run the following from the repository root.

```sh
export PYTHONPATH=fundamental-service/src:finance-agent-core
tools_path="$ISSUE500_QUALIFICATION_ROOT/tools"
"$SERVICE_PYTHON" -B "$tools_path/freeze-v74.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

At the installed commit, keep the same packet and run the following.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v74.py"
```

The installed preflight reports 91 sources. The verifier reports
`PASS_CANDIDATE_AND_INSTALLED_LOADER`. The V73 loader refuses the changed
source bytes. The V74 loader also refuses any later source hash mismatch.

## Public mapping controls

The mapping CLI produces a signed approval and replays it against the
original input. A conflicting observation produces
`MAPPING_OBSERVATION_CONFLICT` and an abstention. The input and parser report
bytes agree across both builds. The changed policy digest binds new
computation and approval identities.
