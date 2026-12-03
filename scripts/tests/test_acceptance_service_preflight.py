from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

import acceptance_service_preflight as preflight
import validate_issue_acceptance_policy as policy
from test_validate_acceptance_manifest import service_manifest
from test_validate_acceptance_manifest import health_manifest
from validate_acceptance_manifest import acceptance_metadata_path


def test_content_addressed_report_repeat_preserves_bytes_and_mtime(tmp_path):
    report = {"commit": "f" * 40, "input_digest": "a" * 64, "output_digest": "b" * 64}
    first = preflight.publish(tmp_path, report)
    path = Path(first["path"])
    before = path.stat().st_mtime_ns
    second = preflight.publish(tmp_path, report)
    assert first["sha256"] == second["sha256"]
    assert first["wrote"] is True and second["wrote"] is False
    assert path.stat().st_mtime_ns == before
    assert list(tmp_path.iterdir()) == [path]
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="content digest"):
        preflight.publish(tmp_path, report)


def test_source_comparison_includes_health_mapping_registry(
    tmp_path, monkeypatch, capsys
):
    import hashlib
    import importlib.metadata

    root = "fundamental-service/src/fundamental_service"
    relative = "resources/health-input-registry-v1.json"
    bodies = {"owner.py": b"pass\n", relative: b'{"mapping":"reviewed"}\n'}
    expected = {name: hashlib.sha256(raw).hexdigest() for name, raw in bodies.items()}

    def run(command, results):
        if command[1] == "ls-tree":
            return (
                "\n".join(
                    root + "/" + path for path in [*bodies, "resources/unrelated.json"]
                )
            ).encode()
        path = command[-1].split(":", 1)[1].removeprefix(root + "/")
        return bodies[path]

    monkeypatch.setattr(preflight, "run", run)
    inventory = {
        "repository_path": root,
        "file_count": 2,
        "sha256": preflight.digest(expected),
    }
    assert preflight.source_files("f" * 40, inventory, []) == expected
    for path, body in bodies.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    monkeypatch.setattr(importlib.metadata, "version", lambda _: "test")
    monkeypatch.setattr(sys, "argv", ["probe", str(tmp_path)])
    exec(preflight.CONTAINER_SOURCE, {})
    assert json.loads(capsys.readouterr().out)["files"] == expected
    (tmp_path / relative).write_bytes(b'{"mapping":"changed"}\n')
    exec(preflight.CONTAINER_SOURCE, {})
    actual = json.loads(capsys.readouterr().out)["files"]
    assert actual != expected and actual["owner.py"] == expected["owner.py"]


def test_health_preflight_checks_exact_runtime_without_composing_source_engine(
    monkeypatch,
):
    from io import StringIO

    manifest = health_manifest()
    service = manifest["runtime"]["fundamental"]
    container = {
        "Image": service["image_id"],
        "NetworkSettings": {"Networks": {name: {} for name in service["networks"]}},
        "Mounts": [{"Type": "volume", "Name": name} for name in service["volumes"]],
    }
    monkeypatch.setattr(preflight, "check_resource", lambda *_: None)
    monkeypatch.setattr(preflight, "check_git", lambda *_: manifest["commit"])
    contexts = []

    def compose(value, results, **kwargs):
        contexts.append(kwargs.get("require_sec", False))
        return ["docker", "compose"]

    monkeypatch.setattr(preflight, "compose_context", compose)
    monkeypatch.setattr(
        preflight, "check_container", lambda *_: ("container", container)
    )
    monkeypatch.setattr(preflight, "source_files", lambda *_: {"source.py": "digest"})

    def run(command, results):
        if command[:2] == ["docker", "exec"]:
            assert preflight.CONTAINER_SEC_RESOURCES not in command
            return json.dumps(
                {
                    "files": {"source.py": "digest"},
                    "runtime_pins": service["runtime_pins"],
                }
            ).encode()
        return b"{}"

    monkeypatch.setattr(preflight, "run", run)
    monkeypatch.setattr(
        preflight,
        "urlopen",
        lambda *_args, **_kwargs: StringIO(
            '{"status":"ready","capabilities":{"identity_resolution_configured":false}}'
        ),
    )
    report = preflight.verify(manifest)
    assert (
        report["output"]["status"] == "pass"
        and report["output"]["sec_resources"] is None
    )
    assert contexts == [False]
    # Container source mismatch remains a hard gate with this profile.
    monkeypatch.setattr(preflight, "source_files", lambda *_: {"source.py": "changed"})
    with pytest.raises(ValueError, match="installed Fundamental source differs"):
        preflight.verify(manifest)


