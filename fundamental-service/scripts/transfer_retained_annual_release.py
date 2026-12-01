"""Transfer the pinned retained annual release through immutable repository owners."""

from __future__ import annotations

import argparse
import hashlib
import os
import tempfile
from collections.abc import Callable
from contextlib import ExitStack, nullcontext
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic

from fundamental_service import metadata as metadata_owner

from fundamental_service.annual_discovery_service import AnnualDiscovery
from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.data_releases import (
    DataReleaseManifestV1,
    DataReleaseTrustRootsV1,
    DataReleaseVerificationV1,
)
from fundamental_service.history_composition import verify_history_components
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresCanonicalFactRepository,
    PostgresContentStore,
    PostgresMetadataStore,
    PostgresSnapshotRepository,
    RegisteredContentV1,
    metadata_operation_budget,
)
from fundamental_service.original_preparation import OriginalPreparation
from fundamental_service.publication_codec import verify_publication_pair
from fundamental_service.replay import ArtifactRecordV1
from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.snapshots import SnapshotError
from fundamental_service.statement_releases import (
    read_statement_release,
    verify_statement_release_membership,
)

ANNUAL_MANIFEST = "e45b21ec5ec2cf37dc3dbff2d09b98d2cb4958c5084372933fc425b16ef6b5fc"
MAX_OBJECTS = 100_000
MAX_BYTES = 8 * 1024**3
MAX_ROWS = 1_000_000
MAX_METADATA_BYTES = 256 * 1024**2
MAX_ROW_BYTES = 8 * 1024**2


@dataclass(frozen=True)
class AnnualTransferOwners:
    metadata: PostgresMetadataStore
    content: PostgresContentStore
    artifacts: PostgresArtifactStore
    originals: OriginalPreparation


def _expired() -> SnapshotError:
    return SnapshotError(
        "ANNUAL_TRANSFER_DEADLINE", "annual transfer deadline exceeded"
    )


def _same(expected: object, actual: object) -> None:
    if canonical_bytes(expected) != canonical_bytes(actual):
        raise SnapshotError(
            "ANNUAL_TRANSFER_CONFLICT",
            "retained identity has different complete payload",
        )


def _existing(get: Callable[[], object], expected: object, missing: str) -> None:
    try:
        actual = get()
    except SnapshotError as error:
        if error.code != missing:
            raise
    else:
        _same(expected, actual)


def _membership(owners: AnnualTransferOwners, manifest, verification) -> None:
    envelope = read_statement_release(manifest, artifacts=owners.artifacts)
    if envelope is None:
        raise SnapshotError(
            "ANNUAL_TRANSFER_PURPOSE", "pinned release has no annual statement purpose"
        )
    policy = retained_annual_mapping_policy()
    verify_statement_release_membership(
        manifest,
        envelope,
        originals=owners.originals,
        content=owners.content,
        snapshots=PostgresSnapshotRepository(owners.metadata),
        facts=PostgresCanonicalFactRepository(owners.metadata),
        mappings=owners.metadata,
        artifacts=owners.artifacts,
        source_revision=verification.source_revision,
        retained_mapping=policy,
    )
    policy.finish()


