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
    StatementSegmentPublicationV1,
)
from src.artifacts.public import ArtifactService
from src.shared.artifacts.annual_statement_contracts import (
    AnnualStatementsReadResponseV1,
)
from src.shared.artifacts.artifact_data_models import FinancialReportsArtifactData
from src.shared.artifacts.segment_analysis_contracts import (
    SegmentAnalysisV1,
    SegmentReadRequestV1,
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

FIXTURES = Path(__file__).resolve().parents[4] / "contracts/fixtures"


def setup(case: str = "aapl-historical"):
    wire = json.loads(
        gzip.decompress((FIXTURES / f"segment-analysis/{case}.json.gz").read_bytes())
    )
    prior = json.loads(
        gzip.decompress((FIXTURES / wire["statement_fixture"]).read_bytes())
    )
    result = SegmentAnalysisV1.model_validate(wire["segments"])
    statements = AnnualStatementsReadResponseV1.model_validate(prior["statements"])
    binding = result.binding
    edition = StatementEditionV2(
        edition_id="aapl-historical",
        label=case,
        company_name=case,
        ticker=binding.scope.security_id,
        scope=binding.scope,
        cutoff_at=binding.cutoff_at,
        annual_manifest_digest=binding.manifest_digest,
        fiscal_manifest_digest="f" * 64,
    )
    publication = StatementSegmentPublicationV1(
        organization_id="org-1",
        publication=SegmentReadRequestV1(result_id=result.result_id, binding=binding),
    )
    client = SimpleNamespace(
        read_annual_statements=AsyncMock(return_value=statements),
        read_segment_analysis=AsyncMock(return_value=result),
    )
    repo = Repository()

    def reader(entries=(publication,), allowed=True):
        return StatementReaderService(
            client=client,
            artifacts=ArtifactService(repo),
            editions=(edition,),
            segment_publications=entries,
            owns_thread=AsyncMock(return_value=allowed),
            claim_thread=AsyncMock(return_value=allowed),
        )

    return reader, client, repo, result, edition, publication


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["aapl-historical", "msft-historical"])
async def test_exact_source_publication_is_saved_without_financial_recalculation(case):
    factory, client, repo, result, _, publication = setup(case)
    response = await factory().read(
        intent("annual"),
        principal=principal(),
        correlation_id="segments",
        deadline_at=limit(),
    )
    envelope = await ArtifactService(repo).get_artifact_envelope(
        response.reference.artifact_id
    )
    saved = FinancialReportsArtifactData.model_validate(envelope.data).statement_read
    assert saved.segments.kind == "published"
    assert saved.segments.result == result
    assert saved.segment_publication == publication.publication
    assert saved.segment_binding == result.binding
    assert client.read_segment_analysis.await_args.args[0] == publication.publication
    client.read_segment_analysis.side_effect = AssertionError(
        "saved artifact reads must not call service"
    )
    again = await ArtifactService(repo).get_artifact_envelope(
        response.reference.artifact_id
    )
    assert again == envelope


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["missing", "corrupt", "withdrawn", "timeout"])
async def test_segment_failure_does_not_hide_successful_statements(failure):
    factory, client, repo, _, _, _ = setup()
    client.read_segment_analysis.side_effect = (
        TimeoutError()
        if failure == "timeout"
        else FundamentalServiceFailure(
            "SEGMENT_" + failure.upper(), failure, retryable=False, status_code=404
        )
    )
    response = await factory().read(
        intent("annual"),
        principal=principal(),
        correlation_id="segments",
        deadline_at=limit(),
    )
    envelope = await ArtifactService(repo).get_artifact_envelope(
        response.reference.artifact_id
    )
    saved = FinancialReportsArtifactData.model_validate(envelope.data).statement_read
    assert saved.read.kind == "annual"
    assert saved.segments.kind == "failed"


@pytest.mark.asyncio
async def test_other_organization_cannot_select_segment_publication():
    factory, client, repo, _, _, publication = setup()
    publication = publication.model_copy(update={"organization_id": "other-org"})
    response = await factory((publication,)).read(
        intent("annual"),
        principal=principal(),
        correlation_id="segments",
        deadline_at=limit(),
    )
    saved = FinancialReportsArtifactData.model_validate(
        (
            await ArtifactService(repo).get_artifact_envelope(
                response.reference.artifact_id
            )
        ).data
    ).statement_read
    assert saved.segments.kind == "not_published"
    client.read_segment_analysis.assert_not_awaited()


def test_corrupt_or_detached_segment_result_is_rejected_at_saved_boundary():
    _, _, _, result, edition, publication = setup()
    statements = setup()[1].read_annual_statements.return_value
    saved = StatementReadArtifactV3.from_annual(edition=edition, response=statements)
    payload = saved.model_dump(mode="json")
    payload["segments"] = {
        "kind": "published",
        "result": result.model_dump(mode="json"),
    }
    payload["segment_publication"] = publication.publication.model_dump(mode="json")
    StatementReadArtifactV3.model_validate(payload)
    payload["segments"]["result"]["facts"][0]["value"] = "42"
    with pytest.raises(ValidationError):
        StatementReadArtifactV3.model_validate(payload)
