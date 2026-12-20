from datetime import UTC, datetime, timedelta
from hashlib import sha256
from types import SimpleNamespace

import pytest
from fundamental_service.arelle_parser import ParsedXbrlFactV1
from fundamental_service.contracts import TraceV1
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.equity_award_evidence import (
    EQUITY_DILUTION_ARTIFACT_ROLE_V3,
    EquityDilutionEvidenceV3,
    EquityDilutionEvidenceV1,
    load_release_dilution_evidence,
    produce_equity_dilution_evidence_v3,
)
from fundamental_service.equity_dilution import (
    ConditionalAwardEvidenceV2,
    DilutionError,
    PerformanceStockAwardV1,
)
from fundamental_service.quote_sources import default_quote_providers
from fundamental_service.serialization import canonical_bytes, sha256_digest
from test_equity_award_evidence import _fixture, _manifest, _prepare


def _released_conditional_evidence(fixture):
    utc = UTC
    base = fixture.dilution
    instrument = base.inventory.instruments[0]
    quantity = instrument.quantity
    compensation = instrument.unrecognized_compensation
    source_hash = quantity.source.content_hash
    source_record = next(
        item
        for item in fixture.snapshot.source_records
        if item.content_hash == source_hash
    )
    parser_input_hash = source_record.parser_input_hash or source_hash
    occurrence_ids = (quantity.fact_id, compensation.fact_id)
    trace = TraceV1(
        source_refs=tuple(sorted({source_hash, parser_input_hash})),
        source_ids=occurrence_ids,
        as_of=datetime.combine(
            base.inventory.period_end, datetime.min.time(), tzinfo=utc
        ),
        available_at=quantity.available_at,
        captured_at=quantity.captured_at,
        description="Retained parser occurrence evidence for a resolved award.",
    )
    condition_text = "The award outcome was resolved by the valuation cutoff."
    conditional = ConditionalAwardEvidenceV2(
        instrument_id=instrument.instrument_id,
        issuer_id=base.inventory.issuer_id,
        security_id=base.inventory.security_id,
        currency=base.inventory.currency,
        as_of=base.inventory.period_end,
        valuation_cutoff=fixture.snapshot.valuation_timestamp,
        source_accession=quantity.source.accession_number,
        source_content_hash=source_hash,
        parser_input_hash=parser_input_hash,
        original_validation_artifact_id="original-validation:test",
        source_occurrence_ids=occurrence_ids,
        quantity=quantity,
        unrecognized_compensation=compensation,
        minimum_quantity=quantity.value,
        target_quantity=quantity.value,
        maximum_quantity=quantity.value,
        condition_text=condition_text,
        condition_evidence=trace,
        performance_period_end=base.inventory.period_end,
        determination_deadline=fixture.snapshot.valuation_timestamp - timedelta(days=1),
        resolved_quantity=quantity.value,
        resolved_at=fixture.snapshot.valuation_timestamp - timedelta(hours=1),
    )
    performance = PerformanceStockAwardV1(
        instrument_id=instrument.instrument_id,
        quantity=quantity,
        unrecognized_compensation=compensation,
        conditions_satisfied=True,
        condition_evidence=trace,
    )
    inventory = base.inventory.model_copy(
        update={
            "instruments": tuple(
                performance if item.instrument_id == instrument.instrument_id else item
                for item in base.inventory.instruments
            )
        }
    )
    base_evidence = EquityDilutionEvidenceV1(
        snapshot_manifest_digest=base.snapshot_manifest_digest,
        inventory=inventory,
        quote=base.quote,
        policy=base.policy,
    )
    parsed_facts = tuple(
        ParsedXbrlFactV1(
            concept=fact.concept,
            value=str(fact.value),
            context_id=fact.context.context_id,
            unit=fact.unit,
            decimals=None if fact.decimals is None else str(fact.decimals),
            entity_scheme="http://www.sec.gov/CIK",
            entity_identifier=fact.issuer_id,
            period_start=fact.period_start,
            period_end=fact.period_end,
            instant=fact.instant,
            dimensions=tuple(
                (dimension.name, dimension.member)
                for dimension in fact.context.dimensions
            ),
            is_numeric=True,
            scale=fact.scale,
            consolidation_scope=fact.context.consolidation_scope,
            security_scope=fact.security_scope or "unknown",
        )
        for fact in (quantity, compensation)
    ) + (
        ParsedXbrlFactV1(
            concept="us-gaap:ShareBasedCompensationArrangementByShareBasedPaymentAwardTerms",
            value=condition_text,
            context_id="award-terms",
        ),
    )
    occurrences = tuple(
        SimpleNamespace(
            fact_digest=sha256_digest(parsed_fact),
            concept=parsed_fact.concept,
            context_id=parsed_fact.context_id,
            document_name="primary.html",
            document_hash=source_hash,
            element_path=f"/html/body/fact[{index + 1}]",
            row_text=parsed_fact.value,
        )
        for index, parsed_fact in enumerate(parsed_facts)
    )
    report = SimpleNamespace(
        source_content_hash=parser_input_hash,
        statement_structure=SimpleNamespace(
            parser_input_hash=parser_input_hash, occurrences=occurrences
        ),
        facts=parsed_facts,
    )
    validation = SimpleNamespace(
        artifact_id="original-validation:test",
        original=SimpleNamespace(
            source=SimpleNamespace(
                accession_number=conditional.source_accession,
                content_hash=source_hash,
            ),
            report=report,
        ),
    )
    return (
        produce_equity_dilution_evidence_v3(
            base_evidence,
            conditional_awards=(conditional,),
            original_validations={conditional.source_accession: validation},
        ),
        validation,
    )


