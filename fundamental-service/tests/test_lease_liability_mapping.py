"""Synthetic boundary tests; real filing acceptance is recorded separately."""

from datetime import date
from dataclasses import replace
from decimal import Decimal, Inexact, localcontext
from types import SimpleNamespace

import pytest

from fundamental_service.accounting_roles import evaluate_period_rule
from fundamental_service.arelle_parser import fact_semantic_digest
from fundamental_service.automatic_mapping import (
    AutomaticMappingDecisionV1,
    automatic_mapping_proposal,
    automatic_mapping_proposals,
    verify_automatic_mapping_replay,
)
from fundamental_service.automatic_mapping_batch import (
    AutomaticMappingBatchRequestV1,
    AutomaticMappingBatchDecisionV1,
)
from fundamental_service.automatic_mapping_runner import approve_mapping_batch
from fundamental_service.contracts import CanonicalFactV1, QualityStatus
from fundamental_service.data_releases import ArtifactRefV1, AutomaticMappingApprovalV1
from fundamental_service.lease_liability_mapping import select_lease_liability
import fundamental_service.lease_liability_mapping as lease_policy
from fundamental_service.original_issuer import evaluate_original_issuer
from fundamental_service.replay import ArtifactStore
from fundamental_service.sec_rebuild import parsed_facts_to_candidates
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from test_automatic_mapping import approve, case, evaluate, MACHINE_KEY
from test_issuer_operating_release import inventory
from fundamental_service.valuation_requirements import valuation_requirements_profile


def test_q3_finance_lease_absence_registry_binds_note_and_cutoff():
    registration = lease_policy._FINANCE_LEASE_ABSENCE_ORIGINALS[
        ("0000019871", "0000019871-26-000025")
    ]

    assert registration.raw_content_hash == (
        "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
    )
    assert registration.parser_input_hash == (
        "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
    )
    assert registration.fact_digest == (
        "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
    )
    assert registration.lease_note_digest == (
        "c99f2af18eff79a546bb8a9f489a4b39320f7bf16fd320a92a58df30f48501cb"
    )
    assert registration.report_period_end == date(2026, 9, 30)
    assert registration.date_quote in registration.exact_quotes


def lease_case(
    tmp_path,
    *,
    kind="finance",
    noncurrent=False,
    change=None,
    extra=(),
    omit_total=False,
    security=False,
    direct_current_only=False,
):
    if security:
        from test_automatic_mapping_security import security_case

        request, store, roots = security_case(tmp_path)
    else:
        request, store, roots, _ = case(tmp_path)
    concept = (
        "us-gaap:"
        + ("Finance" if kind == "finance" else "Operating")
        + "LeaseLiability"
    )
    role = ("long_term_" if noncurrent else "current_") + kind + "_lease_liabilities"
    base = next(
        f
        for f in request.original.report.facts
        if f.instant is not None and f.is_numeric and f.unit == "iso4217:USD"
    )
    total = base.model_copy(
        update={"concept": concept, "value": "100", "decimals": "0"}
    )
    current = total.model_copy(
        update={
            "concept": concept + "Current" if direct_current_only else concept,
            "value": "20",
            "context_id": "classified-current",
            "dimensions": (
                ()
                if direct_current_only
                else (
                    (
                        "us-gaap:BalanceSheetLocationAxis",
                        "us-gaap:OtherCurrentLiabilitiesMember",
                    ),
                )
            ),
            "consolidation_scope": (
                "consolidated" if direct_current_only else "segmented"
            ),
            "security_scope": "unspecified" if direct_current_only else "segmented",
            **(change or {}),
        }
    )
    report = request.original.report.model_copy(
        update={
            "facts": (
                *request.original.report.facts,
                *(() if omit_total else (total,)),
                current,
                *extra,
            ),
        }
    )
    original = evaluate_original_issuer(
        report, source=request.original.source, decision_at=request.original.decision_at
    )
    integrity = request.integrity.model_copy(
        update={
            "normalized_fact_count": len(report.facts),
            "archive_fact_count": len(report.facts),
            "normalized_fact_digest": fact_semantic_digest(report),
            "archive_fact_digest": fact_semantic_digest(report),
        }
    )
    publication = store.put_bytes_with_receipt(
        "lease-integrity-" + sha256_digest(integrity), canonical_bytes(integrity)
    )
    refs = tuple(
        sorted(
            (
                *(
                    r
                    for r in request.evidence_refs
                    if r.content_hash != sha256_digest(request.integrity)
                ),
                ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role="synthetic-source-evidence",
                ),
            ),
            key=lambda r: r.artifact_id,
        )
    )
    proposal = automatic_mapping_proposal(
        role, mapping_version=request.proposal.mapping_version, original=original
    )
    return (
        request.model_copy(
            update={
                "original": original,
                "integrity": integrity,
                "evidence_refs": refs,
                "proposal": proposal or request.proposal,
            }
        ),
        store,
        roots,
        role,
        total,
        current,
    )


