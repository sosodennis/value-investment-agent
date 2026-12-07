"""Experiment inputs keep every required case and its original execution binding."""

import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

import cash_continuations
from cash_continuations import (
    BatchSelection,
    CaseSelection,
    ContinuationCohort,
    continue_case,
    require_phase_parent,
    verify,
)
from provider_baseline import Cohort, Runtime
from test_provider_baseline import execution


def continuation_cohort():
    path = Path(__file__).parent / "fixtures/cash-continuations/issue639-cohort.json"
    return ContinuationCohort.model_validate_json(path.read_bytes())


@pytest.mark.parametrize("mutation", ("missing", "duplicate", "role", "denominator"))
def test_continuation_cohort_cannot_drop_or_replace_a_declared_case(mutation):
    cohort = continuation_cohort()
    assert len(cohort.cases) == 6
    assert cohort.denominators == {"issuer_count": 4, "issuer_year_count": 6}
    raw = cohort.model_dump(mode="json")
    if mutation == "missing":
        raw["cases"].pop()
    elif mutation == "duplicate":
        raw["cases"][-1] = raw["cases"][0]
    elif mutation == "role":
        raw["independent_case_ids"] = raw["development_case_ids"][:1]
    else:
        raw["denominators"]["issuer_year_count"] = 5
    with pytest.raises(ValidationError):
        ContinuationCohort.model_validate_json(json.dumps(raw))


def test_continuation_experiment_does_not_relax_the_fixed_provider_baseline():
    path = Path(__file__).parent / "fixtures/provider-baseline/issue625-cohort.json"
    original = Cohort.model_validate_json(path.read_bytes())
    assert len(original.cases) == 16
    assert original.denominators == {"issuer_count": 8, "issuer_year_count": 16}
    raw = original.model_dump(mode="json")
    raw["cases"] = raw["cases"][:6]
    raw["denominators"] = {"issuer_count": 4, "issuer_year_count": 6}
    with pytest.raises(ValidationError):
        Cohort.model_validate_json(json.dumps(raw))


@pytest.mark.parametrize(
    "field,value",
    (
        ("parent_execution_id", "another-cold"),
        ("input_sha256", "a" * 64),
        ("cohort_sha256", "b" * 64),
        ("case_id", "another_case"),
        ("database", "another_database"),
        ("data_root", "/another_root"),
        ("config_sha256", "c" * 64),
        ("commit", "d" * 40),
        ("image_id", "sha256:" + "e" * 64),
    ),
)
def test_phase_cannot_substitute_an_equal_count_result_from_another_run(
    tmp_path, field, value
):
    _, _, cold = execution(tmp_path, continuation_cohort())
    repeat = cold.model_copy(
        update={"phase": "repeat", "parent_execution_id": cold.execution_id}
    )
    require_phase_parent(repeat, cold)
    with pytest.raises(ValueError, match="another cold execution"):
        require_phase_parent(repeat.model_copy(update={field: value}), cold)


