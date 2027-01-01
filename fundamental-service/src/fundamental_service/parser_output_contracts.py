"""Source-owned data contracts for extracted XBRL facts."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ParsedXbrlFactV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    concept: str = Field(min_length=1)
    namespace_uri: str | None = None
    value: str
    context_id: str = Field(min_length=1)
    unit: str | None = None
    decimals: str | None = None
    entity_scheme: str | None = None
    entity_identifier: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    instant: date | None = None
    dimensions: tuple[tuple[str, str], ...] = ()
    dimension_namespace_uris: tuple[tuple[str, str | None, str | None], ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    is_numeric: bool = False
    scale: int = 0
    consolidation_scope: str = "unknown"
    security_scope: str = "unknown"

    @model_validator(mode="after")
    def dimension_namespaces_match_context(self) -> "ParsedXbrlFactV1":
        if self.dimension_namespace_uris and (
            tuple(item[0] for item in self.dimension_namespace_uris)
            != tuple(sorted(axis for axis, _ in self.dimensions))
            or len({item[0] for item in self.dimension_namespace_uris})
            != len(self.dimension_namespace_uris)
        ):
            raise ValueError("dimension namespaces must cover the exact context axes")
        return self
