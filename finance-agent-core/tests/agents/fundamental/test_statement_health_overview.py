from __future__ import annotations

import gzip
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from src.agents.fundamental.application.fundamental_service_port import (
    FundamentalServiceFailure,
)
from src.agents.fundamental.application.statement_reader import StatementReaderService
from src.agents.fundamental.application.statement_reader_contracts import (
    StatementHealthPublicationV1,
    StatementSavedArtifactIntentV2,
)
from src.artifacts.public import ArtifactService
from src.shared.artifacts.annual_statement_contracts import (
    AnnualStatementsReadResponseV1,
)
from src.shared.artifacts.artifact_data_models import FinancialReportsArtifactData
from src.shared.artifacts.fiscal_statement_contracts import FiscalReadResultV2
from src.shared.artifacts.health_metric_contracts import (
    HealthMetricsV1,
    HealthReadRequestV1,
)
from src.shared.artifacts.statement_read_artifact import (
    StatementEditionV2,
    StatementReadArtifactV3,
)
from tests.agents.fundamental.test_statement_reader_v2 import (
    Repository,
    intent,
    limit,
    principal,
)

FIXTURES = Path(__file__).resolve().parents[4] / "contracts/fixtures/health-overview"
CASES = tuple(
    path.stem.removesuffix(".json") for path in sorted(FIXTURES.glob("*.json.gz"))
) + tuple(
    "reviewed-originals/" + path.stem.removesuffix(".json")
    for path in sorted((FIXTURES / "reviewed-originals").glob("*.json.gz"))
)


def setup(case: str):
    wire = json.loads(gzip.decompress((FIXTURES / f"{case}.json.gz").read_bytes()))
    health = HealthMetricsV1.model_validate(wire["health"])
    binding = health.binding
    annual = binding.frequency == "annual"
    statements = (
        AnnualStatementsReadResponseV1.model_validate(wire["statements"])
        if annual
        else FiscalReadResultV2.model_validate(wire["statements"])
    )
    edition = StatementEditionV2(
        edition_id="aapl-historical",
        label=case,
        company_name=case,
        ticker=binding.scope.security_id,
        scope=binding.scope,
        cutoff_at=binding.cutoff_at,
        annual_manifest_digest=binding.manifest_digest if annual else "a" * 64,
        fiscal_manifest_digest=binding.manifest_digest if not annual else "b" * 64,
    )
    publication = StatementHealthPublicationV1(
        organization_id="org-1",
        publication=HealthReadRequestV1(result_id=health.result_id, binding=binding),
    )
    client = SimpleNamespace(
        read_annual_statements=AsyncMock(return_value=statements),
        read_fiscal_statements=AsyncMock(return_value=statements),
        read_health_metrics=AsyncMock(return_value=health),
    )
    repo = Repository()

    def reader(entries=(publication,), allowed=True):
        return StatementReaderService(
            client=client,
            artifacts=ArtifactService(repo),
            editions=(edition,),
            health_publications=entries,
            owns_thread=AsyncMock(return_value=allowed),
            claim_thread=AsyncMock(return_value=allowed),
        )

    return reader, client, repo, health, edition, publication


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES)
async def test_real_published_statements_and_health_save_with_exact_bindings_and_decimal_ledger(
    case,
):
    factory, client, repo, health, _, _ = setup(case)
    reader = factory()
    response = await reader.read(
        intent(health.binding.frequency),
        principal=principal(),
        correlation_id="health",
        deadline_at=limit(),
    )
    again = await reader.read(
        intent(health.binding.frequency),
        principal=principal(),
        correlation_id="health",
        deadline_at=limit(),
    )
    assert again == response
    assert len(repo.records) == 1
    envelope = await ArtifactService(repo).get_artifact_envelope(
        response.reference.artifact_id
    )
    saved = FinancialReportsArtifactData.model_validate(envelope.data).statement_read
    assert saved.health.kind == "published"
    assert saved.health.result.model_dump(mode="json") == health.model_dump(mode="json")
    assert saved.health_binding == health.binding
    assert saved.health_publications[0].result_id == health.result_id
    assert client.read_health_metrics.await_args.args[0].binding == health.binding


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["missing", "corrupt", "withdrawn", "timeout"])
async def test_optional_health_failure_preserves_successful_statements(failure):
    factory, client, repo, health, _, _ = setup("aapl-historical-annual")
    client.read_health_metrics.side_effect = (
        TimeoutError()
        if failure == "timeout"
        else FundamentalServiceFailure(
            f"HEALTH_{failure.upper()}", failure, retryable=False, status_code=404
        )
    )
    response = await factory().read(
        intent("annual"),
        principal=principal(),
        correlation_id="health",
        deadline_at=limit(),
    )
    saved = FinancialReportsArtifactData.model_validate(
        repo.records[response.reference.artifact_id].envelope.data
    ).statement_read
    assert saved.health.kind == "failed"
    assert (
        saved.read.response.statements.statement_id
        == health.binding.source_result_digest
    )
    assert saved.health.code == (
        "HEALTH_READ_DEADLINE_EXCEEDED"
        if failure == "timeout"
        else f"HEALTH_{failure.upper()}"
    )


@pytest.mark.asyncio
async def test_wrong_organization_has_no_health_lookup_and_ownership_denial_precedes_all_reads():
    factory, client, repo, health, _, publication = setup("aapl-historical-annual")
    foreign = publication.model_copy(update={"organization_id": "other-org"})
    response = await factory((foreign,)).read(
        intent("annual"),
        principal=principal(),
        correlation_id="health",
        deadline_at=limit(),
    )
    saved = FinancialReportsArtifactData.model_validate(
        repo.records[response.reference.artifact_id].envelope.data
    ).statement_read
    assert saved.health.kind == "not_published"
    client.read_health_metrics.assert_not_awaited()
    client.read_annual_statements.reset_mock()
    with pytest.raises(FundamentalServiceFailure, match="Thread not found"):
        await factory(allowed=False).read(
            intent("annual"),
            principal=principal(),
            correlation_id="denied",
            deadline_at=limit(),
        )
    client.read_annual_statements.assert_not_awaited()


@pytest.mark.asyncio
async def test_saved_selection_pins_health_publications_across_configuration_change():
    factory, client, repo, health, _, _ = setup("msft-historical-annual")
    original = await factory().read(
        intent("annual"),
        principal=principal(),
        correlation_id="first",
        deadline_at=limit(),
    )
    restored = factory(entries=())
    saved_intent = StatementSavedArtifactIntentV2(
        contract_version="workspace.statement-reader.v2",
        kind="saved_artifact",
        thread_id=original.thread_id,
        artifact_id=original.reference.artifact_id,
        frequency="annual",
    )
    response = await restored.read(
        saved_intent, principal=principal(), correlation_id="saved", deadline_at=limit()
    )
    assert response.reference == original.reference
    assert client.read_health_metrics.await_count == 2


def test_cross_result_health_attachment_is_rejected_at_artifact_boundary():
    _, _, _, health, edition, _ = setup("msft-historical-annual")
    with pytest.raises(ValidationError, match="differs from its saved edition"):
        StatementReadArtifactV3.model_validate(
            {
                "edition": edition.model_dump(),
                "read": {
                    "kind": "annual",
                    "response": json.loads(
                        (FIXTURES.parent / "annual-statements.v1.json").read_text()
                    ),
                },
                "health": {"kind": "published", "result": health.model_dump()},
            }
        )
