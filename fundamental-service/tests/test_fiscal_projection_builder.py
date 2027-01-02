from __future__ import annotations

import base64
import json
import os
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from fundamental_service.contracts import QualityStatus
from fundamental_service.data_releases import (
    ArtifactRefV1,
    AutomaticMappingEvaluatorV1,
    DataReleaseTrustRootsV1,
    DataReleaseVerifierV1,
)
from fundamental_service.fiscal_candidate_contracts import (
    ClassifiedSourceForCandidateV1,
    FiscalCandidateClassificationBindingV1,
    VerifiedClassifiedCandidateSource,
)
from fundamental_service.fiscal_validation_contracts import FiscalDiscoveryEvidenceV1
from fundamental_service.fiscal_projection_builder import FiscalProjectionBuilder
from fundamental_service.fiscal_source_closure import FiscalSourceMetadataRead
from fundamental_service.fiscal_statement_mapping import (
    FISCAL_MAPPING_EVALUATOR_ID,
    FiscalMappingApprovalOwner,
    FiscalMappingVerifier,
    fiscal_mapping_policy_digest,
    map_fiscal_primary_source,
)
from fundamental_service.fiscal_statement_registry import (
    fiscal_primary_scopes,
    fiscal_reviewed_coverage,
    fiscal_statement_registry,
)
from fundamental_service.fiscal_validation_contracts import (
    FiscalOriginalValidationEvidenceV1,
    FiscalValidationCompleteRefusedV1,
)
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.snapshots import FilesystemContentStore
from fundamental_service.source_errors import SnapshotError

FIXTURES = Path(__file__).parent / "fixtures/quarterly-statements"
RETAINED_REVISION = "293c068cc8cca6a4329b13a21f88ce93c1b47326"


class SyntheticDiscoveryPort:
    def __init__(self, evidence, artifacts):
        self.evidence, self.artifacts = evidence, artifacts

    def read(self, identity, *, deadline_at):
        assert identity == self.evidence.artifact_id
        return self.evidence

    def read_with_inputs(self, identity, *, deadline_at):
        from types import SimpleNamespace

        evidence = self.read(identity, deadline_at=deadline_at)
        record = self.artifacts.get(identity)
        if record.status != "valid":
            raise SnapshotError(
                "SYNTHETIC_DISCOVERY_REFUSED", "synthetic discovery is revoked"
            )
        from fundamental_service.fiscal_source_closure import _FiscalSourceArtifactRead

        reader = _FiscalSourceArtifactRead(self.artifacts, lambda: None, identity)
        raw = reader.read(identity)
        assert raw == canonical_bytes(evidence)
        assert FiscalDiscoveryEvidenceV1.model_validate_json(raw) == evidence
        reader._complete_source_graph("fiscal-discovery")
        return SimpleNamespace(
            evidence=evidence,
            records=reader.records,
            input_footprint=reader.input_footprint,
            artifact_readset=reader.readset,
            content_readsets=(),
        )

    read_current_inputs = read_with_inputs

    def read_current(self, identity, *, deadline_at):
        return self.read_current_inputs(identity, deadline_at=deadline_at).evidence

    def read_current_with_metadata(self, identity, *, deadline_at):
        value = self.read_current_inputs(identity, deadline_at=deadline_at)
        return value.evidence, value.records


