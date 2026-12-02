from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.fiscal_candidate_contracts import (
    FiscalCandidateSourceReplayRefV1,
    FiscalOwnerCorrectnessV1,
    FiscalPrepareCandidateCommandV2,
    FiscalPreparedCorrectnessV1,
)
from fundamental_service.fiscal_source_closure import (
    FiscalArtifactRead,
    FiscalClosureReadBudget,
    _CLOSURE_BUDGET,
    fiscal_closure_value_digest,
    fiscal_closure_read_operation,
    read_fiscal_artifact_bytes,
)
from fundamental_service.fiscal_validation_contracts import FiscalRetainedInputBindingV1
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.snapshots import SnapshotError


def reference(role="fiscal-discovery"):
    return ArtifactRefV1(
        artifact_id="fixture:" + role,
        role=role,
        content_hash="1" * 64,
        media_type="application/json",
    )


def test_command_v2_has_a_distinct_locator_from_the_retained_v1_identity():
    command = FiscalPrepareCandidateCommandV2(
        command_id="same-human-command",
        discovery_ref=reference(),
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
    )
    assert command.locator_digest != sha256_digest(
        ("fundamental.prepare-fiscal-candidate.v1", command.command_id)
    )
    assert (
        command.artifact_id("fiscal-statement-candidate-v3")
        != "fiscal-statement-candidate-v2:" + command.locator_digest
    )
    with pytest.raises(ValidationError):
        FiscalPrepareCandidateCommandV2.model_validate(
            command.model_dump()
            | {"protocol": "fundamental.prepare-fiscal-candidate.v1"}
        )


@pytest.mark.parametrize(
    "mutation", ["missing_origin", "unknown_origin", "missing_basis_source"]
)
def test_retained_input_contract_refuses_incomplete_or_unknown_origins(mutation):
    origin = {
        "kind": "normalized",
        "integrity_role": "normalized_content",
        "content": {"digest": "2" * 64, "media_type": "text/html", "byte_length": 10},
    }
    staged = {"relative_name": "filing.htm", "origin": origin}
    payload = {
        "source_validation_ref": reference("fiscal-original-validation").model_dump(),
        "source_contract_digest": "3" * 64,
        "inputs": [
            {
                "representation": "normalized",
                "action_result_ref": reference(
                    "sec-parser-action-result-v2"
                ).model_dump(),
                "files": [staged],
            }
        ],
    }
    if mutation == "missing_origin":
        del staged["origin"]
    elif mutation == "unknown_origin":
        origin["kind"] = "unclassified_transform"
    else:
        del payload["source_validation_ref"]
    with pytest.raises(ValidationError):
        FiscalRetainedInputBindingV1.model_validate(payload)


def test_correctness_refuses_unknown_owner_and_duplicate_owner_use_path():
    owner = {
        "owner": "mapping",
        "use_path": "source/0",
        "root_ref": reference().model_dump(),
        "contract_digest": "a" * 64,
        "executable_digest": "b" * 64,
        "policy_digest": "c" * 64,
        "input_footprint_digest": "d" * 64,
    }
    payload = {
        "candidate_content_digest": "e" * 64,
        "closure_contract_digest": "f" * 64,
        "owners": [owner, owner],
    }
    with pytest.raises(ValidationError):
        FiscalPreparedCorrectnessV1.model_validate(payload)
    with pytest.raises(ValidationError):
        FiscalPreparedCorrectnessV1.model_validate(
            payload | {"owners": [owner | {"owner": "unowned"}]}
        )


def test_candidate_value_leaves_refuse_assignment_and_preserve_canonical_bytes():
    owner = {
        "owner": "mapping",
        "use_path": "source/0",
        "root_ref": reference().model_dump(mode="json"),
        "contract_digest": "a" * 64,
        "executable_digest": "b" * 64,
        "policy_digest": "c" * 64,
        "input_footprint_digest": "d" * 64,
    }
    values = (
        (
            FiscalCandidateSourceReplayRefV1,
            {
                "source_validation_ref": reference().model_dump(mode="json"),
                "input_binding_ref": reference("binding").model_dump(mode="json"),
            },
            "input_binding_ref",
            reference("replacement"),
        ),
        (FiscalOwnerCorrectnessV1, owner, "use_path", "source/1"),
        (
            FiscalPreparedCorrectnessV1,
            {
                "protocol": "fundamental.fiscal-prepared-correctness.v1",
                "candidate_content_digest": "e" * 64,
                "closure_contract_digest": "f" * 64,
                "owners": [owner],
            },
            "candidate_content_digest",
            "0" * 64,
        ),
    )
    for model, payload, field, replacement in values:
        expected = canonical_bytes(payload)
        value = model.model_validate_json(expected)
        assert canonical_bytes(value) == expected
        assert sha256_digest(value) == sha256_digest(payload)
        with pytest.raises(ValidationError) as frozen:
            setattr(value, field, replacement)
        assert frozen.value.errors()[0]["type"] == "frozen_instance"
        assert canonical_bytes(value) == expected
        restored = model.model_validate_json(expected)
        assert canonical_bytes(restored) == expected
        assert sha256_digest(restored) == sha256_digest(payload)


