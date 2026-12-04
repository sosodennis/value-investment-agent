from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid5

from pydantic import ValidationError

from src.agents.fundamental.application.fundamental_service_port import (
    FundamentalServiceClient,
    FundamentalServiceFailure,
)
from src.agents.fundamental.application.statement_reader_contracts import (
    StatementArtifactResponseV2,
    StatementCatalogV2,
    StatementExistingThreadIntentV2,
    StatementHealthPublicationV1,
    StatementPeerPublicationV1,
    StatementReadIntentV2,
    StatementSavedArtifactIntentV2,
    StatementSegmentPublicationV1,
)
from src.artifacts.public import (
    ArtifactReference,
    ArtifactService,
)
from src.shared.artifacts.annual_statement_contracts import (
    AnnualStatementsReadRequestV1,
)
from src.shared.artifacts.artifact_data_models import FinancialReportsArtifactData
from src.shared.artifacts.fiscal_statement_contracts import (
    FiscalReadRequestV2,
    fiscal_digest,
)
from src.shared.artifacts.health_metric_contracts import HealthReadRequestV1
from src.shared.artifacts.peer_comparison_contracts import PeerReadRequestV1
from src.shared.artifacts.segment_analysis_contracts import SegmentReadRequestV1
from src.shared.artifacts.statement_read_artifact import (
    FailedHealthAttachmentV1,
    FailedPeerAttachmentV1,
    FailedSegmentAttachmentV1,
    HealthAttachmentV1,
    MissingHealthAttachmentV1,
    MissingPeerAttachmentV1,
    MissingSegmentAttachmentV1,
    PeerAttachmentV1,
    PublishedHealthAttachmentV1,
    PublishedPeerAttachmentV1,
    PublishedSegmentAttachmentV1,
    SegmentAttachmentV1,
    StatementEditionV2,
    StatementFrequency,
    StatementReadArtifactV3,
)
from src.shared.internal_services import InternalPrincipal


