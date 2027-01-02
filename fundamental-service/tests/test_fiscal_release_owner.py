"""Verify fiscal release lifecycle implementation ownership."""

from importlib.util import find_spec
from pathlib import Path


def test_fiscal_release_implementations_live_in_release_package():
    from fundamental_service.release import (
        fiscal_release_recovery,
        fiscal_release_runtime,
        fiscal_releases,
    )
    from fundamental_service.release.fiscal_release_runtime import (
        _RetainedCanaryAdapter,
    )

    package_root = Path(fiscal_releases.__file__).parent
    assert package_root.name == "release"
    assert Path(fiscal_release_runtime.__file__).parent == package_root
    assert Path(fiscal_release_recovery.__file__).parent == package_root
    assert fiscal_releases.FiscalReleaseReader.__module__ == (
        "fundamental_service.release.fiscal_releases"
    )
    assert fiscal_releases.FiscalReleaseService.__module__ == (
        "fundamental_service.release.fiscal_releases"
    )
    assert fiscal_release_runtime.FiscalReleaseRuntime.__module__ == (
        "fundamental_service.release.fiscal_release_runtime"
    )
    assert fiscal_release_runtime.configured_fiscal_release_reader.__module__ == (
        "fundamental_service.release.fiscal_release_runtime"
    )
    assert _RetainedCanaryAdapter.__module__ == (
        "fundamental_service.release.fiscal_release_runtime"
    )
    assert fiscal_release_recovery.verify_retained_fiscal_publication.__module__ == (
        "fundamental_service.release.fiscal_release_recovery"
    )
    assert find_spec("fundamental_service.fiscal_releases") is None
    assert find_spec("fundamental_service.fiscal_release_runtime") is None
    assert find_spec("fundamental_service.fiscal_release_recovery") is None
