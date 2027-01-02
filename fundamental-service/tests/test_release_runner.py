import base64
import hashlib
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fundamental_service.contracts import (
    CanonicalFactV1,
    IdentityV1,
    PeriodType,
    QualityStatus,
    SourceProvenanceV1,
    SourceRecordV1,
    SourceRole,
    SourceSnapshotV1,
    XbrlContextV1,
)
from fundamental_service.data_releases import (
    REQUIRED_DATA_RELEASE_GATES,
    ArtifactRefV1,
    DataReleaseError,
    DataReleaseManifestV1,
    DataReleaseTrustRootsV1,
    FactRefV1,
    MappingRefV1,
    SnapshotRefV1,
    sign_data_release_verification,
    sign_mapping_review_evidence,
)
from fundamental_service.facts import (
    CanonicalMappingV1,
    FilesystemCanonicalFactRepository,
    canonical_fact_digest,
)
from fundamental_service.release_runner import DataReleaseCanaryRunner, main
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.snapshots import FilesystemSnapshotRepository


class _Snapshots:
    def __init__(self, snapshot: SourceSnapshotV1) -> None:
        self.snapshot = snapshot

    def get(self, snapshot_id: str) -> SourceSnapshotV1:
        assert snapshot_id == self.snapshot.snapshot_id
        return self.snapshot


class _Facts:
    def __init__(self, fact: CanonicalFactV1) -> None:
        self.fact = fact

    def list(self):
        return (self.fact,)

    def get(self, fact_id):
        assert fact_id == self.fact.fact_id
        return self.fact


class _Mappings:
    def __init__(self, mapping: CanonicalMappingV1) -> None:
        self.mapping = mapping

    def get_mapping(self, mapping_id: str) -> CanonicalMappingV1:
        assert mapping_id == self.mapping.decision_id
        return self.mapping


class _Artifacts:
    def __init__(self, content: bytes) -> None:
        self.content = content
        self.content_hash = hashlib.sha256(content).hexdigest()

    def read(self, artifact_id: str) -> bytes:
        assert artifact_id == "release-evidence"
        return self.content

    def get(self, artifact_id):
        from fundamental_service.replay import ArtifactRecordV1

        return ArtifactRecordV1(
            artifact_id=artifact_id,
            content_hash=self.content_hash,
            media_type="application/json",
        )


def _fact() -> CanonicalFactV1:
    available = datetime(2026, 1, 1, tzinfo=UTC)
    period_start = datetime(2025, 1, 1).date()
    period_end = datetime(2025, 12, 31).date()
    return CanonicalFactV1(
        contract_version="fundamental.v1",
        fact_id="fact-revenue",
        issuer_id="CIK1",
        security_id="COMMON",
        concept="us-gaap:Revenues",
        normalized_field="revenue",
        value=Decimal(100),
        unit="USD",
        scale=0,
        currency="USD",
        period_start=period_start,
        period_end=period_end,
        context=XbrlContextV1(
            concept_qname="us-gaap:Revenues",
            period_type=PeriodType.DURATION,
            start_date=period_start,
            end_date=period_end,
            unit_qname="iso4217:USD",
            measure="iso4217:USD",
            entity_scope="consolidated",
            consolidation_scope="consolidated",
            context_id="ctx-revenue",
        ),
        security_scope="COMMON",
        as_of=available,
        available_at=available,
        filed_at=available,
        captured_at=datetime(2026, 1, 2, tzinfo=UTC),
        accession_number="0000000001-25-000001",
        filing_version="original",
        taxonomy_version="us-gaap-2025",
        source=SourceProvenanceV1(
            source_url="https://www.sec.gov/Archives/fixture.htm",
            content_hash="a" * 64,
            source_role=SourceRole.FILING,
            captured_at=datetime(2026, 1, 2, tzinfo=UTC),
            available_at=available,
            filed_at=available,
            accession_number="0000000001-25-000001",
            parser_version="arelle-2.47.4",
            taxonomy_version="us-gaap-2025",
            terms_reference="SEC fair access policy",
        ),
        quality=QualityStatus.VERIFIED,
        mapping_decision_id="mapping-revenue",
        mapping_confidence="high",
    )