def _bounded_read(store, identity, maximum_bytes, checked):
    if checked:
        return store.read_bounded_checked(
            identity, before=lambda record: maximum_bytes
        )[1]
    return store.read_bounded(identity, maximum_bytes=maximum_bytes)


@pytest.mark.parametrize("checked", (False, True))
def test_bounded_artifact_read_checks_full_bytes_and_refuses_overflow(
    tmp_path, checked
):
    store = ArtifactStore(tmp_path)
    payload = b'{"exact":"bytes"}'
    store.put_bytes_with_receipt("fixture", payload, media_type="application/json")
    assert _bounded_read(store, "fixture", len(payload), checked) == payload
    with pytest.raises(SnapshotError, match="bound"):
        _bounded_read(store, "fixture", len(payload) - 1, checked)
    record = store.get("fixture")
    store._artifact_path(record.content_hash, record.media_type).write_bytes(
        b"x" * len(payload)
    )
    with pytest.raises(SnapshotError, match="differ"):
        _bounded_read(store, "fixture", len(payload), checked)


@pytest.mark.parametrize("adapter", ("filesystem", "postgres", "scoped"))
@pytest.mark.parametrize("outcome", ("present", "absent", "refused"))
def test_checked_adapter_calls_policy_once_before_consuming_body(
    tmp_path, monkeypatch, adapter, outcome
):
    from contextlib import nullcontext
    from threading import get_ident

    from fundamental_service.metadata import (
        PostgresArtifactStore,
        PostgresContentStore,
        _BoundedArtifactObservation,
        _RetainedArtifactMetadata,
    )

    store = ArtifactStore(tmp_path / "artifacts")
    record = store.put("fixture", {"value": 1})
    raw = store.read("fixture")
    observed = None if outcome == "absent" else record
    events = []
    caller_thread = get_ident()

    class Metadata:
        def _bounded_artifact_before(self, identity):
            return _BoundedArtifactObservation(
                canonical_bytes(observed) if observed is not None else None, len(raw)
            )

        def _bounded_artifact_after(
            self, identity, *, content_hash, media_type, after_lease=None
        ):
            assert (content_hash, media_type) == (
                record.content_hash,
                record.media_type,
            )
            return self._bounded_artifact_before(identity)

        def retained_artifact_records(self, identities):
            return (
                {
                    "fixture": _RetainedArtifactMetadata(
                        canonical_bytes(record), len(raw)
                    )
                }
                if "fixture" in identities and observed is not None
                else {}
            )

        def content_byte_length(self, digest, *, media_type):
            return len(raw)

    if adapter == "filesystem":
        if observed is None:
            store = ArtifactStore(tmp_path / "absent")
        body_owner = store
        body_method = "_read_bounded_record"
    else:
        metadata = Metadata()
        content = PostgresContentStore(tmp_path / "content", metadata)
        content._filesystem.put(raw, media_type=record.media_type)
        store = PostgresArtifactStore(metadata, content).as_read_only()
        body_owner = store._content._filesystem
        body_method = "get_bounded"
    body = getattr(body_owner, body_method)

    def consume(*args, **kwargs):
        events.append("body")
        return body(*args, **kwargs)

    monkeypatch.setattr(body_owner, body_method, consume)

    def before(current):
        assert get_ident() == caller_thread
        assert current == observed
        events.append("policy")
        if outcome == "refused":
            raise SnapshotError("POLICY_REFUSED", "controlled policy refusal")
        return len(raw)

    with store.scoped_read_operation() if adapter == "scoped" else nullcontext():
        if outcome == "present":
            assert store.read_bounded_checked("fixture", before=before) == (record, raw)
            assert events == ["policy", "body"]
        else:
            with pytest.raises(SnapshotError) as refused:
                store.read_bounded_checked("fixture", before=before)
            assert refused.value.code == (
                "ARTIFACT_NOT_FOUND" if outcome == "absent" else "POLICY_REFUSED"
            )
            assert events == ["policy"]