def registered_finance_lease_absence_case(
    tmp_path,
    monkeypatch,
    *,
    role="current_finance_lease_liabilities",
    change=None,
    comparative_periods=(),
):
    request, store, roots, _ = case(tmp_path)
    period_end = request.original.report_period_end
    assert period_end is not None
    base = request.original.report.facts[0]
    quote = "At the reporting date, the issuer had no finance leases outstanding."
    comparative_quotes = tuple(
        passage for _, passages, _ in comparative_periods for passage in passages
    )
    note = base.model_copy(
        update={
            "concept": "us-gaap:LesseeOperatingLeasesTextBlock",
            "context_id": "registered-finance-lease-absence",
            "value": " ".join((quote, *comparative_quotes)),
            "unit": None,
            "is_numeric": False,
            "instant": None if comparative_periods else period_end,
            "period_start": date(period_end.year, 1, 1)
            if comparative_periods
            else None,
            "period_end": period_end if comparative_periods else None,
            "dimensions": (),
            "decimals": None,
            **(change or {}),
        }
    )
    report = request.original.report.model_copy(
        update={"facts": (*request.original.report.facts, note)}
    )
    original = evaluate_original_issuer(
        report, source=request.original.source, decision_at=request.original.decision_at
    )
    entry = SimpleNamespace(
        raw_content_hash=original.source.content_hash,
        parser_input_hash=original.source.parser_input_hash,
        fact_digest=fact_semantic_digest(original.report),
        lease_note_digest=sha256_digest(note),
        report_period_end=period_end,
        exact_quotes=(quote,),
        date_quote=None,
        comparative_periods=tuple(
            lease_policy.OriginalFinanceLeaseAbsencePeriod(
                period_end=period,
                exact_quotes=passages,
                date_quote=date_quote,
            )
            for period, passages, date_quote in comparative_periods
        ),
    )
    monkeypatch.setattr(
        lease_policy,
        "_FINANCE_LEASE_ABSENCE_ORIGINALS",
        {(original.source.cik, original.source.accession_number): entry},
    )
    integrity = request.integrity.model_copy(
        update={
            "normalized_fact_count": len(report.facts),
            "archive_fact_count": len(report.facts),
            "normalized_fact_digest": fact_semantic_digest(report),
            "archive_fact_digest": fact_semantic_digest(report),
        }
    )
    publication = store.put_bytes_with_receipt(
        "lease-absence-integrity-" + sha256_digest(integrity),
        canonical_bytes(integrity),
    )
    evidence_refs = tuple(
        sorted(
            (
                *(
                    ref
                    for ref in request.evidence_refs
                    if ref.content_hash != sha256_digest(request.integrity)
                ),
                ArtifactRefV1(
                    artifact_id=publication.artifact.artifact_id,
                    content_hash=publication.artifact.content_hash,
                    media_type=publication.artifact.media_type,
                    role="synthetic-source-evidence",
                ),
            ),
            key=lambda ref: ref.artifact_id,
        )
    )
    proposal = automatic_mapping_proposal(
        role,
        mapping_version=request.proposal.mapping_version,
        original=original,
    )
    return (
        request.model_copy(
            update={
                "original": original,
                "integrity": integrity,
                "evidence_refs": evidence_refs,
                "proposal": proposal or request.proposal,
            }
        ),
        store,
        roots,
        note,
        quote,
    )


@pytest.mark.parametrize(
    "role",
    ("current_finance_lease_liabilities", "long_term_finance_lease_liabilities"),
)
def test_registered_finance_lease_absence_uses_public_mapping_entrypoint(
    tmp_path, monkeypatch, role
):
    request, store, roots, note, quote = registered_finance_lease_absence_case(
        tmp_path, monkeypatch, role=role
    )

    decision = evaluate(request, store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.accounting_rules is not None
    assert request.proposal.source_concept == lease_policy.FINANCE_LEASE_ABSENCE
    rule = decision.mapping.accounting_rules.periods[0]
    assert rule.disposition == "confirmed_absent"
    assert rule.absence_passages[0].exact_quote == quote
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=role,
        mapping=decision.mapping,
    )
    assert len(candidates) == 1 and candidates[0].value == Decimal(0)
    assert note in candidates[0].accounting_evidence.source_facts


