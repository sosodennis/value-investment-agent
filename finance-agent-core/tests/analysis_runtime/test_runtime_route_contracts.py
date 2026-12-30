from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from src.analysis_runtime.application.runtime_service import AnalysisRuntimeService
from src.analysis_runtime.domain.contracts import (
    Activity,
    InteractionIdentity,
    InteractionRequested,
    TickerCandidate,
    TickerSelectionRequest,
)
from src.analysis_runtime.infrastructure.memory_repository import (
    InMemoryActivityRepository,
)
from src.analysis_runtime.interface.routes import (
    ResumeRequest,
    RunRequest,
    WorkflowEventStreamResponse,
    activity_events,
    router,
)
from src.auth.entrypoint import require_current_user_mutation
from src.auth.interface.contracts import Principal
from src.auth.interface.dependencies import require_current_user


def test_start_request_rejects_unbound_resume_payload() -> None:
    with pytest.raises(ValidationError):
        RunRequest.model_validate(
            {"message": "Apple", "resume_payload": {"selected_symbol": "AAPL"}}
        )


def test_start_request_accepts_caller_owned_valuation_request() -> None:
    request = RunRequest.model_validate(
        {
            "message": "Value ACME",
            "valuation_request": {
                "contract_version": "fundamental.v1",
                "assumptions": {"terminal_growth": "0.02"},
                "uncertainty": {"mode": "none"},
            },
        }
    )

    assert request.valuation_request.model_dump(mode="json", exclude_unset=True) == {
        "contract_version": "fundamental.v1",
        "assumptions": {"terminal_growth": "0.02"},
        "uncertainty": {"mode": "none"},
    }


def _enterprise_research_request() -> dict[str, object]:
    return {
        "contract_version": "fundamental.v1",
        "snapshot_id": "snapshot-1",
        "data_release_manifest_digest": "a" * 64,
        "issuer_operating_release_artifact_id": "issuer-operating-release-v1",
        "issuer_operating_source_snapshot_id": "issuer-operating-snapshot-v1",
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
        "policy_id": "fcff_dcf-us-gaap-public-v3",
        "policy_version": "fcff_dcf-v2-quality-v2",
        "mapping_version": "sec-canonical-mapping-v1",
        "scenarios": [
            {
                "scenario_id": "baseline",
                "rationale": "Use the retained, dated baseline policy inputs for this review.",
                "evidence_digests": ["b" * 64],
                "market_policy": {
                    "policy_version": "market-v1",
                    "capital_weight_basis": "approved_policy",
                    "risk_free_rate": "0.04",
                    "beta": "1.0",
                    "equity_risk_premium": "0.05",
                    "pre_tax_cost_of_debt": "0.03",
                    "debt_weight": "0.2",
                    "equity_weight": "0.8",
                    "terminal_growth": "0.02",
                    "evidence": {
                        field: {
                            "as_of": "2026-01-01T00:00:00Z",
                            "available_at": "2026-01-01T00:00:00Z",
                            "captured_at": "2026-01-01T00:00:00Z",
                            "description": "Dated policy evidence retained for review.",
                        }
                        for field in (
                            "risk_free_rate",
                            "beta",
                            "equity_risk_premium",
                            "pre_tax_cost_of_debt",
                            "debt_weight",
                            "equity_weight",
                            "terminal_growth",
                        )
                    },
                    "evidence_methods": {},
                },
            }
        ],
    }


def test_start_request_accepts_conditional_enterprise_research_request() -> None:
    request = RunRequest.model_validate_json(
        json.dumps(
            {
                "message": "Research conditional enterprise value for AAPL",
                "enterprise_research_request": _enterprise_research_request(),
            }
        )
    )

    assert request.enterprise_research_request is not None
    assert request.enterprise_research_request.snapshot_id == "snapshot-1"
    assert (
        request.enterprise_research_request.issuer_operating_release_artifact_id
        == "issuer-operating-release-v1"
    )
    assert request.valuation_request is None


def test_start_request_rejects_valuation_and_enterprise_research_together() -> None:
    with pytest.raises(ValidationError, match="cannot be used together"):
        RunRequest.model_validate_json(
            json.dumps(
                {
                    "message": "Research ACME",
                    "valuation_request": {"contract_version": "fundamental.v1"},
                    "enterprise_research_request": _enterprise_research_request(),
                }
            )
        )