def _candidate():
    fact = _fact()
    mapping = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="mapping-revenue",
        source_concept="us-gaap:Revenues",
        normalized_field="revenue",
        mapping_version="mapping-v1",
        confidence="high",
        reviewer="independent-reviewer",
        reviewed_at=datetime(2026, 1, 2, tzinfo=UTC),
        status="approved",
    )
    snapshot_payload = {
        "contract_version": "fundamental.v1",
        "snapshot_id": "snapshot-release",
        "identity": IdentityV1(
            issuer_id="CIK1",
            issuer_name="Example Corp",
            domicile="US",
            reporting_basis="us-gaap",
            security_id="COMMON",
            share_class="common",
            currency="USD",
        ),
        "valuation_timestamp": datetime(2026, 1, 3, tzinfo=UTC),
        "captured_at": datetime(2026, 1, 2, tzinfo=UTC),
        "source_records": (
            SourceRecordV1(
                source_id="filing",
                uri="https://www.sec.gov/Archives/fixture.htm",
                role=SourceRole.FILING,
                available_at=datetime(2026, 1, 1, tzinfo=UTC),
                captured_at=datetime(2026, 1, 2, tzinfo=UTC),
                http_status=200,
                media_type="text/html",
                terms_reference="SEC fair access policy",
                content_hash="a" * 64,
                parser_version="arelle-2.47.4",
            ),
        ),
        "parser_version": "arelle-2.47.4",
        "policy_version": "policy-v1",
        "coverage_status": QualityStatus.VERIFIED,
    }
    provisional = SourceSnapshotV1.model_construct(
        **snapshot_payload,
        manifest_digest="0" * 64,
    )
    snapshot = SourceSnapshotV1(
        **snapshot_payload,
        manifest_digest=sha256_digest(
            provisional.model_dump(exclude={"manifest_digest", "snapshot_id"})
        ),
    )
    fact_ref = FactRefV1(
        fact_id=fact.fact_id, fact_digest=sha256_digest(fact.model_dump(mode="json"))
    )
    snapshot_ref = SnapshotRefV1(
        snapshot_id=snapshot.snapshot_id,
        manifest_digest=snapshot.manifest_digest,
        facts=(fact_ref,),
        fact_set_digest=sha256_digest((fact_ref,)),
    )
    artifact_content = b"release-evidence-v1"
    artifact_ref = ArtifactRefV1(
        artifact_id="release-evidence",
        content_hash=hashlib.sha256(artifact_content).hexdigest(),
        media_type="application/json",
        role="quality-evidence",
    )
    payload = {
        "profile_id": "sec-public-pit-v1",
        "release_id": "release-canary",
        "created_at": datetime(2026, 1, 3, tzinfo=UTC),
        "snapshot_refs": (snapshot_ref,),
        "mapping_refs": (
            MappingRefV1(
                mapping_id=mapping.decision_id,
                mapping_digest=sha256_digest(mapping.model_dump(mode="json")),
            ),
        ),
        "taxonomy_refs": (artifact_ref,),
        "parser_version": "arelle-2.47.4",
        "quality_profile_digest": "c" * 64,
        "required_fields": ("revenue",),
        "artifact_refs": (artifact_ref,),
    }
    manifest = DataReleaseManifestV1(**payload, manifest_digest=sha256_digest(payload))
    reviewer_key = Ed25519PrivateKey.from_private_bytes(b"reviewer-key".ljust(32, b"0"))
    review = sign_mapping_review_evidence(
        {
            "mapping_id": mapping.decision_id,
            "mapping_digest": payload["mapping_refs"][0].mapping_digest,
            "author_id": "mapping-builder",
            "reviewer_id": "mapping-reviewer",
            "reviewed_at": datetime(2026, 1, 3, tzinfo=UTC),
            "evidence_refs": (artifact_ref,),
            "fixture_digest": sha256_digest({"fixture": "revenue"}),
        },
        reviewer_key,
    )
    verifier_key = Ed25519PrivateKey.from_private_bytes(b"verifier-key".ljust(32, b"0"))
    verification = sign_data_release_verification(
        {
            "manifest_digest": manifest.manifest_digest,
            "verification_suite_digest": "d" * 64,
            "source_revision": "1" * 40,
            "verification_run_id": "canary-test-run",
            "workflow_identity": "local://release-canary",
            "verifier_id": "canary-verifier",
            "passed_gate_ids": tuple(sorted(REQUIRED_DATA_RELEASE_GATES)),
            "evidence_refs": (artifact_ref,),
            "mapping_reviews": (review,),
        },
        verifier_key,
    )
    trust_roots = DataReleaseTrustRootsV1(
        verifiers={
            "canary-verifier": {
                "workflow_identity": "local://release-canary",
                "public_key_ed25519_base64": base64.b64encode(
                    verifier_key.public_key().public_bytes_raw()
                ).decode(),
                "verification_suite_digest": "d" * 64,
            }
        },
        mapping_reviewers={
            "mapping-reviewer": base64.b64encode(
                reviewer_key.public_key().public_bytes_raw()
            ).decode()
        },
    )
    return (
        manifest,
        verification,
        _Snapshots(snapshot),
        _Facts(fact),
        _Mappings(mapping),
        _Artifacts(artifact_content),
        trust_roots,
    )


