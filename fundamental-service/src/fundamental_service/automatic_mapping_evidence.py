"""Validate shared immutable source evidence within one mapping operation."""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager

from pydantic import Field, model_validator

from .arelle_parser import ArelleParseReportV1
from .artifact_evidence import retained_artifact_operation
from .contracts import IdentityV1, SecIntegrityEvidenceV1
from .data_releases import ArtifactRefV1, DataReleaseError, ReleaseModel
from .issuer_identity import IdentityResolutionError, validate_original_filing_identity
from .issuer_release_evidence import verify_original_bytes, verify_original_integrity
from .mapping_input_storage import MappingInputReader
from .mapping_input_identity import MappingInputDigests
from .original_issuer import OriginalIssuerEvidenceChecks, OriginalIssuerEvidenceV1
from .parser_action_evidence import require_parser_action_evidence
from .parser_action_identity import ParserBuildChecks
from .replay import ArtifactRecordV1
from .serialization import sha256_digest
from .taxonomy_evidence import TaxonomyArchiveChecks, require_original_taxonomy


class AutomaticMappingSourceV1(ReleaseModel):
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_id: str = Field(min_length=1)
    original: OriginalIssuerEvidenceV1
    integrity: SecIntegrityEvidenceV1
    evidence_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    security_identity: IdentityV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def evidence_is_canonical(self) -> AutomaticMappingSourceV1:
        ids = tuple(ref.artifact_id for ref in self.evidence_refs)
        if ids != tuple(sorted(set(ids))):
            raise ValueError("automatic mapping evidence must be ordered and unique")
        return self


class _MappingArtifactReadScope:
    """Pin checked immutable bytes; recheck metadata on every scoped read."""

    def __init__(
        self, reader: MappingInputReader, *, max_bytes: int, max_entries: int
    ) -> None:
        self.reader = reader
        self._max_bytes = max_bytes
        self._max_entries = max_entries
        self._size = 0
        self._retained: OrderedDict[str, tuple[ArtifactRecordV1, bytes]] = OrderedDict()

    def get(self, artifact_id: str) -> ArtifactRecordV1:
        return self.reader.get(artifact_id)

    def read(self, artifact_id: str) -> bytes:
        return self._read(artifact_id, self.reader)

    def _read(self, artifact_id: str, reader: MappingInputReader) -> bytes:
        record = reader.get(artifact_id)
        previous = self._retained.pop(artifact_id, None)
        if previous is not None:
            if previous[0] == record:
                self._retained[artifact_id] = previous
                return previous[1]
            self._size -= len(previous[1])
        raw = reader.read(artifact_id)
        if record.artifact_id != artifact_id or reader.get(artifact_id) != record:
            raise DataReleaseError(
                "MAPPING_SOURCE_ARTIFACT_CHANGED",
                "source bytes and metadata must identify one fixed artifact",
            )
        if hashlib.sha256(raw).hexdigest() != record.content_hash:
            # Keep the owning validator's existing corruption error and never reuse it.
            return raw
        if self._max_entries and len(raw) <= self._max_bytes:
            while self._retained and (
                self._size + len(raw) > self._max_bytes
                or len(self._retained) >= self._max_entries
            ):
                _, (_, removed) = self._retained.popitem(last=False)
                self._size -= len(removed)
            self._retained[artifact_id] = record, raw
            self._size += len(raw)
        return raw

    def retained_content_digest(self, raw: bytes) -> str | None:
        if type(raw) is bytes:
            for record, retained in self._retained.values():
                if retained is raw:
                    return record.content_hash
        return None

    @contextmanager
    def retained_read_operation(
        self, artifact_ids: tuple[str, ...]
    ) -> Iterator[MappingInputReader]:
        with retained_artifact_operation(self.reader, artifact_ids) as reader:
            view = _MappingArtifactReadView(self, reader)
            try:
                yield view
            finally:
                view.close()


class _MappingArtifactReadView:
    def __init__(
        self, scope: _MappingArtifactReadScope, reader: MappingInputReader
    ) -> None:
        self._scope = scope
        self._reader: MappingInputReader | None = reader

    def _current(self) -> MappingInputReader:
        if self._reader is None:
            raise RuntimeError("mapping artifact read operation has ended")
        return self._reader

    def get(self, artifact_id: str) -> ArtifactRecordV1:
        return self._current().get(artifact_id)

    def read(self, artifact_id: str) -> bytes:
        return self._scope._read(artifact_id, self._current())

    def close(self) -> None:
        self._reader = None