@pytest.mark.parametrize(
    "role",
    ("current_finance_lease_liabilities", "long_term_finance_lease_liabilities"),
)
def test_registered_finance_lease_absence_rebuilds_explicit_comparative_instant(
    tmp_path, monkeypatch, role
):
    comparative_period = date(2024, 12, 31)
    comparative_quote = (
        "For the period from July 1, 2024 through December 31, 2024 the lease "
        "was extended on a month to month basis"
    )
    policy_quote = "The Company adopted the practical expedient for short-term leases under ASC 842"
    request, store, _, _, _ = registered_finance_lease_absence_case(
        tmp_path,
        monkeypatch,
        role=role,
        comparative_periods=(
            (comparative_period, (comparative_quote, policy_quote), comparative_quote),
        ),
    )

    decision = evaluate(request, store)
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=role,
        mapping=decision.mapping,
    )

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.accounting_rules is not None
    assert {
        rule.period.period_end: {
            passage.exact_quote: passage.period_witness
            for passage in rule.absence_passages
        }
        for rule in decision.mapping.accounting_rules.periods
    } == {
        date(2025, 12, 31): {
            "At the reporting date, the issuer had no finance leases outstanding.": None
        },
        comparative_period: {
            comparative_quote: lease_policy.DisclosedInstantDateV1(
                period_end=comparative_period,
                month_day_start=comparative_quote.index("December 31"),
                month_day_token="December 31",
                year_start=comparative_quote.index(
                    "2024", comparative_quote.index("December 31")
                ),
                year_token="2024",
            ),
            policy_quote: None,
        },
    }
    assert {candidate.instant: candidate.value for candidate in candidates} == {
        date(2025, 12, 31): Decimal(0),
        comparative_period: Decimal(0),
    }


def test_registered_finance_lease_absence_rejects_comparative_date_mismatch(
    tmp_path, monkeypatch
):
    comparative_period = date(2024, 12, 31)
    comparative_quote = "The lease remained month to month through December 30, 2024."
    request, store, _, _, _ = registered_finance_lease_absence_case(
        tmp_path,
        monkeypatch,
        comparative_periods=(
            (comparative_period, (comparative_quote,), comparative_quote),
        ),
    )

    selection = lease_policy.select_registered_finance_lease_absence(
        request.original, "current_finance_lease_liabilities"
    )

    assert selection.rules is None
    assert selection.reason_codes == ("MAPPING_FINANCE_LEASE_ABSENCE_WITNESS_MISMATCH",)


def test_registered_finance_lease_absence_rejects_prior_date_on_instant_context(
    tmp_path, monkeypatch
):
    comparative_period = date(2024, 12, 31)
    comparative_quote = "The lease remained month to month through December 31, 2024."
    request, store, _, _, _ = registered_finance_lease_absence_case(
        tmp_path,
        monkeypatch,
        change={
            "instant": date(2025, 12, 31),
            "period_start": None,
            "period_end": None,
        },
        comparative_periods=(
            (comparative_period, (comparative_quote,), comparative_quote),
        ),
    )

    decision = evaluate(request, store)

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    with pytest.raises(SnapshotError, match="annual original period"):
        parsed_facts_to_candidates(
            request.original.report,
            source=request.original.source,
            issuer_id=request.original.source.cik,
            normalized_field="current_finance_lease_liabilities",
            mapping=decision.mapping,
        )


def test_registered_finance_lease_absence_rechecks_comparative_date_tokens(
    tmp_path, monkeypatch
):
    comparative_period = date(2024, 12, 31)
    comparative_quote = (
        "For the period from July 1, 2024 through December 31, 2024 the lease "
        "was extended on a month to month basis"
    )
    policy_quote = "The Company adopted the practical expedient for short-term leases under ASC 842"
    request, store, _, _, _ = registered_finance_lease_absence_case(
        tmp_path,
        monkeypatch,
        comparative_periods=(
            (comparative_period, (comparative_quote, policy_quote), comparative_quote),
        ),
    )
    decision = evaluate(request, store)
    assert decision.mapping is not None
    assert decision.mapping.accounting_rules is not None
    rules = decision.mapping.accounting_rules
    comparative_rule = next(
        item for item in rules.periods if item.period.period_end == comparative_period
    )
    dated_passage = next(
        item
        for item in comparative_rule.absence_passages
        if item.period_witness is not None
    )
    altered_passage = dated_passage.model_copy(
        update={
            "period_witness": dated_passage.period_witness.model_copy(
                update={"year_token": "2023"}
            )
        }
    )
    altered_rule = comparative_rule.model_copy(
        update={
            "absence_passages": tuple(
                altered_passage if item is dated_passage else item
                for item in comparative_rule.absence_passages
            )
        }
    )
    altered_mapping = decision.mapping.model_copy(
        update={
            "accounting_rules": rules.model_copy(
                update={
                    "periods": tuple(
                        altered_rule if item is comparative_rule else item
                        for item in rules.periods
                    )
                }
            )
        }
    )

    with pytest.raises(SnapshotError, match="exact original date tokens"):
        parsed_facts_to_candidates(
            request.original.report,
            source=request.original.source,
            issuer_id=request.original.source.cik,
            normalized_field="current_finance_lease_liabilities",
            mapping=altered_mapping,
        )