def test_start_run_openapi_exposes_the_conditional_enterprise_request() -> None:
    app = FastAPI()
    app.include_router(router)

    properties = app.openapi()["components"]["schemas"]["RunRequest"]["properties"]

    assert "enterprise_research_request" in properties


def test_resume_request_requires_full_interaction_identity() -> None:
    with pytest.raises(ValidationError):
        ResumeRequest.model_validate(
            {
                "response": {
                    "type": "ticker_selection",
                    "selected_symbol": "AAPL",
                }
            }
        )

    request = ResumeRequest.model_validate(
        {
            "identity": {
                "thread_id": "thread-1",
                "run_id": "run-1",
                "activity_id": "intent.clarifying",
                "interaction_id": "interaction-1",
            },
            "response": {
                "type": "ticker_selection",
                "selected_symbol": "AAPL",
            },
        }
    )
    assert request.identity == InteractionIdentity(
        thread_id="thread-1",
        run_id="run-1",
        activity_id="intent.clarifying",
        interaction_id="interaction-1",
    )


def test_event_stream_response_disables_transforming_and_buffering() -> None:
    async def stream():
        yield ": heartbeat\n\n"

    response = WorkflowEventStreamResponse(stream())

    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"
    assert response.headers["cache-control"] == "no-cache, no-transform"
    assert response.headers["x-accel-buffering"] == "no"


class Owner:
    async def owns(
        self, *, principal_id: str, thread_id: str, organization_id: str
    ) -> bool:
        return principal_id == "user-1" and thread_id == "thread-1"

    async def claim(
        self, *, principal_id: str, thread_id: str, organization_id: str
    ) -> bool:
        return await self.owns(
            principal_id=principal_id,
            thread_id=thread_id,
            organization_id=organization_id,
        )


class Runner:
    async def run(self, **kwargs):
        yield Activity(
            activity_id="analysis",
            thread_id=kwargs["thread_id"],
            run_id=kwargs["run_id"],
            scope_path=("fundamental_analysis",),
            kind="phase",
            status="completed",
            label="Fundamental analysis",
            attempt=1,
        )


class CapturingRunner(Runner):
    def __init__(self) -> None:
        self.input_data: dict[str, object] | None = None

    async def run(self, **kwargs):
        self.input_data = dict(kwargs["input_data"])
        async for event in super().run(**kwargs):
            yield event


class RetryableRunner:
    def __init__(self) -> None:
        self.calls = 0

    async def run(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            error = RuntimeError("provider rate limited")
            error.code = "rate_limited"
            error.retryable = True
            raise error
        yield Activity(
            activity_id="debate.verdict",
            thread_id=kwargs["thread_id"],
            run_id=kwargs["run_id"],
            scope_path=("debate", "verdict"),
            kind="node",
            status="completed",
            label="Debate verdict",
            attempt=kwargs["input_data"]["retry"]["attempt"],
        )


class InterruptingRunner:
    async def run(self, **kwargs):
        activity = Activity(
            activity_id="intent.clarifying",
            thread_id=kwargs["thread_id"],
            run_id=kwargs["run_id"],
            scope_path=("intent", "clarifying"),
            kind="node",
            status="waiting"
            if "interrupt_response" not in kwargs["input_data"]
            else "completed",
            label="Ticker resolution",
            attempt=1,
        )
        if activity.status == "waiting":
            yield InteractionRequested(
                activity=activity,
                identity=InteractionIdentity(
                    thread_id=kwargs["thread_id"],
                    run_id=kwargs["run_id"],
                    activity_id=activity.activity_id,
                    interaction_id="interaction-1",
                ),
                request=TickerSelectionRequest(
                    type="ticker_selection",
                    title="Choose the company",
                    description="Select the intended ticker.",
                    candidates=[
                        TickerCandidate(
                            symbol="AAPL", name="Apple Inc.", confidence=0.99
                        )
                    ],
                ),
            )
        else:
            yield activity.model_copy(
                update={"activity_id": "workflow", "scope_path": ("workflow",)}
            )


@pytest.mark.asyncio
async def test_activities_route_loads_an_exact_historical_run_after_rerun() -> None:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[require_current_user] = lambda: Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=Runner()
    )
    app.state.analysis_runtime = service

    first_run = await service.start(
        principal_id="user-1",
        thread_id="thread-1",
        input_data={"message": "AAPL"},
        organization_id="organization-1",
        membership_id="membership-1",
    )
    await service._tasks["thread-1"]
    second_run = await service.start(
        principal_id="user-1",
        thread_id="thread-1",
        input_data={"message": "MSFT"},
        organization_id="organization-1",
        membership_id="membership-1",
    )
    await service._tasks["thread-1"]

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        old_snapshot = await client.get(
            f"/api/v1/threads/thread-1/activities?run_id={first_run}"
        )
        latest_snapshot = await client.get("/api/v1/threads/thread-1/activities")

    assert old_snapshot.status_code == 200
    assert old_snapshot.json()["run_id"] == first_run
    assert old_snapshot.json()["run_status"] == "completed"
    assert latest_snapshot.status_code == 200
    assert latest_snapshot.json()["run_id"] == second_run


