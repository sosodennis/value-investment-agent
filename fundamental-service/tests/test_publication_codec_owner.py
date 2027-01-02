"""Characterize the release-owned publication codec boundary."""

from fundamental_service import publication_codec as compatibility_codec
from fundamental_service.automatic_data_release import decode_release_manifest
from fundamental_service.fiscal_release_recovery import (
    verify_publication_pair as recovery_verify,
)
from fundamental_service.fiscal_releases import verify_publication_pair as fiscal_verify
from fundamental_service.release import publication_codec as release_codec


def test_public_release_callers_use_release_owned_codec_identity():
    assert (
        compatibility_codec.verify_publication_pair
        is release_codec.verify_publication_pair
    )
    assert compatibility_codec.active_publication is release_codec.active_publication
    assert decode_release_manifest is release_codec.decode_release_manifest
    assert fiscal_verify is release_codec.verify_publication_pair
    assert recovery_verify is release_codec.verify_publication_pair
    assert release_codec.__file__.endswith(
        "fundamental_service/release/publication_codec.py"
    )
