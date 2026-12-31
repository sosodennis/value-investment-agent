# V71 retained annual execution qualification

V71 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
source error migration. `source_errors.py` owns `SnapshotError`.
`snapshots.SnapshotError` exports the same class for existing callers.
Content publication raises it directly and can refuse without loading snapshots.

The [machine receipt](verification-summary.json) pins candidate commit
`269fbffd4aae7c2e0594de83944e362d70fe0d8f` and installed-loader commit
`e7081141120ff24d61f8bbe17dd9e309241e17d7`. V71 updates `snapshots.py` and includes the
executing `content_publication.py` and `source_errors.py`. The closure
moves from 87 to 89 sources. The resource SHA-256 is
`93da4f89e174aa1e99c3736a8c907ce0f01b09827c443398aae37a504c0f7cc3`. The closure digest is
`55c29c0bfb7cadb8fa16328276b11a5ba402e7789ded33554a39bb9cbad37356`.

Candidate and installed replay reproduced all 500 V70
decisions, including 490 approved and 10 abstained, with mapping SHA-256
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`. Each reproduced four saved publications and
20 issuer classifications. The candidate and installed historical results
match the corresponding V70 outputs.
The [archive index](../archive-index.json) locates the complete V70 packet.
V71 uses its own pinned predecessor copies and the packaged V70 resource.

## Replay

Run from the repository root at the indicated Git commit. Set
`SERVICE_PYTHON` to the absolute path of a Fundamental Service Python
environment. Export `ISSUE500_REPLAY_INPUT_LOCATOR` for the retained inputs
with SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.
Set `ISSUE500_QUALIFICATION_ROOT` to the absolute working bundle path.
For candidate replay, use a fresh copy of the V71 tools, inputs, manifest,
role inventory, and predecessor copies at the candidate commit.

```sh
export PYTHONPATH=fundamental-service/src
tools_path="$ISSUE500_QUALIFICATION_ROOT/tools"
"$SERVICE_PYTHON" -B "$tools_path/freeze-v71.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

All four commands exited 0. Repeat the following from a detached checkout
of the installed-loader commit. Point the bundle and tools variables to its
V71 directory.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v71.py"
```

All four commands exited 0. The preflight verified 89 source hashes. The
verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. It also checks the
imported source paths and hashes of the snapshot, publication, and error
modules. Qualification tamper tests verify refusal when the publication or
error module bytes change.

## Dependency and refusal controls

`python3 fundamental-service/scripts/architecture_guard.py` exited 0 on the
baseline and candidate. The cycle count fell from 6 to 5, participating
modules from 40 to 38, and cyclic edges from 106 to 104. The forward
`snapshots → content_publication` edge remains and is acyclic. Reintroducing
the reverse import in a scratch copy and checking it with `--root` exited 1
with the forbidden-edge finding. The guard's `--self-test` exited 0.

Run the affected suites from the repository root.

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core "$SERVICE_PYTHON" -B -m pytest -p no:cacheprovider -q fundamental-service/tests/{test_content_publication,test_snapshots,test_api,test_postgres_metadata,test_retained_annual_mapping}.py --tb=short
```

The focused run exited 0 with 143 passed and 116 skipped in 9.70 seconds.
Database-dependent cases run in the full hosted suite. The check covers the
existing publication and retained storage refusals, CLI translation,
and the public HTTP response for a storage configuration refusal. OpenAPI
bytes match the baseline.

The baseline cold-process regression exited 1 because handling the
publication refusal loaded the snapshot implementation. A post-migration
run with V70 still installed also exited 1, at
`test_runtime_injects_deployment_data_release_trust_roots`, because the V70
executing-source pin rejected the changed snapshot module. The same API
test passed after installing V71.
