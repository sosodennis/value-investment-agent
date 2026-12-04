import importlib.util
from copy import deepcopy
from pathlib import Path

import pytest

from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.statement_profiles import statement_executable_digest
from test_statement_equity import original_for, projection_for, prove, A, L, P, N, T, G

spec = importlib.util.spec_from_file_location(
    "equity_acceptance",
    Path(__file__).parents[1] / "scripts/verify_statement_equity.py",
)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def case(tmp_path):
    original = original_for(tmp_path)
    proof = prove(original)
    statement = project_annual_statements(
        projection_for(original, proof), executable_digest=statement_executable_digest()
    )
    expected = {
        "case_id": "one",
        "issuer_id": "0000000001",
        "accession_number": "0000000001-26-000001",
        "instant": "2025-12-31",
        "cutoff_at": "2026-03-01T00:00:00Z",
        "raw_content_hash": original.source.content_hash,
        "parser_input_hash": original.source.parser_input_hash,
        "facts": {},
    }
    for role, concept, amount in (
        ("assets", A, "100"),
        ("liabilities", L, "40"),
        ("parent_equity", P, "55"),
        ("permanent_nci", N, "3"),
        ("temporary_nci", T, "2"),
        ("grand_total", G, "100"),
    ):
        fact = next(fact for fact in original.report.facts if fact.concept == concept)
        expected["facts"][role] = {
            "disclosure_status": "reported_numeric",
            "concept_qname": concept,
            "concept_namespace": "http://fasb.org/us-gaap/2024",
            "instant": "2025-12-31",
            "context_id": fact.context_id,
            "unit_measure": "iso4217:USD",
            "decimals": "0",
            "value_usd": amount,
        }
    result = {
        "protocol": "annual-statement-preparation-result-v1",
        "response": {
            "statements": statement.model_dump(mode="json"),
            "data_release_manifest_digest": "1" * 64,
        },
    }
    return result, expected


def test_required_case_succeeds_against_independent_literal_amounts(tmp_path):
    result, expected = case(tmp_path)
    assert (
        verifier.verify_results({"one": result}, {"one": expected})["status"] == "pass"
    )


@pytest.mark.parametrize(
    "failure",
    [
        "mixed_error",
        "missing_case",
        "identity_swap",
        "missing_component",
        "wrong_amount",
    ],
)
def test_incomplete_or_misassigned_publications_cannot_hide_behind_success(
    tmp_path, failure
):
    result, expected = case(tmp_path)
    second = deepcopy(expected)
    second.update(case_id="two", issuer_id="0000000002")
    results = {"one": result, "two": deepcopy(result)}
    if failure == "mixed_error":
        results["two"] = {"error": "required input failed"}
    elif failure == "missing_case":
        del results["two"]
    elif failure == "missing_component":
        proof = results["one"]["response"]["statements"]["reconciliations"][0][
            "equity_evidence"
        ]
        proof["observations"] = [
            item for item in proof["observations"] if item["concept"] != T
        ]
    elif failure == "wrong_amount":
        results["one"]["response"]["statements"]["reconciliations"][0][
            "equity_evidence"
        ]["observations"][0]["value"] = "999"
    with pytest.raises((ValueError, KeyError)):
        verifier.verify_results(results, {"one": expected, "two": second})
