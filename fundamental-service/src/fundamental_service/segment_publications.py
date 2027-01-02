"""Immutable segment publication writes and bounded organization-scoped reads."""

from __future__ import annotations

import hashlib
from collections.abc import Callable

from .command_artifacts import EvidenceArtifactStore
from .segment_analysis import calculate_segment_analysis
from .segment_contracts import (
    SegmentAnalysisV1,
    SegmentInputBundleV1,
    SegmentReadRequestV1,
)
from .serialization import canonical_bytes, sha256_digest
from .source_errors import SnapshotError
from .replay import ArtifactRecordV1

_MAX_RESULT = 32 * 1024 * 1024
_MAX_INPUT = 32 * 1024 * 1024


def _failure(code: str, message: str) -> SnapshotError:
    return SnapshotError(code, message)


def _namespace(organization_id: str) -> str:
    return sha256_digest({"organization_id": organization_id})


def _read(
    artifacts: EvidenceArtifactStore,
    artifact_id: str,
    *,
    maximum: int,
    check_deadline: Callable[[], object],
    content_hash: str | None = None,
) -> bytes:
    def before(record: ArtifactRecordV1 | None) -> int:
        check_deadline()
        if (
            record is None
            or record.status != "valid"
            or record.retention != "evidence"
            or record.media_type != "application/json"
            or content_hash is not None
            and record.content_hash != content_hash
        ):
            raise _failure(
                "SEGMENT_PUBLICATION_UNAVAILABLE", "segment publication is unavailable"
            )
        return maximum

    record, raw = artifacts.read_bounded_checked(artifact_id, before=before)
    if (
        hashlib.sha256(raw).hexdigest() != record.content_hash
        or artifacts.get(artifact_id) != record
    ):
        raise _failure(
            "SEGMENT_PUBLICATION_INTEGRITY_INVALID",
            "segment publication payload integrity differs",
        )
    check_deadline()
    return raw


def publish_segment_analysis(
    bundle: SegmentInputBundleV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> SegmentAnalysisV1:
    check_deadline()
    result = calculate_segment_analysis(bundle)
    namespace = _namespace(organization_id)
    input_id = f"segment-input-v1:{namespace}:{result.input_digest}"
    artifacts.put_with_receipt(
        input_id,
        bundle,
        tuple(sorted({source.primary_sha256 for source in bundle.sources})),
        retention="evidence",
    )
    check_deadline()
    artifacts.put_with_receipt(
        f"segment-analysis-v1:{namespace}:{result.result_id}",
        result,
        (result.input_digest,),
        retention="evidence",
    )
    check_deadline()
    return result


def read_segment_analysis(
    request: SegmentReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> SegmentAnalysisV1:
    if not organization_id:
        raise _failure(
            "SEGMENT_PUBLICATION_FORBIDDEN",
            "segment result requires organization scope",
        )
    artifact_id = (
        f"segment-analysis-v1:{_namespace(organization_id)}:{request.result_id}"
    )
    raw = _read(
        artifacts, artifact_id, maximum=_MAX_RESULT, check_deadline=check_deadline
    )
    try:
        result = SegmentAnalysisV1.model_validate_json(raw)
    except ValueError as error:
        raise _failure(
            "SEGMENT_PUBLICATION_INTEGRITY_INVALID", "saved segment result is invalid"
        ) from error
    if (
        result.result_id != request.result_id
        or result.binding != request.binding
        or raw != canonical_bytes(result)
    ):
        raise _failure(
            "SEGMENT_PUBLICATION_BINDING_MISMATCH",
            "saved segment result differs from requested statement",
        )
    return result


def replay_segment_analysis(
    request: SegmentReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    installed_executable_digest: str,
    check_deadline: Callable[[], object],
) -> SegmentAnalysisV1:
    saved = read_segment_analysis(
        request,
        artifacts=artifacts,
        organization_id=organization_id,
        check_deadline=check_deadline,
    )
    input_id = f"segment-input-v1:{_namespace(organization_id)}:{saved.input_digest}"
    raw = _read(artifacts, input_id, maximum=_MAX_INPUT, check_deadline=check_deadline)
    try:
        bundle = SegmentInputBundleV1.model_validate_json(raw)
    except ValueError as error:
        raise _failure(
            "SEGMENT_REPLAY_INPUT_INVALID", "saved segment preparation input is invalid"
        ) from error
    if (
        sha256_digest(bundle) != saved.input_digest
        or bundle.policy.executable_digest != installed_executable_digest
    ):
        raise _failure(
            "SEGMENT_REPLAY_INPUT_MISMATCH",
            "saved segment input or implementation identity differs",
        )
    check_deadline()
    replayed = calculate_segment_analysis(bundle)
    if canonical_bytes(replayed) != canonical_bytes(saved):
        raise _failure(
            "SEGMENT_REPLAY_DIFFERENCE", "segment replay differs from saved result"
        )
    check_deadline()
    return replayed
