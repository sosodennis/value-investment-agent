"""Record collection and per-phase outcomes for the Fundamental Service CI trial."""

from __future__ import annotations

import json
import os
from pathlib import Path
from time import perf_counter

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--fundamental-suite-receipt", type=Path)
    parser.addoption("--fundamental-suite-shard", type=int, default=0)


def pytest_configure(config: pytest.Config) -> None:
    output = config.getoption("--fundamental-suite-receipt")
    if output is not None:
        config.pluginmanager.register(
            SuiteReceipt(output, config.getoption("--fundamental-suite-shard"))
        )


class SuiteReceipt:
    def __init__(self, output: Path, shard: int) -> None:
        self.output = output
        self.shard = shard
        self.started = perf_counter()
        self.collection_seconds = 0.0
        self.reports: list[dict[str, object]] = []

    @pytest.hookimpl(wrapper=True)
    def pytest_collection(self):
        started = perf_counter()
        try:
            return (yield)
        finally:
            self.collection_seconds = perf_counter() - started

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        reason: str | None = None
        if hasattr(report, "wasxfail"):
            reason = str(report.wasxfail)
        elif report.skipped and isinstance(report.longrepr, tuple):
            reason = report.longrepr[2]
        self.reports.append(
            {
                "node": report.nodeid,
                "phase": report.when,
                "outcome": report.outcome,
                "reason": reason,
                "seconds": report.duration,
            }
        )

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        receipt = {
            "identity": [
                os.getenv(name)
                for name in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")
            ],
            "shard": self.shard,
            "exit_status": int(exitstatus),
            "seconds": perf_counter() - self.started,
            "collection_seconds": self.collection_seconds,
            "collected": [item.nodeid for item in session.items],
            "reports": self.reports,
        }
        self.output.write_text(json.dumps(receipt, separators=(",", ":")) + "\n")