def test_registered_finance_lease_absence_rejects_changed_report(tmp_path, monkeypatch):
    request, _, _, _, _ = registered_finance_lease_absence_case(tmp_path, monkeypatch)
    changed_note = next(
        fact
        for fact in request.original.report.facts
        if fact.concept == "us-gaap:LesseeOperatingLeasesTextBlock"
    ).model_copy(update={"value": "The issuer has a finance lease."})
    changed_report = request.original.report.model_copy(
        update={
            "facts": tuple(
                changed_note if fact.context_id == changed_note.context_id else fact
                for fact in request.original.report.facts
            )
        }
    )
    changed_original = evaluate_original_issuer(
        changed_report,
        source=request.original.source,
        decision_at=request.original.decision_at,
    )

    selection = lease_policy.select_registered_finance_lease_absence(
        changed_original, "current_finance_lease_liabilities"
    )

    assert selection.rules is None
    assert "MAPPING_FINANCE_LEASE_ABSENCE_SOURCE_MISMATCH" in selection.reason_codes


def test_registered_finance_lease_absence_refuses_finance_lease_observation(
    tmp_path, monkeypatch
):
    request, _, _, _, _ = registered_finance_lease_absence_case(tmp_path, monkeypatch)
    finance_lease = request.original.report.facts[0].model_copy(
        update={
            "concept": "us-gaap:FinanceLeaseLiabilityCurrent",
            "context_id": "finance-lease-observation",
            "value": "1",
            "unit": "iso4217:USD",
            "is_numeric": True,
            "decimals": "0",
            "period_start": None,
            "period_end": None,
        }
    )
    report = request.original.report.model_copy(
        update={"facts": (*request.original.report.facts, finance_lease)}
    )
    original = evaluate_original_issuer(
        report, source=request.original.source, decision_at=request.original.decision_at
    )
    registry_key = (original.source.cik, original.source.accession_number)
    registered = lease_policy._FINANCE_LEASE_ABSENCE_ORIGINALS[registry_key]
    monkeypatch.setattr(
        lease_policy,
        "_FINANCE_LEASE_ABSENCE_ORIGINALS",
        {
            registry_key: SimpleNamespace(
                raw_content_hash=registered.raw_content_hash,
                parser_input_hash=registered.parser_input_hash,
                fact_digest=fact_semantic_digest(original.report),
                lease_note_digest=registered.lease_note_digest,
                report_period_end=registered.report_period_end,
                exact_quotes=registered.exact_quotes,
                date_quote=registered.date_quote,
                comparative_periods=registered.comparative_periods,
            )
        },
    )

    selection = lease_policy.select_registered_finance_lease_absence(
        original, "current_finance_lease_liabilities"
    )

    assert selection.rules is None
    assert "MAPPING_FINANCE_LEASE_OBSERVATION_PRESENT" in selection.reason_codes


def test_registered_finance_lease_absence_binds_raw_source_hash(tmp_path, monkeypatch):
    request, _, _, _, _ = registered_finance_lease_absence_case(tmp_path, monkeypatch)
    changed_source = request.original.source.model_copy(
        update={"content_hash": "f" * 64}
    )
    changed_original = evaluate_original_issuer(
        request.original.report,
        source=changed_source,
        decision_at=request.original.decision_at,
    )

    selection = lease_policy.select_registered_finance_lease_absence(
        changed_original, "current_finance_lease_liabilities"
    )

    assert selection.rules is None
    assert "MAPPING_FINANCE_LEASE_ABSENCE_SCOPE_UNREVIEWED" in selection.reason_codes


