"""Explicitly prepare immutable serving results for an existing fiscal publication."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from .content_publication import configured_content_publication_access
from .fiscal_published import prepare_published_fiscal_snapshot
from .metadata import PostgresArtifactStore, PostgresContentStore
from .process_output import write_stdout
from .serialization import canonical_bytes
from .source_errors import SnapshotError


async def _run(manifest_digest: str, deadline_at: datetime) -> bytes:
    core = Path(__file__).resolve().parents[3] / "finance-agent-core"
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    from .app import app

    async with app.state.read_only_operator_lifespan(app):
        metadata = app.state.metadata_store
        if metadata is None:
            raise ValueError("published snapshot preparation requires PostgreSQL")
        artifacts = PostgresArtifactStore(
            metadata,
            PostgresContentStore(
                Path(os.environ["FUNDAMENTAL_SERVICE_DATA_ROOT"]) / "content",
                metadata,
                publication_access=configured_content_publication_access(),
            ),
        )
        result = metadata._runner._run_fiscal(
            lambda: prepare_published_fiscal_snapshot(
                metadata, artifacts, manifest_digest, deadline_at=deadline_at
            ),
            deadline_at=deadline_at,
            expired=lambda: SnapshotError(
                "REQUEST_DEADLINE_EXCEEDED",
                "published snapshot preparation deadline expired",
            ),
        )
        return canonical_bytes(result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-digest", required=True)
    parser.add_argument("--deadline-seconds", type=float, default=120)
    args = parser.parse_args()
    if len(args.manifest_digest) != 64 or any(
        c not in "0123456789abcdef" for c in args.manifest_digest
    ):
        parser.error("manifest-digest must be a SHA256 digest")
    if not 0 < args.deadline_seconds <= 120:
        parser.error("deadline-seconds must be within (0, 120]")
    deadline = datetime.now(UTC) + timedelta(seconds=args.deadline_seconds)
    try:
        raw = asyncio.run(_run(args.manifest_digest, deadline))
        write_stdout(
            raw, remaining_budget=lambda: (deadline - datetime.now(UTC)).total_seconds()
        )
    except SnapshotError as error:
        write_stdout(
            canonical_bytes({"error": {"code": error.code, "message": str(error)}})
        )
        return 1
    except (ValueError, OSError, KeyError, SQLAlchemyError):
        write_stdout(
            canonical_bytes(
                {
                    "error": {
                        "code": "FISCAL_PUBLISHED_PREPARATION_UNAVAILABLE",
                        "message": "published snapshot preparation is unavailable",
                    }
                }
            )
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
