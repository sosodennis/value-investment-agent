from __future__ import annotations

import importlib.util
import hashlib
import json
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


def direct_case():
    actual, expected = case("first", "1")
    result, health = actual
    required = expected["required_inputs"]
    for witness in required:
        witness.update(namespace="http://fasb.org/us-gaap/2024", decimals="0")
    expected["direct_source_inputs"] = [
        {
            **required[0],
            "role": "costs_and_expenses",
            "concept": "us-gaap:CostsAndExpenses",
            "value": "75",
        }
    ]
    expected["expected_unavailable"] = [
        {
            "role": "gross_profit",
            "period_start": "2024-01-01",
            "period_end": "2024-12-31",
            "permitted_missing_statuses": ["missing"],
        }
    ]
    facts = [
        {
            "concept": w["concept"],
            "context_id": w["context_id"],
            "period_start": w["period_start"],
            "period_end": w["period_end"],
            "namespace_uri": w["namespace"],
            "unit": w["unit"],
            "dimensions": [],
            "decimals": "0",
            "entity_identifier": "1",
            "entity_scheme": "http://www.sec.gov/CIK",
            "instant": None,
            "consolidation_scope": "consolidated",
            "value": w["value"],
        }
        for w in [*required, *expected["direct_source_inputs"]]
    ]

    def digest(value):
        return hashlib.sha256(
            json.dumps(
                value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode()
        ).hexdigest()

    original = {
        "status": "matched",
        "decision_at": expected["cutoff_at"],
        "source": {
            "cik": "1",
            "accession_number": "first",
            "content_hash": "a" * 64,
            "parser_input_hash": "b" * 64,
        },
        "report": {"source_content_hash": "b" * 64, "facts": facts},
    }
    structure = {
        "occurrences": [],
        "surface_evidence": {"rows": []},
        "relationships": [],
    }
    original["report"].update(
        filing_path="/source/issuer.htm", statement_structure=structure
    )
    for witness, fact, index in zip(
        [*required, *expected["direct_source_inputs"]], facts, (0, 2, 1), strict=True
    ):
        witness.update(table_index=0, row_index=index)
        structure["occurrences"].append(
            {
                "fact_digest": digest(fact),
                "concept": fact["concept"],
                "context_id": fact["context_id"],
                "hidden": False,
                "table_index": 0,
                "row_index": index,
                "document_hash": "b" * 64,
                "document_name": "issuer.htm",
                "table_path": "/income",
                "row_path": f"/income/{index}",
            }
        )
        structure["surface_evidence"]["rows"].append(
            {
                "document_name": "issuer.htm",
                "table_path": "/income",
                "row_path": f"/income/{index}",
                "cells": [
                    {
                        "fact_digests": [digest(fact)],
                        "nil_fact_digests": [],
                        "hidden": False,
                        "nested_table": False,
                    }
                ],
            }
        )
    for concept, weight in (
        ("us-gaap:Revenues", "1"),
        ("us-gaap:CostsAndExpenses", "-1"),
    ):
        structure["relationships"].append(
            {
                "role_uri": "primary",
                "arcrole": "http://www.xbrl.org/2003/arcrole/summation-item",
                "from_concept": "us-gaap:OperatingIncomeLoss",
                "from_namespace": "http://fasb.org/us-gaap/2024",
                "to_concept": concept,
                "to_namespace": "http://fasb.org/us-gaap/2024",
                "weight": weight,
                "target_role": None,
            }
        )
    primary = {
        "raw_content_hash": "a" * 64,
        "parser_input_hash": "b" * 64,
        "rows": [
            {
                "row_id": witness["role"],
                "category": "selected",
                "role_uri": "primary",
                "selected_observation_digests": [digest(fact)],
            }
            for witness, fact in zip(required, facts, strict=False)
        ],
    }
    statement = result["response"]["statements"]
    for table in statement["tables"]:
        table["columns"][0]["period_id"] = "current"
        for row in table["rows"]:
            cell = row["cells"][0]
            if cell["status"] == "reported":
                cell["mapping_evidence_refs"].extend(
                    [
                        {
                            "role": "sec-original-issuer-evidence-v1",
                            "content_hash": digest(original),
                        },
                        {
                            "role": "primary-statement-scope-v1",
                            "content_hash": digest(primary),
                        },
                    ]
                )
            else:
                cell.update(missing={"status": "missing"}, issue_codes=["NOT_REPORTED"])
    statement["reconciliations"] = [
        {
            "period_id": "current",
            "check_id": name,
            "statement": "balance_sheet" if name.startswith("assets_") else "cash_flow",
        }
        for name in (
            "assets_liabilities_equity",
            "assets_reported_liabilities_and_equity",
            "cash_categories_to_reported_change",
            "reported_cash_change",
            "cash_rollforward_with_fx",
            "opening_cash_composition",
            "closing_cash_composition",
        )
    ]
    statement["cash_evidence"] = [{"status": "refused"}]
    primary["cash_evidence"] = [{"status": "refused"}]
    primary_digest = hashlib.sha256(
        json.dumps(
            primary, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()
    for row in statement["tables"][0]["rows"]:
        for cell in row["cells"]:
            for ref in cell.get("mapping_evidence_refs", []):
                if ref["role"] == "primary-statement-scope-v1":
                    ref["content_hash"] = primary_digest
    statement["valuation_eligibility"] = "not_evaluated"
    return actual, expected, {"original": original, "primary_scope": primary}


def test_direct_comparator_requires_source_numeric_inputs_and_expected_missing_separately():
    actual, expected, source = direct_case()
    report = module.verify_results(
        {"first": actual}, {"cases": [expected]}, (), {"first": source}
    )
    assert len(report["direct_source_checks"]["first"]["source_inputs"]) == 3
    with pytest.raises(ValueError, match="source evidence identities"):
        module.verify_results({"first": actual}, {"cases": [expected]}, ())
    missing_input = deepcopy(expected)
    missing_input["direct_source_inputs"] = []
    with pytest.raises(ValueError, match="source evidence identities"):
        module.verify_results(
            {"first": actual}, {"cases": [missing_input]}, (), {"first": source}
        )
    source["original"]["report"]["facts"][-1]["value"] = "76"
    with pytest.raises(ValueError, match="not bound"):
        module.verify_results(
            {"first": actual}, {"cases": [expected]}, (), {"first": source}
        )


@pytest.mark.parametrize(
    "mutation",
    ("checks", "scope", "invented_gross", "selection", "namespace", "precision"),
)
def test_direct_comparator_rejects_missing_checks_scope_and_invented_outputs(mutation):
    actual, expected, source = direct_case()
    statement = actual[0]["response"]["statements"]
    if mutation == "checks":
        statement["reconciliations"].pop()
    elif mutation == "scope":
        statement["scope"]["consolidation_scope"] = "segment"
    elif mutation == "invented_gross":
        statement["tables"][0]["rows"][2]["cells"][0] = {"status": "reported"}
    elif mutation == "selection":
        source["primary_scope"]["rows"][0]["selected_observation_digests"] = []
    else:
        source["original"]["report"]["facts"][0][
            "namespace_uri" if mutation == "namespace" else "decimals"
        ] = "invalid"
    with pytest.raises((ValueError, KeyError)):
        module.verify_results(
            {"first": actual}, {"cases": [expected]}, (), {"first": source}
        )


@pytest.mark.parametrize(
    "mutation",
    (
        "gross_only",
        "hidden_costs",
        "note_costs",
        "duplicate_edge",
        "wrong_statement",
        "unrelated_refs",
    ),
)
def test_direct_comparator_cannot_count_another_representation_as_the_holdout(mutation):
    actual, expected, source = direct_case()
    statements = actual[0]["response"]["statements"]
    structure = source["original"]["report"]["statement_structure"]
    if mutation == "gross_only":
        structure["relationships"][0]["to_concept"] = "us-gaap:GrossProfit"
    elif mutation == "hidden_costs":
        structure["occurrences"][-1]["hidden"] = True
    elif mutation == "note_costs":
        structure["occurrences"][-1]["table_path"] = "/notes"
        structure["surface_evidence"]["rows"][-1]["table_path"] = "/notes"
    elif mutation == "duplicate_edge":
        structure["relationships"].append(deepcopy(structure["relationships"][0]))
    elif mutation == "wrong_statement":
        for check in statements["reconciliations"]:
            check["statement"] = "income_statement"
    elif mutation == "unrelated_refs":
        statements["tables"][1]["rows"][0]["cells"][0]["mapping_evidence_refs"] = (
            deepcopy(
                statements["tables"][0]["rows"][0]["cells"][0]["mapping_evidence_refs"]
            )
        )
        for row in statements["tables"][0]["rows"]:
            for cell in row["cells"]:
                cell["mapping_evidence_refs"] = []
    if mutation != "unrelated_refs":
        digest = hashlib.sha256(
            json.dumps(
                source["original"],
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode()
        ).hexdigest()
        for row in statements["tables"][0]["rows"]:
            for cell in row["cells"]:
                for ref in cell.get("mapping_evidence_refs", []):
                    if ref["role"] == "sec-original-issuer-evidence-v1":
                        ref["content_hash"] = digest
    with pytest.raises(ValueError):
        module.verify_results(
            {"first": actual}, {"cases": [expected]}, (), {"first": source}
        )


def test_direct_comparator_uses_exact_occurrence_when_report_repeats_identical_facts():
    actual, expected, source = direct_case()
    report = source["original"]["report"]
    report["facts"].extend(deepcopy(report["facts"][:2]))
    digest = hashlib.sha256(
        json.dumps(
            source["original"],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    for row in actual[0]["response"]["statements"]["tables"][0]["rows"]:
        for cell in row["cells"]:
            for ref in cell.get("mapping_evidence_refs", []):
                if ref["role"] == "sec-original-issuer-evidence-v1":
                    ref["content_hash"] = digest
    result = module.verify_results(
        {"first": actual}, {"cases": [expected]}, (), {"first": source}
    )
    assert result["status"] == "pass"


def test_direct_comparator_preserves_explicit_unsupported_cash_partial():
    actual, expected, source = direct_case()
    statements = actual[0]["response"]["statements"]
    statements["cash_evidence"] = []
    source["primary_scope"]["cash_evidence"] = []
    source["primary_scope"]["rows"].extend(
        {
            "row_id": row["definition"]["row_id"],
            "category": "unsupported",
            "reason_codes": ["MAPPING_PRIMARY_STATEMENT_UNPROVEN"],
        }
        for row in statements["tables"][2]["rows"]
    )
    digest = hashlib.sha256(
        json.dumps(
            source["primary_scope"],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    for row in statements["tables"][0]["rows"]:
        for cell in row["cells"]:
            for ref in cell.get("mapping_evidence_refs", []):
                if ref["role"] == "primary-statement-scope-v1":
                    ref["content_hash"] = digest
    result = module.verify_results(
        {"first": actual}, {"cases": [expected]}, (), {"first": source}
    )
    assert result["checked"][0]["quality_status"] == "provisional"
    statements["tables"][2]["rows"][0]["cells"][0]["status"] = "reported"
    with pytest.raises(ValueError, match="explicit unsupported"):
        module.verify_results(
            {"first": actual}, {"cases": [expected]}, (), {"first": source}
        )


@pytest.mark.parametrize("mutation", ("reorder", "missing", "duplicate", "changed"))
def test_cash_source_comparison_preserves_proof_content_and_multiplicity(mutation):
    actual, expected, source = direct_case()
    proofs = [
        {"status": "refused", "source": {"period_end": year + "-12-31"}}
        for year in ("2023", "2024", "2025")
    ]
    source["primary_scope"]["cash_evidence"] = deepcopy(proofs)
    statements = actual[0]["response"]["statements"]
    statements["cash_evidence"] = list(reversed(deepcopy(proofs)))
    if mutation == "missing":
        statements["cash_evidence"].pop()
    elif mutation == "duplicate":
        statements["cash_evidence"][0] = deepcopy(statements["cash_evidence"][1])
    elif mutation == "changed":
        statements["cash_evidence"][0]["status"] = "proved"
    digest = hashlib.sha256(
        json.dumps(
            source["primary_scope"],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    ).hexdigest()
    for row in statements["tables"][0]["rows"]:
        for cell in row["cells"]:
            for ref in cell.get("mapping_evidence_refs", []):
                if ref["role"] == "primary-statement-scope-v1":
                    ref["content_hash"] = digest
    if mutation == "reorder":
        result = module.verify_results(
            {"first": actual}, {"cases": [expected]}, (), {"first": source}
        )
        assert result["status"] == "pass"
    else:
        with pytest.raises(ValueError, match="published cash evidence differs"):
            module.verify_results(
                {"first": actual}, {"cases": [expected]}, (), {"first": source}
            )
