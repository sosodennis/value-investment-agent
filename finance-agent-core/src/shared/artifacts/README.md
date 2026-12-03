# `shared/artifacts`

This package holds versioned artifact payload schemas and provenance contracts
used by the artifact capability and multiple agents. It does not own artifact
storage, contract registration, API projection, or artifact-specific access rules.

Keep helpers in this package domain-neutral. Move a schema into its owning
feature when it no longer has multiple real consumers. The ownership fitness
test checks those dependencies.

## Traceable values

[traceable.py](traceable.py) owns the shared `TraceableField` and provenance models. A traceable field has a name, a nullable value, and provenance describing its source or derivation:

- `XBRLProvenance` identifies the concept and period, with optional resolution-stage and confidence metadata.
- `ComputedProvenance` records the operation code, expression, and named traceable inputs.
- `ManualProvenance` records a description, author, and modification time for an assumption or override.

These classes describe the shared agent-artifact representation. They do not establish source admission or permission, and they are not the isolated Fundamental Service's versioned provenance schema. Use the [service target state](../../../../fundamental-service/docs/fundamental-enterprise-grade-target-state.md) for that boundary.

The separate [financial-statement artifact contract](financial_statement_contracts.py) owns `TraceableFieldModel`, its nullable payload representation, coercion, and serialization. Read the owning schema before changing either representation; do not infer identical validation from similar names or convert missing values to zero.