def test_resume_keeps_completed_repeat_after_interruption(tmp_path, monkeypatch):
    cohort = continuation_cohort()
    case, cold_path, cold = execution(tmp_path, cohort)
    runtime = Runtime(
        commit=cold.commit,
        image_id=cold.image_id,
        container_id="installed-container",
        compose_command=("docker", "compose"),
        config_sha256=cold.config_sha256,
        config_files=(),
        cli_flags=(),
    )
    record = CaseSelection(
        case_id=case.case_id,
        cold=cold_path,
        empty_database_tables=0,
        data_root_existed=False,
    )
    directory = tmp_path / "phases"
    directory.mkdir()
    calls = []
    retained = {}

    def invoke(_runtime, _case, phase, **_kwargs):
        calls.append(phase)
        path = directory / phase
        path.mkdir()
        (path / "receipt.json").write_text("retained receipt")
        receipt = cold.model_copy(
            update={"phase": phase, "parent_execution_id": cold.execution_id}
        )
        retained[path] = receipt
        return receipt, path

    monkeypatch.setattr(cash_continuations, "publication", lambda *_args: None)
    monkeypatch.setattr(
        cash_continuations.subprocess, "run", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr(cash_continuations, "invoke", invoke)
    monkeypatch.setattr(
        cash_continuations,
        "checked_execution",
        lambda path, **_kwargs: (retained[path], b"", {}),
    )
    phases = continue_case(
        runtime, cohort, cold.cohort_sha256, case, cold, cold_path, record, directory
    )
    next(phases)
    phases.close()
    saved = CaseSelection.model_validate_json(
        (directory / "selection.json").read_bytes()
    )
    assert saved.repeat == directory / "repeat"
    completed = list(
        continue_case(
            runtime, cohort, cold.cohort_sha256, case, cold, cold_path, saved, directory
        )
    )
    assert calls == ["repeat", "saved_read", "audit"]
    assert completed[-1].repeat == saved.repeat
    assert completed[-1].audit_execution == directory / "audit"
    assert not list(directory.glob("*.pending"))


@pytest.mark.parametrize("missing_oracle", (False, True))
def test_verifier_preserves_the_six_case_denominator_before_execution(
    tmp_path, missing_oracle
):
    cohort_path = (
        Path(__file__).parent / "fixtures/cash-continuations/issue639-cohort.json"
    )
    cohort = continuation_cohort()
    cohort_sha256 = cash_continuations.digest(cohort_path.read_bytes())
    index = {
        "cohort_sha256": cohort_sha256,
        "cases": [{"case_id": case.case_id} for case in cohort.cases],
    }
    if missing_oracle:
        index["cases"].pop()
    oracle = tmp_path / "oracle.json"
    oracle.write_text(json.dumps(index))
    relations = tmp_path / "relations.json"
    relations.write_text("{}")
    selected = tmp_path / "selection.json"
    selected.write_text(
        BatchSelection(cohort_sha256=cohort_sha256, cases=()).model_dump_json()
    )
    report = tmp_path / "report.json"
    if missing_oracle:
        with pytest.raises(ValueError, match="frozen six cases"):
            verify(cohort_path, oracle, relations, selected, report)
        assert not report.exists()
    else:
        attempt_root = tmp_path / "attempts"
        interrupted = attempt_root / "interrupted"
        interrupted.mkdir(parents=True)
        started = {
            "case_id": cohort.cases[0].case_id,
            "execution_id": interrupted.name,
            "phase": "cold",
        }
        (interrupted / "started.json").write_text(json.dumps(started))
        assert (
            verify(
                cohort_path,
                oracle,
                relations,
                selected,
                report,
                attempt_root=attempt_root,
            )
            is False
        )
        output = json.loads(report.read_bytes())
        assert output["denominators"] == {"issuer_count": 4, "issuer_year_count": 6}
        assert [item["case_id"] for item in output["cases"]] == [
            case.case_id for case in cohort.cases
        ]
        assert all(item["outcome"] == "unverified" for item in output["cases"])
        assert len(output["attempts"]) == 1
        assert output["attempts"][0]["state"] == "interrupted_or_running"
        assert output["attempts"][0]["started"] == started


@pytest.mark.parametrize(
    "mutation,expected_error",
    (
        (None, None),
        ("observer", "failure audit differs"),
        ("input", "failure audit differs"),
        ("parent", "failure audit differs"),
        ("container", "failure audit differs"),
        ("payload", "exact requested retained artifact set"),
        ("empty", "exact requested retained artifact set"),
        ("duplicate_request", "exact requested retained artifact set"),
        ("case", "exact requested retained artifact set"),
        ("review", "did not inspect this actual failure audit"),
        ("missing", "actual bound failure investigation"),
    ),
)
def test_failure_investigation_binds_its_actual_cold_and_owner_artifacts(
    tmp_path, mutation, expected_error
):
    from provider_baseline import CaseReview, canonical, digest, verify_failure_audit

    case, cold_path, cold = execution(tmp_path, continuation_cohort())
    cold = cold.model_copy(update={"exit_code": 2})
    audit = tmp_path / "failure-audit"
    audit.mkdir()
    helper = (
        b"different but consistently bound observer"
        if mutation == "observer"
        else (cold_path / "observer.py").read_bytes()
    )
    helper_sha = digest(helper)
    (audit / "observer.py").write_bytes(helper)
    case_payload = case.model_dump(mode="json")
    if mutation == "case":
        case_payload["cutoff_at"] = "2000-01-01T00:00:00Z"
    payload = {"issue_codes": ["PARSER_VALIDATION_BLOCKED"]}
    artifact = {
        "artifact_id": "retained-owner-rejection",
        "record": {"content_hash": digest(canonical(payload))},
        "payload": payload,
    }
    evidence = {"case": case_payload, "artifacts": [artifact]}
    request = {"case": case_payload, "artifact_ids": [artifact["artifact_id"]]}
    if mutation == "payload":
        artifact["payload"] = {"issue_codes": ["OTHER"]}
    elif mutation == "empty":
        evidence["artifacts"] = []
        request["artifact_ids"] = []
    elif mutation == "duplicate_request":
        evidence["artifacts"] = [artifact, artifact]
        request["artifact_ids"] *= 2
    (tmp_path / "request.json").write_bytes(canonical(request))
    stdout = canonical(evidence)
    (audit / "stdout").write_bytes(stdout)
    (audit / "stderr").write_bytes(b"")
    prefix = cold.command[: cold.command.index("python")]
    if mutation == "container":
        prefix = (*prefix[:-1], "another-container")
    command = (
        *prefix,
        "python",
        "/tmp/provider-baseline-observer-" + helper_sha + ".py",
        "failure-audit",
        "--metrics",
        "/tmp/baseline-metrics-failure-audit.json",
        "--execution-id",
        audit.name,
        "--input",
        "/tmp/baseline-failure-"
        + ("other" if mutation == "parent" else cold.execution_id)
        + ".json",
    )
    audited = cold.model_copy(
        update={
            "execution_id": audit.name,
            "phase": "failure_audit",
            "parent_execution_id": "other"
            if mutation == "parent"
            else cold.execution_id,
            "input_sha256": "a" * 64 if mutation == "input" else cold.input_sha256,
            "observer_sha256": helper_sha,
            "command": command,
            "exit_code": 0,
            "stdout_sha256": digest(stdout),
            "stderr_sha256": digest(b""),
            "metrics_sha256": None,
        }
    )
    (audit / "receipt.json").write_text(audited.model_dump_json())
    review_file = tmp_path / "independent-review.json"
    review_file.write_text("actual source refusal reviewed")
    review = CaseReview(
        case_id=case.case_id,
        execution_id=cold.execution_id,
        stdout_sha256=cold.stdout_sha256,
        stderr_sha256=cold.stderr_sha256,
        outcome="correct_refusal",
        stage="source_validation",
        reviewer="independent reviewer",
        evidence_path=review_file,
        evidence_sha256=digest(review_file.read_bytes()),
        reason="Owning source validation refused before financial rules.",
        failure_audit_execution_id="other" if mutation == "review" else audit.name,
        failure_audit_stdout_sha256=audited.stdout_sha256,
    )
    entry = {} if mutation == "missing" else {"failure_audit": str(audit)}

    def verify_actual():
        return verify_failure_audit(
            entry, cold, case=case, cohort_sha256=cold.cohort_sha256, review=review
        )

    if expected_error:
        with pytest.raises(ValueError, match=expected_error):
            verify_actual()
    else:
        actual = verify_actual()
        assert actual["failure_audit"]["receipt"]["execution_id"] == audit.name
        assert actual["failure_audit"]["artifact_ids"] == [artifact["artifact_id"]]
