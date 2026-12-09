from __future__ import annotations

import json
import os
import shutil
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
    canonical,
    compare_relations,
    compare_rows,
    compare_source_proofs,
    complete_multiset,
    digest,
    publication,
    verify,
    verify_repeat_and_saved_read,
)


@pytest.mark.parametrize("changed_phase", (None, "repeat", "saved_read"))
def test_phase_observer_must_match_its_cold_control(tmp_path, cohort, changed_phase):
    from provider_baseline_observer import REQUIRED_CALLS

    case, cold_path, cold = execution(tmp_path, cohort)
    response = {"retained": True}
    raw = b"cold publication"
    entry = {}
    for phase in ("repeat", "saved_read"):
        path = tmp_path / phase
        path.mkdir()
        helper = (
            b"foreign observer"
            if phase == changed_phase
            else (cold_path / "observer.py").read_bytes()
        )
        helper_sha256 = digest(helper)
        (path / "observer.py").write_bytes(helper)
        output = raw if phase == "repeat" else canonical(response)
        (path / "stdout").write_bytes(output)
        (path / "stderr").write_bytes(b"")
        metrics = {
            "execution_id": phase,
            "observer_sha256": helper_sha256,
            "calls": dict.fromkeys(REQUIRED_CALLS, 0),
            "denied": phase == "saved_read",
        }
        (path / "metrics.json").write_text(json.dumps(metrics))
        script = "/tmp/provider-baseline-observer-" + helper_sha256 + ".py"
        command = (
            *cold.command[: cold.command.index("python")],
            "python",
            script,
            "prepare" if phase == "repeat" else "saved-read",
            "--metrics",
            "/tmp/baseline-metrics-" + phase + ".json",
            "--execution-id",
            phase,
        )
        command += (
            cold.command[cold.command.index("--") :]
            if phase == "repeat"
            else ("--input", "/tmp/baseline-publication-" + cold.execution_id + ".json")
        )
        receipt = cold.model_copy(
            update={
                "execution_id": phase,
                "phase": phase,
                "parent_execution_id": cold.execution_id,
                "observer_sha256": helper_sha256,
                "command": command,
                "stdout_sha256": digest(output),
                "metrics_sha256": digest((path / "metrics.json").read_bytes()),
            }
        )
        (path / "receipt.json").write_text(receipt.model_dump_json())
        entry[phase] = str(path)
    if changed_phase is not None:
        with pytest.raises(ValueError, match="identity, exit or no-recomputation"):
            verify_repeat_and_saved_read(
                entry, cold, raw, response, case=case, cohort_sha256=cold.cohort_sha256
            )
    else:
        assert set(
            verify_repeat_and_saved_read(
                entry, cold, raw, response, case=case, cohort_sha256=cold.cohort_sha256
            )
        ) == {"repeat", "saved_read"}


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
            "docker",
            "exec",
            "-e",
            "FUNDAMENTAL_SERVICE_DATABASE_URL=postgresql+asyncpg://fundamental:fundamental@fundamental-postgres:5432/case_db",
            "-e",
            "FUNDAMENTAL_SERVICE_DATA_ROOT=/isolated",
            "-e",
            "FUNDAMENTAL_SERVICE_AUTO_MIGRATE=1",
            "actual-container",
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
                "scale": 0,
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


