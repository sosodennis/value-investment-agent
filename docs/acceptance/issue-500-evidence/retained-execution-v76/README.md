# V76 retained annual execution qualification

V76 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
move of `ParsedXbrlFactV1` to the source-owned `parser_output_contracts.py`.
The Arelle adapter re-exports the same class. The annual execution closure
adds this contract and pins the changed `accounting_roles.py`,
`arelle_parser.py`, `automatic_mapping.py`, and `award_disclosures.py`.
Canonical fact validation still evaluates source-bound accounting evidence.

The [machine receipt](verification-summary.json) binds candidate
`163a011fbd7fdbd05a4b33e2a751fa5899b5c53c` and installed loader
`8159fc594ebb2a169cae1ac130b66140c64506e8`. The resource SHA-256 is
`185e911243c7b3e3757e0a2bf7a0bf766abebc0cf129f6f06c27a4865bbf9a24`.
The closure digest is `e276fd6dafb7348b0cff3b7b1cc7712539ceba86683e3dc8d1b85fc8814dc6e1`.

The verifier uses the [V75 predecessor packet](../retained-execution-v75/README.md).
Both V76 replays reproduce its 500 mapping decisions (490 approvals and
10 abstentions), four publications and 20 classifications.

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
"$SERVICE_PYTHON" -B "$tools_path/freeze-v76.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

At the installed commit, keep the same packet and run the following.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v76.py"
```

The installed preflight reports 92 sources. The verifier reports
`PASS_CANDIDATE_AND_INSTALLED_LOADER`. The V75 loader refuses the changed
execution sources. The V76 loader refuses subsequent source hash mismatches.
