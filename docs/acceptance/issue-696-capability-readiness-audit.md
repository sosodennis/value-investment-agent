# #696 capability boundary and #505 readiness audit

## Current production start gate

This section is the canonical machine-readable predicate for starting `#505`
production market-priced implementation. A production start is permitted only
when every row below is `GO` in a fresh receipt for the selected issuer/model/
cutoff. `CONDITIONAL` and `NO-GO` are hard stops.

```json
{
  "predicate": "fundamental-505-production-market-priced-v1",
  "decision": "NO-GO",
  "hard_gates": [
    {"id": "quote_source_use", "status": "NO-GO", "owner": "#503", "missing": ["service_workspace_intended_use_terms", "quote_bytes", "as_of", "available_at", "captured_at", "cutoff_witness", "admission_receipt"], "next_action": "supply an already-authorized source-use artifact and retained quote evidence", "stop": "do not search general markets or start production implementation"},
    {"id": "selected_model_capital_roles", "status": "CONDITIONAL", "owner": "#499 / selected model owner", "missing": ["model-specific consumed-role map", "admitted evidence for every consumed role"], "next_action": "freeze the selected model input contract and admit its actual roles", "stop": "do not use global claims coverage or assume unused roles are consumed"},
    {"id": "whole_bridge_decimal_oracle", "status": "NO-GO", "owner": "calculation owner", "missing": ["real released EV-to-equity-to-per-share oracle"], "next_action": "bind an independent Decimal oracle to a real released artifact", "stop": "no verified per-share production claim"},
    {"id": "release_qualification_and_workspace", "status": "CONDITIONAL", "owner": "release/Workspace owners", "missing": ["selected production artifact replay", "Workspace readback for selected result"], "next_action": "replay the selected release through Service/Core/Workspace", "stop": "no production release until same-tree evidence is verified"}
  ],
  "test_only_solver": {"status": "GO", "merge_sha": "f3cd2862f88cf8b8236fed6a63d9cd591e7dd269", "receipt": "#505 issue comment 8302557818"},
  "production_start": false
}
```

The predicate deliberately treats the test-only solver as independent from the
production quote gate. Asset-registry completeness is evidence for lifecycle
coverage and cannot satisfy any product hard gate.

Audit baseline is main `1b8c622644fe961341daddaa893bbced6f35deac`. This artifact separates repository and test evidence from product evidence. The asset registry is complete, but that fact does not close the product capability boundaries or start #505.

## Reproducible baseline checks

All commands ran from `/tmp/issue696-capability-readiness-audit`.

| Command | Result |
| --- | --- |
| `python3 scripts/architecture_guard.py` | exit 0, no boundary violations |
| `python3 -m scripts.fundamental_asset_registry --output /tmp/readiness-reg.json` | exit 0, 2,130 assets, 80 loader resources, SHA `a096e158bee04057c9adb3bfe07c16f5729959f5b96ce5ec71c9a47fde7f4004` |
| `python3 scripts/inventory_repository_guidance.py --base cfc1fcea411d104ab2cc6e1efdbeb0ac749f4f87 --at HEAD --review docs/acceptance/issue-698/path-decisions.json --output /tmp/readiness-inventory.json --require-complete` | exit 0, 3,191 paths, 0 pending |
| `fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_provisional_preparation_gate.py` | exit 0, 17 passed |
| `gh api repos/sosodennis/value-investment-agent/branches/main/protection --jq ...` | exit 0, `enforce_admins=true`, `strict=true`, ten required contexts including service contract and architecture gates |

