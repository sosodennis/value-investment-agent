import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fundamental_service import fiscal_release_runner as runner
from fundamental_service.metadata import PostgresMetadataStore
from fundamental_service.release.fiscal_release_runtime import (
    FiscalReleaseOrderV2,
    FiscalReleaseRuntime,
)
from fundamental_service.serialization import canonical_bytes
from fundamental_service.source_errors import SnapshotError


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
    async def refuse(
        order_id: str, deadline_at: datetime, *, work_seconds: float = 120
    ) -> bytes:
        raise failure

    monkeypatch.setattr(runner, "_run", refuse)
    monkeypatch.setattr("sys.argv", ["fiscal-release", "release-order"])
    assert runner.main() == 1
    output = capsys.readouterr()
    assert json.loads(output.out)["error"]["code"] == expected_code
    assert output.err == ""
    assert "invalid deployment" not in output.out
    assert "unavailable storage" not in output.out


def test_publish360_passes_one_absolute_deadline_to_owner(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    received: list[tuple[datetime, float]] = []

    async def refuse(
        order_id: str, deadline_at: datetime, *, work_seconds: float = 120
    ) -> bytes:
        received.append((deadline_at, work_seconds))
        raise SnapshotError("OWNER_REACHED", "protected owner reached")

    monkeypatch.setattr(runner, "_run", refuse)
    monkeypatch.setattr(
        "sys.argv", ["fiscal-release", "publish-order", "--deadline-seconds", "360"]
    )
    before = datetime.now(UTC)
    assert runner.main() == 1
    after = datetime.now(UTC)
    assert len(received) == 1
    deadline, work_seconds = received[0]
    assert work_seconds == 360
    assert before + timedelta(seconds=360) <= deadline <= after + timedelta(seconds=360)
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "OWNER_REACHED"


@pytest.mark.parametrize("seconds", ["0", "-1", "361", "nan", "inf"])
def test_release_cli_refuses_unapproved_budget_before_owner(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    seconds: str,
) -> None:
    async def unexpected(*args: object, **kwargs: object) -> bytes:
        raise AssertionError("invalid budget reached owner")

    monkeypatch.setattr(runner, "_run", unexpected)
    monkeypatch.setattr(
        "sys.argv", ["fiscal-release", "publish-order", "--deadline-seconds", seconds]
    )
    with pytest.raises(SystemExit) as failure:
        runner.main()
    assert failure.value.code == 2
    assert "deadline-seconds must be within" in capsys.readouterr().err


def test_extended_budget_refuses_actual_activation_order_before_storage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    now = datetime.now(UTC)
    reference = {
        "artifact_id": "synthetic-boundary",
        "content_hash": "a" * 64,
        "media_type": "application/json",
        "role": "synthetic-boundary",
    }
    order = FiscalReleaseOrderV2.model_validate_json(
        canonical_bytes(
            {
                "order_id": "activate-order",
                "audience": "synthetic-boundary",
                "installation_digest": "b" * 64,
                "configuration_digest": "c" * 64,
                "issuance": {"origin_id": "00000000-0000-0000-0000-000000000001"},
                "approved": {
                    "candidate_ref": {
                        **reference,
                        "role": "fiscal-statement-candidate-v3",
                    },
                    "decision_ref": {
                        **reference,
                        "role": "fiscal-display-decision-v3",
                    },
                },
                "verification_run_id": "synthetic-boundary",
                "operation": "activate",
                "activation": {
                    "profile_id": "synthetic-boundary",
                    "manifest_digest": "d" * 64,
                    "expected_revision": 0,
                    "operation": "activate",
                    "command_id": "activate-order",
                    "actor_id": "synthetic-boundary",
                    "organization_id": "synthetic-boundary",
                    "correlation_id": "synthetic-boundary",
                    "reason": "Check existing activation cap",
                },
                "valid_from": now,
                "valid_until": now + timedelta(hours=1),
            }
        )
    )
    raw = canonical_bytes(order)
    monkeypatch.setattr(
        "fundamental_service.release.fiscal_release_runtime.protected_release_file",
        lambda *args, **kwargs: raw,
    )
    runtime = object.__new__(FiscalReleaseRuntime)
    runtime.installation = SimpleNamespace(
        orders_directory=tmp_path,
        reader=SimpleNamespace(deployment_uid=os.getuid()),
    )
    with pytest.raises(ValueError, match="requires a protected publish order"):
        runtime._apply_owned(
            "activate-order", deadline_at=now + timedelta(seconds=360), work_seconds=360
        )
