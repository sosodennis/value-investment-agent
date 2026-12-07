from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from provider_baseline import (
    Cohort,
    Receipt,
    checked_execution,
    compare_rows,
    complete_multiset,
    digest,
    publication,
)


@pytest.fixture
def cohort() -> Cohort:
    path = Path(__file__).parent / "fixtures/provider-baseline/issue625-cohort.json"
    return Cohort.model_validate_json(path.read_bytes())


def test_frozen_cohort_keeps_all_eight_issuer_clusters(cohort):
    assert len(cohort.cases) == 16
    for mutation in ("missing", "duplicate", "swapped_year", "missing_row"):
        raw = cohort.model_dump(mode="json")
        if mutation == "missing":
            raw["cases"].pop()
        elif mutation == "duplicate":
            raw["cases"][-1] = raw["cases"][0]
        elif mutation == "swapped_year":
            raw["cases"][1]["fiscal_year"] = raw["cases"][0]["fiscal_year"]
        else:
            raw["required_rows"]["cash_flow"].pop()
        with pytest.raises(ValidationError):
            Cohort.model_validate(raw)


def execution(tmp_path, cohort):
    path = tmp_path / "execution-1"
    path.mkdir()
    case = cohort.cases[0]
    (path / "stdout").write_bytes(b'{"not_a_publication":true}')
    (path / "stderr").write_bytes(b"")
    (path / "observer.py").write_bytes(b"fixture observer")
    observer_sha = digest((path / "observer.py").read_bytes())
    metrics = {"execution_id": path.name, "observer_sha256": observer_sha}
    (path / "metrics.json").write_text(json.dumps(metrics))
    receipt = Receipt(
        execution_id=path.name,
        case_id=case.case_id,
        phase="cold",
        parent_execution_id=None,
        cohort_sha256="1" * 64,
        input_sha256="2" * 64,
        commit="3" * 40,
        image_id="sha256:" + "5" * 64,
        config_sha256="6" * 64,
        observer_sha256=observer_sha,
        command=(
            "python",
            "/tmp/provider-baseline-observer-" + observer_sha + ".py",
            "prepare",
            "--metrics",
            "/tmp/baseline-metrics-" + path.name + ".json",
            "--execution-id",
            path.name,
            "--",
            "--cik",
            case.cik,
            "--source-revision",
            "3" * 40,
            "--cutoff-at",
            case.cutoff_at.isoformat(),
        ),
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
        wall_seconds=1,
        exit_code=0,
        stdout_sha256=digest((path / "stdout").read_bytes()),
        stderr_sha256=digest(b""),
        metrics_sha256=digest((path / "metrics.json").read_bytes()),
        database="case_db",
        data_root="/isolated",
        source_mode="new_financial_store_live_acquisition",
    )
    (path / "receipt.json").write_text(receipt.model_dump_json())
    return case, path, receipt


def test_receipt_binds_actual_bytes_case_and_execution(tmp_path, cohort):
    case, path, _ = execution(tmp_path, cohort)
    receipt, _, _ = checked_execution(path, case=case, cohort_sha256="1" * 64)
    assert receipt.manual_minutes is None
    with pytest.raises(ValueError, match="case, execution"):
        checked_execution(path, case=cohort.cases[1], cohort_sha256="1" * 64)
    (path / "stdout").write_bytes(b"different bytes")
    with pytest.raises(ValueError, match="output bytes"):
        checked_execution(path, case=case, cohort_sha256="1" * 64)


def test_receipt_cannot_exchange_phases_or_omit_caller_measurements(tmp_path, cohort):
    case, path, receipt = execution(tmp_path, cohort)
    broken = receipt.model_copy(
        update={"phase": "saved_read", "command": ("unrelated",)}
    )
    (path / "receipt.json").write_text(broken.model_dump_json())
    with pytest.raises(ValueError, match="case, execution"):
        checked_execution(path, case=case, cohort_sha256="1" * 64, phase="cold")
    broken = receipt.model_copy(update={"metrics_sha256": None})
    (path / "receipt.json").write_text(broken.model_dump_json())
    with pytest.raises(ValueError, match="metrics"):
        checked_execution(path, case=case, cohort_sha256="1" * 64, phase="cold")


def test_error_only_and_nonzero_exit_never_count_as_publication(tmp_path, cohort):
    case, path, receipt = execution(tmp_path, cohort)
    with pytest.raises(ValidationError):
        publication((path / "stdout").read_bytes(), receipt, case, cohort)
    with pytest.raises(ValueError, match="nonzero command exit"):
        publication(b"{}", receipt.model_copy(update={"exit_code": 2}), case, cohort)


def test_complete_multiset_preserves_content_and_multiplicity():
    a, b = {"id": "a", "proof": [1, 2]}, {"id": "b", "proof": [3]}
    assert complete_multiset([a, b]) == complete_multiset([b, a])
    for changed in ([a, a], [a], [a, b, b], [a, {**b, "proof": [4]}]):
        assert complete_multiset([a, b]) != complete_multiset(changed)