def test_release_canary_replays_exact_digests_without_activation() -> None:
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )

    first = runner.validate(manifest, verification)
    second = runner.validate(manifest, verification)

    assert first.canary_digest == second.canary_digest
    assert first.candidate_manifest_digest == manifest.manifest_digest
    assert first.checked_snapshot_ids == ("snapshot-release",)
    assert len(first.checked_fact_digests) == 1


def _history_candidate(
    tmp_path: Path, transform=None, *, conflicting=False, wrong_digest=False
):
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    current = facts.fact
    older = current.model_copy(
        update={
            "fact_id": "fact-revenue-2024",
            "period_start": datetime(2024, 1, 1).date(),
            "period_end": datetime(2024, 12, 31).date(),
            "value": Decimal(90),
            "context": current.context.model_copy(
                update={
                    "context_id": "ctx-revenue-2024",
                    "start_date": datetime(2024, 1, 1).date(),
                    "end_date": datetime(2024, 12, 31).date(),
                }
            ),
        }
    )
    if transform is not None:
        older = transform(older, snapshots.snapshot)
    historical = (older, current)
    if conflicting:
        historical += (
            older.model_copy(update={"fact_id": "conflict-2024", "value": Decimal(91)}),
        )
    repository = FilesystemCanonicalFactRepository(tmp_path / "facts")
    for fact in historical:
        repository.publish(fact)
    references = tuple(
        FactRefV1(
            fact_id=fact.fact_id,
            fact_digest="0" * 64
            if wrong_digest and fact == older
            else canonical_fact_digest(fact),
        )
        for fact in historical
    )
    snapshot_ref = manifest.snapshot_refs[0].model_copy(
        update={"facts": references, "fact_set_digest": sha256_digest(references)}
    )
    manifest_payload = manifest.model_dump(exclude={"manifest_digest"})
    manifest_payload["snapshot_refs"] = (snapshot_ref,)
    manifest = DataReleaseManifestV1(
        **manifest_payload, manifest_digest=sha256_digest(manifest_payload)
    )
    verification_payload = verification.model_dump(
        exclude={"verification_digest", "signature"}
    )
    verification_payload["manifest_digest"] = manifest.manifest_digest
    verification = sign_data_release_verification(
        verification_payload,
        Ed25519PrivateKey.from_private_bytes(b"verifier-key".ljust(32, b"0")),
    )
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=repository,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )

    return runner, manifest, verification, repository


def test_release_canary_retains_all_declared_annual_periods(tmp_path: Path) -> None:
    runner, manifest, verification, repository = _history_candidate(tmp_path)
    report = runner.validate(manifest, verification)

    assert report.checked_fact_digests == tuple(
        sorted(canonical_fact_digest(fact) for fact in repository.list())
    )


