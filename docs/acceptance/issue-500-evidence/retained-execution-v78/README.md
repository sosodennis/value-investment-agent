# V78 retained annual execution qualification

V78 is the clean internal symbol cutover for source, parser, accounting, and uncertainty contracts. It removes the re-exports `snapshots.SnapshotError`, `arelle_parser.ParsedXbrlFactV1`, `quarterly_mapping.Q3_VALIDATION_PROFILE_DIGEST`, `uncertainty.ScenarioV1`, and `uncertainty.SensitivityRequestV1`. Active repository callers use `source_errors`, `parser_output_contracts`, `quarterly_accounting_contracts`, and the contract types `ScenarioInputV1` and `SensitivityInputV1`.

V77 remains an immutable predecessor. The V78 execution closure contains the same 92 source names. The candidate source freeze requires exactly 53 changed pinned source files. Candidate and installed-loader replay must reproduce the V77 mapping decisions, four retained publications, and 20 classifications. The service's published HTTP/OpenAPI behavior remains covered by the focused public contract tests and exact-head checks.

## Replay inputs

Use the existing authorized locator whose SHA-256 is `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`. The locator path is local and must not be committed. The V78 verifier checks its hash and every external file against the retained input manifest.

## Candidate replay

Use an isolated checkout at the V78 candidate revision. Set the Service Python 3.12 executable, the V78 qualification root, the locator path, and `PYTHONPATH=fundamental-service/src:finance-agent-core`. Run from the repository root.

```sh
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/freeze-v78.py"
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py"
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py"
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/build-candidate-resource.py"
```

Candidate revision `2901ec7dd73e27f031085441f8121af83805c180` passed all four
commands. The freeze contains 92 source names with 53 changed hashes and
executing-closure digest
`674644fb21c96c3defec75eef2ac845ddb8a7fe3288b62df6dd52e52bab6f43d`. Candidate
mapping reproduced 500 decisions (490 approved and 10 abstained) at SHA-256
`60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`. Candidate
historical replay passed with four publications and 20 classifications at
SHA-256 `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`.
The candidate resource SHA-256 is
`8eab443b84ab6eebe2cef625b88a1bd4709dff1aaf2ceab4c1ad60c584e60fb0`. These
candidate results match the saved V77 outputs. Installed-loader acceptance
remains pending.

## Installed-loader replay

Install the exact generated V78 resource in `fundamental-service/src/fundamental_service/resources/retained-annual-mapping-31b-execution-500-v78.json` and add the V78 loader branch to `retained_annual_mapping.py`. Keep the V77 branch and resource unchanged. Commit the installation separately from the candidate revision.

```sh
"$SERVICE_PYTHON" -B -c 'from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy; print(len(retained_annual_mapping_policy()._executing_sources))'
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-replay.py" --official
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/replay-scripts/candidate-historical.py" --official
"$SERVICE_PYTHON" -B "$ISSUE500_QUALIFICATION_ROOT/tools/verify-v78.py"
```

The final receipt must record the candidate and installation revisions, predecessor and resource hashes, the 92-source closure digest, all 53 source deltas, 500 mapping decisions (490 approved and 10 abstained), four publications, 20 classifications, exact commands and exit codes, and the required refusal controls. V77 remains the stale-identity refusal control. Do not replace or rewrite V77 evidence.
