# Backend engineering guide

Date: 2026-10-24 | Status: Canonical | Scope: `finance-agent-core/`, `fundamental-service/`, `llm-provider-service/`, `model-inference-service/`, and `search-service/`

This guide defines backend ownership, contracts, naming, resource lifecycle, errors, tests, and SSE behavior. Service-specific contracts and runbooks add operational detail. They do not replace these cross-project rules.

## 1. Set ownership by feature

- Organize backend code by vertical slice. A slice owns its public entrypoint, API schemas, use cases, domain rules, adapters, and tests where those responsibilities exist.
- Keep layers inside a slice only when each layer has a real owner responsibility. A small feature does not need empty `domain`, `application`, or `infrastructure` packages.
- Keep the root workflow and FastAPI application as composition roots. They assemble feature entrypoints and resources; they do not reach into private feature modules to implement behavior.
- Keep finance-agent core logic in the backend. Keep Fundamental, LLM Provider, Model Inference, and Search as separate deployable services because they own different public data, valuation, provider credentials, model runtime, external search integrations, scaling, and resource lifecycles. Do not make every feature a network service.
- Keep Auth as a backend feature for now. Share only the authenticated principal and the minimum internal-service context needed by downstream services. A separate identity service is a later architecture decision.
- Put code in `shared/` only when more than one feature needs the same stable, domain-neutral contract. Service operation schemas, provider choices, and feature policy stay with their owners.
- Do not split a module to meet a line-count target. Split it when the new boundary makes ownership, dependencies, testing, or change review clearer.
- Before a cross-module refactor, trace imports, callers, composition roots, public contracts, tests, CI selectors, and retained resources. Choose package boundaries from the owning service contract and measured dependencies. Independent services may use different internal layouts.
- Enforce dependency direction with small fitness checks that include positive and negative controls. Keep service behavior and release checks at the owning layer. A fast architecture gate does not replace them.
- Remove a resource or document only after verifying its code, dynamic loader, package-data, test, CI, and historical replay consumers. A text-search miss does not establish that a retained asset is obsolete.

Agent-specific graph and dependency rules are defined by the [Agent Architecture Standard](../.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md). The [Agent refactor decisions](../finance-agent-core/docs/standards/refactor_lessons_and_cross_agent_playbook.md) supplement the shared engineering runbook with workflow state and projection decisions. Do not copy those rules into a second standard.

## 2. Name code and contracts consistently