The latest main Contract Gates run for merge `2319c824fc629056d53344481767fdbefd3db068` is [53272494333](https://github.com/sosodennis/value-investment-agent/actions/runs/53272494333). It passed and reused verified-tree evidence, with `fundamental-service-serial` skipped. This is delivery evidence for that tree, not a substitute for product-specific acceptance.

## Capability matrix

| Boundary | Status | Evidence | First missing condition | One next owner action | Stop condition |
| --- | --- | --- | --- | --- | --- |
| Composition roots, public Service entrypoints and owner boundaries | CONDITIONAL | `scripts/architecture_guard.py`, merged #696 architecture PR receipts, public preparation/release tests | No single receipt covers every advertised capability row | Fundamental architecture owner maps each target-state row to a public positive/refusal control | Do not start a new boundary refactor without a named public control |
| Source admission, parser identity and provenance/digest chain | CONDITIONAL | source admission owners, parser identity contracts, retained fixture registry, V75/V76 packets | V76 direct verifier still requires private `ISSUE500_REPLAY_INPUT_LOCATOR` | Release owner supplies the authorized locator and reruns the original verifier | Preserve the exit-1 refusal and do not relabel it as a fresh replay |
| Retained qualification loader/replay closure | CONDITIONAL | V75/V76 retained receipts report 92 executing sources, 500 decisions, 4 publications, 20 classifications | Clean checkout cannot execute V76 verification without the private locator | Qualification owner performs an authorized replay or records an immutable unavailable-input receipt | No successor or closure claim while the required locator is absent |
| Release/trust identity and stale-code refusal | CONDITIONAL | #736/#755 receipts and release controls reject wrong build, stale suite and tampered signatures | A current clean-checkout whole-chain replay is unavailable for V76 | Re-run fresh identity publication/readback when locator access exists | Never weaken executable digest binding |
| Service/Core/Workspace typed partial, range and refusal projections | CONDITIONAL | `equity_bridge.py`, `capital_bridge_interval.py`, `test_provisional_preparation_gate.py` 17 passed, frontend projection tests in prior #500 receipts | Coverage of every partial/range/refusal shape and one real saved #500 artifact is not established by this audit | Run one real CVR artifact through Service, Core and Workspace readback with Decimal comparison | Do not call all refusal paths product-complete from fixture tests |
| Decimal whole-bridge oracle | NO-GO | `fundamental_service.verification` contains challenger tolerances and prior prototype receipts exist | No independent Decimal oracle has been tied to a real released EV-to-equity-to-per-share artifact for this acceptance | Calculation owner creates a real-artifact whole-bridge oracle and exact comparison receipt | No verified per-share claim without the independent whole-bridge result |
| PostgreSQL persistence/recovery and exact-head checks | GO for delivery gate, CONDITIONAL for product recovery | Branch protection API, PR 16-shard/aggregate receipts, typed caller and calculator checks, main run 53264333134 | Product-specific recovery matrix is not part of this audit | Keep required PR aggregate and add recovery evidence only when a runtime/SQL slice changes | Do not remove required DB/release checks for speed |
| #500 partial/refusal acceptance | CONDITIONAL | `docs/acceptance/issue-500-acceptance.md`, CVR current-debt and partial scenario receipts, registry unknown `0` | A single current formal artifact proving numeric scenario, assumptions, sensitivity and Workspace readback is not attached to this audit | Preserve CVR partial/refusal as the next product artifact owner action | Do not close #500 or upgrade conditional evidence to verified |
| #503 quote and market-use policy | NO-GO | #503 remains OPEN. Massive free individual terms do not cover Service/Workspace and no admitted Dec-24 payload is retained | Approved intended-use terms, cutoff-bound quote bytes and admission policy | #503 owner admits a lawful source/policy or records a durable refusal | No market-priced result or quote-sensitive dilution release |
| #499 claims coverage | CONDITIONAL for selected models, NO-GO for any model that consumes missing claims | #499 remains OPEN and its owner notes claims are model-dependent; #500 CVR still lacks issuer-wide complete claims | Exact #505 model input contract must identify which capital claims it consumes and prove those roles | #499 owner maps the selected solver inputs to admitted capital evidence | Do not impose global #499 coverage when unused, and do not claim evidence that the selected model consumes |
| #505 test-only fixed-target solver | GO | PR #761 merge `f3cd2862f88cf8b8236fed6a63d9cd591e7dd269`, typed input/artifact contracts, Decimal oracle and 93 focused merge-tree tests | No production release claim is attached to this test-only artifact | Keep solver test-only and preserve its refusal/assumption semantics | Do not infer production market readiness |
| #505 production market-priced output | NO-GO | #503 quote policy is unavailable, and #505 requires eligible quote plus model-consumed capital evidence | Admitted quote source/policy and the selected model's required capital evidence | Re-audit after #503 and selected #499 roles are admitted | Do not start production market-priced implementation |

## Readiness decision

`#505 test-only fixed-target solver` is **conditionally startable as a separate bounded Goal**, after this audit. It must use a fixed labeled target, one unknown parameter, the existing forward model, residual tolerance, no-solution/multi-solution/refusal controls, and a Decimal forward replay. This audit does not implement it.

`#505 production market-priced output` is **NO-GO**. It remains dependent on #503's admitted quote source/policy and on the capital evidence actually consumed by the selected model. #499 global coverage is not imposed as a blanket prerequisite, but missing selected-model roles remain hard blockers.

#696 remains OPEN. Its asset registry has zero unknown rows, while capability-boundary acceptance remains incomplete. #500 remains OPEN under its existing partial/refusal and complete-result criteria.

## AI workflow findings

- AST/import guard, registry rebuild and strict inventory are fast audit evidence and should run before any full Service gate.
- Structured Jobs API and verified-tree receipts are stronger than ambiguous log-step text and prevented unnecessary full-suite reruns.
- The asset registry can reach zero unknown while product readiness remains unresolved. Readiness artifacts must keep those claims separate.
- The next bounded implementation should be a fixed-target solver only. Its production-market path must remain stopped at the #503 quote gate.
