import asyncio
import hashlib
import json
import socket
import urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import fundamental_service.app as app_module
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from fundamental_service.app import create_app, create_runtime_app
from fundamental_service.application.service import (
    FundamentalApplication,
    UncertaintyRequestV1,
    normalize_uncertainty_payload,
)
from fundamental_service.companyfacts_observations import (
    COMPANYFACTS_ROLE_MAP_VERSION,
    CompanyFactsRoleEvidenceV1,
    CompanyFactsRoleResultV1,
    companyfacts_role_map_digest,
)
from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.contracts import (
    CalculationArtifactV1,
    CalculationEvidenceV1,
    CanonicalFactV1,
    FactsReadRequestV1,
    PeriodType,
    QualityStatus,
    SnapshotResolutionRequestV1,
    SourceProvenanceV1,
    SourceRole,
    UncertaintyV1,
    XbrlContextV1,
)
from fundamental_service.data_releases import (
    REQUIRED_DATA_RELEASE_GATES,
    ActiveDataReleaseV1,
    ActiveDataReleaseWithManifestV1,
    ArtifactRefV1,
    DataReleaseActivationCommandV1,
    DataReleaseError,
    DataReleaseManifestV1,
    DataReleaseVerificationV1,
    FactRefV1,
    MappingRefV1,
    SnapshotRefV1,
    sign_data_release_verification,
)
from fundamental_service.facts import canonical_fact_digest
from fundamental_service.governance import ModelInventory
from fundamental_service.operations import OperationsConfig
from fundamental_service.policies import (
    PolicyError,
    PolicyRecordV1,
    PolicyRegistry,
    expansion_model_specs,
    expansion_policy_records,
    initial_model_specs,
    initial_policy_records,
)
from fundamental_service.replay import ArtifactStore, replay_calculation
from fundamental_service.serialization import sha256_digest
from fundamental_service.snapshots import FilesystemContentStore
from fundamental_service.source_errors import SnapshotError
from fundamental_service.source_acquisition import (
    SecAcquisitionUseCase,
    SecIdentityResolutionUseCase,
)
from fundamental_service.testsupport import (
    TEST_SERVICE_TOKEN,
    auth_headers,
    make_internal_envelope,
    make_valuation,
)
from fundamental_service.uncertainty import UncertaintyEvidenceV1
from pydantic import ValidationError


def _bind_initial_policy(valuation):
    policy = initial_policy_records()[0]
    return valuation.model_copy(
        update={
            "policy_id": policy.policy_id,
            "provenance": valuation.provenance.model_copy(
                update={"policy_version": policy.policy_version}
            ),
        }
    ).with_digest()


def _with_uncertainty_digest(payload):
    normalized = normalize_uncertainty_payload(payload)
    normalized["input_digest"] = None
    return UncertaintyRequestV1.model_validate_json(
        json.dumps(normalized)
    ).with_digest()


class _SnapshotRepository:
    def __init__(self):
        valuation = make_valuation()
        self.snapshot = SimpleNamespace(
            snapshot_id="snapshot-1",
            identity=valuation.identity,
            valuation_timestamp=valuation.valuation_context.valuation_timestamp,
            source_records=(
                SimpleNamespace(
                    content_hash="a" * 64,
                    available_at=datetime(2025, 1, 1, tzinfo=UTC),
                    is_amendment=False,
                    amendment_scope=None,
                ),
            ),
            manifest_digest="b" * 64,
            policy_version="source-policy-v1",
            coverage_status=QualityStatus.VERIFIED,
            issues=(),
            sec_integrity_evidence=None,
        )

    def get(self, snapshot_id: str):
        self.snapshot.snapshot_id = snapshot_id
        return self.snapshot


class _ResolvingSnapshotRepository(_SnapshotRepository):
    def __init__(self, snapshot):
        self.snapshot = snapshot

    def find(self, *, identity, valuation_timestamp):
        if (
            identity.issuer_id == self.snapshot.identity.issuer_id
            and valuation_timestamp >= self.snapshot.valuation_timestamp
        ):
            return (self.snapshot,)
        return ()


class _ReleaseSnapshotRepository(_ResolvingSnapshotRepository):
    def __init__(self, *snapshots):
        self.snapshots = snapshots
        self.snapshot = snapshots[0]

    def get(self, snapshot_id: str):
        for snapshot in self.snapshots:
            if snapshot.snapshot_id == snapshot_id:
                return snapshot
        raise SnapshotError("SNAPSHOT_NOT_FOUND", "test snapshot is unavailable")

    def find(self, *, identity, valuation_timestamp):
        return tuple(
            snapshot
            for snapshot in self.snapshots
            if identity.issuer_id == snapshot.identity.issuer_id
            and valuation_timestamp >= snapshot.valuation_timestamp
        )


class _FactRepository:
    def get(self, fact_id: str):
        return SimpleNamespace(
            fact_id=fact_id,
            issuer_id="CIK1",
            security_id="COMMON",
            quality=QualityStatus.VERIFIED,
            available_at=datetime(2025, 1, 1, tzinfo=UTC),
            source=SimpleNamespace(content_hash="a" * 64),
        )

    def resolve(self, *, snapshot, valuation_timestamp, required_fields):
        _ = snapshot, valuation_timestamp
        return tuple(
            _canonical_fact(f"fact-{field}", field) for field in required_fields
        )


def _canonical_fact(fact_id: str, normalized_field: str) -> CanonicalFactV1:
    available = datetime(2025, 12, 1, tzinfo=UTC)
    period_start = datetime(2025, 1, 1).date()
    period_end = datetime(2025, 12, 31).date()
    return CanonicalFactV1(
        contract_version="fundamental.v1",
        fact_id=fact_id,
        issuer_id="CIK1",
        security_id="COMMON",
        concept="us-gaap:Revenues",
        normalized_field=normalized_field,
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
            unit_qname="xbrli:shares",
            measure="iso4217:USD",
            entity_scope="consolidated",
            consolidation_scope="consolidated",
            context_id=fact_id,
        ),
        security_scope="COMMON",
        as_of=datetime(2025, 12, 31, tzinfo=UTC),
        available_at=available,
        filed_at=available,
        captured_at=datetime(2026, 1, 2, tzinfo=UTC),
        accession_number="0000000001-25-000001",
        filing_version="original",
        taxonomy_version="us-gaap-2025",
        source=SourceProvenanceV1(
            source_url="https://www.sec.gov/Archives/edgar/data/1/fixture.htm",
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
    )


class _CanonicalFactRepository(_FactRepository):
    def get(self, fact_id: str):
        return _canonical_fact(fact_id, "revenue")


def _release_manifest_for(snapshot, facts, *, artifacts=None):
    contents = {
        "taxonomy-v1": (b"synthetic taxonomy", "application/zip"),
        "quality-v1": (b'{"synthetic_quality":true}', "application/json"),
        "release-api-evidence": (
            b'{"synthetic_verification":true}',
            "application/json",
        ),
    }
    if artifacts is not None:
        for name, (raw, media_type) in contents.items():
            artifacts.put_bytes_with_receipt(name, raw, media_type=media_type)
    fact_refs = tuple(
        FactRefV1(
            fact_id=fact.fact_id,
            fact_digest=canonical_fact_digest(fact),
        )
        for fact in facts
    )
    snapshot_ref = SnapshotRefV1(
        snapshot_id=snapshot.snapshot_id,
        manifest_digest=snapshot.manifest_digest,
        facts=fact_refs,
        fact_set_digest=sha256_digest(fact_refs),
    )
    payload = {
        "profile_id": "sec-public-pit-v1",
        "release_id": "release-pinned-tests",
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        "snapshot_refs": (snapshot_ref,),
        "mapping_refs": (
            MappingRefV1(mapping_id="mapping-v1", mapping_digest="c" * 64),
        ),
        "taxonomy_refs": (
            ArtifactRefV1(
                artifact_id="taxonomy-v1",
                content_hash=hashlib.sha256(contents["taxonomy-v1"][0]).hexdigest(),
                media_type="application/zip",
                role="taxonomy",
            ),
        ),
        "parser_version": "arelle-release==2.47.4",
        "quality_profile_digest": "e" * 64,
        "required_fields": ("revenue",),
        "artifact_refs": (
            ArtifactRefV1(
                artifact_id="quality-v1",
                content_hash=hashlib.sha256(contents["quality-v1"][0]).hexdigest(),
                media_type="application/json",
                role="quality-evidence",
            ),
        ),
    }
    return DataReleaseManifestV1(
        **payload,
        manifest_digest=sha256_digest(payload),
    )


def _release_verification_for(
    manifest: DataReleaseManifestV1,
) -> DataReleaseVerificationV1:
    payload = {
        "manifest_digest": manifest.manifest_digest,
        "verification_suite_digest": "1" * 64,
        "source_revision": "2" * 40,
        "verification_run_id": "release-api-run",
        "workflow_identity": "github://value-investment-agent/release-api-test",
        "verifier_id": "release-api-test",
        "passed_gate_ids": tuple(sorted(REQUIRED_DATA_RELEASE_GATES)),
        "evidence_refs": (
            ArtifactRefV1(
                artifact_id="release-api-evidence",
                content_hash=hashlib.sha256(
                    b'{"synthetic_verification":true}'
                ).hexdigest(),
                media_type="application/json",
                role="verification-evidence",
            ),
        ),
        "mapping_reviews": (),
    }
    return sign_data_release_verification(
        payload,
        Ed25519PrivateKey.from_private_bytes(b"release-api-key".ljust(32, b"0")),
    )


class _DataReleaseMetadata:
    def __init__(self) -> None:
        self.candidates: dict[
            str, tuple[DataReleaseManifestV1, DataReleaseVerificationV1]
        ] = {}
        self.active: dict[str, ActiveDataReleaseWithManifestV1] = {}
        self.activation_history: set[tuple[str, str]] = set()
        self.rejected_candidates: set[str] = set()
        self.commands: list[DataReleaseActivationCommandV1] = []

    def publish_data_release_candidate(
        self,
        manifest: DataReleaseManifestV1,
        verification: DataReleaseVerificationV1,
    ) -> None:
        if manifest.manifest_digest in self.rejected_candidates:
            raise DataReleaseError(
                "DATA_RELEASE_CANDIDATE_UNVERIFIED", "candidate was rejected"
            )
        self.candidates[manifest.manifest_digest] = (manifest, verification)

    def get_active_data_release_with_manifest(
        self, profile_id: str
    ) -> ActiveDataReleaseWithManifestV1 | None:
        return self.active.get(profile_id)

    def get_data_release_manifest(
        self, manifest_digest: str
    ) -> DataReleaseManifestV1 | None:
        candidate = self.candidates.get(manifest_digest)
        return None if candidate is None else candidate[0]

    def get_data_release_verification(self, manifest_digest):
        candidate = self.candidates.get(manifest_digest)
        return None if candidate is None else candidate[1]

    def compare_and_swap_data_release(
        self, command: DataReleaseActivationCommandV1
    ) -> ActiveDataReleaseV1:
        self.commands.append(command)
        candidate = self.candidates.get(command.manifest_digest)
        if candidate is None or candidate[0].profile_id != command.profile_id:
            raise DataReleaseError(
                "DATA_RELEASE_CANDIDATE_UNVERIFIED", "candidate was not published"
            )
        current = self.active.get(command.profile_id)
        current_revision = 0 if current is None else current.active.revision
        current_digest = None if current is None else current.active.manifest_digest
        if (
            current_revision != command.expected_revision
            or current_digest != command.expected_manifest_digest
        ):
            raise DataReleaseError(
                "DATA_RELEASE_POINTER_CONFLICT",
                "active release changed",
                retryable=True,
            )
        if (
            command.operation == "rollback"
            and (
                command.profile_id,
                command.manifest_digest,
            )
            not in self.activation_history
        ):
            raise DataReleaseError(
                "DATA_RELEASE_ROLLBACK_TARGET_INVALID", "rollback target was not active"
            )
        active = ActiveDataReleaseV1(
            profile_id=command.profile_id,
            manifest_digest=command.manifest_digest,
            revision=current_revision + 1,
            activated_at=datetime.now(UTC),
        )
        resolved = ActiveDataReleaseWithManifestV1(
            active=active,
            manifest=candidate[0],
        )
        self.active[command.profile_id] = resolved
        self.activation_history.add((command.profile_id, command.manifest_digest))
        return active


