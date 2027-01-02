"""Verify source evidence and admission capability ownership."""

from pathlib import Path


def test_source_evidence_admission_implementations_and_legacy_identities():
    from fundamental_service import source_admission as legacy_admission
    from fundamental_service import source_admission_evidence as legacy_release_evidence
    from fundamental_service import source_evidence as legacy_source_evidence
    from fundamental_service.capabilities.source import api
    from fundamental_service.capabilities.source import source_admission
    from fundamental_service.capabilities.source import source_admission_evidence
    from fundamental_service.capabilities.source import source_evidence

    package_root = Path(api.__file__).parent
    assert package_root.name == "source"
    assert Path(source_evidence.__file__).parent == package_root
    assert Path(source_admission.__file__).parent == package_root
    assert Path(source_admission_evidence.__file__).parent == package_root

    assert legacy_source_evidence.RetainedSourceV1 is api.RetainedSourceV1
    assert legacy_source_evidence.SourceArtifactV1 is api.SourceArtifactV1
    assert legacy_admission.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert legacy_admission.SourceAdmissionV1 is api.SourceAdmissionV1
    assert legacy_admission.admit_reference_source is api.admit_reference_source
    assert legacy_admission.admit_macro_source is api.admit_macro_source
    assert (
        legacy_release_evidence.load_release_source_admissions
        is api.load_release_source_admissions
    )


def test_source_use_and_release_loader_enter_through_the_source_api():
    from fundamental_service import automatic_market_policy
    from fundamental_service import market_policy_deployment
    from fundamental_service import public_admission
    from fundamental_service import release_runner
    from fundamental_service import terminal_growth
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


def test_v76_pinned_legacy_callers_keep_the_same_source_contract_objects():
    from fundamental_service import app
    from fundamental_service import automatic_data_release
    from fundamental_service import equity_award_evidence
    from fundamental_service import issuer_classification
    from fundamental_service import preparation_runner
    from fundamental_service import sec_classification_source
    from fundamental_service import sec_jurisdiction_source
    from fundamental_service import statement_issuer_scope
    from fundamental_service.capabilities.source import api

    assert app.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert automatic_data_release.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert equity_award_evidence.SourceUsePolicyV1 is api.SourceUsePolicyV1
    assert issuer_classification.RetainedSourceV1 is api.RetainedSourceV1
    assert preparation_runner.SourceAdmissionV1 is api.SourceAdmissionV1
    assert sec_classification_source.RetainedSourceV1 is api.RetainedSourceV1
    assert sec_jurisdiction_source.SourceArtifactV1 is api.SourceArtifactV1
    assert statement_issuer_scope.RetainedSourceV1 is api.RetainedSourceV1
