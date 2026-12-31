"""Exercise acceptance resource checks with the installed service dependencies."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "scripts"))

import acceptance_service_preflight as preflight


@pytest.fixture
def sec_resource_runtime(tmp_path):
    from fundamental_service.arelle_parser import _directory_hash

    assets = {}
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("FUNDAMENTAL_")
    }
    root = Path(__file__).parents[2]
    env.update(
        PYTHONPATH=os.pathsep.join(
            str(root / path)
            for path in ("fundamental-service/src", "finance-agent-core")
        ),
        PYTHONDONTWRITEBYTECODE="1",
        FUNDAMENTAL_SERVICE_TOKEN="preflight-test-token",
        FUNDAMENTAL_SERVICE_DATA_ROOT=str(tmp_path / "data"),
        FUNDAMENTAL_SERVICE_DATABASE_URL="postgresql+asyncpg://fixture:fixture@127.0.0.1:9/fixture",
        FUNDAMENTAL_SEC_USER_AGENT="Preflight fixture fixture@example.test",
        FUNDAMENTAL_SEC_TAXONOMY_MANIFEST_ID="fixture-taxonomy",
        FUNDAMENTAL_SEC_TAXONOMY_VERSION="us-gaap-2025",
        FUNDAMENTAL_SEC_SUPPORTED_FILING_YEARS="2026",
        FUNDAMENTAL_SEC_SUPPORTED_FILING_FORMS="10-K",
    )
    for name, prefix in (
        ("taxonomy", "FUNDAMENTAL_SEC_TAXONOMY_CACHE"),
        ("edgar", "FUNDAMENTAL_SEC_EDGAR_PLUGIN"),
        ("xule", "FUNDAMENTAL_SEC_XULE_PLUGIN"),
    ):
        directory = tmp_path / name
        directory.mkdir()
        assets[name] = directory / "fixture.txt"
        assets[name].write_bytes(name.encode())
        env[prefix + "_DIR"] = str(directory)
        env[prefix + "_SHA256"] = _directory_hash(directory)
    for name in ("dqc", "catalog"):
        assets[name] = tmp_path / (name + ".zip")
        assets[name].write_bytes(name.encode())
    env["FUNDAMENTAL_SEC_DQC_RULESET_PATH"] = str(assets["dqc"])
    env["FUNDAMENTAL_SEC_DQC_RULESET_SHA256"] = hashlib.sha256(b"dqc").hexdigest()
    catalog = tmp_path / "catalog.json"
    catalog.write_text(
        json.dumps(
            {
                "bindings": [
                    {
                        "taxonomy_namespace": "http://fasb.org/us-gaap/2025",
                        "path": str(assets["catalog"]),
                        "sha256": hashlib.sha256(b"catalog").hexdigest(),
                    }
                ]
            }
        )
    )
    env["FUNDAMENTAL_SEC_DQC_RULESET_CATALOG_PATH"] = str(catalog)
    return assets, env


def test_fresh_runtime_reports_intact_sec_resource_pins(sec_resource_runtime):
    _, env = sec_resource_runtime
    result = subprocess.run(
        [sys.executable, "-c", preflight.CONTAINER_SEC_RESOURCES],
        env=env,
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(result.stdout) == {
        "taxonomy_cache_sha256": env["FUNDAMENTAL_SEC_TAXONOMY_CACHE_SHA256"],
        "edgar_plugin_sha256": env["FUNDAMENTAL_SEC_EDGAR_PLUGIN_SHA256"],
        "xule_plugin_sha256": env["FUNDAMENTAL_SEC_XULE_PLUGIN_SHA256"],
        "dqc_ruleset_sha256": env["FUNDAMENTAL_SEC_DQC_RULESET_SHA256"],
        "historical_dqc_sha256": None,
    }


@pytest.mark.parametrize(
    ("resource", "reason"),
    [
        ("taxonomy", "pinned SEC taxonomy cache hash does not match"),
        ("edgar", "pinned EDGAR validation plugin hash does not match"),
        ("xule", "pinned XULE validation plugin hash does not match"),
        ("dqc", "pinned DQC ruleset hash does not match"),
        ("catalog", "pinned DQC taxonomy ruleset hash does not match"),
    ],
    ids=["taxonomy", "edgar", "xule", "dqc", "catalog"],
)
@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_fresh_runtime_check_rejects_changed_sec_resources(
    sec_resource_runtime, resource, reason, damage
):
    assets, env = sec_resource_runtime
    if damage == "missing":
        assets[resource].unlink()
        if resource == "dqc":
            reason = "pinned DQC ruleset is unavailable"
    else:
        assets[resource].write_bytes(b"changed resource content")
    result = subprocess.run(
        [sys.executable, "-c", preflight.CONTAINER_SEC_RESOURCES],
        env=env,
        capture_output=True,
        timeout=30,
    )
    assert result.returncode != 0
    assert not result.stdout
    assert result.stderr.decode().splitlines()[-1] == f"ValueError: {reason}"
