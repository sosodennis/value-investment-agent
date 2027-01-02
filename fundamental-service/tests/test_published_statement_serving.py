from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from fundamental_service.app import create_app
from fundamental_service.contracts import QualityStatus
from fundamental_service.data_releases import (
    ArtifactRefV1,
    DataReleaseManifestV1,
    FactRefV1,
    MappingRefV1,
    SnapshotRefV1,
)
from fundamental_service.fiscal_published import (
    FiscalPublishedResultV1,
    PublishedFiscalStatementReader,
    prepare_published_fiscal_snapshot,
    snapshot_id,
)
from fundamental_service.fiscal_read_contracts import (
    FiscalDisplayGraphV1,
    FiscalQuarterColumnsV1,
    FiscalReadBindingV2,
    FiscalReadRequestV2,
    FiscalReadResultV2,
    FiscalTtmColumnsV1,
)
from fundamental_service.fiscal_release_contracts import (
    FiscalPublishV2,
    FiscalReleaseEnvelopeV2,
    fiscal_manifest,
)
from fundamental_service.fiscal_statement_contracts import (
    FiscalDurationPeriodV1,
    FiscalPeriodTargetV1,
    FiscalTtmWindowV1,
)
from fundamental_service.operations import OperationsConfig
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from fundamental_service.statement_contracts import AnnualStatementsV1
from fundamental_service.statement_profiles import annual_statement_profile
from fundamental_service.statement_published import read_published_statement_result
from fundamental_service.statement_releases import statement_release_namespace
from fundamental_service.testsupport import (
    TEST_SERVICE_TOKEN,
    auth_headers,
    make_internal_envelope,
)

CUTOFF = datetime(2026, 11, 24, tzinfo=UTC)
SCOPE = {
    "issuer_id": "0000320193",
    "security_id": "AAPL",
    "security_scope": "issuer",
    "entity_scope": "0000320193",
    "currency": "USD",
    "unit": "iso4217:USD",
    "consolidation_scope": "consolidated",
}


def deadline():
    return datetime.now(UTC) + timedelta(seconds=30)


def ref(role):
    return ArtifactRefV1(
        artifact_id=role + ":old-release",
        role=role,
        media_type="application/json",
        content_hash="a" * 64,
    )


@pytest.fixture
def published(tmp_path):
    approved = FiscalPublishV2(
        candidate_ref=ref("fiscal-statement-candidate-v3"),
        decision_ref=ref("fiscal-display-decision-v3"),
    )
    envelope = FiscalReleaseEnvelopeV2(
        approved=approved,
        candidate_content_digest="b" * 64,
        projection_ref=ref("fiscal-statement-projection-v1"),
    )
    from fundamental_service.statement_contracts import StatementScopeV1

    scope = StatementScopeV1(**SCOPE)
    manifest = fiscal_manifest(
        envelope,
        ref("fiscal-release-envelope-v2"),
        scope=scope,
        cutoff_at=CUTOFF,
        display_profile_digest="c" * 64,
        created_at=datetime(2024, 1, 1, tzinfo=UTC),
    )
    periods = tuple(
        FiscalPeriodTargetV1(
            period_id=str(i),
            cutoff_at=CUTOFF,
            source_binding_digest="d" * 64,
            period=FiscalDurationPeriodV1(
                start=date(2024, i, 1),
                end=date(2024, i, 28),
                fiscal_year_start=date(2024, 1, 1),
                fiscal_year=2024,
                fiscal_period="Q1",
                inclusive_days=28,
            ),
        )
        for i in range(1, 5)
    )

    def result(columns):
        return FiscalReadResultV2(
            binding=FiscalReadBindingV2(
                manifest_digest=manifest.manifest_digest,
                approved=approved,
                projection_digest="e" * 64,
                scope=scope,
                cutoff_at=CUTOFF,
                columns=columns,
                selected_period_set_digest=sha256_digest(columns),
            ),
            rows=(),
            evidence=FiscalDisplayGraphV1(
                nodes=(),
                observations=(),
                source_uses=(),
                reconciliations=(),
                cash_continuities=(),
            ),
        )

    quarter = result(FiscalQuarterColumnsV1(periods=periods))
    ttm = result(
        FiscalTtmColumnsV1(
            windows=(
                FiscalTtmWindowV1(
                    window_id="w", quarters=periods, source_binding_digest="d" * 64
                ),
            )
        )
    )
    snapshot = FiscalPublishedResultV1(
        manifest_digest=manifest.manifest_digest,
        publication_source_revision="3" * 40,
        publication_verification_digest="f" * 64,
        quarter=quarter,
        ttm=ttm,
    )
    store = ArtifactStore(tmp_path / "artifacts")
    store.put_with_receipt(snapshot_id(manifest.manifest_digest), snapshot)
    # Only the publication lookup exists. Any hidden verification/source call fails this fixture.
    metadata = SimpleNamespace(
        get_published_data_release_manifest=lambda digest: manifest,
        get_published_fiscal_identity=lambda digest: ("3" * 40, "f" * 64),
    )
    reader = PublishedFiscalStatementReader(metadata, store)
    return SimpleNamespace(
        reader=reader,
        store=store,
        metadata=metadata,
        manifest=manifest,
        snapshot=snapshot,
        scope=scope,
    )