@pytest.mark.parametrize("concept", ["us-gaap:Revenues", "us-gaap:SalesRevenueNet"])
def test_release_canary_isolated_from_other_mapping_interpretations(
    tmp_path: Path, concept: str
) -> None:
    runner, manifest, verification, repository = _history_candidate(tmp_path)
    before = runner.validate(manifest, verification)
    current = repository.get("fact-revenue")
    repository.publish(
        current.model_copy(
            update={
                "fact_id": "other-mapping-revenue",
                "mapping_decision_id": "other-mapping",
                "concept": concept,
                "context": current.context.model_copy(
                    update={"concept_qname": concept}
                ),
                "value": Decimal(999),
            }
        )
    )

    after = runner.validate(manifest, verification)

    assert after == before
    assert repository.get("other-mapping-revenue").value == Decimal(999)


@pytest.mark.parametrize("newer", [False, True], ids=["conflict", "newer-winner"])
def test_release_canary_rejects_undeclared_candidates_in_released_mapping(
    tmp_path: Path, newer: bool
) -> None:
    runner, manifest, verification, repository = _history_candidate(tmp_path)
    current = repository.get("fact-revenue")
    updates = {"fact_id": "undeclared-revenue", "value": Decimal(999)}
    if newer:
        available = current.available_at + timedelta(days=1)
        updates.update(
            available_at=available,
            filed_at=available,
            source=current.source.model_copy(
                update={"available_at": available, "filed_at": available}
            ),
        )
    repository.publish(current.model_copy(update=updates))

    with pytest.raises(DataReleaseError) as caught:
        runner.validate(manifest, verification)

    assert caught.value.code == (
        "DATA_RELEASE_FACT_MISMATCH" if newer else "DATA_RELEASE_CANARY_FAILED"
    )


@pytest.mark.parametrize(
    "transform",
    [
        lambda fact, snapshot: fact.model_copy(
            update={"available_at": snapshot.valuation_timestamp + timedelta(days=1)}
        ),
        lambda fact, snapshot: fact.model_copy(update={"issuer_id": "CIK2"}),
        lambda fact, snapshot: fact.model_copy(
            update={"source": fact.source.model_copy(update={"content_hash": "b" * 64})}
        ),
        lambda fact, snapshot: fact.model_copy(
            update={"mapping_decision_id": "unreleased-mapping"}
        ),
        lambda fact, snapshot: fact.model_copy(
            update={"is_amendment": True, "amendment_scope": "unknown"}
        ),
    ],
    ids=[
        "future",
        "foreign-issuer",
        "foreign-source",
        "unreleased-mapping",
        "unknown-amendment",
    ],
)
def test_release_canary_rejects_ineligible_older_history(tmp_path, transform):
    runner, manifest, verification, _ = _history_candidate(tmp_path, transform)
    with pytest.raises(DataReleaseError):
        runner.validate(manifest, verification)


@pytest.mark.parametrize(
    "kwargs",
    [{"conflicting": True}, {"wrong_digest": True}],
    ids=["conflict", "corrupt-digest"],
)
def test_release_canary_rejects_conflicting_or_corrupt_older_history(tmp_path, kwargs):
    runner, manifest, verification, _ = _history_candidate(tmp_path, **kwargs)
    with pytest.raises(DataReleaseError):
        runner.validate(manifest, verification)


def test_release_canary_ignores_point_in_time_selection_annotations() -> None:
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    facts.fact = facts.fact.model_copy(
        update={
            "rejected_candidates": ("fact-older",),
            "point_in_time_policy": "pit-v1",
            "selection_reason": "latest_available_after_fact_key_point_in_time_selection",
        }
    )
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )

    report = runner.validate(manifest, verification)

    assert report.checked_fact_digests == (canonical_fact_digest(facts.fact),)


def test_release_canary_blocks_artifact_hash_mismatch() -> None:
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    artifacts.content = b"tampered"
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )

    with pytest.raises(DataReleaseError, match="failed hash verification") as error:
        runner.validate(manifest, verification)
    assert error.value.code == "DATA_RELEASE_ARTIFACT_HASH_MISMATCH"


