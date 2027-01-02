"""Synthetic SEC-shaped evidence verifies policy behavior, never real financials."""

import base64
import json
from datetime import date
from decimal import Decimal

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from fundamental_service.arelle_parser import fact_semantic_digest
import fundamental_service.automatic_mapping as automatic_mapping
import fundamental_service.registered_accrued_operating_liabilities as accrued_liabilities
from fundamental_service.automatic_mapping import (
    AutomaticMappingDecisionV1,
    AutomaticMappingRequestV1,
    automatic_mapping_policy_digest,
    automatic_mapping_proposal,
    automatic_mapping_proposals,
    evaluate_automatic_mapping,
    verify_automatic_mapping_replay,
)
from fundamental_service.automatic_mapping_runner import approve_mapping, main
from fundamental_service.contracts import SecIntegrityEvidenceV1
from fundamental_service.data_releases import (
    ArtifactRefV1,
    AutomaticMappingApprovalV1,
    AutomaticMappingEvaluatorV1,
    DataReleaseError,
    FactRefV1,
    MappingRefV1,
    SnapshotRefV1,
    sign_automatic_mapping_approval,
    sign_data_release_verification,
    verify_data_release_candidate,
    verify_mapping_review_evidence,
)
from fundamental_service.facts import CanonicalMappingV1, canonical_fact_digest
from fundamental_service.issuer_operating_release import IssuerOperatingReleaseService
from fundamental_service.issuer_release_evidence import original_rebuilt_facts
from fundamental_service.original_issuer import (
    compose_issuer_operating_source,
    evaluate_original_issuer,
)
from fundamental_service.replay import ArtifactStore
from fundamental_service.sec_rebuild import parsed_facts_to_candidates
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from test_issuer_operating_release import fixture, inventory, resign, VERIFIER

MACHINE_KEY = Ed25519PrivateKey.from_private_bytes(
    b"synthetic-machine-key".ljust(32, b"0")
)
REVISION = "a" * 40
EVALUATOR = "synthetic-automatic-mapper"


def case(
    tmp_path,
    *,
    observation_changes=None,
    proposal_changes=None,
    extra=(),
    normalize_revenue=True,
    observation_concept="us-gaap:Revenues",
    report_changes=None,
):
    bundle, _, evidence, roots, _ = fixture(tmp_path)
    original = bundle.sources[0].originals[0]
    facts = tuple(
        fact.model_copy(update={"concept": "us-gaap:Revenues"})
        if normalize_revenue and fact.concept == "us-gaap:revenue"
        else fact
        for fact in original.report.facts
    )
    if observation_changes:
        facts = tuple(
            fact.model_copy(update=observation_changes)
            if fact.concept == observation_concept
            else fact
            for fact in facts
        )
    report = original.report.model_copy(
        update={"facts": (*facts, *extra), **(report_changes or {})}
    )
    claim = evaluate_original_issuer(
        report, source=original.source, decision_at=original.decision_at
    )
    integrity = SecIntegrityEvidenceV1.model_validate_json(
        evidence.read("synthetic-integrity")
    ).model_copy(
        update={
            "normalized_fact_count": len(report.facts),
            "archive_fact_count": len(report.facts),
            "normalized_fact_digest": fact_semantic_digest(report),
            "archive_fact_digest": fact_semantic_digest(report),
        }
    )
    evidence.values["synthetic-integrity"] = canonical_bytes(integrity)
    store = ArtifactStore(tmp_path / "automatic-evidence")
    refs = []
    for name, raw in sorted(evidence.values.items()):
        publication = store.put_bytes_with_receipt(
            name, raw, media_type=evidence.media_types[name]
        )
        refs.append(
            ArtifactRefV1(
                artifact_id=name,
                content_hash=publication.artifact.content_hash,
                media_type=publication.artifact.media_type,
                role="synthetic-source-evidence",
            )
        )
    proposal = CanonicalMappingV1(
        contract_version="fundamental.v1",
        decision_id="synthetic-proposal",
        source_concept="us-gaap:Revenues",
        normalized_field="revenue",
        mapping_version=bundle.manifest.mapping_version,
        confidence="unresolved",
        status="provisional",
    )
    request = AutomaticMappingRequestV1(
        source_revision=REVISION,
        evaluator_id=EVALUATOR,
        original=claim,
        integrity=integrity,
        proposal=proposal.model_copy(update=proposal_changes or {}),
        evidence_refs=tuple(refs),
    )
    roots = roots.model_copy(
        update={
            "automatic_mapping_evaluators": {
                EVALUATOR: AutomaticMappingEvaluatorV1(
                    public_key_ed25519_base64=base64.b64encode(
                        MACHINE_KEY.public_key().public_bytes_raw()
                    ).decode(),
                    policy_digest=automatic_mapping_policy_digest(),
                )
            }
        }
    )
    return request, store, roots, bundle


def evaluate(request, store):
    return evaluate_automatic_mapping(
        request,
        contents={
            r.content_hash: store.read(r.artifact_id) for r in request.evidence_refs
        },
    )


def approve(request, store, roots):
    return approve_mapping(
        request, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )


@pytest.mark.parametrize("concept", ("us-gaap:Revenues", "us-gaap:SalesRevenueNet"))
def test_machine_approval_repeats_without_new_artifacts_or_human_review(
    tmp_path, concept
):
    request, store, roots, _ = case(
        tmp_path,
        observation_changes={"concept": concept},
        proposal_changes={"source_concept": concept},
    )
    first = approve(request, store, roots)
    before = inventory(store.root)
    second = approve(request, ArtifactStore(store.root), roots)
    assert inventory(store.root) == before
    assert first.input_digest == second.input_digest == sha256_digest(request)
    assert first.output_digest == second.output_digest
    for receipt in (
        second.input_publication,
        second.decision_publication,
        second.approval_publication,
    ):
        assert receipt.wrote is False
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(first.decision_publication.artifact.artifact_id)
    )
    mapping = decision.mapping
    assert decision.status == "approved" and not decision.reason_codes
    assert mapping.reviewer == f"automatic:{EVALUATOR}" and mapping.reviewed_at is None
    assert mapping.observation_scope.issuer_id == request.original.source.cik
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(first.approval_publication.artifact.artifact_id)
    )
    verify_mapping_review_evidence(approval, roots)
    assert (
        verify_automatic_mapping_replay(approval, mapping, artifacts=store) == request
    )


