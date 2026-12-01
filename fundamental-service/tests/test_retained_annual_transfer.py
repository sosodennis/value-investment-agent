"""Bounded transfer behavior with real content/artifact publication owners."""

import asyncio
import importlib.util
import sys
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine

from fundamental_service import metadata as metadata_module
from fundamental_service.data_releases import DataReleaseError
from fundamental_service.facts import canonical_fact_digest
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
    RegisteredContentV1,
    RetainedContentMetadataV1,
    metadata_operation_budget,
)
from fundamental_service.serialization import canonical_bytes
from fundamental_service.snapshots import SnapshotError
from test_release_runner import _candidate

spec = importlib.util.spec_from_file_location(
    "annual_transfer_operator",
    Path(__file__).parents[1] / "scripts/transfer_retained_annual_release.py",
)
transfer = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = transfer
spec.loader.exec_module(transfer)
ORIGINAL_MEMBERSHIP = transfer._membership


class MemoryMetadata:
    def __init__(self):
        self.snapshots = {}
        self.facts = {}
        self.mappings = {}
        self.artifacts = {}
        self.contents = {}
        self.pair = (None, None)
        self.pointer = ("existing-fiscal", "origin", "epoch", "head")

    def get_data_release_manifest(self, _):
        return self.pair[0]

    def get_data_release_verification(self, _):
        return self.pair[1]

    def publish_data_release_candidate(self, manifest, verification):
        metadata_module._check_metadata_budget()
        self.pair = (manifest, verification)

    def _get(self, items, identity, missing):
        if identity not in items:
            raise SnapshotError(missing, "missing retained item")
        return items[identity]

    def get_snapshot(self, identity):
        return self._get(self.snapshots, identity, "SNAPSHOT_NOT_FOUND")

    def get_fact(self, identity):
        return self._get(self.facts, identity, "FACT_NOT_FOUND")

    def get_mapping(self, identity):
        return self._get(self.mappings, identity, "MAPPING_NOT_FOUND")

    def get_artifact(self, identity):
        return self._get(self.artifacts, identity, "ARTIFACT_NOT_FOUND")

    def publish_snapshot(self, value):
        self.snapshots.setdefault(value.snapshot_id, value)

    def publish_fact(self, value):
        self.facts.setdefault(value.fact_id, value)

    def publish_mapping(self, value):
        self.mappings.setdefault(value.decision_id, value)

    def publish_artifact(self, value, *, publication_budget=None):
        if publication_budget:
            publication_budget()
        previous = self.artifacts.setdefault(value.artifact_id, value)
        assert previous == value
        return previous is value

    def register_content(self, content_hash, *, media_type, byte_length):
        value = RegisteredContentV1(
            content_hash=content_hash, media_type=media_type, byte_length=byte_length
        )
        previous = self.contents.setdefault((content_hash, media_type), value)
        assert previous == value

    def content_byte_length(self, content_hash, *, media_type):
        return self.contents[content_hash, media_type].byte_length

    def retained_content_metadata(self, hashes):
        return RetainedContentMetadataV1(
            contents=tuple(
                value
                for value in self.contents.values()
                if value.content_hash in hashes
            ),
            artifacts=tuple(
                value
                for value in self.artifacts.values()
                if value.content_hash in hashes
            ),
        )