class AutomaticMappingEvidenceChecks:
    """Share source checks, never proposal decisions or cross-operation state."""

    def __init__(
        self,
        *,
        max_retained_bytes: int = 256 * 1024 * 1024,
        max_retained_artifacts: int = 128,
        max_retained_report_bytes: int = 64 * 1024 * 1024,
        max_retained_reports: int = 8,
        build_checks: ParserBuildChecks | None = None,
    ) -> None:
        if (
            min(
                max_retained_bytes,
                max_retained_artifacts,
                max_retained_report_bytes,
                max_retained_reports,
            )
            < 0
        ):
            raise ValueError("mapping evidence retention limits must be nonnegative")
        self._checked: dict[str, tuple[str, ...]] = {}
        self.originals = OriginalIssuerEvidenceChecks()
        self.builds = build_checks if build_checks is not None else ParserBuildChecks()
        self.taxonomies = TaxonomyArchiveChecks()
        self._max_retained_bytes = max_retained_bytes
        self._max_retained_artifacts = max_retained_artifacts
        self._reader: _MappingArtifactReadScope | None = None
        self._parser_checked: OrderedDict[
            str, tuple[tuple[str, ArtifactRecordV1], ...]
        ] = OrderedDict()
        self._max_parser_checks = max_retained_reports
        self.identities = MappingInputDigests(
            max_bytes=max_retained_report_bytes, max_reports=max_retained_reports
        )

    def report_replay_digest(self, report: ArelleParseReportV1) -> str:
        return self.identities.report_replay_digest(report)

    def require_parser_actions(
        self, request: AutomaticMappingSourceV1, *, artifacts: MappingInputReader
    ) -> None:
        key = sha256_digest(
            (
                self.identities.original_digest(request.original),
                request.source_revision,
                request.evidence_refs,
            )
        )
        previous = self._parser_checked.pop(key, None)
        if previous is None:
            previous = require_parser_action_evidence(
                request.original,
                artifacts=artifacts,
                delivery_revision=request.source_revision,
                evidence_refs=request.evidence_refs,
                original_checks=self.originals,
                build_checks=self.builds,
            )
        for identity, metadata in previous:
            if artifacts.get(identity) != metadata or metadata.status != "valid":
                raise DataReleaseError(
                    "PARSER_ACTION_EVIDENCE_INVALID", "action metadata changed"
                )
        self.builds.verify()
        if self._max_parser_checks:
            while len(self._parser_checked) >= self._max_parser_checks:
                self._parser_checked.popitem(last=False)
            self._parser_checked[key] = previous

    def _content_digest(self, raw: bytes) -> str:
        if self._reader is not None:
            retained = self._reader.retained_content_digest(raw)
            if retained is not None:
                return retained
        return hashlib.sha256(raw).hexdigest()

    def reader(self, artifacts: MappingInputReader) -> MappingInputReader:
        if self._reader is None:
            self._reader = _MappingArtifactReadScope(
                artifacts,
                max_bytes=self._max_retained_bytes,
                max_entries=self._max_retained_artifacts,
            )
        elif artifacts is not self._reader and artifacts is not self._reader.reader:
            raise ValueError(
                "one mapping evidence operation requires one artifact store"
            )
        return self._reader

    def assess(
        self, request: AutomaticMappingSourceV1, *, contents: dict[str, bytes]
    ) -> tuple[str, ...]:
        key = sha256_digest(
            (
                request.source_revision,
                request.evaluator_id,
                request.original.model_dump(mode="json", exclude={"report"}),
                self.identities.report_content_digest(request.original.report),
                request.integrity,
                request.evidence_refs,
                request.security_identity,
                tuple(
                    (name, self._content_digest(raw))
                    for name, raw in sorted(contents.items())
                ),
            )
        )
        if key not in self._checked:
            self._checked[key] = _source_reasons(
                request, contents=contents, taxonomy_checks=self.taxonomies
            )
        return self._checked[key]


def _source_reasons(
    request: AutomaticMappingSourceV1,
    *,
    contents: dict[str, bytes],
    taxonomy_checks: TaxonomyArchiveChecks,
) -> tuple[str, ...]:
    original = request.original
    reasons = set(original.issue_codes) if original.status != "matched" else set()
    try:
        for ref in request.evidence_refs:
            if (
                ref.content_hash not in contents
                or hashlib.sha256(contents[ref.content_hash]).hexdigest()
                != ref.content_hash
            ):
                raise DataReleaseError(
                    "MAPPING_SOURCE_ARTIFACT_UNAVAILABLE",
                    "automatic mapping requires its retained evidence bytes",
                )
        require_original_taxonomy(
            original.report.taxonomy_cache_hash or "",
            request.evidence_refs,
            contents,
            archive_checks=taxonomy_checks,
        )
        verify_original_integrity(
            original, request.integrity, parser_version=original.report.parser_version
        )
        verify_original_bytes(request.integrity, contents)
    except DataReleaseError as error:
        reasons.add(error.code)
    if request.security_identity is not None:
        try:
            validate_original_filing_identity(
                request.security_identity,
                cik=original.source.cik,
                ticker=request.security_identity.security_id,
                accepted_at=original.source.available_at,
                facts=original.report.facts,
            )
        except IdentityResolutionError as error:
            reasons.add(error.code)
    return tuple(sorted(reasons))