def row_control(cohort):
    case = cohort.cases[0]
    oracle = {
        "case_id": case.case_id,
        "cik": case.cik,
        "accession_number": case.accession_number,
        "source": {"sha256": case.metadata_original_sha256},
        "required_row_expectations": [],
    }
    response = {"statements": {"tables": []}}
    for table, rows in cohort.required_rows.items():
        instant = case.fiscal_end.isoformat() if table == "balance_sheet" else None
        period = (
            {"instant": instant}
            if instant
            else {
                "period_start": case.fiscal_start.isoformat(),
                "period_end": case.fiscal_end.isoformat(),
            }
        )
        output = {"statement": table, "columns": [{"period": period}], "rows": []}
        for row_id in rows:
            context = {
                "context_id": row_id,
                "dimensions": [],
                "entity_scope": case.cik,
                "consolidation_scope": "consolidated",
            }
            fact = {
                "concept": "us-gaap:" + row_id,
                "value": "0",
                "context": context,
                "issuer_id": case.cik,
                "accession_number": case.accession_number,
                "period_start": None if instant else case.fiscal_start.isoformat(),
                "period_end": case.fiscal_end.isoformat(),
                "instant": instant,
                "unit": "iso4217:USD",
                "decimals": 0,
                "source": {
                    "content_hash": case.metadata_original_sha256,
                    "source_url": case.source_url,
                    "accession_number": case.accession_number,
                    "filed_at": case.accepted_at.isoformat(),
                    "available_at": case.accepted_at.isoformat(),
                },
            }
            output["rows"].append(
                {
                    "definition": {"row_id": row_id},
                    "cells": [{"status": "reported", "fact": fact}],
                }
            )
            witness = {
                "source_occurrence_index_zero_based": len(
                    oracle["required_row_expectations"]
                ),
                "nil": False,
                "unit": {
                    "measures": [
                        {
                            "qname": "iso4217:USD",
                            "expanded_qname": "{http://www.xbrl.org/2003/iso4217}USD",
                        }
                    ]
                },
                "concept_qname": fact["concept"],
                "context_ref": row_id,
                "decimal_value": "0",
                "decimals": "0",
                "fact_id": row_id,
                "context": {
                    "entity_scheme": "http://www.sec.gov/CIK",
                    "issuer_id": case.cik,
                    "dimensions": [],
                    "period": {"instant": instant}
                    if instant
                    else {
                        "startDate": case.fiscal_start.isoformat(),
                        "endDate": case.fiscal_end.isoformat(),
                    },
                },
            }
            oracle["required_row_expectations"].append(
                {
                    "statement": table,
                    "row_id": row_id,
                    "source_disclosure_status": "reported_numeric",
                    "primary_witnesses": [witness],
                }
            )
        response["statements"]["tables"].append(output)
    return case, oracle, response


def test_all25_comparator_rejects_incomplete_duplicate_and_changed_witnesses(cohort):
    case, oracle, response = row_control(cohort)
    assert len(compare_rows(response, oracle, case, cohort)) == 25
    assert all(
        item["value"] == "0" for item in compare_rows(response, oracle, case, cohort)
    )
    for mutation in (
        "missing",
        "duplicate",
        "wrong_case",
        "wrong_amount",
        "missing_witness",
        "duplicate_witness",
        "wrong_witness_unit",
        "wrong_entity_scheme",
        "swapped_identity",
    ):
        expected = json.loads(json.dumps(oracle))
        actual = json.loads(json.dumps(response))
        if mutation == "missing":
            expected["required_row_expectations"].pop()
        elif mutation == "duplicate":
            expected["required_row_expectations"][-1] = expected[
                "required_row_expectations"
            ][0]
        elif mutation == "wrong_case":
            expected["case_id"] = cohort.cases[1].case_id
        elif mutation == "wrong_amount":
            actual["statements"]["tables"][0]["rows"][0]["cells"][0]["fact"][
                "value"
            ] = "1"
        elif mutation == "missing_witness":
            expected["required_row_expectations"][0]["primary_witnesses"] = []
        elif mutation == "duplicate_witness":
            witnesses = expected["required_row_expectations"][0]["primary_witnesses"]
            witnesses.append(witnesses[0])
        elif mutation == "wrong_witness_unit":
            expected["required_row_expectations"][0]["primary_witnesses"][0]["unit"][
                "measures"
            ][0]["qname"] = "iso4217:EUR"
        elif mutation == "wrong_entity_scheme":
            expected["required_row_expectations"][0]["primary_witnesses"][0]["context"][
                "entity_scheme"
            ] = "unrelated"
        else:
            (
                actual["statements"]["tables"][0]["rows"][0]["definition"]["row_id"],
                actual["statements"]["tables"][0]["rows"][1]["definition"]["row_id"],
            ) = (
                actual["statements"]["tables"][0]["rows"][1]["definition"]["row_id"],
                actual["statements"]["tables"][0]["rows"][0]["definition"]["row_id"],
            )
        with pytest.raises(ValueError):
            compare_rows(actual, expected, case, cohort)
