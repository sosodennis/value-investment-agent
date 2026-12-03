"""Exercise the owning Core client against Fundamental's formal HTTP contract."""

import sys
from pathlib import Path
from datetime import datetime, UTC, timedelta

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "fundamental-service/tests")
)
from test_segment_analysis import frozen_bundle
from fundamental_service.app import create_app
from fundamental_service.segment_analysis import calculate_segment_analysis
from fundamental_service.segment_publications import publish_segment_analysis
from fundamental_service.segment_contracts import SegmentReadRequestV1
from fundamental_service.replay import ArtifactStore
from fundamental_service.operations import OperationsConfig
from fundamental_service.testsupport import TEST_SERVICE_TOKEN


def test_core_typed_client_consumes_exact_service_values_and_rejects_wrong_binding(
    tmp_path,
):
    import asyncio
    import httpx
    from src.agents.fundamental.infrastructure.fundamental_service_client import (
        FundamentalServiceClientSettings,
        HttpFundamentalServiceClient,
    )
    from src.agents.fundamental.application.fundamental_service_port import (
        FundamentalServiceFailure,
    )
    from src.shared.artifacts.segment_analysis_contracts import (
        SegmentReadRequestV1 as CoreRead,
    )
    from src.shared.internal_services import InternalPrincipal

    async def verify():
        service_result = calculate_segment_analysis(frozen_bundle("0000789019"))
        store = ArtifactStore(tmp_path)
        app = create_app(
            artifact_store=store,
            config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
        )
        publish_segment_analysis(
            frozen_bundle("0000789019"),
            artifacts=store,
            organization_id="organization-test",
            check_deadline=lambda: None,
        )
        request = CoreRead.model_validate_json(
            SegmentReadRequestV1(
                result_id=service_result.result_id, binding=service_result.binding
            ).model_dump_json()
        )
        principal = InternalPrincipal(
            subject_id="subject-test",
            organization_id="organization-test",
            membership_id="membership-test",
        )
        client = HttpFundamentalServiceClient(
            FundamentalServiceClientSettings(
                base_url="http://service", service_token=TEST_SERVICE_TOKEN
            ),
            client=httpx.AsyncClient(transport=httpx.ASGITransport(app=app)),
        )
        try:
            result = await client.read_segment_analysis(
                request,
                principal=principal,
                correlation_id="segment-contract",
                deadline_at=datetime.now(UTC) + timedelta(seconds=30),
            )
            assert result.model_dump(mode="json") == service_result.model_dump(
                mode="json"
            )
        finally:
            await client.aclose()

        def malformed(http_request):
            return httpx.Response(
                200,
                json={
                    "contract_version": "internal.v1",
                    "schema_version": "fundamental.v1",
                    "correlation_id": "segment-contract",
                    "result": service_result.model_dump(mode="json"),
                },
            )

        client = HttpFundamentalServiceClient(
            FundamentalServiceClientSettings(
                base_url="http://service", service_token=TEST_SERVICE_TOKEN
            ),
            client=httpx.AsyncClient(transport=httpx.MockTransport(malformed)),
        )
        try:
            with pytest.raises(FundamentalServiceFailure) as error:
                await client.read_segment_analysis(
                    request.model_copy(update={"result_id": "f" * 64}),
                    principal=principal,
                    correlation_id="segment-contract",
                    deadline_at=datetime.now(UTC) + timedelta(seconds=30),
                )
            assert error.value.code == "SEGMENT_READ_BINDING_MISMATCH"
        finally:
            await client.aclose()

    asyncio.run(verify())