@pytest.mark.parametrize("refuse", (False, True))
def test_checked_publication_reader_preserves_budget_and_policy_failure(
    tmp_path, refuse
):
    from fundamental_service.fiscal_source_validation import _FiscalEvidencePublications

    store = ArtifactStore(tmp_path)
    record = store.put("fixture", {"value": 1})
    raw = store.read("fixture")
    events = []

    def budget():
        events.append("budget")
        return 60.0

    def before(current):
        assert current == record
        events.append("policy")
        if refuse:
            raise SnapshotError("POLICY_REFUSED", "controlled policy refusal")
        return len(raw)

    reader = _FiscalEvidencePublications(store, budget)
    if refuse:
        with pytest.raises(SnapshotError) as refused:
            reader.read_bounded_checked("fixture", before=before)
        assert refused.value.code == "POLICY_REFUSED"
        assert events == ["budget", "policy"]
    else:
        assert reader.read_bounded_checked("fixture", before=before) == (record, raw)
        assert events == ["budget", "policy", "budget"]


def test_absence_can_only_transition_through_this_invocations_actual_own_receipt(
    tmp_path,
):
    store = ArtifactStore(tmp_path)
    reader = FiscalArtifactRead(store, lambda: 1.0)
    reader.expect("owned", reader.current("owned"))
    own = store.put_with_receipt("owned", {"value": 1})
    reader.accept_own_publication(own, canonical_bytes({"value": 1}))
    reader.check_bodies()
    assert reader.input_footprint_digest
    foreign = FiscalArtifactRead(store, lambda: 1.0)
    foreign.expect("foreign", None)
    store.put_with_receipt("foreign", {"value": 2})
    duplicate = store.put_with_receipt("foreign", {"value": 2})
    with pytest.raises(SnapshotError, match="own write"):
        foreign.accept_own_publication(duplicate, canonical_bytes({"value": 2}))
    with pytest.raises(SnapshotError, match="metadata changed"):
        foreign.check_current()


def test_nested_canonical_reads_share_the_eight_mib_operation_bound(tmp_path):
    store = ArtifactStore(tmp_path)
    store.put_bytes_with_receipt(
        "one", b"x" * (5 * 1024 * 1024), media_type="application/json"
    )
    store.put_bytes_with_receipt(
        "two", b"y" * (3 * 1024 * 1024 - 1024), media_type="application/json"
    )
    with fiscal_closure_read_operation():
        reader = FiscalArtifactRead(store, lambda: 1.0)
        assert len(reader.read("one")) == 5 * 1024 * 1024
        with fiscal_closure_read_operation():
            assert len(reader.for_consumer().read("two")) == 3 * 1024 * 1024 - 1024
        reader.check_bodies()


def test_nested_canonical_five_plus_four_mib_still_refuses_at_eight_mib(tmp_path):
    store = ArtifactStore(tmp_path)
    store.put_bytes_with_receipt(
        "one", b"x" * (5 * 1024 * 1024), media_type="application/json"
    )
    store.put_bytes_with_receipt(
        "two", b"y" * (4 * 1024 * 1024), media_type="application/json"
    )
    with fiscal_closure_read_operation():
        reader = FiscalArtifactRead(store, lambda: 1.0)
        assert len(reader.read("one")) == 5 * 1024 * 1024
        with fiscal_closure_read_operation():
            with pytest.raises(SnapshotError, match="exceeds read bound"):
                reader.for_consumer().read("two")


def test_nested_canonical_bodies_metadata_and_footprints_share_eight_mib():
    with fiscal_closure_read_operation():
        budget = _CLOSURE_BUDGET.get()
        assert budget is not None
        budget.consume(("body", "quarter"), 5 * 1024 * 1024)
        budget.consume(("metadata", "retained"), 2 * 1024 * 1024)
        with fiscal_closure_read_operation():
            fiscal_closure_value_digest(("owner",), "x" * (1024 * 1024 - 4))
            with pytest.raises(SnapshotError, match="bound"):
                fiscal_closure_value_digest(("overflow",), "x")