@pytest.fixture
def case(tmp_path, monkeypatch):
    manifest, verification, snapshots, facts, mappings, artifacts, roots = _candidate()
    source = MemoryMetadata()
    target = MemoryMetadata()
    content = PostgresContentStore(tmp_path / "source", source)
    source_artifacts = PostgresArtifactStore(source, content)
    dependency = content.put(b"original retained dependency", media_type="text/html")
    fact = facts.fact.model_copy(
        update={
            "source": facts.fact.source.model_copy(update={"content_hash": dependency})
        }
    )
    snapshot = snapshots.snapshot.model_copy(
        update={
            "source_records": (
                snapshots.snapshot.source_records[0].model_copy(
                    update={"content_hash": dependency}
                ),
            )
        }
    )
    source.snapshots[snapshot.snapshot_id] = snapshot
    source.facts[fact.fact_id] = fact
    source.mappings[mappings.mapping.decision_id] = mappings.mapping
    source_artifacts.put_bytes_with_receipt(
        "release-evidence",
        artifacts.content,
        (dependency,),
        media_type="application/json",
    )
    source.pair = (manifest, verification)
    target_content = PostgresContentStore(tmp_path / "target", target)
    target_artifacts = PostgresArtifactStore(target, target_content)
    source_owners = transfer.AnnualTransferOwners(
        source, content.as_read_only(), source_artifacts.as_read_only(), None
    )
    target_owners = transfer.AnnualTransferOwners(
        target, target_content, target_artifacts, None
    )
    calls = []
    monkeypatch.setattr(transfer, "ANNUAL_MANIFEST", manifest.manifest_digest)
    # Financial membership has separate owner tests. This fixture isolates transfer publication.
    monkeypatch.setattr(transfer, "_membership", lambda owner, *_: calls.append(owner))

    def run(**kwargs):
        return transfer.transfer_retained_annual_release(
            source_owners,
            target_owners,
            trust_roots=kwargs.pop("trust_roots", roots),
            deadline_at=kwargs.pop(
                "deadline_at", datetime.now(UTC) + timedelta(seconds=30)
            ),
            source_identity="retained-source",
            target_identity="fiscal-target",
            **kwargs,
        )

    return SimpleNamespace(
        source=source,
        target=target,
        source_owners=source_owners,
        target_owners=target_owners,
        run=run,
        roots=roots,
        calls=calls,
        tmp_path=tmp_path,
    )


def test_transfer_success_and_same_input_retry_preserve_fiscal_state(case):
    pointer = case.target.pointer
    first = case.run()
    before = canonical_bytes(
        (case.target.pair, case.target.artifacts, case.target.contents)
    )
    second = case.run()
    assert first["content_objects"] == second["content_objects"] == 2
    assert first["content_bytes"] == second["content_bytes"]
    assert (
        canonical_bytes((case.target.pair, case.target.artifacts, case.target.contents))
        == before
    )
    assert case.target.pointer == pointer
    assert case.target.pair == case.source.pair
    assert case.calls == [case.source_owners, case.target_owners] * 2


@pytest.mark.parametrize("kind", ("fact", "snapshot", "mapping", "artifact"))
def test_complete_payload_conflicts_refuse_before_release_publication(case, kind):
    if kind == "fact":
        identity, value = next(iter(case.source.facts.items()))
        changed = value.model_copy(update={"selection_reason": "another PIT selection"})
        assert canonical_fact_digest(value) == canonical_fact_digest(changed)
        case.target.facts[identity] = changed
    elif kind == "snapshot":
        identity, value = next(iter(case.source.snapshots.items()))
        case.target.snapshots[identity] = value.model_copy(
            update={"captured_at": value.captured_at + timedelta(seconds=1)}
        )
    elif kind == "mapping":
        identity, value = next(iter(case.source.mappings.items()))
        case.target.mappings[identity] = value.model_copy(
            update={"reviewer": "another-reviewer"}
        )
    else:
        identity, value = next(iter(case.source.artifacts.items()))
        case.target.artifacts[identity] = value.model_copy(
            update={"dependency_hashes": ()}
        )
    with pytest.raises(SnapshotError, match="complete payload"):
        case.run()
    assert case.target.pair == (None, None)
    assert not case.target.contents


@pytest.mark.parametrize(
    "failure",
    ("missing_registration", "missing_bytes", "wrong_hash", "missing_metadata"),
)
def test_incomplete_source_closure_never_publishes_pair(case, failure):
    key = next(key for key in case.source.contents if key[1] == "text/html")
    if failure == "missing_registration":
        del case.source.contents[key]
    elif failure == "missing_metadata":
        case.source.artifacts.clear()
    else:
        path = case.source_owners.content._filesystem._path(*key)
        if failure == "missing_bytes":
            path.unlink()
        else:
            path.write_bytes(b"x" * len(b"original retained dependency"))
    with pytest.raises((SnapshotError, FileNotFoundError)):
        case.run()
    assert case.target.pair == (None, None)
    assert not case.target.contents


