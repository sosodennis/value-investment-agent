from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import validate_issue_acceptance_policy as policy
from test_validate_acceptance_manifest import _manifest, service_manifest
from validate_acceptance_manifest import (
    ANNUAL_ADMISSION_CHECKS,
    ANNUAL_ADMISSION_PROFILE,
    EQUITY_RECONCILIATION_CHECKS,
    EQUITY_RECONCILIATION_PROFILE,
    ORIGINAL_JURISDICTION_CHECKS,
    ORIGINAL_JURISDICTION_PROFILE,
    PROVIDER_BASELINE_CHECKS,
    PROVIDER_BASELINE_PROFILE,
    CASH_CONTINUATIONS_CHECKS,
    CASH_CONTINUATIONS_PROFILE,
)


def continuation_manifest(*, verified=False):
    manifest = annual_manifest(verified=verified)
    manifest.update(issue=639, acceptance_profile=CASH_CONTINUATIONS_PROFILE)
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in sorted(CASH_CONTINUATIONS_CHECKS)
    ]
    return manifest


def test_continuation_issue_requires_manifest_through_actual_ci_route(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None, issue=639)
    assert policy.main() == 1
    assert "missing docs/acceptance/issue-639-runtime.json" in capsys.readouterr().err


def test_continuation_issue_requires_all_evidence_through_actual_ci_route(
    monkeypatch, tmp_path
):
    manifest = continuation_manifest(verified=True)
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=639, draft=False, body="Closes #639")
    assert policy.main() == 0
    for name in CASH_CONTINUATIONS_CHECKS:
        incomplete = json.loads(json.dumps(manifest))
        incomplete["checks"] = [
            check for check in incomplete["checks"] if check["name"] != name
        ]
        install(
            monkeypatch,
            tmp_path,
            incomplete,
            issue=639,
            draft=False,
            body="Closes #639",
        )
        assert policy.main() == 1, name


@pytest.mark.parametrize("draft,body", [(False, ""), (True, "Closes #639")])
def test_incomplete_continuation_issue_cannot_be_ready_or_closing(
    monkeypatch, tmp_path, draft, body
):
    install(
        monkeypatch,
        tmp_path,
        continuation_manifest(),
        issue=639,
        draft=draft,
        body=body,
    )
    assert policy.main() == 1


def test_continuation_issue_cannot_use_legacy_schema_or_another_profile(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    legacy = _manifest()
    legacy.update(issue=639, status="VERIFIED", blockers=[])
    install(monkeypatch, tmp_path, legacy, issue=639, draft=False, body="Closes #639")
    assert policy.main() == 1
    for profile in (PROVIDER_BASELINE_PROFILE, "statement-cash-reconciliation-v1"):
        manifest = continuation_manifest(verified=True)
        manifest["acceptance_profile"] = profile
        install(
            monkeypatch, tmp_path, manifest, issue=639, draft=False, body="Closes #639"
        )
        assert policy.main() == 1


def test_continuation_issue_requires_configured_sec_identity(monkeypatch, tmp_path):
    manifest = continuation_manifest()
    manifest["sec_identity_required"] = False
    install(monkeypatch, tmp_path, manifest, issue=639)
    assert policy.main() == 1


def install(monkeypatch, tmp_path, manifest, *, draft=True, body="", issue=602):
    monkeypatch.chdir(tmp_path)
    branch = f"codex/issue-{issue}-acceptance"
    monkeypatch.setenv("GITHUB_HEAD_REF", branch)
    monkeypatch.setenv("GITHUB_SHA", "1" * 40)
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"draft": draft, "body": body}}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    if manifest is not None:
        manifest["branch"] = branch
        path = tmp_path / f"docs/acceptance/issue-{issue}-runtime.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(manifest))


def annual_manifest(*, verified=False):
    manifest = service_manifest()
    manifest.update(
        issue=602,
        acceptance_profile=ANNUAL_ADMISSION_PROFILE,
        status="VERIFIED" if verified else "BLOCKED",
        blockers=[],
    )
    manifest["checks"] = [
        {
            "name": name,
            "command": "evidence command",
            "status": "pass" if verified else "not_run",
            "commit": manifest["commit"],
            "input_digest": "2" * 64,
            "output_digest": "3" * 64,
            "exit_code": 0,
        }
        for name in ANNUAL_ADMISSION_CHECKS
    ]
    return manifest