@pytest.mark.parametrize("remaining", [None, 8 * 1024 * 1024, 1024 * 1024])
def test_derived_read_refuses_registered_overflow_before_body_read(remaining):
    from contextlib import nullcontext

    class RegisteredPort:
        def read(self, identity):
            raise AssertionError("derived reads must always be bounded")

        def read_bounded(self, identity, *, maximum_bytes):
            assert identity == "oversized"
            assert maximum_bytes == (
                1024 * 1024 if remaining == 1024 * 1024 else 8 * 1024 * 1024
            )
            raise SnapshotError(
                "FISCAL_CLOSURE_LIMIT", "registered derived body exceeds read bound"
            )

    operation = (
        fiscal_closure_read_operation() if remaining is not None else nullcontext()
    )
    with operation:
        if remaining is not None:
            budget = _CLOSURE_BUDGET.get()
            assert budget is not None
            budget.consume(("canonical", "already-read"), 8 * 1024 * 1024 - remaining)
        with pytest.raises(SnapshotError, match="registered derived body"):
            read_fiscal_artifact_bytes(RegisteredPort(), "oversized")


def test_derived_body_limit_cannot_be_bypassed_by_direct_budget_consumption():
    budget = FiscalClosureReadBudget()
    budget.consume(("body", "within"), 8 * 1024 * 1024)
    with pytest.raises(SnapshotError, match="bound"):
        budget.consume(("body", "oversized"), 8 * 1024 * 1024 + 1)


def test_aggregate_entry_limit_includes_each_distinct_owner_footprint():
    budget = FiscalClosureReadBudget()
    for index in range(4096):
        budget.consume(("owner", str(index)), 0)
    with pytest.raises(SnapshotError, match="bound"):
        budget.consume(("owner", "extra"), 0)


@pytest.mark.parametrize("length", [None, 100])
def test_registered_bounded_content_refuses_before_reading_bytes_and_never_repairs(
    tmp_path, length
):
    from fundamental_service.metadata import PostgresContentStore

    class Metadata:
        def content_byte_length(self, digest, *, media_type):
            if length is None:
                raise SnapshotError(
                    "CONTENT_REGISTRATION_UNAVAILABLE", "registration missing"
                )
            return length

        def register_content(self, *args, **kwargs):
            raise AssertionError("bounded read must not repair registration")

    class Filesystem:
        def get_bounded(self, *args, **kwargs):
            raise AssertionError("rejected registration must not read bytes")

    root = tmp_path / "content"
    root.mkdir()
    store = PostgresContentStore(root, Metadata(), read_only=True)
    store._filesystem_view = Filesystem()
    with pytest.raises(SnapshotError):
        store.get_bounded("a" * 64, media_type="application/json", maximum_bytes=10)


def test_current_records_refuses_first_mismatch_before_decoding_later_bad_record(
    tmp_path,
):
    from types import SimpleNamespace

    from fundamental_service.data_releases import DataReleaseError
    from fundamental_service.metadata import (
        PostgresArtifactStore,
        PostgresContentStore,
        _RetainedArtifactMetadata,
    )

    record = ArtifactStore(tmp_path / "artifacts").put("first", {"value": 1})
    entries = {
        "first": _RetainedArtifactMetadata(
            canonical_bytes(record.model_copy(update={"status": "invalidated"})), 11
        ),
        "later": _RetainedArtifactMetadata(b"not-json", 0),
    }
    metadata = SimpleNamespace(retained_artifact_records=lambda ids: entries)
    artifacts = PostgresArtifactStore(
        metadata, PostgresContentStore(tmp_path / "content", metadata)
    )
    with pytest.raises(DataReleaseError) as changed:
        artifacts.require_current_records(
            (("first", record), ("later", None)), check_deadline=lambda: None
        )
    assert changed.value.code == "ARTIFACT_EVIDENCE_CHANGED"
    entries["first"] = _RetainedArtifactMetadata(canonical_bytes(record), 11)
    with pytest.raises(ValidationError):
        artifacts.require_current_records(
            (("first", record), ("later", None)), check_deadline=lambda: None
        )


