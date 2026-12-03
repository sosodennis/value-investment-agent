from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "docker/inspect_project_mounts.py"
PROJECT = "value-investment-agent-test-mounts"
A, B, C = ("a" * 64, "b" * 64, "c" * 64)
SECRET = "SECRET_SENTINEL_DO_NOT_PUBLISH"
FAKE_DOCKER = r"""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ['FAKE_LOG'], 'a') as log:
    log.write(json.dumps(args) + '\n')
data = json.loads(Path(os.environ['FAKE_DATA']).read_text())
if args[:1] == ['--context']:
    args = args[2:]
if args[:2] == ['context', 'show']:
    if data.get('fail_context'):
        print('SECRET_SENTINEL_DO_NOT_PUBLISH', file=sys.stderr)
        sys.exit(1)
    print('' if data.get('empty_context') else 'fixture-context')
elif args[:1] == ['info']:
    if data.get('fail_info'):
        sys.exit(1)
    marker = Path(os.environ['FAKE_LOG'] + '.info')
    identity = 'changed-daemon' if marker.exists() and data.get('daemon_change') else 'fixture-daemon'
    marker.touch()
    print(json.dumps({} if data.get('bad_info') else {'id': identity, 'server_version': '29.0'}))
elif args[:1] == ['ps']:
    marker = Path(os.environ['FAKE_LOG'] + '.listed')
    ids = data.get('ids', [item['id'] for item in data['containers']])
    if marker.exists():
        ids = data.get('final_ids', ids)
    marker.touch()
    if data.get('fail_list'):
        print('SECRET_SENTINEL_DO_NOT_PUBLISH', file=sys.stderr)
        sys.exit(1)
    print('\n'.join(ids))
elif args[:2] == ['container', 'inspect']:
    if data.get('fail_inspect'):
        print('SECRET_SENTINEL_DO_NOT_PUBLISH', file=sys.stderr)
        sys.exit(1)
    if data.get('malformed_json'):
        print('SECRET_SENTINEL_DO_NOT_PUBLISH')
    else:
        requested = set(args[args.index('--format') + 2:])
        for item in data['containers']:
            if item['id'] in requested or data.get('wrong_identity'):
                print(json.dumps(item))
else:
    sys.exit('forbidden command: ' + repr(args))
"""


def mount(kind, source, target, rw=True):
    return {
        "Type": kind,
        "Source": source,
        "Name": source if kind == "volume" else "",
        "Destination": target,
        "RW": rw,
    }


def fixture():
    return {
        "containers": [
            {
                "id": A,
                "state": "running",
                "project": PROJECT,
                "service": "source",
                "mounts": [
                    mount("volume", "named", "/named"),
                    mount("volume", "0123456789abcdef", "/data"),
                    mount("volume", "named", "/second", False),
                    mount("bind", "/private/fixture", "/bind", False),
                ],
                "Env": [SECRET],
                "Labels": {"private": SECRET},
            },
            {
                "id": B,
                "state": "exited",
                "project": "other-project",
                "service": "reader",
                "mounts": [
                    mount("volume", "named", "/shared", False),
                    mount("bind", SECRET, "/unrelated-private-mount"),
                ],
            },
            {
                "id": C,
                "state": "created",
                "project": None,
                "service": None,
                "mounts": [
                    mount("volume", "named", "/unlabeled"),
                    mount("bind", "/private/fixture", "/same-bind"),
                ],
            },
        ]
    }


class ProjectMountInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        docker = self.root / "docker"
        docker.write_text(FAKE_DOCKER)
        docker.chmod(0o755)
        self.data = fixture()
        self.connection_env = {}

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        (self.root / "calls.listed").unlink(missing_ok=True)
        (self.root / "calls.info").unlink(missing_ok=True)
        path = self.root / "fixture.json"
        path.write_text(json.dumps(self.data))
        env = {
            **os.environ,
            "PATH": f"{self.root}:{os.environ['PATH']}",
            "FAKE_DATA": str(path),
            "FAKE_LOG": str(self.root / "calls"),
        }
        env.pop("DOCKER_HOST", None)
        env.pop("DOCKER_CONTEXT", None)
        env.update(self.connection_env)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def observe(self):
        result = self.run_cli("--project", PROJECT)
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        return result, json.loads(result.stdout)

    def assert_inventory(self, report):
        resources = {(r["type"], r["source"]): r for r in report["resources"]}
        self.assertEqual(
            set(resources),
            {
                ("volume", "named"),
                ("volume", "0123456789abcdef"),
                ("bind", "/private/fixture"),
            },
        )
        edges = {
            (
                r["type"],
                r["source"],
                ref["container_id"],
                ref["target"],
                ref["read_write"],
            )
            for r in report["resources"]
            for ref in r["references"]
        }
        self.assertEqual(
            edges,
            {
                ("volume", "named", A, "/named", True),
                ("volume", "named", A, "/second", False),
                ("volume", "named", B, "/shared", False),
                ("volume", "named", C, "/unlabeled", True),
                ("volume", "0123456789abcdef", A, "/data", True),
                ("bind", "/private/fixture", A, "/bind", False),
                ("bind", "/private/fixture", C, "/same-bind", True),
            },
        )
        self.assertEqual(
            {
                c["id"]: (c["state"], c["project"], c["service"])
                for c in report["containers"]
            },
            {
                A: ("running", PROJECT, "source"),
                B: ("exited", "other-project", "reader"),
                C: ("created", None, None),
            },
        )
        self.assertEqual(report["target_container_ids"], [A])
        self.assertTrue(all(r["ownership"] == "unknown" for r in resources.values()))
        self.assertTrue(
            all(
                r["allocation_kind"] == "unknown"
                for r in resources.values()
                if r["type"] == "volume"
            )
        )

    def test_complete_actual_mounts_and_all_references(self):
        result, report = self.observe()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(report["status"], "complete")
        self.assert_inventory(report)
        self.assertEqual(report["runtime"]["daemon_id"], "fixture-daemon")
        self.assertTrue(report["findings"])
        calls = [
            json.loads(line) for line in (self.root / "calls").read_text().splitlines()
        ]
        for call in calls:
            if call[:1] == ["--context"]:
                call = call[2:]
            self.assertTrue(
                call[:2] in [["context", "show"], ["container", "inspect"]]
                or call[0] in ["info", "ps"],
                call,
            )
            self.assertNotIn(
                "--filter", call
            )  # all containers, including stopped/unlabeled

    def test_identity_oracle_rejects_equal_count_substitutions_and_missing_edges(self):
        _, report = self.observe()
        self.assert_inventory(report)
        for mutation in ("resource", "container", "missing"):
            changed = copy.deepcopy(report)
            if mutation == "resource":
                changed["resources"][0]["source"] = "wrong-resource"
            elif mutation == "container":
                changed["resources"][0]["references"][0]["container_id"] = "d" * 64
            else:
                changed["resources"][0]["references"].pop()
            with self.assertRaises(AssertionError):
                self.assert_inventory(changed)

    def test_no_targets_is_distinct_and_not_a_volume_absence_claim(self):
        self.data["containers"] = []
        result, report = self.observe()
        self.assertEqual(result.returncode, 3)
        self.assertEqual(report["status"], "no_target_containers")
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["resources"], [])
        self.assertTrue(report["limitations"])

    def test_failures_never_become_successful_empty_inventory(self):
        variants = [
            dict(fail_context=True),
            dict(empty_context=True),
            dict(fail_info=True),
            dict(bad_info=True),
            dict(daemon_change=True),
            dict(fail_list=True),
            dict(fail_inspect=True),
            dict(malformed_json=True),
            dict(final_ids=[A, C]),
            dict(ids=[A, B, C, "d" * 64]),
            dict(ids=[A, B], wrong_identity=True),
        ]
        for variant in variants:
            with self.subTest(variant=variant):
                self.data = {**fixture(), **variant}
                result, report = self.observe()
                self.assertEqual(result.returncode, 1)
                self.assertEqual(report["status"], "incomplete")
                self.assertTrue(report["errors"])

    def test_missing_inspect_fields_are_incomplete(self):
        for field in ("mounts", "state", "project", "service"):
            with self.subTest(field=field):
                self.data = fixture()
                del self.data["containers"][0][field]
                result, report = self.observe()
                self.assertEqual(result.returncode, 1)
                self.assertEqual(report["status"], "incomplete")
        for field in ("Name", "Destination", "RW", "Type"):
            with self.subTest(mount_field=field):
                self.data = fixture()
                del self.data["containers"][0]["mounts"][0][field]
                result, report = self.observe()
                self.assertEqual(result.returncode, 1)
                self.assertTrue(report["errors"])

    def test_connection_selection_is_reported_without_host_credentials(self):
        for connection, host_override in (
            ({"DOCKER_HOST": "tcp://private:password@fixture:2375"}, True),
            (
                {
                    "DOCKER_HOST": "tcp://private:password@fixture:2375",
                    "DOCKER_CONTEXT": "fixture-context",
                },
                False,
            ),
        ):
            with self.subTest(connection=connection):
                self.connection_env = connection
                result, report = self.observe()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(report["runtime"]["host_override"], host_override)
                self.assertNotIn("password", result.stdout + result.stderr)

    def test_tmpfs_is_not_a_persistent_resource_and_unsupported_mount_is_incomplete(
        self,
    ):
        self.data["containers"][0]["mounts"].append(mount("tmpfs", "", "/scratch"))
        result, report = self.observe()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_inventory(report)
        self.data["containers"][0]["mounts"].append(
            mount("unsupported", "unknown", "/other")
        )
        result, report = self.observe()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(report["status"], "incomplete")

    def test_project_required_and_mutating_options_rejected_before_docker(self):
        for args in (
            [],
            ["--project", "BAD"],
            ["--project", PROJECT, "--delete"],
            ["--project", PROJECT, "--confirm-retired"],
        ):
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "calls").exists())


if __name__ == "__main__":
    unittest.main()
