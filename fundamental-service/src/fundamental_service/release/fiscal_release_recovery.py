from __future__ import annotations

import hashlib
from collections.abc import Callable

from ..data_releases import ArtifactRefV1, DataReleaseTrustRootsV1
from ..fiscal_candidate_contracts import FiscalStatementCandidateV3
from ..fiscal_display_contracts import SignedFiscalDisplayDecisionV3
from ..fiscal_projection_storage import read_projection_result
from ..fiscal_release_contracts import (
    FiscalReleaseCanaryV2,
    FiscalReleaseChecksV2,
    FiscalReleaseEnvelopeV2,
    FiscalReleaseManifestV2,
    FiscalStoredVerificationV2,
    fiscal_manifest,
)
from .publication_codec import verify_publication_pair as _verify_publication_pair
from ..serialization import canonical_bytes, sha256_digest


def verify_retained_fiscal_publication(
    manifest: FiscalReleaseManifestV2,
    verification: FiscalStoredVerificationV2,
    roots: DataReleaseTrustRootsV1,
    read: Callable[[ArtifactRefV1], bytes],
) -> None:
    _verify_publication_pair(manifest, verification, roots)
    envelope_raw = read(manifest.envelope_ref)
    envelope = FiscalReleaseEnvelopeV2.model_validate_json(envelope_raw)
    checks_raw = read(verification.signed.checked_ref)
    checks = FiscalReleaseChecksV2.model_validate_json(checks_raw)
    report_raw = read(verification.canary_ref)
    report = FiscalReleaseCanaryV2.model_validate_json(report_raw)
    if (
        canonical_bytes(envelope) != envelope_raw
        or envelope.artifact_id != manifest.envelope_ref.artifact_id
        or canonical_bytes(checks) != checks_raw
        or checks.artifact_id != verification.signed.checked_ref.artifact_id
        or checks.manifest_digest != manifest.manifest_digest
        or checks.candidate_content_digest != envelope.candidate_content_digest
        or canonical_bytes(report) != report_raw
        or report.artifact_id != verification.canary_ref.artifact_id
        or report.manifest_digest != manifest.manifest_digest
        or report.candidate_correctness_digest
        != verification.signed.candidate_correctness_digest
        or report.replay_contract_digest != verification.signed.replay_contract_digest
        or report.replay_executable_digest
        != verification.signed.replay_executable_digest
        or report.checked_ref != verification.signed.checked_ref
    ):
        raise ValueError("retained fiscal publication evidence differs")
    for reference in (
        envelope.approved.candidate_ref,
        envelope.approved.decision_ref,
        envelope.projection_ref,
        *checks.retained_refs,
    ):
        read(reference)

    candidate = FiscalStatementCandidateV3.model_validate_json(
        read(envelope.approved.candidate_ref)
    )
    decision = SignedFiscalDisplayDecisionV3.model_validate_json(
        read(envelope.approved.decision_ref)
    )
    content = candidate.body.content
    projection = read_projection_result(
        read(content.projection_ref),
        role=content.projection_ref.role,
        check_deadline=lambda: None,
    )
    if (
        decision.body.command.request.candidate_ref != envelope.approved.candidate_ref
        or decision.body.review.reviewed.candidate_ref
        != envelope.approved.candidate_ref
        or decision.body.review.reviewed.candidate_digest != candidate.candidate_digest
        or decision.body.review.reviewed.content_digest != content.content_digest
        or decision.body.review.reviewed.projection_digest != sha256_digest(projection)
        or envelope.candidate_content_digest != content.content_digest
        or envelope.projection_ref != content.projection_ref
        or sha256_digest(candidate.body.correctness)
        != report.candidate_correctness_digest
    ):
        raise ValueError(
            "retained fiscal candidate, display decision or projection binding differs"
        )
    expected = fiscal_manifest(
        envelope,
        manifest.envelope_ref,
        scope=content.scope,
        cutoff_at=content.cutoff_at,
        display_profile_digest=content.source_uses[0].scope.display_profile_digest,
        created_at=decision.body.signed_at,
    )
    if manifest != expected:
        raise ValueError(
            "retained fiscal release identity differs from its owning inputs"
        )
    signed_ref = ArtifactRefV1(
        role="fiscal-release-signed-v2",
        artifact_id="fiscal-release-signed-v2:" + manifest.manifest_digest,
        content_hash=sha256_digest(verification.signed),
        media_type="application/json",
    )
    marker_bytes = verification.signed.signing_bytes()
    marker_ref = ArtifactRefV1(
        role="fiscal-release-signing-v2",
        artifact_id="fiscal-release-signing-v2:" + manifest.manifest_digest,
        content_hash=hashlib.sha256(marker_bytes).hexdigest(),
        media_type="application/json",
    )
    if (
        read(signed_ref) != canonical_bytes(verification.signed)
        or read(marker_ref) != marker_bytes
    ):
        raise ValueError("retained fiscal signing outcome or frozen preimage differs")