def gross_balance_case(tmp_path, field, *, changes=None, extra=()):
    proposal = automatic_mapping_proposal(
        field, mapping_version="test-issuer-mapping-v1"
    )
    assert proposal is not None
    return case(
        tmp_path,
        observation_concept="us-gaap:inventory",
        observation_changes={"concept": proposal.source_concept, **(changes or {})},
        proposal_changes=proposal.model_dump(),
        extra=extra,
    )


def award_mapping_case(tmp_path, field, *, changes=None, extra=()):
    proposal = automatic_mapping_proposal(
        field, mapping_version="test-issuer-mapping-v1"
    )
    assert proposal is not None
    unit = (
        "xbrli:shares"
        if field == "equity_award_quantity"
        else "iso4217:USD/xbrli:shares"
    )
    return case(
        tmp_path,
        observation_concept="us-gaap:inventory",
        observation_changes={
            "concept": proposal.source_concept,
            "unit": unit,
            **(changes or {}),
        },
        proposal_changes=proposal.model_dump(),
        extra=extra,
    )


@pytest.mark.parametrize(
    ("field", "unit"),
    (
        ("equity_award_quantity", "xbrli:shares"),
        ("equity_award_exercise_price", "iso4217:USD/xbrli:shares"),
    ),
)
def test_option_facts_receive_scoped_replayable_machine_approval(tmp_path, field, unit):
    request, store, roots, _ = award_mapping_case(tmp_path, field)
    receipt = approve(request, store, roots)
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(receipt.decision_publication.artifact.artifact_id)
    )
    assert decision.status == "approved" and not decision.reason_codes
    assert decision.policy_version == "source-bound-us-gaap-v54"
    mapping = decision.mapping
    assert mapping.normalized_field == field
    assert mapping.security_scope is None
    assert mapping.observation_scope.issuer_id == request.original.source.cik
    assert (
        mapping.observation_scope.accession_number
        == request.original.source.accession_number
    )
    assert (
        mapping.observation_scope.raw_content_hash
        == request.original.source.content_hash
    )
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=field,
        mapping=mapping,
    )
    assert candidates
    assert all(candidate.normalized_field == field for candidate in candidates)
    assert all(candidate.unit == unit for candidate in candidates)
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(receipt.approval_publication.artifact.artifact_id)
    )
    assert (
        verify_automatic_mapping_replay(approval, mapping, artifacts=store) == request
    )
    before = inventory(store.root)
    repeated = approve(request, ArtifactStore(store.root), roots)
    assert repeated.output_digest == receipt.output_digest
    assert inventory(store.root) == before
    assert not any(
        publication.wrote
        for publication in (
            repeated.input_publication,
            repeated.decision_publication,
            repeated.approval_publication,
        )
    )


@pytest.mark.parametrize(
    "field,changes,reason",
    (
        (
            "equity_award_quantity",
            {"unit": "iso4217:USD"},
            "MAPPING_UNIT_UNSUPPORTED",
        ),
        (
            "equity_award_exercise_price",
            {"unit": "xbrli:shares"},
            "MAPPING_UNIT_UNSUPPORTED",
        ),
        (
            "equity_award_quantity",
            {"dimensions": (("us-gaap:StatementClassOfStockAxis", "other"),)},
            "MAPPING_SCOPE_UNSUPPORTED",
        ),
        (
            "equity_award_exercise_price",
            {"instant": date(2026, 12, 31)},
            "MAPPING_PERIOD_AFTER_ORIGINAL",
        ),
    ),
)
def test_option_mapping_rejects_wrong_unit_scope_and_future_period(
    tmp_path, field, changes, reason
):
    request, store, roots, _ = award_mapping_case(tmp_path, field, changes=changes)
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_NO_ELIGIBLE_OBSERVATIONS" in decision.reason_codes
    assert reason in {item.reason_code for item in decision.rejected_observations}
    assert approve(request, store, roots).approval_publication is None


@pytest.mark.parametrize(
    "field",
    ("equity_award_quantity", "equity_award_exercise_price"),
)
def test_conflicting_option_observations_abstain(tmp_path, field):
    request, _, _, _ = award_mapping_case(tmp_path, field)
    observed = next(
        fact
        for fact in request.original.report.facts
        if fact.concept == request.proposal.source_concept
    )
    conflict = observed.model_copy(
        update={"value": str(Decimal(observed.value) + 1), "context_id": "conflict"}
    )
    request, store, roots, _ = award_mapping_case(
        tmp_path / "conflict", field, extra=(conflict,)
    )
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes
    assert approve(request, store, roots).approval_publication is None