@pytest.mark.parametrize("kind", ["finance", "operating"])
@pytest.mark.parametrize("decimals", ["-6", "0", "2", "INF"])
@pytest.mark.parametrize(
    "noncurrent,expected", [(False, Decimal("20")), (True, Decimal("80"))]
)
def test_classified_lease_approval_rebuilds_and_replays_without_scope_loss(
    tmp_path, kind, noncurrent, expected, decimals
):
    request, store, roots, role, _, current = lease_case(
        tmp_path, kind=kind, noncurrent=noncurrent, change={"decimals": decimals}
    )
    receipt = approve(request, store, roots)
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(receipt.decision_publication.artifact.artifact_id)
    )
    assert decision.status == "approved", decision.reason_codes
    mapping = decision.mapping
    assert mapping is not None and mapping.accounting_rules is not None
    assert mapping.observation_scope is None
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=role,
        mapping=mapping,
    )
    assert len(candidates) == 1 and candidates[0].value == expected
    expected_decimals = None if noncurrent or decimals == "INF" else int(decimals)
    assert candidates[0].decimals == expected_decimals
    fact = candidates[0].canonical_fact(quality=QualityStatus.VERIFIED)
    assert CanonicalFactV1.model_validate_json(canonical_bytes(fact)) == fact
    with pytest.raises(ValueError, match="computed role fact differs"):
        CanonicalFactV1.model_validate_json(
            canonical_bytes(
                fact.model_copy(
                    update={"decimals": 0 if expected_decimals is None else None}
                )
            )
        )
    assert current in candidates[0].accounting_evidence.source_facts
    assert candidates[0].dimensions == ()
    approval = AutomaticMappingApprovalV1.model_validate_json(
        store.read(receipt.approval_publication.artifact.artifact_id)
    )
    assert (
        verify_automatic_mapping_replay(approval, mapping, artifacts=store) == request
    )
    before = inventory(store.root)
    repeated = approve(request, ArtifactStore(store.root), roots)
    assert repeated.output_digest == receipt.output_digest
    assert repeated.decision_publication.wrote is False
    assert repeated.approval_publication.wrote is False
    assert inventory(store.root) == before


@pytest.mark.parametrize(
    ("noncurrent", "expected"),
    ((False, Decimal("20")), (True, Decimal("80"))),
)
def test_public_automatic_mapping_selector_accepts_a_direct_current_lease_fact(
    tmp_path, noncurrent, expected
):
    request, store, roots, role, _, _ = lease_case(
        tmp_path,
        kind="operating",
        noncurrent=noncurrent,
        direct_current_only=True,
    )

    receipt = approve(request, store, roots)
    decision = AutomaticMappingDecisionV1.model_validate_json(
        store.read(receipt.decision_publication.artifact.artifact_id)
    )

    assert decision.status == "approved", decision.reason_codes
    assert decision.mapping is not None
    assert decision.mapping.accounting_rules is not None
    candidates = parsed_facts_to_candidates(
        request.original.report,
        source=request.original.source,
        issuer_id=request.original.source.cik,
        normalized_field=role,
        mapping=decision.mapping,
    )
    assert len(candidates) == 1
    assert candidates[0].value == expected


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"entity_identifier": "99999"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"entity_scheme": "urn:other"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        (
            {"namespace_uri": "https://example.test/us-gaap/2026"},
            "MAPPING_LEASE_COMPONENT_INVALID",
        ),
        ({"unit": "iso4217:EUR"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"decimals": None}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"value": "NaN"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"value": "-1"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"is_numeric": False}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"consolidation_scope": "consolidated"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"security_scope": "security"}, "MAPPING_LEASE_COMPONENT_INVALID"),
        ({"instant": date(2099, 12, 31)}, "MAPPING_PERIOD_AFTER_ORIGINAL"),
        ({"period_start": date(2023, 1, 1)}, "MAPPING_LEASE_COMPONENT_INVALID"),
    ],
)
def test_invalid_classified_observation_abstains_without_an_approved_mapping(
    tmp_path, change, reason
):
    request, store, _, _, _, _ = lease_case(tmp_path, change=change)
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert reason in decision.reason_codes


@pytest.mark.parametrize("noncurrent", [False, True])
def test_conflicting_duplicate_current_observation_abstains(tmp_path, noncurrent):
    _, _, _, _, _, current = lease_case(tmp_path / "base")
    request, store, _, _, _, _ = lease_case(
        tmp_path / "conflict",
        noncurrent=noncurrent,
        extra=(current.model_copy(update={"value": "21"}),),
    )
    assert "MAPPING_OBSERVATION_CONFLICT" in evaluate(request, store).reason_codes


def test_total_is_required_for_noncurrent_and_missing_is_not_zero(tmp_path):
    request, store, _, _, _, _ = lease_case(tmp_path, noncurrent=True, omit_total=True)
    assert "MAPPING_LEASE_COMPONENT_MISSING" in evaluate(request, store).reason_codes


@pytest.mark.parametrize("noncurrent", [False, True])
def test_current_portion_cannot_exceed_total(tmp_path, noncurrent):
    request, store, _, _, _, _ = lease_case(
        tmp_path, noncurrent=noncurrent, change={"value": "101"}
    )
    assert "MAPPING_LEASE_RESIDUAL_INVALID" in evaluate(request, store).reason_codes


@pytest.mark.parametrize(
    "changes",
    [
        {"value": "99"},
        {"namespace_uri": "http://fasb.org/us-gaap/2020"},
        {"unit": "iso4217:EUR"},
        {"decimals": None},
    ],
)
def test_conflicting_or_invalid_totals_abstain(tmp_path, changes):
    _, _, _, _, total, _ = lease_case(tmp_path / "base")
    request, store, _, _, _, _ = lease_case(
        tmp_path / "invalid", noncurrent=True, extra=(total.model_copy(update=changes),)
    )
    assert evaluate(request, store).status == "abstain"