def _publish_v2(fixture, evidence):
    artifact_id = f"equity-dilution-v2:{evidence.digest}"
    fixture.artifacts.put_with_receipt(artifact_id, evidence)
    references = tuple(
        ref
        for ref in fixture.manifest.artifact_refs
        if ref.role != "equity-dilution-evidence-v1"
    ) + (
        ArtifactRefV1(
            artifact_id=artifact_id,
            role=EQUITY_DILUTION_ARTIFACT_ROLE_V3,
            media_type="application/json",
            content_hash=evidence.digest,
        ),
    )
    fixture.manifest = _manifest(fixture, references)
    return evidence


class _OriginalValidationReader:
    def __init__(self, validation):
        self.validation = validation

    def read_validation(self, artifact_id):
        if artifact_id != self.validation.artifact_id:
            raise ValueError("validation artifact identity mismatch")
        return self.validation


def _load_v2(fixture, originals):
    return load_release_dilution_evidence(
        fixture.manifest,
        snapshot=fixture.snapshot,
        artifacts=fixture.artifacts,
        released_facts=fixture.facts.list(),
        quote_providers=default_quote_providers(),
        source_use_policy=fixture.application.source_use_policy,
        originals=originals,
    )


def test_release_loader_preserves_conditional_evidence_and_checks_scope(tmp_path):
    fixture = _fixture(tmp_path)
    evidence, validation = _released_conditional_evidence(fixture)
    _publish_v2(fixture, evidence)
    originals = _OriginalValidationReader(validation)

    loaded = _load_v2(fixture, originals)

    assert isinstance(loaded, EquityDilutionEvidenceV3)
    assert loaded.digest == evidence.digest
    assert loaded.conditional_awards == evidence.conditional_awards
    prepared = _prepare(
        fixture, loaded, originals=_OriginalValidationReader(validation)
    )
    assert prepared.input is not None, (
        prepared.status,
        prepared.issue_codes,
        prepared.missing_evidence,
    )
    assert prepared.input.provenance.equity_dilution_evidence_digest == evidence.digest


def test_release_requires_original_validation_owner_for_conditional_awards(tmp_path):
    fixture = _fixture(tmp_path)
    evidence, _ = _released_conditional_evidence(fixture)
    _publish_v2(fixture, evidence)

    with pytest.raises(DilutionError) as error:
        _load_v2(fixture, originals=None)

    assert error.value.code == "DILUTION_CONDITIONAL_AWARD_VALIDATION_UNAVAILABLE"


@pytest.mark.parametrize("mutation", ["missing", "source_hash"])
def test_release_refuses_missing_or_substituted_conditional_evidence(
    tmp_path, mutation
):
    fixture = _fixture(tmp_path)
    evidence, validation = _released_conditional_evidence(fixture)
    _publish_v2(fixture, evidence)
    payload = evidence.model_dump(mode="json")
    if mutation == "missing":
        payload["conditional_awards"] = []
    else:
        payload["conditional_awards"][0]["source_content_hash"] = "f" * 64
    raw = canonical_bytes(payload)
    artifact_id = "mutated-conditional-award"
    fixture.artifacts.put_bytes_with_receipt(
        artifact_id, raw, media_type="application/json"
    )
    digest = sha256(raw).hexdigest()
    references = tuple(
        ref.model_copy(update={"artifact_id": artifact_id, "content_hash": digest})
        if ref.role == EQUITY_DILUTION_ARTIFACT_ROLE_V3
        else ref
        for ref in fixture.manifest.artifact_refs
    )
    fixture.manifest = _manifest(fixture, references)

    with pytest.raises(DilutionError):
        _load_v2(fixture, _OriginalValidationReader(validation))


def test_release_replays_parser_occurrences_instead_of_trusting_artifact_ids(tmp_path):
    fixture = _fixture(tmp_path)
    evidence, validation = _released_conditional_evidence(fixture)
    conditional = evidence.conditional_awards[0]
    fake_occurrence_ids = tuple(
        f"xbrl-occurrence-v1:{digit * 64}" for digit in ("f", "e", "d")
    )
    altered = conditional.model_copy(
        update={
            "source_occurrence_ids": fake_occurrence_ids,
            "condition_evidence": conditional.condition_evidence.model_copy(
                update={"source_ids": fake_occurrence_ids}
            ),
        }
    )
    substituted = evidence.model_copy(update={"conditional_awards": (altered,)})
    _publish_v2(fixture, substituted)

    with pytest.raises(DilutionError) as error:
        _load_v2(fixture, _OriginalValidationReader(validation))

    assert error.value.code == "DILUTION_CONDITIONAL_AWARD_OCCURRENCE_MISMATCH"


def test_release_refuses_condition_text_not_found_in_retained_parser_original(tmp_path):
    fixture = _fixture(tmp_path)
    evidence, validation = _released_conditional_evidence(fixture)
    conditional = evidence.conditional_awards[0]
    altered = conditional.model_copy(
        update={"condition_text": "A source statement that was not retained."}
    )
    substituted = evidence.model_copy(update={"conditional_awards": (altered,)})
    _publish_v2(fixture, substituted)

    with pytest.raises(DilutionError) as error:
        _load_v2(fixture, _OriginalValidationReader(validation))

    assert error.value.code == "DILUTION_CONDITIONAL_AWARD_OCCURRENCE_MISSING"