def test_annual_issue_requires_a_manifest_in_actual_ci_route(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None)
    assert policy.main() == 1
    assert "missing docs/acceptance/issue-602-runtime.json" in capsys.readouterr().err


@pytest.mark.parametrize("draft,body", [(False, ""), (True, "Closes #602")])
def test_incomplete_annual_issue_cannot_be_ready_or_closing(
    monkeypatch, tmp_path, draft, body
):
    install(monkeypatch, tmp_path, annual_manifest(), draft=draft, body=body)
    assert policy.main() == 1


def test_blocked_annual_issue_may_remain_draft(monkeypatch, tmp_path):
    install(monkeypatch, tmp_path, annual_manifest())
    assert policy.main() == 0


def test_legacy_schema_cannot_bypass_annual_checks(monkeypatch, tmp_path, capsys):
    manifest = _manifest()
    manifest.update(issue=602, status="VERIFIED", blockers=[])
    install(monkeypatch, tmp_path, manifest, draft=False, body="Closes #602")
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    assert policy.main() == 1
    assert "schema_version=2" in capsys.readouterr().err


def test_verified_annual_issue_requires_complete_evidence(monkeypatch, tmp_path):
    manifest = annual_manifest(verified=True)
    install(monkeypatch, tmp_path, manifest, draft=False, body="Closes #602")
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    assert policy.main() == 0
    manifest["checks"] = [
        c for c in manifest["checks"] if c["name"] != "new_year_holdout"
    ]
    install(monkeypatch, tmp_path, manifest, draft=False, body="Closes #602")
    assert policy.main() == 1


def test_equity_issue_actual_ci_route_requires_its_complete_service_evidence(
    monkeypatch, tmp_path
):
    manifest = annual_manifest(verified=True)
    manifest.update(issue=613, acceptance_profile=EQUITY_RECONCILIATION_PROFILE)
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in EQUITY_RECONCILIATION_CHECKS
    ]
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=613, draft=False, body="Closes #613")
    assert policy.main() == 0
    manifest["checks"] = [
        check
        for check in manifest["checks"]
        if check["name"] != "equity_scope_and_refusals"
    ]
    install(monkeypatch, tmp_path, manifest, issue=613, draft=False, body="Closes #613")
    assert policy.main() == 1
    manifest = _manifest()
    manifest.update(issue=613, status="VERIFIED", blockers=[])
    install(monkeypatch, tmp_path, manifest, issue=613, draft=False, body="Closes #613")
    assert policy.main() == 1


def test_equity_holdout_accepts_user_defined_unseen_issuer_or_year_only(
    monkeypatch, tmp_path
):
    assert "unseen_issuer_holdout" in ANNUAL_ADMISSION_CHECKS
    assert "unseen_issuer_or_year_holdout" in EQUITY_RECONCILIATION_CHECKS
    manifest = annual_manifest(verified=True)
    manifest.update(issue=613, acceptance_profile=EQUITY_RECONCILIATION_PROFILE)
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in EQUITY_RECONCILIATION_CHECKS
    ]
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=613, draft=False, body="Closes #613")
    assert policy.main() == 0
    manifest["checks"] = [
        check
        for check in manifest["checks"]
        if check["name"] != "unseen_issuer_or_year_holdout"
    ]
    install(monkeypatch, tmp_path, manifest, issue=613, draft=False, body="Closes #613")
    assert policy.main() == 1


CASH_REQUIRED_CHECKS = {
    "original_decimal_oracle",
    "source_identity",
    "strict_validation",
    "empty_store_publication",
    "unseen_issuer_or_year_holdout",
    "apple_microsoft_controls",
    "cash_scope_and_refusals",
    "required_input_comparator",
    "mapping_and_machine_authority",
    "release_canary_and_challenger",
    "immutable_historical_evidence",
    "deterministic_repeat",
    "immutable_read",
    "historical_replay",
    "restart_restore",
    "downstream_contract",
    "cost_and_uncertainty",
    "architecture",
    "ruff",
    "format",
    "types",
    "diff",
    "service_acceptance",
    "full_service_suite",
    "review",
}


