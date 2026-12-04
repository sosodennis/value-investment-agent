"""The acceptance comparator must reject incomplete and misassigned success."""

import copy
import importlib
from pathlib import Path

import pytest

from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.statement_profiles import statement_executable_digest
from test_statement_cash import (
    cash_original,
    cash_projection,
    INCLUSIVE,
    BALANCE,
    CHANGE,
    FX,
    ACTIVITIES,
)
from test_statement_cash_refusals import make_note


@pytest.fixture
def verifier(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    return importlib.import_module("verify_statement_cash")


def case(tmp_path, *, inclusive=True, reported_fx=True):
    original = cash_original(tmp_path, inclusive=inclusive, reported_fx=reported_fx)
    if inclusive:
        original = make_note(original)
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    statement = project_annual_statements(
        cash_projection(original, proof),
        executable_digest=statement_executable_digest(),
    )
    fields = {}
    for role, concept, amount, index, instant in (
        ("operating_cash_flow", ACTIVITIES[0], "120", 0, None),
        ("investing_cash_flow", ACTIVITIES[1], "-30", 1, None),
        ("financing_cash_flow", ACTIVITIES[2], "-70", 2, None),
        ("effect_of_exchange_rates_on_cash", FX, "4", 3, None),
        (
            "net_change_in_cash",
            CHANGE,
            "24" if reported_fx else "20",
            4 if reported_fx else 3,
            None,
        ),
        (
            "cash_flow_beginning_balance",
            INCLUSIVE if inclusive else BALANCE,
            "100",
            5 if reported_fx else 4,
            "2024-12-31",
        ),
        (
            "cash_flow_ending_balance",
            INCLUSIVE if inclusive else BALANCE,
            "124" if reported_fx else "120",
            6 if reported_fx else 5,
            "2025-12-31",
        ),
    ):
        if role == "effect_of_exchange_rates_on_cash" and not reported_fx:
            fields[role] = {"status": "missing"}
            continue
        if role.endswith("_cash_flow"):
            scope = {
                "kind": "activity",
                "activity": role.removesuffix("_cash_flow"),
                "discontinued_operations": "including",
            }
        else:
            qualifier = (
                "not_specified"
                if role == "net_change_in_cash"
                else "including"
                if inclusive or role == "effect_of_exchange_rates_on_cash"
                else "excluding"
            )
            scope = {
                "kind": "cash_measure",
                "measure": "balance"
                if instant
                else "reported_change"
                if role == "net_change_in_cash"
                else "exchange_effect",
                "restricted_cash": "including",
                "disposal_group": qualifier,
                "discontinued_operations": qualifier,
            }
        fields[role] = {
            "status": "reported",
            "concept_qname": concept,
            "concept_namespace": "http://fasb.org/us-gaap/2024",
            "context_id": f"cash-context-{index}",
            "value_usd": amount,
            "decimals": "INF",
            "unit": "iso4217:USD",
            "dimensions": [],
            "instant": instant,
            "period_start": None if instant else "2025-01-01",
            "period_end": None if instant else "2025-12-31",
            "scope": scope,
        }
    checks = {
        "cash_categories_to_reported_change": {
            "status": "passed",
            "kind": "activities_with_fx" if reported_fx else "activities_only",
        },
        "reported_cash_change": {"status": "passed", "kind": "reported_cash_change"}
        if inclusive or not reported_fx
        else {"status": "unresolved"},
        "cash_rollforward_with_fx": {
            "status": "passed",
            "kind": "cash_rollforward_with_fx",
        }
        if inclusive and reported_fx
        else {"status": "unresolved"},
        "opening_cash_composition": {"status": "unresolved"},
        "closing_cash_composition": {"status": "unresolved"},
    }
    if inclusive:
        checks["closing_cash_composition"] = {
            "status": "passed",
            "kind": "closing_cash_composition",
            "components": [
                {
                    "status": "reported",
                    "concept_qname": concept,
                    "concept_namespace": "http://fasb.org/us-gaap/2024",
                    "context_id": f"probe-{concept}-{index}",
                    "value_usd": value,
                    "decimals": "INF",
                    "unit": "iso4217:USD",
                    "period_start": None,
                    "period_end": None,
                    "instant": "2025-12-31",
                    "scope": {
                        "kind": "cash_measure",
                        "measure": "balance",
                        "restricted_cash": "not_specified",
                        "disposal_group": "excluding",
                        "discontinued_operations": "excluding",
                    }
                    if index == 0
                    else {
                        "kind": "component",
                        "component": "restricted_cash_current"
                        if index == 1
                        else "restricted_cash_noncurrent",
                    },
                }
                for index, (concept, value) in enumerate(
                    (
                        ("us-gaap:CashAndCashEquivalentsAtCarryingValue", "100"),
                        ("us-gaap:RestrictedCashCurrent", "10"),
                        ("us-gaap:RestrictedCashNoncurrent", "14"),
                    )
                )
            ],
        }
    expected = {
        "case_id": "one",
        "issuer_id": "0000000001",
        "accession_number": "0000000001-26-000001",
        "cutoff_at": "2026-03-01T00:00:00Z",
        "original_sec_accepted_at": "2026-02-01T00:00:00Z",
        "raw_content_hash": original.source.content_hash,
        "parser_input_hash": original.source.parser_input_hash,
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "fields": fields,
        "checks": checks,
    }
    result = {
        "protocol": "annual-statement-preparation-result-v1",
        "response": {
            "statements": statement.model_dump(mode="json"),
            "data_release_manifest_digest": "1" * 64,
        },
    }
    return result, expected


@pytest.mark.parametrize(
    "inclusive,reported_fx", [(True, True), (False, False), (False, True)]
)
def test_numeric_missing_and_unresolved_scope_are_distinct_successes(
    tmp_path, verifier, inclusive, reported_fx
):
    result, expected = case(tmp_path, inclusive=inclusive, reported_fx=reported_fx)
    assert (
        verifier.verify_results({"one": result}, {"one": expected})["status"] == "pass"
    )


def test_composition_component_scope_is_required_even_when_its_amount_matches(
    tmp_path, verifier
):
    result, expected = case(tmp_path)
    proof = result["response"]["statements"]["cash_evidence"][0]
    witness = expected["checks"]["closing_cash_composition"]["components"][0]
    observation = next(
        item
        for item in proof["observations"]
        if item["concept"] == witness["concept_qname"]
    )
    verifier.compare_observation(observation, witness)
    observation["scope"]["restricted_cash"] = "including"
    with pytest.raises(ValueError, match="scope differs"):
        verifier.compare_observation(observation, witness)


@pytest.mark.parametrize(
    "failure",
    [
        "mixed_error",
        "error_with_protocol",
        "missing_case",
        "identity_swap",
        "missing_numeric",
        "missing_scope",
        "wrong_scope",
        "missing_check",
        "wrong_input",
        "wrong_unit",
        "wrong_context",
        "wrong_precision",
        "wrong_source",
        "wrong_namespace",
        "wrong_period",
        "missing_component",
        "duplicate_operand",
        "balanced_scope_tamper",
    ],
)
def test_false_success_cannot_pass_the_independent_comparator(
    tmp_path, verifier, failure
):
    result, expected = case(tmp_path)
    statement = result["response"]["statements"]
    cells = [
        cell
        for table in statement["tables"]
        if table["statement"] == "cash_flow"
        for row in table["rows"]
        for cell in row["cells"]
    ]
    cell = cells[0]
    proof = statement["cash_evidence"][0]
    checks = statement["reconciliations"]
    results, answers = {"one": result}, {"one": expected}
    if failure in {"mixed_error", "missing_case", "identity_swap"}:
        second = copy.deepcopy(expected)
        second["case_id"] = "two"
        answers["two"] = second
        if failure != "missing_case":
            results["two"] = (
                {"error": "failed"}
                if failure == "mixed_error"
                else copy.deepcopy(result)
            )
        if failure == "identity_swap":
            second["issuer_id"] = "0000000002"
    elif failure == "error_with_protocol":
        result["error"] = "failed"
    elif failure == "missing_numeric":
        cell.update(status="unavailable", missing={"status": "missing"})
    elif failure == "missing_scope":
        cell.pop("cash_scope")
    elif failure == "wrong_scope":
        cell["cash_scope"]["discontinued_operations"] = "excluding"
    elif failure == "missing_check":
        checks.remove(
            next(c for c in checks if c["check_id"] == "reported_cash_change")
        )
    elif failure == "wrong_input":
        next(c for c in checks if c["check_id"] == "reported_cash_change")[
            "input_fact_ids"
        ] = []
    elif failure == "wrong_unit":
        cell["fact"]["unit"] = "iso4217:EUR"
    elif failure == "wrong_context":
        cell["fact"]["context"]["context_id"] = "other"
    elif failure == "wrong_precision":
        cell["fact"]["decimals"] = -9
    elif failure == "wrong_source":
        proof["source"]["raw_content_hash"] = "a" * 64
    elif failure == "wrong_namespace":
        proof["observations"][0]["namespace"] = "https://foreign.example/taxonomy"
    elif failure == "wrong_period":
        cell["fact"]["period_start"] = "2025-02-01"
    elif failure == "missing_component":
        expected["checks"]["closing_cash_composition"]["components"].pop()
    elif failure == "duplicate_operand":
        proof["relations"][0]["operands"]["investing"] = proof["relations"][0][
            "operands"
        ]["operating"]
    else:
        for obs in proof["observations"]:
            if obs["scope"]["kind"] == "cash_measure":
                obs["scope"]["disposal_group"] = "excluding"
        for c in cells:
            if c.get("cash_scope", {}).get("kind") == "cash_measure":
                c["cash_scope"]["disposal_group"] = "excluding"
    with pytest.raises((ValueError, KeyError)):
        verifier.verify_results(results, answers)
