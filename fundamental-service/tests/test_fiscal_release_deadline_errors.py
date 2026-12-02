import json
from datetime import UTC, datetime, timedelta

import pytest

from fundamental_service import fiscal_release_runner as runner
from fundamental_service.fiscal_release_runtime import FiscalReleaseRuntime
from fundamental_service.metadata import PostgresMetadataStore
from fundamental_service.snapshots import SnapshotError


def test_expired_release_refuses_before_configuration_or_database_access() -> None:
    metadata = PostgresMetadataStore(
        "postgresql://unused@127.0.0.1:1/unused", auto_migrate=False
    )
    runtime = object.__new__(FiscalReleaseRuntime)
    runtime.metadata = metadata
    try:
        with pytest.raises(SnapshotError) as failure:
            runtime.apply(
                "expired-release", deadline_at=datetime.now(UTC) - timedelta(seconds=1)
            )
        assert failure.value.code == "REQUEST_DEADLINE_EXCEEDED"
        assert failure.value.retryable is True
    finally:
        metadata.close()


@pytest.mark.parametrize(
    ("failure", "expected_code"),
    [
        (
            SnapshotError(
                "REQUEST_DEADLINE_EXCEEDED",
                "fiscal release deadline expired",
                retryable=True,
            ),
            "REQUEST_DEADLINE_EXCEEDED",
        ),
        (ValueError("invalid deployment"), "FISCAL_RELEASE_UNAVAILABLE"),
        (OSError("unavailable storage"), "FISCAL_RELEASE_UNAVAILABLE"),
    ],
)
def test_release_cli_distinguishes_deadline_from_other_refusals(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: Exception,
    expected_code: str,
) -> None:
    async def refuse(order_id: str, deadline_at: datetime) -> bytes:
        raise failure

    monkeypatch.setattr(runner, "_run", refuse)
    monkeypatch.setattr("sys.argv", ["fiscal-release", "release-order"])
    assert runner.main() == 1
    output = capsys.readouterr()
    assert json.loads(output.out)["error"]["code"] == expected_code
    assert output.err == ""
    assert "invalid deployment" not in output.out
    assert "unavailable storage" not in output.out