def _policy_with_assumptions(assumptions) -> PolicyRecordV1:
    payload = {
        "contract_version": "fundamental.v1",
        "policy_id": "fcff-policy-v1",
        "policy_version": "fcff-policy-version-1",
        "profile_id": "us-gaap-public-v1",
        "model_id": "fcff_dcf",
        "model_version": "fcff_dcf-v2",
        "assumptions": assumptions,
        "source_refs": ("public-policy-fixture",),
        "effective_at": datetime(1970, 1, 1, tzinfo=UTC),
        "status": "active",
    }
    return PolicyRecordV1(**payload, policy_digest=sha256_digest(payload))


class _ForeignFactRepository(_FactRepository):
    def get(self, fact_id: str):
        fact = super().get(fact_id)
        fact.issuer_id = "CIK-FOREIGN"
        return fact


def test_readiness_distinguishes_missing_snapshot_dependency():
    client = TestClient(create_app())
    assert client.get("/readyz").json() == {
        "contract_version": "internal.v1",
        "status": "not_ready",
        "capabilities": {"identity_resolution_configured": False},
    }


def test_readiness_reports_configured_identity_resolution(tmp_path: Path):
    identity_resolution = SecIdentityResolutionUseCase(
        adapter=object(),
        metadata=object(),
        content_store=object(),
        artifacts=ArtifactStore(tmp_path / "identity-artifacts"),
        authorized_organizations=frozenset(),
    )
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            ArtifactStore(tmp_path / "artifacts"),
            FilesystemContentStore(tmp_path / "content"),
            fact_repository=_FactRepository(),
            config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
            identity_resolution=identity_resolution,
        )
    )

    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {
        "contract_version": "internal.v1",
        "status": "ready",
        "capabilities": {"identity_resolution_configured": True},
    }


def test_snapshot_resolution_returns_service_owned_snapshot_and_fact_refs():
    valuation = make_valuation()
    snapshot = SimpleNamespace(
        snapshot_id="snapshot-resolved",
        identity=valuation.identity,
        valuation_timestamp=valuation.valuation_context.valuation_timestamp,
        coverage_status=QualityStatus.VERIFIED,
        issues=(),
        parser_version="parser-v1",
        taxonomy_manifest_id="taxonomy-v1",
        policy_version="policy-v1",
        source_records=(),
        sec_integrity_evidence=None,
    )
    client = TestClient(
        create_app(
            _ResolvingSnapshotRepository(snapshot),
            fact_repository=_FactRepository(),
        )
    )
    selector = {
        "contract_version": "fundamental.v1",
        "identity": valuation.identity.model_dump(mode="json"),
        "valuation_timestamp": (
            valuation.valuation_context.valuation_timestamp.isoformat()
        ),
        "source_selection_policy": "pit-v1",
        "coverage_profile": "us-gaap-public-v1",
        "required_fields": ["revenue"],
    }
    response = client.post(
        "/v1/data/snapshots/resolve",
        headers=auth_headers(),
        json=make_internal_envelope(selector),
    )
    assert response.status_code == 200
    assert response.json()["result"]["snapshot_id"] == "snapshot-resolved"
    assert response.json()["result"]["historical_facts"] == ["fact-revenue"]


def test_snapshot_resolution_returns_immutable_snapshot_timestamp():
    valuation = make_valuation()
    snapshot = SimpleNamespace(
        snapshot_id="snapshot-immutable-time",
        identity=valuation.identity,
        valuation_timestamp=datetime(2026, 1, 1, tzinfo=UTC),
        coverage_status=QualityStatus.VERIFIED,
        issues=(),
        parser_version="parser-v1",
        taxonomy_manifest_id="taxonomy-v1",
        policy_version="policy-v1",
        source_records=(),
        sec_integrity_evidence=None,
    )
    client = TestClient(
        create_app(
            _ResolvingSnapshotRepository(snapshot),
            fact_repository=_FactRepository(),
        )
    )
    request = SnapshotResolutionRequestV1(
        contract_version="fundamental.v1",
        identity=valuation.identity,
        valuation_timestamp=datetime(2026, 11, 7, tzinfo=UTC),
        source_selection_policy="pit-v1",
        coverage_profile="us-gaap-public-v1",
        required_fields=("revenue",),
    )

    response = client.post(
        "/v1/data/snapshots/resolve",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )

    assert response.status_code == 200
    result = response.json()["result"]
    assert result["snapshot_id"] == snapshot.snapshot_id
    assert result["historical_facts"] == ["fact-revenue"]
    assert result["valuation_timestamp"] == "2026-11-07T00:00:00Z"
    assert result["snapshot_timestamp"] == "2026-01-01T00:00:00Z"


def test_snapshot_http_read_maps_content_publication_refusal(monkeypatch):
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_CONTENT_READER_GID", "invalid")

    def read_snapshot(_snapshot_id):
        configured_content_publication_access()
        pytest.fail("expected content publication to refuse")

    repository = SimpleNamespace(get=read_snapshot)
    client = TestClient(create_app(repository))
    response = client.request(
        "GET",
        "/v1/data/snapshots/snapshot-1",
        headers=auth_headers(),
        json=make_internal_envelope({}),
    )

    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "CONTENT_PUBLICATION_ACCESS_UNAVAILABLE"
    assert error["message"] == "immutable evidence is temporarily unavailable"
    assert error["retryable"] is True
    assert "deployment GID" not in response.text


def test_facts_read_is_snapshot_scoped_point_in_time_and_documented():
    app = create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    client = TestClient(app)
    request = {
        "contract_version": "fundamental.v1",
        "snapshot_id": "snapshot-1",
        "required_fields": ["revenue"],
    }
    response = client.request(
        "GET",
        "/v1/data/facts",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["snapshot_id"] == "snapshot-1"
    assert result["snapshot_manifest_digest"] == "b" * 64
    assert result["facts"][0]["fact_id"] == "fact-revenue"
    assert result["facts"][0]["source"]["content_hash"] == "a" * 64

    openapi = app.openapi()
    facts_operation = openapi["paths"]["/v1/data/facts"]["get"]
    assert "requestBody" in facts_operation
    facts_envelope = openapi["components"]["schemas"][
        "FundamentalFactsRequestEnvelopeV1"
    ]
    assert facts_envelope["properties"]["input"]["$ref"].endswith("/FactsReadRequestV1")
    assert "FactsReadResponseV1" in str(facts_operation["responses"]["200"])


def test_policy_read_returns_exact_version_and_unknown_policy_is_not_found():
    client = TestClient(create_app())
    response = client.request(
        "GET",
        "/v1/policies/fcff_dcf-us-gaap-public-v3",
        headers=auth_headers(),
        json=make_internal_envelope({}),
    )
    assert response.status_code == 200
    assert response.json()["result"]["policy_id"] == "fcff_dcf-us-gaap-public-v3"
    assert response.json()["result"]["policy_version"] == "fcff_dcf-v2-quality-v2"
    operation = client.app.openapi()["paths"]["/v1/policies/{policy_id}"]["get"]
    assert "requestBody" in operation
    assert "PolicyRecordV1" in str(operation["responses"]["200"])

    missing = client.request(
        "GET",
        "/v1/policies/missing-policy",
        headers=auth_headers(),
        json=make_internal_envelope({}),
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "POLICY_NOT_FOUND"


def test_policy_calculation_merges_overrides_and_uses_the_explicit_calculator(
    monkeypatch: pytest.MonkeyPatch,
):
    def reject_provider_io(*args, **kwargs):
        _ = args, kwargs
        raise AssertionError("Fundamental calculation must not perform provider I/O")

    monkeypatch.setattr(urllib.request, "urlopen", reject_provider_io)
    monkeypatch.setattr(socket, "create_connection", reject_provider_io)
    monkeypatch.setattr(asyncio.BaseEventLoop, "create_connection", reject_provider_io)
    monkeypatch.setattr(asyncio.BaseEventLoop, "sock_connect", reject_provider_io)

    base = make_valuation()
    policy = _policy_with_assumptions(base.assumptions)
    registry = PolicyRegistry(models=initial_model_specs(), policies=(policy,))
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            fact_repository=_FactRepository(),
            policy_registry=registry,
        )
    )
    partial = base.model_dump(mode="json")
    partial["assumptions"] = {"terminal_growth": "0"}
    partial["policy_id"] = policy.policy_id

    validation = client.post(
        "/v1/valuation/validate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(partial),
    )
    assert validation.status_code == 200, validation.text
    validation_body = validation.json()["result"]
    assert validation_body["input"]["assumptions"]["terminal_growth"] == "0"
    assert validation_body["input"]["assumptions"]["wacc"]["risk_free_rate"] == str(
        base.assumptions.wacc.risk_free_rate
    )
    assert validation_body["input_digest"] == validation_body["input"]["input_digest"]
    assert (
        validation_body["policy_resolution"]["precedence"][
            "assumptions.terminal_growth"
        ]
        == "caller"
    )
    assert (
        validation_body["policy_resolution"]["precedence"][
            "assumptions.wacc.risk_free_rate"
        ]
        == "policy"
    )

    policy_result = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(partial),
    )
    assert policy_result.status_code == 200, policy_result.text
    policy_body = policy_result.json()["result"]
    assert policy_body["assumptions"]["terminal_growth"] == "0"
    assert not {"operation_id", "session_id", "job_id"}.intersection(policy_body)
    assert (
        policy_body["policy_resolution"]["precedence"]["assumptions.terminal_growth"]
        == "caller"
    )
    assert (
        policy_body["policy_resolution"]["precedence"][
            "assumptions.wacc.risk_free_rate"
        ]
        == "policy"
    )
    assert (
        policy_body["input_digest"] == policy_body["policy_resolution"]["input_digest"]
    )

    repeated = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(partial),
    )
    assert repeated.status_code == 200
    assert repeated.json()["result"]["result_hash"] == policy_body["result_hash"]
    assert (
        repeated.json()["result"]["artifact_references"]
        == policy_body["artifact_references"]
    )

    resolved_assumptions = base.assumptions.model_copy(
        update={"terminal_growth": Decimal(0)}
    )
    explicit = base.model_copy(
        update={
            "assumptions": resolved_assumptions,
            "policy_id": policy.policy_id,
            "provenance": base.provenance.model_copy(
                update={"policy_version": policy.policy_version}
            ),
        }
    ).with_digest()
    explicit_result = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(explicit.model_dump(mode="json")),
    )
    assert explicit_result.status_code == 200, explicit_result.text
    explicit_body = explicit_result.json()["result"]
    assert explicit_body["input_digest"] == policy_body["input_digest"]
    assert explicit_body["result_hash"] == policy_body["result_hash"]
    assert explicit_body["per_share_value"] == policy_body["per_share_value"]
    assert [(node["node_id"], node["value"]) for node in explicit_body["nodes"]] == [
        (node["node_id"], node["value"]) for node in policy_body["nodes"]
    ]

    paths = client.app.openapi()["paths"]
    assert "/v1/valuation/calculate-automatically" not in paths
    assert "requestBody" in paths["/v1/valuation/calculate"]["post"]
    assert "requestBody" in paths["/v1/valuation/calculate-with-policy"]["post"]
    assert "requestBody" in paths["/v1/valuation/validate-with-policy"]["post"]
    calculate_envelope = client.app.openapi()["components"]["schemas"][
        "FundamentalCalculationRequestEnvelopeV1"
    ]
    assert calculate_envelope["properties"]["input"]["$ref"].endswith(
        "/ValuationInputV1"
    )
    assert "UncertaintyReportV1" in str(
        paths["/v1/valuation/calculate"]["post"]["responses"]["200"]
    )
    assert "UncertaintyReportV1" in str(
        paths["/v1/valuation/calculate-with-policy"]["post"]["responses"]["200"]
    )
    policy_envelope = client.app.openapi()["components"]["schemas"][
        "FundamentalPolicyCalculationRequestEnvelopeV1"
    ]
    assert policy_envelope["properties"]["input"]["$ref"].endswith(
        "/PolicyValuationInputV1"
    )
    policy_validation_envelope = client.app.openapi()["components"]["schemas"][
        "FundamentalPolicyValidationRequestEnvelopeV1"
    ]
    assert policy_validation_envelope["properties"]["input"]["$ref"].endswith(
        "/PolicyValuationInputV1"
    )