@pytest.mark.parametrize("field", ("current_assets", "current_liabilities"))
def test_gross_balance_approval_is_source_bound_and_reused_after_restart(
    tmp_path, field
):
    request, store, roots, _ = gross_balance_case(tmp_path, field)
    first = approve(request, store, roots)
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(first.decision_publication.artifact.artifact_id)
    )
    assert decision.status == "approved"
    assert decision.policy_version == "source-bound-us-gaap-v54"
    mapping = decision.mapping
    scope = mapping.observation_scope
    assert scope.issuer_id == request.original.source.cik
    assert scope.accession_number == request.original.source.accession_number
    assert scope.observation_digests == tuple(
        sorted(
            sha256_digest(f)
            for f in request.original.report.facts
            if f.concept == mapping.source_concept
        )
    )
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=field,
        mapping=mapping,
    )
    assert len(candidates) == len(scope.observation_digests)
    assert all(candidate.normalized_field == field for candidate in candidates)
    assert {(candidate.instant, candidate.value) for candidate in candidates} == {
        (fact.instant, Decimal(fact.value))
        for fact in request.original.report.facts
        if fact.concept == mapping.source_concept
    }
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(first.approval_publication.artifact.artifact_id)
    )
    assert (
        verify_automatic_mapping_replay(approval, mapping, artifacts=store) == request
    )
    before = inventory(store.root)
    second = approve(request, ArtifactStore(store.root), roots)
    assert second.input_digest == first.input_digest
    assert second.output_digest == first.output_digest
    assert not any(
        receipt.wrote
        for receipt in (
            second.input_publication,
            second.decision_publication,
            second.approval_publication,
        )
    )
    stale = roots.model_copy(
        update={
            "automatic_mapping_evaluators": {
                EVALUATOR: roots.automatic_mapping_evaluators[EVALUATOR].model_copy(
                    update={"policy_digest": "0" * 64}
                )
            }
        }
    )
    with pytest.raises(DataReleaseError) as error:
        approve(request, store, stale)
    assert error.value.code == "MAPPING_AUTOMATIC_AUTHORITY_MISMATCH"
    assert inventory(store.root) == before


@pytest.mark.parametrize("field", ("current_assets", "current_liabilities"))
@pytest.mark.parametrize(
    "changes,reason",
    (
        ({"dimensions": (("axis", "member"),)}, "MAPPING_SCOPE_UNSUPPORTED"),
        ({"unit": "iso4217:EUR"}, "MAPPING_UNIT_UNSUPPORTED"),
        ({"entity_identifier": "999"}, "MAPPING_ISSUER_MISMATCH"),
        ({"period_start": date(2025, 1, 1)}, "MAPPING_PERIOD_UNSUPPORTED"),
        ({"instant": date(2026, 12, 31)}, "MAPPING_PERIOD_AFTER_ORIGINAL"),
        ({"decimals": None}, "MAPPING_PRECISION_UNAVAILABLE"),
    ),
)
def test_invalid_gross_balances_abstain_with_retained_observations(
    tmp_path, field, changes, reason
):
    request, store, _, _ = gross_balance_case(tmp_path, field, changes=changes)
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_NO_ELIGIBLE_OBSERVATIONS" in decision.reason_codes
    assert reason in {r.reason_code for r in decision.rejected_observations}


@pytest.mark.parametrize("field", ("current_assets", "current_liabilities"))
def test_missing_or_conflicting_gross_balances_cannot_receive_a_certificate(
    tmp_path, field
):
    request, store, roots, _ = gross_balance_case(tmp_path, field)
    observed = next(
        f
        for f in request.original.report.facts
        if f.concept == request.proposal.source_concept
    )
    conflict = observed.model_copy(
        update={"value": str(Decimal(observed.value) + 1), "context_id": "conflict"}
    )
    request, store, roots, _ = gross_balance_case(
        tmp_path / "conflict", field, extra=(conflict,)
    )
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes
    assert approve(request, store, roots).approval_publication is None

    request, store, roots, _ = case(
        tmp_path / "missing", proposal_changes=request.proposal.model_dump()
    )
    missing = evaluate(request, store)
    assert missing.status == "abstain" and missing.mapping is None
    assert "MAPPING_NO_ELIGIBLE_OBSERVATIONS" in missing.reason_codes
    assert approve(request, store, roots).approval_publication is None


@pytest.mark.parametrize(
    "changes,reason",
    (
        (
            {"namespace_uri": "https://example.org/us-gaap"},
            "MAPPING_NAMESPACE_UNSUPPORTED",
        ),
        ({"entity_identifier": "999"}, "MAPPING_ISSUER_MISMATCH"),
        ({"entity_scheme": "https://example.org"}, "MAPPING_ISSUER_MISMATCH"),
        ({"dimensions": (("axis", "member"),)}, "MAPPING_SCOPE_UNSUPPORTED"),
        ({"consolidation_scope": "segment"}, "MAPPING_SCOPE_UNSUPPORTED"),
        ({"security_scope": "other-class"}, "MAPPING_SCOPE_UNSUPPORTED"),
        ({"unit": "iso4217:EUR"}, "MAPPING_UNIT_UNSUPPORTED"),
        ({"is_numeric": False}, "MAPPING_UNIT_UNSUPPORTED"),
        ({"value": "NaN"}, "MAPPING_VALUE_INVALID"),
        ({"value": "nil"}, "MAPPING_VALUE_INVALID"),
        ({"decimals": None}, "MAPPING_PRECISION_UNAVAILABLE"),
        ({"instant": date(2025, 12, 31)}, "MAPPING_PERIOD_UNSUPPORTED"),
        ({"period_start": date(2025, 11, 1)}, "MAPPING_PERIOD_UNSUPPORTED"),
        (
            {"period_start": date(2026, 1, 1), "period_end": date(2026, 12, 31)},
            "MAPPING_PERIOD_AFTER_ORIGINAL",
        ),
    ),
)
def test_ineligible_observations_abstain_and_remain_auditable(
    tmp_path, changes, reason
):
    request, store, roots, _ = case(tmp_path, observation_changes=changes)
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_NO_ELIGIBLE_OBSERVATIONS" in decision.reason_codes
    assert reason in {
        rejection.reason_code for rejection in decision.rejected_observations
    }
    receipt = approve(request, store, roots)
    assert receipt.approval_publication is None
    retained = json.loads(store.read(receipt.decision_publication.artifact.artifact_id))
    assert retained["status"] == "abstain"
    assert not approve(request, store, roots).decision_publication.wrote


