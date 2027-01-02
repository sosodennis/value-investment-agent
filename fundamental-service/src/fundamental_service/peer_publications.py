"""Explicit peer publication and bounded organization-scoped saved reads."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from importlib.resources import files

from .command_artifacts import EvidenceArtifactStore
from .peer_comparison import compare_operating_peers
from .peer_contracts import (
    PeerCohortV1,
    PeerComparisonV1,
    PeerInputBundleV1,
    PeerReadRequestV1,
)
from .replay import ArtifactRecordV1
from .serialization import canonical_bytes, sha256_digest
from .source_errors import SnapshotError


def peer_cohort(cohort_id: str) -> PeerCohortV1:
    if cohort_id != "reviewed-ev-annual-v1":
        raise SnapshotError("PEER_COHORT_UNSUPPORTED", "Peer set has not been reviewed")
    return PeerCohortV1.model_validate_json(
        files("fundamental_service")
        .joinpath("resources/peer-cohort-ev-annual-v1.json")
        .read_bytes()
    )


def peer_executable_digest() -> str:
    root = files("fundamental_service")
    return sha256_digest(
        {
            name: hashlib.sha256(root.joinpath(name).read_bytes()).hexdigest()
            for name in (
                "peer_contracts.py",
                "peer_comparison.py",
                "peer_publications.py",
                "peer_original_inputs.py",
                "resources/peer-cohort-ev-annual-v1.json",
            )
        }
    )


def _identity(organization_id: str, result_id: str) -> str:
    if not organization_id:
        raise SnapshotError(
            "PEER_PUBLICATION_FORBIDDEN", "Peer reads require organization scope"
        )
    return f"peer-comparison-v1:{sha256_digest(organization_id)}:{result_id}"


def publish_peer_comparison(
    bundle: PeerInputBundleV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> PeerComparisonV1:
    check_deadline()
    result = compare_operating_peers(bundle)
    identity = _identity(organization_id, result.result_id)
    artifacts.put_with_receipt(
        identity,
        result,
        tuple(
            sorted(
                {
                    *(company.result_id for company in bundle.companies),
                    *(company.binding.manifest_digest for company in bundle.companies),
                }
            )
        ),
        retention="evidence",
    )
    check_deadline()
    return result


def read_peer_comparison(
    request: PeerReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> PeerComparisonV1:
    identity = _identity(organization_id, request.result_id)

    def before(record: ArtifactRecordV1 | None) -> int:
        check_deadline()
        if (
            record is None
            or record.status != "valid"
            or record.retention != "evidence"
            or record.media_type != "application/json"
        ):
            raise SnapshotError(
                "PEER_PUBLICATION_UNAVAILABLE", "Saved peer comparison is unavailable"
            )
        return 16 * 1024 * 1024

    record, raw = artifacts.read_bounded_checked(identity, before=before)
    if (
        hashlib.sha256(raw).hexdigest() != record.content_hash
        or artifacts.get(identity) != record
    ):
        raise SnapshotError(
            "PEER_PUBLICATION_INTEGRITY_INVALID",
            "Saved peer comparison integrity differs",
        )
    try:
        result = PeerComparisonV1.model_validate_json(raw)
    except ValueError as error:
        raise SnapshotError(
            "PEER_PUBLICATION_INTEGRITY_INVALID", "Saved peer comparison is invalid"
        ) from error
    if (
        result.result_id != request.result_id
        or result.binding != request.binding
        or result.cohort.cohort_id != request.cohort_id
        or raw != canonical_bytes(result)
    ):
        raise SnapshotError(
            "PEER_PUBLICATION_BINDING_MISMATCH",
            "Saved peer comparison differs from the requested binding",
        )
    check_deadline()
    return result


def replay_peer_comparison(
    request: PeerReadRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    organization_id: str,
    check_deadline: Callable[[], object],
) -> PeerComparisonV1:
    saved = read_peer_comparison(
        request,
        artifacts=artifacts,
        organization_id=organization_id,
        check_deadline=check_deadline,
    )
    bundle = PeerInputBundleV1.model_validate(
        saved.model_dump(include=set(PeerInputBundleV1.model_fields))
    )
    if bundle.executable_digest != peer_executable_digest():
        raise SnapshotError(
            "PEER_REPLAY_VERSION_MISMATCH",
            "Explicit replay requires the saved implementation",
        )
    replayed = compare_operating_peers(bundle)
    if canonical_bytes(replayed) != canonical_bytes(saved):
        raise SnapshotError("PEER_REPLAY_DIFFERENCE", "Replayed peer result differs")
    return replayed
