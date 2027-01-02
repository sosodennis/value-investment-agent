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
    has_positive_independent_continuation_cash,
)
from provider_baseline import Cohort, Runtime
from test_provider_baseline import execution


def continuation_cohort():
    path = Path(__file__).parent / "fixtures/cash-continuations/issue639-cohort.json"
    return ContinuationCohort.model_validate_json(path.read_bytes())


def test_independent_cash_coverage_requires_all_rows_and_a_proved_continuation():
    rows = [
        {
            "row_id": row_id,
            "statement": "cash_flow",
            "actual_status": "reported",
            "source_verified": True,
        }
        for row_id in continuation_cohort().required_rows["cash_flow"]
    ]
    result = {
        "outcome": "correct_partial",
        "rows": rows,
        "cash_evidence": [
            {
                "policy_version": "source-primary-cash-relations-v2",
                "status": "proved",
                "members": [{"table_index": 35}, {"table_index": 36}],
            }
        ],
    }
    assert has_positive_independent_continuation_cash(result)

    result["cash_evidence"] = [
        {
            "policy_version": "source-primary-cash-relations-v1",
            "status": "proved",
            "members": [{"table_index": 35}],
        }
    ]
    assert not has_positive_independent_continuation_cash(result)
    result["cash_evidence"] = [
        {
            "policy_version": "source-primary-cash-relations-v2",
            "status": "refused",
            "members": [{"table_index": 35}, {"table_index": 36}],
        }
    ]
    assert not has_positive_independent_continuation_cash(result)
    result["cash_evidence"] = [
        {
            "policy_version": "source-primary-cash-relations-v2",
            "status": "proved",
            "members": [{"table_index": 35}, {"table_index": 36}],
        }
    ]
    result["rows"] = rows[:-1]
    assert not has_positive_independent_continuation_cash(result)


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
        assert output["all_outcomes_verified"] is False
        assert output["independent_positive_cash_coverage"] is False
        assert output["denominators"] == {"issuer_count": 4, "issuer_year_count": 6}
        assert [item["case_id"] for item in output["cases"]] == [
            case.case_id for case in cohort.cases
        ]
        assert all(item["outcome"] == "unverified" for item in output["cases"])
        assert len(output["attempts"]) == 1
        assert output["attempts"][0]["state"] == "interrupted_or_running"
        assert output["attempts"][0]["started"] == started


def test_verified_source_refusal_does_not_claim_independent_cash_coverage(
    tmp_path, monkeypatch
):
    import os

    retained = os.getenv("ISSUE639_REVIEWED_FIXED_COHORT")
    if retained is None:
        pytest.skip("requires retained independently reviewed six-case evidence")
    evidence = Path(retained)
    root = Path(__file__).parent / "fixtures/cash-continuations"
    arguments = [
        "cash_continuations.py",
        "verify",
        "--cohort",
        str(root / "issue639-cohort.json"),
        "--oracle",
        str(root / "oracles/source/index.json"),
        "--relations",
        str(root / "oracles/relations/index.json"),
        "--selection",
        str(evidence / "selection.json"),
        "--reviews",
        str(evidence / "reviews.json"),
        "--attempt-root",
        str(evidence.parents[1] / "runs"),
        "--report",
        str(tmp_path / "report.json"),
    ]
    for requirement, exit_code in (("publications", 1), ("verified-outcomes", 0)):
        (tmp_path / "report.json").unlink(missing_ok=True)
        monkeypatch.setattr(sys, "argv", [*arguments, "--require", requirement])
        with pytest.raises(SystemExit) as stopped:
            cash_continuations.main()
        assert stopped.value.code == exit_code
        output = json.loads((tmp_path / "report.json").read_bytes())
        assert output["complete"] is False
        assert output["all_outcomes_verified"] is True
        assert output["independent_positive_cash_coverage"] is False
        assert output["denominators"] == {"issuer_count": 4, "issuer_year_count": 6}
        refused = next(c for c in output["cases"] if c["outcome"] == "correct_refusal")
        assert refused["source_validation_refusal"]["applicable_blocking_codes"]
        for stage in (
            "cash_membership",
            "row_amount_comparison",
            "relation_comparison",
            "release_reproduction",
            "repeat",
            "saved_read",
        ):
            assert refused[stage] == "not_run"

    unreviewed = [a for a in arguments]
    index = unreviewed.index("--reviews")
    del unreviewed[index : index + 2]
    (tmp_path / "report.json").unlink()
    monkeypatch.setattr(sys, "argv", [*unreviewed, "--require", "verified-outcomes"])
    with pytest.raises(SystemExit) as stopped:
        cash_continuations.main()
    assert stopped.value.code == 1
    assert (
        json.loads((tmp_path / "report.json").read_bytes())["all_outcomes_verified"]
        is False
    )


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