def test_segment_net_income_is_excluded_while_consolidated_is_approved(tmp_path):
    request, store, _, _ = case(tmp_path)
    income = next(
        f for f in request.original.report.facts if f.concept == "us-gaap:Revenues"
    )
    segment = income.model_copy(
        update={
            "context_id": "retained-earnings",
            "concept": "us-gaap:NetIncomeLoss",
            "dimensions": (
                (
                    "us-gaap:StatementEquityComponentsAxis",
                    "us-gaap:RetainedEarningsMember",
                ),
            ),
        }
    )
    request, store, _, _ = case(
        tmp_path / "scoped",
        observation_changes={"concept": "us-gaap:NetIncomeLoss"},
        proposal_changes={
            "source_concept": "us-gaap:NetIncomeLoss",
            "normalized_field": "net_income",
        },
        extra=(segment,),
    )
    decision = evaluate(request, store)
    assert decision.status == "approved"
    assert (
        sha256_digest(segment)
        not in decision.mapping.observation_scope.observation_digests
    )
    assert decision.rejected_observations[0].reason_code == "MAPPING_SCOPE_UNSUPPORTED"
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field="net_income",
        mapping=decision.mapping,
    )
    assert candidates and all(not item.dimensions for item in candidates)


@pytest.mark.parametrize(
    "proposal",
    (
        {"source_concept": "us-gaap:SalesRevenueGoodsNet"},
        {"source_concept": "us-gaap:SalesRevenueServicesNet"},
        {"source_concept": "example:SalesRevenueNet"},
        {
            "source_concept": "us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax"
        },
        {
            "source_concept": "example:OperatingTaxPartition",
            "normalized_field": "operating_current_payables",
        },
        {
            "source_concept": "us-gaap:NonoptionStockUnitsOutstandingNumber",
            "normalized_field": "common_shares_outstanding",
        },
    ),
)
def test_unsupported_semantics_have_no_automatic_approval(tmp_path, proposal):
    request, store, _, _ = case(tmp_path, proposal_changes=proposal)
    assert "MAPPING_AUTOMATIC_RULE_UNSUPPORTED" in evaluate(request, store).reason_codes


def test_conflicting_annual_amounts_abstain_even_with_valid_source(tmp_path):
    request, _, _, _ = case(tmp_path)
    observed = next(
        f for f in request.original.report.facts if f.concept == "us-gaap:Revenues"
    )
    conflict = observed.model_copy(
        update={"value": str(Decimal(observed.value) + 1), "context_id": "conflict"}
    )
    request, store, _, _ = case(tmp_path / "conflict", extra=(conflict,))
    assert "MAPPING_OBSERVATION_CONFLICT" in evaluate(request, store).reason_codes


@pytest.mark.parametrize("difference", ("0", "1"))
@pytest.mark.parametrize("concept", ("us-gaap:Revenues", "us-gaap:SalesRevenueNet"))
def test_total_revenue_concepts_require_agreement_for_the_same_period(
    tmp_path, difference, concept
):
    request, _, _, _ = case(tmp_path)
    observed = next(
        f for f in request.original.report.facts if f.concept == "us-gaap:Revenues"
    )
    peer_concept = (
        "us-gaap:SalesRevenueNet"
        if concept == "us-gaap:Revenues"
        else "us-gaap:Revenues"
    )
    peer = observed.model_copy(
        update={
            "concept": peer_concept,
            "value": str(Decimal(observed.value) + Decimal(difference)),
        }
    )
    request, store, roots, _ = case(
        tmp_path / "totals",
        observation_changes={"concept": concept},
        proposal_changes={"source_concept": concept},
        extra=(peer,),
    )
    decision = evaluate(request, store)
    if difference == "0":
        assert decision.status == "approved"
        assert (
            sha256_digest(peer)
            not in decision.mapping.observation_scope.observation_digests
        )
    else:
        assert decision.status == "abstain" and decision.mapping is None
        assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes
        assert any(
            r.observation_digest == sha256_digest(peer)
            and r.reason_code == "MAPPING_OBSERVATION_CONFLICT"
            for r in decision.rejected_observations
        )
        first = approve(request, store, roots)
        before = inventory(store.root)
        second = approve(request, store, roots)
        assert (
            first.approval_publication is None and second.approval_publication is None
        )
        assert not second.decision_publication.wrote and inventory(store.root) == before


@pytest.mark.parametrize(
    "changes",
    (
        {"entity_identifier": "999"},
        {"unit": "iso4217:EUR"},
        {"dimensions": (("axis", "member"),)},
        {"period_start": date(2025, 11, 1)},
    ),
)
def test_ineligible_peer_total_does_not_override_requested_observations(
    tmp_path, changes
):
    request, _, _, _ = case(tmp_path)
    observed = next(
        f for f in request.original.report.facts if f.concept == "us-gaap:Revenues"
    )
    peer = observed.model_copy(
        update={
            "concept": "us-gaap:SalesRevenueNet",
            "value": str(Decimal(observed.value) + 1),
            **changes,
        }
    )
    request, store, _, _ = case(tmp_path / "peer", extra=(peer,))
    assert evaluate(request, store).status == "approved"


def test_valid_peer_total_does_not_substitute_for_missing_requested_concept(tmp_path):
    request, store, _, _ = case(
        tmp_path, proposal_changes={"source_concept": "us-gaap:SalesRevenueNet"}
    )
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_NO_ELIGIBLE_OBSERVATIONS" in decision.reason_codes


def test_missing_bytes_or_integrity_never_produce_approval(tmp_path):
    request, store, _, _ = case(tmp_path)
    decision = evaluate_automatic_mapping(request, contents={})
    assert decision.status == "abstain"
    assert "MAPPING_SOURCE_ARTIFACT_UNAVAILABLE" in decision.reason_codes
    changed = request.model_copy(
        update={
            "integrity": request.integrity.model_copy(
                update={"quality_decision": "fail"}
            )
        }
    )
    assert (
        "DATA_RELEASE_ORIGINAL_INTEGRITY_MISMATCH"
        in evaluate(changed, store).reason_codes
    )
    changed_raw_source = request.model_copy(
        update={
            "original": request.original.model_copy(
                update={
                    "source": request.original.source.model_copy(
                        update={"content_hash": "f" * 64}
                    )
                }
            )
        }
    )
    assert (
        "DATA_RELEASE_ORIGINAL_INTEGRITY_MISMATCH"
        in evaluate(changed_raw_source, store).reason_codes
    )