def test_equivalent_duplicates_and_fact_order_preserve_mapping(tmp_path):
    request, store, _, role, _, current = lease_case(tmp_path / "base", noncurrent=True)
    with_duplicate, duplicate_store, _, _, _, _ = lease_case(
        tmp_path / "duplicate",
        noncurrent=True,
        extra=(current.model_copy(update={"context_id": "duplicate"}),),
    )
    assert (
        evaluate(request, store).status
        == evaluate(with_duplicate, duplicate_store).status
        == "approved"
    )
    original = with_duplicate.original
    reversed_original = original.model_copy(
        update={
            "report": original.report.model_copy(
                update={"facts": tuple(reversed(original.report.facts))}
            )
        }
    )
    assert select_lease_liability(original, role) == select_lease_liability(
        reversed_original, role
    )


@pytest.mark.parametrize("kind", ["finance", "operating"])
@pytest.mark.parametrize("noncurrent", [False, True])
@pytest.mark.parametrize("conflict", [False, True])
def test_direct_representation_must_agree_with_classification(
    tmp_path, kind, noncurrent, conflict
):
    _, _, _, _, total, _ = lease_case(tmp_path / "base", kind=kind)
    direct = total.model_copy(
        update={
            "concept": total.concept + ("Noncurrent" if noncurrent else "Current"),
            "value": "99" if conflict else ("80" if noncurrent else "20"),
        }
    )
    request, store, _, _, _, _ = lease_case(
        tmp_path / "comparison", kind=kind, noncurrent=noncurrent, extra=(direct,)
    )
    decision = evaluate(request, store)
    assert decision.status == ("abstain" if conflict else "approved"), (
        decision.reason_codes
    )
    if conflict:
        assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes


@pytest.mark.parametrize("noncurrent", [False, True])
def test_direct_proposal_cannot_bypass_conflicting_current_location(
    tmp_path, noncurrent
):
    _, _, _, _, total, _ = lease_case(tmp_path / "base", kind="operating")
    direct = total.model_copy(
        update={
            "concept": total.concept + ("Noncurrent" if noncurrent else "Current"),
            "value": "99",
        }
    )
    request, store, _, _, _, _ = lease_case(
        tmp_path / "conflict", kind="operating", noncurrent=noncurrent, extra=(direct,)
    )
    request = request.model_copy(
        update={
            "proposal": request.proposal.model_copy(
                update={"source_concept": direct.concept}
            )
        }
    )
    decision = evaluate(request, store)
    assert decision.status == "abstain" and decision.mapping is None
    assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes


def test_arbitrary_segment_is_not_reclassified_as_current(tmp_path):
    request, _, _, role, _, _ = lease_case(
        tmp_path,
        change={
            "dimensions": (
                ("us-gaap:StatementBusinessSegmentsAxis", "issuer:CloudMember"),
            )
        },
    )
    selection = select_lease_liability(request.original, role)
    assert selection.rules is None and not selection.selected
    assert selection.reason_codes == ("MAPPING_LEASE_SCOPE_UNSUPPORTED",)


@pytest.mark.parametrize("kind", ["finance", "operating"])
@pytest.mark.parametrize("conflict", [False, True])
def test_standard_noncurrent_location_must_agree_with_derived_residual(
    tmp_path, kind, conflict
):
    _, _, _, _, total, _ = lease_case(tmp_path / "base", kind=kind)
    noncurrent = total.model_copy(
        update={
            "value": "79" if conflict else "80",
            "dimensions": (
                (
                    "us-gaap:BalanceSheetLocationAxis",
                    "us-gaap:OtherNoncurrentLiabilitiesMember",
                ),
            ),
            "consolidation_scope": "segmented",
            "security_scope": "segmented",
        }
    )
    request, store, _, _, _, _ = lease_case(
        tmp_path / "comparison", kind=kind, noncurrent=True, extra=(noncurrent,)
    )
    decision = evaluate(request, store)
    assert decision.status == ("abstain" if conflict else "approved")
    if conflict:
        assert "MAPPING_OBSERVATION_CONFLICT" in decision.reason_codes