@pytest.mark.asyncio
async def test_runtime_rejects_a_forged_organization_header() -> None:
    app = FastAPI()
    app.include_router(router)
    principal = Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    app.dependency_overrides[require_current_user_mutation] = lambda: principal
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=Runner()
    )
    app.state.analysis_runtime = service

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/api/v1/threads/thread-1/runs",
            headers={"X-Organization-ID": "organization-attacker"},
            json={"message": "AAPL"},
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "organization_context_mismatch"


@pytest.mark.asyncio
async def test_event_route_streams_replayed_workflow_events_without_transform_headers() -> (
    None
):
    app = FastAPI()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=Runner()
    )
    app.state.analysis_runtime = service
    run_id = await service.start(
        principal_id="user-1",
        thread_id="thread-1",
        input_data={"message": "AAPL"},
        organization_id="organization-1",
        membership_id="membership-1",
    )
    await service._tasks["thread-1"]

    response = await activity_events(
        thread_id="thread-1",
        request=SimpleNamespace(app=app),
        principal=Principal(
            user_id="user-1",
            subject="user-1",
            email="user@example.test",
            organization_id="organization-1",
            membership_id="membership-1",
        ),
        after_seq=0,
        run_id=run_id,
    )

    try:
        frame = await anext(response.body_iterator)
    finally:
        await response.body_iterator.aclose()

    assert response.headers["cache-control"] == "no-cache, no-transform"
    assert "content-encoding" not in response.headers
    assert frame.startswith("id: 1\nevent: workflow.activity\ndata: ")
    payload = json.loads(frame.split("data: ", maxsplit=1)[1])
    assert payload["thread_id"] == "thread-1"
    assert payload["run_id"] == run_id
    assert payload["event_name"] == "workflow.activity"


@pytest.mark.asyncio
async def test_start_run_forwards_caller_valuation_request() -> None:
    app = FastAPI()
    app.include_router(router)
    principal = Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    app.dependency_overrides[require_current_user_mutation] = lambda: principal
    runner = CapturingRunner()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=runner
    )
    app.state.analysis_runtime = service
    valuation_request = {
        "contract_version": "fundamental.v1",
        "assumptions": {"terminal_growth": "0.02"},
        "uncertainty": {"mode": "none"},
    }

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/api/v1/threads/thread-1/runs",
            json={"message": "Value ACME", "valuation_request": valuation_request},
        )
        assert response.status_code == 202, response.text
        await service._tasks["thread-1"]

    assert runner.input_data is not None
    assert runner.input_data["valuation_request"] == valuation_request


@pytest.mark.asyncio
async def test_start_run_forwards_conditional_enterprise_research_request() -> None:
    app = FastAPI()
    app.include_router(router)
    principal = Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    app.dependency_overrides[require_current_user_mutation] = lambda: principal
    runner = CapturingRunner()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=runner
    )
    app.state.analysis_runtime = service
    enterprise_request = _enterprise_research_request()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/api/v1/threads/thread-1/runs",
            json={
                "message": "Research conditional enterprise value for AAPL",
                "enterprise_research_request": enterprise_request,
            },
        )
        assert response.status_code == 202, response.text
        await service._tasks["thread-1"]

    assert runner.input_data is not None
    assert runner.input_data["enterprise_research_request"] == enterprise_request
    assert runner.input_data["valuation_request"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("source_thread", ["thread-1", "other-thread"])
async def test_source_bound_revision_starts_only_in_its_existing_thread(
    source_thread,
) -> None:
    app = FastAPI()
    app.include_router(router)
    principal = Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    app.dependency_overrides[require_current_user_mutation] = lambda: principal
    runner = CapturingRunner()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=runner
    )
    app.state.analysis_runtime = service
    intent = {
        "contract_version": "fundamental.v1",
        "revision": {
            "source": {
                "thread_id": source_thread,
                "run_id": "source-run",
                "artifact_id": "retained-artifact",
                "preparation_digest": "f" * 64,
            },
            "path": "assumptions.terminal_growth",
            "value": "0.02",
            "reason": "Reviewed source report",
        },
    }
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/api/v1/threads/thread-1/runs",
            json={"message": "Revise the valuation", "valuation_request": intent},
        )
        if source_thread == "thread-1":
            assert response.status_code == 202
            assert response.json()["thread_id"] == "thread-1"
            assert response.json()["run_id"] != "source-run"
            await service._tasks["thread-1"]
            assert runner.input_data["valuation_request"] == intent
        else:
            assert response.status_code == 422
            assert response.json()["detail"] == "revision_thread_mismatch"
            assert runner.input_data is None


