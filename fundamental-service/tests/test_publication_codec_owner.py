"""Characterize canonical publication codec imports."""

from importlib.util import find_spec

from fundamental_service.automatic_data_release import decode_release_manifest
from fundamental_service.release import publication_codec as release_codec
from fundamental_service.release.fiscal_release_recovery import (
    verify_publication_pair as recovery_verify,
)
from fundamental_service.release.fiscal_releases import (
    verify_publication_pair as fiscal_verify,
)


def test_publication_codec_callers_use_canonical_owner_imports():
    assert decode_release_manifest is release_codec.decode_release_manifest
    assert fiscal_verify is release_codec.verify_publication_pair
    assert recovery_verify is release_codec.verify_publication_pair
    assert release_codec.active_publication.__module__ == (
        "fundamental_service.release.publication_codec"
    )
    assert release_codec.__file__.endswith(
        "fundamental_service/release/publication_codec.py"
    )
    assert find_spec("fundamental_service.publication_codec") is None
