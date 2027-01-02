"""Verify source capture ownership and production callers."""

from pathlib import Path

from fundamental_service import (
    governance,
    public_acquisition,
    public_source,
    quote_capture,
)
from fundamental_service.capabilities.source import (
    api,
    public_source_catalog,
    source_capture,
)


def test_capture_and_catalog_implementations_live_in_source_capability():
    package_root = Path(api.__file__).parent
    assert package_root.name == "source"
    assert Path(source_capture.__file__).parent == package_root
    assert Path(public_source_catalog.__file__).parent == package_root

    assert source_capture.SourceCaptureRequest is api.SourceCaptureRequest
    assert source_capture.PublicSourceSpec is api.PublicSourceSpec
    assert public_source_catalog.PUBLIC_SOURCE_SPECS is api.PUBLIC_SOURCE_SPECS
    assert public_source_catalog.default_public_source_registrations is (
        api.default_public_source_registrations
    )


def test_production_capture_callers_use_the_source_capability_api():
    assert public_acquisition.SourceCaptureRequest is api.SourceCaptureRequest
    assert public_source.SourceCaptureRequest is api.SourceCaptureRequest
    assert public_source.default_public_source_registrations is (
        api.default_public_source_registrations
    )
    assert quote_capture.PublicSourceSpec is api.PublicSourceSpec
    assert quote_capture.default_public_source_registrations is (
        api.default_public_source_registrations
    )
    assert governance.PUBLIC_SOURCE_SPECS is api.PUBLIC_SOURCE_SPECS
