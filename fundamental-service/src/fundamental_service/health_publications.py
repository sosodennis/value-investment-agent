"""Explicit health preparation/publication and source-independent saved reads."""

from __future__ import annotations

import hashlib
from collections.abc import Callable

from .command_artifacts import EvidenceArtifactStore
from .data_releases import ArtifactRefV1
from .health_contracts import HealthInputBundleV1, HealthMetricsV1, HealthReadRequestV1
from .health_metrics import calculate_health_metrics
from .original_preparation import OriginalValidationEvidenceV1
from .replay import ArtifactRecordV1
from .serialization import canonical_bytes, sha256_digest
from .source_errors import SnapshotError
from .statement_contracts import AnnualStatementsReadResponseV1

_MAX_RESULT = 16 * 1024 * 1024
_MAX_ORIGINAL = 64 * 1024 * 1024


def _failure(code: str, message: str) -> SnapshotError:
    return SnapshotError(code, message)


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
                "HEALTH_PUBLICATION_UNAVAILABLE",
                "health publication or its preparation input is unavailable",
            )
        return maximum

    record, raw = artifacts.read_bounded_checked(artifact_id, before=before)
    if (
        hashlib.sha256(raw).hexdigest() != record.content_hash
        or artifacts.get(artifact_id) != record
    ):
        raise _failure(
            "HEALTH_PUBLICATION_INTEGRITY_INVALID",
            "health publication bytes or status changed",
        )
    check_deadline()
    return raw


def read_health_originals(
    response: AnnualStatementsReadResponseV1,
    *,
    artifacts: EvidenceArtifactStore,
    registered_accessions: frozenset[str],
    check_deadline: Callable[[], object],
) -> tuple[tuple[ArtifactRefV1, OriginalValidationEvidenceV1], ...]:
    """Reopen only admitted originals named by the published annual result.

    This verifies the retained admission payload; it does not rerun its parser,
    resource scan or historical signature/current-build chain.
    """
    originals = []
    for outcome in response.statements.source_outcomes:
        if (
            outcome.kind != "available"
            or outcome.accession_number not in registered_accessions
        ):
            continue
        reference = outcome.outcome_ref
        if reference.role != "sec-original-validation-v1":
            raise _failure(
                "HEALTH_SOURCE_ADMISSION_INVALID",
                "health source admission purpose differs",
            )
        raw = _read(
            artifacts,
            reference.artifact_id,
            maximum=_MAX_ORIGINAL,
            check_deadline=check_deadline,
            content_hash=reference.content_hash,
        )
        try:
            evidence = OriginalValidationEvidenceV1.model_validate_json(raw)
        except ValueError as error:
            raise _failure(
                "HEALTH_SOURCE_ADMISSION_INVALID",
                "retained original admission is invalid",
            ) from error
        original = evidence.original
        if (
            original is None
            or evidence.issue_codes
            or reference.artifact_id != evidence.artifact_id
            or evidence.request.cik != response.statements.scope.issuer_id
            or evidence.request.filing.accession_number != outcome.accession_number
            or evidence.request.valuation_timestamp != response.statements.cutoff_at
            or original.source.available_at != outcome.available_at
            or artifacts.get(reference.artifact_id).dependency_hashes
            != evidence.dependencies
        ):
            raise _failure(
                "HEALTH_SOURCE_ADMISSION_INVALID",
                "retained original admission does not belong to this publication",
            )
        originals.append((reference, evidence))
    return tuple(originals)


def _namespace(organization_id: str) -> str:
    return sha256_digest({"organization_id": organization_id})


def publish_health_metrics(
    bundle: HealthInputBundleV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> HealthMetricsV1:
    check_deadline()
    result = calculate_health_metrics(bundle)
    namespace = _namespace(organization_id)
    artifacts.put_with_receipt(
        f"health-inputs-v1:{namespace}:{result.input_digest}",
        bundle,
        tuple(
            sorted(
                {ref.content_hash for ref in bundle.source_refs}
                | {
                    bundle.binding.source_result_digest,
                    bundle.binding.manifest_digest,
                    bundle.policy.digest,
                }
            )
        ),
        retention="evidence",
    )
    check_deadline()
    artifacts.put_with_receipt(
        f"health-metrics-v1:{namespace}:{result.result_id}",
        result,
        (result.input_digest,),
        retention="evidence",
    )
    check_deadline()
    return result


def read_health_metrics(
    request: HealthReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> HealthMetricsV1:
    artifact_id = f"health-metrics-v1:{_namespace(organization_id)}:{request.result_id}"
    raw = _read(
        artifacts, artifact_id, maximum=_MAX_RESULT, check_deadline=check_deadline
    )
    try:
        result = HealthMetricsV1.model_validate_json(raw)
    except ValueError as error:
        raise _failure(
            "HEALTH_PUBLICATION_INTEGRITY_INVALID",
            "saved health publication is invalid",
        ) from error
    if (
        result.result_id != request.result_id
        or result.binding != request.binding
        or raw != canonical_bytes(result)
    ):
        raise _failure(
            "HEALTH_PUBLICATION_BINDING_MISMATCH",
            "saved health publication differs from the requested scope",
        )
    return result


def replay_health_metrics(
    request: HealthReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    installed_executable_digest: str,
    check_deadline: Callable[[], object],
) -> HealthMetricsV1:
    saved = read_health_metrics(
        request,
        artifacts=artifacts,
        organization_id=organization_id,
        check_deadline=check_deadline,
    )
    if saved.policy.executable_digest != installed_executable_digest:
        raise _failure(
            "HEALTH_REPLAY_IMPLEMENTATION_MISMATCH",
            "replay requires the recorded health implementation",
        )
    raw = _read(
        artifacts,
        f"health-inputs-v1:{_namespace(organization_id)}:{saved.input_digest}",
        maximum=_MAX_RESULT,
        check_deadline=check_deadline,
        content_hash=saved.input_digest,
    )
    try:
        bundle = HealthInputBundleV1.model_validate_json(raw)
    except ValueError as error:
        raise _failure(
            "HEALTH_REPLAY_INPUT_INVALID", "saved health inputs are invalid"
        ) from error
    result = calculate_health_metrics(bundle)
    if canonical_bytes(result) != canonical_bytes(saved):
        raise _failure(
            "HEALTH_REPLAY_DIFFERENCE", "health replay differs from the saved result"
        )
    check_deadline()
    return result