def test_policy_calculation_missing_release_and_unresolved_assumptions_are_stable():
    base = make_valuation()
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    )
    request = base.model_dump(mode="json")
    request["assumptions"] = {"terminal_growth": "0.02"}
    request["policy_id"] = "missing-policy"

    missing_validation = client.post(
        "/v1/valuation/validate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )
    assert missing_validation.status_code == 404
    assert missing_validation.json()["error"]["code"] == "POLICY_NOT_FOUND"

    missing = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "POLICY_NOT_FOUND"

    unsupported = base.model_dump(mode="json")
    unsupported["assumptions"] = {"terminal_growth": "0.02"}
    unsupported["policy_id"] = "fcff_dcf-us-gaap-public-v3"
    incomplete_validation = client.post(
        "/v1/valuation/validate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(unsupported),
    )
    assert incomplete_validation.status_code == 422
    assert incomplete_validation.json()["error"]["code"] == (
        "POLICY_ASSUMPTIONS_INCOMPLETE"
    )
    incomplete = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(unsupported),
    )
    assert incomplete.status_code == 422
    assert incomplete.json()["error"]["code"] == "POLICY_ASSUMPTIONS_INCOMPLETE"

    malformed = base.model_dump(mode="json")
    malformed.pop("policy_id")
    invalid = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(malformed),
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "invalid_request"


def test_calculate_requires_a_pinned_policy_while_validation_marks_active_selection():
    app = create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    client = TestClient(app)
    request = make_valuation().model_dump(mode="json")

    validation = client.post(
        "/v1/valuation/validate",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )
    assert validation.status_code == 200
    assert (
        validation.json()["result"]["policy_resolution"]["selection_mode"]
        == "exploratory_active"
    )
    assert validation.json()["result"]["quality_status"] == "provisional"
    assert "POLICY_NOT_PINNED_EXPLORATORY" in validation.json()["result"]["issue_codes"]

    calculation = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )
    assert calculation.status_code == 422
    assert calculation.json()["error"]["code"] == "POLICY_ID_REQUIRED"


def test_policy_calculation_executes_uncertainty_and_preserves_full_input_binding():
    base = make_valuation()
    policy = _policy_with_assumptions(base.assumptions)
    registry = PolicyRegistry(models=initial_model_specs(), policies=(policy,))
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            fact_repository=_FactRepository(),
            policy_registry=registry,
        )
    )
    request = base.model_dump(mode="json")
    request.update(
        {
            "policy_id": policy.policy_id,
            "assumptions": {"terminal_growth": "0.02"},
            "uncertainty": {
                "mode": "monte_carlo",
                "samples": 5,
                "seed": 7,
                "invalid_draw_policy": "skip",
                "parameters": [
                    {
                        "path": "assumptions.terminal_growth",
                        "distribution": "uniform",
                        "lower": "0.01",
                        "upper": "0.03",
                    }
                ],
            },
        }
    )
    response = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["requested_samples"] == 5
    assert result["valid_samples"] == 5
    assert result["input_digest"] != result["base"]["policy_resolution"]["input_digest"]
    assert result["input_digest"] != result["base"]["input_digest"]
    calculation_reference = next(
        item
        for item in result["base"]["artifact_references"]
        if item["artifact_type"] == "calculation_evidence"
    )
    calculation_content = client.app.state.application.artifact_content(
        calculation_reference["artifact_id"]
    )[1]
    calculation_evidence = CalculationEvidenceV1.model_validate_json(
        calculation_content
    )
    assert calculation_evidence.request.uncertainty.mode == "none"
    assert calculation_evidence.request.input_digest == result["base"]["input_digest"]
    assert (
        replay_calculation(
            calculation_evidence.request,
            calculation_evidence.calculation,
        ).status
        == "match"
    )
    uncertainty_reference = next(
        item
        for item in result["artifact_references"]
        if item["artifact_type"] == "uncertainty_evidence"
    )
    uncertainty_content = client.app.state.application.artifact_content(
        uncertainty_reference["artifact_id"]
    )[1]
    uncertainty_evidence = UncertaintyEvidenceV1.model_validate_json(
        uncertainty_content
    )
    assert uncertainty_evidence.report.input_digest == result["input_digest"]
    assert (
        uncertainty_evidence.report.base.input_digest == result["base"]["input_digest"]
    )
    assert "caller_approval" not in uncertainty_evidence.request

    explicit_uncertainty = UncertaintyV1.model_validate_json(
        json.dumps(request["uncertainty"])
    )
    explicit = base.model_copy(
        update={
            "policy_id": policy.policy_id,
            "provenance": base.provenance.model_copy(
                update={"policy_version": policy.policy_version}
            ),
            "assumptions": policy.assumptions,
            "uncertainty": explicit_uncertainty,
        }
    ).with_digest()
    explicit_response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(explicit.model_dump(mode="json")),
    )
    assert explicit_response.status_code == 200, explicit_response.text
    explicit_result = explicit_response.json()["result"]
    assert explicit_result["input_digest"] == result["input_digest"]
    assert explicit_result["base"]["input_digest"] == result["base"]["input_digest"]
    assert explicit_result["base"]["result_hash"] == result["base"]["result_hash"]


def test_policy_calculation_rejects_unsupported_model_family():
    bank_model = next(
        model
        for model in expansion_model_specs()
        if model.model_id == "bank_excess_return"
    )
    bank_policy = next(
        policy
        for policy in expansion_policy_records()
        if policy.model_id == bank_model.model_id
    )
    request = make_valuation().model_dump(mode="json")
    request.update(
        {
            "model_id": bank_model.model_id,
            "model_version": bank_model.model_version,
            "policy_id": bank_policy.policy_id,
            "assumptions": {},
        }
    )
    client = TestClient(create_app())

    response = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "POLICY_MODEL_UNSUPPORTED"