def test_service_policy_gates_361_without_weakening_previous_scopes(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "docs/acceptance").mkdir(parents=True)
    path = tmp_path / "docs/acceptance/issue-361-runtime.json"
    manifest = service_manifest()
    manifest["branch"] = "codex/issue-361-replay-evidence"
    path.write_text(json.dumps(manifest))
    event = tmp_path / "event.json"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_HEAD_REF", "codex/issue-361-replay-evidence")
    for draft, body, expected in [
        (True, "Refs #361", 0),
        (False, "Refs #361", 1),
        (True, "Closes #361", 1),
    ]:
        event.write_text(json.dumps({"pull_request": {"draft": draft, "body": body}}))
        assert policy.main() == expected
    assert "outside fundamental sequence" not in capsys.readouterr().out
    monkeypatch.setenv("GITHUB_HEAD_REF", "codex/issue-355-forward-reference")
    legacy = service_manifest()
    legacy["issue"] = 355
    (path.parent / "issue-355-runtime.json").write_text(json.dumps(legacy))
    assert policy.main() == 1
    assert "schema_version=1" in capsys.readouterr().err


def test_post_verification_metadata_cannot_include_code_or_other_issues():
    assert acceptance_metadata_path(
        "docs/acceptance/issue-361-evidence/report/abc.json.gz", 361
    )
    assert not acceptance_metadata_path(
        "docs/acceptance/issue-361-evidence/helper.py", 361
    )
    assert not acceptance_metadata_path("docs/acceptance/issue-355-acceptance.md", 361)
    assert not acceptance_metadata_path(
        "docs/acceptance/issue-361-evidence/../other.md", 361
    )
    assert not acceptance_metadata_path(
        "docs/acceptance/issue-355-evidence/report/abc.json.gz", 355
    )


