"""Mapping evidence reuses immutable originals across fields and revisions."""

import json

from fundamental_service.automatic_mapping_runner import approve_mapping
from fundamental_service.serialization import sha256_digest
from test_automatic_mapping import case, MACHINE_KEY


def test_original_semantics_are_shared_only_within_the_same_resolution_scope(
    tmp_path, monkeypatch
):
    from fundamental_service import original_issuer
    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.mapping_input_storage import resolve_mapping_input

    request, store, roots, _ = case(tmp_path)
    receipt = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    raw = store.read(receipt.input_publication.artifact.artifact_id)
    calls = []
    original_digest = original_issuer._issuer_input_digest

    def observed(*args, **kwargs):
        calls.append(True)
        return original_digest(*args, **kwargs)

    monkeypatch.setattr(original_issuer, "_issuer_input_digest", observed)
    checks = original_issuer.OriginalIssuerEvidenceChecks()
    for _ in range(2):
        replayed = resolve_mapping_input(
            raw, AutomaticMappingRequestV1, artifacts=store, original_checks=checks
        )
        assert replayed == request
        assert sha256_digest(replayed) == receipt.input_digest
    assert len(calls) == 1
    resolve_mapping_input(
        raw,
        AutomaticMappingRequestV1,
        artifacts=store,
        original_checks=original_issuer.OriginalIssuerEvidenceChecks(),
    )
    assert len(calls) == 2


def test_a_successful_scope_does_not_admit_changed_original_claims(tmp_path):
    import pytest
    from pydantic import ValidationError

    from fundamental_service.original_issuer import (
        OriginalIssuerEvidenceChecks,
        OriginalIssuerEvidenceV1,
    )
    from fundamental_service.serialization import canonical_bytes

    request, _, _, _ = case(tmp_path)
    original = request.original
    checks = OriginalIssuerEvidenceChecks()
    raw = canonical_bytes(original)
    assert OriginalIssuerEvidenceV1.model_validate_json(raw, context=checks) == original
    for mutation in ("identity", "input_digest", "report", "status", "output_digest"):
        changed = json.loads(raw)
        if mutation == "identity":
            changed["identity"]["issuer_id"] = "0000000999"
        elif mutation == "input_digest":
            changed["input_digest"] = "0" * 64
        elif mutation == "report":
            changed["report"]["facts"][0]["value"] = "changed"
        elif mutation == "status":
            changed["status"] = "refused"
        changed["output_digest"] = sha256_digest(
            {key: value for key, value in changed.items() if key != "output_digest"}
        )
        if mutation == "output_digest":
            changed["output_digest"] = "0" * 64
        for _ in range(2):
            with pytest.raises(ValidationError):
                OriginalIssuerEvidenceV1.model_validate_json(
                    canonical_bytes(changed), context=checks
                )
    assert OriginalIssuerEvidenceV1.model_validate_json(raw, context=checks) == original


def test_serialized_validation_claims_cannot_supply_a_verified_scope(
    tmp_path, monkeypatch
):
    from fundamental_service import original_issuer
    from fundamental_service.serialization import canonical_bytes

    request, _, _, _ = case(tmp_path)
    original_digest = original_issuer._issuer_input_digest
    calls = []

    def observed(*args, **kwargs):
        calls.append(True)
        return original_digest(*args, **kwargs)

    monkeypatch.setattr(original_issuer, "_issuer_input_digest", observed)
    for _ in range(2):
        original_issuer.OriginalIssuerEvidenceV1.model_validate_json(
            canonical_bytes(request.original),
            context={
                "validated": True,
                "output_digest": request.original.output_digest,
            },
        )
    assert len(calls) == 2


def test_original_scope_preserves_timezone_refusal_after_canonical_digest_match(
    tmp_path,
):
    import pytest
    from pydantic import ValidationError

    from fundamental_service.original_issuer import (
        OriginalIssuerEvidenceChecks,
        OriginalIssuerEvidenceV1,
    )
    from fundamental_service.serialization import canonical_bytes

    request, _, _, _ = case(tmp_path)
    original = request.original
    checks = OriginalIssuerEvidenceChecks()
    raw = canonical_bytes(original)
    OriginalIssuerEvidenceV1.model_validate_json(raw, context=checks)
    naive = original.model_copy(
        update={"decision_at": original.decision_at.replace(tzinfo=None)}
    )
    assert sha256_digest(naive) == sha256_digest(original)
    for context in (None, checks):
        with pytest.raises(ValidationError, match="must include a timezone"):
            OriginalIssuerEvidenceV1.model_validate_json(
                naive.model_dump_json(), context=context
            )