def test_policy_calculation_maps_repository_outage_to_retryable_unavailable():
    class UnavailablePolicyRepository:
        def get(self, policy_id: str):
            _ = policy_id
            raise RuntimeError("database unavailable")

    registry = PolicyRegistry(
        models=initial_model_specs(), repository=UnavailablePolicyRepository()
    )
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            fact_repository=_FactRepository(),
            policy_registry=registry,
        )
    )
    request = make_valuation().model_dump(mode="json")
    request["policy_id"] = "fcff-policy-v1"

    response = client.post(
        "/v1/valuation/calculate-with-policy",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "POLICY_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is True


def test_policy_lookup_preserves_ambiguous_release_error():
    class AmbiguousPolicyRepository:
        def get(self, policy_id: str):
            _ = policy_id
            raise PolicyError("POLICY_AMBIGUOUS", "policy ID has multiple releases")

    registry = PolicyRegistry(
        models=initial_model_specs(), repository=AmbiguousPolicyRepository()
    )
    client = TestClient(create_app(policy_registry=registry))

    response = client.request(
        "GET",
        "/v1/policies/fcff-policy-v1",
        headers=auth_headers(),
        json=make_internal_envelope({}),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "POLICY_AMBIGUOUS"


def test_policy_lookup_without_registry_is_retryable_unavailable():
    client = TestClient(create_app(require_metadata=True))

    response = client.request(
        "GET",
        "/v1/policies/fcff-policy-v1",
        headers=auth_headers(),
        json=make_internal_envelope({}),
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "POLICY_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is True


def test_new_internal_routes_reject_missing_or_invalid_signed_context():
    client = TestClient(create_app())
    missing_context = client.get(
        "/v1/policies/fcff_dcf-us-gaap-public-v3",
        headers=auth_headers(),
    )
    assert missing_context.status_code == 400
    assert missing_context.json()["error"]["code"] == "invalid_request"

    invalid_context = make_internal_envelope({})
    invalid_context["context"]["signature"] = "0" * 64
    response = client.request(
        "GET",
        "/v1/policies/fcff_dcf-us-gaap-public-v3",
        headers=auth_headers(),
        json=invalid_context,
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "internal_context_signature_invalid"


def test_validation_error_logs_only_a_sanitized_count(caplog):
    caplog.set_level("WARNING", logger="fundamental_service")
    client = TestClient(create_app())
    malformed = make_valuation().model_dump(mode="json")
    malformed.pop("model_id")
    header_correlation = "caller-header-correlation"
    body_correlation = "caller-body-correlation"
    headers = auth_headers()
    headers["X-Correlation-ID"] = header_correlation

    response = client.post(
        "/v1/valuation/validate",
        headers=headers,
        json=make_internal_envelope(malformed, correlation_id=body_correlation),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.headers["X-Correlation-ID"] == body_correlation
    assert response.json()["correlation_id"] == body_correlation
    records = [
        record
        for record in caplog.records
        if record.getMessage().startswith("fundamental_validation_error")
    ]
    assert len(records) == 1
    assert records[0].validation_error_count == 1
    assert records[0].route_template == "/v1/valuation/validate"
    assert not hasattr(records[0], "diagnostics")
    assert str(UUID(records[0].request_log_id)) == records[0].request_log_id
    error_record = next(
        record
        for record in caplog.records
        if record.getMessage().startswith("fundamental_error_response ")
    )
    assert error_record.request_log_id == records[0].request_log_id
    assert "model_id" not in caplog.text
    assert header_correlation not in caplog.text
    assert body_correlation not in caplog.text
    assert "request does not match the versioned service contract" not in caplog.text


def test_request_logs_redact_caller_correlation_and_dynamic_path(caplog):
    correlation = "customer@example.test"
    path_value = "private-customer-identifier"
    caller_request_id = "caller-chosen-request-id"
    caplog.set_level("INFO", logger="fundamental_service")
    client = TestClient(create_app())
    response = client.get(
        f"/v1/data/snapshots/{path_value}",
        headers={
            "X-Correlation-ID": correlation,
            "X-Server-Request-ID": caller_request_id,
        },
    )

    assert response.status_code == 400
    assert response.headers["X-Correlation-ID"] == correlation
    assert response.json()["correlation_id"] == correlation
    assert correlation not in caplog.text
    assert path_value not in caplog.text
    record = next(
        item
        for item in caplog.records
        if item.getMessage().startswith("fundamental_error_response ")
    )
    assert str(UUID(record.request_log_id)) == record.request_log_id
    assert record.request_log_id != correlation
    assert response.headers["X-Server-Request-ID"] == record.request_log_id
    assert response.headers["X-Server-Request-ID"] != caller_request_id
    assert record.route_template == "/v1/data/snapshots/{snapshot_id}"
    assert record.error_code == "SERVICE_ERROR"
    assert "invalid_request" not in caplog.text
    assert "request body is invalid" not in caplog.text
    assert "correlation_id_sha256" not in caplog.text

    success = client.get(
        "/livez",
        headers={
            "X-Correlation-ID": "successful-caller-correlation",
            "X-Server-Request-ID": caller_request_id,
        },
    )
    assert success.status_code == 200
    assert (
        str(UUID(success.headers["X-Server-Request-ID"]))
        == success.headers["X-Server-Request-ID"]
    )
    assert success.headers["X-Server-Request-ID"] != caller_request_id
    assert success.headers["X-Correlation-ID"] == "successful-caller-correlation"
    success_log = next(
        item
        for item in caplog.records
        if item.getMessage().startswith("fundamental_request ")
        and item.status_code == 200
    )
    assert success.headers["X-Server-Request-ID"] == success_log.request_log_id


def test_request_log_context_failure_preserves_the_response(monkeypatch, caplog):
    def fail_context(_request):
        raise OSError("private random source detail")

    monkeypatch.setattr(app_module, "create_request_log_context", fail_context)
    correlation = "caller-correlation"
    headers = auth_headers()
    headers["X-Correlation-ID"] = correlation

    with caplog.at_level("INFO", logger="fundamental_service"):
        client = TestClient(
            create_app(config=OperationsConfig.testing(valuation_diagnostics=True))
        )
        response = client.get("/livez", headers={"X-Correlation-ID": correlation})
        malformed = make_valuation().model_dump(mode="json")
        malformed.pop("model_id")
        error_response = client.post(
            "/v1/valuation/validate",
            headers=headers,
            json=make_internal_envelope(malformed, correlation_id=correlation),
        )

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == correlation
    assert error_response.status_code == 400
    assert error_response.json()["error"]["code"] == "invalid_request"
    assert error_response.headers["X-Correlation-ID"] == correlation
    assert error_response.json()["correlation_id"] == correlation
    assert "fundamental_request" not in caplog.text
    assert "fundamental_validation_error" not in caplog.text
    assert "fundamental_error_response" not in caplog.text
    assert correlation not in caplog.text
    assert "private random source detail" not in caplog.text


def test_metadata_startup_failure_log_omits_exception_text(caplog):
    class FailingMetadataStore:
        @staticmethod
        def start():
            raise RuntimeError("private database connection detail")

        @staticmethod
        def close():
            return None

    with caplog.at_level("ERROR", logger="fundamental_service"):
        with TestClient(create_app(metadata_store=FailingMetadataStore())) as client:
            assert client.get("/livez").status_code == 200

    records = [
        record
        for record in caplog.records
        if record.getMessage() == "fundamental_metadata_startup_failed"
    ]
    assert len(records) == 1
    assert records[0].exc_info is None
    assert "private database connection detail" not in caplog.text


@pytest.mark.parametrize("initialization_fails", [False, True])
def test_fiscal_build_initialization_gates_serving_and_closes_resources(
    monkeypatch: pytest.MonkeyPatch, initialization_fails: bool
) -> None:
    from fundamental_service.parser_action_contracts import ParserBuildIdentityV1

    events: list[str] = []

    class MetadataStore:
        def start(self) -> None:
            events.append("metadata_started")

        def publish_model(self, *args: object, **kwargs: object) -> None:
            pass

        def publish_policy(self, *args: object, **kwargs: object) -> None:
            pass

        def close(self) -> None:
            events.append("metadata_closed")

    def initialize() -> ParserBuildIdentityV1:
        assert events == ["metadata_started"]
        assert not getattr(app.state, "accepting_requests", False)
        events.append("build_initialized")
        if initialization_fails:
            raise RuntimeError("immutable build unavailable")
        return ParserBuildIdentityV1(
            implementation_digest="1" * 64,
            runtime_digest="2" * 64,
            output_schema_digest="3" * 64,
        )

    app = create_app(
        metadata_store=MetadataStore(), _initialize_fiscal_build=initialize
    )
    sink = app.state.valuation_diagnostic_sink
    close_sink = sink.close

    def close_diagnostics() -> None:
        events.append("diagnostics_closed")
        close_sink()

    monkeypatch.setattr(sink, "close", close_diagnostics)
    if initialization_fails:
        with pytest.raises(RuntimeError, match="immutable build unavailable"):
            with TestClient(app):
                pytest.fail("failed startup accepted traffic")
    else:
        with TestClient(app) as client:
            assert app.state.accepting_requests
            assert client.get("/livez").status_code == 200
            assert events == ["metadata_started", "build_initialized"]
    assert not app.state.accepting_requests
    assert events == [
        "metadata_started",
        "build_initialized",
        "diagnostics_closed",
        "metadata_closed",
    ]


def test_sec_ingestion_route_requires_a_valid_signed_context():
    client = TestClient(create_app())
    missing_context = client.post(
        "/v1/data/ingestions",
        headers=auth_headers(),
        json={"input": {}},
    )
    assert missing_context.status_code == 400
    assert missing_context.json()["error"]["code"] == "invalid_request"

    invalid_context = make_internal_envelope({})
    invalid_context["context"]["signature"] = "0" * 64
    rejected = client.post(
        "/v1/data/ingestions",
        headers=auth_headers(),
        json=invalid_context,
    )
    assert rejected.status_code == 401
    assert rejected.json()["error"]["code"] == "internal_context_signature_invalid"


def test_uncertainty_endpoint_runs_the_shared_calculator():
    payload = _bind_initial_policy(make_valuation()).model_dump(mode="json")
    payload["scenarios"] = [
        {"name": "base", "assumptions": {}},
        {"name": "downside", "assumptions": {"assumptions.terminal_growth": "0.01"}},
        {"name": "upside", "assumptions": {"assumptions.terminal_growth": "0.03"}},
    ]
    payload["sensitivity"] = [
        {"path": "assumptions.terminal_growth", "values": ["0.01", "0.03"]}
    ]
    payload["monte_carlo"] = {
        "uncertainty": {
            "mode": "monte_carlo",
            "samples": 10,
            "seed": 7,
            "invalid_draw_policy": "skip",
            "parameters": [
                {
                    "path": "assumptions.terminal_growth",
                    "distribution": "uniform",
                    "lower": "0.01",
                    "upper": "0.03",
                }
            ],
        }
    }
    payload = _with_uncertainty_digest(payload).model_dump(mode="json")
    response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["contract_version"] == "internal.v1"
    assert body["schema_version"] == "fundamental.v1"
    assert body["result"]["valid_samples"] == 10
    assert body["result"]["scenario_results"]


def test_uncertainty_digest_covers_sampling_and_scenario_controls():
    valuation = _bind_initial_policy(make_valuation())
    payload = valuation.model_dump(mode="json")
    payload.update(
        {
            "scenarios": [
                {"name": "base", "assumptions": {}},
                {
                    "name": "downside",
                    "assumptions": {"assumptions.terminal_growth": "0.01"},
                },
                {
                    "name": "upside",
                    "assumptions": {"assumptions.terminal_growth": "0.03"},
                },
            ],
            "sensitivity": [],
            "monte_carlo": {
                "uncertainty": {
                    "mode": "monte_carlo",
                    "samples": 10,
                    "seed": 7,
                    "invalid_draw_policy": "skip",
                    "parameters": [
                        {
                            "path": "assumptions.terminal_growth",
                            "distribution": "uniform",
                            "lower": "0.01",
                            "upper": "0.03",
                        }
                    ],
                },
                "sampler_version": "python-random-v1",
            },
        }
    )
    payload["uncertainty"] = {
        "mode": "monte_carlo",
        "samples": 10,
        "seed": 7,
        "invalid_draw_policy": "skip",
        "parameters": [
            {
                "path": "assumptions.terminal_growth",
                "distribution": "uniform",
                "lower": "0.01",
                "upper": "0.03",
            }
        ],
    }
    request = _with_uncertainty_digest(payload)
    changed = request.model_dump(mode="json")
    changed["monte_carlo"]["uncertainty"]["seed"] = 8
    with pytest.raises(ValidationError):
        UncertaintyRequestV1.model_validate_json(json.dumps(changed))

    payload = request.model_dump(mode="json")
    response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["base"]["input_digest"] != request.input_digest
    assert result["input_digest"] == request.input_digest
    assert result["valid_samples"] == 10


def test_capital_scenarios_bind_digest_and_retrieve_saved_evidence(tmp_path):
    valuation = _bind_initial_policy(make_valuation())
    payload = valuation.model_dump(mode="json")
    payload["uncertainty"] = {
        "mode": "scenarios",
        "scenarios": [
            {"name": "base", "assumptions": {}},
            {
                "name": "downside",
                "assumptions": {
                    "assumptions.capital_bridge.debt": "30",
                    "assumptions.capital_bridge.diluted_shares": "100",
                },
            },
            {
                "name": "upside",
                "assumptions": {
                    "assumptions.capital_bridge.debt": "5",
                    "assumptions.capital_bridge.diluted_shares": "125",
                },
            },
        ],
        "sensitivity": [
            {
                "path": "assumptions.capital_bridge.preferred_stock",
                "values": ["0", "10"],
            }
        ],
    }
    payload.pop("input_digest")
    validation = type(valuation).model_validate_json(json.dumps(payload)).with_digest()
    payload = validation.model_dump(mode="json")
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            ArtifactStore(tmp_path / "artifacts"),
            FilesystemContentStore(tmp_path / "content"),
            fact_repository=_FactRepository(),
        )
    )
    first = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert first.status_code == 200, first.text
    result = first.json()["result"]
    reference = next(
        item
        for item in result["artifact_references"]
        if item["artifact_type"] == "uncertainty_evidence"
    )
    url = f"/v1/artifacts/{reference['artifact_id']}/content"
    assert (
        client.request("GET", url, json=make_internal_envelope({})).status_code == 401
    )
    saved = client.request(
        "GET", url, headers=auth_headers(), json=make_internal_envelope({})
    )
    assert saved.status_code == 200, saved.text
    evidence = UncertaintyEvidenceV1.model_validate_json(saved.content)
    assert evidence.report.input_digest == validation.input_digest
    assert (
        evidence.request["uncertainty"]
        == validation.model_dump(mode="json")["uncertainty"]
    )
    assert "caller_approval" not in evidence.request
    assert len(evidence.report.scenario_results) == 3
    assert tuple(
        item.assumptions.capital_bridge.debt
        for item in evidence.report.scenario_results
    ) == (Decimal("5"), Decimal("30"), Decimal("5"))
    repeated = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["result"]["result_hash"] == result["result_hash"]
    assert (
        repeated.json()["result"]["artifact_references"]
        == result["artifact_references"]
    )
    payload["uncertainty"]["scenarios"][1]["assumptions"][
        "assumptions.capital_bridge.debt"
    ] = "31"
    rejected = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "invalid_request"
    assert (
        client.request(
            "GET", url, headers=auth_headers(), json=make_internal_envelope({})
        ).content
        == saved.content
    )

    payload["input_digest"] = None
    changed = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["result"]["input_digest"] != result["input_digest"]
    assert changed.json()["result"]["result_hash"] != result["result_hash"]


def test_calculate_executes_explicit_monte_carlo_controls():
    valuation = (
        make_valuation()
        .model_copy(
            update={
                "uncertainty": UncertaintyV1(
                    mode="monte_carlo",
                    samples=5,
                    seed=7,
                    invalid_draw_policy="skip",
                    parameters=(
                        {
                            "path": "assumptions.terminal_growth",
                            "distribution": "uniform",
                            "lower": Decimal("0.01"),
                            "upper": Decimal("0.03"),
                        },
                    ),
                ),
            }
        )
        .with_digest()
    )
    valuation = _bind_initial_policy(valuation)
    payload = valuation.model_dump(mode="json")
    response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["requested_samples"] == 5
    assert result["valid_samples"] == 5
    assert result["input_digest"] == valuation.input_digest
    assert result["base"]["input_digest"] != valuation.input_digest
    assert (
        result["base"]["policy_resolution"]["input_digest"]
        == result["base"]["input_digest"]
    )

    repeated_response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(valuation.model_dump(mode="json")),
    )
    assert repeated_response.status_code == 200, repeated_response.text
    assert (
        repeated_response.json()["result"]["base"]["result_hash"]
        == result["base"]["result_hash"]
    )


def test_calculate_rejects_scenario_mode_without_executable_controls():
    request = _bind_initial_policy(
        make_valuation()
        .model_copy(update={"uncertainty": UncertaintyV1(mode="scenarios")})
        .with_digest()
    )
    response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNCERTAINTY_INVALID"


def test_calculate_returns_version_bound_replayable_evidence():
    app = create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    client = TestClient(app)
    validation = app.state.application.validate_valuation(make_valuation())
    request = validation.input
    response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["policy_id"] == validation.policy_resolution.policy_id
    assert result["policy_version"] == validation.policy_resolution.policy_version
    assert result["trace"]["snapshot_manifest_digest"] == "b" * 64
    assert (
        result["trace"]["policy_digest"] == validation.policy_resolution.policy_digest
    )
    references = result["artifact_references"]
    assert len(references) == 1
    reference = references[0]
    record, content = app.state.application.artifact_content(reference["artifact_id"])
    assert record.content_hash == reference["content_hash"]
    assert hashlib.sha256(content).hexdigest() == reference["content_hash"]
    evidence = CalculationEvidenceV1.model_validate_json(content)
    assert evidence.calculation.result_hash == result["result_hash"]
    assert (
        evidence.calculation.trace.policy_digest
        == validation.policy_resolution.policy_digest
    )


def test_uncertainty_accepts_the_validated_request():
    valuation = (
        make_valuation()
        .model_copy(
            update={
                "uncertainty": UncertaintyV1(
                    mode="monte_carlo",
                    samples=5,
                    seed=7,
                    invalid_draw_policy="skip",
                    parameters=(
                        {
                            "path": "assumptions.terminal_growth",
                            "distribution": "uniform",
                            "lower": Decimal("0.01"),
                            "upper": Decimal("0.03"),
                        },
                    ),
                ),
            }
        )
        .with_digest()
    )
    valuation = _bind_initial_policy(valuation)
    payload = valuation.model_dump(mode="json")
    payload["monte_carlo"] = {
        "uncertainty": payload["uncertainty"],
        "sampler_version": "python-random-v1",
    }
    request = _with_uncertainty_digest(payload)
    payload = request.model_dump(mode="json")
    response = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    ).post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert response.status_code == 200
    assert response.json()["result"]["base"]["snapshot_id"] == "snapshot-1"


def test_liveness_is_public_and_readiness_requires_all_runtime_dependencies(
    tmp_path: Path,
):
    client = TestClient(
        create_app(
            _SnapshotRepository(),
            ArtifactStore(tmp_path / "artifacts"),
            FilesystemContentStore(tmp_path / "content"),
            fact_repository=_FactRepository(),
            config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
        )
    )
    assert client.get("/livez").status_code == 200
    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json() == {
        "contract_version": "internal.v1",
        "status": "ready",
        "capabilities": {"identity_resolution_configured": False},
    }


def test_production_readiness_requires_deployment_model_trust_roots(tmp_path: Path):
    common = {
        "snapshot_repository": _SnapshotRepository(),
        "artifact_store": ArtifactStore(tmp_path / "artifacts"),
        "content_store": FilesystemContentStore(tmp_path / "content"),
        "fact_repository": _FactRepository(),
        "config": OperationsConfig(service_token=TEST_SERVICE_TOKEN),
        "metadata_store": SimpleNamespace(ready=True),
        "require_metadata": True,
    }
    missing_roots = create_app(**common, model_inventory=ModelInventory())
    assert missing_roots.state.application.ready is False

    trust_roots_file = (
        Path(__file__).parent / "fixtures" / "development" / "model-trust-roots.json"
    )
    inventory = ModelInventory.from_deployment_file(
        expansion_model_specs(), trust_roots_file
    )
    configured_roots = create_app(**common, model_inventory=inventory)
    assert configured_roots.state.application.ready is True


def test_runtime_injects_deployment_data_release_trust_roots(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    from fundamental_service import app as fundamental_app
    from fundamental_service.data_releases import DataReleaseTrustRootsV1

    trust_roots_file = tmp_path / "data-release-trust-roots.json"
    trust_roots_file.write_text(
        json.dumps(
            {
                "verifiers": {
                    "release-ci": {
                        "workflow_identity": "github://example/release.yml",
                        "public_key_ed25519_base64": "W2SJycf9Dc9QVF58FkiG70BJHsBsfxsSMEF5foEXU14=",
                        "verification_suite_digest": "a" * 64,
                    }
                },
                "mapping_reviewers": {
                    "reviewer-1": "tfkAlTGPPwRM2OQLWEJT2Gd3vmK/ByITNOX9IZnPp/c="
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv(
        "FUNDAMENTAL_SERVICE_DATABASE_URL",
        "postgresql+asyncpg://fundamental:fundamental@localhost/fundamental",
    )
    monkeypatch.setenv(
        "FUNDAMENTAL_DATA_RELEASE_TRUST_ROOTS_FILE", str(trust_roots_file)
    )
    from fundamental_service.capabilities.source.source_admission import (
        SourceUsePolicyV1,
    )

    source_use_policy = SourceUsePolicyV1(policy_version="synthetic-empty-catalog-v1")
    source_use_file = tmp_path / "source-use-policy.json"
    source_use_file.write_text(source_use_policy.model_dump_json())
    monkeypatch.setenv("FUNDAMENTAL_SOURCE_USE_POLICY_FILE", str(source_use_file))
    monkeypatch.setenv("FUNDAMENTAL_SOURCE_USE_POLICY_DIGEST", source_use_policy.digest)

    captured: dict[str, object] = {}
    monkeypatch.setattr(
        fundamental_app,
        "PostgresMetadataStore",
        lambda *_, **kwargs: captured.update(kwargs)
        or SimpleNamespace(close=lambda: None),
    )
    monkeypatch.setattr(
        fundamental_app.ModelInventory,
        "from_deployment_file",
        lambda *_args: object(),
    )
    for name in (
        "PostgresSnapshotRepository",
        "PostgresCanonicalFactRepository",
        "PostgresContentStore",
        "PostgresArtifactStore",
        "MetadataModelRepository",
        "MetadataPolicyRepository",
        "PolicyRegistry",
    ):
        monkeypatch.setattr(fundamental_app, name, lambda *_args, **_kwargs: object())
    original_readers = object()
    read_artifacts, read_content = object(), object()
    reader_bindings = []

    class Originals:
        def with_readers(self, artifacts, content):
            reader_bindings.append((artifacts, content))
            return original_readers

    originals = Originals()
    monkeypatch.setattr(
        fundamental_app,
        "PostgresArtifactStore",
        lambda *_args, **_kwargs: SimpleNamespace(as_read_only=lambda: read_artifacts),
    )
    monkeypatch.setattr(
        fundamental_app,
        "PostgresContentStore",
        lambda *_args, **_kwargs: SimpleNamespace(as_read_only=lambda: read_content),
    )

    class Acquisition:
        def original_preparation(self):
            return originals

    acquisition = Acquisition()
    monkeypatch.setattr(
        fundamental_app, "build_runtime_sec_acquisition", lambda **_kwargs: acquisition
    )
    monkeypatch.setattr(fundamental_app, "create_app", lambda **kwargs: kwargs)

    composed = create_runtime_app()

    roots = DataReleaseTrustRootsV1.from_file(trust_roots_file)
    assert captured["data_release_trust_roots"] == roots
    assert composed["metadata_store"] is not None
    assert composed["source_use_policy"] == source_use_policy
    assert composed["sec_acquisition"] is acquisition
    assert composed["statement_originals"] is originals

    assert reader_bindings == []
    assert not (tmp_path / "data" / "content").exists()
    reads = composed["annual_reads"]()
    assert reads.artifacts is read_artifacts
    assert reads.content is read_content
    assert reads.originals is original_readers
    assert reader_bindings == [(read_artifacts, read_content)]


def test_snapshot_resolution_pins_only_active_release_facts():
    snapshot = _SnapshotRepository().snapshot
    snapshot.parser_version = "arelle-release==2.47.4"
    snapshot.taxonomy_manifest_id = "taxonomy-v1"
    fact = _canonical_fact("fact-revenue", "revenue")
    fact_ref = {
        "fact_id": fact.fact_id,
        "fact_digest": sha256_digest(fact.model_dump(mode="json")),
    }
    snapshot_ref = {
        "snapshot_id": snapshot.snapshot_id,
        "manifest_digest": snapshot.manifest_digest,
        "facts": (fact_ref,),
        "fact_set_digest": sha256_digest((fact_ref,)),
    }
    manifest_payload = {
        "profile_id": "sec-public-pit-v1",
        "release_id": "release-1",
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        "snapshot_refs": (snapshot_ref,),
        "mapping_refs": (
            MappingRefV1(mapping_id="mapping-1", mapping_digest="c" * 64),
        ),
        "taxonomy_refs": (
            ArtifactRefV1(
                artifact_id="taxonomy-1",
                content_hash="d" * 64,
                media_type="application/zip",
                role="taxonomy",
            ),
        ),
        "parser_version": "arelle-release==2.47.4",
        "quality_profile_digest": "e" * 64,
        "required_fields": ("revenue",),
        "artifact_refs": (
            ArtifactRefV1(
                artifact_id="quality-1",
                content_hash="f" * 64,
                media_type="application/json",
                role="quality-evidence",
            ),
        ),
    }
    manifest = DataReleaseManifestV1(
        **manifest_payload,
        manifest_digest=sha256_digest(manifest_payload),
    )
    active_release = ActiveDataReleaseWithManifestV1(
        active=ActiveDataReleaseV1(
            profile_id=manifest.profile_id,
            manifest_digest=manifest.manifest_digest,
            revision=3,
            activated_at=datetime(2026, 1, 2, tzinfo=UTC),
        ),
        manifest=manifest,
    )
    decoy = SimpleNamespace(
        **{
            **snapshot.__dict__,
            "snapshot_id": "snapshot-outside-release",
            "manifest_digest": "9" * 64,
        }
    )
    active_release_state = {"value": active_release}
    metadata = SimpleNamespace(
        get_active_data_release_with_manifest=lambda profile_id: (
            active_release_state["value"] if profile_id == manifest.profile_id else None
        )
    )
    app = create_app(
        _ReleaseSnapshotRepository(decoy, snapshot),
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    request = SnapshotResolutionRequestV1(
        contract_version="fundamental.v1",
        release_profile_id=manifest.profile_id,
        identity=snapshot.identity,
        valuation_timestamp=snapshot.valuation_timestamp,
        source_selection_policy="pit-v1",
        coverage_profile="us-gaap-public-v1",
        required_fields=("revenue",),
    )

    response = TestClient(app).post(
        "/v1/data/snapshots/resolve",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )

    assert response.status_code == 200
    result = response.json()["result"]
    assert result["snapshot_id"] == snapshot.snapshot_id
    assert result["historical_facts"] == [fact.fact_id]
    assert result["data_release_manifest_digest"] == manifest.manifest_digest

    undeclared_fact = FactRefV1(fact_id="fact-outside-release", fact_digest="0" * 64)
    bad_snapshot_ref = SnapshotRefV1(
        snapshot_id=snapshot.snapshot_id,
        manifest_digest=snapshot.manifest_digest,
        facts=(undeclared_fact,),
        fact_set_digest=sha256_digest((undeclared_fact,)),
    )
    bad_manifest_payload = manifest.model_dump(
        mode="python", exclude={"manifest_digest"}
    )
    bad_manifest_payload["snapshot_refs"] = (bad_snapshot_ref,)
    bad_manifest = DataReleaseManifestV1(
        **bad_manifest_payload,
        manifest_digest=sha256_digest(bad_manifest_payload),
    )
    active_release_state["value"] = ActiveDataReleaseWithManifestV1(
        active=ActiveDataReleaseV1(
            profile_id=bad_manifest.profile_id,
            manifest_digest=bad_manifest.manifest_digest,
            revision=4,
            activated_at=datetime(2026, 1, 3, tzinfo=UTC),
        ),
        manifest=bad_manifest,
    )
    mismatch = TestClient(app).post(
        "/v1/data/snapshots/resolve",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert mismatch.status_code == 409
    assert mismatch.json()["error"]["code"] == "DATA_RELEASE_FACT_MISMATCH"


def test_release_fact_verification_ignores_point_in_time_selection_annotations():
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    manifest = _release_manifest_for(snapshot, (fact,))
    selected = fact.model_copy(
        update={
            "rejected_candidates": ("fact-older",),
            "point_in_time_policy": "pit-v1",
            "selection_reason": "latest_available_after_fact_key_point_in_time_selection",
        }
    )

    FundamentalApplication._verify_release_snapshot_and_facts(
        manifest,
        snapshot,
        (selected,),
        required_fields=("revenue",),
    )

    assert (
        canonical_fact_digest(selected)
        == manifest.snapshot_refs[0].facts[0].fact_digest
    )


def test_facts_calculation_evidence_and_replay_keep_the_pinned_release(
    tmp_path: Path,
):
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    artifacts = ArtifactStore(tmp_path / "artifacts")
    manifest = _release_manifest_for(snapshot, (fact,), artifacts=artifacts)
    metadata = SimpleNamespace(
        get_data_release_manifest=lambda digest: (
            manifest if digest == manifest.manifest_digest else None
        ),
        get_data_release_verification=lambda digest: _release_verification_for(manifest)
        if digest == manifest.manifest_digest
        else None,
    )
    app = create_app(
        snapshot_repository=_SnapshotRepository(),
        artifact_store=artifacts,
        content_store=FilesystemContentStore(tmp_path / "content"),
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    read_facts = app.state.application.read_facts(
        FactsReadRequestV1(
            contract_version="fundamental.v1",
            snapshot_id=snapshot.snapshot_id,
            data_release_manifest_digest=manifest.manifest_digest,
            required_fields=("revenue",),
        )
    )
    assert read_facts.data_release_manifest_digest == manifest.manifest_digest
    assert tuple(item.fact_id for item in read_facts.facts) == (fact.fact_id,)

    valuation = make_valuation()
    valuation = valuation.model_copy(
        update={
            "historical_facts": (fact.fact_id,),
            "valuation_context": valuation.valuation_context.model_copy(
                update={"data_release_manifest_digest": manifest.manifest_digest}
            ),
            "provenance": valuation.provenance.model_copy(
                update={"fact_ids": (fact.fact_id,)}
            ),
            "input_digest": None,
        }
    ).with_digest()
    request = _bind_initial_policy(valuation)
    response = TestClient(app).post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["trace"]["data_release_manifest_digest"] == manifest.manifest_digest
    reference = result["artifact_references"][0]
    record, content = app.state.application.artifact_content(reference["artifact_id"])
    assert manifest.manifest_digest in record.dependency_hashes
    evidence = CalculationEvidenceV1.model_validate_json(content)
    assert (
        evidence.request.valuation_context.data_release_manifest_digest
        == manifest.manifest_digest
    )

    replay = replay_calculation(
        request,
        CalculationArtifactV1.model_validate_json(json.dumps(result)),
    )
    assert replay.status == "match"
    assert replay.dependency_versions["data_release"] == manifest.manifest_digest


@pytest.mark.parametrize(
    "role", ("taxonomy", "quality-evidence", "verification-evidence")
)
def test_direct_calculation_rejects_withdrawn_release_dependencies(tmp_path, role):
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    artifacts = ArtifactStore(tmp_path / "artifacts")
    manifest = _release_manifest_for(snapshot, (fact,), artifacts=artifacts)
    verification = _release_verification_for(manifest)
    metadata = SimpleNamespace(
        get_data_release_manifest=lambda digest: manifest
        if digest == manifest.manifest_digest
        else None,
        get_data_release_verification=lambda digest: verification
        if digest == manifest.manifest_digest
        else None,
    )
    app = create_app(
        snapshot_repository=_SnapshotRepository(),
        artifact_store=artifacts,
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    valuation = make_valuation()
    request = _bind_initial_policy(
        valuation.model_copy(
            update={
                "historical_facts": (fact.fact_id,),
                "valuation_context": valuation.valuation_context.model_copy(
                    update={"data_release_manifest_digest": manifest.manifest_digest}
                ),
                "provenance": valuation.provenance.model_copy(
                    update={"fact_ids": (fact.fact_id,)}
                ),
                "input_digest": None,
            }
        ).with_digest()
    )
    client = TestClient(app)

    def execute():
        return client.post(
            "/v1/valuation/calculate",
            headers=auth_headers(),
            json=make_internal_envelope(request.model_dump(mode="json")),
        )

    first = execute()
    assert first.status_code == 200, first.text
    ref = next(
        ref
        for ref in (
            *manifest.taxonomy_refs,
            *manifest.artifact_refs,
            *verification.evidence_refs,
        )
        if ref.role == role
    )
    retained = artifacts.read(ref.artifact_id)
    artifacts.invalidate(ref.artifact_id)
    assert artifacts.read(ref.artifact_id) == retained
    response = execute()
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "ARTIFACT_EVIDENCE_INVALID"


def test_valuation_evidence_read_uses_profile_roles_and_abstains_on_missing_facts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    artifacts = ArtifactStore(tmp_path / "artifacts")
    manifest = _release_manifest_for(snapshot, (fact,), artifacts=artifacts)
    metadata = SimpleNamespace(
        get_data_release_manifest=lambda digest: (
            manifest if digest == manifest.manifest_digest else None
        ),
        get_data_release_verification=lambda digest: _release_verification_for(manifest)
        if digest == manifest.manifest_digest
        else None,
    )
    app = create_app(
        snapshot_repository=_SnapshotRepository(),
        artifact_store=artifacts,
        content_store=FilesystemContentStore(tmp_path / "content"),
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )

    response = TestClient(app).post(
        "/v1/valuation/evidence/facts",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
            }
        ),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["quality_status"] == "abstain"
    assert result["facts"][0]["fact_id"] == fact.fact_id
    assert "cash_and_equivalents" in result["missing_fields"]
    assert "DATA_RELEASE_FIELDS_UNAVAILABLE" in result["issue_codes"]
    assert result["profile_id"] == "fcff-valuation-requirements-v4"

    preparation = TestClient(app).post(
        "/v1/valuation/prepare",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
            }
        ),
    )

    assert preparation.status_code == 200, preparation.text
    preparation_result = preparation.json()["result"]
    assert preparation_result["status"] == "abstained"
    assert preparation_result["quality_status"] == "abstain"
    assert preparation_result["input"] is None
    assert len(preparation_result["preparation_digest"]) == 64
    bridge = preparation_result["capital_bridge_evidence"]
    assert bridge["status"] == "missing"
    assert bridge["supporting_status"] == "missing"
    assert "equity_award_inventory" in bridge["supporting_roles"]
    assert "equity_award_inventory" not in bridge["required_roles"]
    assert "issuer_wide_share_claims_inventory" in bridge["supporting_roles"]
    assert "issuer_wide_share_claims_inventory" in bridge["supporting_missing_evidence"]
    assert bridge["valuation_eligibility"] == "not_evaluated"
    assert "cash_and_equivalents" in bridge["missing_evidence"]
    assert {row["role"] for row in bridge["roles"]} == (
        set(bridge["required_roles"]) | set(bridge["supporting_roles"])
    )
    operation = app.openapi()["paths"]["/v1/valuation/prepare"]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("/FundamentalValuationPreparationRequestEnvelopeV1")
    assert "AutomaticValuationPreparationV1" in str(operation["responses"]["200"])

    from test_valuation_preparation import _facts, _market_policy, _prepare

    prepared = _prepare(_facts(), market_policy=_market_policy())
    monkeypatch.setattr(
        "fundamental_service.application.service.prepare_automatic_valuation",
        lambda *_args, **_kwargs: prepared,
    )
    assessed = TestClient(app).post(
        "/v1/valuation/prepare",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
            }
        ),
    )
    assert assessed.status_code == 200, assessed.text
    assessment = assessed.json()["result"]
    bridge = assessment["capital_bridge_evidence"]
    assert bridge["valuation_eligibility"] == "not_eligible"
    assert "INSUFFICIENT_QUALITY" in bridge["eligibility_report"]["issue_codes"]
    assert "MISSING_REQUIRED_FACT" in bridge["eligibility_report"]["issue_codes"]
    assert bridge["eligibility_policy_id"] == "quality-policy-v1"
    assert bridge["model_spec_digest"] == sha256_digest(initial_model_specs()[0])
    assert bridge["input_digest"] == assessment["input"]["input_digest"]
    assert assessment["quality_status"] == "provisional"
    assert assessment["preparation_digest"] != prepared.preparation_digest


def test_valuation_preparation_embeds_pinned_companyfacts_role_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    artifacts = ArtifactStore(tmp_path / "artifacts")
    manifest = _release_manifest_for(snapshot, (fact,), artifacts=artifacts)
    metadata = _DataReleaseMetadata()
    metadata.publish_data_release_candidate(
        manifest, _release_verification_for(manifest)
    )
    output_payload = {
        "protocol": "fundamental.sec-companyfacts-role-evidence.v1",
        "identity": snapshot.identity,
        "model_id": "fcff_dcf",
        "profile_id": "fcff-valuation-requirements-v4",
        "profile_digest": "d" * 64,
        "snapshot_id": snapshot.snapshot_id,
        "snapshot_manifest_digest": snapshot.manifest_digest,
        "data_release_manifest_digest": manifest.manifest_digest,
        "valuation_timestamp": snapshot.valuation_timestamp,
        "role_map_version": COMPANYFACTS_ROLE_MAP_VERSION,
        "role_map_digest": companyfacts_role_map_digest(),
        "capture": None,
        "filing_witnesses": (),
        "observations": (),
        "roles": (
            CompanyFactsRoleResultV1(
                role="cash_and_equivalents",
                status="missing",
                issue_codes=("COMPANYFACTS_OBSERVATION_NOT_FOUND",),
            ),
        ),
        "status": "refused",
        "eligibility": "not_evaluated",
        "issue_codes": ("COMPANYFACTS_FILING_WITNESS_UNAVAILABLE",),
    }
    output = CompanyFactsRoleEvidenceV1(
        **output_payload,
        artifact_digest=sha256_digest(output_payload),
    )

    class FakeSecAcquisition(SecAcquisitionUseCase):
        def __init__(self):
            pass

        def capture_companyfacts_role_evidence(self, **kwargs):
            assert kwargs["snapshot"].snapshot_id == snapshot.snapshot_id
            assert kwargs["data_release_manifest_digest"] == manifest.manifest_digest
            assert kwargs["model_id"] == "fcff_dcf"
            return output

    app = create_app(
        _SnapshotRepository(),
        artifacts,
        FilesystemContentStore(tmp_path / "content"),
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        sec_acquisition=FakeSecAcquisition(),
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )

    response = TestClient(app).post(
        "/v1/valuation/prepare",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
                "include_companyfacts_candidates": True,
            }
        ),
    )

    assert response.status_code == 200, response.text
    result = response.json()["result"]
    evidence = result["companyfacts_role_evidence"]
    assert result["status"] == "abstained"
    assert evidence["snapshot_manifest_digest"] == snapshot.manifest_digest
    assert evidence["data_release_manifest_digest"] == manifest.manifest_digest
    assert evidence["eligibility"] == "not_evaluated"
    assert evidence["status"] == "refused"
    assert len(result["preparation_digest"]) == 64
    assert len(result["base_preparation_digest"]) == 64

    from test_valuation_preparation import _facts, _market_policy, _prepare

    prepared = _prepare(_facts(), market_policy=_market_policy())
    monkeypatch.setattr(
        FundamentalApplication, "prepare_valuation", lambda *_args, **_kwargs: prepared
    )
    monkeypatch.setattr(
        FakeSecAcquisition,
        "capture_companyfacts_role_evidence",
        lambda *_args, **_kwargs: pytest.fail(
            "prepared valuations must not capture candidates"
        ),
    )
    prepared_response = TestClient(app).post(
        "/v1/valuation/prepare",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
                "include_companyfacts_candidates": True,
            }
        ),
    )
    assert prepared_response.status_code == 200, prepared_response.text
    assert (
        prepared_response.json()["result"]["preparation_digest"]
        == prepared.preparation_digest
    )
    assert "companyfacts_role_evidence" not in prepared_response.json()["result"]


def test_valuation_evidence_read_rejects_a_fact_digest_mismatch(tmp_path: Path):
    snapshot = _SnapshotRepository().snapshot
    fact = _canonical_fact("fact-revenue", "revenue")
    manifest = _release_manifest_for(snapshot, (fact,))
    metadata = SimpleNamespace(
        get_data_release_manifest=lambda digest: (
            manifest if digest == manifest.manifest_digest else None
        )
    )

    class MismatchingFactRepository(_CanonicalFactRepository):
        def get(self, fact_id: str):
            return super().get(fact_id).model_copy(update={"value": Decimal("101")})

    app = create_app(
        snapshot_repository=_SnapshotRepository(),
        artifact_store=ArtifactStore(tmp_path / "artifacts"),
        content_store=FilesystemContentStore(tmp_path / "content"),
        fact_repository=MismatchingFactRepository(),
        metadata_store=metadata,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )

    response = TestClient(app).post(
        "/v1/valuation/evidence/facts",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "data_release_manifest_digest": manifest.manifest_digest,
                "model_id": "fcff_dcf",
            }
        ),
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "DATA_RELEASE_FACT_MISMATCH"