@pytest.mark.parametrize("noncurrent", [False, True])
def test_historical_classification_retains_newer_supported_direct_observation(
    tmp_path, noncurrent
):
    _, _, _, _, total, _ = lease_case(tmp_path / "base", kind="operating")
    historical = total.instant.replace(year=total.instant.year - 1)
    direct = total.model_copy(
        update={
            "concept": total.concept + ("Noncurrent" if noncurrent else "Current"),
            "value": "33",
        }
    )
    request, store, _, role, _, _ = lease_case(
        tmp_path / "mixed",
        kind="operating",
        noncurrent=noncurrent,
        change={"instant": historical},
        extra=(total.model_copy(update={"instant": historical}), direct),
    )
    proposals = automatic_mapping_proposals(
        role,
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )
    assert len(proposals) == 2
    values = {}
    for proposal in proposals:
        decision = evaluate(request.model_copy(update={"proposal": proposal}), store)
        assert decision.status == "approved", decision.reason_codes
        for candidate in parsed_facts_to_candidates(
            request.original.report,
            source=request.original.source,
            issuer_id=request.original.source.cik,
            normalized_field=role,
            mapping=decision.mapping,
        ):
            assert candidate.instant not in values
            values[candidate.instant] = candidate.value
    assert values == {
        historical: Decimal("80" if noncurrent else "20"),
        total.instant: Decimal("33"),
    }


