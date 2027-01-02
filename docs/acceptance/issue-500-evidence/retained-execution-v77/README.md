# V77 retained annual execution qualification

V77 is the clean module-path cutover for the existing source, release, and
valuation owners. It removes the 15 root compatibility modules and moves the
V76-pinned composition callers to canonical owner imports. The five enterprise
valuation implementations also live only under `capabilities.valuation`.

V76 remains an immutable predecessor. The V77 executing closure keeps the same
92 source names and changes nine pinned callers. The V77 replay must reproduce
the predecessor's 500 mapping decisions (490 approvals and 10 abstentions),
four publications, and 20 classifications.

## Replay

Use an isolated checkout at the candidate and installed revisions. Copy this
packet to a fresh working directory. Set `ISSUE500_QUALIFICATION_ROOT` to that
directory. Set `SERVICE_PYTHON` to the absolute path of the Service's Python 3.12
environment. Set `ISSUE500_REPLAY_INPUT_LOCATOR` to the previously authorized
local locator with SHA-256
`7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.

At the candidate commit, run these commands from the repository root.

```sh
export PYTHONPATH=fundamental-service/src:finance-agent-core
tools_path="$ISSUE500_QUALIFICATION_ROOT/tools"
"$SERVICE_PYTHON" -B "$tools_path/freeze-v77.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

After installing and committing the V77 resource, run the installed loader and
replay from that commit.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v77.py"
```

The predecessor loader must reject the changed pinned callers. The installed V77
loader must report 92 executing sources and refuse any later source hash change.