def test_snapshot_resolution_cache_isolated_by_active_release_dependencies():
    first_snapshot = _SnapshotRepository().snapshot
    first_snapshot.snapshot_id = "snapshot-cache-one"
    first_snapshot.manifest_digest = "a" * 64
    first_snapshot.parser_version = "arelle-release==2.47.4"
    first_snapshot.taxonomy_manifest_id = "taxonomy-v1"
    second_snapshot = _SnapshotRepository().snapshot
    second_snapshot.snapshot_id = "snapshot-cache-two"
    second_snapshot.manifest_digest = "b" * 64
    second_snapshot.parser_version = "arelle-release==2.47.4"
    second_snapshot.taxonomy_manifest_id = "taxonomy-v1"
    first_fact = _canonical_fact("fact-cache-one", "revenue")
    second_fact = _canonical_fact("fact-cache-two", "revenue")
    facts_by_snapshot = {
        first_snapshot.snapshot_id: (first_fact,),
        second_snapshot.snapshot_id: (second_fact,),
    }
    manifest_one = _release_manifest_for(first_snapshot, (first_fact,))
    manifest_two = _release_manifest_for(second_snapshot, (second_fact,))
    active_state = {
        "value": ActiveDataReleaseWithManifestV1(
            active=ActiveDataReleaseV1(
                profile_id=manifest_one.profile_id,
                manifest_digest=manifest_one.manifest_digest,
                revision=1,
                activated_at=datetime(2026, 1, 1, tzinfo=UTC),
            ),
            manifest=manifest_one,
        )
    }
    metadata = SimpleNamespace(
        get_active_data_release_with_manifest=lambda profile_id: (
            active_state["value"] if profile_id == manifest_one.profile_id else None
        )
    )
    fact_repository = SimpleNamespace(
        get={
            first_fact.fact_id: first_fact,
            second_fact.fact_id: second_fact,
        }.__getitem__,
        resolve=lambda *, snapshot, valuation_timestamp, required_fields: (
            facts_by_snapshot[snapshot.snapshot_id]
        ),
    )
    app = create_app(
        _ReleaseSnapshotRepository(first_snapshot, second_snapshot),
        fact_repository=fact_repository,
        metadata_store=metadata,
    )
    request = SnapshotResolutionRequestV1(
        contract_version="fundamental.v1",
        identity=first_snapshot.identity,
        valuation_timestamp=first_snapshot.valuation_timestamp,
        source_selection_policy="pit-v1",
        coverage_profile="us-gaap-public-v1",
        required_fields=("revenue",),
        release_profile_id=manifest_one.profile_id,
    )

    first = app.state.application.resolve_snapshot(request)
    repeated = app.state.application.resolve_snapshot(request)
    assert first.snapshot_id == first_snapshot.snapshot_id
    assert repeated == first
    assert "fundamental_service_cache_hit_total 1" in (
        app.state.metrics.render_prometheus()
    )

    active_state["value"] = ActiveDataReleaseWithManifestV1(
        active=ActiveDataReleaseV1(
            profile_id=manifest_two.profile_id,
            manifest_digest=manifest_two.manifest_digest,
            revision=2,
            activated_at=datetime(2026, 1, 2, tzinfo=UTC),
        ),
        manifest=manifest_two,
    )
    after_activation = app.state.application.resolve_snapshot(request)
    assert after_activation.snapshot_id == second_snapshot.snapshot_id
    assert after_activation.data_release_manifest_digest == manifest_two.manifest_digest
    assert "fundamental_service_cache_miss_total 2" in (
        app.state.metrics.render_prometheus()
    )


