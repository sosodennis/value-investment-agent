from __future__ import annotations

import importlib.util
from copy import deepcopy
from pathlib import Path

import pytest

path = (
    Path(__file__).resolve().parents[2]
    / "fundamental-service/scripts/verify_automatic_admission.py"
)
spec = importlib.util.spec_from_file_location("automatic_admission_oracle", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def case(identity, issuer):
    scope = {
        "issuer_id": issuer,
        "currency": "USD",
        "unit": "iso4217:USD",
        "consolidation_scope": "consolidated",
    }
    expected = {
        "case_id": identity,
        "issuer_id": issuer,
        "accession_number": identity,
        "cutoff_at": "2025-03-01T00:00:00Z",
        "raw_content_hash": "a" * 64,
        "parser_input_hash": "b" * 64,
        "operating_margin": "0.25",
        "required_inputs": [],
    }
    rows = []
    for role, concept, amount in (
        ("revenue", "us-gaap:Revenues", "100"),
        ("operating_income", "us-gaap:OperatingIncomeLoss", "25"),
    ):
        witness = {
            "role": role,
            "concept": concept,
            "context_id": "current",
            "period_start": "2024-01-01",
            "period_end": "2024-12-31",
            "unit": "iso4217:USD",
            "dimensions": [],
            "consolidation_scope": "consolidated",
            "value": amount,
        }
        expected["required_inputs"].append(witness)
        fact = {
            "issuer_id": issuer,
            "accession_number": identity,
            "source": {"accession_number": identity, "content_hash": "a" * 64},
            "concept": concept,
            "context": {
                "context_id": "current",
                "dimensions": [],
                "consolidation_scope": "consolidated",
            },
            "period_start": "2024-01-01",
            "period_end": "2024-12-31",
            "unit": "iso4217:USD",
            "value": amount,
            "fact_id": identity + role,
        }
        rows.append(
            {
                "definition": {"row_id": role},
                "cells": [
                    {
                        "status": "reported",
                        "fact": fact,
                        "mapping_evidence_refs": [
                            {"role": "sec-parser-input-v1", "content_hash": "b" * 64}
                        ],
                    }
                ],
            }
        )
    by_role = {row["definition"]["row_id"]: row for row in rows}
    tables = [
        {
            "statement": statement,
            "rows": [
                by_role.get(
                    role,
                    {
                        "definition": {"row_id": role},
                        "cells": [{"status": "unavailable"}],
                    },
                )
                for role in roles
            ],
        }
        for statement, roles in module.EXPECTED_ROWS.items()
    ]
    columns = [{"period": {"period_start": "2024-01-01", "period_end": "2024-12-31"}}]
    statement = {
        "scope": scope,
        "cutoff_at": expected["cutoff_at"],
        "source_outcomes": [{"kind": "available", "accession_number": identity}],
        "statement_id": identity + "statement",
        "quality_status": "provisional",
        "tables": [{**table, "columns": columns} for table in tables],
    }
    result = {
        "protocol": "annual-statement-preparation-result-v1",
        "response": {
            "data_release_manifest_digest": identity + "manifest",
            "statements": statement,
        },
    }
    health = {
        "contract_version": "fundamental.health-metrics.v1",
        "binding": {
            "manifest_digest": identity + "manifest",
            "source_result_digest": identity + "statement",
            "scope": scope,
        },
        "periods": [
            {"period_id": "current", "start": "2024-01-01", "end": "2024-12-31"}
        ],
        "metrics": [
            {
                "metric_id": "operating_margin",
                "period_id": "current",
                "status": "available",
                "expression": "operating_income / revenue",
                "value": "0.25",
            }
        ],
        "result_id": identity + "health",
    }
    return (result, health), expected


def test_required_error_cannot_be_hidden_by_another_success():
    first, first_expected = case("first", "1")
    second, second_expected = case("second", "2")
    oracle = {"cases": [first_expected, second_expected]}
    assert (
        module.verify_results({"first": first, "second": second}, oracle, ())["status"]
        == "pass"
    )
    with pytest.raises(ValueError, match="missing or an error"):
        module.verify_results(
            {"first": first, "second": ({"error": "source_failure"}, second[1])},
            oracle,
            (),
        )


def test_same_count_misassigned_results_and_missing_required_inputs_refuse():
    first, first_expected = case("first", "1")
    second, second_expected = case("second", "2")
    oracle = {"cases": [first_expected, second_expected]}
    with pytest.raises(ValueError, match="issuer"):
        module.verify_results({"first": second, "second": first}, oracle, ())
    broken = deepcopy(second)
    broken[0]["response"]["statements"]["tables"][0]["rows"][0]["cells"][0] = {
        "status": "unavailable"
    }
    with pytest.raises(ValueError, match="required operating input"):
        module.verify_results({"first": first, "second": broken}, oracle, ())


def test_equal_values_from_another_disclosure_do_not_match_required_original():
    actual, expected = case("first", "1")
    changed = deepcopy(actual)
    changed[0]["response"]["statements"]["tables"][0]["rows"][0]["cells"][0]["fact"][
        "source"
    ]["content_hash"] = "c" * 64
    with pytest.raises(ValueError, match="original identity"):
        module.verify_results({"first": changed}, {"cases": [expected]}, ())


def test_same_row_count_with_wrong_table_or_duplicate_identity_refuses():
    actual, expected = case("first", "1")
    tables = actual[0]["response"]["statements"]["tables"]
    tables[0]["rows"][-1], tables[1]["rows"][-1] = (
        tables[1]["rows"][-1],
        tables[0]["rows"][-1],
    )
    with pytest.raises(ValueError, match="row identities"):
        module.verify_results({"first": actual}, {"cases": [expected]}, ())