@pytest.mark.parametrize("field", ["manual_override", "preparation", "provenance"])
def test_public_start_rejects_raw_service_revision_authority(field) -> None:
    with pytest.raises(ValueError):
        RunRequest.model_validate(
            {"message": "Revise", "valuation_request": {field: {}}}
        )


@pytest.mark.asyncio
async def test_event_stream_reconnects_from_cursor_and_emits_idle_heartbeats() -> None:
    app = FastAPI()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(),
        owner=Owner(),
        runner=Runner(),
        heartbeat_seconds=0.001,
    )
    app.state.analysis_runtime = service
    run_id = await service.start(
        principal_id="user-1",
        thread_id="thread-1",
        input_data={"message": "AAPL"},
        organization_id="organization-1",
        membership_id="membership-1",
    )
    await service._tasks["thread-1"]

    response = await activity_events(
        thread_id="thread-1",
        request=SimpleNamespace(app=app),
        principal=Principal(
            user_id="user-1",
            subject="user-1",
            email="user@example.test",
            organization_id="organization-1",
            membership_id="membership-1",
        ),
        after_seq=1,
        run_id=run_id,
    )

    try:
        resumed_frame = await anext(response.body_iterator)
        initial_heartbeat = await anext(response.body_iterator)
        idle_heartbeat = await anext(response.body_iterator)
    finally:
        await response.body_iterator.aclose()

    assert resumed_frame.startswith("id: 2\nevent: workflow.activity\ndata: ")
    assert "id: 1" not in resumed_frame
    assert initial_heartbeat == ": heartbeat\n\n"
    assert idle_heartbeat == ": heartbeat\n\n"
    assert not service.hub._subscribers


@pytest.mark.asyncio
async def test_event_stream_ends_cleanly_when_runtime_hub_closes() -> None:
    app = FastAPI()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=Runner()
    )
    app.state.analysis_runtime = service
    run_id = await service.start(
        principal_id="user-1",
        thread_id="thread-1",
        input_data={"message": "AAPL"},
        organization_id="organization-1",
        membership_id="membership-1",
    )
    await service._tasks["thread-1"]
    response = await activity_events(
        thread_id="thread-1",
        request=SimpleNamespace(app=app),
        principal=Principal(
            user_id="user-1",
            subject="user-1",
            email="user@example.test",
            organization_id="organization-1",
            membership_id="membership-1",
        ),
        after_seq=0,
        run_id=run_id,
    )

    try:
        await anext(response.body_iterator)
        await anext(response.body_iterator)
        assert await anext(response.body_iterator) == ": heartbeat\n\n"
        await service.hub.close()
        with pytest.raises(StopAsyncIteration):
            await anext(response.body_iterator)
    finally:
        await response.body_iterator.aclose()