def test_missing_retained_source_persists_an_unchanged_abstention(tmp_path):
    request, _, roots, _ = case(tmp_path)
    empty = ArtifactStore(tmp_path / "missing-source")
    first = approve(request, empty, roots)
    assert first.approval_publication is None
    result = AutomaticMappingDecisionV1.model_validate_json(
        empty.read(first.decision_publication.artifact.artifact_id)
    )
    assert result.status == "abstain"
    assert "MAPPING_SOURCE_ARTIFACT_UNAVAILABLE" in result.reason_codes
    before = inventory(empty.root)
    second = approve(request, empty, roots)
    assert not second.decision_publication.wrote
    assert inventory(empty.root) == before


def test_mapping_cannot_escape_original_or_observation_scope(tmp_path):
    request, store, _, _ = case(tmp_path)
    mapping = evaluate(request, store).mapping
    kwargs = {
        "issuer_id": request.original.source.cik,
        "normalized_field": "revenue",
        "mapping": mapping,
    }
    other_source = request.original.source.model_copy(
        update={"accession_number": "0000000001-25-999999"}
    )
    assert (
        parsed_facts_to_candidates(
            request.original.report, source=other_source, **kwargs
        )
        == ()
    )
    changed_report = request.original.report.model_copy(
        update={"taxonomy_version": "changed-taxonomy"}
    )
    with pytest.raises(SnapshotError, match="exact approved parser report"):
        parsed_facts_to_candidates(
            changed_report, source=request.original.source, **kwargs
        )


def test_signed_approval_must_reproduce_policy_decision(tmp_path):
    request, store, roots, _ = case(tmp_path)
    receipt = approve(request, store, roots)
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(receipt.approval_publication.artifact.artifact_id)
    )
    mapping = evaluate(request, store).mapping
    forged = sign_automatic_mapping_approval(
        {**approval.model_dump(exclude={"signature"}), "output_digest": "0" * 64},
        MACHINE_KEY,
    )
    verify_mapping_review_evidence(forged, roots)
    with pytest.raises(DataReleaseError) as error:
        verify_automatic_mapping_replay(forged, mapping, artifacts=store)
    assert error.value.code == "DATA_RELEASE_MAPPING_REPLAY_MISMATCH"
    with pytest.raises(DataReleaseError) as error:
        verify_mapping_review_evidence(
            approval.model_copy(update={"policy_digest": "0" * 64}), roots
        )
    assert error.value.code == "DATA_RELEASE_MAPPING_POLICY_UNTRUSTED"


@pytest.mark.parametrize("disclosure", (False, True))
def test_automatic_mapping_canary_rechecks_policy_and_required_profile(
    tmp_path, disclosure
):
    if disclosure:
        from test_automatic_mapping_disclosures import expense_case

        request, store, roots, bundle = expense_case(tmp_path)
    else:
        request, store, roots, bundle = case(tmp_path)
    receipt = approve(request, store, roots)
    decision = evaluate(request, store)
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(receipt.approval_publication.artifact.artifact_id)
    )
    view = compose_issuer_operating_source(
        (request.original,), valuation_timestamp=request.original.decision_at
    )
    mappings = tuple(
        sorted(
            (
                decision.mapping,
                *(
                    m
                    for m in bundle.mappings
                    if m.normalized_field != request.proposal.normalized_field
                ),
            ),
            key=lambda m: m.decision_id,
        )
    )
    facts = tuple(
        sorted(
            original_rebuilt_facts(view, {m.decision_id: m for m in mappings}),
            key=lambda f: f.fact_id,
        )
    )
    refs = tuple(
        FactRefV1(fact_id=f.fact_id, fact_digest=canonical_fact_digest(f))
        for f in facts
    )
    snapshot_ref = SnapshotRefV1(
        snapshot_id=view.snapshot_id,
        manifest_digest=view.manifest_digest,
        facts=refs,
        fact_set_digest=sha256_digest(refs),
    )
    mapping_refs = tuple(
        MappingRefV1(mapping_id=m.decision_id, mapping_digest=sha256_digest(m))
        for m in mappings
    )
    artifact_refs = tuple(
        r.model_copy(update={"content_hash": store.get(r.artifact_id).content_hash})
        for r in bundle.manifest.artifact_refs
    )
    changed = resign(
        bundle.model_copy(
            update={"sources": (view,), "facts": facts, "mappings": mappings}
        ),
        snapshot_refs=(snapshot_ref,),
        mapping_refs=mapping_refs,
        artifact_refs=artifact_refs,
    )
    reviews = tuple(
        r
        for r in bundle.verification.mapping_reviews
        if r.mapping_id in {m.decision_id for m in mappings}
    ) + (approval,)
    verification = sign_data_release_verification(
        {
            **changed.verification.model_dump(
                exclude={"signature", "verification_digest"}
            ),
            "mapping_reviews": reviews,
        },
        VERIFIER,
    )
    changed = changed.model_copy(update={"verification": verification})
    verify_data_release_candidate(changed.manifest, verification, roots)
    releases = ArtifactStore(tmp_path / "machine-release")
    service = IssuerOperatingReleaseService(
        releases=releases, evidence=store, trust_roots=roots
    )
    before = inventory(releases.root), inventory(store.root)
    if disclosure:
        # This operating-only profile does not authorize the additional expense role.
        for _ in range(2):
            with pytest.raises(DataReleaseError) as error:
                service.publish(changed)
            assert error.value.code == "DATA_RELEASE_FIELDS_UNAVAILABLE"
    else:
        assert service.publish(changed).wrote
        before = inventory(releases.root), inventory(store.root)
        assert not service.publish(changed).wrote
    assert before == (inventory(releases.root), inventory(store.root))
    forged_approval = sign_automatic_mapping_approval(
        {**approval.model_dump(exclude={"signature"}), "output_digest": "f" * 64},
        MACHINE_KEY,
    )
    forged_verification = sign_data_release_verification(
        {
            **verification.model_dump(exclude={"signature", "verification_digest"}),
            "mapping_reviews": (*reviews[:-1], forged_approval),
        },
        VERIFIER,
    )
    with pytest.raises(DataReleaseError) as error:
        service.publish(
            changed.model_copy(update={"verification": forged_verification})
        )
    assert error.value.code == "DATA_RELEASE_MAPPING_REPLAY_MISMATCH"
    assert before == (inventory(releases.root), inventory(store.root))
    altered = decision.mapping.model_copy(update={"confidence": "medium"})
    with pytest.raises(DataReleaseError):
        verify_automatic_mapping_replay(approval, altered, artifacts=store)