class StatementReaderService:
    def __init__(
        self,
        *,
        client: FundamentalServiceClient,
        artifacts: ArtifactService,
        editions: tuple[StatementEditionV2, ...],
        owns_thread: Callable[[str, str, str], Awaitable[bool]],
        claim_thread: Callable[[str, str, str], Awaitable[bool]],
        health_publications: tuple[StatementHealthPublicationV1, ...] = (),
        segment_publications: tuple[StatementSegmentPublicationV1, ...] = (),
        peer_publications: tuple[StatementPeerPublicationV1, ...] = (),
    ) -> None:
        if len({item.edition_id for item in editions}) != len(editions):
            raise ValueError("Statement edition selectors must be unique")
        self._editions = {item.edition_id: item for item in editions}
        self._client = client
        self._peer_publications = {
            (
                entry.organization_id,
                fiscal_digest(entry.publication.binding),
            ): entry.publication
            for entry in peer_publications
        }
        if len(self._peer_publications) != len(peer_publications):
            raise ValueError(
                "Peer publication bindings must be unique per organization"
            )
        self._artifacts = artifacts
        self._owns_thread = owns_thread
        self._claim_thread = claim_thread
        self._health_publications = {
            (
                entry.organization_id,
                fiscal_digest(entry.publication.binding),
            ): entry.publication
            for entry in health_publications
        }
        if len(self._health_publications) != len(health_publications):
            raise ValueError(
                "Health publication bindings must be unique per organization"
            )
        self._segment_publications = {
            (
                entry.organization_id,
                fiscal_digest(entry.publication.binding),
            ): entry.publication
            for entry in segment_publications
        }
        if len(self._segment_publications) != len(segment_publications):
            raise ValueError(
                "Segment publication bindings must be unique per organization"
            )

    def catalog(self) -> StatementCatalogV2:
        return StatementCatalogV2(entries=tuple(self._editions.values()))

    @staticmethod
    def _require_frequency(
        edition: StatementEditionV2, frequency: StatementFrequency
    ) -> None:
        if frequency not in edition.frequencies:
            raise FundamentalServiceFailure(
                "STATEMENT_FREQUENCY_UNAVAILABLE",
                "This frequency has no published result in the selected edition",
                retryable=False,
                status_code=422,
            )

    async def read(
        self,
        intent: StatementReadIntentV2,
        *,
        principal: InternalPrincipal,
        correlation_id: str,
        deadline_at: datetime,
    ) -> StatementArtifactResponseV2:
        if isinstance(intent, StatementSavedArtifactIntentV2):
            thread_id = intent.thread_id
            previous = await self._saved_selection(intent, principal)
            edition = previous.edition
            self._require_frequency(edition, intent.frequency)
            health_publications = previous.health_publications
            segment_publication = previous.segment_publication
            peer_publication = previous.peer_publication
        else:
            selected = self._editions.get(intent.edition_id)
            if selected is None:
                raise FundamentalServiceFailure(
                    "STATEMENT_EDITION_NOT_FOUND",
                    "Statement edition not found",
                    retryable=False,
                    status_code=404,
                )
            edition = selected
            self._require_frequency(edition, intent.frequency)
            peer_candidates = [
                publication
                for (organization, _), publication in self._peer_publications.items()
                if organization == principal.organization_id
                and publication.binding.scope == edition.scope
                and publication.binding.cutoff_at == edition.cutoff_at
                and publication.binding.manifest_digest
                == edition.annual_manifest_digest
            ]
            if len(peer_candidates) > 1:
                raise FundamentalServiceFailure(
                    "PEER_PUBLICATION_AMBIGUOUS",
                    "Edition has conflicting peer publications",
                    retryable=False,
                    status_code=503,
                )
            peer_publication = peer_candidates[0] if peer_candidates else None
            candidates = [
                entry
                for (organization, _), entry in self._segment_publications.items()
                if organization == principal.organization_id
                and entry.binding.scope == edition.scope
                and entry.binding.cutoff_at == edition.cutoff_at
                and entry.binding.manifest_digest == edition.annual_manifest_digest
            ]
            if len(candidates) > 1:
                raise FundamentalServiceFailure(
                    "SEGMENT_PUBLICATION_AMBIGUOUS",
                    "The edition has conflicting segment publications",
                    retryable=False,
                    status_code=503,
                )
            segment_publication = candidates[0] if candidates else None
            health_publications = tuple(
                entry
                for (organization, _), entry in self._health_publications.items()
                if organization == principal.organization_id
                and entry.binding.scope == edition.scope
                and entry.binding.cutoff_at == edition.cutoff_at
                and entry.binding.manifest_digest
                == (
                    edition.annual_manifest_digest
                    if entry.binding.frequency == "annual"
                    else edition.fiscal_manifest_digest
                )
            )
            if isinstance(intent, StatementExistingThreadIntentV2):
                thread_id = intent.thread_id
                check = self._owns_thread
            else:
                identity = json.dumps(
                    [
                        "statement-thread-v2",
                        principal.subject_id,
                        principal.organization_id,
                        str(intent.creation_id),
                    ],
                    separators=(",", ":"),
                )
                thread_id = f"thread_{uuid5(NAMESPACE_URL, identity)}"
                check = self._claim_thread
            if not principal.organization_id or not await check(
                principal.subject_id, thread_id, principal.organization_id
            ):
                raise FundamentalServiceFailure(
                    "THREAD_NOT_FOUND",
                    "Thread not found",
                    retryable=False,
                    status_code=404,
                )
        if intent.frequency == "annual":
            annual = await self._client.read_annual_statements(
                AnnualStatementsReadRequestV1(
                    data_release_manifest_digest=edition.annual_manifest_digest,
                    cutoff_at=edition.cutoff_at,
                ),
                principal=principal,
                correlation_id=correlation_id,
                deadline_at=deadline_at,
            )
            try:
                saved = StatementReadArtifactV3.from_annual(
                    edition=edition, response=annual
                )
            except ValidationError as error:
                raise FundamentalServiceFailure(
                    "STATEMENT_READ_BINDING_MISMATCH",
                    "Annual statement scope differs from edition",
                    retryable=False,
                    status_code=502,
                ) from error
        else:
            assert edition.fiscal_manifest_digest is not None
            request = FiscalReadRequestV2(
                manifest_digest=edition.fiscal_manifest_digest,
                scope=edition.scope,
                cutoff_at=edition.cutoff_at,
                frequency=intent.frequency,
            )
            result = await self._client.read_fiscal_statements(
                request,
                principal=principal,
                correlation_id=correlation_id,
                deadline_at=deadline_at,
            )
            try:
                saved = StatementReadArtifactV3.from_fiscal(
                    edition=edition, request=request, result=result
                )
            except ValidationError as error:
                raise FundamentalServiceFailure(
                    "STATEMENT_READ_BINDING_MISMATCH",
                    "Fiscal statements differ from edition request",
                    retryable=False,
                    status_code=502,
                ) from error
        health = await self._read_health(
            saved,
            health_publications=health_publications,
            principal=principal,
            correlation_id=correlation_id,
            deadline_at=deadline_at,
        )
        saved = StatementReadArtifactV3(
            edition=saved.edition,
            read=saved.read,
            health=health,
            health_publications=health_publications,
            segments=await self._read_segments(
                saved,
                publication=segment_publication,
                principal=principal,
                correlation_id=correlation_id,
                deadline_at=deadline_at,
            ),
            segment_publication=segment_publication,
            peers=await self._read_peers(
                saved,
                publication=peer_publication,
                principal=principal,
                correlation_id=correlation_id,
                deadline_at=deadline_at,
            ),
            peer_publication=peer_publication,
        )
        payload = FinancialReportsArtifactData(
            statement_read=saved, model_type="statement_read", status="done"
        )
        artifact_id = await self._artifacts.save_thread_artifact(
            data=payload.model_dump(mode="json"),
            artifact_type="financial_reports",
            produced_by="fundamental_analysis",
            thread_id=thread_id,
        )
        return StatementArtifactResponseV2(
            edition_id=saved.edition.edition_id,
            frequency=saved.frequency,
            thread_id=thread_id,
            reference=ArtifactReference(
                artifact_id=artifact_id,
                download_url=f"/api/v1/artifacts/{artifact_id}?thread_id={quote(thread_id, safe='')}",
                type="financial_reports",
            ),
        )

    async def _read_peers(
        self,
        saved: StatementReadArtifactV3,
        *,
        publication: PeerReadRequestV1 | None,
        principal: InternalPrincipal,
        correlation_id: str,
        deadline_at: datetime,
    ) -> PeerAttachmentV1:
        if publication is None or saved.read.kind != "annual":
            return MissingPeerAttachmentV1()
        if publication.binding != saved.health_binding:
            return FailedPeerAttachmentV1(
                code="PEER_READ_BINDING_MISMATCH",
                message="Peer comparison differs from the selected statements.",
                retryable=False,
            )
        peer_deadline = min(
            deadline_at - timedelta(seconds=2),
            datetime.now(UTC) + timedelta(seconds=10),
        )
        remaining = (peer_deadline - datetime.now(UTC)).total_seconds()
        if remaining <= 0:
            return FailedPeerAttachmentV1(
                code="PEER_READ_DEADLINE_EXCEEDED",
                message="Peer comparison read budget expired.",
                retryable=True,
            )
        try:
            async with asyncio.timeout(remaining):
                result = await self._client.read_peer_comparison(
                    publication,
                    principal=principal,
                    correlation_id=correlation_id,
                    deadline_at=peer_deadline,
                )
            if (
                result.binding != publication.binding
                or result.result_id != publication.result_id
                or result.cohort.cohort_id != publication.cohort_id
            ):
                return FailedPeerAttachmentV1(
                    code="PEER_READ_BINDING_MISMATCH",
                    message="Peer comparison differs from the pinned publication.",
                    retryable=False,
                )
            return PublishedPeerAttachmentV1(result=result)
        except TimeoutError:
            return FailedPeerAttachmentV1(
                code="PEER_READ_DEADLINE_EXCEEDED",
                message="Peer comparison timed out. Statements remain available.",
                retryable=True,
            )
        except FundamentalServiceFailure as error:
            return FailedPeerAttachmentV1(
                code=error.code,
                message="Published peer comparison could not be read.",
                retryable=error.retryable,
            )

    async def _read_health(
        self,
        saved: StatementReadArtifactV3,
        *,
        health_publications: tuple[HealthReadRequestV1, ...],
        principal: InternalPrincipal,
        correlation_id: str,
        deadline_at: datetime,
    ) -> HealthAttachmentV1:
        publication = next(
            (
                item
                for item in health_publications
                if item.binding == saved.health_binding
            ),
            None,
        )
        if publication is None:
            return MissingHealthAttachmentV1()
        # Optional diagnostics leave time to persist the successful statements.
        health_deadline = min(
            deadline_at - timedelta(seconds=2),
            datetime.now(UTC) + timedelta(seconds=10),
        )
        remaining = (health_deadline - datetime.now(UTC)).total_seconds()
        if remaining <= 0:
            return FailedHealthAttachmentV1(
                code="HEALTH_READ_DEADLINE_EXCEEDED",
                message="The health read budget expired. Published statements remain available.",
                retryable=True,
            )
        try:
            async with asyncio.timeout(remaining):
                result = await self._client.read_health_metrics(
                    publication,
                    principal=principal,
                    correlation_id=correlation_id,
                    deadline_at=health_deadline,
                )
            if (
                result.result_id != publication.result_id
                or result.binding != saved.health_binding
            ):
                return FailedHealthAttachmentV1(
                    code="HEALTH_READ_BINDING_MISMATCH",
                    message="Published health metrics differ from the selected statements.",
                    retryable=False,
                )
            return PublishedHealthAttachmentV1(result=result)
        except TimeoutError:
            return FailedHealthAttachmentV1(
                code="HEALTH_READ_DEADLINE_EXCEEDED",
                message="The health read timed out. Published statements remain available.",
                retryable=True,
            )
        except FundamentalServiceFailure as error:
            return FailedHealthAttachmentV1(
                code=error.code,
                message="Published health metrics could not be read.",
                retryable=error.retryable,
            )

    async def _read_segments(
        self,
        saved: StatementReadArtifactV3,
        *,
        publication: SegmentReadRequestV1 | None,
        principal: InternalPrincipal,
        correlation_id: str,
        deadline_at: datetime,
    ) -> SegmentAttachmentV1:
        if publication is None or saved.segment_binding is None:
            return MissingSegmentAttachmentV1()
        if publication.binding != saved.segment_binding:
            return FailedSegmentAttachmentV1(
                code="SEGMENT_READ_BINDING_MISMATCH",
                message="Published segment analysis differs from the selected annual statements.",
                retryable=False,
            )
        segment_deadline = min(
            deadline_at - timedelta(seconds=2),
            datetime.now(UTC) + timedelta(seconds=10),
        )
        remaining = (segment_deadline - datetime.now(UTC)).total_seconds()
        if remaining <= 0:
            return FailedSegmentAttachmentV1(
                code="SEGMENT_READ_DEADLINE_EXCEEDED",
                message="Segment read budget expired. Statements remain available.",
                retryable=True,
            )
        try:
            async with asyncio.timeout(remaining):
                result = await self._client.read_segment_analysis(
                    publication,
                    principal=principal,
                    correlation_id=correlation_id,
                    deadline_at=segment_deadline,
                )
            if (
                result.result_id != publication.result_id
                or result.binding != saved.segment_binding
            ):
                return FailedSegmentAttachmentV1(
                    code="SEGMENT_READ_BINDING_MISMATCH",
                    message="Published segment analysis differs from the selected statement binding.",
                    retryable=False,
                )
            return PublishedSegmentAttachmentV1(result=result)
        except TimeoutError:
            return FailedSegmentAttachmentV1(
                code="SEGMENT_READ_DEADLINE_EXCEEDED",
                message="Segment read timed out. Statements remain available.",
                retryable=True,
            )
        except FundamentalServiceFailure as error:
            return FailedSegmentAttachmentV1(
                code=error.code,
                message="Published segment analysis could not be read.",
                retryable=error.retryable,
            )

    async def _saved_selection(
        self, intent: StatementSavedArtifactIntentV2, principal: InternalPrincipal
    ) -> StatementReadArtifactV3:
        if not principal.organization_id or not await self._owns_thread(
            principal.subject_id, intent.thread_id, principal.organization_id
        ):
            raise FundamentalServiceFailure(
                "THREAD_NOT_FOUND", "Thread not found", retryable=False, status_code=404
            )
        if (
            await self._artifacts.get_artifact_thread_id(intent.artifact_id)
            != intent.thread_id
            or not await self._artifacts.belongs_to_organization(
                thread_id=intent.thread_id, organization_id=principal.organization_id
            )
            or await self._artifacts.is_agent_output_reference(
                artifact_id=intent.artifact_id, thread_id=intent.thread_id
            )
            or await self._artifacts.is_referenced_artifact_reference(
                artifact_id=intent.artifact_id, thread_id=intent.thread_id
            )
        ):
            raise FundamentalServiceFailure(
                "ARTIFACT_NOT_FOUND",
                "Artifact not found",
                retryable=False,
                status_code=404,
            )
        envelope = await self._artifacts.get_artifact_envelope(intent.artifact_id)
        if (
            envelope is None
            or envelope.kind != "financial_reports"
            or envelope.version != "v1"
            or envelope.produced_by != "fundamental_analysis"
        ):
            raise self._selection_unavailable()
        try:
            payload = FinancialReportsArtifactData.model_validate(envelope.data)
        except ValidationError as error:
            raise self._selection_unavailable() from error
        if payload.statement_read is None:
            raise self._selection_unavailable()
        return payload.statement_read

    @staticmethod
    def _selection_unavailable() -> FundamentalServiceFailure:
        return FundamentalServiceFailure(
            "STATEMENT_SAVED_SELECTION_UNAVAILABLE",
            "Saved statement selection is unavailable",
            retryable=False,
            status_code=404,
        )
