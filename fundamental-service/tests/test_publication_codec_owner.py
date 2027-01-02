"""Characterize canonical publication codec imports."""

from importlib.util import find_spec
from importlib import import_module

from fundamental_service.release import publication_codec as release_codec


def test_publication_codec_callers_use_canonical_owner_imports():
    assert not hasattr(
        import_module("fundamental_service.automatic_data_release"),
        "decode_release_manifest",
    )
    assert not hasattr(
        import_module("fundamental_service.release.fiscal_release_recovery"),
        "verify_publication_pair",
    )
    assert not hasattr(
        import_module("fundamental_service.release.fiscal_releases"),
        "verify_publication_pair",
    )
    assert release_codec.active_publication.__module__ == (
        "fundamental_service.release.publication_codec"
    )
    assert release_codec.__file__.endswith(
        "fundamental_service/release/publication_codec.py"
    )
    assert find_spec("fundamental_service.publication_codec") is None