def test_policy_digest_is_available_without_storage_or_a_human(tmp_path, capsys):
    assert main(["--print-policy-digest"]) == 0
    assert capsys.readouterr().out.strip() == automatic_mapping_policy_digest()


@pytest.mark.parametrize(
    "role,concept,instant",
    (
        (
            "basic_weighted_average_shares",
            "us-gaap:WeightedAverageNumberOfSharesOutstandingBasic",
            False,
        ),
        (
            "diluted_weighted_average_shares",
            "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
            False,
        ),
        ("common_shares_outstanding", "us-gaap:CommonStockSharesOutstanding", True),
    ),
)
def test_parser_xbrli_share_units_are_approved_without_relabelling_periods(
    tmp_path, role, concept, instant
):
    request, _, _, _ = case(tmp_path)
    observed = next(
        f for f in request.original.report.facts if f.concept == "us-gaap:Revenues"
    )
    changes = {
        "concept": concept,
        "unit": "xbrli:shares",
        "context_id": "canonical-share-unit",
    }
    if instant:
        changes.update(
            {"period_start": None, "period_end": None, "instant": date(2025, 12, 31)}
        )
    shares = observed.model_copy(update=changes)
    request, store, _, _ = case(
        tmp_path / "share-case",
        proposal_changes={"source_concept": concept, "normalized_field": role},
        extra=(shares,),
    )
    result = evaluate(request, store)
    assert result.status == "approved"
    assert result.mapping.observation_scope.observation_digests == (
        sha256_digest(shares),
    )
    wrong_unit = shares.model_copy(update={"unit": "shares"})
    request, store, _, _ = case(
        tmp_path / "noncanonical-share-unit",
        proposal_changes={"source_concept": concept, "normalized_field": role},
        extra=(wrong_unit,),
    )
    refused = evaluate(request, store)
    assert refused.status == "abstain"
    assert refused.rejected_observations[0].reason_code == "MAPPING_UNIT_UNSUPPORTED"


def test_scoped_rebuild_hashes_only_the_mapped_concept(tmp_path, monkeypatch):
    import fundamental_service.sec_rebuild as rebuild
    from fundamental_service.parser_output_contracts import ParsedXbrlFactV1

    request, store, _, _ = case(tmp_path)
    mapping = evaluate(request, store).mapping
    expected = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=mapping.normalized_field,
        mapping=mapping,
    )
    hashed_facts = []
    original_digest = rebuild.sha256_digest

    def observed(value):
        if isinstance(value, ParsedXbrlFactV1):
            hashed_facts.append(value.concept)
        return original_digest(value)

    monkeypatch.setattr(rebuild, "sha256_digest", observed)
    actual = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=mapping.normalized_field,
        mapping=mapping,
    )
    assert actual == expected and actual
    assert hashed_facts and set(hashed_facts) == {mapping.source_concept}


def test_public_dispatch_uses_registered_domestic_pretax_for_one_year(
    tmp_path, monkeypatch
):
    domestic_pretax = (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"
    )
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    fy2023 = base.model_copy(
        update={
            "concept": domestic_pretax,
            "context_id": "registered-pretax-2023",
            "value": "-5729012",
            "period_start": date(2023, 1, 1),
            "period_end": date(2023, 12, 31),
            "instant": None,
            "dimensions": (),
        }
    )
    fy2024 = fy2023.model_copy(
        update={
            "context_id": "registered-pretax-out-of-scope-2024",
            "value": "-5043388",
            "period_start": date(2024, 1, 1),
            "period_end": date(2024, 12, 31),
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(fy2023, fy2024),
        proposal_changes={"normalized_field": "income_before_tax"},
    )
    source = request.original.source
    monkeypatch.setattr(
        automatic_mapping,
        "_REGISTERED_INCOME_BEFORE_TAX_ORIGINALS",
        {
            (source.cik, source.accession_number): (
                automatic_mapping._RegisteredIncomeBeforeTaxOriginal(
                    source.content_hash,
                    source.parser_input_hash,
                    fact_semantic_digest(request.original.report),
                    ((date(2023, 1, 1), date(2023, 12, 31)),),
                    domestic_pretax,
                )
            )
        },
    )

    proposal = automatic_mapping_proposal(
        "income_before_tax",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )
    proposals = automatic_mapping_proposals(
        "income_before_tax",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
        observed_only=True,
    )

    assert proposal is not None
    assert proposal.source_concept == domestic_pretax
    assert [item.source_concept for item in proposals] == [domestic_pretax]
    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field="income_before_tax",
        mapping=decision.mapping,
    )
    assert [
        (fact.period_start, fact.period_end, fact.value, fact.unit)
        for fact in candidates
    ] == [(date(2023, 1, 1), date(2023, 12, 31), Decimal("-5729012"), "iso4217:USD")]
    assert [item.reason_code for item in decision.rejected_observations] == [
        "MAPPING_INCOME_BEFORE_TAX_PERIOD_SCOPE_UNREVIEWED"
    ]


