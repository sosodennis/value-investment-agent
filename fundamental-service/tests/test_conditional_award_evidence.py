from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fundamental_service.contracts import TraceV1
from fundamental_service.equity_dilution import (
    AWARD_FACT_FIELDS,
    ConditionalAwardConversionV2,
    ConditionalAwardEvidenceV2,
    DilutionError,
    compute_treasury_stock_dilution,
)
from test_equity_dilution import AVAILABLE, INSTANT, VALUATION, _inputs, _observation


def evidence(*, resolved=False, conversion=None, changes=None):
    quantity = _observation("performance-quantity", "120", "xbrli:shares").model_copy(
        update={"normalized_field": AWARD_FACT_FIELDS[0]}
    )
    compensation = _observation(
        "performance-compensation", "300", "iso4217:USD"
    ).model_copy(update={"normalized_field": AWARD_FACT_FIELDS[1]})
    fields = {
        "instrument_id": "performance-award-2030",
        "issuer_id": "0000789019",
        "security_id": quantity.security_id or "UNKNOWN",
        "currency": "USD",
        "as_of": INSTANT,
        "valuation_cutoff": VALUATION,
        "source_accession": quantity.source.accession_number,
        "source_content_hash": quantity.source.content_hash,
        "parser_input_hash": "a" * 64,
        "original_validation_artifact_id": "original-validation:test-only",
        "source_occurrence_ids": (quantity.fact_id, compensation.fact_id),
        "quantity": quantity,
        "unrecognized_compensation": compensation,
        "minimum_quantity": Decimal(0),
        "target_quantity": Decimal(150),
        "maximum_quantity": Decimal(195),
        "condition_text": "Performance goals determine the final award quantity.",
        "condition_evidence": TraceV1(
            source_refs=tuple(sorted({quantity.source.content_hash, "a" * 64})),
            source_ids=(quantity.fact_id, compensation.fact_id),
            as_of=datetime(2024, 6, 30, tzinfo=UTC),
            available_at=AVAILABLE,
            captured_at=AVAILABLE,
            description="Source-backed performance condition disclosure.",
        ),
        "performance_period_end": datetime(2027, 2, 28, tzinfo=UTC).date(),
        "determination_deadline": datetime(2027, 3, 15, tzinfo=UTC),
        "resolved_quantity": Decimal(120) if resolved else None,
        "resolved_at": datetime(2024, 7, 30, tzinfo=UTC) if resolved else None,
        "conversion": conversion,
    }
    fields.update(changes or {})
    return ConditionalAwardEvidenceV2(
        **fields,
    )


def test_future_unresolved_performance_award_is_typed_but_not_calculable():
    case = evidence()

    assert case.readiness == "unresolved"
    with pytest.raises(DilutionError) as error:
        case.to_performance_stock_award(
            issuer_id=case.issuer_id,
            security_id=case.security_id,
            currency=case.currency,
            period_end=case.as_of,
            valuation_cutoff=case.valuation_cutoff,
        )

    assert error.value.code == "DILUTION_PERFORMANCE_UNRESOLVED"


def test_cutoff_resolved_performance_uses_existing_treasury_stock_calculation():
    inventory, quote, policy = _inputs()
    resolved = evidence(
        resolved=True,
        changes={
            "performance_period_end": INSTANT,
            "determination_deadline": datetime(2024, 8, 15, tzinfo=UTC),
            "resolved_at": datetime(2024, 7, 30, tzinfo=UTC),
        },
    )
    award = resolved.to_performance_stock_award(
        issuer_id=resolved.issuer_id,
        security_id=resolved.security_id,
        currency=resolved.currency,
        period_end=resolved.as_of,
        valuation_cutoff=resolved.valuation_cutoff,
    )
    complete = inventory.model_copy(update={"instruments": (award,)})

    result = compute_treasury_stock_dilution(
        complete, quote, policy, valuation_timestamp=VALUATION
    )

    assert result.instruments[0].kind == "performance_stock_unit"
    assert result.instruments[0].quantity == Decimal(120)


def test_conditional_rsu_to_option_conversion_remains_refused():
    inventory, _, _ = _inputs()
    case = evidence(
        resolved=True,
        conversion=ConditionalAwardConversionV2(
            rule="rsu_to_options_on_employee_ownership_condition",
            condition_text="Employee has not met the applicable stock ownership requirement.",
            share_fraction=Decimal("0.5"),
            options_per_converted_rsu=Decimal(2),
            exercise_price_rule="closing_price_on_conversion_date",
            evidence=TraceV1(
                source_refs=tuple(
                    sorted(
                        {
                            inventory.coverage_evidence.source_refs[0],
                            "a" * 64,
                        }
                    )
                ),
                source_ids=tuple(
                    sorted(
                        (
                            _observation(
                                "performance-quantity", "120", "xbrli:shares"
                            ).fact_id,
                            _observation(
                                "performance-compensation", "300", "iso4217:USD"
                            ).fact_id,
                        )
                    )
                ),
                as_of=datetime(2024, 6, 30, tzinfo=UTC),
                available_at=AVAILABLE,
                captured_at=AVAILABLE,
                description="Conditional conversion term in the filed plan.",
            ),
        ),
        changes={
            "performance_period_end": INSTANT,
            "determination_deadline": datetime(2024, 8, 15, tzinfo=UTC),
            "resolved_at": datetime(2024, 7, 30, tzinfo=UTC),
        },
    )

    with pytest.raises(DilutionError) as error:
        case.to_performance_stock_award(
            issuer_id=case.issuer_id,
            security_id=case.security_id,
            currency=case.currency,
            period_end=case.as_of,
            valuation_cutoff=case.valuation_cutoff,
        )

    assert error.value.code == "DILUTION_CONDITIONAL_CONVERSION_UNSUPPORTED"