| Item | Convention | Example |
| --- | --- | --- |
| Python packages, modules, functions, variables, and database columns | `snake_case` | `search_provider.py`, `load_context` |
| Classes, exceptions, and Pydantic models | `PascalCase` | `OpenRouterClient`, `SearchRequest` |
| Fixed module constants | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT_SECONDS` |
| HTTP path segments | Lowercase `kebab-case`; plural resource names | `/api/v1/search-providers` |
| Public JSON fields and timestamps | `snake_case`; timestamps end in `_at` and carry a UTC offset | `created_at: "2026-10-24T12:00:00Z"` |
| Stable event names and error codes | Lowercase namespaced values | `content.delta`, `provider_unavailable` |
| Tests | Name the behavior or boundary | `test_replays_persisted_events_after_cursor` |

Use role suffixes consistently:

- `Provider` adapts one upstream source.
- `Client` owns a transport boundary.
- `Repository` reads or writes persistence.
- `Service` coordinates a use case or multi-owner operation.
- `Policy` owns deterministic decisions.
- `Mapper` transforms one shape into another.
- `Factory` assembles dependencies.
- `Port` names a protocol or interface, never a concrete class.

Annotate every function signature. Do not use `Any` in production code. Keep untyped values at decoding boundaries, validate them there, and pass typed values to use cases. Avoid catch-all modules such as `helpers.py`, `tools.py`, and `services.py` when a feature or role can own the code directly.

Keep one stable identifier for each concept. Agent IDs, artifact kinds, output kinds, workflow node IDs, and display labels have different jobs and must not be inferred from one another.

Existing public field and route names remain part of their contracts. Use `snake_case` for new JSON fields. When correcting an existing contract, update the backend schema, OpenAPI, generated client types, frontend parser, service clients, fixtures, and tests in one change. This project is pre-release, so remove obsolete aliases after all in-repository callers move.

### Required architecture change procedure

Every backend change that adds or moves code must record these decisions in its issue or pull request before implementation:

1. Name the feature owner and the public contract being changed or introduced.
2. Identify the package that owns state, policy, I/O, serialization, and composition.
3. Draw the intended dependency edges and list any cross-slice or cross-capability contract.
4. Name the side effects, resource lifecycle, failure/degradation behavior, and boundary tests.
5. State whether the change is a module edit, package split, capability, shared contract, or deployable service, and why.

Use this placement table when deciding where code belongs:

| Code responsibility | Canonical owner | Boundary rule |
| --- | --- | --- |
| Graph state, nodes, routing, subgraph construction | Agent `workflow/` | Owns orchestration state; does not construct concrete providers |
| Use-case sequencing and ports | Agent `application/` | Depends on domain, typed ports, facades, and shared contracts |
| Deterministic rules, models, calculators, policies | Agent `domain/` or capability domain | No network, database, framework, LangGraph, or LLM imports |
| Provider/client/repository adapters | Agent `infrastructure/` or capability infrastructure | Implements application ports; owns external I/O and persistence |
| HTTP/prompt schemas, mapping, serialization | Agent `interface/` | Converts boundary data; does not coordinate use cases |
| Independently bounded business capability | Agent `capabilities/<name>/` | Requires an owner, stable facade, independent tests, and an acyclic dependency edge |
| Cross-agent transport or domain-neutral contract | `src/shared/` | Must have more than one real consumer and no feature policy |
| Root graph, FastAPI router assembly, lifespan wiring | Composition root | May assemble public entrypoints and resources only |

Do not add a layer or package because a file is large. A module may stay together when it has one owner, one main reason to change, and no public boundary. Create a package when its modules share an owner but need an independent import and test seam. Create a capability only when the concept has an independently useful contract or state machine, a stable facade, an owner, and a distinct change or release boundary. If those conditions are not met, keep the code in the owning slice.

The following imports are prohibited for new code:

- Root workflow or API composition into another slice's `application`, `domain`, `workflow`, `interface`, or `infrastructure` implementation.
- Agent code into another agent's private modules, `src.services`, or private root `src.interface` implementations.
- Capability code into another capability's implementation file; use its facade or move the shared contract to `src/shared/`.
- Domain code into clients, providers, repositories, FastAPI, SQLAlchemy, LangGraph, or LLM adapters.
- New `subdomains/` paths. Existing paths are migration debt and must be re-homed or deleted as part of the owning issue.

For a public or internal contract change, update the owning Pydantic model or protocol, OpenAPI or service schema, generated client types, mappers/serializers, fixtures, and boundary tests in the same change. Version incompatible wire changes; do not add aliases or dual parsers to preserve disposable pre-release data.

The issue and pull request must include the validation evidence for the changed boundary. At minimum run `python3 scripts/architecture_guard.py`, `uv run ruff check src api`, the focused owner tests, and the public-entrypoint fake-adapter graph tests. Add service contract, authorization, persistence, cancellation, replay, or Docker checks when those boundaries change. Record exact commands, exit codes, final commit SHA, skipped checks, and any remaining limitation. A passing architecture guard is necessary but does not prove ownership, contract, or runtime behavior; the owning tests and dependency review are also required.

## Verified final ownership

The final backend tree keeps `api/server.py` as the FastAPI composition root.
It assembles routers, lifespan resources, and public entrypoints. The root
workflow in `src/workflow/` composes the five agent entrypoints and shared
transport contracts. `src/analysis_runtime/` owns graph resources, run
admission, activity persistence, replay, subscribers, and shutdown cleanup.
Each agent owns its workflow and application contracts. Fundamental and
technical capabilities live under their `capabilities/` packages and expose
facades for cross-capability imports.

The architecture guard scans `finance-agent-core/src` and `finance-agent-core/api`.
At the verified #252 commit it reports zero forbidden imports, migration-only
paths, and capability cycles. The generated [architecture dependency report](refactor-map/architecture-dependency-report.md)
records the observed ownership edges. The generated
`finance-agent-core/src/agents/ARCHITECTURE_MODULE_ACTIONS.md` report contains
zero documented findings.

## 3. Version public and internal contracts

- Put public REST and SSE routes under `/api/v1`. Use lowercase plural resources and `kebab-case` path segments. Use an action subpath only when the operation is a command rather than resource CRUD.
- Before the first public release, move existing unversioned routes to `/api/v1` in a coordinated backend, frontend, OpenAPI, and test change. Remove the old paths in the same cutover.
- Keep additive, optional changes in the current major version. Put incompatible request, response, or event changes under a new major version such as `/api/v2`.
- Treat the URL major version as the public API contract version. Do not use query parameters or headers to select a different public contract version.
- Give SSE payloads an explicit event schema version. A route version does not version LangGraph state or internal event formats.
- Keep internal service versions independent from the public API. `internal.v1` versions shared request context; each service operation owns its own schema version, such as `search.v1` or `inference.v1`.
- Add fields compatibly within a service operation version. Bump that operation's version when its required input, result shape, or error semantics change incompatibly.

## 4. Keep API and service contracts explicit

- Define HTTP request and response bodies with Pydantic v2 models. Validate persisted JSON in JSON mode (`model_validate_json()` or `TypeAdapter.validate_json()`). Strict models accept JSON date strings and arrays for date and tuple fields in that mode. Reuse the validated object for response logic, and include a saved-artifact GET when verifying a new report variant.
- Treat OpenAPI as the source for generated frontend API types. Run `bash scripts/generate-contracts.sh` from the repository root after an API change.
- Keep HTTP adapters responsible for parsing, authentication, serialization, and mapping typed failures to HTTP responses. Use cases must not depend on FastAPI request objects or response classes.
- Keep public API schemas separate from database models and third-party SDK types.
- Give each internal service ownership of its operation request, result, and error codes. `internal.v1` versions shared caller context such as principal, correlation ID, and deadline; an operation schema such as `search.v1` has its own lifecycle.
- Derive a downstream `subject_id` from the authenticated principal. Never accept it as authority from a browser body, query, or header.
- Send one absolute deadline through the service call chain. Each client uses the remaining budget instead of resetting the timeout at every hop.
- Keep routes and error responses stable. Document pagination, empty versus missing values, identifiers, timestamps, and retryability in the owning schema.

The [internal capability service contract](../finance-agent-core/src/shared/internal_services/README.md), [LLM Provider contract](llm-provider-contract.md), [Search contract](search-service-contract.md), and [Inference contract](issue-121-inference-boundary.md) define their service-specific wire shapes.

### Serve published statement artifacts

The [published statement serving design](../fundamental-service/docs/fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification) separates statement preparation/publication from display. Service reads return persisted published projections. Core creates and retrieves saved artifacts from those results, retaining authentication, organization/thread/artifact ownership, schema checks and integrity of the returned payload.

A saved artifact GET must not call a complete fiscal read to compare its current result digest, recursively verify source dependencies, or invoke parser/resource/replay/release work. Persisted publication identity and explicit serving/access metadata provide the read boundary; actor/build freshness checks remain in the operations that own preparation, publication and explicit audit. Remove obsolete per-read requirements when migrating callers, rather than keeping them as a hidden fallback.

Verify this boundary with forbidden-call tests and the real authenticated saved GET while the revalidation endpoint is unavailable. Keep financial correctness and source validation tests at publication. Display latency and publication duration are separate measurements.

## 5. Manage asynchronous work and resources by lifecycle

- Use FastAPI lifespan to create and close process-scoped clients, database engines, checkpointers, and service connections.
- Reuse an `httpx.AsyncClient` or provider SDK client across requests. Do not build one client per event, article, or model call.
- Create one SQLAlchemy `AsyncSession` per concurrent task or transaction. Never use one session from multiple tasks at once.
- Prefer native async I/O. If a required SDK exposes only synchronous I/O, offload it at the adapter boundary. Do not block the event loop with a network call or heavy computation.
- Bound fan-out concurrency, queues, response size, and expensive computation. A semaphore or worker limit must reflect measured provider and deployment capacity.
- Apply connect, read, and total deadlines. Cancel downstream work when the caller cancels unless the operation has an explicit durable background-job lifecycle.
- Retry only classified transient failures, within the original deadline, and only when the operation is safe to repeat or has an idempotency key. Keep retry ownership in one layer.

## 6. Separate workflow state from product events

LangGraph state and checkpoints serve graph execution and resume. Product activity, status, and event projections serve the UI and query APIs. Keep their schemas and retention policies explicit.

The analysis runtime keeps the latest `workflow_runs` row for active-run coordination and stores durable per-run history in `workflow_run_history`, keyed by `(thread_id, run_id)`. The database migration service creates the schema and runs a versioned, resumable legacy-history backfill in bounded keyset batches before the API starts. It persists a discovery cursor and work items transactionally, so work and memory stay bounded per batch and concurrent migration workers serialize on migration state. API startup fails fast while the migration is incomplete; process restarts do not rescan activity history. Legacy inputs that were not stored remain null; a legacy run without a matching run row has `started_at: null`, and status without a terminal event or matching run row is `unknown`. Rows without an authoritative thread owner are not assigned to a user. Run `uv run python -m src.infrastructure.migrations.cli` before starting the API outside Compose. Keep retained staging databases intact and take the normal database backup before deploying schema or backfill changes.

- Keep LangGraph internal event shapes behind an adapter. Map them to stable application event contracts before sending them to the browser.
- Keep checkpoint state limited to orchestration data and references needed to resume. Store large report payloads in artifacts and expose typed previews or references.
- Make state readers tolerant of absent optional fields. Convert untrusted workflow state into typed values at the node or adapter boundary.
- Represent missing artifacts as `not_found`, distinct from valid empty results.
- Test graphs through their public entrypoints with fake adapters. Test the root composer with fake compiled graphs.

### Human-required workflow interactions

- Use deterministic service policies for source mapping, admission, and release verification by default. A caller's required identity or model choice is a separate product interaction, not release approval.
- Use human review only for material ambiguity that the supported policy cannot resolve. Human review cannot replace missing source evidence or waive a failed gate.
- Model each user-required pause as a versioned, discriminated interaction request and response. Do not encode interactions as an untyped boolean or derive them from activity labels.
- Bind each interaction to its `thread_id`, `run_id`, `activity_id`, and stable `interaction_id`. A pending interaction belongs to a waiting activity and waiting run; snapshots and replayed events expose the same lifecycle state.
- Validate each response against the stored request and authenticated thread owner. Reject stale, cross-run, cross-user, and unsupported responses explicitly. Make duplicate submissions idempotent.
- Before deterministic execution, validate the exact model, parameters, audit outcome, and evidence references in the owning service. Recheck input digests, source permissions and current evidence; refused inputs must not run the calculation.
- Persist request and response state so reconnect, snapshot hydration, replay, and process restart cannot lose a pending decision or report it complete before acceptance.
- Keep large evidence in artifact storage and expose typed, owner-scoped references. Test waiting, ticker selection, duplicate and stale responses, ownership, replay, and resume through public runtime contracts.

The locked LangGraph version is the supported API. Check its version-specific documentation before adopting APIs described only for a newer release.

## 7. Define SSE as a recoverable event contract

The transport recommendation is browser to FastAPI. Do not add a Next.js proxy only to make SSE work. Transport success does not prove authorization, replay, or multi-worker delivery.

### Event and cursor rules

- Use a stable, versioned application event envelope. Include the event ID or sequence, event name, `thread_id`, `run_id`, and typed payload.
- Keep event names stable and namespaced. Do not derive public event names from LangGraph node names.
- Define delivery as at-least-once and deduplicate by event ID. The client must reject events for a different thread or run.
- Advance a durable cursor only after the corresponding event is persisted. Persist event data and cursor state atomically.
- Persist replayable `content.delta` events as well as lifecycle events. Coalesce high-frequency deltas before persisting them; never advance the durable cursor past an event that replay cannot restore.
- Return a resume cursor when a run starts or resumes. Attach and reconnect from the last event the client applied.
- Retain replayable SSE events for 24 hours by default. Make retention, maximum replay count, and maximum replay bytes configurable and bounded. This event-log TTL does not delete run records, LangGraph checkpoints, or final artifacts; each has its own retention policy.
- Bound each replay response by 200 events or 1 MiB, whichever comes first, unless deployment configuration sets a lower limit. If the cursor predates retained data or exceeds replay limits, return an explicit `replay_gap` result and let the client hydrate `GET /api/v1/threads/{thread_id}`, which is the snapshot recovery endpoint. The snapshot includes the current cursor and run state. The client then attaches after that cursor; never imply that a truncated replay is complete.
- Subscribe and replay without a gap. Deduplicate events that appear in both paths and test the race between live publication and replay.

### Ownership, backpressure, and cancellation

- Check thread ownership before registering a subscriber or reading replay data.
- Give each subscriber a bounded queue, with an initial default of 256 queued messages. If a subscriber falls behind, close that subscription with a typed `subscriber_overloaded` outcome. The client reconnects from its last applied cursor.
- A subscriber disconnect does not cancel a run. The run continues in the current backend process until terminal state or explicit user cancellation. Process restart survival is not guaranteed until durable run execution is implemented.
- Close generators, queues, tasks, and upstream streams on disconnect, cancellation, terminal event, and application shutdown.
- Run one API worker process per container by default. Do not increase Uvicorn's worker count to improve LangGraph concurrency; async I/O already serves concurrent requests, while additional processes cannot share process-local run state or subscriber queues.
- Keep run IDs, event cursors, and stream contracts independent of the worker that handles a request. Do not rely on sticky sessions to provide correctness across reconnects or process restarts.
- Process-local queues support one worker only. Do not claim multi-worker or multi-replica delivery until run state, shared fan-out, and durable replay pass integration tests across workers. Issue [#147](https://github.com/sosodennis/value-investment-agent/issues/147) tracks the shared delivery and final cutover gate under the full-stack refactor epic [#143](https://github.com/sosodennis/value-investment-agent/issues/143).

### HTTP and deployment behavior

- Send `Content-Type: text/event-stream` and disable response caching.
- Send an SSE heartbeat every 15 seconds by default. Make the interval configurable and keep it below the shortest idle timeout in the deployed request path.
- A proxy idle/read timeout limits how long the proxy waits without receiving another upstream byte; it is not the maximum allowed duration of the whole run. Set it longer than the heartbeat interval with operational margin. If traffic passes through NGINX, disable proxy buffering for the SSE route.
- If traffic uses a Next.js rewrite, send `Cache-Control: no-cache, no-transform` and test the exact deployed path. Do not rely on one header to configure every CDN or ingress product.
- During local development, validate the direct browser-to-FastAPI path with event IDs, timestamps, heartbeats, terminal events, and a forced disconnect/reconnect. Defer the production ingress, proxy, and CDN smoke test until the deployment path exists; local results do not establish production behavior.
- `src/analysis_runtime/` owns run and stream orchestration. Keep the event contract there and keep `api/server.py` limited to route assembly and lifespan wiring.

The implementation audit in [Discussion #131](https://github.com/sosodennis/value-investment-agent/discussions/131) covers direct browser-to-FastAPI transport, ownership, durable replay, and multi-worker support. The local runtime acceptance for #252 covers startup, shutdown, cancellation, replay, backpressure, and disconnect behavior. Production multi-worker delivery remains outside this local acceptance and requires a separate deployment check.

## 8. Handle errors and observe behavior safely

- Raise typed application errors for expected failures. Map them to stable error codes at HTTP and service boundaries.
- Do not return stack traces, provider exceptions, internal URLs, prompts, article text, session credentials, or API keys to clients or logs.
- Log structured events with stable names and bounded fields. Include operation, correlation ID, duration, outcome, retry count, and degradation reason where relevant.
- Log both success and every terminal failure or degraded outcome. Avoid duplicate success logs for each item in a high-volume loop.
- Keep prompts, financial data, user identifiers, and secrets out of metric labels. Redact sensitive values before logging.
- Propagate correlation IDs across internal services. Keep the service credential in the authorization header, separate from user principal context.

## 9. Test behavior at each boundary

Before adding or changing a test, identify the regression it catches, the observable behavior, and the layer that owns that behavior. Identify existing coverage and choose an expected result independent of the code under test. Use a contract, a hand-checked value, or a fixed reference artifact.

Keep separate cases for distinct financial rules, boundary values with different outcomes, and stable refusals. When cases use the same input and check the same behavior for the same regression, keep the check closest to the owner. Before removing duplicates, run the surviving test against a deliberate regression in a scratch checkout and confirm that its assertion fails for the expected reason.

Add tests at the boundary that owns the behavior:

- Unit-test deterministic domain policies without network or database dependencies.
- Test use cases with fake ports and test provider adapters with controlled HTTP responses.
- Validate request and response contracts on both sides of every internal service call.
- Test database ownership, transaction boundaries, missing-versus-empty values, and concurrent session usage.
- Test cancellation, deadlines, retry limits, partial provider failures, and redaction.
- Test SSE authorization, event ordering, cursor replay, replay/live races, gaps, duplicate delivery, slow consumers, and disconnect cleanup.
- Test agent architecture rules with `python3 scripts/architecture_guard.py` from the repository root.

Run focused tests first, then the relevant service suite. Keep the applicable integration, contract, qualification, and release checks. Measure runtime after confirming coverage of the behavior, then use those measurements to guide optimization. The backend test command is `uv run pytest` from `finance-agent-core/`. Run Ruff checks for changed Python packages when the project configuration applies.

For pull requests to `main`, GitHub requires `fundamental-architecture-gate` and `fundamental-service-contract-gate`. The architecture gate runs on every PR. The Service gate requires the full test matrix and typed caller checks when the PR changes runtime code, shared inputs, or paths outside the documentation allowlist. It reports a skip when every changed path qualifies for the documentation exemption. Keep the independent calculator release check for applicable delivery acceptance.

## 10. Verified module alignment snapshot

This table records the final ownership checks for #252. The detailed dependency
edges are in the [architecture dependency report](refactor-map/architecture-dependency-report.md).

| Feature or module | Action | Target and validation |
| --- | --- | --- |
| `api/server.py` and application composition | Verified | Lifespan and router assembly stay at the composition root. Run policy and stream delivery live in `src/analysis_runtime/`. |
| Agent slices and root workflow | Verified | The root graph uses public agent entrypoints and shared contracts. The architecture guard and module action report are current. |
| Auth and run ownership | Verified | REST, artifacts, and SSE attach perform the same owner check before reading or registering resources. |
| LLM Provider facade and service | Align | Separate the agent-facing client, product settings facade, and provider runtime. Keep provider SDK types in its adapter and test service lifecycle and retry ownership. |
| Model Inference client and service | Align | Bound model concurrency, deadlines, cancellation, and blocking work. Keep domain-specific fallback in the caller that owns the decision. |
| Search client, settings, and service | Align | Keep provider response types inside provider adapters. Normalize search results before returning them to agents and preserve organization scoping for keys and preferences. |
| `shared/internal_services` | Keep narrow | Share principal, correlation, deadline, authentication, error, and readiness primitives. Keep every operation schema with its service, including Fundamental's `fundamental.v1` schemas. |
| LangGraph checkpoint and runtime projection | Align | Keep graph resume state separate from durable product events and read projections. Define retention for each store. |
| HTTP and internal-service contracts | Align | Use explicit Pydantic schemas, generated OpenAPI types, stable error codes, UTC timestamps, and operation-specific schema versions. |
| SSE replay and fan-out | Verified locally | Run one API worker per container by default. PostgreSQL stores the durable event source, and the notification mechanism stays behind an adapter. Local replay, snapshot recovery, reconnect, bounded queues, cancellation, and disconnect tests pass. |
| Tests and telemetry | Verified | Ownership, contract drift, partial failures, deadlines, redaction, replay, and disconnect behavior are covered at the owning boundary. |

## 11. External references

- [PEP 8](https://peps.python.org/pep-0008/) defines Python naming and formatting conventions.
- [FastAPI: Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/) documents router composition.
- [FastAPI: Lifespan Events](https://fastapi.tiangolo.com/advanced/events/) documents application-scoped resource setup and cleanup.
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) documents validation and serialization.
- [Software Engineering at Google, Unit Testing](https://abseil.io/resources/swe-book/html/ch12.html) describes behavior-focused tests and independent expectations.
- [TestGenEval](https://arxiv.org/html/2410.00752) measures whether generated tests detect regressions through mutation testing.
- [SQLAlchemy asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks) explains why concurrent tasks need separate `AsyncSession` instances.
- [LangGraph streaming](https://docs.langchain.com/oss/python/langgraph/streaming) and [persistence](https://docs.langchain.com/oss/python/langgraph/persistence) describe graph streaming and checkpoint behavior.
- [PostgreSQL LISTEN](https://www.postgresql.org/docs/16/sql-listen.html) and [NOTIFY](https://www.postgresql.org/docs/16/sql-notify.html) document the local notification adapter; the event table remains the durable source.
- [WHATWG Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html) defines framing, event IDs, and reconnect semantics.
- [NGINX proxy buffering](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering) documents one common proxy's stream behavior.
- [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/instrumentation/) describes trace and span instrumentation.
- Community comparisons include [FastAPI Best Architecture](https://github.com/fastapi-practices/fastapi-best-architecture) and the [FastAPI full-stack template](https://github.com/fastapi/full-stack-fastapi-template). Treat them as examples, not project rules.