@pytest.mark.parametrize(
    "after_length, expected_code",
    [(None, "CONTENT_REGISTRATION_UNAVAILABLE"), (99, "CONTENT_METADATA_MISMATCH")],
)
@pytest.mark.parametrize("checked", (False, True))
def test_bounded_artifact_refuses_registration_before_decoding_after_metadata(
    tmp_path, after_length, expected_code, checked
):
    from types import SimpleNamespace

    from fundamental_service.metadata import (
        PostgresArtifactStore,
        PostgresContentStore,
        _BoundedArtifactObservation,
    )

    raw = b'{"value":1}'
    record = ArtifactStore(tmp_path / "artifacts").put("retained", {"value": 1})
    metadata = SimpleNamespace(
        _bounded_artifact_before=lambda identity: _BoundedArtifactObservation(
            canonical_bytes(record), len(raw)
        ),
        _bounded_artifact_after=lambda identity, **pair: _BoundedArtifactObservation(
            b"not-json", after_length
        ),
    )
    content = PostgresContentStore(tmp_path / "content", metadata)
    content._filesystem.put(raw, media_type=record.media_type)
    artifacts = PostgresArtifactStore(metadata, content)
    with pytest.raises(SnapshotError) as refused:
        _bounded_read(artifacts, record.artifact_id, len(raw), checked)
    assert refused.value.code == expected_code


@pytest.mark.parametrize("checked", (False, True))
def test_bounded_artifact_refuses_actual_length_before_after_metadata_lookup(
    tmp_path, checked
):
    from types import SimpleNamespace

    from fundamental_service.metadata import (
        PostgresArtifactStore,
        PostgresContentStore,
        _BoundedArtifactObservation,
    )

    raw = b'{"value":1}'
    record = ArtifactStore(tmp_path / "artifacts").put("retained", {"value": 1})

    def unavailable(*args, **kwargs):
        raise AssertionError("actual length mismatch must refuse before after lookup")

    metadata = SimpleNamespace(
        _bounded_artifact_before=lambda identity: _BoundedArtifactObservation(
            canonical_bytes(record), len(raw) + 1
        ),
        _bounded_artifact_after=unavailable,
    )
    content = PostgresContentStore(tmp_path / "content", metadata)
    content._filesystem.put(raw, media_type=record.media_type)
    artifacts = PostgresArtifactStore(metadata, content)
    with pytest.raises(SnapshotError) as refused:
        _bounded_read(artifacts, record.artifact_id, len(raw) + 1, checked)
    assert refused.value.code == "CONTENT_METADATA_MISMATCH"


def test_readonly_canary_refuses_missing_configuration_and_retained_network_gaps():
    from fundamental_service.fiscal_release_runtime import (
        FiscalCanaryConfigurationV1,
        _RetainedCanaryAdapter,
    )
    from fundamental_service.sec_source import SecRequestPolicy, SecSourceError

    with pytest.raises(ValidationError):
        FiscalCanaryConfigurationV1.model_validate({"database_role": "reader"})
    adapter = _RetainedCanaryAdapter(
        SecRequestPolicy(user_agent="contract-test test@example.test")
    )
    with pytest.raises(SecSourceError, match="retained source closure"):
        adapter._request(
            "https://www.sec.gov/Archives/edgar/data/1/source.htm",
            deadline_at=datetime.now(UTC) + timedelta(seconds=5),
        )


def test_source_selection_is_opt_in_and_preserves_old_command_and_intent_bytes():
    from fundamental_service.fiscal_candidate_preparation import (
        FiscalCandidateIntentV2,
        FiscalCandidatePreparation,
    )
    from fundamental_service.fiscal_validation_contracts import FiscalValidationPinV1

    payload = {
        "protocol": "fundamental.prepare-fiscal-candidate.v2",
        "command_id": "fixed-old-command",
        "discovery_ref": reference().model_dump(mode="json"),
        "security_id": None,
        "classification_bindings": [],
        "expires_at": "2026-12-02T00:00:00Z",
    }
    command = FiscalPrepareCandidateCommandV2.model_validate_json(
        canonical_bytes(payload)
    )
    assert canonical_bytes(command) == canonical_bytes(payload)
    assert command.command_digest == sha256_digest(payload)
    assert b'"security_id":null' in canonical_bytes(command)
    pin = FiscalValidationPinV1(
        declared_source_revision="a" * 40, taxonomy_manifest_id="fixed-resources"
    )
    intent_payload = {
        "protocol": "fundamental.fiscal-candidate-intent.v2",
        "command": payload,
        "authority_id": "fixed-authority",
        "materialization": pin.model_dump(mode="json"),
        "mapping_policy_digest": "2" * 64,
        "display_profile_digest": "3" * 64,
        "projection_policy_digest": "4" * 64,
        "executable_digest": "5" * 64,
        "preparation_executable_digest": "6" * 64,
    }
    intent = FiscalCandidateIntentV2.model_validate_json(
        canonical_bytes(intent_payload)
    )
    assert canonical_bytes(intent) == canonical_bytes(intent_payload)
    assert sha256_digest(intent) == sha256_digest(intent_payload)
    assert FiscalCandidatePreparation._intent_dependencies(command) == ("1" * 64,)
    selected = payload | {
        "source_validation_bindings": [
            {
                "accession_number": "0000320193-23-000006",
                "source_validation_ref": reference(
                    "fiscal-original-validation"
                ).model_dump(mode="json"),
            }
        ]
    }
    explicit = FiscalPrepareCandidateCommandV2.model_validate_json(
        canonical_bytes(selected)
    )
    assert canonical_bytes(explicit) == canonical_bytes(selected)
    assert explicit.command_digest != command.command_digest
    assert explicit.locator_digest == command.locator_digest
    assert (
        FiscalPrepareCandidateCommandV2.model_validate_json(canonical_bytes(explicit))
        == explicit
    )
    changed = selected | {
        "source_validation_bindings": [
            selected["source_validation_bindings"][0]
            | {
                "source_validation_ref": reference(
                    "fiscal-original-validation"
                ).model_dump(mode="json")
                | {"content_hash": "7" * 64}
            }
        ]
    }
    replacement = FiscalPrepareCandidateCommandV2.model_validate_json(
        canonical_bytes(changed)
    )
    assert replacement.command_digest != explicit.command_digest
    assert FiscalCandidatePreparation._intent_dependencies(replacement) == (
        "1" * 64,
        "7" * 64,
    )