def test_target_trust_roots_must_admit_original_signature(case):
    roots = case.roots.model_copy(
        update={
            "verifiers": {"another-verifier": next(iter(case.roots.verifiers.values()))}
        }
    )
    with pytest.raises(DataReleaseError) as error:
        case.run(trust_roots=roots)
    assert error.value.code == "DATA_RELEASE_VERIFIER_UNTRUSTED"
    assert case.target.pair == (None, None)
    assert not case.target.contents


def test_expiry_after_dependencies_does_not_publish_signed_pair(case, monkeypatch):
    expired = False
    real_datetime = datetime

    class Clock:
        @staticmethod
        def now(tz):
            return real_datetime.now(tz) + timedelta(minutes=5 if expired else 0)

    def membership(owners, *_):
        nonlocal expired
        if owners is case.target_owners:
            expired = True

    monkeypatch.setattr(transfer, "datetime", Clock)
    monkeypatch.setattr(transfer, "_membership", membership)
    with pytest.raises(SnapshotError) as error:
        case.run()
    assert error.value.code == "ANNUAL_TRANSFER_DEADLINE"
    assert case.target.contents
    assert case.target.pair == (None, None)


def test_nonannual_purpose_refuses_membership(case, monkeypatch):
    monkeypatch.setattr(
        transfer, "read_statement_release", lambda *_args, **_kwargs: None
    )
    with pytest.raises(SnapshotError) as error:
        ORIGINAL_MEMBERSHIP(case.source_owners, *case.source.pair)
    assert error.value.code == "ANNUAL_TRANSFER_PURPOSE"


class Rows:
    def __init__(self, values):
        self.values = values

    def mappings(self):
        return self

    def __iter__(self):
        return iter(self.values)

    def one_or_none(self):
        return self.values[0] if self.values else None


def test_metadata_hash_frontier_preserves_registered_types_and_exact_records(case):
    store = object.__new__(PostgresMetadataStore)
    store._ready = True
    queries = []

    class Connection:
        async def execute(self, statement, params):
            queries.append((str(statement), params))
            values = (
                case.source.contents.values()
                if "content_objects" in str(statement)
                else case.source.artifacts.values()
            )
            return Rows(
                [
                    {
                        "payload": value.model_dump(mode="json"),
                        "metadata_bytes": len(canonical_bytes(value)),
                    }
                    for value in values
                    if value.content_hash in params["hashes"]
                ]
            )

    @asynccontextmanager
    async def connect():
        yield Connection()

    store._runner = SimpleNamespace(
        run=asyncio.run, _engine=SimpleNamespace(connect=connect)
    )
    hashes = tuple(
        sorted({value.content_hash for value in case.source.contents.values()})
    )
    result = store.retained_content_metadata(hashes)
    assert result.contents == tuple(case.source.contents.values())
    assert result.artifacts == tuple(case.source.artifacts.values())
    assert all(
        "WHERE content_hash IN" in query and "LIMIT" in query for query, _ in queries
    )
    assert all(
        params["hashes"] == hashes and 1 <= params["row_limit"] <= 4097
        for _, params in queries
    )
    with pytest.raises(SnapshotError) as error:
        store.retained_content_metadata(hashes, maximum_rows=1)
    assert error.value.code == "RETAINED_METADATA_LIMIT"
    with pytest.raises(SnapshotError):
        store.retained_content_metadata(hashes, maximum_metadata_bytes=1)


@pytest.mark.parametrize(
    "hashes, bounds",
    [
        ((), {}),
        (("x" * 64,), {}),
        (("a" * 64,) * 513, {}),
        (("a" * 64,), {"maximum_rows": 4097}),
        (("a" * 64,), {"maximum_metadata_bytes": 2 * 1024 * 1024 + 1}),
    ],
)
def test_metadata_frontier_rejects_unbounded_query_before_database(hashes, bounds):
    store = object.__new__(PostgresMetadataStore)
    store._ready = True
    store._runner = None
    with pytest.raises(ValueError):
        store.retained_content_metadata(hashes, **bounds)