def cash_manifest(*, verified=False):
    manifest = annual_manifest(verified=verified)
    manifest.update(issue=612, acceptance_profile="statement-cash-reconciliation-v1")
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in sorted(CASH_REQUIRED_CHECKS)
    ]
    return manifest


def test_cash_issue_requires_manifest_through_actual_ci_route(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None, issue=612)
    assert policy.main() == 1
    assert "missing docs/acceptance/issue-612-runtime.json" in capsys.readouterr().err


@pytest.mark.parametrize("draft,body", [(False, ""), (True, "Closes #612")])
def test_incomplete_cash_issue_cannot_be_ready_or_closing(
    monkeypatch, tmp_path, draft, body
):
    install(monkeypatch, tmp_path, cash_manifest(), issue=612, draft=draft, body=body)
    assert policy.main() == 1


def test_cash_issue_requires_every_acceptance_gate_through_ci_route(
    monkeypatch, tmp_path
):
    manifest = cash_manifest(verified=True)
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=612, draft=False, body="Closes #612")
    assert policy.main() == 0
    for name in CASH_REQUIRED_CHECKS:
        incomplete = json.loads(json.dumps(manifest))
        incomplete["checks"] = [
            check for check in incomplete["checks"] if check["name"] != name
        ]
        install(
            monkeypatch,
            tmp_path,
            incomplete,
            issue=612,
            draft=False,
            body="Closes #612",
        )
        assert policy.main() == 1, name


@pytest.mark.parametrize(
    "profile", [ANNUAL_ADMISSION_PROFILE, EQUITY_RECONCILIATION_PROFILE]
)
def test_cash_issue_cannot_borrow_another_issues_profile(
    monkeypatch, tmp_path, profile
):
    manifest = cash_manifest(verified=True)
    manifest["acceptance_profile"] = profile
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=612, draft=False, body="Closes #612")
    assert policy.main() == 1


def test_cash_issue_cannot_bypass_service_or_sec_contract(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    legacy = _manifest()
    legacy.update(issue=612, status="VERIFIED", blockers=[])
    install(monkeypatch, tmp_path, legacy, issue=612, draft=False, body="Closes #612")
    assert policy.main() == 1

    manifest = cash_manifest()
    manifest["sec_identity_required"] = False
    manifest["readiness"]["capabilities"]["identity_resolution_configured"] = False
    install(monkeypatch, tmp_path, manifest, issue=612)
    assert policy.main() == 1

    manifest["readiness"]["capabilities"]["identity_resolution_configured"] = True
    install(monkeypatch, tmp_path, manifest, issue=612)
    assert policy.main() == 1


DIRECT_REVENUE_CHECKS = CASH_REQUIRED_CHECKS - {
    "unseen_issuer_or_year_holdout",
    "apple_microsoft_controls",
    "cash_scope_and_refusals",
} | {
    "original_revenue_refusal",
    "direct_representation_holdout",
    "retained_income_cash_equity_controls",
    "complete_revenue_source_and_refusals",
}


def direct_revenue_manifest(*, verified=False):
    manifest = annual_manifest(verified=verified)
    manifest.update(issue=622, acceptance_profile="statement-direct-revenue-v1")
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in sorted(DIRECT_REVENUE_CHECKS)
    ]
    return manifest


def test_jurisdiction_issue_requires_complete_profile_through_ci_entrypoint(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None, issue=621)
    assert policy.main() == 1
    assert "issue-621-runtime.json" in capsys.readouterr().err
    manifest = annual_manifest()
    manifest.update(issue=621, acceptance_profile=ORIGINAL_JURISDICTION_PROFILE)
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in sorted(ORIGINAL_JURISDICTION_CHECKS)
    ]
    install(monkeypatch, tmp_path, manifest, issue=621)
    assert policy.main() == 0
    for check in ORIGINAL_JURISDICTION_CHECKS:
        broken = json.loads(json.dumps(manifest))
        broken["checks"] = [item for item in broken["checks"] if item["name"] != check]
        install(monkeypatch, tmp_path, broken, issue=621)
        assert policy.main() == 1
    for changes in (
        {"schema_version": 1},
        {"acceptance_profile": "automatic-annual-admission-v1"},
        {"sec_identity_required": False},
    ):
        broken = {**manifest, **changes}
        install(monkeypatch, tmp_path, broken, issue=621)
        assert policy.main() == 1