@pytest.mark.parametrize("frequency", ["quarter", "ttm"])
def test_serves_original_result_without_upstream_or_current_policy(
    published, monkeypatch, frequency
):
    import fundamental_service.fiscal_published as serving
    import fundamental_service.release.fiscal_releases as audit

    def forbidden(*args, **kwargs):
        pytest.fail("normal serving entered a current source/policy/replay owner")

    monkeypatch.setattr(audit.FiscalReleaseReader, "read", forbidden)
    monkeypatch.setattr(serving, "fiscal_statement_policy", forbidden)
    request = FiscalReadRequestV2(
        manifest_digest=published.manifest.manifest_digest,
        scope=published.scope,
        cutoff_at=CUTOFF,
        frequency=frequency,
    )
    result = published.reader.read(request, deadline_at=deadline())
    assert canonical_bytes(result) == canonical_bytes(
        getattr(published.snapshot, frequency)
    )
    assert (
        published.store.get(snapshot_id(request.manifest_digest)).dependency_hashes
        == ()
    )


def test_missing_snapshot_does_not_implicitly_hydrate(published, tmp_path):
    empty = ArtifactStore(tmp_path / "empty")
    reader = PublishedFiscalStatementReader(published.metadata, empty)
    request = FiscalReadRequestV2(
        manifest_digest=published.manifest.manifest_digest,
        scope=published.scope,
        cutoff_at=CUTOFF,
        frequency="quarter",
    )
    with pytest.raises(SnapshotError, match="explicit preparation"):
        reader.read(request, deadline_at=deadline())
    assert not empty._records


def test_existing_snapshot_explicit_prepare_is_idempotent_without_upstream(published):
    result = prepare_published_fiscal_snapshot(
        published.metadata,
        published.store,
        published.manifest.manifest_digest,
        deadline_at=deadline(),
    )
    assert result.wrote is False


def test_scope_deadline_and_own_status_still_apply(published, monkeypatch):
    request = FiscalReadRequestV2(
        manifest_digest=published.manifest.manifest_digest,
        scope=published.scope,
        cutoff_at=CUTOFF,
        frequency="quarter",
    )
    with pytest.raises(SnapshotError, match="deadline"):
        published.reader.read(
            request, deadline_at=datetime.now(UTC) - timedelta(seconds=1)
        )
    with pytest.raises(SnapshotError, match="scope or cutoff"):
        published.reader.read(
            request.model_copy(update={"cutoff_at": CUTOFF - timedelta(days=1)}),
            deadline_at=deadline(),
        )
    original = published.store.read_bounded_checked

    def withdrawn(identity, *, before):
        before(
            published.store.get(identity).model_copy(update={"status": "invalidated"})
        )
        return original(identity, before=before)

    monkeypatch.setattr(published.store, "read_bounded_checked", withdrawn)
    with pytest.raises(SnapshotError, match="withdrawn"):
        published.reader.read(request, deadline_at=deadline())