def test_git_gate_rejects_implementation_changes_and_dirty_tree(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def git(*args):
        return subprocess.check_output(
            ["git", *args], stderr=subprocess.DEVNULL, text=True
        ).strip()

    git("init", "-b", "codex/issue-361-test")
    git("config", "user.email", "fixture@example.test")
    git("config", "user.name", "Fixture")
    (tmp_path / "source.py").write_text("pass\n")
    git("add", ".")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD")
    manifest = service_manifest()
    manifest.update(branch="codex/issue-361-test", commit=base)
    manifest["runtime"]["worktree"] = str(tmp_path)
    assert preflight.check_git(manifest, []) == base
    (tmp_path / "source.py").write_text("raise RuntimeError\n")
    with pytest.raises(ValueError, match="command failed"):
        preflight.check_git(manifest, [])
    git("add", ".")
    git("commit", "-m", "implementation")
    with pytest.raises(ValueError, match="implementation files"):
        preflight.check_git(manifest, [])


def test_running_service_requires_exact_config_health_project_and_binding(monkeypatch):
    service = service_manifest()["runtime"]["fundamental"]
    container = {
        "Config": {
            "Labels": {
                "com.docker.compose.project": service["compose_project"],
                "com.docker.compose.service": service["service"],
                "com.docker.compose.config-hash": "a" * 64,
            }
        },
        "State": {"Running": True, "Health": {"Status": "healthy"}},
    }
    binding = "127.0.0.1:18890"

    def run(command, results):
        if command[:2] == ["docker", "inspect"]:
            return json.dumps([container]).encode()
        if "--hash" in command:
            return f"fundamental-service {'a' * 64}".encode()
        if "port" in command:
            return binding.encode()
        return b"fixture-fundamental-service-1\n"

    monkeypatch.setattr(preflight, "run", run)
    assert (
        preflight.check_container(service, service, ["docker", "compose"], [])[0]
        == "fixture-fundamental-service-1"
    )
    binding = "0.0.0.0:18890"
    with pytest.raises(ValueError, match="recorded host and port"):
        preflight.check_container(service, service, ["docker", "compose"], [])
    binding = "127.0.0.1:18890"
    container["Config"]["Labels"]["com.docker.compose.config-hash"] = "b" * 64
    with pytest.raises(ValueError, match="different Compose configuration"):
        preflight.check_container(service, service, ["docker", "compose"], [])
    container["Config"]["Labels"]["com.docker.compose.config-hash"] = "a" * 64
    container["State"]["Health"]["Status"] = "starting"
    with pytest.raises(ValueError, match="not healthy"):
        preflight.check_container(service, service, ["docker", "compose"], [])


def test_shared_resource_requires_declared_compose_owner_and_exact_identity(
    monkeypatch,
):
    service = service_manifest()["runtime"]["fundamental"]
    service["resource_ownership"] = {
        "networks": {
            "retained_default": {
                "owner_project": "retained",
                "inspect_identity": {"Id": "network-id"},
            }
        }
    }
    resource = {
        "Name": "retained_default",
        "Id": "network-id",
        "Labels": {"com.docker.compose.project": "retained"},
    }
    monkeypatch.setattr(preflight, "run", lambda *_: json.dumps([resource]).encode())
    resolved = [
        {
            "name": service["compose_project"],
            "networks": {"shared": {"external": True, "name": "retained_default"}},
        }
    ]
    preflight.check_resource("network", "retained_default", service, resolved, [])
    resource["Id"] = "recreated-network"
    with pytest.raises(ValueError, match="inspect identity"):
        preflight.check_resource("network", "retained_default", service, resolved, [])
    resource["Id"] = "network-id"
    resource["Labels"]["com.docker.compose.project"] = "other"
    with pytest.raises(ValueError, match="recorded Compose project"):
        preflight.check_resource("network", "retained_default", service, resolved, [])
    resource["Labels"]["com.docker.compose.project"] = "retained"
    resolved[0]["networks"]["shared"]["external"] = False
    with pytest.raises(ValueError, match="explicitly external"):
        preflight.check_resource("network", "retained_default", service, resolved, [])


def test_unlabelled_external_volume_requires_exact_creation_identity(monkeypatch):
    service = service_manifest()["runtime"]["fundamental"]
    identity = {
        "CreatedAt": "2026-12-02T00:00:00Z",
        "Driver": "local",
        "Scope": "local",
    }
    service["resource_ownership"] = {
        "volumes": {"config-v3": {"owner_project": None, "inspect_identity": identity}}
    }
    resource = {"Name": "config-v3", "Labels": None, **identity}
    monkeypatch.setattr(preflight, "run", lambda *_: json.dumps([resource]).encode())
    resolved = [
        {
            "name": service["compose_project"],
            "volumes": {"config": {"name": "config-v3", "external": True}},
        }
    ]
    preflight.check_resource("volume", "config-v3", service, resolved, [])
    resource["CreatedAt"] = "2026-12-03T00:00:00Z"
    with pytest.raises(ValueError, match="inspect identity"):
        preflight.check_resource("volume", "config-v3", service, resolved, [])


def test_dependency_context_checks_env_digest_before_docker(tmp_path, monkeypatch):
    env = tmp_path / "db.env"
    env.write_text("DB_NAME=retained\n")
    context = {
        "compose_project": "retained",
        "compose_files": [str(tmp_path / "db.yml")],
        "env_files": [{"path": str(env), "sha256": "a" * 64}],
    }
    monkeypatch.setattr(
        preflight, "run", lambda *_: pytest.fail("must reject before Docker")
    )
    with pytest.raises(ValueError, match="env file digest changed"):
        preflight.compose_context(context, [])


def test_external_dependency_uses_its_recorded_compose_project_and_config(monkeypatch):
    service = service_manifest()["runtime"]["fundamental"]
    dependency = service["dependencies"][0]
    context = {"compose_project": "retained"}
    compose = ["docker", "compose", "-p", "retained", "-f", "/tmp/db.yml"]
    container = {
        "Config": {
            "Labels": {
                "com.docker.compose.project": "retained",
                "com.docker.compose.service": dependency["service"],
                "com.docker.compose.config-hash": "config-hash",
            }
        },
        "State": {"Running": True, "Health": {"Status": "healthy"}},
    }
    calls = []

    def run(command, results):
        calls.append(command)
        if command[:2] == ["docker", "inspect"]:
            return json.dumps([container]).encode()
        assert command[: len(compose)] == compose
        if "--hash" in command:
            return f"{dependency['service']} config-hash".encode()
        if "port" in command:
            return f"{dependency['published_host']}:{dependency['published_port']}".encode()
        return b"retained-db-1\n"

    monkeypatch.setattr(preflight, "run", run)
    preflight.check_container(context, dependency, compose, [])
    container["Config"]["Labels"]["com.docker.compose.project"] = service[
        "compose_project"
    ]
    with pytest.raises(ValueError, match="another Compose project"):
        preflight.check_container(context, dependency, compose, [])
    container["Config"]["Labels"]["com.docker.compose.project"] = "retained"
    container["Config"]["Labels"]["com.docker.compose.config-hash"] = "changed"
    with pytest.raises(ValueError, match="different Compose configuration"):
        preflight.check_container(context, dependency, compose, [])
