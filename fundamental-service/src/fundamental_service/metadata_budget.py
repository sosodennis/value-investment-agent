"""Deadline scopes shared by metadata transactions and their callers."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from .source_errors import SnapshotError


@dataclass(frozen=True)
class _MetadataBudget:
    remaining: Callable[[], float]
    expired: Callable[[], SnapshotError]

    def check(self) -> float:
        remaining = self.remaining()
        if remaining <= 0:
            raise self.expired()
        return remaining


_metadata_budget: ContextVar[_MetadataBudget | None] = ContextVar(
    "metadata_operation_budget", default=None
)


@contextmanager
def metadata_operation_budget(
    remaining: Callable[[], float], expired: Callable[[], SnapshotError]
) -> Iterator[None]:
    """Apply a caller deadline to metadata work submitted within this scope."""
    parent = _metadata_budget.get()

    def remaining_with_parent() -> float:
        return min(parent.check(), remaining()) if parent is not None else remaining()

    token = _metadata_budget.set(_MetadataBudget(remaining_with_parent, expired))
    try:
        yield
    finally:
        _metadata_budget.reset(token)


def _check_metadata_budget() -> None:
    if (budget := _metadata_budget.get()) is not None:
        budget.check()
