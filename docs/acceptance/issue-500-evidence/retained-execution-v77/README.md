# V77 retained annual execution qualification

V77 is the clean module-path cutover for the existing source, release, and
valuation owners. It removes the 15 root compatibility modules and moves the
V76-pinned composition callers to canonical owner imports. The five enterprise
valuation implementations also live only under `capabilities.valuation`.

V76 remains an immutable predecessor. The V77 executing closure keeps the same
92 source names and changes nine pinned callers. The V77 replay must reproduce
the predecessor's 500 mapping decisions (490 approvals and 10 abstentions),
four publications, and 20 classifications.

The verified candidate commit is `14e5711f2415b19f8bebc824745642ce2a10c262`.
The installation commit is `6b91bdbf5d9bcf3ce75bd88487bf4ba87c744979`. The
executing-closure digest is
`d4203540f9555591077b8f8084ecfd6f065e5a11b6cd4d124f48fbb0a5b5f10d`, and the
resource SHA-256 is
`25e89c3b0fc6785f67b83a1d8b317f4ef93ca3167e1c14cc8e219592a175e99f`. Candidate
and installed-loader mapping digests both equal
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`. The
verifier reports `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

All candidate and installed replay commands below exited 0 from
`/tmp/issue696-valuation-enterprise-research`. The installed-loader probe
reported 92. The V76 loader refusal was observed before installation while
`app.py` had changed: `test_api.py::test_runtime_injects_deployment_data_release_trust_roots`
exited 1 with `DataReleaseError: retained annual mapping policy is not approved
for this deployment`. The same public test exits 0 with the V77 resource.

Candidate historical output SHA-256 is
`6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`; installed
historical output SHA-256 is
`bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The
verifier compares the publication and classification contents while allowing
the candidate and installed replay identity marker to differ.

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

The installed V77 loader reports 92 executing sources and refuses any later
source hash change.