def test_release_canary_blocks_point_in_time_fact_mismatch() -> None:
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    facts.fact = facts.fact.model_copy(update={"value": Decimal(101)})
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )

    with pytest.raises(DataReleaseError) as error:
        runner.validate(manifest, verification)
    assert error.value.code == "DATA_RELEASE_FACT_MISMATCH"


@pytest.mark.parametrize("corruption", [None, "signature", "digest", "envelope"])
def test_cli_reads_canonical_json_and_repeats_or_refuses_tampering(
    tmp_path, capsys, corruption, monkeypatch
):
    from fundamental_service import release_runner
    from fundamental_service.capabilities.source.source_admission import (
        SourceUsePolicyV1,
    )

    selected = SourceUsePolicyV1(policy_version="synthetic-revoked-catalog-v1")
    source_use_file = tmp_path / "source-use-policy.json"
    source_use_file.write_text(selected.model_dump_json())
    monkeypatch.setenv("FUNDAMENTAL_SOURCE_USE_POLICY_FILE", str(source_use_file))
    monkeypatch.setenv("FUNDAMENTAL_SOURCE_USE_POLICY_DIGEST", selected.digest)
    original_runner = DataReleaseCanaryRunner

    def runner(**kwargs):
        assert kwargs["source_use_policy"] == selected
        return original_runner(**kwargs)

    monkeypatch.setattr(release_runner, "DataReleaseCanaryRunner", runner)
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    FilesystemSnapshotRepository(tmp_path / "snapshots").publish(snapshots.snapshot)
    FilesystemCanonicalFactRepository(tmp_path / "facts").publish(facts.fact)
    mapping_root = tmp_path / "mappings"
    mapping_root.mkdir()
    (mapping_root / f"{mappings.mapping.decision_id}.json").write_bytes(
        canonical_bytes(mappings.mapping)
    )
    artifact_store = ArtifactStore(tmp_path / "artifacts")
    artifact_store.put_bytes_with_receipt(
        "release-evidence", artifacts.content, media_type="application/json"
    )
    trust_file = tmp_path / "trust-roots.json"
    trust_file.write_bytes(canonical_bytes(roots))
    expected = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    ).validate(manifest, verification)
    payload = json.loads(
        canonical_bytes({"manifest": manifest, "verification": verification})
    )
    if corruption == "signature":
        payload["verification"]["signature"] = base64.b64encode(
            b"invalid".ljust(64, b"0")
        ).decode()
    elif corruption == "digest":
        payload["manifest"]["manifest_digest"] = "0" * 64
    elif corruption == "envelope":
        payload["unexpected"] = True
    candidate_file = tmp_path / "candidate.json"
    candidate_file.write_bytes(canonical_bytes(payload))
    argv = [
        "--candidate",
        str(candidate_file),
        "--snapshots-root",
        str(tmp_path / "snapshots"),
        "--facts-root",
        str(tmp_path / "facts"),
        "--mappings-root",
        str(mapping_root),
        "--artifacts-root",
        str(tmp_path / "artifacts"),
        "--trust-roots",
        str(trust_file),
    ]
    if corruption is not None:
        assert main(argv) == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "data release canary failed:" in captured.err
        return
    assert main(argv) == 0
    first = capsys.readouterr()
    assert first.err == ""
    assert first.out == canonical_bytes(expected).decode() + "\n"
    assert main(argv) == 0
    assert capsys.readouterr() == first


@pytest.mark.parametrize("repeats", (1, 4, 16))
def test_release_verifies_repeated_reference_bytes_once_per_operation(repeats):
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )
    reads = []
    read = artifacts.read

    def observed(artifact_id):
        reads.append(artifact_id)
        return read(artifact_id)

    artifacts.read = observed
    fanout = verification.model_copy(
        update={"mapping_reviews": verification.mapping_reviews * repeats}
    )
    runner._verify_artifacts(manifest, fanout)
    assert reads == ["release-evidence"]
    runner._verify_artifacts(manifest, fanout)
    assert reads == ["release-evidence", "release-evidence"]
    artifacts.content = b"damaged immutable evidence"
    with pytest.raises(DataReleaseError) as error:
        runner._verify_artifacts(manifest, fanout)
    assert error.value.code == "DATA_RELEASE_ARTIFACT_HASH_MISMATCH"


