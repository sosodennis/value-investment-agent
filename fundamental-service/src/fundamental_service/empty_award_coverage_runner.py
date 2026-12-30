"""Sign an existing empty-award coverage statement with deployment authority."""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .data_releases import DataReleaseError
from .equity_coverage import (
    DilutionError,
    EmptyAwardCoverageStatementV1,
    sign_empty_award_coverage,
    verify_empty_award_coverage,
)
from .serialization import canonical_bytes, sha256_digest
from .snapshots import SnapshotError


async def _publish(
    *,
    statement_path: Path,
    snapshot_id: str,
    private_key_path: Path,
    source_revision: str,
) -> object:
    from .app import app

    statement = EmptyAwardCoverageStatementV1.model_validate_json(
        statement_path.read_bytes()
    )
    key = serialization.load_pem_private_key(
        private_key_path.read_bytes(), password=None
    )
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("coverage requires an Ed25519 reviewer key")

    async with app.router.lifespan_context(app):
        application = app.state.application
        trust_roots = application.data_release_trust_roots
        if trust_roots is None:
            raise DilutionError(
                "DILUTION_COVERAGE_REVIEWER_UNTRUSTED",
                "deployment review authority is unconfigured",
            )
        snapshot = application.snapshot(snapshot_id)
        review = sign_empty_award_coverage(
            statement, private_key=key, trust_roots=trust_roots
        )
        verify_empty_award_coverage(
            review,
            inventory=statement.inventory,
            snapshot=snapshot,
            artifacts=application.artifact_store,
            trust_roots=trust_roots,
        )
        digest = sha256_digest(review)
        publication = application.artifact_store.put_with_receipt(
            "empty-award-coverage-" + digest,
            review,
            (
                sha256_digest(statement),
                *statement.original_integrity_digests,
                *(ref.content_hash for ref in statement.source_refs),
            ),
        )
        return {
            "source_revision": source_revision,
            "review_digest": digest,
            "publication": publication,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--statement", type=Path, required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--private-key", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    args = parser.parse_args(argv)
    if re.fullmatch(r"[0-9a-f]{40}", args.source_revision) is None:
        parser.error("--source-revision requires an exact Git revision")

    try:
        result = asyncio.run(
            _publish(
                statement_path=args.statement,
                snapshot_id=args.snapshot_id,
                private_key_path=args.private_key,
                source_revision=args.source_revision,
            )
        )
    except (DilutionError, DataReleaseError, SnapshotError) as error:
        print(canonical_bytes({"error_code": error.code}).decode(), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError):
        print(
            '{"error_code":"DILUTION_COVERAGE_REVIEW_INPUT_INVALID"}',
            file=sys.stderr,
        )
        return 2
    print(canonical_bytes(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
