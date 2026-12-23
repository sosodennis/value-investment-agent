import json

from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

import fundamental_service.contracts as contracts
from fundamental_service.app import create_app
from fundamental_service.contracts import SecIngestionRequestV1
from fundamental_service.source_acquisition import SecAcquisitionUseCase
from fundamental_service.testsupport import auth_headers, make_internal_envelope
from test_source_acquisition import _sec_request


def _quarterly_parser_preparation_payload():
    return {
        "protocol": "sec-quarterly-parser-preparation-v1",
        "cik": "0000019871",
        "cutoff_at": "2026-12-19T06:06:00Z",
        "filing": {
            "accession_number": "0000019871-26-000025",
            "forms": ["10-Q"],
        },
        "source_selection_policy": "sec-pit-v1",
        "legal_use_profile": "sec-public-us-v1",
        "parser_version": "2.47.4",
        "validation_profile_id": "sec-efm-us-dqc-v31.0.3",
        "taxonomy_manifest_id": "sec-us-gaap-2026",
        "taxonomy_version": "us-gaap-2026",
        "policy_version": "sec-public-pit-v1",
        "parser_action_delivery": {
            "protocol": "sec-parser-action-delivery-request-v1",
            "delivery_revision": "a" * 40,
            "expected_build": {
                "protocol": "sec-parser-build-v1",
                "implementation_digest": "b" * 64,
                "runtime_digest": "c" * 64,
                "output_schema_digest": "d" * 64,
            },
        },
    }


def test_quarterly_parser_preparation_request_has_no_mapping_dependency():
    request_contract = getattr(contracts, "SecParserPreparationRequestV1", None)
    assert request_contract is not None, (
        "quarterly parser-preparation contract is not defined"
    )

    request = request_contract.model_validate_json(
        json.dumps(_quarterly_parser_preparation_payload())
    )

    assert request.filing.accession_number == "0000019871-26-000025"
    assert request.filing.forms == ("10-Q",)
    assert not hasattr(request, "mappings")
    assert request.parser_action_delivery.expected_build.runtime_digest == "c" * 64


@pytest.mark.parametrize(
    ("mappings", "error_message"),
    (
        ((), "at least 1 item"),
        (
            (
                {
                    "decision_id": "revenue-v1",
                    "mapping_version": "sec-us-gaap-v1",
                    "normalized_field": "revenue",
                },
            ),
            "each required field needs exactly one mapping",
        ),
    ),
)
def test_valuation_ingestion_still_rejects_empty_or_incomplete_mappings(
    mappings, error_message
):
    payload = _sec_request().model_dump(mode="python")
    payload["required_fields"] = ("revenue", "cash_and_equivalents")
    payload["mappings"] = mappings

    with pytest.raises(ValidationError, match=error_message):
        SecIngestionRequestV1.model_validate(payload)


def test_quarterly_parser_preparation_rejects_annual_filing_shape():
    request_contract = getattr(contracts, "SecParserPreparationRequestV1", None)
    assert request_contract is not None, (
        "quarterly parser-preparation contract is not defined"
    )
    payload = {
        "protocol": "sec-quarterly-parser-preparation-v1",
        "cik": "0000019871",
        "cutoff_at": "2026-12-19T06:06:00Z",
        "filing": {
            "accession_number": "0000019871-26-000004",
            "forms": ["10-K"],
        },
        "source_selection_policy": "sec-pit-v1",
        "legal_use_profile": "sec-public-us-v1",
        "parser_version": "2.47.4",
        "validation_profile_id": "sec-efm-us-dqc-v31.0.3",
        "taxonomy_manifest_id": "sec-us-gaap-2026",
        "taxonomy_version": "us-gaap-2026",
        "policy_version": "sec-public-pit-v1",
        "parser_action_delivery": {
            "protocol": "sec-parser-action-delivery-request-v1",
            "delivery_revision": "a" * 40,
            "expected_build": {
                "protocol": "sec-parser-build-v1",
                "implementation_digest": "b" * 64,
                "runtime_digest": "c" * 64,
                "output_schema_digest": "d" * 64,
            },
        },
    }

    with pytest.raises(ValidationError, match="one pinned 10-Q"):
        request_contract.model_validate_json(json.dumps(payload))


def test_parser_preparation_response_has_no_canonical_fact_or_mapping_authority():
    response_contract = getattr(contracts, "SecParserPreparationResponseV1", None)
    assert response_contract is not None
    assert "canonical_fact_ids" not in response_contract.model_fields
    assert "mapping_evidence_ref" not in response_contract.model_fields
    assert "mappings" not in response_contract.model_fields


def test_parser_preparation_route_accepts_request_without_mappings(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []
    roles = (
        "sec-parser-action-result-v2",
        "sec-parser-action-report-v1",
        "sec-parser-action-delivery-v2",
        "sec-parser-action-use-v2",
    )
    parser_action_refs = [
        {"artifact_id": f"{role}:{index + 1:064x}", "role": role}
        for index, role in enumerate(roles)
    ]

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return {
            "protocol": "sec-quarterly-parser-preparation-result-v1",
            "cik": request.cik,
            "accession_number": request.filing.accession_number,
            "form": request.filing.forms[0],
            "parser_action_refs": parser_action_refs,
        }

    monkeypatch.setattr(SecAcquisitionUseCase, "prepare_quarterly_parser", prepare)
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/parser-preparations",
        headers=auth_headers(),
        json=make_internal_envelope(_quarterly_parser_preparation_payload()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].filing.accession_number == "0000019871-26-000025"
    assert not hasattr(called[0], "mappings")
    response_roles = {
        item["role"] for item in response.json()["result"]["parser_action_refs"]
    }
    assert response_roles == set(roles)


@pytest.mark.parametrize(
    "mappings",
    (
        (),
        (
            {
                "decision_id": "revenue-v1",
                "mapping_version": "sec-us-gaap-v1",
                "normalized_field": "revenue",
            },
        ),
    ),
)
def test_ingestion_route_rejects_empty_or_incomplete_mappings_before_execution(
    monkeypatch, mappings
):
    use_case = object.__new__(SecAcquisitionUseCase)

    def execute(_self, *_args, **_kwargs):
        pytest.fail("mapping-invalid ingestion reached the execution owner")

    monkeypatch.setattr(SecAcquisitionUseCase, "execute", execute)
    payload = _sec_request().model_dump(mode="json")
    payload["required_fields"] = ["revenue", "cash_and_equivalents"]
    payload["mappings"] = mappings
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/ingestions",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