def test_cvr_pretax_registration_pins_original_and_fiscal_year():
    entry = automatic_mapping._REGISTERED_INCOME_BEFORE_TAX_ORIGINALS[
        ("0000019871", "0000950170-25-046656")
    ]

    assert entry == automatic_mapping._RegisteredIncomeBeforeTaxOriginal(
        "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503",
        "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226",
        "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405",
        ((date(2023, 1, 1), date(2023, 12, 31)),),
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
    )


def test_registered_domestic_pretax_rejects_a_different_raw_original(
    tmp_path, monkeypatch
):
    domestic_pretax = (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"
    )
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    fact = base.model_copy(
        update={
            "concept": domestic_pretax,
            "context_id": "registered-domestic-pretax-raw-pin",
            "period_start": date(2023, 1, 1),
            "period_end": date(2023, 12, 31),
            "instant": None,
            "dimensions": (),
        }
    )
    request, _, _, _ = case(
        tmp_path / "actual",
        extra=(fact,),
        proposal_changes={
            "normalized_field": "income_before_tax",
            "source_concept": domestic_pretax,
        },
    )
    source = request.original.source
    monkeypatch.setattr(
        automatic_mapping,
        "_REGISTERED_INCOME_BEFORE_TAX_ORIGINALS",
        {
            (source.cik, source.accession_number): (
                automatic_mapping._RegisteredIncomeBeforeTaxOriginal(
                    source.content_hash,
                    source.parser_input_hash,
                    fact_semantic_digest(request.original.report),
                    ((date(2023, 1, 1), date(2023, 12, 31)),),
                    domestic_pretax,
                )
            )
        },
    )
    changed_source = source.model_copy(update={"content_hash": "f" * 64})
    changed_original = request.original.model_copy(update={"source": changed_source})

    proposal = automatic_mapping_proposal(
        "income_before_tax",
        mapping_version=request.proposal.mapping_version,
        original=changed_original,
    )

    assert proposal is not None
    assert proposal.source_concept == (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"
    )


