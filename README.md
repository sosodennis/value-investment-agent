# Value Investment Agent (Neuro-Symbolic Valuation Engine)

The **Value Investment Agent** is a Neuro-Symbolic Valuation Engine that decouples semantic reasoning (Probabilistic) from financial calculations (Deterministic). It employs a multi-agent system to perform comprehensive fundamental analysis, extract financial parameters, and calculate intrinsic value using precise financial models.

## 🚀 Overview

Traditional LLM-based financial tools often hallucinate numbers or struggle with complex arithmetic. This project solves that by separating the "thinking" from the "math":
*   **Agents (Neuro)**: Understand user intent, research companies, analyze news, and extract specific valuation parameters from unstructured data (10-Ks, 10-Qs).
*   **Engine (Symbolic)**: A deterministic calculation layer that accepts validated parameters and executes financial models (e.g., DCF, DDM) with mathematical precision.

## 🧠 Neuro-Symbolic Architecture

The system is built on two core pillars:

### Agent workflow

The [root graph](finance-agent-core/src/workflow/graph.py) composes five agent entrypoints. Intent resolution precedes three parallel research branches; their outputs meet at `consolidate_research` before debate.

```mermaid
graph TD
    Start([Start]) --> Intent[Intent resolution]
    Intent --> FA[Fundamental analysis]
    Intent --> News[Financial news research]
    Intent --> Technical[Technical analysis]
    FA --> Consolidate[Consolidate research]
    News --> Consolidate
    Technical --> Consolidate
    Consolidate --> Debate[Debate]
    Debate --> End([End])
```

| Agent | Responsibility | Implemented workflow |
| --- | --- | --- |
| Intent | Extract the request, resolve the company, and request clarification when needed. | [Intent workflow](finance-agent-core/src/agents/intent/workflow/subgraph.py) |
| Fundamental | Review financial health, select a model, and coordinate valuation through the service boundary. | [Fundamental workflow](finance-agent-core/src/agents/fundamental/workflow/graph.py) |
| News | Search, select, fetch, analyze, and aggregate news evidence. | [News workflow](finance-agent-core/src/agents/news/workflow/graph.py) |
| Technical | Fetch market data, compute and verify signals, and produce a semantic summary. | [Technical workflow](finance-agent-core/src/agents/technical/workflow/graph.py) |
| Debate | Extract evidence and compare bull and bear cases across rounds before a final verdict. | [Debate workflow](finance-agent-core/src/agents/debate/workflow/graph.py) |

Each agent owns its state, routing, and application logic. The [root transport state](finance-agent-core/src/workflow/state.py) carries the request, company identity, artifact references, messages, and workflow telemetry. The [Agent Architecture Standard](.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md) defines dependency and ownership rules. Use the linked workflows for current node names and routing.

### Deterministic calculations and provenance

The Fundamental agent's [valuation runner](finance-agent-core/src/agents/fundamental/application/workflow_orchestrator/factory.py) delegates to the authenticated Fundamental Service flow. The [service target state](fundamental-service/docs/fundamental-enterprise-grade-target-state.md) owns its calculation, provenance, source-use, freshness, input-digest, model-policy, and release contracts. Agent reasoning does not replace those checks or supply the numerical calculation.

The repository also retains an agent-hosted [CalculationGraph](finance-agent-core/src/agents/fundamental/capabilities/core_valuation/domain/engine/core.py). It infers dependencies from function signatures and executes functions in topological order using NetworkX. Its presence does not make it the implementation of every service model. Deterministic execution avoids LLM arithmetic; input validity and financial correctness still require their owning gates.

