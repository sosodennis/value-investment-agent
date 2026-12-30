"""Stable source-plane failures shared by low-level source owners."""

from __future__ import annotations


class SnapshotError(RuntimeError):
    """Stable source-plane failures exposed to callers and operational logs."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        evidence_ref: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.evidence_ref = evidence_ref