def test_unregistered_domestic_pretax_cannot_use_the_registered_scope(
    tmp_path,
):
    domestic_pretax = (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"
    )
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    fact = base.model_copy(
        update={
            "concept": domestic_pretax,
            "context_id": "unregistered-domestic-pretax-2023",
            "value": "-5729012",
            "period_start": date(2023, 1, 1),
            "period_end": date(2023, 12, 31),
            "instant": None,
            "dimensions": (),
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(fact,),
        proposal_changes={
            "normalized_field": "income_before_tax",
            "source_concept": domestic_pretax,
        },
    )

    decision = evaluate(request, store)

    assert decision.status == "abstain"
    assert decision.mapping is None
    assert "MAPPING_AUTOMATIC_RULE_UNSUPPORTED" in decision.reason_codes


def test_conflicting_registered_domestic_pretax_abstains(tmp_path, monkeypatch):
    domestic_pretax = (
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"
    )
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    first = base.model_copy(
        update={
            "concept": domestic_pretax,
            "context_id": "conflicting-domestic-pretax-2023-a",
            "value": "-5729012",
            "period_start": date(2023, 1, 1),
            "period_end": date(2023, 12, 31),
            "instant": None,
            "dimensions": (),
        }
    )
    second = first.model_copy(
        update={
            "context_id": "conflicting-domestic-pretax-2023-b",
            "value": "-5729013",
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(first, second),
        proposal_changes={"normalized_field": "income_before_tax"},
    )
    source = request.original.source
    monkeypatch.setattr(
        automatic_mapping,
        "_REGISTERED_INCOME_BEFORE_TAX_ORIGINALS",
        {
            (source.cik, source.accession_number): (
                automatic_mapping._RegisteredIncomeBeforeTaxOriginal(
                    source.content_hash,
                    source.parser_input_hash,
                    fact_semantic_digest(request.original.report),
                    ((date(2023, 1, 1), date(2023, 12, 31)),),
                    domestic_pretax,
                )
            )
        },
    )
    proposal = automatic_mapping_proposal(
        "income_before_tax",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )
    assert proposal is not None

    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "abstain"
    assert decision.mapping is None
    assert decision.reason_codes == (
        "MAPPING_INCOME_BEFORE_TAX_DUPLICATE_OR_CONFLICT",
        "MAPPING_NO_ELIGIBLE_OBSERVATIONS",
    )


def test_public_contract_assets_mapping_selects_consolidated_instant(tmp_path):
    contract_assets = "us-gaap:ContractWithCustomerAssetNetCurrent"
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    consolidated = base.model_copy(
        update={
            "concept": contract_assets,
            "context_id": "consolidated-contract-assets-2023",
            "value": "118301",
            "period_start": None,
            "period_end": None,
            "instant": date(2023, 12, 31),
            "dimensions": (),
            "consolidation_scope": "consolidated",
        }
    )
    segment = consolidated.model_copy(
        update={
            "context_id": "segment-contract-assets-2023",
            "dimensions": (
                (
                    "us-gaap:StatementBusinessSegmentsAxis",
                    "cvr:AssemblyEquipmentMember",
                ),
            ),
            "value": "118301",
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(consolidated, consolidated, segment),
        proposal_changes={"normalized_field": "contract_assets"},
    )

    proposal = automatic_mapping_proposal(
        "contract_assets",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )
    proposals = automatic_mapping_proposals(
        "contract_assets",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
        observed_only=True,
    )

    assert proposal is not None
    assert proposal.source_concept == contract_assets
    assert [item.source_concept for item in proposals] == [contract_assets]

    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.eligible_observation_digests == (sha256_digest(consolidated),)
    assert [item.reason_code for item in decision.rejected_observations] == [
        "MAPPING_SCOPE_UNSUPPORTED"
    ]


def test_public_contract_assets_mapping_abstains_on_conflicting_values(tmp_path):
    contract_assets = "us-gaap:ContractWithCustomerAssetNetCurrent"
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    first = base.model_copy(
        update={
            "concept": contract_assets,
            "context_id": "contract-assets-2023-a",
            "value": "118301",
            "period_start": None,
            "period_end": None,
            "instant": date(2023, 12, 31),
            "dimensions": (),
            "consolidation_scope": "consolidated",
        }
    )
    second = first.model_copy(
        update={"context_id": "contract-assets-2023-b", "value": "118302"}
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(first, second),
        proposal_changes={"normalized_field": "contract_assets"},
    )

    proposal = automatic_mapping_proposal(
        "contract_assets",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )
    assert proposal is not None

    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "abstain"
    assert decision.mapping is None
    assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes


def test_public_dispatch_uses_registered_accrued_operating_liability_components(
    tmp_path, monkeypatch
):
    accrued_total_concept = "us-gaap:AccruedLiabilitiesCurrent"
    employee_accrual_concept = "us-gaap:EmployeeRelatedLiabilitiesCurrent"
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    accrued_total = base.model_copy(
        update={
            "concept": accrued_total_concept,
            "context_id": "other-accrued-2023",
            "value": "129963",
            "period_start": None,
            "period_end": None,
            "instant": date(2023, 12, 31),
            "dimensions": (),
            "consolidation_scope": "consolidated",
        }
    )
    employee_accrual = base.model_copy(
        update={
            "concept": employee_accrual_concept,
            "context_id": "wages-accrued-2023",
            "value": "514900",
            "period_start": None,
            "period_end": None,
            "instant": date(2023, 12, 31),
            "dimensions": (),
            "consolidation_scope": "consolidated",
        }
    )
    other_accrual_component = accrued_total.model_copy(
        update={
            "concept": "us-gaap:OtherAccruedLiabilitiesCurrent",
            "context_id": "other-accrual-overlap-2023",
            "value": "109621",
        }
    )
    settlement_component = accrued_total.model_copy(
        update={
            "concept": "us-gaap:SettlementLiabilitiesCurrent",
            "context_id": "settlement-overlap-2023",
            "value": "0",
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(
            accrued_total,
            accrued_total,
            employee_accrual,
            other_accrual_component,
            settlement_component,
        ),
        proposal_changes={"normalized_field": "accrued_operating_liabilities"},
    )
    source = request.original.source
    monkeypatch.setattr(
        accrued_liabilities,
        "_ORIGINALS",
        {
            (source.cik, source.accession_number): (
                accrued_liabilities.OriginalAccruedOperatingLiabilitiesScope(
                    source.content_hash,
                    source.parser_input_hash,
                    fact_semantic_digest(request.original.report),
                    (date(2023, 12, 31),),
                )
            )
        },
    )

    proposal = automatic_mapping_proposal(
        "accrued_operating_liabilities",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )

    assert proposal is not None
    assert proposal.source_concept == accrued_liabilities.ACCRUED_OPERATING_LIABILITIES
    proposals = automatic_mapping_proposals(
        "accrued_operating_liabilities",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
        observed_only=True,
    )
    assert [item.source_concept for item in proposals] == [
        accrued_liabilities.ACCRUED_OPERATING_LIABILITIES
    ]

    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.source_concept == "computed:accrued_operating_liabilities"
    assert decision.eligible_observation_digests == tuple(
        sorted({sha256_digest(accrued_total), sha256_digest(employee_accrual)})
    )
    assert {item.reason_code for item in decision.rejected_observations} == {
        "MAPPING_ACCRUED_LIABILITIES_OVERLAP"
    }
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field="accrued_operating_liabilities",
        mapping=decision.mapping,
    )
    assert [(fact.instant, fact.value, fact.unit) for fact in candidates] == [
        (date(2023, 12, 31), Decimal("644863"), "iso4217:USD")
    ]


def test_public_deferred_revenue_mapping_selects_current_contract_liability(tmp_path):
    contract_liability = "us-gaap:ContractWithCustomerLiabilityCurrent"
    template, _, _, _ = case(tmp_path / "template")
    base = next(
        fact
        for fact in template.original.report.facts
        if fact.concept == "us-gaap:Revenues"
    )
    consolidated = base.model_copy(
        update={
            "concept": contract_liability,
            "context_id": "consolidated-contract-liability-2023",
            "value": "430179",
            "period_start": None,
            "period_end": None,
            "instant": date(2023, 12, 31),
            "dimensions": (),
            "consolidation_scope": "consolidated",
        }
    )
    segment = consolidated.model_copy(
        update={
            "context_id": "segment-contract-liability-2023",
            "dimensions": (
                (
                    "us-gaap:StatementBusinessSegmentsAxis",
                    "cvr:AssemblyEquipmentMember",
                ),
            ),
        }
    )
    request, store, _, _ = case(
        tmp_path / "actual",
        extra=(consolidated, consolidated, segment),
        proposal_changes={"normalized_field": "deferred_revenue"},
    )

    proposal = automatic_mapping_proposal(
        "deferred_revenue",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )

    assert proposal is not None
    assert proposal.source_concept == contract_liability
    proposals = automatic_mapping_proposals(
        "deferred_revenue",
        mapping_version=request.proposal.mapping_version,
        original=request.original,
        observed_only=True,
    )
    assert [item.source_concept for item in proposals] == [contract_liability]

    decision = evaluate(request.model_copy(update={"proposal": proposal}), store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.eligible_observation_digests == (sha256_digest(consolidated),)
    assert [item.reason_code for item in decision.rejected_observations] == [
        "MAPPING_SCOPE_UNSUPPORTED"
    ]
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field="deferred_revenue",
        mapping=decision.mapping,
    )
    assert len({fact.candidate_id for fact in candidates}) == 1
    assert (candidates[0].instant, candidates[0].value, candidates[0].unit) == (
        date(2023, 12, 31),
        Decimal("430179"),
        "iso4217:USD",
    )
