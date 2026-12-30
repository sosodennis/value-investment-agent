# Contracts

| Contract | Owner and verification |
| --- | --- |
| [Core OpenAPI](openapi.json) and [frontend API types](../frontend/src/types/generated/api-contract.ts) | Core exports the schema from FastAPI. Frontend derives its TypeScript types from that schema. |
| [Search Service OpenAPI](search-service-openapi.json) | Search Service exports the schema from its API. See the [Search Service contract](../docs/search-service-contract.md). |
| Fundamental statement, health, peer, and segment contracts | Fundamental Service owns the wire definitions. The generators publish schemas and Core or frontend representations. See the [Fundamental Service target state](../fundamental-service/docs/fundamental-enterprise-grade-target-state.md). |
| Durable workflow events | The [workflow fixture manifest](fixtures/manifest.json) lists the active schemas and fixtures. Core owns the persisted projection. Frontend consumes the typed events. |

## Regenerate contracts

Run this command from the repository root after changing a wire definition.

```sh
bash scripts/generate-contracts.sh
```

Commit the generated outputs with their source changes. The [contract-codegen-check job](../.github/workflows/monorepo-contract-gates.yml) regenerates the contracts and checks them for drift.

## Update workflow fixtures

Update the schema, fixture, and matching manifest entry together when changing a durable workflow event. Use application-level payloads in fixtures and keep them independent of LangGraph internals.

Run the validator from the repository root.

```sh
uv run --project finance-agent-core --group dev python scripts/validate-workflow-activity-fixtures.py
```

Run the affected Core and frontend projection or parser tests for behavior changes. The [workflow.activity v1 reference](../docs/contracts/workflow-activity-v1.md) preserves the original version.