def test_resolving_an_envelope_validates_its_complete_original_once(
    tmp_path, monkeypatch
):
    from fundamental_service import original_issuer
    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.mapping_input_storage import resolve_mapping_input

    request, store, roots, _ = case(tmp_path)
    receipt = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    raw = store.read(receipt.input_publication.artifact.artifact_id)
    calls = []
    original_digest = original_issuer._issuer_input_digest

    def observed(*args, **kwargs):
        calls.append(True)
        return original_digest(*args, **kwargs)

    monkeypatch.setattr(original_issuer, "_issuer_input_digest", observed)
    replayed = resolve_mapping_input(raw, AutomaticMappingRequestV1, artifacts=store)
    assert replayed == request
    assert sha256_digest(replayed) == receipt.input_digest
    assert len(calls) == 1


def test_fields_and_revisions_share_one_original_without_inline_reports(tmp_path):
    request, store, roots, _ = case(tmp_path)
    requests = (
        request,
        request.model_copy(update={"source_revision": "b" * 40}),
        request.model_copy(
            update={
                "proposal": request.proposal.model_copy(
                    update={"normalized_field": "unsupported-role"}
                )
            }
        ),
    )
    references = []
    for item in requests:
        receipt = approve_mapping(
            item, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
        )
        raw = store.read(receipt.input_publication.artifact.artifact_id)
        envelope = json.loads(raw)
        assert envelope["protocol"] == "fundamental.mapping-input-artifact.v2"
        assert "original" not in envelope["request"]
        assert envelope["input_digest"] == sha256_digest(item)
        reference = envelope["original_ref"]
        references.append(reference)
        assert reference["content_hash"] == sha256_digest(
            item.original.report.model_dump(mode="json")
        )
        assert len(raw) < len(store.read(reference["artifact_id"]))
    assert references[0] == references[1] == references[2]


def test_report_reuse_is_independent_of_evidence_set(tmp_path):
    from fundamental_service.data_releases import ArtifactRefV1

    request, store, roots, _ = case(tmp_path)
    first = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    extra = store.put_bytes_with_receipt("additional-proof", b"additional proof")
    ref = ArtifactRefV1(
        artifact_id=extra.artifact.artifact_id,
        content_hash=extra.artifact.content_hash,
        media_type=extra.artifact.media_type,
        role="additional-proof",
    )
    changed = request.model_copy(
        update={
            "evidence_refs": tuple(
                sorted((*request.evidence_refs, ref), key=lambda r: r.artifact_id)
            )
        }
    )
    second = approve_mapping(
        changed, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )

    def original(receipt):
        return json.loads(store.read(receipt.input_publication.artifact.artifact_id))[
            "original_ref"
        ]

    assert original(first) == original(second)


def test_retained_inline_input_still_replays(tmp_path):
    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.mapping_input_storage import resolve_mapping_input
    from fundamental_service.serialization import canonical_bytes

    request, store, _, _ = case(tmp_path)
    assert (
        resolve_mapping_input(
            canonical_bytes(request), AutomaticMappingRequestV1, artifacts=store
        )
        == request
    )


def test_shared_original_is_checked_against_its_digest_and_semantic_input(tmp_path):
    import pytest

    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.data_releases import DataReleaseError
    from fundamental_service.mapping_input_storage import resolve_mapping_input
    from fundamental_service.serialization import canonical_bytes
    from fundamental_service.source_errors import SnapshotError

    request, store, roots, _ = case(tmp_path)
    receipt = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    raw = store.read(receipt.input_publication.artifact.artifact_id)
    envelope = json.loads(raw)
    reference = envelope["original_ref"]
    record = store.get(reference["artifact_id"])
    path = store._artifact_path(record.content_hash, record.media_type)
    original = path.read_bytes()
    path.write_bytes(b"corrupt")
    with pytest.raises(SnapshotError, match="failed verification"):
        resolve_mapping_input(raw, AutomaticMappingRequestV1, artifacts=store)
    path.unlink()
    with pytest.raises(SnapshotError, match="bytes are unavailable"):
        resolve_mapping_input(raw, AutomaticMappingRequestV1, artifacts=store)
    path.write_bytes(original)
    envelope["original_ref"]["content_hash"] = "0" * 64
    with pytest.raises(DataReleaseError) as error:
        resolve_mapping_input(
            canonical_bytes(envelope), AutomaticMappingRequestV1, artifacts=store
        )
    assert error.value.code == "MAPPING_ORIGINAL_HASH_MISMATCH"
    envelope["original_ref"] = reference | {"content_hash": record.content_hash}
    envelope["request"]["source_revision"] = "f" * 40
    with pytest.raises(DataReleaseError) as error:
        resolve_mapping_input(
            canonical_bytes(envelope), AutomaticMappingRequestV1, artifacts=store
        )
    assert error.value.code == "MAPPING_INPUT_IDENTITY_MISMATCH"


