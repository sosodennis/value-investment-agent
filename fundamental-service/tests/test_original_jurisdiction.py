"""Synthetic boundary cases; real-source acceptance is recorded separately."""

from datetime import date

import pytest
from fundamental_service.capabilities.source.source_evidence import SourceArtifactV1
from fundamental_service.issuer_classification import (
    IssuerClassificationEvidenceV2,
    IssuerJurisdictionOccurrenceV1,
    IssuerJurisdictionSourceV1,
    classify_original_jurisdiction,
    reproduce_issuer_classification,
)
from fundamental_service.sec_classification_source import (
    SecSubmissionClassificationProvider,
)
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from pydantic import ValidationError
from test_issuer_classification import (
    ACCEPTED,
    ACCESSION,
    CAPTURED,
    CIK,
    request,
    sec_submission,
)


def occurrence(**changes):
    return IssuerJurisdictionOccurrenceV1.model_validate(
        {
            "concept_namespace": "http://xbrl.sec.gov/dei/2024",
            "concept_local_name": "EntityIncorporationStateCountryCode",
            "context_id": "annual-context",
            "entity_scheme": "http://www.sec.gov/CIK",
            "entity_identifier": CIK,
            "period_start": date(2023, 10, 1),
            "period_end": date(2024, 9, 28),
            "instant": None,
            "dimensions": (),
            "dimension_namespaces": (),
            "has_non_dimensional_content": False,
            "is_numeric": False,
            "unit": None,
            "is_nil": False,
            "is_valid": True,
            "value": "DE",
            "raw_lexical": "Delaware",
            "format_lexical": "ixt-sec:stateprovnameen",
            "format_namespace": "http://www.sec.gov/inlineXBRL/transformation/2015-08-31",
            "format_local_name": "stateprovnameen",
            "document_name": "original.htm",
            "document_sha256": "a" * 64,
            "element_path": "/html/body/ix:nonNumeric[1]",
            "element_id": None,
            "fact_digest": "b" * 64,
            **changes,
        }
    )


def source(*observations, **changes):
    return IssuerJurisdictionSourceV1.model_validate(
        {
            "issuer_id": CIK,
            "accession_number": ACCESSION,
            "form": "10-K",
            "report_period_start": date(2023, 10, 1),
            "report_period_end": date(2024, 9, 28),
            "accepted_at": ACCEPTED,
            "available_at": ACCEPTED,
            "captured_at": CAPTURED,
            "artifacts": (
                SourceArtifactV1(
                    source_id="sec-parser-member",
                    uri="https://www.sec.gov/Archives/original.htm",
                    source_version="same-original-header-dei-v1",
                    terms_reference="https://www.sec.gov/os/accessing-edgar-data",
                    content_sha256="a" * 64,
                    captured_at=CAPTURED,
                ),
            ),
            "parser_version": "2.47.4",
            "parser_input_sha256": "a" * 64,
            "parser_report_digest": "c" * 64,
            "validation_profile_digest": "d" * 64,
            "parser_execution_evidence": ("synthetic-domain-input",),
            "occurrences": observations,
            **changes,
        }
    )


def classify(*observations, state=None, **source_changes):
    header = reproduce_issuer_classification(
        SecSubmissionClassificationProvider(),
        request=request(),
        sources=(sec_submission(state=state),),
    )
    return classify_original_jurisdiction(
        header=header, source=source(*observations, **source_changes)
    )


@pytest.mark.parametrize("state", (None, "DE"))
def test_same_original_dei_supplies_jurisdiction_and_retains_header_sic(state):
    result = classify(occurrence(), state=state)
    assert result.status == "matched"
    assert result.issue_codes == ()
    assert result.protocol == "issuer-classification-v2"
    values = {item.role: item.value for item in result.observation.attributes}
    assert values == {"incorporation_jurisdiction": "DE", "industry_code": "3571"}
    assert result.jurisdiction_source.occurrences == (occurrence(),)
    assert (
        IssuerClassificationEvidenceV2.model_validate_json(canonical_bytes(result))
        == result
    )


def test_absent_dei_preserves_header_success_and_missing_both_refuses():
    assert classify(state="CA").status == "matched"
    assert classify().issue_codes == ("ISSUER_CLASSIFICATION_JURISDICTION_MISSING",)


