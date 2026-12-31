# V75 retained annual execution qualification

V75 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
move of `AutomaticMappingSourceV1` to the evidence validator. Only
`automatic_mapping.py` and `automatic_mapping_evidence.py` change in the
91-source execution closure. The existing import path resolves to the
same source model.

The [machine receipt](verification-summary.json) binds candidate
`8804e5a50a46a403b6f26753eeb894c1603a28bf` and installed loader
`28e989134067b58c7e36059a29d0fc082787e471`. The resource SHA-256 is
`5a382a4e7c8b575433faa5d8345af7ec1e316ff8d5ba49920756005ce7e96c76`.
The closure digest is `bb20e3ce1a6630c75bb2efddefa26a6eb2563dc3e481fcb42591a56322c723a9`.

The verifier reads the [V74 packet](../retained-execution-v74/README.md).
Both V75 replays match its 500 mapping decisions, including 490 approvals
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
"$SERVICE_PYTHON" -B "$tools_path/freeze-v75.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

At the installed commit, keep the same packet and run the following.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v75.py"
```

The installed preflight reports 91 sources. The verifier reports
`PASS_CANDIDATE_AND_INSTALLED_LOADER`. The V74 loader refuses the changed
execution sources. The V75 loader refuses subsequent hash mismatches.

## Public mapping controls

The mapping CLI produces a signed approval and replays it against the
original input. Unsupported mapping semantics, conflicting observations,
and a mismatch with the retained SEC integrity record all abstain.
A request with an invalid integrity schema returns
`MAPPING_AUTOMATIC_INPUT_INVALID` and exits 2. Input and parser report
bytes agree across builds. The policy digest binds the new executable
sources, so new signed approvals carry new policy-derived identities.
