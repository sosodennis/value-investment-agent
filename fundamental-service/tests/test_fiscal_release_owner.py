"""Verify fiscal release lifecycle implementation ownership."""

from pathlib import Path


def test_fiscal_release_implementations_live_in_release_package():
    from fundamental_service import fiscal_release_recovery as legacy_recovery
    from fundamental_service import fiscal_release_runtime as legacy_runtime
    from fundamental_service import fiscal_releases as legacy_releases
    from fundamental_service.release import fiscal_release_recovery
    from fundamental_service.release import fiscal_release_runtime
    from fundamental_service.release import fiscal_releases
    from fundamental_service.release.fiscal_release_runtime import (
        _RetainedCanaryAdapter,
    )

    package_root = Path(fiscal_releases.__file__).parent
    assert package_root.name == "release"
    assert Path(fiscal_release_runtime.__file__).parent == package_root
    assert Path(fiscal_release_recovery.__file__).parent == package_root
    assert legacy_releases.FiscalReleaseReader is fiscal_releases.FiscalReleaseReader
    assert legacy_releases.FiscalReleaseService is fiscal_releases.FiscalReleaseService
    assert (
        legacy_runtime.FiscalReleaseRuntime
        is fiscal_release_runtime.FiscalReleaseRuntime
    )
    assert legacy_runtime.configured_fiscal_release_reader is (
        fiscal_release_runtime.configured_fiscal_release_reader
    )
    assert legacy_runtime._RetainedCanaryAdapter is _RetainedCanaryAdapter
    assert legacy_recovery.verify_retained_fiscal_publication is (
        fiscal_release_recovery.verify_retained_fiscal_publication
    )