def test_signed_http_serves_snapshot_without_configured_audit_factory(published):
    app = create_app(
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN, max_request_ms=30000),
        fiscal_reads=published.reader,
    )
    request = FiscalReadRequestV2(
        manifest_digest=published.manifest.manifest_digest,
        scope=published.scope,
        cutoff_at=CUTOFF,
        frequency="quarter",
    )
    response = TestClient(app).request(
        "GET",
        "/v1/data/fiscal-statements",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.json()["result"] == published.snapshot.quarter.model_dump(
        mode="json"
    )
    unauthenticated = TestClient(app).request(
        "GET",
        "/v1/data/fiscal-statements",
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert unauthenticated.status_code == 401


def test_annual_published_payload_never_constructs_replay_envelope(
    tmp_path, monkeypatch
):
    import fundamental_service.statement_releases as releases
    from fundamental_service.statement_contracts import StatementScopeV1

    profile = annual_statement_profile(executable_digest="9" * 64)
    fields = {
        "contract_version": "fundamental.annual-statements.v1",
        "input_digest": "a" * 64,
        "scope": StatementScopeV1(**SCOPE),
        "cutoff_at": CUTOFF,
        "profile": profile,
        "tables": (),
        "source_outcomes": (),
        "candidate_evidence": (),
        "coverage": (),
        "comparability": (),
        "reconciliations": (),
        "quality_status": QualityStatus.PROVISIONAL,
        "valuation_eligibility": "not_evaluated",
    }
    result = AnnualStatementsV1.model_validate(
        dict(fields, statement_id=sha256_digest(fields))
    )
    store = ArtifactStore(tmp_path / "annual")
    artifact = store.put_with_receipt(
        "annual:old",
        {
            "protocol": "annual-statement-release-input-v1",
            "statements": result.model_dump(mode="json"),
            "projection": {"old_executable": "expired-build"},
        },
    ).artifact
    fields = {
        "release_id": "old",
        "profile_id": statement_release_namespace(result.scope, CUTOFF, profile.digest),
        "source_revision": "3" * 40,
        "created_at": CUTOFF,
        "snapshot_refs": (
            SnapshotRefV1(
                snapshot_id="old-source",
                manifest_digest="a" * 64,
                facts=(FactRefV1(fact_id="old", fact_digest="a" * 64),),
                fact_set_digest=sha256_digest(
                    (FactRefV1(fact_id="old", fact_digest="a" * 64),)
                ),
            ),
        ),
        "mapping_refs": (MappingRefV1(mapping_id="old", mapping_digest="b" * 64),),
        "taxonomy_refs": (ref("taxonomy"),),
        "parser_version": "old",
        "quality_profile_digest": profile.digest,
        "required_fields": ("revenue",),
        "artifact_refs": (
            ArtifactRefV1(
                artifact_id=artifact.artifact_id,
                content_hash=artifact.content_hash,
                media_type="application/json",
                role=releases.STATEMENT_RELEASE_ROLE,
            ),
        ),
    }
    fields.pop("source_revision")
    manifest = DataReleaseManifestV1.model_validate(
        dict(fields, manifest_digest=sha256_digest(fields))
    )

    def forbidden(*args, **kwargs):
        pytest.fail("annual serving replayed original publication")

    monkeypatch.setattr(releases, "project_annual_statements", forbidden)
    monkeypatch.setattr(releases, "statement_executable_digest", forbidden)
    actual = read_published_statement_result(
        manifest, artifacts=store, check_deadline=lambda: None
    )
    assert canonical_bytes(actual) == canonical_bytes(result)
    metadata = SimpleNamespace(
        get_published_data_release_manifest=lambda digest: manifest
    )
    app = create_app(
        artifact_store=store,
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    response = TestClient(app).post(
        "/v1/data/annual-statements",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.annual-statements.v1",
                "data_release_manifest_digest": manifest.manifest_digest,
                "cutoff_at": CUTOFF.isoformat(),
            }
        ),
    )
    assert response.status_code == 200, response.text
    assert response.json()["result"]["statements"] == result.model_dump(mode="json")


def test_runtime_composes_published_reads_without_operator_files_or_parser(
    published, tmp_path, monkeypatch
):
    import fundamental_service.app as runtime
    from fundamental_service.parser_action_identity import ParserBuildChecks

    for key in tuple(__import__("os").environ):
        if key.startswith(
            (
                "FUNDAMENTAL_SEC_",
                "FUNDAMENTAL_FISCAL_",
                "FUNDAMENTAL_MODEL_",
                "FUNDAMENTAL_DATA_RELEASE_",
            )
        ):
            monkeypatch.delenv(key)
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_DATA_ROOT", str(tmp_path / "runtime"))
    monkeypatch.setenv(
        "FUNDAMENTAL_SERVICE_DATABASE_URL",
        "postgresql+asyncpg://unused:unused@invalid/unused",
    )
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_TOKEN", TEST_SERVICE_TOKEN)

    def forbidden(*args, **kwargs):
        pytest.fail("normal serving constructed the operator trust/parser/source chain")

    monkeypatch.setattr(ParserBuildChecks, "current", forbidden)
    monkeypatch.setattr(runtime, "configured_fiscal_release_reader", forbidden)
    published.metadata.close = lambda: None
    published.metadata._runner = SimpleNamespace(
        _run_fiscal=lambda action, **kwargs: action()
    )
    monkeypatch.setattr(
        runtime, "PostgresMetadataStore", lambda *args, **kwargs: published.metadata
    )
    monkeypatch.setattr(
        runtime, "PostgresArtifactStore", lambda *args, **kwargs: published.store
    )
    app = runtime.create_runtime_app()
    request = FiscalReadRequestV2(
        manifest_digest=published.manifest.manifest_digest,
        scope=published.scope,
        cutoff_at=CUTOFF,
        frequency="ttm",
    )
    response = TestClient(app).request(
        "GET",
        "/v1/data/fiscal-statements",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert response.status_code == 200, response.text
    assert response.json()["result"] == published.snapshot.ttm.model_dump(mode="json")


def test_published_metadata_lookup_does_not_load_verification_or_trust(
    published, monkeypatch
):
    import asyncio
    from contextlib import asynccontextmanager

    import fundamental_service.metadata as persistence

    queries = []

    class Connection:
        async def scalar(self, statement, parameters):
            queries.append((str(statement), parameters))
            return published.manifest.model_dump(mode="json")

    @asynccontextmanager
    async def connect():
        yield Connection()

    def forbidden(*args, **kwargs):
        pytest.fail("publication index lookup reverified its old release signature")

    monkeypatch.setattr(persistence, "verify_publication_pair", forbidden)
    metadata = object.__new__(persistence.PostgresMetadataStore)
    metadata._runner = SimpleNamespace(_engine=SimpleNamespace(connect=connect))
    metadata._data_release_trust_roots = None
    result = asyncio.run(
        metadata._get_published_data_release_manifest(
            published.manifest.manifest_digest
        )
    )
    assert result == published.manifest
    assert len(queries) == 1
    assert "JOIN fundamental.data_release_verifications" in queries[0][0]
    assert "verification.payload" not in queries[0][0]
