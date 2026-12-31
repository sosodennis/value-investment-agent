# V73 retained annual execution qualification

V73 qualifies the [#696](https://github.com/sosodennis/value-investment-agent/issues/696)
metadata deadline scope used by fiscal admission history. The history
owner depends on its transaction interface and shares the existing deadline
context with metadata. The packaged closure adds `metadata_budget.py` and
updates `metadata.py`. It contains 91 executing sources.

The [machine receipt](verification-summary.json) binds candidate
`9a160e2862aa357fc0d2f96b8e1a72a1a0f5fea8` and installed-loader
`51e9fc4c52d78ef1425e1d30b0ad71a1230bbfd4`. The resource SHA-256 is
`89f32735696f6584f50d1e482dd051b715df012f0317b598312a961775e7eb60`.
The closure digest is `95d42638ffce192ca8630e2314aa939848bf4c417a8e5ff6e2cfa2db651abfb8`.

V73 verifies the [V72 packet](../retained-execution-v72/README.md) from the
repository. V72 remains in the checkout because the V73 verifier compares its
original candidate and installed replay outputs. Both V73 replays reproduce
500 V72 decisions, including 490 approved and 10 abstained, four publications
and 20 issuer classifications.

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
"$SERVICE_PYTHON" -B "$tools_path/freeze-v73.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$tools_path/build-candidate-resource.py"
```

At the installed commit, keep the same packet and run the following.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$tools_path/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$tools_path/verify-v73.py"
```

The preflight reports 91 sources. The verifier reports
`PASS_CANDIDATE_AND_INSTALLED_LOADER`. The original V72 loader rejects the
changed metadata bytes. The first V73 installation also refused because
the loader's ID allowlist lacked V73. The installed commit admits that
exact ID and retains the predecessor and source hash checks.
The verifier was formatted before the final freeze so the packet pins its
committed bytes. Tampering
with either changed source causes the installed loader to refuse.

## Public controls

The retained Apple positive goes through fiscal registry, candidate, signed
canary, publication, activation, and PostgreSQL readback. The quarter and TTM
reads compare 325 cells against the frozen source-bound projection. The
authenticated fiscal HTTP read verifies the evidence DAG and refuses the
wrong issuer scope. The real lock wait verifies the history deadline refusal.
These checks use an isolated test signer and PostgreSQL role.

The architecture guard forbids the reverse
`fiscal_admission_history → metadata` import. Runtime cycles drop from two
components and 12 edges to one component and 10 edges. The all-import
component keeps 26 modules and drops from 76 to 75 cyclic edges.