@pytest.mark.parametrize("mutation", ("role", "media", "order", "duplicate", "ref"))
def test_source_selection_contract_refuses_ambiguous_bindings(mutation):
    from fundamental_service.fiscal_candidate_contracts import (
        FiscalCandidateSourceValidationBindingV1,
    )

    first = FiscalCandidateSourceValidationBindingV1(
        accession_number="0000320193-23-000006",
        source_validation_ref=reference("fiscal-original-validation"),
    ).model_dump(mode="json")
    second = first | {
        "accession_number": "0000320193-23-000064",
        "source_validation_ref": first["source_validation_ref"]
        | {"artifact_id": "second-source"},
    }
    bindings = [first, second]
    if mutation == "role":
        first["source_validation_ref"]["role"] = "fiscal-discovery"
    elif mutation == "media":
        first["source_validation_ref"]["media_type"] = "text/plain"
    elif mutation == "order":
        bindings.reverse()
    elif mutation == "duplicate":
        bindings = [first, first]
    else:
        second["source_validation_ref"] = first["source_validation_ref"]
    with pytest.raises(ValidationError):
        FiscalPrepareCandidateCommandV2.model_validate_json(
            canonical_bytes(
                {
                    "command_id": "ambiguous-source-command",
                    "discovery_ref": reference(),
                    "source_validation_bindings": bindings,
                    "expires_at": datetime.now(UTC) + timedelta(minutes=5),
                }
            )
        )


@pytest.mark.parametrize("active_budget", [False, True])
def test_closure_value_digest_serializes_once_and_preserves_exact_digest(
    monkeypatch, active_budget
):
    from contextlib import nullcontext
    from decimal import Decimal
    from fundamental_service import fiscal_source_closure as closure

    value = {
        "amount": Decimal("123.4500"),
        "period": ("FY", "2025-09-27"),
        "missing": None,
    }
    expected = sha256_digest(value)
    raw = canonical_bytes(value)
    calls = []

    def serialize(item):
        calls.append(item)
        return canonical_bytes(item)

    monkeypatch.setattr(closure, "canonical_bytes", serialize)
    with fiscal_closure_read_operation() if active_budget else nullcontext():
        assert fiscal_closure_value_digest(("owner", "path"), value) == expected
        if active_budget:
            budget = _CLOSURE_BUDGET.get()
            assert budget is not None
            assert budget._items == {("canonical", "owner", "path"): len(raw)}
    assert calls == [value]


def test_closure_value_overflow_refuses_before_hashing(monkeypatch):
    from fundamental_service import fiscal_source_closure as closure

    def unexpected_hash(raw):
        pytest.fail("over-budget canonical bytes must be refused before hashing")

    with fiscal_closure_read_operation():
        budget = _CLOSURE_BUDGET.get()
        assert budget is not None
        budget.consume(("body", "full"), 8 * 1024 * 1024)
        monkeypatch.setattr(closure.hashlib, "sha256", unexpected_hash)
        with pytest.raises(SnapshotError, match="aggregate bound"):
            fiscal_closure_value_digest(("owner", "path"), "overflow")
