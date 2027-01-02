"""Transfer the pinned retained annual release through immutable repository owners."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from collections.abc import Callable
from contextlib import ExitStack, nullcontext
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from time import monotonic
from typing import NoReturn

from fundamental_service import metadata as metadata_owner

from fundamental_service.annual_discovery_service import AnnualDiscovery
from fundamental_service.contracts import CanonicalFactV1, SourceSnapshotV1
from fundamental_service.automatic_data_release import (
    AutomaticDataReleaseDecisionV1,
    AutomaticDataReleaseRequestV1,
    AutomaticStatementReleasePolicyV1,
)
from fundamental_service.automatic_mapping import AutomaticMappingDecisionV1
from fundamental_service.arelle_parser import ArelleParseReportV1
from fundamental_service.automatic_mapping_batch import StatementMappingBatchDecisionV1
from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.data_releases import (
    AutomaticMappingApprovalV1,
    DataReleaseManifestV1,
    DataReleaseTrustRootsV1,
    DataReleaseVerificationV1,
)
from fundamental_service.history_composition import verify_history_components
from fundamental_service.facts import CanonicalMappingV1
from fundamental_service.metadata_budget import metadata_operation_budget
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresCanonicalFactRepository,
    PostgresContentStore,
    PostgresMetadataStore,
    PostgresSnapshotRepository,
    RegisteredContentV1,
)
from fundamental_service.original_preparation import (
    OriginalPreparation,
    OriginalValidationRequestV1,
)
from fundamental_service.parser_action_identity import ParserBuildChecks
from fundamental_service.sec_source import SecRequestPolicy
from fundamental_service.release.publication_codec import verify_publication_pair
from fundamental_service.parser_action_contracts import read_action_result
from fundamental_service.release_runner import DataReleaseContentReportV1
from fundamental_service.replay import ArtifactRecordV1
from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from fundamental_service.statement_contracts import StatementProfileV1
from fundamental_service.taxonomy_evidence import (
    require_original_taxonomy,
    TaxonomyArchiveChecks,
)
from fundamental_service.statement_releases import (
    RetainedStatementExecution,
    StatementReleaseChecksV1,
    read_statement_release,
    verify_statement_release_membership,
)


class RetainedAnnualCase(StrEnum):
    AAPL_HISTORICAL = "aapl-historical"
    AAPL_CURRENT = "aapl-current"
    MSFT_HISTORICAL = "msft-historical"
    MSFT_CURRENT = "msft-current"


ANNUAL_MANIFESTS = {
    RetainedAnnualCase.AAPL_HISTORICAL: "600620653102d3457969e6ccb9ea6d7befada3e885939037270faa6fc4c0f8b0",
    RetainedAnnualCase.AAPL_CURRENT: "e45b21ec5ec2cf37dc3dbff2d09b98d2cb4958c5084372933fc425b16ef6b5fc",
    RetainedAnnualCase.MSFT_HISTORICAL: "754215bbc008595f6e190abdc05c859c20b90a56cc24eb695cc804d7ba0e7647",
    RetainedAnnualCase.MSFT_CURRENT: "f29edbcfa650ec2bf6a0b348c31fee4cfc4d0c7dafd46b2934679addec6dca34",
}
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


def _membership(
    owners: AnnualTransferOwners,
    manifest: DataReleaseManifestV1,
    verification: DataReleaseVerificationV1,
) -> tuple[StatementProfileV1, StatementReleaseChecksV1]:
    policy = retained_annual_mapping_policy()
    envelope = read_statement_release(
        manifest,
        artifacts=owners.artifacts,
        retained_mapping=policy,
        source_revision=verification.source_revision,
    )
    if envelope is None:
        raise SnapshotError(
            "ANNUAL_TRANSFER_PURPOSE", "pinned release has no annual statement purpose"
        )
    checks = verify_statement_release_membership(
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
    return envelope.projection.profile, checks


def _verify_missing_dependencies(
    missing: set[str],
    *,
    manifest: DataReleaseManifestV1,
    verification: DataReleaseVerificationV1,
    membership: tuple[StatementProfileV1, StatementReleaseChecksV1],
    mappings: dict[str, CanonicalMappingV1],
    artifacts: dict[str, ArtifactRecordV1],
    payload: Callable[[ArtifactRecordV1], bytes],
) -> None:
    """Verify only the semantic edges published by the pinned annual owners."""
    if not missing:
        return
    profile, checks = membership
    versions = {mapping.mapping_version for mapping in mappings.values()}
    if len(versions) != 1:
        raise SnapshotError(
            "ANNUAL_TRANSFER_SEMANTICS", "annual mapping versions differ"
        )
    policy = retained_annual_mapping_policy()
    policy.require_context(
        policy_digest=policy.policy_digest,
        source_revision=verification.source_revision,
        manifest_digest=manifest.manifest_digest,
        profile=profile,
        mapping_version=next(iter(versions)),
    )
    approvals = {
        canonical_bytes(review): review
        for review in verification.mapping_reviews
        if isinstance(review, AutomaticMappingApprovalV1)
    }
    release_inputs: dict[str, AutomaticDataReleaseRequestV1] = {}
    input_policies: dict[str, AutomaticStatementReleasePolicyV1] = {}
    for record in artifacts.values():
        if not record.artifact_id.startswith("automatic-release-input-"):
            continue
        raw = payload(record)
        value = json.loads(raw)
        request = AutomaticDataReleaseRequestV1.model_validate_json(
            canonical_bytes(value["request"])
        )
        signing_policy = AutomaticStatementReleasePolicyV1.model_validate_json(
            canonical_bytes(value["policy"]),
            context=RetainedStatementExecution(
                policy, manifest.manifest_digest, verification.source_revision
            ),
        )
        _same(manifest, request.manifest)
        _same(verification.mapping_reviews, request.content.mapping_reviews)
        _same(profile, signing_policy.statement_profile)
        if (
            raw != canonical_bytes(value)
            or record.artifact_id != "automatic-release-input-" + record.content_hash
            or request.content.source_revision != verification.source_revision
            or not set(request.content.evidence_refs) <= set(verification.evidence_refs)
            or request.source_plan is not None
            or signing_policy.verifier_id != verification.verifier_id
            or signing_policy.workflow_identity != verification.workflow_identity
            or signing_policy.parser_version != manifest.parser_version
            or signing_policy.mapping_version != next(iter(versions))
        ):
            raise SnapshotError(
                "ANNUAL_TRANSFER_SEMANTICS", "release input context differs"
            )
        release_inputs[record.content_hash] = request
        input_policies[record.content_hash] = signing_policy
    content_requests = {
        sha256_digest(request.content): request.content
        for request in release_inputs.values()
    }
    taxonomy_checks = TaxonomyArchiveChecks()
    for record in artifacts.values():
        unresolved = missing.intersection(record.dependency_hashes)
        if not unresolved:
            continue
        raw = payload(record)
        allowed: set[str] = set()
        if record.artifact_id.startswith("automatic-mapping-approval-"):
            approval = approvals.get(raw)
            if approval is not None:
                mapping = mappings.get(approval.mapping_id)
                if (
                    mapping is not None
                    and sha256_digest(mapping) == approval.mapping_digest
                ):
                    allowed.add(approval.mapping_digest)
        elif record.artifact_id.startswith("automatic-mapping-decision-"):
            decision = AutomaticMappingDecisionV1.model_validate_json(raw)
            if (
                raw == canonical_bytes(decision)
                and record.artifact_id
                == "automatic-mapping-decision-" + sha256_digest(decision)
                and decision.source_revision == verification.source_revision
                and decision.policy_digest == policy.policy_digest
            ):
                allowed.add(policy.policy_digest)
        elif record.artifact_id.startswith("automatic-mapping-batch-decision-"):
            batch = StatementMappingBatchDecisionV1.model_validate_json(raw)
            if (
                raw == canonical_bytes(batch)
                and record.artifact_id
                == "automatic-mapping-batch-decision-" + sha256_digest(batch)
                and batch.source_revision == verification.source_revision
                and batch.policy_digest == policy.policy_digest
                and batch.statement_profile == profile
            ):
                allowed.update((policy.policy_digest, batch.statement_profile.digest))
        elif record.artifact_id.startswith("automatic-mapping-parser-report-"):
            parser_report = ArelleParseReportV1.model_validate_json(raw)
            if (
                raw == canonical_bytes(parser_report.model_dump(mode="json"))
                and record.artifact_id
                == "automatic-mapping-parser-report-" + record.content_hash
                and set(record.dependency_hashes)
                == {
                    parser_report.source_content_hash,
                    parser_report.taxonomy_cache_hash,
                }
                and parser_report.source_content_hash not in missing
                and parser_report.taxonomy_cache_hash is not None
            ):
                taxonomy_refs = tuple(
                    ref
                    for ref in (*manifest.taxonomy_refs, *manifest.artifact_refs)
                    if "taxonomy" in ref.role
                )
                require_original_taxonomy(
                    parser_report.taxonomy_cache_hash,
                    taxonomy_refs,
                    {
                        ref.content_hash: payload(artifacts[ref.artifact_id])
                        for ref in taxonomy_refs
                    },
                    archive_checks=taxonomy_checks,
                )
                allowed.add(parser_report.taxonomy_cache_hash)
        elif record.artifact_id.startswith("sec-parser-action-result-"):
            result = read_action_result(raw)
            if (
                raw == canonical_bytes(result)
                and record.artifact_id == result.artifact_id
                and set(record.dependency_hashes)
                == {result.request.digest, result.report_content_hash}
            ):
                allowed.add(result.request.digest)
        elif record.artifact_id.startswith("automatic-release-input-"):
            signing_policy = input_policies[record.content_hash]
            allowed.update((manifest.manifest_digest, sha256_digest(signing_policy)))
        elif record.artifact_id.startswith("automatic-release-content-"):
            report = DataReleaseContentReportV1.model_validate_json(raw)
            content_request = content_requests.get(report.request_digest)
            if content_request is not None:
                expected_artifacts = tuple(
                    sorted(
                        {
                            ref.content_hash
                            for ref in (
                                *manifest.artifact_refs,
                                *manifest.taxonomy_refs,
                                *content_request.evidence_refs,
                                *(
                                    ref
                                    for review in content_request.mapping_reviews
                                    for ref in review.evidence_refs
                                ),
                            )
                        }
                    )
                )
                if (
                    raw == canonical_bytes(report)
                    and record.artifact_id
                    == "automatic-release-content-" + report.digest
                    and report.candidate_manifest_digest == manifest.manifest_digest
                    and report.checked_snapshot_ids == checks.snapshot_ids
                    and report.checked_fact_digests == checks.fact_digests
                    and report.checked_regulatory_evidence_digests
                    == checks.regulatory_evidence_digests
                    and report.checked_artifact_digests == expected_artifacts
                    and not report.market_policy_checks
                    and not report.checked_operating_forecast_digests
                    and not set(report.checked_artifact_digests).intersection(missing)
                ):
                    allowed.update((report.request_digest, manifest.manifest_digest))
        elif record.artifact_id.startswith("automatic-release-decision-"):
            release_decision = AutomaticDataReleaseDecisionV1.model_validate_json(raw)
            if (
                raw == canonical_bytes(release_decision)
                and record.artifact_id
                == "automatic-release-decision-" + sha256_digest(release_decision)
                and release_decision.input_digest in release_inputs
                and release_decision.status == "passed"
                and not release_decision.issue_codes
                and not release_decision.market_policy_digests
                and release_decision.regulatory_evidence_digests
                == checks.regulatory_evidence_digests
            ):
                allowed.update(checks.regulatory_evidence_digests)
        if not unresolved <= allowed:
            raise SnapshotError(
                "ANNUAL_TRANSFER_CONTENT_MISSING",
                "dependency lacks retained bytes or a verified annual semantic binding",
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
    case_id: RetainedAnnualCase,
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

    manifest_digest = ANNUAL_MANIFESTS[case_id]
    started = monotonic()
    with (
        metadata_operation_budget(remaining, _expired),
        tempfile.TemporaryDirectory(prefix="annual-retained-transfer-") as temporary,
    ):
        remaining()
        manifest = source.metadata.get_data_release_manifest(manifest_digest)
        verification = source.metadata.get_data_release_verification(manifest_digest)
        if (
            type(manifest) is not DataReleaseManifestV1
            or type(verification) is not DataReleaseVerificationV1
        ):
            raise SnapshotError(
                "ANNUAL_TRANSFER_PAIR", "pinned annual signed pair is unavailable"
            )
        if manifest.manifest_digest != manifest_digest:
            raise SnapshotError(
                "ANNUAL_TRANSFER_PAIR", "source returned another release"
            )
        verify_publication_pair(manifest, verification, trust_roots)
        source_membership = _membership(source, manifest, verification)
        snapshots: dict[str, SourceSnapshotV1] = {}
        facts: dict[str, CanonicalFactV1] = {}
        mappings: dict[str, CanonicalMappingV1] = {}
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
            for source_record in snapshot.source_records:
                hashes.add(source_record.content_hash)
                if source_record.parser_input_hash is not None:
                    hashes.add(source_record.parser_input_hash)
        for snapshot_reference in manifest.snapshot_refs:
            for fact_ref in snapshot_reference.facts:
                fact = source.metadata.get_fact(fact_ref.fact_id)
                facts[fact.fact_id] = fact
                hashes.add(fact.source.content_hash)
                account(fact)
        for mapping_reference in manifest.mapping_refs:
            mapping = source.metadata.get_mapping(mapping_reference.mapping_id)
            mappings[mapping_reference.mapping_id] = mapping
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
        mandatory_hashes = {
            *(record.content_hash for record in artifacts.values()),
            *(
                record.content_hash
                for snapshot in snapshots.values()
                for record in snapshot.source_records
            ),
            *(
                record.parser_input_hash
                for snapshot in snapshots.values()
                for record in snapshot.source_records
                if record.parser_input_hash is not None
            ),
            *(fact.source.content_hash for fact in facts.values()),
        }
        missing: set[str] = set()
        visited: set[str] = set()
        total_bytes = 0
        spool = Path(temporary)
        while hashes - visited:
            batch = tuple(sorted(hashes - visited)[:512])
            frontier = source.metadata.retained_content_metadata(batch)
            found = {item.content_hash for item in frontier.contents}
            missing.update(set(batch) - found)
            for record in frontier.artifacts:
                mandatory_hashes.add(record.content_hash)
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
        if missing.intersection(mandatory_hashes):
            raise SnapshotError(
                "ANNUAL_TRANSFER_CONTENT_MISSING",
                "required source or artifact bytes are unavailable",
            )
        _verify_missing_dependencies(
            missing,
            manifest=manifest,
            verification=verification,
            membership=source_membership,
            mappings=mappings,
            artifacts=artifacts,
            payload=lambda record: (
                spool / sha256_digest((record.content_hash, record.media_type))
            ).read_bytes(),
        )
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
            stored_publication = get(manifest_digest)
            if stored_publication is not None:
                _same(expected, stored_publication)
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
        _same(manifest, target.metadata.get_data_release_manifest(manifest_digest))
        _same(
            verification, target.metadata.get_data_release_verification(manifest_digest)
        )
        return {
            "protocol": "retained-annual-transfer.v1",
            "manifest_digest": manifest_digest,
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


@dataclass
class _RetainedOnly:
    policy: SecRequestPolicy

    def _request(self, uri: str, *, deadline_at: datetime | None = None) -> NoReturn:
        raise RuntimeError("retained transfer cannot acquire provider content")

    def validate_original_filing(
        self,
        request: OriginalValidationRequestV1,
        *,
        deadline_at: datetime,
        build_checks: ParserBuildChecks | None = None,
    ) -> NoReturn:
        raise RuntimeError("retained transfer cannot execute a parser")


def _owners(
    metadata: PostgresMetadataStore,
    root: Path,
    *,
    read_only: bool,
    request_policy: SecRequestPolicy,
) -> AnnualTransferOwners:
    content = PostgresContentStore(
        root,
        metadata,
        read_only=read_only,
        publication_access=configured_content_publication_access(),
    )
    artifacts = PostgresArtifactStore(metadata, content, read_only=read_only)
    execution = _RetainedOnly(request_policy)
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
    parser.add_argument(
        "--case",
        type=RetainedAnnualCase,
        choices=tuple(RetainedAnnualCase),
        required=True,
    )
    parser.add_argument("--source-content-root", type=Path, required=True)
    parser.add_argument("--target-content-root", type=Path, required=True)
    parser.add_argument("--source-readonly-role", required=True)
    parser.add_argument("--source-identity", required=True)
    parser.add_argument("--target-identity", required=True)
    parser.add_argument("--trust-roots", type=Path, required=True)
    parser.add_argument("--deadline-at", required=True)
    args = parser.parse_args()
    roots = DataReleaseTrustRootsV1.from_file(args.trust_roots)
    request_policy = SecRequestPolicy(
        user_agent=os.environ["FUNDAMENTAL_SEC_USER_AGENT"]
    )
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
                _owners(
                    source,
                    args.source_content_root,
                    read_only=True,
                    request_policy=request_policy,
                ),
                _owners(
                    target,
                    args.target_content_root,
                    read_only=False,
                    request_policy=request_policy,
                ),
                trust_roots=roots,
                deadline_at=deadline,
                source_identity=args.source_identity,
                target_identity=args.target_identity,
                case_id=args.case,
            )
    print(canonical_bytes(receipt).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