def test_actual_publication_comparator_controls(tmp_path):
    selection_name = os.getenv("PROVIDER_BASELINE_CONTROL_SELECTION")
    if selection_name is None:
        pytest.skip("requires a retained actual installed publication selection")
    root = Path(__file__).parent / "fixtures/provider-baseline"
    cohort_path, oracle_path = root / "issue625-cohort.json", root / "oracle/index.json"
    source_selection = json.loads(Path(selection_name).read_bytes())
    success = next(
        item for item in source_selection["cases"] if "audit_execution" in item
    )
    original = {"cohort_sha256": source_selection["cohort_sha256"], "cases": [success]}
    cohort = Cohort.model_validate_json(cohort_path.read_bytes())
    case = next(item for item in cohort.cases if item.case_id == success["case_id"])
    literal = json.loads((root / "oracle" / (case.case_id + ".json")).read_bytes())
    actual = json.loads((Path(success["cold"]) / "stdout").read_bytes())["response"]
    audit = json.loads(Path(success["audit"]).read_bytes())
    compare_source_proofs(actual, audit, literal, case)
    phantom = json.loads(json.dumps(literal))
    witnesses = phantom["required_row_expectations"][0]["primary_witnesses"]
    extra = {
        **witnesses[0],
        "source_occurrence_index_zero_based": 100000,
        "locator": "phantom",
        "row_index_zero_based": 100000,
    }
    witnesses.append(extra)
    with pytest.raises(ValueError, match="phantom occurrence"):
        compare_source_proofs(actual, audit, phantom, case)
    selected = tmp_path / "positive-selection.json"
    selected.write_text(json.dumps(original))
    assert (
        verify(
            cohort_path,
            oracle_path,
            selected,
            tmp_path / "positive.json",
            allow_incomplete=True,
        )
        is False
    )
    for mutation in (
        "case",
        "phase",
        "execution",
        "nonzero",
        "output_bytes",
        "error_only",
        "mixed_success_error",
        "repeat_arguments",
        "audit_command",
        "missing_counters",
        "storage_override",
        "container_override",
    ):
        directory = tmp_path / mutation
        directory.mkdir()
        candidate = json.loads(json.dumps(original))
        assigned = candidate["cases"][0]
        phase = (
            "audit_execution"
            if mutation == "audit_command"
            else "repeat"
            if mutation == "repeat_arguments"
            else "saved_read"
            if mutation
            in {"missing_counters", "storage_override", "container_override"}
            else "cold"
        )
        execution_path = Path(assigned[phase])
        copied = directory / execution_path.name
        shutil.copytree(execution_path, copied)
        assigned[phase] = str(copied)
        if phase == "audit_execution":
            assigned["audit"] = str(copied / "stdout")
        receipt_path = copied / "receipt.json"
        receipt = json.loads(receipt_path.read_bytes())
        if mutation == "case":
            receipt["case_id"] = "different_case"
        elif mutation == "phase":
            receipt["phase"] = "saved_read"
        elif mutation == "execution":
            receipt["execution_id"] = "different_execution"
        elif mutation == "nonzero":
            receipt["exit_code"] = 2
        elif mutation == "output_bytes":
            (copied / "stdout").write_bytes(b"different")
        elif mutation in {"error_only", "mixed_success_error"}:
            value = (
                {"error": "injected"}
                if mutation == "error_only"
                else {
                    **json.loads((copied / "stdout").read_bytes()),
                    "error": "injected",
                }
            )
            (copied / "stdout").write_text(json.dumps(value))
            receipt["stdout_sha256"] = digest((copied / "stdout").read_bytes())
        elif mutation == "repeat_arguments":
            receipt["command"][receipt["command"].index("--timeout-seconds") + 1] = "1"
        elif mutation == "audit_command":
            receipt["command"] = ["python", "unrelated.py"]
        elif mutation == "storage_override":
            receipt["command"] = [
                value.replace(
                    "FUNDAMENTAL_SERVICE_DATA_ROOT=",
                    "FUNDAMENTAL_SERVICE_DATA_ROOT=/wrong",
                )
                for value in receipt["command"]
            ]
        elif mutation == "container_override":
            receipt["command"][8] = "different-container"
        else:
            metrics_path = copied / "metrics.json"
            metrics = json.loads(metrics_path.read_bytes())
            metrics["calls"] = {
                name: 0 for name in ("provider", "http_attempt", "parser")
            }
            metrics_path.write_text(json.dumps(metrics))
            receipt["metrics_sha256"] = digest(metrics_path.read_bytes())
        receipt_path.write_text(json.dumps(receipt))
        target = directory / "selection.json"
        target.write_text(json.dumps(candidate))
        with pytest.raises((ValueError, ValidationError)):
            verify(
                cohort_path,
                oracle_path,
                target,
                directory / "report.json",
                allow_incomplete=True,
            )
    with pytest.raises(ValueError, match="case executions are missing"):
        verify(cohort_path, oracle_path, selected, tmp_path / "missing-case.json")
    if len(source_selection["cases"]) >= 2:
        swapped = json.loads(json.dumps(source_selection))
        swapped["cases"][0]["case_id"], swapped["cases"][1]["case_id"] = (
            swapped["cases"][1]["case_id"],
            swapped["cases"][0]["case_id"],
        )
        swapped_path = tmp_path / "equal-count-swapped-selection.json"
        swapped_path.write_text(json.dumps(swapped))
        with pytest.raises(ValueError, match="case, execution"):
            verify(
                cohort_path,
                oracle_path,
                swapped_path,
                tmp_path / "swapped-case-report.json",
                allow_incomplete=True,
            )


