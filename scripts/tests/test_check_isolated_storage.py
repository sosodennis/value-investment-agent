from __future__ import annotations

import importlib.util
from pathlib import Path


def checker():
    path = Path(__file__).resolve().parents[1] / "docker/check_isolated_storage.py"
    spec = importlib.util.spec_from_file_location("check_isolated_storage", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check


def test_copied_external_database_is_rejected_before_a_new_project_starts():
    check = checker()
    config = {
        "name": "value-investment-agent-502-fundamental",
        "services": {
            "fundamental-postgres": {
                "volumes": [
                    {
                        "type": "volume",
                        "source": "postgres-data",
                        "target": "/var/lib/postgresql/data",
                    }
                ]
            }
        },
        "volumes": {
            "postgres-data": {
                "name": "value-investment-agent-497-fundamental_postgres-data",
                "external": True,
            }
        },
    }
    assert check(config, config["name"]) == [
        "service fundamental-postgres writable volume postgres-data is not isolated to this Compose project"
    ]
    config["volumes"]["postgres-data"] = {
        "name": "value-investment-agent-502-fundamental_postgres-data"
    }
    assert check(config, config["name"]) == []


def test_read_only_retained_volume_does_not_authorize_a_writable_variant():
    check = checker()
    mount = {
        "type": "volume",
        "source": "retained",
        "target": "/evidence",
        "read_only": True,
    }
    config = {
        "name": "issue502",
        "services": {"reader": {"volumes": [mount]}},
        "volumes": {"retained": {"name": "retained-originals", "external": True}},
    }
    assert check(config, "issue502") == []
    mount["read_only"] = False
    assert check(config, "issue502")


def test_unresolved_anonymous_volume_and_wrong_project_are_refused():
    check = checker()
    config = {
        "name": "other",
        "services": {"db": {"volumes": [{"type": "volume", "target": "/data"}]}},
        "volumes": {},
    }
    assert len(check(config, "issue502")) == 2
