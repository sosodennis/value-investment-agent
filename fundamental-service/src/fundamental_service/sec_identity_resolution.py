"""Resolve and compare issuer identities from independently captured SEC sources."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING

from .contracts import IdentityResolutionRequestV1, IdentityV1
from .issuer_identity import resolve_issuer_cik, resolve_issuer_identity

if TYPE_CHECKING:
    from .original_issuer import OriginalIssuerIdentityV1


def _comparable_name(name: str) -> str:
    return re.sub(r"(?<=\w)\.$", "", " ".join(name.split()).casefold())


def matches_original_issuer(
    identity: IdentityV1, original: OriginalIssuerIdentityV1
) -> bool:
    return (
        identity.issuer_id == original.issuer_id
        and identity.reporting_basis == original.reporting_basis
        and identity.currency == original.currency
        and _comparable_name(identity.issuer_name)
        == _comparable_name(original.issuer_name)
    )


def resolve_sec_issuer_identity(
    request: IdentityResolutionRequestV1,
    *,
    ticker_directory: object,
    submissions: object,
    companyfacts: object,
) -> IdentityV1:
    """Apply presentation normalization only to the three SEC issuer name fields."""
    resolve_issuer_cik(request, ticker_directory=ticker_directory)
    assert isinstance(ticker_directory, Mapping)
    key, record = next(
        (key, record)
        for key, record in ticker_directory.items()
        if isinstance(record, Mapping)
        and isinstance(record.get("ticker"), str)
        and record["ticker"].strip().upper() == request.ticker
    )
    original_name = record.get("title")

    identity = resolve_issuer_identity(
        request,
        ticker_directory={key: _with_comparable_name(record, "title")},
        submissions=_with_comparable_name(submissions, "name"),
        companyfacts=_with_comparable_name(companyfacts, "entityName"),
    )
    assert isinstance(original_name, str)
    return identity.model_copy(update={"issuer_name": original_name.strip()})


def _with_comparable_name(source: object, field: str) -> object:
    if not isinstance(source, Mapping) or not isinstance(source.get(field), str):
        return source
    return {**source, field: _comparable_name(source[field])}