def test_actual_refusal_requires_the_reviewed_container_and_artifact_set(tmp_path):
    selection_name = os.getenv("PROVIDER_BASELINE_REFUSAL_SELECTION")
    review_name = os.getenv("PROVIDER_BASELINE_REVIEW_INDEX")
    if selection_name is None or review_name is None:
        pytest.skip("requires an independently reviewed actual refusal selection")
    root = Path(__file__).parent / "fixtures/provider-baseline"
    cohort_path, oracle_path = root / "issue625-cohort.json", root / "oracle/index.json"
    source_selection = json.loads(Path(selection_name).read_bytes())
    refusal = next(
        item for item in source_selection["cases"] if "failure_audit" in item
    )
    original = {"cohort_sha256": source_selection["cohort_sha256"], "cases": [refusal]}
    review = next(
        item
        for item in json.loads(Path(review_name).read_bytes())
        if item["case_id"] == refusal["case_id"]
    )
    selected = tmp_path / "positive-selection.json"
    selected.write_text(json.dumps(original))
    review_path = tmp_path / "review.json"
    review_path.write_text(json.dumps([review]))
    assert (
        verify(
            cohort_path,
            oracle_path,
            selected,
            tmp_path / "positive.json",
            review_path=review_path,
            allow_incomplete=True,
        )
        is False
    )
    for mutation in ("container", "empty", "omitted", "duplicate", "payload", "review"):
        directory = tmp_path / mutation
        directory.mkdir()
        candidate = json.loads(json.dumps(original))
        assigned = candidate["cases"][0]
        execution_path = Path(assigned["failure_audit"])
        copied = directory / execution_path.name
        shutil.copytree(execution_path, copied)
        shutil.copy2(execution_path.parent / "request.json", directory / "request.json")
        assigned["failure_audit"] = str(copied)
        receipt_path = copied / "receipt.json"
        receipt = json.loads(receipt_path.read_bytes())
        evidence = json.loads((copied / "stdout").read_bytes())
        changed_review = dict(review)
        if mutation == "container":
            receipt["command"][receipt["command"].index("python") - 1] = (
                "other-container"
            )
        elif mutation == "review":
            changed_review["failure_audit_execution_id"] = "other-execution"
        else:
            if mutation == "empty":
                evidence["artifacts"] = []
            elif mutation == "omitted":
                evidence["artifacts"].pop()
            elif mutation == "duplicate":
                evidence["artifacts"].append(evidence["artifacts"][0])
            else:
                evidence["artifacts"][0]["payload"] = {"changed": True}
            (copied / "stdout").write_text(json.dumps(evidence))
            receipt["stdout_sha256"] = digest((copied / "stdout").read_bytes())
            changed_review["failure_audit_stdout_sha256"] = receipt["stdout_sha256"]
        receipt_path.write_text(json.dumps(receipt))
        target = directory / "selection.json"
        target.write_text(json.dumps(candidate))
        changed_review_path = directory / "review.json"
        changed_review_path.write_text(json.dumps([changed_review]))
        with pytest.raises(ValueError):
            verify(
                cohort_path,
                oracle_path,
                target,
                directory / "report.json",
                review_path=changed_review_path,
                allow_incomplete=True,
            )


def test_actual_disclosed_continuation_preserves_unadmitted_outcome(cohort):
    selection_name = os.getenv("PROVIDER_BASELINE_CONTINUATION_SELECTION")
    if selection_name is None:
        pytest.skip(
            "requires actual disclosed continuation with unadmitted cash endpoints"
        )
    selected = json.loads(Path(selection_name).read_bytes())
    assigned = next(
        item for item in selected["cases"] if item["case_id"] == "uber_fy2025"
    )
    case = next(item for item in cohort.cases if item.case_id == assigned["case_id"])
    root = Path(__file__).parent / "fixtures/provider-baseline"
    index = json.loads((root / "oracle/index.json").read_bytes())
    oracle = next(item for item in index["cases"] if item["case_id"] == case.case_id)
    raw = (Path(assigned["cold"]) / "stdout").read_bytes()
    original = json.loads(Path(assigned["audit"]).read_bytes())

    def compare(value, audit):
        return compare_relations(
            value,
            case,
            selected["cohort_sha256"],
            oracle["independent_original_oracle_sha256"],
            root / "relations/index.json",
            audit=audit,
        )

    assert "cash" in compare(raw, original)["checks"]
    for mutation in ("source_occurrence", "source_amount", "admitted_table"):
        audit = json.loads(json.dumps(original))
        report = audit["validations"][0]["original"]["report"]
        endpoint = next(
            item
            for item in report["statement_structure"]["occurrences"]
            if item["element_id"] == "f-478"
        )
        if mutation == "source_occurrence":
            report["statement_structure"]["occurrences"].remove(endpoint)
        elif mutation == "source_amount":
            endpoint["fact_digest"] = "0" * 64
        else:
            anchor = next(
                item
                for item in audit["primary_scopes"][0]["evidence"]["rows"]
                if item["row_id"] == "operating_cash_flow"
            )
            anchor["table_index"] = 37
        with pytest.raises((ValueError, KeyError)):
            compare(raw, audit)