def test_valuation_date_change_reuses_the_same_parser_report(tmp_path):
    from datetime import timedelta

    from fundamental_service.original_issuer import evaluate_original_issuer

    request, store, roots, _ = case(tmp_path)
    original = request.original
    later = request.model_copy(
        update={
            "original": evaluate_original_issuer(
                original.report,
                source=original.source,
                decision_at=original.decision_at + timedelta(seconds=1),
            )
        }
    )
    references = []
    for item in (request, later):
        receipt = approve_mapping(
            item, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
        )
        references.append(
            json.loads(store.read(receipt.input_publication.artifact.artifact_id))[
                "original_ref"
            ]
        )
    assert sha256_digest(request) != sha256_digest(later)
    assert references[0] == references[1]


def test_batch_children_share_the_report_and_repeat_without_writes(tmp_path):
    from fundamental_service.automatic_mapping_runner import approve_mapping_batch
    from test_automatic_mapping_batch import batch_case
    from test_issuer_operating_release import inventory

    request, store, roots = batch_case(tmp_path)
    first = approve_mapping_batch(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    publications = [
        first.input_publication,
        *(r.input_publication for r in first.mapping_receipts),
    ]
    references = {
        json.loads(store.read(p.artifact.artifact_id))["original_ref"]["content_hash"]
        for p in publications
    }
    assert len(references) == 1
    before = inventory(store.root)
    second = approve_mapping_batch(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    assert not second.wrote
    assert inventory(store.root) == before


def test_batch_reader_shares_semantics_and_v1_identity_only_in_its_operation(
    tmp_path, monkeypatch
):
    from fundamental_service import original_issuer
    from fundamental_service.automatic_mapping_batch import (
        AutomaticMappingBatchRequestV1,
    )
    from fundamental_service.mapping_input_identity import MappingInputDigests
    from fundamental_service.mapping_input_storage import read_mapping_batch_input
    from test_automatic_mapping_batch import batch_case, run_batch

    request, store, roots = batch_case(tmp_path)
    receipt = run_batch(request, store, roots)
    digest_original = original_issuer._issuer_input_digest
    calls = []

    def observed(*args, **kwargs):
        calls.append(True)
        return digest_original(*args, **kwargs)

    monkeypatch.setattr(original_issuer, "_issuer_input_digest", observed)
    for operation in range(2):
        originals = original_issuer.OriginalIssuerEvidenceChecks()
        identities = MappingInputDigests()
        reports = []
        for _ in range(3):
            ref, actual = read_mapping_batch_input(
                receipt.input_digest,
                AutomaticMappingBatchRequestV1,
                artifacts=store,
                original_checks=originals,
                input_digests=identities,
            )
            assert actual == request
            assert ref.artifact_id == receipt.input_publication.artifact.artifact_id
            assert ref.content_hash == receipt.input_publication.artifact.content_hash
            assert identities.input_digest(actual) == sha256_digest(request)
            reports.append(actual.original.report)
        assert all(report is reports[0] for report in reports)
        assert len(calls) == operation + 1


def test_warm_batch_reader_rejects_changed_report_bytes_and_metadata(tmp_path):
    import pytest

    from fundamental_service.automatic_mapping_batch import (
        AutomaticMappingBatchRequestV1,
    )
    from fundamental_service.data_releases import DataReleaseError
    from fundamental_service.mapping_input_identity import MappingInputDigests
    from fundamental_service.mapping_input_storage import read_mapping_batch_input
    from fundamental_service.original_issuer import OriginalIssuerEvidenceChecks
    from fundamental_service.source_errors import SnapshotError
    from test_automatic_mapping_batch import batch_case, run_batch

    request, store, roots = batch_case(tmp_path)
    receipt = run_batch(request, store, roots)
    originals, identities = OriginalIssuerEvidenceChecks(), MappingInputDigests()

    def read():
        return read_mapping_batch_input(
            receipt.input_digest,
            AutomaticMappingBatchRequestV1,
            artifacts=store,
            original_checks=originals,
            input_digests=identities,
        )

    read()
    envelope = json.loads(store.read(receipt.input_publication.artifact.artifact_id))
    reference = envelope["original_ref"]
    record = store.get(reference["artifact_id"])
    path = store._artifact_path(record.content_hash, record.media_type)
    raw = path.read_bytes()
    path.write_bytes(b"changed source report")
    with pytest.raises(SnapshotError, match="failed verification"):
        read()
    path.write_bytes(raw)
    assert read()[1] == request
    store.invalidate(reference["artifact_id"])
    with pytest.raises(DataReleaseError, match="valid retained evidence"):
        read()


def test_original_semantic_key_eviction_requires_fresh_validation(
    tmp_path, monkeypatch
):
    from datetime import timedelta

    from fundamental_service import original_issuer
    from fundamental_service.serialization import canonical_bytes

    request, _, _, _ = case(tmp_path)
    first = request.original
    second = original_issuer.evaluate_original_issuer(
        first.report,
        source=first.source,
        decision_at=first.decision_at + timedelta(seconds=1),
    )
    digest_original = original_issuer._issuer_input_digest
    calls = []

    def observed(*args, **kwargs):
        calls.append(True)
        return digest_original(*args, **kwargs)

    monkeypatch.setattr(original_issuer, "_issuer_input_digest", observed)
    for limit in (0, 1):
        checks = original_issuer.OriginalIssuerEvidenceChecks(
            max_verified_entries=limit
        )
        for original in (first, second, first):
            actual = original_issuer.OriginalIssuerEvidenceV1.model_validate_json(
                canonical_bytes(original), context=checks
            )
            assert actual == original
            assert len(checks._verified) <= limit
    assert len(calls) == 6


def test_substituted_report_and_unknown_envelope_version_are_rejected(tmp_path):
    import pytest
    from pydantic import ValidationError

    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.mapping_input_storage import resolve_mapping_input
    from fundamental_service.serialization import canonical_bytes

    request, store, roots, _ = case(tmp_path / "first")
    other, _, _, _ = case(tmp_path / "other", observation_changes={"value": "999"})
    receipt = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    envelope = json.loads(store.read(receipt.input_publication.artifact.artifact_id))
    replacement = store.put_with_receipt(
        "different-report",
        other.original.report.model_dump(mode="json"),
        dependency_hashes=tuple(
            sorted(
                value
                for value in {
                    other.original.report.source_content_hash,
                    other.original.report.taxonomy_cache_hash,
                }
                if value
            )
        ),
    )
    envelope["original_ref"].update(
        artifact_id=replacement.artifact.artifact_id,
        content_hash=replacement.artifact.content_hash,
    )
    with pytest.raises(ValidationError, match="issuer evidence digest mismatch"):
        resolve_mapping_input(
            canonical_bytes(envelope), AutomaticMappingRequestV1, artifacts=store
        )
    envelope["protocol"] = "fundamental.mapping-input-artifact.v999"
    with pytest.raises(ValidationError):
        resolve_mapping_input(
            canonical_bytes(envelope), AutomaticMappingRequestV1, artifacts=store
        )


def test_invalidated_shared_report_cannot_replay_valid_input(tmp_path):
    import pytest

    from fundamental_service.automatic_mapping import AutomaticMappingRequestV1
    from fundamental_service.data_releases import DataReleaseError
    from fundamental_service.mapping_input_storage import resolve_mapping_input
    from fundamental_service.original_issuer import OriginalIssuerEvidenceChecks

    request, store, roots, _ = case(tmp_path)
    receipt = approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    raw = store.read(receipt.input_publication.artifact.artifact_id)
    reference = json.loads(raw)["original_ref"]
    checks = OriginalIssuerEvidenceChecks()
    resolve_mapping_input(
        raw, AutomaticMappingRequestV1, artifacts=store, original_checks=checks
    )
    store.invalidate(reference["artifact_id"])
    with pytest.raises(DataReleaseError, match="valid retained"):
        resolve_mapping_input(
            raw, AutomaticMappingRequestV1, artifacts=store, original_checks=checks
        )


def test_interleaved_batch_counts_the_shared_report_write(tmp_path, monkeypatch):
    from fundamental_service.automatic_mapping_runner import approve_mapping_batch
    from test_automatic_mapping_batch import batch_case

    request, store, roots = batch_case(tmp_path)
    publish = store.put_bytes_with_receipt
    interleaved = False

    def publish_with_contender(artifact_id, *args, **kwargs):
        nonlocal interleaved
        publication = publish(artifact_id, *args, **kwargs)
        if (
            artifact_id.startswith("automatic-mapping-parser-report-")
            and not interleaved
        ):
            assert publication.wrote
            interleaved = True
            other = approve_mapping_batch(
                request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
            )
            assert other.wrote
        return publication

    monkeypatch.setattr(store, "put_bytes_with_receipt", publish_with_contender)
    receipt = approve_mapping_batch(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    assert interleaved and receipt.wrote
    assert receipt.parser_report_publication.wrote
    assert not receipt.input_publication.wrote
    assert not receipt.decision_publication.wrote