def test_repeated_release_reference_still_requires_each_declared_media_type():
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )
    wrong = manifest.artifact_refs[0].model_copy(
        update={"media_type": "application/octet-stream"}
    )
    manifest = manifest.model_copy(update={"artifact_refs": (wrong,)})
    with pytest.raises(DataReleaseError) as error:
        runner._verify_artifacts(manifest, verification)
    assert error.value.code == "ARTIFACT_EVIDENCE_INVALID"


@pytest.mark.parametrize(
    "failure", (OSError("metadata unavailable"), RuntimeError("database unavailable"))
)
def test_release_retains_adapter_failure_after_byte_verification(monkeypatch, failure):
    import fundamental_service.release_runner as release

    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )
    sha256 = release.hashlib.sha256

    def unavailable(_):
        raise failure

    def observed(raw=b"", *args, **kwargs):
        result = sha256(raw, *args, **kwargs)
        if raw is artifacts.content:
            artifacts.get = unavailable
        return result

    monkeypatch.setattr(release.hashlib, "sha256", observed)
    with pytest.raises(DataReleaseError) as error:
        runner._verify_artifacts(manifest, verification)
    assert error.value.code == "DATA_RELEASE_ARTIFACT_UNAVAILABLE"


@pytest.mark.parametrize("change_at", range(2, 11))
@pytest.mark.parametrize(
    "change",
    (
        {"status": "invalidated"},
        {"retention": "operational_cache"},
        {"dependency_hashes": ("0" * 64,)},
    ),
)
def test_release_refuses_metadata_mutation_at_any_reference_boundary(change_at, change):
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )
    get = artifacts.get
    calls = 0

    def current(artifact_id):
        nonlocal calls
        calls += 1
        record = get(artifact_id)
        return record.model_copy(update=change) if calls >= change_at else record

    artifacts.get = current
    fanout = verification.model_copy(
        update={"mapping_reviews": verification.mapping_reviews * 16}
    )
    with pytest.raises(DataReleaseError) as error:
        runner._verify_artifacts(manifest, fanout)
    assert error.value.code in {
        "ARTIFACT_EVIDENCE_INVALID",
        "ARTIFACT_EVIDENCE_CHANGED",
    }


def test_one_canary_reuses_build_proof_but_the_next_verifier_is_independent(
    monkeypatch,
):
    from fundamental_service import release_runner as owner

    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    runner = DataReleaseCanaryRunner(
        snapshot_repository=snapshots,
        fact_repository=facts,
        mapping_reader=mappings,
        artifact_reader=artifacts,
        trust_roots=roots,
    )
    consume = runner._verify_automatic_mappings
    current = owner.require_current_parser_action_refs
    snapshots = runner._verify_snapshots_and_facts
    scopes = []

    def mapping(*args, evidence_checks):
        scopes.append(evidence_checks)
        return consume(*args, evidence_checks=evidence_checks)

    def boundary(*args, build_checks, **kwargs):
        assert build_checks is scopes[-1].builds
        return current(*args, build_checks=build_checks, **kwargs)

    def snapshot_checks(*args, taxonomy_checks):
        assert taxonomy_checks is scopes[-1].taxonomies
        return snapshots(*args, taxonomy_checks=taxonomy_checks)

    monkeypatch.setattr(runner, "_verify_automatic_mappings", mapping)
    monkeypatch.setattr(owner, "require_current_parser_action_refs", boundary)
    monkeypatch.setattr(runner, "_verify_snapshots_and_facts", snapshot_checks)
    assert runner.validate(manifest, verification) == runner.validate(
        manifest, verification
    )
    assert len(scopes) == 2 and scopes[0] is not scopes[1]