def test_production_fact_reads_require_a_pinned_release_digest():
    snapshot = _SnapshotRepository().snapshot
    manifest = _release_manifest_for(
        snapshot, (_canonical_fact("fact-revenue", "revenue"),)
    )
    metadata = SimpleNamespace(
        get_data_release_manifest=lambda digest: (
            manifest if digest == manifest.manifest_digest else None
        )
    )
    app = create_app(
        snapshot_repository=_SnapshotRepository(),
        fact_repository=_CanonicalFactRepository(),
        metadata_store=metadata,
        require_metadata=True,
    )

    response = TestClient(app).request(
        "GET",
        "/v1/data/facts",
        headers=auth_headers(),
        json=make_internal_envelope(
            {
                "contract_version": "fundamental.v1",
                "snapshot_id": snapshot.snapshot_id,
                "required_fields": ["revenue"],
            }
        ),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "DATA_RELEASE_MANIFEST_REQUIRED"


def test_data_release_operations_are_signed_authorized_and_compare_and_swap():
    metadata = _DataReleaseMetadata()
    client = TestClient(
        create_app(
            config=OperationsConfig(
                service_token=TEST_SERVICE_TOKEN,
                rate_limit_per_minute=10_000,
                release_publish_authorized_organizations=frozenset({"publisher"}),
                release_activation_authorized_organizations=frozenset({"operator"}),
            ),
            metadata_store=metadata,
            require_metadata=True,
        )
    )
    fact = _canonical_fact("fact-revenue", "revenue")
    first_snapshot = _SnapshotRepository().snapshot
    second_snapshot = _SnapshotRepository().snapshot
    second_snapshot.snapshot_id = "snapshot-release-two"
    second_snapshot.manifest_digest = "9" * 64
    rejected_snapshot = _SnapshotRepository().snapshot
    rejected_snapshot.snapshot_id = "snapshot-rejected"
    rejected_snapshot.manifest_digest = "8" * 64
    first = _release_manifest_for(first_snapshot, (fact,))
    second = _release_manifest_for(second_snapshot, (fact,))
    rejected = _release_manifest_for(rejected_snapshot, (fact,))

    denied = client.post(
        "/v1/data/releases/candidates",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope(
            {
                "manifest": first.model_dump(mode="json"),
                "verification": _release_verification_for(first).model_dump(
                    mode="json"
                ),
            },
            organization_id="operator",
        ),
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "DATA_RELEASE_FORBIDDEN"
    assert metadata.candidates == {}

    published = client.post(
        "/v1/data/releases/candidates",
        headers=auth_headers(organization_id="publisher"),
        json=make_internal_envelope(
            {
                "manifest": first.model_dump(mode="json"),
                "verification": _release_verification_for(first).model_dump(
                    mode="json"
                ),
            },
            organization_id="publisher",
        ),
    )
    assert published.status_code == 200, published.text
    assert published.json()["result"]["manifest_digest"] == first.manifest_digest

    activation = {
        "manifest_digest": first.manifest_digest,
        "expected_revision": 0,
        "expected_manifest_digest": None,
        "operation": "activate",
        "command_id": "activation-one",
        "reason": "Initial release acceptance",
    }
    activated = client.post(
        f"/v1/data/releases/{first.profile_id}/activate",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope(activation, organization_id="operator"),
    )
    assert activated.status_code == 200, activated.text
    assert activated.json()["result"]["active"]["revision"] == 1
    assert metadata.commands[-1].actor_id == "subject-test"
    assert metadata.commands[-1].organization_id == "operator"
    assert metadata.commands[-1].correlation_id == "correlation-test"

    active_read = client.request(
        "GET",
        f"/v1/data/releases/{first.profile_id}",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope({}, organization_id="operator"),
    )
    assert active_read.status_code == 200
    assert active_read.json()["result"]["manifest"]["manifest_digest"] == (
        first.manifest_digest
    )

    metadata.rejected_candidates.add(rejected.manifest_digest)
    rejected_response = client.post(
        "/v1/data/releases/candidates",
        headers=auth_headers(organization_id="publisher"),
        json=make_internal_envelope(
            {
                "manifest": rejected.model_dump(mode="json"),
                "verification": _release_verification_for(rejected).model_dump(
                    mode="json"
                ),
            },
            organization_id="publisher",
        ),
    )
    assert rejected_response.status_code == 422
    unchanged = metadata.get_active_data_release_with_manifest(first.profile_id)
    assert unchanged is not None
    assert unchanged.active.revision == 1
    assert unchanged.active.manifest_digest == first.manifest_digest

    second_publish = client.post(
        "/v1/data/releases/candidates",
        headers=auth_headers(organization_id="publisher"),
        json=make_internal_envelope(
            {
                "manifest": second.model_dump(mode="json"),
                "verification": _release_verification_for(second).model_dump(
                    mode="json"
                ),
            },
            organization_id="publisher",
        ),
    )
    assert second_publish.status_code == 200, second_publish.text

    stale_activation = {
        **activation,
        "manifest_digest": second.manifest_digest,
        "command_id": "activation-stale",
    }
    stale = client.post(
        f"/v1/data/releases/{first.profile_id}/activate",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope(stale_activation, organization_id="operator"),
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "DATA_RELEASE_POINTER_CONFLICT"

    second_activation = {
        **stale_activation,
        "expected_revision": 1,
        "expected_manifest_digest": first.manifest_digest,
        "command_id": "activation-two",
    }
    activated_second = client.post(
        f"/v1/data/releases/{first.profile_id}/activate",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope(second_activation, organization_id="operator"),
    )
    assert activated_second.status_code == 200, activated_second.text
    assert activated_second.json()["result"]["active"]["manifest_digest"] == (
        second.manifest_digest
    )

    rollback = {
        **second_activation,
        "manifest_digest": first.manifest_digest,
        "expected_revision": 2,
        "expected_manifest_digest": second.manifest_digest,
        "operation": "rollback",
        "command_id": "rollback-one",
        "reason": "Restore prior verified release",
    }
    rolled_back = client.post(
        f"/v1/data/releases/{first.profile_id}/rollback",
        headers=auth_headers(organization_id="operator"),
        json=make_internal_envelope(rollback, organization_id="operator"),
    )
    assert rolled_back.status_code == 200, rolled_back.text
    assert rolled_back.json()["result"]["active"]["revision"] == 3
    assert rolled_back.json()["result"]["active"]["manifest_digest"] == (
        first.manifest_digest
    )

    schema = client.app.openapi()
    assert "FundamentalDataReleaseCandidateRequestEnvelopeV1" in str(schema)
    assert "FundamentalDataReleaseLookupRequestEnvelopeV1" in str(schema)
    assert "FundamentalDataReleaseActivationRequestEnvelopeV1" in str(schema)
    metrics = client.get("/metrics").text
    assert "fundamental_service_data_release_candidate_publish_total 2" in metrics
    assert "fundamental_service_data_release_activation_total 2" in metrics
    assert "fundamental_service_data_release_rollback_total 1" in metrics


def test_internal_endpoints_require_signed_context_and_redact_credentials():
    client = TestClient(
        create_app(config=OperationsConfig(service_token="super-secret-token"))
    )
    response = client.request(
        "GET",
        "/v1/data/snapshots/snapshot-1",
        json={"context": {}, "input": {}},
    )
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "internal_auth_missing"
    assert "super-secret-token" not in response.text
    assert body["correlation_id"] == response.headers["X-Correlation-ID"]


def test_expired_deadline_and_calculation_budget_are_stable_errors():
    value = make_valuation().model_dump(mode="json")
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    )
    expired = client.post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(
            _with_uncertainty_digest(
                {
                    **_bind_initial_policy(make_valuation()).model_dump(mode="json"),
                    "scenarios": [],
                    "sensitivity": [],
                    "monte_carlo": None,
                }
            ).model_dump(mode="json"),
            deadline_at=datetime(2020, 1, 1, tzinfo=UTC),
            issued_at=datetime(2019, 1, 1, tzinfo=UTC),
        ),
    )
    assert expired.status_code == 408
    assert expired.json()["error"]["code"] == "REQUEST_DEADLINE_EXCEEDED"

    limited = TestClient(
        create_app(
            _SnapshotRepository(),
            fact_repository=_FactRepository(),
            config=OperationsConfig(
                service_token=TEST_SERVICE_TOKEN, max_calculation_samples=2
            ),
        )
    )
    value = _bind_initial_policy(make_valuation()).model_dump(mode="json")
    value["monte_carlo"] = {
        "uncertainty": {
            "mode": "monte_carlo",
            "samples": 3,
            "seed": 7,
            "invalid_draw_policy": "skip",
            "parameters": [
                {
                    "path": "assumptions.terminal_growth",
                    "distribution": "uniform",
                    "lower": "0.01",
                    "upper": "0.03",
                }
            ],
        }
    }
    value = _with_uncertainty_digest(value).model_dump(mode="json")
    budget = limited.post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(value),
    )
    assert budget.status_code == 422
    assert budget.json()["error"]["code"] == "CALCULATION_BUDGET_EXCEEDED"