@pytest.mark.parametrize("expire_before_commit", (False, True))
def test_candidate_pair_commit_uses_absolute_deadline_and_rolls_back_together(
    expire_before_commit,
):
    manifest, verification, *_, roots = _candidate()
    state = {"manifest": None, "verification": None}
    expired = False
    engine = create_engine("sqlite://")

    class Connection:
        def __init__(self, sync_connection):
            self.sync_connection = sync_connection

        async def execute(self, statement, params):
            nonlocal expired
            query = str(statement)
            if "INSERT INTO fundamental.data_release_manifests" in query:
                state["manifest"] = {
                    "profile_id": params["profile_id"],
                    "release_id": params["release_id"],
                    "payload": manifest.model_dump(mode="json"),
                }
            elif "INSERT INTO fundamental.data_release_verifications" in query:
                state["verification"] = {
                    "verification_digest": params["verification_digest"],
                    "payload": verification.model_dump(mode="json"),
                }
            elif "SELECT profile_id" in query:
                return Rows([state["manifest"]])
            elif "SELECT verification_digest" in query:
                expired = expire_before_commit
                return Rows([state["verification"]])
            return Rows([])

    @asynccontextmanager
    async def begin():
        before = state.copy()
        try:
            with engine.begin() as connection:
                yield Connection(connection)
        except BaseException:
            state.update(before)
            raise

    runner = object.__new__(metadata_module._AsyncRunner)
    runner._engine = SimpleNamespace(begin=begin)
    runner.run = asyncio.run
    store = object.__new__(PostgresMetadataStore)
    store._ready = True
    store._runner = runner
    store._data_release_trust_roots = roots
    store._schema_capabilities = frozenset({metadata_module.DATA_RELEASE_CAPABILITY})
    with metadata_operation_budget(lambda: -1 if expired else 30, transfer._expired):
        if expire_before_commit:
            with pytest.raises(SnapshotError) as error:
                store.publish_data_release_candidate(manifest, verification)
            assert error.value.code == "ANNUAL_TRANSFER_DEADLINE"
            assert state == {"manifest": None, "verification": None}
        else:
            store.publish_data_release_candidate(manifest, verification)
            assert state["manifest"] is not None and state["verification"] is not None
    engine.dispose()


def test_corrupt_original_signature_never_publishes(case):
    manifest, verification = case.source.pair
    case.source.pair = (
        manifest,
        verification.model_copy(update={"signature": "0" * 128}),
    )
    with pytest.raises(DataReleaseError):
        case.run()
    assert case.target.pair == (None, None)
    assert not case.target.contents


def test_target_membership_failure_keeps_pair_unpublished(case, monkeypatch):
    def membership(owners, *_):
        if owners is case.target_owners:
            raise SnapshotError("MEMBERSHIP_INVALID", "target membership is invalid")

    monkeypatch.setattr(transfer, "_membership", membership)
    with pytest.raises(SnapshotError) as error:
        case.run()
    assert error.value.code == "MEMBERSHIP_INVALID"
    assert case.target.contents
    assert case.target.pair == (None, None)


def test_interrupted_immutable_dependencies_can_resume_same_input(case, monkeypatch):
    original = case.target_owners.content.put
    calls = 0

    def interrupted(raw, *, media_type):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("interrupted transfer")
        return original(raw, media_type=media_type)

    monkeypatch.setattr(case.target_owners.content, "put", interrupted)
    with pytest.raises(OSError, match="interrupted transfer"):
        case.run()
    assert case.target.contents
    assert case.target.pair == (None, None)
    monkeypatch.setattr(case.target_owners.content, "put", original)
    case.run()
    assert case.target.pair == case.source.pair


def test_source_bytes_bound_rejects_before_target_publication(case, monkeypatch):
    monkeypatch.setattr(transfer, "MAX_BYTES", 1)
    with pytest.raises(SnapshotError) as error:
        case.run()
    assert error.value.code == "ANNUAL_TRANSFER_LIMIT"
    assert not case.target.contents
    assert case.target.pair == (None, None)