def test_header_and_dei_conflict_is_a_refusal():
    result = classify(occurrence(), state="CA")
    assert result.issue_codes == ("ISSUER_CLASSIFICATION_JURISDICTION_CONFLICT",)
    assert (
        next(
            x.value
            for x in result.header.observation.attributes
            if x.role == "incorporation_jurisdiction"
        )
        == "CA"
    )
    assert result.jurisdiction_source.occurrences[0].value == "DE"


def test_all_distinct_occurrences_are_retained_including_equal_duplicates():
    second = occurrence(element_path="/html/body/ix:nonNumeric[2]")
    result = classify(occurrence(), second)
    assert result.status == "matched"
    assert len(result.jurisdiction_source.occurrences) == 2
    changed = second.model_copy(update={"value": "CA", "raw_lexical": "California"})
    assert classify(occurrence(), changed).issue_codes == (
        "ISSUER_CLASSIFICATION_JURISDICTION_AMBIGUOUS",
        "ISSUER_CLASSIFICATION_JURISDICTION_MISSING",
    )
    with pytest.raises(ValidationError, match="ordered and distinct"):
        classify(occurrence(), occurrence())


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"entity_identifier": "9999999999"}, "DEI_ISSUER_MISMATCH"),
        ({"entity_scheme": "https://issuer.example"}, "DEI_ISSUER_MISMATCH"),
        ({"period_end": date(2023, 9, 28)}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"period_start": None}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"period_start": date(2024, 1, 1)}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"instant": date(2024, 9, 28)}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"dimensions": (("axis", "member"),)}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"has_non_dimensional_content": True}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"unit": "xbrli:pure"}, "DEI_CONTEXT_UNSUPPORTED"),
        ({"is_numeric": True}, "DEI_CONTEXT_UNSUPPORTED"),
        (
            {"concept_namespace": "https://issuer.example/dei/2024"},
            "DEI_NAMESPACE_UNSUPPORTED",
        ),
        ({"is_nil": True}, "DEI_VALUE_INVALID"),
        ({"is_valid": False}, "DEI_VALUE_INVALID"),
        (
            {"format_namespace": "https://issuer.example/transform"},
            "DEI_TRANSFORM_UNSUPPORTED",
        ),
        ({"format_local_name": "countrynameen"}, "DEI_TRANSFORM_UNSUPPORTED"),
        ({"value": "Delaware"}, "DEI_VALUE_UNSUPPORTED"),
    ],
)
def test_unusable_occurrence_cannot_be_hidden_by_a_valid_header(changes, code):
    result = classify(occurrence(**changes), state="DE")
    assert result.status == "refused"
    assert result.issue_codes == ("ISSUER_CLASSIFICATION_" + code,)
    assert len(result.jurisdiction_source.occurrences) == 1


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"issuer_id": "9999999999"}, "ISSUER_MISMATCH"),
        ({"accession_number": "0000320193-24-000124"}, "ACCESSION_MISMATCH"),
        ({"report_period_end": date(2023, 9, 28)}, "PERIOD_MISMATCH"),
        ({"form": "10-K/A"}, "AMENDMENT_UNSUPPORTED"),
        ({"available_at": CAPTURED}, "NOT_AVAILABLE"),
    ],
)
def test_original_scope_and_availability_are_required(changes, code):
    assert (
        "ISSUER_CLASSIFICATION_" + code in classify(occurrence(), **changes).issue_codes
    )


def test_replay_compares_source_observations_after_rehashed_claim_changes():
    result = classify(occurrence())
    changed_source = source(occurrence(raw_lexical="  Delaware  "))
    with pytest.raises(SnapshotError, match="differs from retained"):
        classify_original_jurisdiction(
            header=result.header, source=changed_source, expected=result
        )
    payload = result.model_dump()
    payload["status"] = "refused"
    payload["output_digest"] = sha256_digest(
        {k: v for k, v in payload.items() if k != "output_digest"}
    )
    with pytest.raises(ValidationError, match="source decision"):
        IssuerClassificationEvidenceV2.model_validate(payload)