def test_provider_baseline_cannot_skip_required_gates_through_ci_entrypoint(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None, issue=625)
    assert policy.main() == 1
    assert "issue-625-runtime.json" in capsys.readouterr().err
    manifest = annual_manifest()
    manifest.update(issue=625, acceptance_profile=PROVIDER_BASELINE_PROFILE)
    template = manifest["checks"][0]
    manifest["checks"] = [
        {**template, "name": name} for name in sorted(PROVIDER_BASELINE_CHECKS)
    ]
    install(monkeypatch, tmp_path, manifest, issue=625)
    assert policy.main() == 0
    for check in PROVIDER_BASELINE_CHECKS:
        broken = json.loads(json.dumps(manifest))
        broken["checks"] = [item for item in broken["checks"] if item["name"] != check]
        install(monkeypatch, tmp_path, broken, issue=625)
        assert policy.main() == 1
    for changes in (
        {"schema_version": 1},
        {"acceptance_profile": "automatic-annual-admission-v1"},
        {"sec_identity_required": False},
    ):
        install(monkeypatch, tmp_path, {**manifest, **changes}, issue=625)
        assert policy.main() == 1
    install(monkeypatch, tmp_path, manifest, issue=625, draft=False, body="Closes #625")
    assert policy.main() == 1


def test_direct_revenue_issue_requires_manifest_through_actual_ci_route(
    monkeypatch, tmp_path, capsys
):
    install(monkeypatch, tmp_path, None, issue=622)
    assert policy.main() == 1
    assert "missing docs/acceptance/issue-622-runtime.json" in capsys.readouterr().err


@pytest.mark.parametrize("draft,body", [(False, ""), (True, "Closes #622")])
def test_incomplete_direct_revenue_issue_cannot_be_ready_or_closing(
    monkeypatch, tmp_path, draft, body
):
    install(
        monkeypatch,
        tmp_path,
        direct_revenue_manifest(),
        issue=622,
        draft=draft,
        body=body,
    )
    assert policy.main() == 1


def test_direct_revenue_issue_requires_every_gate_through_ci_route(
    monkeypatch, tmp_path
):
    manifest = direct_revenue_manifest(verified=True)
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=622, draft=False, body="Closes #622")
    assert policy.main() == 0
    for name in DIRECT_REVENUE_CHECKS:
        incomplete = json.loads(json.dumps(manifest))
        incomplete["checks"] = [c for c in incomplete["checks"] if c["name"] != name]
        install(
            monkeypatch,
            tmp_path,
            incomplete,
            issue=622,
            draft=False,
            body="Closes #622",
        )
        assert policy.main() == 1, name


@pytest.mark.parametrize(
    "profile",
    (
        "automatic-annual-admission-v1",
        "statement-cash-reconciliation-v1",
        "statement-equity-reconciliation-v1",
    ),
)
def test_direct_revenue_issue_cannot_borrow_another_profile(
    monkeypatch, tmp_path, profile
):
    manifest = direct_revenue_manifest(verified=True)
    manifest["acceptance_profile"] = profile
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    install(monkeypatch, tmp_path, manifest, issue=622, draft=False, body="Closes #622")
    assert policy.main() == 1


def test_direct_revenue_issue_cannot_bypass_schema_or_sec_contract(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(policy, "_verified_commit_errors", lambda *args: [])
    legacy = _manifest()
    legacy.update(issue=622, status="VERIFIED", blockers=[])
    install(monkeypatch, tmp_path, legacy, issue=622, draft=False, body="Closes #622")
    assert policy.main() == 1
    manifest = direct_revenue_manifest()
    manifest["sec_identity_required"] = False
    install(monkeypatch, tmp_path, manifest, issue=622)
    assert policy.main() == 1