def test_automatic_batch_retains_both_lease_periods_and_reuses_all_artifacts(tmp_path):
    _, _, _, _, total, _ = lease_case(tmp_path / "base", kind="operating")
    historical = total.instant.replace(year=total.instant.year - 1)
    direct = total.model_copy(
        update={"concept": total.concept + "Current", "value": "33"}
    )
    request, store, roots, role, _, _ = lease_case(
        tmp_path / "mixed",
        kind="operating",
        change={"instant": historical},
        extra=(direct,),
    )
    batch = AutomaticMappingBatchRequestV1(
        **request.model_dump(exclude={"protocol", "proposal"}),
        mapping_version=request.proposal.mapping_version,
        model_version="fcff_dcf-v2",
        requirements=valuation_requirements_profile("fcff_dcf"),
    )
    receipt = approve_mapping_batch(
        batch, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    values = {}
    for child in receipt.mapping_receipts:
        decision = AutomaticMappingDecisionV1.model_validate_json(
            store.read(child.decision_publication.artifact.artifact_id)
        )
        if decision.mapping is not None and decision.mapping.normalized_field == role:
            for candidate in parsed_facts_to_candidates(
                request.original.report,
                source=request.original.source,
                issuer_id=request.original.source.cik,
                normalized_field=role,
                mapping=decision.mapping,
            ):
                assert candidate.instant not in values
                values[candidate.instant] = candidate.value
    assert values == {historical: Decimal("20"), total.instant: Decimal("33")}
    retained = AutomaticMappingBatchDecisionV1.model_validate_json(
        store.read(receipt.decision_publication.artifact.artifact_id)
    )
    outcome = next(r for r in retained.roles if r.normalized_field == role)
    assert len(outcome.additional_decisions) == 1
    before = inventory(store.root)
    repeated = approve_mapping_batch(
        batch, artifacts=store, trust_roots=roots, private_key=MACHINE_KEY
    )
    assert not repeated.wrote and repeated.output_digest == receipt.output_digest
    assert inventory(store.root) == before
    extra = outcome.additional_decisions[0].approval
    affected = store.invalidate_dependency(extra.content_hash)
    assert receipt.decision_publication.artifact.artifact_id in affected


def test_sec_resolver_publishes_both_mixed_period_mappings(tmp_path):
    from test_automatic_source_mapping import source_case
    from test_automatic_mapping_security import security_source

    _, _, _, _, total, _ = lease_case(
        tmp_path / "base", kind="operating", security=True
    )
    historical = total.instant.replace(year=total.instant.year - 1)
    direct = total.model_copy(
        update={"concept": total.concept + "Current", "value": "33"}
    )
    single, store, roots, role, _, _ = lease_case(
        tmp_path / "mixed",
        kind="operating",
        security=True,
        change={"instant": historical},
        extra=(direct,),
    )
    request, authority, validated, _, mappings = source_case(tmp_path / "resolver")
    authority = replace(authority, artifacts=store, trust_roots=roots)
    validated = replace(validated, original=single.original, integrity=single.integrity)
    result = authority.resolver_for(request).resolve(validated)
    values = {}
    selected = [m for m in result.mappings if m.normalized_field == role]
    assert len(selected) == 2
    assert role not in result.missing_fields
    for mapping in selected:
        assert mappings[mapping.decision_id] == mapping
        for candidate in parsed_facts_to_candidates(
            single.original.report,
            source=security_source(single),
            issuer_id=single.original.source.cik,
            security_id=single.security_identity.security_id,
            normalized_field=role,
            mapping=mapping,
        ):
            assert candidate.instant not in values
            values[candidate.instant] = candidate.value
    assert values == {historical: Decimal("20"), total.instant: Decimal("33")}
    before = inventory(store.root)
    assert authority.resolver_for(request).resolve(validated) == result
    assert inventory(store.root) == before


def test_component_evaluation_uses_formal_decimal_context_and_security_binding(
    tmp_path,
):
    request, _, _, role, _, _ = lease_case(tmp_path, noncurrent=True)
    selection = select_lease_liability(request.original, role, security_id="SYNTH")
    assert selection.rules.security_id == "SYNTH"
    with localcontext() as context:
        context.prec = 1
        context.traps[Inexact] = True
        assert evaluate_period_rule(
            selection.rules, selection.rules.periods[0], selection.selected
        ) == Decimal("80")


def test_lease_selection_hashes_only_related_candidates_for_ordering(
    tmp_path, monkeypatch
):
    from fundamental_service import lease_liability_mapping as policy

    request, _, _, role, total, _ = lease_case(tmp_path, noncurrent=True)
    expected = select_lease_liability(request.original, role)
    digest = policy.sha256_digest
    observed = []

    def record(fact):
        observed.append(fact.concept)
        return digest(fact)

    monkeypatch.setattr(policy, "sha256_digest", record)
    assert select_lease_liability(request.original, role) == expected
    assert observed and set(observed) == {total.concept}
    assert expected.rules.parser_fact_digest == fact_semantic_digest(
        request.original.report
    )


@pytest.mark.parametrize("kind", ["finance", "operating"])
def test_lease_roles_share_report_identity_without_sharing_rule_decisions(
    tmp_path, monkeypatch, kind
):
    from fundamental_service import mapping_input_identity as identity
    from fundamental_service.standard_accounting_representations import (
        standard_accounting_representation,
    )

    request, _, _, _, _, _ = lease_case(tmp_path, kind=kind)
    roles = (
        f"current_{kind}_lease_liabilities",
        f"long_term_{kind}_lease_liabilities",
    )
    expected = tuple(select_lease_liability(request.original, role) for role in roles)
    semantic_digest = identity.fact_semantic_digest
    calls = []

    def observed(report):
        calls.append(report)
        return semantic_digest(report)

    monkeypatch.setattr(identity, "fact_semantic_digest", observed)
    for operation in range(2):
        digests = identity.MappingInputDigests()
        for role, selection in zip(roles, expected, strict=True):
            representation = standard_accounting_representation(
                request.original, role, input_digests=digests
            )
            assert representation is not None
            assert representation.select(request.original, None) == selection
        assert len(calls) == operation + 1


def test_lease_identity_eviction_and_changed_reports_preserve_full_selection(
    tmp_path,
):
    from fundamental_service.mapping_input_identity import MappingInputDigests

    request, _, _, role, _, _ = lease_case(tmp_path)
    unrelated = next(f for f in request.original.report.facts if not f.is_numeric)
    changed = request.original.model_copy(
        update={
            "report": request.original.report.model_copy(
                update={
                    "facts": tuple(
                        f.model_copy(update={"value": f.value + " changed"})
                        if f is unrelated
                        else f
                        for f in request.original.report.facts
                    )
                }
            )
        }
    )
    expected = [
        select_lease_liability(value, role) for value in (request.original, changed)
    ]
    assert expected[0].rules is not None and expected[1].rules is not None
    assert expected[0].rules.parser_fact_digest != expected[1].rules.parser_fact_digest
    for digests in (MappingInputDigests(), MappingInputDigests(max_bytes=0)):
        for original, selection in zip(
            (request.original, changed, request.original),
            (*expected, expected[0]),
            strict=True,
        ):
            assert (
                select_lease_liability(original, role, input_digests=digests)
                == selection
            )


def test_mapping_proposals_and_evaluation_use_their_existing_report_scope(
    tmp_path, monkeypatch
):
    from fundamental_service import lease_liability_mapping as leases
    from fundamental_service.automatic_mapping import (
        automatic_mapping_proposals,
        evaluate_automatic_mapping,
    )
    from fundamental_service.automatic_mapping_evidence import (
        AutomaticMappingEvidenceChecks,
    )

    request, store, _, role, _, _ = lease_case(tmp_path)
    contents = {
        ref.content_hash: store.read(ref.artifact_id) for ref in request.evidence_refs
    }
    expected = evaluate_automatic_mapping(request, contents=contents)
    proposals = automatic_mapping_proposals(
        role,
        mapping_version=request.proposal.mapping_version,
        original=request.original,
    )

    def unscoped(report):
        pytest.fail("lease selection must use the operation's report identities")

    monkeypatch.setattr(leases, "fact_semantic_digest", unscoped)
    checks = AutomaticMappingEvidenceChecks()
    assert (
        automatic_mapping_proposals(
            role,
            mapping_version=request.proposal.mapping_version,
            original=request.original,
            input_digests=checks.identities,
        )
        == proposals
    )
    for _ in range(2):
        assert (
            evaluate_automatic_mapping(
                request, contents=contents, evidence_checks=checks
            )
            == expected
        )
