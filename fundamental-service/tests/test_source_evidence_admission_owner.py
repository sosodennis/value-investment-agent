"""Verify source evidence and admission capability ownership."""

from pathlib import Path


def test_source_evidence_and_admission_implementations_use_the_public_api():
    from fundamental_service.capabilities.source import (
        api,
        source_admission,
        source_admission_evidence,
        source_evidence,
    )

    package_root = Path(api.__file__).parent
    assert package_root.name == "source"
    assert Path(source_evidence.__file__).parent == package_root
    assert Path(source_admission.__file__).parent == package_root
    assert Path(source_admission_evidence.__file__).parent == package_root

    assert source_evidence.RetainedSourceV1 is api.RetainedSourceV1
    assert source_evidence.SourceArtifactV1 is api.SourceArtifactV1
    assert source_admission.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert source_admission.SourceAdmissionV1 is api.SourceAdmissionV1
    assert source_admission.admit_reference_source is api.admit_reference_source
    assert source_admission.admit_macro_source is api.admit_macro_source
    assert source_admission_evidence.load_release_source_admissions is (
        api.load_release_source_admissions
    )


def test_source_use_and_release_loader_enter_through_the_source_api():
    from fundamental_service import (
        automatic_market_policy,
        market_policy_deployment,
        public_admission,
        release_runner,
        terminal_growth,
    )
    from fundamental_service.capabilities.source import api

    assert automatic_market_policy.SourceAdmissionV1 is api.SourceAdmissionV1
    assert market_policy_deployment.load_release_source_admissions is (
        api.load_release_source_admissions
    )
    assert public_admission.SourceAdmissionV1 is api.SourceAdmissionV1
    assert release_runner.load_release_source_admissions is (
        api.load_release_source_admissions
    )
    assert terminal_growth.SourceAdmissionV1 is api.SourceAdmissionV1


def test_pinned_composition_callers_use_canonical_source_contract_objects():
    from fundamental_service import (
        app,
        automatic_data_release,
        equity_award_evidence,
        issuer_classification,
        preparation_runner,
        sec_classification_source,
        sec_jurisdiction_source,
        statement_issuer_scope,
    )
    from fundamental_service.capabilities.source import api

    assert app.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert automatic_data_release.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert equity_award_evidence.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert issuer_classification.RetainedSourceV1 is api.RetainedSourceV1
    assert preparation_runner.SourceAdmissionV1 is api.SourceAdmissionV1
    assert sec_classification_source.RetainedSourceV1 is api.RetainedSourceV1
    assert sec_jurisdiction_source.SourceArtifactV1 is api.SourceArtifactV1
    assert statement_issuer_scope.RetainedSourceV1 is api.RetainedSourceV1