def test_generic_hash_consistent_evidence_does_not_prove_source_refusal(tmp_path):
    from provider_baseline import canonical, verify_source_validation_refusal

    case, _, cold = execution(tmp_path, continuation_cohort())
    directory = tmp_path / "audit"
    directory.mkdir()
    (directory / "stdout").write_bytes(
        canonical(
            {
                "artifacts": [
                    {
                        "artifact_id": "unrelated",
                        "payload": {"issue_codes": ["PARSER_VALIDATION_BLOCKED"]},
                    }
                ]
            }
        )
    )
    with pytest.raises(ValueError, match="one exact original validation"):
        verify_source_validation_refusal(
            {"failure_audit": str(directory)}, cold, case=case
        )


def test_actual_source_refusal_requires_the_complete_applicable_owner_evidence(
    tmp_path,
):
    import copy
    import os

    from provider_baseline import Receipt, canonical, verify_source_validation_refusal
    from fundamental_service.source_errors import SnapshotError

    source = os.getenv("ISSUE639_SOURCE_REFUSAL_SELECTION")
    if source is None:
        pytest.skip("requires retained independently reviewed actual source refusal")
    selection = json.loads(Path(source).read_bytes())
    cold = Receipt.model_validate_json(
        (Path(selection["cold"]) / "receipt.json").read_bytes()
    )
    case = next(
        case for case in continuation_cohort().cases if case.case_id == cold.case_id
    )
    actual = verify_source_validation_refusal(selection, cold, case=case)
    assert actual["applicable_blocking_codes"]
    assert actual["financial_stages"] == "not_run"
    original = json.loads((Path(selection["failure_audit"]) / "stdout").read_bytes())
    for mutation in (
        "missing_validation",
        "missing_rejection",
        "missing_report",
        "missing_action",
        "wrong_source",
        "wrong_context",
        "future_rule",
        "incomplete_engine",
    ):
        evidence = copy.deepcopy(original)
        artifacts = evidence["artifacts"]
        validation = next(
            a["payload"]
            for a in artifacts
            if a["artifact_id"].startswith("original-validation:")
        )
        rejection = next(
            a["payload"]
            for a in artifacts
            if a["artifact_id"].startswith("sec-ingestion-rejection-")
        )
        reports = [
            a["payload"]
            for a in artifacts
            if a["artifact_id"].startswith("sec-parser-action-report-")
        ]
        error = None
        if mutation.startswith("missing_"):
            prefix = {
                "missing_validation": "original-validation:",
                "missing_rejection": "sec-ingestion-rejection-",
                "missing_report": "sec-parser-action-report-",
                "missing_action": "sec-parser-action-result-",
            }[mutation]
            artifacts[:] = [
                a for a in artifacts if not a["artifact_id"].startswith(prefix)
            ]
            error = {
                "missing_validation": "one exact original validation",
                "missing_rejection": "omits its owning rejection",
                "missing_report": "parser action bindings differ",
                "missing_action": "omits parser action dependencies",
            }[mutation]
        elif mutation == "wrong_source":
            validation["request"]["cik"] = "0000000001"
            error = "original responses must retain the exact capture scope"
        elif mutation == "wrong_context":
            rejection["integrity_evidence"]["dqc_filing_context"]["filing_date"] = (
                "2000-01-01"
            )
            error = "filing context differs"
        elif mutation == "future_rule":
            for report in reports:
                for finding in report["findings"]:
                    if finding.get("rule_severity") == "error":
                        finding["rule_effective_date"] = "2099-01-01"
            error = "rule applicability differs from its owner"
        elif mutation == "incomplete_engine":
            for report in reports:
                report["validation_engines"] = ["sec-efm"]
            error = "lacks EFM/DQC engine evidence"
        directory = tmp_path / mutation
        directory.mkdir()
        (directory / "stdout").write_bytes(canonical(evidence))
        with pytest.raises((ValueError, SnapshotError), match=error):
            verify_source_validation_refusal(
                {"failure_audit": str(directory)}, cold, case=case
            )


def test_failed_continuation_cannot_masquerade_as_a_published_result(
    tmp_path, monkeypatch
):
    from provider_baseline import digest

    root = Path(__file__).parent / "fixtures/cash-continuations"
    cohort_path = root / "issue639-cohort.json"
    cohort = continuation_cohort()
    case, cold_path, cold = execution(tmp_path, cohort)
    cold = cold.model_copy(
        update={"exit_code": 2, "cohort_sha256": digest(cohort_path.read_bytes())}
    )
    selection = tmp_path / "selection.json"
    selection.write_text(
        BatchSelection(
            cohort_sha256=cold.cohort_sha256,
            cases=(
                CaseSelection(
                    case_id=case.case_id,
                    cold=cold_path,
                    empty_database_tables=0,
                    data_root_existed=False,
                ),
            ),
        ).model_dump_json()
    )
    monkeypatch.setattr(
        cash_continuations,
        "checked_execution",
        lambda *a, **k: (
            cold,
            b'{"protocol":"annual-statement-preparation-result-v1"}',
            {},
        ),
    )
    monkeypatch.setattr(cash_continuations, "verify_failure_audit", lambda *a, **k: {})
    with pytest.raises(ValueError, match="nonzero command exit cannot masquerade"):
        verify(
            cohort_path,
            root / "oracles/source/index.json",
            root / "oracles/relations/index.json",
            selection,
            tmp_path / "report.json",
        )
