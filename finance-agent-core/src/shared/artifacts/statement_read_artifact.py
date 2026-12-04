from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from src.shared.artifacts.annual_statement_contracts import (
    AnnualStatementsReadResponseV1,
    StatementScopeV1,
)
from src.shared.artifacts.fiscal_statement_contracts import (
    Digest,
    FiscalReadRequestV2,
    FiscalReadResultV2,
    fiscal_digest,
)
from src.shared.artifacts.health_metric_contracts import (
    HealthBindingV1,
    HealthMetricsV1,
    HealthReadRequestV1,
)
from src.shared.artifacts.peer_comparison_contracts import (
    PeerComparisonV1,
    PeerReadRequestV1,
)
from src.shared.artifacts.segment_analysis_contracts import (
    SegmentAnalysisV1,
    SegmentBindingV1,
    SegmentReadRequestV1,
)

StatementFrequency = Literal["annual", "quarter", "ttm"]


class StatementWorkspaceModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StatementEditionV2(StatementWorkspaceModel):
    edition_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
    label: str = Field(min_length=1)
    ticker: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9.-]+$")
    company_name: str = Field(min_length=1)
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    annual_manifest_digest: Digest
    fiscal_manifest_digest: Digest | None = None
    frequencies: (
        tuple[Literal["annual"]]
        | tuple[Literal["annual"], Literal["quarter"], Literal["ttm"]]
    ) = (
        "annual",
        "quarter",
        "ttm",
    )

    @model_validator(mode="after")
    def published_frequencies(self) -> StatementEditionV2:
        if (self.fiscal_manifest_digest is None) != (self.frequencies == ("annual",)):
            raise ValueError("statement frequencies differ from published manifests")
        return self


class AnnualSavedReadV2(StatementWorkspaceModel):
    kind: Literal["annual"] = "annual"
    response: AnnualStatementsReadResponseV1


class FiscalSavedReadV3(StatementWorkspaceModel):
    kind: Literal["fiscal"] = "fiscal"
    request: FiscalReadRequestV2
    result: FiscalReadResultV2
    result_digest: Digest

    @model_validator(mode="after")
    def exact_read(self) -> FiscalSavedReadV3:
        binding = self.result.binding
        if (
            binding.manifest_digest != self.request.manifest_digest
            or binding.scope != self.request.scope
            or binding.cutoff_at != self.request.cutoff_at
            or binding.columns.frequency != self.request.frequency
            or fiscal_digest(self.result) != self.result_digest
        ):
            raise ValueError("fiscal artifact differs from its exact read request")
        return self


SavedStatementReadV3 = Annotated[
    AnnualSavedReadV2 | FiscalSavedReadV3, Field(discriminator="kind")
]


class PublishedHealthAttachmentV1(StatementWorkspaceModel):
    kind: Literal["published"] = "published"
    result: HealthMetricsV1


class MissingHealthAttachmentV1(StatementWorkspaceModel):
    kind: Literal["not_published"] = "not_published"
    code: Literal["HEALTH_PUBLICATION_NOT_CONFIGURED"] = (
        "HEALTH_PUBLICATION_NOT_CONFIGURED"
    )


class FailedHealthAttachmentV1(StatementWorkspaceModel):
    kind: Literal["failed"] = "failed"
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    retryable: bool


HealthAttachmentV1 = Annotated[
    PublishedHealthAttachmentV1 | MissingHealthAttachmentV1 | FailedHealthAttachmentV1,
    Field(discriminator="kind"),
]


class PublishedSegmentAttachmentV1(StatementWorkspaceModel):
    kind: Literal["published"] = "published"
    result: SegmentAnalysisV1


class MissingSegmentAttachmentV1(StatementWorkspaceModel):
    kind: Literal["not_published"] = "not_published"
    code: Literal["SEGMENT_PUBLICATION_NOT_CONFIGURED"] = (
        "SEGMENT_PUBLICATION_NOT_CONFIGURED"
    )


class FailedSegmentAttachmentV1(StatementWorkspaceModel):
    kind: Literal["failed"] = "failed"
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    retryable: bool


SegmentAttachmentV1 = Annotated[
    PublishedSegmentAttachmentV1
    | MissingSegmentAttachmentV1
    | FailedSegmentAttachmentV1,
    Field(discriminator="kind"),
]


class PublishedPeerAttachmentV1(StatementWorkspaceModel):
    kind: Literal["published"] = "published"
    result: PeerComparisonV1


class MissingPeerAttachmentV1(StatementWorkspaceModel):
    kind: Literal["not_published"] = "not_published"
    code: Literal["PEER_PUBLICATION_NOT_CONFIGURED"] = "PEER_PUBLICATION_NOT_CONFIGURED"


class FailedPeerAttachmentV1(StatementWorkspaceModel):
    kind: Literal["failed"] = "failed"
    code: str
    message: str
    retryable: bool


PeerAttachmentV1 = Annotated[
    PublishedPeerAttachmentV1 | MissingPeerAttachmentV1 | FailedPeerAttachmentV1,
    Field(discriminator="kind"),
]


