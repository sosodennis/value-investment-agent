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
    metrics = {"execution_id": path.name, "observer_sha256": "4" * 64}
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
        observer_sha256="4" * 64,
        command=(
            "installed",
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