@pytest.mark.asyncio
async def test_http_interaction_snapshot_resume_and_completion_contract() -> None:
    app = FastAPI()
    app.include_router(router)

    def principal() -> Principal:
        return Principal(
            user_id="user-1",
            subject="user-1",
            email="user@example.test",
            organization_id="organization-1",
            membership_id="membership-1",
        )

    app.dependency_overrides[require_current_user] = principal
    app.dependency_overrides[require_current_user_mutation] = principal
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(),
        owner=Owner(),
        runner=InterruptingRunner(),
    )
    app.state.analysis_runtime = service

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        started = await client.post(
            "/api/v1/threads/thread-1/runs", json={"message": "Apple"}
        )
        assert started.status_code == 202
        run_id = started.json()["run_id"]
        task = service._tasks.get("thread-1")
        if task is not None:
            await task

        waiting = await client.get(
            f"/api/v1/threads/thread-1/activities?run_id={run_id}"
        )
        assert waiting.status_code == 200
        waiting_snapshot = waiting.json()
        assert waiting_snapshot["run_status"] == "waiting"
        assert waiting_snapshot["active_activities"][0]["status"] == "waiting"
        assert "interruption" not in waiting_snapshot["active_activities"][0]
        interaction = waiting_snapshot["pending_interactions"][0]
        assert interaction["identity"] == {
            "thread_id": "thread-1",
            "run_id": run_id,
            "activity_id": "intent.clarifying",
            "interaction_id": "interaction-1",
        }

        resumed = await client.post(
            f"/api/v1/threads/thread-1/runs/{run_id}/resume",
            json={
                "identity": interaction["identity"],
                "response": {"type": "ticker_selection", "selected_symbol": "AAPL"},
            },
        )
        assert resumed.status_code == 202
        assert resumed.json()["run_id"] == run_id
        task = service._tasks.get("thread-1")
        if task is not None:
            await task

        completed = await client.get(
            f"/api/v1/threads/thread-1/activities?run_id={run_id}"
        )

    assert completed.status_code == 200
    assert completed.json()["run_status"] == "completed"
    openapi = app.openapi()
    snapshot_schema = openapi["components"]["schemas"]["WorkflowSnapshot"]
    assert "pending_interactions" in snapshot_schema["properties"]
    assert "completed_outputs" in snapshot_schema["properties"]
    assert "WorkflowInteractionEvent" in openapi["components"]["schemas"]
    assert "WorkflowAgentOutputEvent" in openapi["components"]["schemas"]


@pytest.mark.asyncio
async def test_authenticated_retry_endpoint_requires_key_and_returns_same_attempt() -> (
    None
):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[require_current_user] = lambda: Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    app.dependency_overrides[require_current_user_mutation] = lambda: Principal(
        user_id="user-1",
        subject="user-1",
        email="user@example.test",
        organization_id="organization-1",
        membership_id="membership-1",
    )
    runner = RetryableRunner()
    service = AnalysisRuntimeService(
        repository=InMemoryActivityRepository(), owner=Owner(), runner=runner
    )
    app.state.analysis_runtime = service

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        started = await client.post(
            "/api/v1/threads/thread-1/runs", json={"message": "AAPL"}
        )
        source_run_id = started.json()["run_id"]
        task = service._tasks.get("thread-1")
        if task is not None:
            await task
        source = (
            await client.get(
                f"/api/v1/threads/thread-1/activities?run_id={source_run_id}"
            )
        ).json()
        checkpoint = source["failure"]["checkpoint"]
        path = f"/api/v1/threads/thread-1/runs/{source_run_id}/retry"
        missing_key = await client.post(
            path,
            json={"contract_version": "v1", "checkpoint": checkpoint},
        )
        first = await client.post(
            path,
            headers={"Idempotency-Key": "retry-http-1"},
            json={"contract_version": "v1", "checkpoint": checkpoint},
        )
        duplicate = await client.post(
            path,
            headers={"Idempotency-Key": "retry-http-1"},
            json={"contract_version": "v1", "checkpoint": checkpoint},
        )
        task = service._tasks.get("thread-1")
        if task is not None:
            await task

    assert missing_key.status_code == 422
    assert first.status_code == duplicate.status_code == 202
    first_payload = first.json()
    duplicate_payload = duplicate.json()
    for key in (
        "thread_id",
        "run_id",
        "retry_operation_id",
        "source_run_id",
        "checkpoint",
        "attempt",
    ):
        assert first_payload[key] == duplicate_payload[key]
    assert first_payload["source_run_id"] == source_run_id
    assert first_payload["run_id"] != source_run_id
    assert first_payload["checkpoint"] == checkpoint
    assert runner.calls == 2
    operation_schema = app.openapi()["components"]["schemas"]["RetryResponse"]
    assert "retry_operation_id" in operation_schema["properties"]
    snapshot_schema = app.openapi()["components"]["schemas"]["WorkflowSnapshot"]
    public_retry_schema = app.openapi()["components"]["schemas"]["RetryOperationView"]
    assert snapshot_schema["properties"]["retry_operation"]["anyOf"][0][
        "$ref"
    ].endswith("/RetryOperationView")
    assert not {"principal_id", "idempotency_key", "request_hash"}.intersection(
        public_retry_schema["properties"]
    )
