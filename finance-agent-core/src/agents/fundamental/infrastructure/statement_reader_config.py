from __future__ import annotations

import os

from pydantic import TypeAdapter

from src.agents.fundamental.application.statement_reader_contracts import (
    StatementHealthPublicationV1,
    StatementPeerPublicationV1,
    StatementSegmentPublicationV1,
)
from src.shared.artifacts.statement_read_artifact import (
    StatementEditionV2,
)


def load_statement_reader_editions() -> tuple[StatementEditionV2, ...]:
    editions = TypeAdapter(tuple[StatementEditionV2, ...]).validate_json(
        os.getenv("FUNDAMENTAL_STATEMENT_EDITIONS_V2", "[]")
    )
    if len({edition.edition_id for edition in editions}) != len(editions):
        raise ValueError("Statement edition selectors must be unique")
    return editions


def load_statement_health_publications() -> tuple[StatementHealthPublicationV1, ...]:
    return TypeAdapter(tuple[StatementHealthPublicationV1, ...]).validate_json(
        os.getenv("FUNDAMENTAL_STATEMENT_HEALTH_PUBLICATIONS_V1", "[]")
    )


def load_statement_segment_publications() -> tuple[StatementSegmentPublicationV1, ...]:
    return TypeAdapter(tuple[StatementSegmentPublicationV1, ...]).validate_json(
        os.getenv("FUNDAMENTAL_STATEMENT_SEGMENT_PUBLICATIONS_V1", "[]")
    )


def load_statement_peer_publications() -> tuple[StatementPeerPublicationV1, ...]:
    return TypeAdapter(tuple[StatementPeerPublicationV1, ...]).validate_json(
        os.getenv("FUNDAMENTAL_STATEMENT_PEER_PUBLICATIONS_V1", "[]")
    )
