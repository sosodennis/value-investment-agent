"""Published fiscal statement reads and their bounded database execution owner."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from .fiscal_published import PublishedFiscalStatementReader
from .fiscal_read_contracts import FiscalReadRequestV2, FiscalReadResultV2
from .metadata import PostgresMetadataStore
from .source_errors import SnapshotError


class FiscalStatementsReaderPort(Protocol):
    def read(
        self, request: FiscalReadRequestV2, *, deadline_at: datetime
    ) -> FiscalReadResultV2: ...


@dataclass(frozen=True)
class PostgresFiscalStatementReads:
    metadata: PostgresMetadataStore
    factory: Callable[[], PublishedFiscalStatementReader]

    def read(
        self, request: FiscalReadRequestV2, *, deadline_at: datetime
    ) -> FiscalReadResultV2:
        return self.metadata._runner._run_fiscal(
            lambda: self.factory().read(request, deadline_at=deadline_at),
            deadline_at=deadline_at,
            expired=lambda: SnapshotError(
                "REQUEST_DEADLINE_EXCEEDED",
                "fiscal release deadline expired",
                retryable=True,
            ),
        )