class StatementReadArtifactV3(StatementWorkspaceModel):
    contract_version: Literal["workspace.statement-read.v3"] = (
        "workspace.statement-read.v3"
    )
    edition: StatementEditionV2
    read: SavedStatementReadV3
    health: HealthAttachmentV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    health_publications: tuple[HealthReadRequestV1, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    segments: SegmentAttachmentV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    segment_publication: SegmentReadRequestV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    peers: PeerAttachmentV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    peer_publication: PeerReadRequestV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @classmethod
    def from_annual(
        cls, *, edition: StatementEditionV2, response: AnnualStatementsReadResponseV1
    ) -> StatementReadArtifactV3:
        return cls(edition=edition, read=AnnualSavedReadV2(response=response))

    @classmethod
    def from_fiscal(
        cls,
        *,
        edition: StatementEditionV2,
        request: FiscalReadRequestV2,
        result: FiscalReadResultV2,
    ) -> StatementReadArtifactV3:
        return cls(
            edition=edition,
            read=FiscalSavedReadV3(
                request=request, result=result, result_digest=fiscal_digest(result)
            ),
        )

    @model_validator(mode="after")
    def exact_selection(self) -> StatementReadArtifactV3:
        if self.peer_publication is not None:
            binding = self.peer_publication.binding
            if (
                binding.manifest_digest != self.edition.annual_manifest_digest
                or binding.scope != self.edition.scope
                or binding.cutoff_at != self.edition.cutoff_at
                or binding.frequency != "annual"
            ):
                raise ValueError("peer publication differs from its saved edition")
        if isinstance(self.peers, PublishedPeerAttachmentV1) and (
            self.peer_publication is None
            or self.read.kind != "annual"
            or self.peers.result.result_id != self.peer_publication.result_id
            or self.peers.result.binding != self.health_binding
            or self.peers.result.binding != self.peer_publication.binding
            or self.peers.result.cohort.cohort_id != self.peer_publication.cohort_id
        ):
            raise ValueError(
                "peer result differs from its pinned statement publication"
            )
        if isinstance(self.read, AnnualSavedReadV2):
            response = self.read.response
            matches = (
                response.data_release_manifest_digest
                == self.edition.annual_manifest_digest
                and response.statements.scope == self.edition.scope
                and response.statements.cutoff_at == self.edition.cutoff_at
            )
        else:
            request = self.read.request
            matches = (
                request.frequency in self.edition.frequencies
                and request.manifest_digest == self.edition.fiscal_manifest_digest
                and request.scope == self.edition.scope
                and request.cutoff_at == self.edition.cutoff_at
            )
        if not matches:
            raise ValueError("statement read differs from its saved edition")
        if self.segment_publication is not None:
            binding = self.segment_publication.binding
            if (
                binding.manifest_digest != self.edition.annual_manifest_digest
                or binding.scope != self.edition.scope
                or binding.cutoff_at != self.edition.cutoff_at
            ):
                raise ValueError("segment publication differs from its saved edition")
        if isinstance(self.segments, PublishedSegmentAttachmentV1):
            result = self.segments.result
            if (
                self.segment_binding is None
                or result.binding != self.segment_binding
                or self.segment_publication is None
                or result.result_id != self.segment_publication.result_id
                or result.binding != self.segment_publication.binding
            ):
                raise ValueError(
                    "segment result differs from its pinned statement publication"
                )
        if isinstance(self.health, PublishedHealthAttachmentV1):
            if self.health.result.binding != self.health_binding:
                raise ValueError("health publication differs from its saved statements")
        frequencies = [item.binding.frequency for item in self.health_publications]
        if len(frequencies) != len(set(frequencies)):
            raise ValueError("saved health publication frequencies must be unique")
        for publication in self.health_publications:
            binding = publication.binding
            manifest = (
                self.edition.annual_manifest_digest
                if binding.frequency == "annual"
                else self.edition.fiscal_manifest_digest
            )
            if (
                binding.scope != self.edition.scope
                or binding.cutoff_at != self.edition.cutoff_at
                or binding.manifest_digest != manifest
            ):
                raise ValueError("saved health publication differs from its edition")
        if (
            isinstance(self.health, PublishedHealthAttachmentV1)
            and self.health_publications
        ):
            if not any(
                item.result_id == self.health.result.result_id
                and item.binding == self.health.result.binding
                for item in self.health_publications
            ):
                raise ValueError(
                    "saved health result differs from its pinned publication"
                )
        return self

    @property
    def segment_binding(self) -> SegmentBindingV1 | None:
        if not isinstance(self.read, AnnualSavedReadV2):
            return None
        return SegmentBindingV1(
            manifest_digest=self.edition.annual_manifest_digest,
            source_result_digest=self.read.response.statements.statement_id,
            scope=self.edition.scope,
            cutoff_at=self.edition.cutoff_at,
        )

    @property
    def health_binding(self) -> HealthBindingV1:
        annual = isinstance(self.read, AnnualSavedReadV2)
        return HealthBindingV1(
            source_kind="annual_statement" if annual else "fiscal_statement",
            manifest_digest=self.edition.annual_manifest_digest
            if isinstance(self.read, AnnualSavedReadV2)
            else self.read.request.manifest_digest,
            source_result_digest=self.read.response.statements.statement_id
            if isinstance(self.read, AnnualSavedReadV2)
            else self.read.result_digest,
            scope=self.edition.scope,
            cutoff_at=self.edition.cutoff_at,
            frequency=self.frequency,
        )

    @property
    def frequency(self) -> StatementFrequency:
        return (
            "annual"
            if isinstance(self.read, AnnualSavedReadV2)
            else self.read.request.frequency
        )
