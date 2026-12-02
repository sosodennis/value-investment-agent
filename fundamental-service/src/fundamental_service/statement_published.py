"""Read immutable published annual results without replaying source validation."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable

from .command_artifacts import EvidenceArtifactStore
from .data_releases import DataReleaseError, DataReleaseManifestV1
from .replay import ArtifactRecordV1
from .serialization import canonical_bytes
from .statement_contracts import AnnualStatementsV1
from .statement_releases import STATEMENT_RELEASE_ROLE, statement_release_namespace


def read_published_statement_result(
    manifest: DataReleaseManifestV1,
    *,
    artifacts: EvidenceArtifactStore,
    check_deadline: Callable[[], object],
) -> AnnualStatementsV1:
    """Read the saved annual transport; full membership/replay remains a publication operation."""
    check_deadline()
    refs = tuple(
        ref for ref in manifest.artifact_refs if ref.role == STATEMENT_RELEASE_ROLE
    )
    if len(refs) != 1 or refs[0].media_type != "application/json":
        raise DataReleaseError(
            "STATEMENT_RELEASE_REQUIRED", "published annual result is unavailable"
        )
    reference = refs[0]
    maximum = 32 * 1024 * 1024

    def before(record: ArtifactRecordV1 | None) -> int:
        check_deadline()
        if (
            record is None
            or record.content_hash != reference.content_hash
            or record.status != "valid"
            or record.retention != "evidence"
            or record.media_type != reference.media_type
        ):
            raise DataReleaseError(
                "STATEMENT_RELEASE_UNAVAILABLE",
                "published annual result is missing or withdrawn",
            )
        return maximum

    record, raw = artifacts.read_bounded_checked(reference.artifact_id, before=before)
    if len(raw) > maximum or hashlib.sha256(raw).hexdigest() != reference.content_hash:
        raise DataReleaseError(
            "STATEMENT_RELEASE_ENVELOPE_INVALID", "published annual result bytes differ"
        )
    try:
        fields = json.loads(raw)
        if fields["protocol"] != STATEMENT_RELEASE_ROLE:
            raise ValueError("annual publication purpose differs")
        result = AnnualStatementsV1.model_validate_json(
            canonical_bytes(fields["statements"])
        )
    except (ValueError, KeyError, TypeError) as error:
        raise DataReleaseError(
            "STATEMENT_RELEASE_ENVELOPE_INVALID", "published annual result is invalid"
        ) from error
    if (
        manifest.profile_id
        != statement_release_namespace(
            result.scope, result.cutoff_at, result.profile.digest
        )
        or manifest.quality_profile_digest != result.profile.digest
    ):
        raise DataReleaseError(
            "STATEMENT_RELEASE_CONTEXT_MISMATCH",
            "published annual result binding differs",
        )
    if artifacts.get(reference.artifact_id) != record:
        raise DataReleaseError(
            "STATEMENT_RELEASE_UNAVAILABLE",
            "published annual result changed during read",
        )
    check_deadline()
    return result
