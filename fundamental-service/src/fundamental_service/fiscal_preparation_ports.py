from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Literal, Protocol

from .data_releases import ArtifactRefV1
from .fiscal_admission_history import FiscalHistoryHeadV1
from .fiscal_candidate_contracts import (
    FiscalCandidateClassificationBindingV1,
    FiscalCandidateContentV2,
    FiscalCandidateSourceValidationBindingV1,
    FiscalPrepareCandidateCommandV2,
    FiscalPreparedCorrectnessV1,
    FiscalSourceDocumentObservation,
    FiscalStatementCandidateV3,
    VerifiedFiscalActivity,
    VerifiedFiscalCandidateSource,
    _TrustedCandidateCorrectness,
)
from .fiscal_source_closure import (
    FiscalArtifactRead,
    FiscalArtifactReadSet,
    FiscalClosureReadBudget,
    FiscalSourceContentReadSet,
)
from .fiscal_statement_contracts import FiscalProjectionResultV1
from .fiscal_validation_contracts import FiscalValidationPinV1
from .replay import ArtifactPublicationV1, ArtifactRecordV1


@dataclass(frozen=True)
class CurrentFiscalCandidate:
    reference: ArtifactRefV1
    candidate: FiscalStatementCandidateV3
    projection: FiscalProjectionResultV1
    preparation: VerifiedFiscalActivity
    source_evidence: tuple[VerifiedFiscalCandidateSource, ...]
    candidate_publication: ArtifactPublicationV1
    consumed_metadata: tuple[ArtifactRecordV1, ...]
    history_heads: tuple[FiscalHistoryHeadV1, ...]
    observed_at: datetime
    source_documents: tuple[FiscalSourceDocumentObservation, ...]
    artifact_readset: FiscalArtifactReadSet
    content_readsets: tuple[FiscalSourceContentReadSet, ...]

    @property
    def content(self) -> FiscalCandidateContentV2:
        return self.candidate.body.content


@dataclass(frozen=True)
class FiscalCandidateMaterialization:
    content: FiscalCandidateContentV2
    projection: FiscalProjectionResultV1
    consumed_metadata: tuple[ArtifactRecordV1, ...]
    source_evidence: tuple[VerifiedFiscalCandidateSource, ...]
    source_documents: tuple[FiscalSourceDocumentObservation, ...]
    correctness: FiscalPreparedCorrectnessV1
    artifact_readset: FiscalArtifactReadSet
    content_readsets: tuple[FiscalSourceContentReadSet, ...]


@dataclass(frozen=True)
class _ActualDerivationInput:
    owner: FiscalMaterializationRead
    reader: FiscalArtifactRead
    image: FiscalCandidateMaterialization
    artifact_readset: FiscalArtifactReadSet
    content_readsets: tuple[FiscalSourceContentReadSet, ...]


class FiscalCandidateRead(Protocol):
    def current(self) -> CurrentFiscalCandidate: ...


class FiscalCandidateReadOperation(Protocol):
    def __enter__(self) -> FiscalCandidateRead: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]: ...

    @property
    def completed(self) -> CurrentFiscalCandidate: ...


class FiscalDisplayCandidateRead(Protocol):
    def sample(self) -> CurrentFiscalCandidate: ...

    def finish(self) -> CurrentFiscalCandidate: ...

    def abort(self, error: BaseException) -> None: ...


class FiscalReleaseCandidateRead(Protocol):
    def current(self) -> CurrentFiscalCandidate: ...

    def complete(self) -> CurrentFiscalCandidate: ...

    def abort(self, error: BaseException) -> None: ...


class FiscalCandidateReaderPort(Protocol):
    def current_configuration_digest(self) -> str: ...

    def replay_candidate(
        self, reference: ArtifactRefV1, *, deadline_at: datetime
    ) -> CurrentFiscalCandidate: ...

    def open_candidate(
        self, reference: ArtifactRefV1, *, deadline_at: datetime
    ) -> FiscalCandidateReadOperation: ...

    def _open_release_candidate(
        self,
        reference: ArtifactRefV1,
        *,
        deadline_at: datetime,
        budget: FiscalClosureReadBudget,
    ) -> FiscalReleaseCandidateRead: ...

    def _open_display_candidate(
        self, reference: ArtifactRefV1, *, deadline_at: datetime
    ) -> FiscalDisplayCandidateRead: ...


class FiscalCandidatePreparationPort(FiscalCandidateReaderPort, Protocol):
    def prepare(
        self, command: FiscalPrepareCandidateCommandV2, *, deadline_at: datetime
    ) -> CurrentFiscalCandidate: ...

    def verify_candidate(
        self, reference: ArtifactRefV1, *, deadline_at: datetime
    ) -> CurrentFiscalCandidate: ...


class FiscalMaterializationRead(Protocol):
    @property
    def owner(self) -> object: ...

    @property
    def deadline_at(self) -> datetime: ...

    def current(self) -> FiscalCandidateMaterialization: ...

    def _actual_derivation_input(self) -> _ActualDerivationInput: ...

    def _require_actual_input(self, baseline: _ActualDerivationInput) -> None: ...


class FiscalCurrentMaterializationRead(FiscalMaterializationRead, Protocol):
    def _bind_actual_input(self, baseline: _ActualDerivationInput) -> None: ...


class FiscalCandidateMaterializer(Protocol):
    @property
    def pin(self) -> FiscalValidationPinV1: ...

    def closure_contract_digest(self) -> str: ...

    def _open_materialization(
        self,
        discovery_ref: ArtifactRefV1,
        *,
        security_id: str | None,
        classification_bindings: tuple[FiscalCandidateClassificationBindingV1, ...],
        deadline_at: datetime,
        publish: bool,
        retained_mapping_refs: tuple[ArtifactRefV1, ...] = (),
        source_validation_bindings: tuple[
            FiscalCandidateSourceValidationBindingV1, ...
        ] = (),
    ) -> AbstractContextManager[FiscalMaterializationRead]: ...

    def _open_current_materialization(
        self, trusted: _TrustedCandidateCorrectness, *, deadline_at: datetime
    ) -> AbstractContextManager[FiscalMaterializationRead]: ...

    def _derive_current_materialization(
        self, content: FiscalCandidateContentV2, *, deadline_at: datetime
    ) -> AbstractContextManager[FiscalCurrentMaterializationRead]: ...