def transfer_retained_annual_release(
    source: AnnualTransferOwners,
    target: AnnualTransferOwners,
    *,
    trust_roots: DataReleaseTrustRootsV1,
    deadline_at: datetime,
    source_identity: str,
    target_identity: str,
) -> dict[str, object]:
    """Keep dependencies immutable; publish the original signed pair last."""
    if deadline_at.utcoffset() is None or source_identity == target_identity:
        raise ValueError(
            "transfer requires an aware deadline and distinct owner identities"
        )

    def remaining() -> float:
        value = (deadline_at - datetime.now(UTC)).total_seconds()
        if value <= 0:
            raise _expired()
        return value

    started = monotonic()
    with (
        metadata_operation_budget(remaining, _expired),
        tempfile.TemporaryDirectory(prefix="annual-retained-transfer-") as temporary,
    ):
        remaining()
        manifest = source.metadata.get_data_release_manifest(ANNUAL_MANIFEST)
        verification = source.metadata.get_data_release_verification(ANNUAL_MANIFEST)
        if (
            type(manifest) is not DataReleaseManifestV1
            or type(verification) is not DataReleaseVerificationV1
        ):
            raise SnapshotError(
                "ANNUAL_TRANSFER_PAIR", "pinned annual signed pair is unavailable"
            )
        if manifest.manifest_digest != ANNUAL_MANIFEST:
            raise SnapshotError(
                "ANNUAL_TRANSFER_PAIR", "source returned another release"
            )
        verify_publication_pair(manifest, verification, trust_roots)
        _membership(source, manifest, verification)
        snapshots = {}
        facts = {}
        mappings = {}
        artifacts: dict[str, ArtifactRecordV1] = {}
        contents: dict[tuple[str, str], RegisteredContentV1] = {}
        metadata_bytes = 0

        def account(value: object) -> None:
            nonlocal metadata_bytes
            size = len(canonical_bytes(value))
            metadata_bytes += size
            if size > MAX_ROW_BYTES or metadata_bytes > MAX_METADATA_BYTES:
                raise SnapshotError(
                    "ANNUAL_TRANSFER_LIMIT", "retained metadata exceeds recovery bounds"
                )
            if (
                len(snapshots)
                + len(facts)
                + len(mappings)
                + len(artifacts)
                + len(contents)
                > MAX_ROWS
            ):
                raise SnapshotError(
                    "ANNUAL_TRANSFER_LIMIT",
                    "retained row count exceeds recovery bounds",
                )
            remaining()

        pending_snapshots = [
            reference.snapshot_id for reference in manifest.snapshot_refs
        ]
        hashes: set[str] = set()
        while pending_snapshots:
            identity = pending_snapshots.pop()
            if identity in snapshots:
                continue
            snapshot = source.metadata.get_snapshot(identity)
            snapshots[identity] = snapshot
            account(snapshot)
            components = verify_history_components(
                snapshot, PostgresSnapshotRepository(source.metadata)
            )
            pending_snapshots.extend(component.snapshot_id for component in components)
            for record in snapshot.source_records:
                hashes.add(record.content_hash)
                if record.parser_input_hash is not None:
                    hashes.add(record.parser_input_hash)
        for reference in manifest.snapshot_refs:
            for fact_ref in reference.facts:
                fact = source.metadata.get_fact(fact_ref.fact_id)
                facts[fact.fact_id] = fact
                hashes.add(fact.source.content_hash)
                account(fact)
        for reference in manifest.mapping_refs:
            mapping = source.metadata.get_mapping(reference.mapping_id)
            mappings[reference.mapping_id] = mapping
            account(mapping)
        refs = (
            *manifest.artifact_refs,
            *manifest.taxonomy_refs,
            *verification.evidence_refs,
            *(
                ref
                for review in verification.mapping_reviews
                for ref in review.evidence_refs
            ),
        )
        for ref in refs:
            record = source.artifacts.get(ref.artifact_id)
            if (record.content_hash, record.media_type, record.status) != (
                ref.content_hash,
                ref.media_type,
                "valid",
            ):
                raise SnapshotError(
                    "ANNUAL_TRANSFER_REFERENCE",
                    "retained artifact differs from signed reference",
                )
            artifacts[record.artifact_id] = record
            hashes.update((record.content_hash, *record.dependency_hashes))
            account(record)
        visited: set[str] = set()
        total_bytes = 0
        spool = Path(temporary)
        while hashes - visited:
            batch = tuple(sorted(hashes - visited)[:512])
            frontier = source.metadata.retained_content_metadata(batch)
            found = {item.content_hash for item in frontier.contents}
            if found != set(batch):
                raise SnapshotError(
                    "ANNUAL_TRANSFER_CONTENT_MISSING",
                    "dependency has no retained content registration",
                )
            for record in frontier.artifacts:
                previous = artifacts.get(record.artifact_id)
                if previous is not None:
                    _same(previous, record)
                else:
                    artifacts[record.artifact_id] = record
                    account(record)
                if record.status != "valid":
                    raise SnapshotError(
                        "ANNUAL_TRANSFER_ARTIFACT_INVALID",
                        "closure contains an unavailable artifact",
                    )
                hashes.update(record.dependency_hashes)
            for item in frontier.contents:
                key = (item.content_hash, item.media_type)
                if key in contents:
                    continue
                total_bytes += item.byte_length
                if (
                    item.byte_length < 0
                    or total_bytes > MAX_BYTES
                    or len(contents) >= MAX_OBJECTS
                ):
                    raise SnapshotError(
                        "ANNUAL_TRANSFER_LIMIT", "retained bytes exceed recovery bounds"
                    )
                raw = source.content.get_bounded(
                    item.content_hash,
                    media_type=item.media_type,
                    maximum_bytes=item.byte_length,
                )
                remaining()
                if (
                    len(raw) != item.byte_length
                    or hashlib.sha256(raw).hexdigest() != item.content_hash
                ):
                    raise SnapshotError(
                        "ANNUAL_TRANSFER_HASH",
                        "retained bytes differ from their registration",
                    )
                (spool / sha256_digest(key)).write_bytes(raw)
                contents[key] = item
                account(item)
            visited.update(batch)
        for record in artifacts.values():
            if (record.content_hash, record.media_type) not in contents:
                raise SnapshotError(
                    "ANNUAL_TRANSFER_CONTENT_MISSING",
                    "artifact content registration is unavailable",
                )
        for identity, snapshot in snapshots.items():
            _existing(
                lambda: target.metadata.get_snapshot(identity),
                snapshot,
                "SNAPSHOT_NOT_FOUND",
            )
        for identity, fact in facts.items():
            _existing(
                lambda: target.metadata.get_fact(identity), fact, "FACT_NOT_FOUND"
            )
        for identity, mapping in mappings.items():
            _existing(
                lambda: target.metadata.get_mapping(identity),
                mapping,
                "MAPPING_NOT_FOUND",
            )
        for identity, record in artifacts.items():
            _existing(
                lambda: target.artifacts.get(identity), record, "ARTIFACT_NOT_FOUND"
            )
        for get, expected in (
            (target.metadata.get_data_release_manifest, manifest),
            (target.metadata.get_data_release_verification, verification),
        ):
            previous = get(ANNUAL_MANIFEST)
            if previous is not None:
                _same(expected, previous)
        for key, item in contents.items():
            raw = (spool / sha256_digest(key)).read_bytes()
            remaining()
            digest = target.content.put(raw, media_type=item.media_type)
            if digest != item.content_hash:
                raise SnapshotError(
                    "ANNUAL_TRANSFER_HASH", "target published different content"
                )
        for record in artifacts.values():
            raw = (
                spool / sha256_digest((record.content_hash, record.media_type))
            ).read_bytes()
            target.artifacts.put_bytes_with_receipt(
                record.artifact_id,
                raw,
                record.dependency_hashes,
                media_type=record.media_type,
                retention=record.retention,
                publication_budget=remaining,
            )
            _same(record, target.artifacts.get(record.artifact_id))
        for identity, snapshot in snapshots.items():
            target.metadata.publish_snapshot(snapshot)
            _same(snapshot, target.metadata.get_snapshot(identity))
        for identity, fact in facts.items():
            target.metadata.publish_fact(fact)
            _same(fact, target.metadata.get_fact(identity))
        for identity, mapping in mappings.items():
            target.metadata.publish_mapping(mapping)
            _same(mapping, target.metadata.get_mapping(identity))
        for key, item in contents.items():
            raw = target.content.get_bounded(
                item.content_hash,
                media_type=item.media_type,
                maximum_bytes=item.byte_length,
            )
            if raw != (spool / sha256_digest(key)).read_bytes():
                raise SnapshotError(
                    "ANNUAL_TRANSFER_HASH", "target retained bytes differ"
                )
            remaining()
        _membership(target, manifest, verification)
        remaining()
        target.metadata.publish_data_release_candidate(manifest, verification)
        _same(manifest, target.metadata.get_data_release_manifest(ANNUAL_MANIFEST))
        _same(
            verification, target.metadata.get_data_release_verification(ANNUAL_MANIFEST)
        )
        return {
            "protocol": "retained-annual-transfer.v1",
            "manifest_digest": ANNUAL_MANIFEST,
            "verification_digest": verification.verification_digest,
            "source_revision": verification.source_revision,
            "source_identity": source_identity,
            "target_identity": target_identity,
            "deadline_at": deadline_at.isoformat(),
            "elapsed_seconds": monotonic() - started,
            "operator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "metadata_owner_sha256": hashlib.sha256(
                Path(metadata_owner.__file__).read_bytes()
            ).hexdigest(),
            "snapshots": len(snapshots),
            "facts": len(facts),
            "mappings": len(mappings),
            "artifacts": len(artifacts),
            "content_objects": len(contents),
            "content_bytes": total_bytes,
        }