def test_conditional_conversion_rejects_unbound_source_occurrence():
    conversion = ConditionalAwardConversionV2(
        rule="rsu_to_options_on_employee_ownership_condition",
        condition_text="Employee has not met the applicable stock ownership requirement.",
        share_fraction=Decimal("0.5"),
        options_per_converted_rsu=Decimal(2),
        exercise_price_rule="closing_price_on_conversion_date",
        evidence=TraceV1(
            source_refs=("a" * 64,),
            source_ids=("unbound-conversion-row",),
            as_of=datetime(2024, 6, 30, tzinfo=UTC),
            available_at=AVAILABLE,
            captured_at=AVAILABLE,
            description="Conditional conversion term in the filed plan.",
        ),
    )

    with pytest.raises(ValueError, match="conversion evidence differs"):
        evidence(conversion=conversion)


def test_conditional_conversion_requires_source_occurrence_identity():
    with pytest.raises(ValueError, match="requires source evidence"):
        ConditionalAwardConversionV2(
            rule="rsu_to_options_on_employee_ownership_condition",
            condition_text="Employee has not met the applicable stock ownership requirement.",
            share_fraction=Decimal("0.5"),
            options_per_converted_rsu=Decimal(2),
            exercise_price_rule="closing_price_on_conversion_date",
            evidence=TraceV1(
                source_refs=("a" * 64,),
                as_of=datetime(2024, 6, 30, tzinfo=UTC),
                available_at=AVAILABLE,
                captured_at=AVAILABLE,
                description="Conditional conversion term in the filed plan.",
            ),
        )


def test_resolved_award_cannot_be_reused_for_another_valuation_scope():
    case = evidence(
        resolved=True,
        changes={
            "performance_period_end": INSTANT,
            "determination_deadline": datetime(2024, 8, 15, tzinfo=UTC),
            "resolved_at": datetime(2024, 7, 30, tzinfo=UTC),
        },
    )

    with pytest.raises(DilutionError) as error:
        case.to_performance_stock_award(
            issuer_id=case.issuer_id,
            security_id=case.security_id,
            currency=case.currency,
            period_end=case.as_of,
            valuation_cutoff=datetime(2025, 1, 7, tzinfo=UTC),
        )

    assert error.value.code == "DILUTION_CONDITIONAL_AWARD_SCOPE_MISMATCH"


@pytest.mark.parametrize(
    "changes",
    (
        {"source_accession": "0000000000-00-000000"},
        {"source_content_hash": "b" * 64},
        {"as_of": datetime(2024, 6, 29, tzinfo=UTC).date()},
    ),
)
def test_award_evidence_rejects_source_substitution_or_wrong_instant(changes):
    with pytest.raises(ValueError):
        evidence(changes=changes)


@pytest.mark.parametrize(
    "fault", ["context", "period", "issuer", "compensation_source"]
)
def test_award_evidence_rejects_context_period_and_fact_source_drift(fault):
    quantity = _observation("performance-quantity", "120", "xbrli:shares")
    compensation = _observation("performance-compensation", "300", "iso4217:USD")
    if fault == "context":
        quantity = quantity.model_copy(
            update={
                "context": quantity.context.model_copy(
                    update={"instant": datetime(2024, 6, 29, tzinfo=UTC).date()}
                )
            }
        )
    elif fault == "period":
        quantity = quantity.model_copy(
            update={"period_end": datetime(2024, 6, 29, tzinfo=UTC).date()}
        )
    elif fault == "issuer":
        quantity = quantity.model_copy(update={"issuer_id": "0000000001"})
    else:
        compensation = compensation.model_copy(
            update={
                "source": compensation.source.model_copy(
                    update={"content_hash": "b" * 64}
                )
            }
        )

    with pytest.raises(ValueError):
        evidence(
            changes={"quantity": quantity, "unrecognized_compensation": compensation}
        )


def test_award_evidence_rejects_duplicate_occurrences_and_wrong_fact_unit():
    with pytest.raises(ValueError):
        evidence(changes={"source_occurrence_ids": ("ix-quantity-1", "ix-quantity-1")})
    with pytest.raises(ValueError):
        evidence(
            changes={
                "quantity": _observation(
                    "performance-quantity-invalid", "120", "iso4217:USD"
                )
            }
        )


def test_award_evidence_requires_occurrence_and_parser_source_bindings():
    with pytest.raises(ValueError):
        evidence(changes={"source_occurrence_ids": ("different-1", "different-2")})
    with pytest.raises(ValueError):
        evidence(changes={"parser_input_hash": "b" * 64})


def test_award_evidence_rejects_sources_unavailable_at_valuation_cutoff():
    quantity = _observation("performance-quantity", "120", "xbrli:shares")
    future_source = quantity.source.model_copy(
        update={"available_at": datetime(2025, 1, 1, tzinfo=UTC)}
    )
    future_fact = quantity.model_copy(
        update={"source": future_source, "available_at": future_source.available_at}
    )
    with pytest.raises(ValueError):
        evidence(changes={"quantity": future_fact})


def test_award_evidence_rejects_condition_trace_for_a_different_measurement_instant():
    case = evidence()
    mismatched = case.condition_evidence.model_copy(
        update={"as_of": datetime(2024, 6, 29, tzinfo=UTC)}
    )
    with pytest.raises(ValueError):
        evidence(changes={"condition_evidence": mismatched})
