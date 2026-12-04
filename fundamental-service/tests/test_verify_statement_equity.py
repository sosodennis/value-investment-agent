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


@pytest.mark.parametrize(
    "failure",
    [
        "missing_total",
        "unresolved_total",
        "error_total",
        "missing_corroboration",
        "wrong_period",
    ],
)
def test_every_required_balance_check_must_be_present_and_successful(tmp_path, failure):
    result, expected = case(tmp_path)
    checks = result["response"]["statements"]["reconciliations"]
    control = next(
        check
        for check in checks
        if check["check_id"] == "assets_reported_liabilities_and_equity"
    )
    if failure == "missing_total":
        checks.remove(control)
    elif failure == "unresolved_total":
        control.update(
            status="unresolved",
            issue_codes=["STATEMENT_RECONCILIATION_PRECISION_UNAVAILABLE"],
        )
    elif failure == "error_total":
        control["severity"] = "error"
    elif failure == "wrong_period":
        control["period_id"] = "f" * 64
    else:
        proof = checks[0]["equity_evidence"]
        proof["corroborations"].append({"check_id": "required_subtotal", "terms": []})
    with pytest.raises(ValueError):
        verifier.verify_results({"one": result}, {"one": expected})


@pytest.mark.parametrize("mutation", [None, "missing_witness", "wrong_value"])
def test_explicit_zero_caption_is_a_required_independent_source_witness(
    tmp_path, mutation
):
    result, expected = case(tmp_path)
    proof = result["response"]["statements"]["reconciliations"][0]["equity_evidence"]
    witness = deepcopy(proof["observations"][0])
    witness.update(
        concept="us-gaap:CommitmentsAndContingencies",
        value="0",
        observation_digest="a" * 64,
    )
    proof["observations"].append(witness)
    proof["reported_zero_disclosures"] = [witness["observation_digest"]]
    expected["facts"]["commitments_disclosure"] = {
        **expected["facts"]["assets"],
        "concept_qname": witness["concept"],
        "context_id": witness["context_id"],
        "value_usd": "0",
        "disclosure_status": "reported_numeric_zero_from_original_fixed_zero_transform",
    }
    if mutation == "missing_witness":
        del proof["reported_zero_disclosures"]
    elif mutation == "wrong_value":
        witness["value"] = "1"
    for check in result["response"]["statements"]["reconciliations"]:
        if check["statement"] == "balance_sheet":
            check["equity_evidence"] = proof
    if mutation is None:
        assert (
            "commitments_disclosure"
            in verifier.verify_case(result, expected)["checked_roles"]
        )
    else:
        with pytest.raises(ValueError):
            verifier.verify_case(result, expected)