def test_calculation_dependency_outage_is_unavailable_without_local_fallback():
    client = TestClient(create_app())
    valuation = _bind_initial_policy(make_valuation())
    response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=make_internal_envelope(valuation.model_dump(mode="json")),
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "source_unavailable"


def test_validation_rejects_fact_outside_selected_snapshot():
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_ForeignFactRepository())
    )
    response = client.post(
        "/v1/valuation/validate",
        headers=auth_headers(),
        json=make_internal_envelope(make_valuation().model_dump(mode="json")),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "FACT_PROVENANCE_MISMATCH"


@pytest.mark.parametrize(
    ("lifecycle", "release_manifest", "expected_issue"),
    (
        ("retired", None, "MODEL_NOT_ACTIVE"),
        ("active", None, "MODEL_RELEASE_EVIDENCE_MISSING"),
    ),
)
def test_unreleased_model_is_unsupported_before_snapshot_reads(
    lifecycle: str, release_manifest: str | None, expected_issue: str
):
    # Exercise the request gate against registry state that bypassed model validation.
    model = initial_model_specs()[0].model_copy(
        update={"lifecycle": lifecycle, "release_manifest": release_manifest}
    )
    registry = PolicyRegistry(models=(model,), policies=(initial_policy_records()[0],))

    class SnapshotRepository:
        def get(self, snapshot_id: str):
            raise AssertionError(f"unreleased model read snapshot {snapshot_id}")

    class FactRepository:
        def get(self, fact_id: str):
            raise AssertionError(f"unreleased model read fact {fact_id}")

    client = TestClient(
        create_app(
            SnapshotRepository(),
            fact_repository=FactRepository(),
            policy_registry=registry,
        )
    )
    payload = make_valuation().model_dump(mode="json")
    envelope = make_internal_envelope(payload)

    validation = client.post(
        "/v1/valuation/validate", headers=auth_headers(), json=envelope
    )
    assert validation.status_code == 200
    validation_result = validation.json()["result"]
    assert validation_result["quality_status"] == "unsupported"
    assert expected_issue in validation_result["issue_codes"]

    calculation = client.post(
        "/v1/valuation/calculate", headers=auth_headers(), json=envelope
    )
    assert calculation.status_code == 422
    assert calculation.json()["error"]["code"] == "MODEL_UNSUPPORTED"

    uncertainty_payload = {
        **payload,
        "scenarios": [],
        "sensitivity": [],
        "monte_carlo": {
            "uncertainty": {
                "mode": "monte_carlo",
                "samples": 10,
                "seed": 17,
                "invalid_draw_policy": "skip",
                "parameters": [
                    {
                        "path": "assumptions.terminal_growth",
                        "distribution": "uniform",
                        "lower": "0.01",
                        "upper": "0.03",
                    }
                ],
            },
            "sampler_version": "python-random-v1",
        },
    }
    uncertainty = client.post(
        "/v1/valuation/uncertainty",
        headers=auth_headers(),
        json=make_internal_envelope(uncertainty_payload),
    )
    assert uncertainty.status_code == 422
    assert uncertainty.json()["error"]["code"] == "MODEL_UNSUPPORTED"


def test_valid_bearer_without_signed_context_is_rejected():
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    )
    response = client.post(
        "/v1/valuation/calculate",
        headers={"Authorization": f"Bearer {TEST_SERVICE_TOKEN}"},
        json={"input": make_valuation().model_dump(mode="json")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_signed_context_claims_are_bound_to_audience_and_organization():
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    )
    payload = make_valuation().model_dump(mode="json")
    wrong_audience = make_internal_envelope(payload, audience="search-service")
    response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=wrong_audience,
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "internal_context_claims_invalid"

    mismatched_org = make_internal_envelope(payload)
    response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(organization_id="organization-attacker"),
        json=mismatched_org,
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "internal_context_organization_mismatch"


def test_signed_context_rejects_invalid_signature():
    client = TestClient(
        create_app(_SnapshotRepository(), fact_repository=_FactRepository())
    )
    envelope = make_internal_envelope(make_valuation().model_dump(mode="json"))
    envelope["context"]["signature"] = "0" * 64

    response = client.post(
        "/v1/valuation/calculate",
        headers=auth_headers(),
        json=envelope,
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "internal_context_signature_invalid"


def test_artifact_survives_store_restart_and_cache_reset(tmp_path: Path):
    first = ArtifactStore(tmp_path / "artifacts")
    record = first.put("release-1", {"result": "immutable"})
    first.reset_operational_cache()
    second = ArtifactStore(tmp_path / "artifacts")
    assert second.get(record.artifact_id) == record
    assert second.read(record.artifact_id) == b'{"result":"immutable"}'


def test_metrics_declare_operational_quality_and_dependency_signals():
    body = TestClient(create_app()).get("/metrics").text
    for metric in (
        "source_health_failures_total",
        "snapshot_freshness_failures_total",
        "cache_hit_total",
        "cache_miss_total",
        "cache_stale_total",
        "calculation_latency_ms_total",
        "calculation_budget_failures_total",
        "quality_status_total",
        "abstention_total",
        "provenance_replay_failures_total",
        "provider_degradation_total",
    ):
        assert f"fundamental_service_{metric}" in body


@pytest.mark.parametrize(
    "route,method",
    (
        ("calculate", "calculate_valuation"),
        ("calculate-with-policy", "calculate_with_policy"),
        ("uncertainty", "uncertainty_valuation"),
    ),
)
def test_removed_caller_approval_is_rejected_before_application_execution(
    monkeypatch, route, method
):
    reached = []

    def execute(*args, **kwargs):
        reached.append(method)
        raise AssertionError("retired field reached calculation")

    monkeypatch.setattr(FundamentalApplication, method, execute)
    payload = _bind_initial_policy(make_valuation()).model_dump(mode="json")
    payload["caller_approval"] = None
    response = TestClient(create_app()).post(
        f"/v1/valuation/{route}",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "invalid_request"
    assert reached == []
