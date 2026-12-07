"""Run read-only cash continuation controls against an installed annual release."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import shutil
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from decimal import Decimal, localcontext
from pathlib import Path

from pydantic import ValidationError

from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.artifact_evidence import (
    EvidenceArtifactReader,
    retained_artifact_operation,
)
from fundamental_service.data_releases import (
    ArtifactRefV1,
    DataReleaseError,
    DataReleaseManifestV1,
    FactRefV1,
    SnapshotRefV1,
)
from fundamental_service.facts import canonical_fact_digest
from fundamental_service.replay import ArtifactRecordV1
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.statement_cash_contracts import StatementCashProvedV2
from fundamental_service.statement_contracts import StatementProjectionInputV1
from fundamental_service.statement_preparation import AnnualStatementPreparationResultV1
from fundamental_service.statement_releases import (
    STATEMENT_RELEASE_ROLE,
    StatementReleaseEnvelopeV1,
    read_statement_release,
    verify_statement_release_membership,
)

ACTIVITY_ROWS = ("operating_cash_flow", "investing_cash_flow")


@dataclass(frozen=True)
class InMemoryEnvelope:
    original: EvidenceArtifactReader
    record: ArtifactRecordV1
    payload: bytes

    def get(self, artifact_id: str) -> ArtifactRecordV1:
        if artifact_id == self.record.artifact_id:
            return self.record
        return self.original.get(artifact_id)

    def read(self, artifact_id: str) -> bytes:
        if artifact_id == self.record.artifact_id:
            return self.payload
        return self.original.read(artifact_id)

    @contextmanager
    def retained_read_operation(
        self, artifact_ids: tuple[str, ...]
    ) -> Iterator[InMemoryEnvelope]:
        originals = tuple(
            identity for identity in artifact_ids if identity != self.record.artifact_id
        )
        with retained_artifact_operation(self.original, originals) as reader:
            yield replace(self, original=reader)


def retain(path: Path, payload: bytes) -> None:
    with path.open("xb") as file:
        file.write(payload)


def balanced_activity_claim(
    proof: StatementCashProvedV2, projection: StatementProjectionInputV1
) -> tuple[dict, dict[str, Decimal], dict]:
    old_digest = sha256_digest(proof)
    witnesses = {
        evidence.fact.normalized_field: evidence
        for evidence in projection.facts
        if evidence.cash_proof_ref is not None
        and evidence.cash_proof_ref.proof_digest == old_digest
        and evidence.fact.normalized_field in ACTIVITY_ROWS
    }
    if set(witnesses) != set(ACTIVITY_ROWS):
        raise ValueError("balanced control requires two reported activity rows")
    observations = {}
    values = {}
    details = {}
    with localcontext() as arithmetic:
        arithmetic.prec = 100
        delta = Decimal(1).scaleb(
            -min(witnesses[row].fact.decimals or 0 for row in ACTIVITY_ROWS)
        )
        for row, offset in zip(ACTIVITY_ROWS, (delta, -delta), strict=True):
            item = witnesses[row]
            reference = item.cash_proof_ref
            fact = item.fact
            if reference is None or not isinstance(fact.value, Decimal):
                raise ValueError("balanced control requires exact numeric proof inputs")
            changed = fact.value + offset
            if changed == fact.value:
                raise ValueError("balanced control must change both activity inputs")
            observations[reference.observation_digest] = changed
            values[fact.fact_id] = changed
            details[row] = {
                "fact_id": fact.fact_id,
                "original_value": fact.value,
                "substituted_value": changed,
                "delta": offset,
            }
    payload = proof.model_dump(mode="python")
    for observation in payload["observations"]:
        identity = observation["observation_digest"]
        if identity in observations:
            observation["value"] = observations[identity]
    return payload, values, details


def omit_member_row(proof: StatementCashProvedV2) -> tuple[dict, dict]:
    placed = {placement.row_digest for placement in proof.placements}
    for member in proof.members:
        if len(member.covered_row_digests) < 2:
            continue
        for row_digest in member.covered_row_digests:
            if row_digest in placed:
                continue
            payload = proof.model_dump(mode="python")
            for candidate in payload["members"]:
                if candidate["member_digest"] == member.member_digest:
                    candidate["covered_row_digests"] = tuple(
                        digest
                        for digest in member.covered_row_digests
                        if digest != row_digest
                    )
            payload["covered_row_digests"] = tuple(
                digest for digest in proof.covered_row_digests if digest != row_digest
            )
            return payload, {
                "member_digest": member.member_digest,
                "removed_row_digest": row_digest,
            }
    raise ValueError("member control requires a covered row without a placement")


def omit_occurrence(proof: StatementCashProvedV2) -> tuple[dict, dict]:
    placed = {
        binding.structure_ordinal
        for placement in proof.placements
        for binding in placement.occurrence_bindings
    }
    for member in proof.members:
        if len(member.occurrence_ordinals) < 2:
            continue
        for ordinal in member.occurrence_ordinals:
            if ordinal in placed:
                continue
            payload = proof.model_dump(mode="python")
            for candidate in payload["members"]:
                if candidate["member_digest"] == member.member_digest:
                    candidate["occurrence_ordinals"] = tuple(
                        item for item in member.occurrence_ordinals if item != ordinal
                    )
            return payload, {
                "member_digest": member.member_digest,
                "removed_structure_ordinal": ordinal,
            }
    raise ValueError(
        "occurrence control requires a member occurrence without a placement"
    )


def changed_projection(
    original: StatementProjectionInputV1,
    genuine: StatementCashProvedV2,
    claim: dict,
    values: dict[str, Decimal],
) -> StatementProjectionInputV1:
    proof = StatementCashProvedV2.model_validate(claim)
    old_digest = sha256_digest(genuine)
    proof_digest = sha256_digest(proof)
    if proof_digest == old_digest:
        raise ValueError("substitution must change the actual proof")
    payload = original.model_dump(mode="python")
    for evidence in payload["facts"]:
        reference = evidence.get("cash_proof_ref")
        if reference is not None and reference["proof_digest"] == old_digest:
            reference["proof_digest"] = proof_digest
        fact = evidence["fact"]
        if fact["fact_id"] in values:
            fact["value"] = values[fact["fact_id"]]
    payload["cash_evidence"] = tuple(
        proof if item == genuine else item for item in original.cash_evidence
    )
    return StatementProjectionInputV1.model_validate(payload)


def rebound_manifest(
    original: DataReleaseManifestV1,
    record: ArtifactRecordV1,
    projection: StatementProjectionInputV1,
    substituted_ids: set[str],
) -> DataReleaseManifestV1:
    refs = {
        evidence.fact.fact_id: FactRefV1(
            fact_id=evidence.fact.fact_id,
            fact_digest=canonical_fact_digest(evidence.fact),
        )
        for evidence in projection.facts
        if evidence.fact.fact_id in substituted_ids
    }
    snapshots = []
    for snapshot in original.snapshot_refs:
        facts = tuple(refs.get(item.fact_id, item) for item in snapshot.facts)
        snapshots.append(
            SnapshotRefV1(
                snapshot_id=snapshot.snapshot_id,
                manifest_digest=snapshot.manifest_digest,
                facts=facts,
                fact_set_digest=sha256_digest(facts),
            )
        )
    envelope_ref = ArtifactRefV1(
        artifact_id=record.artifact_id,
        content_hash=record.content_hash,
        media_type=record.media_type,
        role=STATEMENT_RELEASE_ROLE,
    )
    artifacts = tuple(
        sorted(
            (
                envelope_ref if ref.role == STATEMENT_RELEASE_ROLE else ref
                for ref in original.artifact_refs
            ),
            key=lambda ref: (ref.artifact_id, ref.role),
        )
    )
    payload = original.model_dump(mode="python", exclude={"manifest_digest"})
    payload.update(
        release_id="annual-statement-release-" + record.content_hash,
        snapshot_refs=tuple(snapshots),
        artifact_refs=artifacts,
    )
    return DataReleaseManifestV1.model_validate(
        dict(payload, manifest_digest=sha256_digest(payload))
    )


def verify_unchanged_reconciliations(
    original: StatementReleaseEnvelopeV1,
    changed: StatementReleaseEnvelopeV1,
    substituted_ids: set[str],
) -> tuple[str, ...]:
    left = original.statements.reconciliations
    right = changed.statements.reconciliations
    if tuple(
        item.model_dump(exclude={"cash_evidence_digest"}) for item in left
    ) != tuple(item.model_dump(exclude={"cash_evidence_digest"}) for item in right):
        raise ValueError("control changes an owning reconciliation result")
    return tuple(
        item.check_id
        for item in right
        if item.statement == "cash_flow"
        and item.status == "passed"
        and substituted_ids <= set(item.input_fact_ids)
    )


async def run(
    publication_path: Path, evidence_dir: Path, source_revision: str
) -> bytes:
    from fundamental_service.app import app

    evidence_dir.mkdir()
    helper = Path(__file__).read_bytes()
    publication_raw = publication_path.read_bytes()
    retain(evidence_dir / "helper.py", helper)
    retain(evidence_dir / "publication.json", publication_raw)
    publication = AnnualStatementPreparationResultV1.model_validate_json(
        publication_raw
    )
    async with app.router.lifespan_context(app):
        application = app.state.application
        artifacts = application.artifact_store
        manifest = application.metadata_store.get_published_data_release_manifest(
            publication.response.data_release_manifest_digest
        )
        genuine = read_statement_release(manifest, artifacts=artifacts)
        if genuine is None or genuine.statements != publication.response.statements:
            raise ValueError("the installed release differs from the cold publication")
        (genuine_ref,) = tuple(
            ref for ref in manifest.artifact_refs if ref.role == STATEMENT_RELEASE_ROLE
        )
        genuine_record = artifacts.get(genuine_ref.artifact_id)
        genuine_raw = artifacts.read(genuine_ref.artifact_id)
        retain(evidence_dir / "genuine-manifest.json", canonical_bytes(manifest))
        retain(evidence_dir / "genuine-envelope.json", genuine_raw)
        owners = dict(
            originals=application.statement_originals,
            content=application.content_store,
            snapshots=application.snapshot_repository,
            facts=application.fact_repository,
            mappings=application.metadata_store,
            source_revision=source_revision,
        )
        checks = verify_statement_release_membership(
            manifest,
            genuine,
            artifacts=artifacts,
            **owners,
        )
        retain(evidence_dir / "genuine-reproduction.json", canonical_bytes(checks))
        (proof,) = tuple(
            item
            for item in genuine.projection.cash_evidence
            if isinstance(item, StatementCashProvedV2)
            and any(
                column.original_accession == item.source.accession_number
                and column.period_end == item.source.period_end
                for column in genuine.projection.columns
            )
        )
        balanced, values, amounts = balanced_activity_claim(proof, genuine.projection)
        member, omitted_row = omit_member_row(proof)
        occurrence, omitted_ordinal = omit_occurrence(proof)
        results = []
        for name, payload, replacements, details in (
            ("balanced_activities", balanced, values, amounts),
            ("omitted_member_row", member, {}, omitted_row),
            ("omitted_occurrence", occurrence, {}, omitted_ordinal),
        ):
            directory = evidence_dir / name
            directory.mkdir()
            retain(directory / "claim.json", canonical_bytes(payload))
            try:
                projection = changed_projection(
                    genuine.projection, proof, payload, replacements
                )
                submitted = StatementReleaseEnvelopeV1(
                    original_preparation=genuine.original_preparation,
                    mapping_version=genuine.mapping_version,
                    projection=projection,
                    statements=project_annual_statements(
                        projection,
                        executable_digest=genuine.projection.profile.executable_digest,
                    ),
                )
            except ValidationError as error:
                retain(
                    directory / "unexpected-validation.json",
                    error.json(include_url=False).encode(),
                )
                raise
            unchanged = verify_unchanged_reconciliations(
                genuine, submitted, set(replacements)
            )
            if replacements and not unchanged:
                raise ValueError(
                    "balanced control needs an unchanged passed relation using both substitutions"
                )
            raw = canonical_bytes(submitted)
            assert submitted.statements.statement_id != genuine.statements.statement_id
            content_hash = hashlib.sha256(raw).hexdigest()
            record = genuine_record.model_copy(
                update={
                    "artifact_id": "annual-statement-release-input-" + content_hash,
                    "content_hash": content_hash,
                }
            )
            requested_manifest = rebound_manifest(
                manifest, record, projection, set(replacements)
            )
            retain(directory / "envelope.json", raw)
            retain(directory / "manifest.json", canonical_bytes(requested_manifest))
            retain(directory / "artifact-record.json", canonical_bytes(record))
            assert requested_manifest.manifest_digest != manifest.manifest_digest
            test_artifacts = InMemoryEnvelope(artifacts, record, raw)
            reread = read_statement_release(
                requested_manifest, artifacts=test_artifacts
            )
            if reread != submitted:
                raise ValueError(
                    "the rebound envelope differs from its validated bytes"
                )
            try:
                verify_statement_release_membership(
                    requested_manifest,
                    submitted,
                    artifacts=test_artifacts,
                    **owners,
                )
            except DataReleaseError as error:
                result = {
                    "control": name,
                    "owner": "verify_statement_release_membership",
                    "issue_code": error.code,
                    "reason": str(error),
                    "details": details,
                    "unchanged_passed_relations_using_substitutions": unchanged
                    if replacements
                    else (),
                    "genuine_proof_digest": sha256_digest(proof),
                    "substituted_proof_digest": sha256_digest(payload),
                    "envelope_digest": content_hash,
                    "manifest_digest": requested_manifest.manifest_digest,
                    "statement_id": submitted.statements.statement_id,
                }
                retain(directory / "refusal.json", canonical_bytes(result))
                if error.code != "STATEMENT_CASH_FACT_PROOF_MISMATCH":
                    raise RuntimeError(
                        f"{name} reached unexpected owning guard {error.code}"
                    ) from error
                results.append(result)
            else:
                raise RuntimeError(
                    f"{name} was incorrectly accepted by the release owner"
                )
        after_manifest = application.metadata_store.get_published_data_release_manifest(
            publication.response.data_release_manifest_digest
        )
        if (
            after_manifest != manifest
            or artifacts.read(genuine_ref.artifact_id) != genuine_raw
        ):
            raise RuntimeError(
                "the genuine installed release changed during the controls"
            )
    report = canonical_bytes(
        {
            "protocol": "cash-continuation-release-tamper-controls-v1",
            "source_revision": source_revision,
            "helper_sha256": hashlib.sha256(helper).hexdigest(),
            "publication_sha256": hashlib.sha256(publication_raw).hexdigest(),
            "genuine_manifest_digest": manifest.manifest_digest,
            "genuine_envelope_digest": genuine_ref.content_hash,
            "genuine_proof_digest": sha256_digest(proof),
            "genuine_reproduction": checks,
            "rebound_controls": results,
        }
    )
    retain(evidence_dir / "report.json", report)
    return report


def main() -> None:
    installed = shutil.which("fundamental-prepare-statements")
    if installed is None:
        raise ValueError("installed annual console script is absent")
    sys.path[0] = str(Path(installed).parent)
    sys.path.insert(0, "/app")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publication", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    args = parser.parse_args()
    sys.stdout.buffer.write(
        asyncio.run(run(args.publication, args.evidence_dir, args.source_revision))
    )


if __name__ == "__main__":
    main()