class _RetainedOnly:
    def request(self, *args, **kwargs):
        raise RuntimeError("retained transfer cannot acquire provider content")

    def validate_original_filing(self, *args, **kwargs):
        raise RuntimeError("retained transfer cannot execute a parser")


def _owners(metadata, root: Path, *, read_only: bool) -> AnnualTransferOwners:
    content = PostgresContentStore(
        root,
        metadata,
        read_only=read_only,
        publication_access=configured_content_publication_access(),
    )
    artifacts = PostgresArtifactStore(metadata, content, read_only=read_only)
    execution = _RetainedOnly()
    originals = OriginalPreparation(
        discovery=AnnualDiscovery(
            provider=execution,
            artifacts=artifacts,
            content=content,
            capture_lock=lambda _: nullcontext(),
        ),
        validator=execution,
        artifacts=artifacts,
        content=content,
        capture_lock=lambda _: nullcontext(),
    )
    return AnnualTransferOwners(metadata, content, artifacts, originals)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-content-root", type=Path, required=True)
    parser.add_argument("--target-content-root", type=Path, required=True)
    parser.add_argument("--source-readonly-role", required=True)
    parser.add_argument("--source-identity", required=True)
    parser.add_argument("--target-identity", required=True)
    parser.add_argument("--trust-roots", type=Path, required=True)
    parser.add_argument("--deadline-at", required=True)
    args = parser.parse_args()
    roots = DataReleaseTrustRootsV1.from_file(args.trust_roots)
    deadline = datetime.fromisoformat(args.deadline_at)
    if deadline.utcoffset() is None or deadline <= datetime.now(UTC):
        parser.error("deadline must be aware and in the future")
    if args.source_content_root.resolve() == args.target_content_root.resolve():
        parser.error("source and target content roots must differ")
    with ExitStack() as cleanup:
        source = PostgresMetadataStore(
            os.environ["FUNDAMENTAL_ANNUAL_TRANSFER_SOURCE_DATABASE_URL"],
            data_release_trust_roots=roots,
        )
        cleanup.callback(source.close)
        target = PostgresMetadataStore(
            os.environ["FUNDAMENTAL_SERVICE_DATABASE_URL"],
            data_release_trust_roots=roots,
        )
        cleanup.callback(target.close)
        with metadata_operation_budget(
            lambda: (deadline - datetime.now(UTC)).total_seconds(), _expired
        ):
            source.start_read_only()
            source.require_fiscal_readonly_role(args.source_readonly_role)
            target.start_read_only()
            receipt = transfer_retained_annual_release(
                _owners(source, args.source_content_root, read_only=True),
                _owners(target, args.target_content_root, read_only=False),
                trust_roots=roots,
                deadline_at=deadline,
                source_identity=args.source_identity,
                target_identity=args.target_identity,
            )
    print(canonical_bytes(receipt).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