def synthetic_prepared_source_binding(evidence, reference):
    from fundamental_service.fiscal_source_closure import (
        fiscal_source_closure_contract_digest,
    )
    from fundamental_service.fiscal_validation_contracts import (
        FiscalRetainedInputBindingV1,
        FiscalParserInputBindingV1,
        FiscalStagedInputV1,
        FiscalNormalizedInputV1,
        FiscalRetainedContentV1,
    )

    outcome = evidence.outcome
    primary = next(
        item
        for item in outcome.responses
        if item.uri == outcome.integrity.primary_document_uri
    )
    action = next(
        ref for ref in outcome.action_refs if ref.role == "sec-parser-action-result-v2"
    )
    return FiscalRetainedInputBindingV1(
        source_validation_ref=reference,
        source_contract_digest=fiscal_source_closure_contract_digest(),
        inputs=(
            FiscalParserInputBindingV1(
                representation="normalized",
                action_result_ref=action,
                files=(
                    FiscalStagedInputV1(
                        relative_name=outcome.integrity.archive_member_name,
                        origin=FiscalNormalizedInputV1(
                            integrity_role="normalized_content",
                            content=FiscalRetainedContentV1(
                                digest=outcome.integrity.normalized_content_hash,
                                media_type=primary.media_type,
                                byte_length=outcome.integrity.normalized_content_size,
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )


class SyntheticRetainedSourcePort:
    def __init__(self, evidence, artifacts):
        self.evidence, self.artifacts = evidence, artifacts

    def read_with_metadata(self, identity, *, deadline_at):
        item = self.evidence[identity]
        if self.artifacts.get(identity).status != "valid":
            raise SnapshotError(
                "SYNTHETIC_SOURCE_REFUSED", "synthetic source closure is revoked"
            )
        return FiscalSourceMetadataRead(
            item, ((identity, self.artifacts.get(identity)),)
        )

    def observe(self, identity, *, deadline_at):
        from copy import deepcopy

        owner = self
        original = deepcopy(self.read_with_metadata(identity, deadline_at=deadline_at))
        from fundamental_service.fiscal_source_closure import _FiscalSourceArtifactRead

        reader = _FiscalSourceArtifactRead(self.artifacts, lambda: None, identity)
        raw = reader.read(identity)
        assert raw == canonical_bytes(original.evidence.model_dump(mode="json"))
        assert (
            FiscalOriginalValidationEvidenceV1.model_validate_json(raw)
            == original.evidence
        )
        reader._complete_source_graph("fiscal-original-validation")

        class Read:
            @property
            def evidence(self):
                return deepcopy(original.evidence)

            @property
            def records(self):
                return original.records

            @property
            def artifact_readset(self):
                return reader.readset

            @property
            def content_readsets(self):
                return ()

            @property
            def input_footprint(self):
                return reader.input_footprint

            def retained_input_binding(self, reference):
                self.check_current()
                return synthetic_prepared_source_binding(original.evidence, reference)

            def check_current(self):
                assert (
                    owner.read_with_metadata(identity, deadline_at=deadline_at)
                    == original
                )
                reader.check_bodies()
                assert reader.read(identity) == canonical_bytes(
                    original.evidence.model_dump(mode="json")
                )
                assert datetime.now(UTC) < deadline_at

        return Read()

    def _observe_current(self, identity, binding, *, deadline_at):
        observed = self.observe(identity, deadline_at=deadline_at)
        assert observed.retained_input_binding(binding.source_validation_ref) == binding
        return observed


class SyntheticClassificationPort:
    def __init__(self, bindings):
        self.bindings = {
            item.source_validation_ref.artifact_id: item for item in bindings
        }
        self.revoked = False

    @contextmanager
    def open_candidate_source(self, scope, classification_refs, *, deadline_at):
        owner = self

        class Read:
            @property
            def artifact_readset(self):
                from fundamental_service.fiscal_source_closure import (
                    FiscalArtifactReadSet,
                )

                return FiscalArtifactReadSet((), (), ())

            @property
            def content_readsets(self):
                return ()

            @property
            def correctness_inputs(self):
                return tuple(
                    (owner, root, (scope, classification_refs))
                    for owner, root in (
                        ("witness", scope.witness_ref),
                        ("classification_resolver", scope.source_validation_ref),
                        ("classification", classification_refs[0]),
                        ("accounting", classification_refs[0]),
                    )
                )

            def current(self):
                return owner.require_candidate_source(
                    scope, classification_refs, deadline_at=deadline_at
                )

        yield Read()

    def _open_current_source(self, scope, classification_refs, binding, *, deadline_at):
        assert binding.source_validation_ref == scope.source_validation_ref
        return self.open_candidate_source(
            scope, classification_refs, deadline_at=deadline_at
        )

    def require_candidate_source(self, scope, classification_refs, *, deadline_at):
        binding = self.bindings[scope.source_validation_ref.artifact_id]
        if (
            self.revoked
            or scope.witness_ref != binding.witness_ref
            or classification_refs != binding.classification_refs
        ):
            raise SnapshotError(
                "SYNTHETIC_CLASSIFICATION_REFUSED", "test classification refused"
            )
        return VerifiedClassifiedCandidateSource(
            ClassifiedSourceForCandidateV1(
                scope=scope, classification_refs=classification_refs
            ),
            (),
            (),
            (),
            (),
        )


def _ref(publication, role):
    record = publication.artifact
    return ArtifactRefV1(
        role=role,
        artifact_id=record.artifact_id,
        content_hash=record.content_hash,
        media_type=record.media_type,
    )


def _materialize(builder, *args, **kwargs):
    with builder._open_materialization(*args, **kwargs) as read:
        return read.current()


def _retained_root():
    configured = os.getenv("ISSUE495_RETAINED_EVIDENCE_ROOT")
    if not configured:
        pytest.skip(
            "set ISSUE495_RETAINED_EVIDENCE_ROOT for retained original/source builder checks"
        )
    return Path(configured)


def _case(
    tmp_path,
    case_id,
    *,
    classifications=True,
    artifact_type=ArtifactStore,
    retained_revision=RETAINED_REVISION,
    retained_content_root=None,
):
    root = _retained_root()
    formal = root / "formal-fiscal-sources" / retained_revision / case_id
    discovery_payload = json.loads(
        next(formal.glob("discover-*.stdout.json")).read_bytes()
    )
    discovery = FiscalDiscoveryEvidenceV1.model_validate_json(
        json.dumps(discovery_payload["evidence"])
    )
    artifacts = artifact_type(tmp_path / "artifacts")
    discovery_ref = _ref(
        artifacts.put_with_receipt(
            discovery.artifact_id, discovery, discovery.dependencies
        ),
        "fiscal-discovery",
    )
    case = json.loads((FIXTURES / "cases" / (case_id + ".json")).read_bytes())
    sources = {}
    bindings = []
    for filing in case["filings"]:
        payload = json.loads(
            next(
                formal.glob(filing["accession_number"] + "-*.stdout.json")
            ).read_bytes()
        )["evidence"]
        item = FiscalOriginalValidationEvidenceV1.model_validate_json(
            json.dumps(payload)
        )
        publication = artifacts.put_bytes_with_receipt(
            item.artifact_id,
            canonical_bytes(item.model_dump(mode="json")),
            item.dependencies,
            media_type="application/json",
        )
        sources[item.artifact_id] = item
        if isinstance(item.outcome, FiscalValidationCompleteRefusedV1):
            source_ref = _ref(publication, "fiscal-original-validation")
            witness = _ref(
                artifacts.put_with_receipt(
                    "synthetic-fixture-witness:" + case_id,
                    {"protocol": "synthetic-fixture-witness", "source": source_ref},
                ),
                "synthetic-fixture-witness",
            )
            classification = _ref(
                artifacts.put_with_receipt(
                    "synthetic-fixture-classification:" + case_id,
                    {
                        "protocol": "synthetic-fixture-classification",
                        "source": source_ref,
                        "witness": witness,
                    },
                ),
                "synthetic-fixture-classification",
            )
            bindings.append(
                FiscalCandidateClassificationBindingV1(
                    source_validation_ref=source_ref,
                    witness_ref=witness,
                    classification_refs=(classification,),
                )
            )
    key = Ed25519PrivateKey.generate()
    public = base64.b64encode(key.public_key().public_bytes_raw()).decode()
    roots = DataReleaseTrustRootsV1(
        verifiers={
            "synthetic-fixture-verifier": DataReleaseVerifierV1(
                workflow_identity="synthetic-fixture",
                public_key_ed25519_base64=public,
                verification_suite_digest="0" * 64,
            )
        },
        automatic_mapping_evaluators={
            FISCAL_MAPPING_EVALUATOR_ID: AutomaticMappingEvaluatorV1(
                public_key_ed25519_base64=public,
                policy_digest=fiscal_mapping_policy_digest(),
            )
        },
    )
    approval_owner = FiscalMappingApprovalOwner(
        artifacts=artifacts, trust_roots=lambda: roots, private_key=lambda: key
    )
    from fundamental_service.metadata import PostgresArtifactStore

    read_artifacts = (
        artifacts.as_read_only()
        if isinstance(artifacts, PostgresArtifactStore)
        else artifacts
    )
    source_port = SyntheticRetainedSourcePort(sources, read_artifacts)
    classifier = (
        SyntheticClassificationPort(tuple(bindings)) if classifications else None
    )
    builder = FiscalProjectionBuilder(
        discovery=SyntheticDiscoveryPort(discovery, read_artifacts),
        sources=source_port,
        artifacts=artifacts,
        read_artifacts=read_artifacts,
        content=FilesystemContentStore(
            retained_content_root or root / "sources-worker/content"
        ),
        pin=next(iter(sources.values())).request.pin,
        mapping_approvals=FiscalMappingVerifier(
            artifacts=read_artifacts, trust_roots=approval_owner.trust_roots
        ),
        mapping_publications=approval_owner,
        classifications=classifier,
    )
    return builder, discovery_ref, tuple(bindings), artifacts, sources


def _deadline():
    return datetime.now(UTC) + timedelta(seconds=60)


@pytest.mark.parametrize(
    "case_id", ("aapl-historical", "aapl-current", "msft-historical", "msft-current")
)
def test_retained_primary_sources_produce_all_frozen_quarter_and_ttm_values(
    tmp_path, case_id
):
    builder, discovery_ref, bindings, _, _ = _case(tmp_path, case_id)
    actual = _materialize(
        builder,
        discovery_ref,
        security_id="AAPL" if case_id.startswith("aapl") else "MSFT",
        classification_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    )
    assert_frozen_candidate_projection(actual, case_id)
    projection = actual.projection
    again = _materialize(
        builder,
        discovery_ref,
        security_id=actual.content.scope.security_id,
        classification_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    )
    assert canonical_bytes(again.content) == canonical_bytes(actual.content)
    assert canonical_bytes(again.projection) == canonical_bytes(projection)
    retained = _materialize(
        builder,
        discovery_ref,
        security_id=actual.content.scope.security_id,
        classification_bindings=bindings,
        retained_mapping_refs=actual.content.mapping_refs,
        deadline_at=_deadline(),
        publish=False,
    )
    assert retained.content == actual.content


def assert_frozen_candidate_projection(actual, case_id):
    projection = actual.projection
    by_frequency = {
        "quarter": {
            (target.period.end, node.row_id): node
            for index, target in enumerate(projection.quarter_periods)
            for node in projection.quarter_nodes[index * 25 : (index + 1) * 25]
        },
        "ttm": {
            (window.quarters[-1].period.end, node.row_id): node
            for index, window in enumerate(projection.ttm_windows)
            for node in projection.ttm_nodes[index * 25 : (index + 1) * 25]
        },
    }
    checked = 0
    for frequency, lookup in by_frequency.items():
        for path in sorted((FIXTURES / "golden" / frequency / case_id).glob("*.json")):
            for cell in json.loads(path.read_bytes()).get("cells", ()):
                node = lookup[(date.fromisoformat(cell["end_date"]), cell["row_id"])]
                assert node.value == (
                    Decimal(cell["value"]) if cell["value"] is not None else None
                ), (
                    case_id,
                    frequency,
                    cell["row_id"],
                    cell["end_date"],
                    node.reason_code,
                )
                availability = {
                    "missing": "unavailable",
                    "reported_with_derived_crosscheck": "reported",
                    "reported_instant": "reported",
                    "as_of_instant": "reported",
                    "boundary_instant": "reported",
                }.get(cell["availability"], cell["availability"])
                assert node.availability == availability
                if node.value is not None:
                    assert node.revision_basis_proof is not None
                    assert node.available_at <= actual.content.cutoff_at
                checked += 1
    assert checked == 325
    assert all(
        not ref.artifact_id.startswith("synthetic-fixture:")
        for ref in actual.content.mapping_refs
    )
    assert projection.supported_history_threshold is None
    assert projection.valuation_eligibility == "not_evaluated"
    assert projection.quality is QualityStatus.PROVISIONAL
    if case_id.startswith("msft"):
        assert any(
            isinstance(item, ClassifiedSourceForCandidateV1)
            for item in actual.content.source_uses
        )


def test_raw_refused_source_cannot_form_candidate_without_classification_owner(
    tmp_path,
):
    builder, reference, _, artifacts, _ = _case(
        tmp_path, "msft-historical", classifications=False
    )
    with pytest.raises(SnapshotError) as caught:
        _materialize(
            builder,
            reference,
            security_id="MSFT",
            deadline_at=_deadline(),
            publish=True,
            classification_bindings=(),
        )
    assert caught.value.code == "FISCAL_CLASSIFICATION_UNCONFIGURED"


def test_reviewed_registry_contains_source_positions_without_expected_amounts():
    registry = fiscal_statement_registry()
    sources = fiscal_primary_scopes(registry)
    assert len(sources) == 33
    assert len(fiscal_reviewed_coverage(registry)) == 4
    assert all(item.tables and item.disclosures for item in sources)
    assert all(
        "value" not in type(fact).model_fields
        and "canonical_decimal" not in type(fact).model_fields
        for source in sources
        for fact in source.facts
    )


@pytest.mark.parametrize(
    "mutation",
    (
        "wrong_archive",
        "wrong_table",
        "wrong_context",
        "wrong_unit",
        "wrong_dimension",
        "wrong_raw_precision",
    ),
)
def test_primary_mapping_refuses_changed_source_scope(tmp_path, mutation):
    builder, _, _, _, sources = _case(tmp_path, "msft-historical")
    evidence = next(
        item
        for item in sources.values()
        if item.request.filing.accession_number == "0001564590-23-000733"
    )
    registry = fiscal_statement_registry()
    reviewed = next(
        item
        for item in fiscal_primary_scopes(registry)
        if item.accession_number == evidence.request.filing.accession_number
    )
    coverage = next(
        item
        for item in fiscal_reviewed_coverage(registry)
        if item.issuer_id == reviewed.issuer_id
        and item.quarters[-1].period.end == date(2024, 9, 30)
    )
    receipt = next(
        item
        for item in evidence.outcome.responses
        if item.uri == evidence.outcome.integrity.archive_uri
    )
    archive = builder.content.get(receipt.content_hash, media_type=receipt.media_type)
    reference = ArtifactRefV1(
        role="fiscal-original-validation",
        artifact_id=evidence.artifact_id,
        content_hash=sha256_digest(evidence.model_dump(mode="json")),
        media_type="application/json",
    )
    if mutation == "wrong_archive":
        archive = archive[:-1] + bytes((archive[-1] ^ 1,))
    elif mutation in {"wrong_table", "wrong_context", "wrong_unit"}:
        first = reviewed.facts[0]
        change = {
            "wrong_table": {"table_index": first.table_index + 1},
            "wrong_context": {"context_id": "unreviewed"},
            "wrong_unit": {"unit": "xbrli:shares"},
        }[mutation]
        reviewed = reviewed.model_copy(
            update={"facts": (first.model_copy(update=change), *reviewed.facts[1:])}
        )
    else:
        report = evidence.outcome.claim.report
        target = reviewed.facts[0]
        changed = tuple(
            fact.model_copy(
                update={"dimensions": (("unreviewed:Axis", "unreviewed:Member"),)}
                if mutation == "wrong_dimension"
                else {"decimals": "0"}
            )
            if fact.concept == target.concept and fact.context_id == target.context_id
            else fact
            for fact in report.facts
        )
        evidence = evidence.model_copy(
            update={
                "outcome": evidence.outcome.model_copy(
                    update={
                        "claim": evidence.outcome.claim.model_copy(
                            update={
                                "report": report.model_copy(update={"facts": changed})
                            }
                        )
                    }
                )
            }
        )
        reference = reference.model_copy(
            update={"content_hash": sha256_digest(evidence.model_dump(mode="json"))}
        )
    with pytest.raises(SnapshotError):
        map_fiscal_primary_source(
            evidence,
            reference,
            archive=archive,
            reviewed=reviewed,
            target_periods=tuple(item.period for item in coverage.quarters),
            security_id="MSFT",
            policy_digest=fiscal_mapping_policy_digest(),
            check_deadline=lambda: 60.0,
        )


def test_preparation_refuses_unconfigured_mapping_authority_before_source_work(
    tmp_path,
):
    builder, reference, _, _, _ = _case(tmp_path, "aapl-historical")
    builder.mapping_approvals = None
    with pytest.raises(SnapshotError) as caught:
        _materialize(
            builder,
            reference,
            security_id="AAPL",
            deadline_at=_deadline(),
            publish=True,
            classification_bindings=(),
        )
    assert caught.value.code == "FISCAL_MAPPING_AUTHORITY_UNCONFIGURED"


def test_security_from_another_issuer_cannot_name_a_candidate(tmp_path):
    builder, reference, _, _, _ = _case(tmp_path, "aapl-historical")
    with pytest.raises(SnapshotError) as caught:
        _materialize(
            builder,
            reference,
            security_id="MSFT",
            deadline_at=_deadline(),
            publish=True,
            classification_bindings=(),
        )
    assert caught.value.code == "FISCAL_PROJECTION_SOURCE_INVALID"


def test_source_revoked_during_candidate_publication_refuses_and_retry_stays_refused(
    tmp_path,
):
    class RevokingStore(ArtifactStore):
        source_identity = None

        def put_with_receipt(self, artifact_id, *args, **kwargs):
            result = super().put_with_receipt(artifact_id, *args, **kwargs)
            if (
                artifact_id.startswith(
                    (
                        "fiscal-statement-projection-v1:",
                        "fiscal-statement-projection-v2:",
                    )
                )
                and self.source_identity is not None
            ):
                self.invalidate(self.source_identity)
            return result

    builder, reference, bindings, artifacts, sources = _case(
        tmp_path, "aapl-historical", artifact_type=RevokingStore
    )
    artifacts.source_identity = next(iter(sources))
    with pytest.raises(SnapshotError):
        _materialize(
            builder,
            reference,
            security_id="AAPL",
            classification_bindings=bindings,
            deadline_at=_deadline(),
            publish=True,
        )
    with pytest.raises(SnapshotError):
        _materialize(
            builder,
            reference,
            security_id="AAPL",
            classification_bindings=bindings,
            deadline_at=_deadline(),
            publish=True,
        )


def test_candidate_verification_never_publishes_or_signs(tmp_path):
    builder, reference, bindings, artifacts, _ = _case(tmp_path, "aapl-historical")
    result = _materialize(
        builder,
        reference,
        security_id="AAPL",
        classification_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("read attempted publication or signing")

    artifacts.put_with_receipt = forbidden
    builder.mapping_publications.private_key = forbidden
    retained = _materialize(
        builder,
        reference,
        security_id="AAPL",
        classification_bindings=bindings,
        retained_mapping_refs=result.content.mapping_refs,
        deadline_at=_deadline(),
        publish=False,
    )
    assert retained.content == result.content


def test_wrong_fiscal_year_start_has_no_primary_ytd_proof(tmp_path, monkeypatch):
    import fundamental_service.fiscal_statement_registry as implementation

    builder, reference, bindings, _, _ = _case(tmp_path, "msft-historical")
    original = implementation.fiscal_reviewed_coverage

    def changed(registry):
        values = []
        for coverage in original(registry):
            if coverage.issuer_id == "0000789019" and coverage.quarters[
                -1
            ].period.end == date(2024, 9, 30):
                first = coverage.quarters[0]
                first = first.model_copy(
                    update={
                        "period": first.period.model_copy(
                            update={"fiscal_year_start": first.period.start}
                        )
                    }
                )
                coverage = coverage.model_copy(
                    update={"quarters": (first, *coverage.quarters[1:])}
                )
            values.append(coverage)
        return tuple(values)

    monkeypatch.setattr(implementation, "fiscal_reviewed_coverage", changed)
    with pytest.raises(SnapshotError):
        _materialize(
            builder,
            reference,
            security_id="MSFT",
            classification_bindings=bindings,
            deadline_at=_deadline(),
            publish=True,
        )


@pytest.mark.parametrize("mutation", [None, "absence", "body", "content"])
def test_actual_only_commitments_survive_independent_derivation(tmp_path, mutation):
    from fundamental_service.fiscal_source_closure import (
        FiscalSourceContentRead,
        fiscal_closure_read_operation,
    )

    builder, discovery, bindings, _, _ = _case(tmp_path, "aapl-historical")
    limit = _deadline()
    with fiscal_closure_read_operation():
        with builder._open_materialization(
            discovery,
            security_id="AAPL",
            classification_bindings=bindings,
            deadline_at=limit,
            publish=True,
        ) as actual:
            extra = builder.artifacts.put("actual-only-body", {"value": 1})
            actual.reader.read(extra.artifact_id)
            actual.reader.expect("actual-only-absence", None)
            extra_content = FilesystemContentStore(tmp_path / "actual-only-content")
            content_hash = extra_content.put(
                b"actual-only-content", media_type="application/octet-stream"
            )
            content_read = FiscalSourceContentRead(extra_content, lambda: None)
            content_read.get(content_hash, media_type="application/octet-stream")
            actual.discovery_content_readsets = (
                *actual.discovery_content_readsets,
                content_read.readset,
            )
            baseline = actual._actual_derivation_input()
            assert baseline.image is not actual.image
            with builder._derive_current_materialization(
                baseline.image.content, deadline_at=limit
            ) as derived:
                assert derived.reader is not actual.reader
                derived._bind_actual_input(baseline)
                if mutation == "absence":
                    builder.artifacts.put("actual-only-absence", {"value": 2})
                elif mutation == "body":
                    builder.artifacts._artifact_path(
                        extra.content_hash, extra.media_type
                    ).write_bytes(b"corrupt")
                elif mutation == "content":
                    extra_content._path(
                        content_hash, "application/octet-stream"
                    ).write_bytes(b"corrupt")
                if mutation is not None:
                    with pytest.raises(SnapshotError):
                        derived.current()
                else:
                    independently_read = derived.current()
                    actual._require_actual_input(baseline)
                    assert independently_read.content == baseline.image.content
                    assert independently_read.projection == baseline.image.projection
                    assert independently_read.correctness == baseline.image.correctness
                    assert_frozen_candidate_projection(
                        independently_read, "aapl-historical"
                    )


@pytest.mark.parametrize("mutation", ["closed", "reader", "owner", "actor", "image"])
def test_actual_derivation_input_cannot_outlive_its_owner(
    tmp_path, monkeypatch, mutation
):
    from dataclasses import replace

    import fundamental_service.fiscal_projection_builder as module

    builder, discovery, bindings, _, _ = _case(tmp_path, "aapl-historical")
    with builder._open_materialization(
        discovery,
        security_id="AAPL",
        classification_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    ) as actual:
        baseline = actual._actual_derivation_input()
        if mutation == "closed":
            actual.close()
        elif mutation == "reader":
            actual.reader = actual.reader.for_consumer()
        elif mutation == "owner":
            monkeypatch.setattr(builder, "clock", lambda: datetime.now(UTC))
        elif mutation == "actor":
            monkeypatch.setattr(module, "_materialization_actor", lambda: ("other",))
        else:
            actual.image = replace(actual.image, source_evidence=())
        with pytest.raises(SnapshotError):
            actual._require_actual_input(baseline)


def test_source_evidence_comparison_normalizes_only_metadata_and_head_order(tmp_path):
    from dataclasses import replace

    from fundamental_service.fiscal_admission_history import FiscalHistoryHeadV1
    from fundamental_service.fiscal_candidate_contracts import VerifiedFiscalActivity
    from fundamental_service.fiscal_candidate_preparation import _same_source_evidence
    from fundamental_service.replay import ArtifactRecordV1

    builder, discovery, bindings, _, _ = _case(tmp_path, "msft-historical")
    materialized = _materialize(
        builder,
        discovery,
        security_id="MSFT",
        classification_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    )
    classified = next(
        proof
        for proof in materialized.source_evidence
        if isinstance(proof, VerifiedClassifiedCandidateSource)
    )
    now = datetime.now(UTC)
    first = ArtifactRecordV1(artifact_id="synthetic-first", content_hash="1" * 64)
    second = ArtifactRecordV1(artifact_id="synthetic-second", content_hash="2" * 64)
    head = FiscalHistoryHeadV1(
        stream_id="synthetic-first-stream",
        stream_kind="control",
        subject_id="synthetic-subject",
        sequence=1,
        event_digest="3" * 64,
        recorded_at=now,
    )
    other_head = head.model_copy(update={"stream_id": "synthetic-second-stream"})
    activity = VerifiedFiscalActivity(
        "source_classification",
        "synthetic-authority",
        "synthetic-principal",
        "machine",
        "synthetic-key",
        None,
        (),
        (),
    )
    proof = replace(
        classified,
        consumed_metadata=(first, second),
        history_heads=(head, other_head),
        activities=(activity,),
        expires_at=(now + timedelta(minutes=5),),
    )
    reordered = replace(
        proof,
        consumed_metadata=(second, first, first),
        history_heads=(other_head, head, head),
    )
    assert _same_source_evidence((proof,), (reordered,))
    assert _same_source_evidence((reordered,), (proof,))
    for changed in (
        replace(
            proof,
            consumed_metadata=(first, first.model_copy(update={"status": "stale"})),
        ),
        replace(proof, history_heads=(head, head.model_copy(update={"sequence": 2}))),
    ):
        with pytest.raises(SnapshotError, match="conflicting"):
            _same_source_evidence((proof,), (changed,))
    for changed in (
        replace(proof, activities=(replace(activity, principal_id="other-principal"),)),
        replace(proof, expires_at=(now + timedelta(minutes=6),)),
    ):
        assert not _same_source_evidence((proof,), (changed,))


def source_validation_bindings(sources, artifacts):
    from fundamental_service.fiscal_candidate_contracts import (
        FiscalCandidateSourceValidationBindingV1,
    )

    return tuple(
        FiscalCandidateSourceValidationBindingV1(
            accession_number=evidence.request.filing.accession_number,
            source_validation_ref=ArtifactRefV1(
                role="fiscal-original-validation",
                artifact_id=evidence.artifact_id,
                content_hash=artifacts.get(evidence.artifact_id).content_hash,
                media_type="application/json",
            ),
        )
        for evidence in sorted(
            sources.values(), key=lambda item: item.request.filing.accession_number
        )
    )


@pytest.mark.parametrize("mutation", ("none", "missing", "extra", "hash", "request"))
def test_explicit_source_selection_keeps_exact_coverage_and_closure(tmp_path, mutation):
    from fundamental_service.fiscal_candidate_contracts import (
        FiscalCandidateSourceValidationBindingV1,
    )

    builder, discovery_ref, classifications, artifacts, sources = _case(
        tmp_path, "aapl-historical"
    )
    bindings = source_validation_bindings(sources, artifacts)
    if mutation == "missing":
        bindings = bindings[:-1]
    elif mutation == "extra":
        bindings = (
            FiscalCandidateSourceValidationBindingV1(
                accession_number="0000000000-23-000001",
                source_validation_ref=bindings[0].source_validation_ref.model_copy(
                    update={"artifact_id": "unselected-source"}
                ),
            ),
            *bindings,
        )
    elif mutation == "hash":
        bindings = (
            bindings[0].model_copy(
                update={
                    "source_validation_ref": bindings[
                        0
                    ].source_validation_ref.model_copy(
                        update={"content_hash": "0" * 64}
                    )
                }
            ),
            *bindings[1:],
        )
    elif mutation == "request":
        first, second = bindings[:2]
        bindings = (
            first.model_copy(
                update={"source_validation_ref": second.source_validation_ref}
            ),
            second.model_copy(
                update={"source_validation_ref": first.source_validation_ref}
            ),
            *bindings[2:],
        )
    arguments = dict(
        security_id="AAPL",
        classification_bindings=classifications,
        source_validation_bindings=bindings,
        deadline_at=_deadline(),
        publish=True,
    )
    if mutation != "none":
        with pytest.raises(SnapshotError):
            _materialize(builder, discovery_ref, **arguments)
        return
    materialized = _materialize(builder, discovery_ref, **arguments)
    assert_frozen_candidate_projection(materialized, "aapl-historical")
    assert {
        (use.scope.accession_number, use.scope.source_validation_ref)
        for use in materialized.content.source_uses
    } == {
        (binding.accession_number, binding.source_validation_ref)
        for binding in bindings
    }
    with builder._derive_current_materialization(
        materialized.content, deadline_at=_deadline()
    ) as read:
        current = read.current()
    assert current.content == materialized.content
    assert current.correctness == materialized.correctness


def test_historical_discovery_still_refuses_implicit_source_selection(tmp_path):
    builder, discovery_ref, classifications, _, _ = _case(tmp_path, "aapl-historical")
    builder.pin = builder.pin.model_copy(update={"declared_source_revision": "b" * 40})
    with pytest.raises(SnapshotError, match="configured source revision"):
        _materialize(
            builder,
            discovery_ref,
            security_id="AAPL",
            classification_bindings=classifications,
            deadline_at=_deadline(),
            publish=True,
        )


@pytest.mark.parametrize("mutation", ("discovery", "cutoff", "filing", "pin"))
def test_current_source_request_must_match_frozen_candidate_discovery(
    tmp_path, monkeypatch, mutation
):
    from types import SimpleNamespace

    builder, discovery_ref, classifications, _, _ = _case(tmp_path, "aapl-historical")
    materialized = _materialize(
        builder,
        discovery_ref,
        security_id="AAPL",
        classification_bindings=classifications,
        deadline_at=_deadline(),
        publish=True,
    )
    observe = builder.sources._observe_current

    def changed(identity, binding, *, deadline_at):
        source = observe(identity, binding, deadline_at=deadline_at)
        evidence = source.evidence
        request = evidence.request
        if mutation == "discovery":
            request = request.model_copy(
                update={
                    "selection": request.selection.model_copy(
                        update={
                            "discovery_ref": request.selection.discovery_ref.model_copy(
                                update={"artifact_id": "different-frozen-root"}
                            )
                        }
                    )
                }
            )
        elif mutation == "cutoff":
            request = request.model_copy(
                update={
                    "valuation_timestamp": request.valuation_timestamp
                    - timedelta(seconds=1)
                }
            )
        elif mutation == "filing":
            request = request.model_copy(
                update={
                    "filing": request.filing.model_copy(
                        update={"primary_document": "different.htm"}
                    )
                }
            )
        else:
            request = request.model_copy(
                update={
                    "pin": request.pin.model_copy(
                        update={"declared_source_revision": "b" * 40}
                    )
                }
            )
        return SimpleNamespace(
            evidence=evidence.model_copy(update={"request": request})
        )

    monkeypatch.setattr(builder.sources, "_observe_current", changed)
    with pytest.raises(SnapshotError, match="prepared source runtime differs"):
        with builder._derive_current_materialization(
            materialized.content, deadline_at=_deadline()
        ):
            pass