The [shared artifact contracts](finance-agent-core/src/shared/artifacts/README.md#traceable-values) describe source, computed, and manual provenance. Follow those schemas rather than maintaining another simplified `TraceableField` definition in contributor instructions.

## ✨ Key Features

### 📊 Valuation Models
The agent-hosted [model registry](finance-agent-core/src/agents/fundamental/capabilities/core_valuation/domain/valuation_model_registry.py) contains these calculators. The isolated service's supported models and release eligibility follow its target state.

*   **DCF Standard**: Standard Discounted Cash Flow.
*   **DCF Growth**: Discounted Cash Flow assuming a high-growth phase followed by stable growth.
*   **EV Multiple**: Enterprise Value Multiple valuation.
*   **EVA**: Economic Value Added model.
*   **REIT FFO**: Funds From Operations valuation tailored for Real Estate Investment Trusts.
*   **Residual Income**: Residual Income valuation model.
*   **SaaS FCFF**: Free Cash Flow to Firm model tailored for Software-as-a-Service companies.
*   **Bank DDM**: Dividend Discount Model for valuing financial institutions.

## 🏗️ Architecture

*   **Frontend**: [Next.js 16](https://nextjs.org/), React 19, TypeScript.
*   **Backend**: Python, [FastAPI](https://fastapi.tiangolo.com/), [LangGraph](https://langchain-ai.github.io/langgraph/). Organized by feature ownership, with internal layers where they clarify dependencies between finance logic and infrastructure.
*   **Database**: PostgreSQL (for state persistence and checkpointing).
*   **Infrastructure**: Docker Compose.

## 🛠️ Getting Started

### Prerequisites
*   [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/)
*   An [OpenRouter](https://openrouter.ai/) API key for the provider settings page

### 1. Environment Setup
Create a local `.env` from the checked-in template:

```bash
cp .env.example .env
```

Use the [environment configuration reference](docs/configuration/environment-reference.md)
to classify each key before editing it. The reference states which values you
can generate, which values come from an external provider, and which values
must match pinned SEC assets.

The template gives the backend and each internal service matching local
authentication tokens. In particular, `INFERENCE_SERVICE_TOKEN` is passed to
both inference containers and mapped to the backend's `MODEL_INFERENCE_TOKEN`.
Keep those values identical when overriding them. Generate a stable Fernet
value for `LLM_PROVIDER_ENCRYPTION_KEY`; the embedded LLM provider service uses
it to encrypt user-managed OpenRouter keys in PostgreSQL:

```bash
uv run python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Store the result in `.env` as `LLM_PROVIDER_ENCRYPTION_KEY=<generated-value>`,
back it up separately, and do not rotate or discard it while provider keys
remain in the database. OpenRouter user keys are added and tested in the app's
LLM settings; never put them in Compose or source files.

`SEARCH_SERVICE_TOKEN` must match between the backend and Search Service. The
Compose default is for local development only; deployments must inject a unique
secret. Generate a stable Search key-encryption value from `search-service/`:

```bash
uv run python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Add the command's output to the untracked root `.env` as
`SEARCH_PROVIDER_ENCRYPTION_KEY=<generated-value>`. Back it up separately, and
do not rotate or discard it while encrypted provider keys remain in the
database. Search readiness stays unhealthy until PostgreSQL and this encryption
key are configured.

The `STAGING_*` entries are optional and are used only by
`scripts/refactor_staging_smoke.sh`. They should point to disposable test
credentials and staging-only OpenRouter keys, not a personal account.

The default local Compose setup loads `docker-compose.override.yml`. It gives
the backend and provider service the same `local-development-only-token` when
`LLM_PROVIDER_SERVICE_TOKEN` is unset. This value is for local development
only. Search uses the same development-only pattern for `SEARCH_SERVICE_TOKEN`.

### 2. Run with Docker (Recommended)
Build and start the entire stack:

```bash
docker compose up --build
```

Access the application:
*   **Frontend**: [http://localhost:3000](http://localhost:3000)
*   **Backend API**: [http://localhost:8000](http://localhost:8000) (direct API access)
*   **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
*   **LLM settings**: [http://localhost:3000/settings/llm](http://localhost:3000/settings/llm)

Browser requests use the frontend's same-origin `/api/v1` proxy. Set
`FRONTEND_HOST_PORT` when changing the published frontend port; Compose derives
both `localhost` and `127.0.0.1` origins from that value for backend CORS and
local-admin checks. Set `FRONTEND_ALLOWED_ORIGINS` only when serving the UI from
additional origins. Direct backend clients still need an explicit CORS origin.

Open the LLM settings page, add one or more OpenRouter keys, and select a
free model. The backend sends all application requests through the internal
`openrouter-default` route; LiteLLM runs inside `llm-provider-service`.

For production, provide `LLM_PROVIDER_SERVICE_TOKEN`, `SEARCH_SERVICE_TOKEN`,
`LLM_PROVIDER_ENCRYPTION_KEY`, `SEARCH_PROVIDER_ENCRYPTION_KEY`,
`DIRECTORY_CURSOR_SECRET`, and `AUDIT_CURSOR_SECRET` through your deployment
secret manager and use `docker-compose.production.yml`. The production overlay
sets `APP_ENV=production`, requires every service authentication and encryption
secret, and fails Compose configuration when one is missing. Pass both Compose
files explicitly so the local development override is not loaded:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.production.yml \
  up -d --build
```

### 3. Manual Development (Optional)

#### Backend (`finance-agent-core`)
The backend uses `uv` for dependency management.

```bash
cd finance-agent-core
uv venv
source .venv/bin/activate
uv sync
uv run start
```
*   Run tests: `uv run pytest`

#### Frontend (`frontend`)
The frontend uses `npm`.

```bash
cd frontend
npm ci
BACKEND_INTERNAL_URL=http://127.0.0.1:8000 npm run dev
```

`BACKEND_INTERNAL_URL` is the backend address reachable from the Next.js
server. The browser always calls the frontend's same-origin `/api/v1` proxy.
For a backend on port `18080`, set `BACKEND_INTERNAL_URL=http://127.0.0.1:18080`.
Set `FRONTEND_ALLOWED_ORIGINS` in the backend environment to the browser-facing
frontend origins when using a custom frontend port; Compose derives this from
`FRONTEND_HOST_PORT` by default.

## 🧭 Development Guidelines
Engineering guidance starts at these existing documents:

*   [`docs/README.md`](docs/README.md) (documentation index)
*   [`docs/backend-guideline.md`](docs/backend-guideline.md)
*   [`docs/frontend-guideline.md`](docs/frontend-guideline.md)
*   [`docs/frontend-ui-guideline.md`](docs/frontend-ui-guideline.md)

Agent graph and dependency rules are defined in the [Agent Architecture Standard](.agents/skills/architecture-standard-enforcer/references/cross-agent-architecture-standard.md).

Cross-stack contract sync:

*   Run `bash scripts/generate-contracts.sh` after backend API contract changes.
*   Commit both generated files:
    *   `contracts/openapi.json`
    *   `frontend/src/types/generated/api-contract.ts`

Service contracts, design decisions, research reports, and runbooks are indexed in [`docs/README.md`](docs/README.md). They add detail for their own topic and do not define a second general coding standard.

## 🤝 Contributing
Contributions are welcome! Please follow the coding standards outlined in the project.
1.  Fork the repository.
2.  Create a feature branch.
3.  Commit your changes.
4.  Open a Pull Request.
