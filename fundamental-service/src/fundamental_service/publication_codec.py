"""Compatibility imports for the release-owned publication codec.

New production callers must import from ``fundamental_service.release``. This
module preserves the historical import path and object identity for external
callers while the implementation belongs to the release owner.
"""

from .release.publication_codec import (
    ActivePublication,
    PublicationManifest,
    PublicationVerification,
    active_publication,
    decode_release_manifest,
    decode_release_verification,
    require_publication_pair,
    verify_fiscal_signature,
    verify_publication_pair,
)

__all__ = [
    "ActivePublication",
    "PublicationManifest",
    "PublicationVerification",
    "active_publication",
    "decode_release_manifest",
    "decode_release_verification",
    "require_publication_pair",
    "verify_fiscal_signature",
    "verify_publication_pair",
]
