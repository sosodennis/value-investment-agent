"""Shared read-only inputs for the #639 candidate and installed replays."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from fundamental_service.retained_annual_mapping import (
    RetainedAnnualMappingCertificateV1,
    RetainedAnnualMappingPolicy,
    _APPROVED,
    retained_annual_mapping_policy,
)
from fundamental_service.serialization import canonical_bytes, sha256_digest


EVIDENCE_DIR = Path(__file__).resolve().parent
BASELINE_DIR = Path(
    "/Users/denniswong/.codex/issue-evidence/621/qualification/25076247"
)
FIXTURE_REPORT = Path(
    "/Users/denniswong/.codex/issue-evidence/495/"
    "issue556-retained-policy-fixture-inventory/report.json"
)
FIXTURE_SHA256 = "ba1300687edaca89a4ada92b9d728c6e50f913b69ba68fdd0f1b921250d2a1dd"
RECORDMAP_SHA256 = "709b3995909097519ad884d097f5e243976d15ad4562bc81b8cc2c9933b03e42"
ORIGINAL_CERTIFICATE_SHA256 = (
    "78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8"
)
QUALIFICATION_602_SHA256 = (
    "c75076e004cd44cc83df2cbdd8823886dd780f31d861968626b440a8b0605711"
)
PREDECESSOR_RESOURCE_NAME = "retained-annual-mapping-31b-execution-621.json"
CANDIDATE_RESOURCE_NAME = "retained-annual-mapping-31b-execution-500-v9.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_json(path: Path) -> Any:
    return json.loads(path.read_bytes())


def run_root() -> Path:
    configured = os.environ.get("ISSUE500_QUALIFICATION_ROOT")
    require(
        configured is not None,
        "set ISSUE500_QUALIFICATION_ROOT to the frozen run directory",
    )
    return Path(configured).resolve()


def repository_root() -> Path:
    repository = Path.cwd().resolve()
    expected_source = repository / "fundamental-service/src/fundamental_service"
    import fundamental_service

    require(
        Path(fundamental_service.__file__).resolve().parent == expected_source,
        "fundamental_service is not imported from the selected repository worktree",
    )
    return repository


def verify_frozen_source(*, require_candidate_revision: bool) -> dict[str, str]:
    root = run_root()
    repository = repository_root()
    package_root = repository / "fundamental-service/src/fundamental_service"
    freeze = read_json(root / "source-freeze.json")
    executing = read_json(root / "executing-sources-frozen.json")
    current_revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repository, text=True
    ).strip()
    if require_candidate_revision:
        require(
            current_revision == freeze["candidate_revision"],
            "candidate source revision differs from the frozen source revision",
        )
    current = {name: sha256_file(package_root / name) for name in executing}
    require(
        current == executing,
        "an executing source changed after its qualification freeze",
    )
    require(
        sha256_digest(executing) == freeze["executing_closure_digest"],
        "frozen source closure digest differs",
    )
    module_names = {
        "automatic_mapping": "automatic_mapping.py",
        "statement_cash": "statement_cash.py",
        "statement_cash_membership": "statement_cash_membership.py",
        "statement_profiles": "statement_profiles.py",
        "statement_releases": "statement_releases.py",
    }
    module_identity: dict[str, dict[str, str]] = {}
    for module_name, relative_path in module_names.items():
        module = importlib.import_module(f"fundamental_service.{module_name}")
        module_path = Path(module.__file__).resolve()
        expected_path = (package_root / relative_path).resolve()
        require(
            module_path == expected_path,
            f"{module_name} imported from an unexpected path",
        )
        require(
            sha256_file(module_path) == executing[relative_path],
            f"{module_name} imported bytes differ from the frozen closure",
        )
        module_identity[module_name] = {
            "path": str(module_path),
            "sha256": executing[relative_path],
        }
    from fundamental_service.statement_profiles import (
        annual_statement_profile,
        statement_executable_digest,
    )

    executable_digest = statement_executable_digest()
    profile = annual_statement_profile(executable_digest=executable_digest)
    require(
        profile.cash_policy == "source-primary-cash-relations-v2",
        "candidate does not load the source-primary-cash-relations-v2 profile",
    )
    identity = {
        "protocol": "issue639-retained-annual-code-identity-v1",
        "repository_revision": current_revision,
        "modules": module_identity,
        "statement_executable_digest": executable_digest,
        "profile_id": profile.profile_id,
        "cash_policy": profile.cash_policy,
    }
    # Candidate evidence keeps its original identity receipt. The installed
    # replay runs after the resource/loader commit, so its repository revision
    # necessarily differs from the candidate source freeze. Keep that
    # post-install identity in the official subdirectory instead of trying to
    # overwrite the candidate receipt.
    identity_path = (
        root / "code-identity.json"
        if require_candidate_revision
        else root / "official" / "code-identity.json"
    )
    write_once(identity_path, canonical_bytes(identity) + b"\n")
    return executing


def policy_inputs(*, official: bool) -> tuple[Any, dict[str, str], Any]:
    executing = verify_frozen_source(require_candidate_revision=not official)
    repository = repository_root()
    package_root = repository / "fundamental-service/src/fundamental_service"
    certificate_path = package_root / "resources/retained-annual-mapping-31b.json"
    certificate_raw = certificate_path.read_bytes()
    require(
        sha256_bytes(certificate_raw) == ORIGINAL_CERTIFICATE_SHA256,
        "original retained annual certificate changed",
    )
    certificate = RetainedAnnualMappingCertificateV1.model_validate_json(
        certificate_raw
    )
    require(
        certificate.source_revision == "31b2483d064e5aee8b3ea6bc79e391eeec6ae7a5",
        "original retained annual source revision changed",
    )

    if official:
        installed = package_root / "resources" / CANDIDATE_RESOURCE_NAME
        candidate_resource = run_root() / "final-resource.json"
        require(
            installed.read_bytes() == candidate_resource.read_bytes(),
            "installed #632 qualification differs from the final resource bytes",
        )
        policy = retained_annual_mapping_policy()
    else:
        candidate_certificate = certificate.model_copy(
            update={
                "executing_sources": executing,
                "executing_closure_digest": sha256_digest(executing),
            }
        )
        policy = RetainedAnnualMappingPolicy(
            candidate_certificate,
            approval=_APPROVED,
            executing_sources=executing,
        )
    return certificate, executing, policy


def output_dir(*, official: bool) -> Path:
    destination = run_root() / ("official" if official else "candidate")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def write_once(path: Path, content: bytes) -> None:
    if path.exists():
        require(
            path.read_bytes() == content,
            f"refusing to replace existing evidence {path}",
        )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def retained_inventory() -> tuple[dict[str, Any], Path]:
    fixture_raw = FIXTURE_REPORT.read_bytes()
    require(
        sha256_bytes(fixture_raw) == FIXTURE_SHA256,
        "retained #495 inventory hash changed",
    )
    inventory = json.loads(fixture_raw)
    recordmap = Path(inventory["recordmap"]["path"])
    require(
        sha256_file(recordmap) == RECORDMAP_SHA256 == inventory["recordmap"]["sha256"],
        "retained #495 artifact record map changed",
    )
    baseline_input = read_json(BASELINE_DIR / "candidate/qualification-input.json")
    require(
        {
            identity: sha256_file(Path(item["path"]))
            for identity, item in inventory["batches"].items()
        }
        == baseline_input["batch_inputs"],
        "retained #495 batch input set differs from the latest #621 qualification",
    )
    require(
        {case["case"] for case in inventory["cases"]}
        == {"aapl-current", "aapl-historical", "msft-current", "msft-historical"},
        "retained #495 historical case inventory changed",
    )
    return inventory, recordmap


def artifact_reader(recordmap: Path) -> Any:
    from fundamental_service.replay import ArtifactRecordV1

    storage_root = recordmap.parent.parent
    records: dict[str, ArtifactRecordV1] = {}
    for line in recordmap.read_text().splitlines():
        row = json.loads(line)
        dependencies = json.loads(row[3]) if isinstance(row[3], str) else row[3]
        records[row[0]] = ArtifactRecordV1(
            artifact_id=row[0],
            content_hash=row[1],
            media_type=row[2],
            dependency_hashes=tuple(dependencies),
            status=row[4],
            retention=row[5],
        )

    class Reader:
        def __init__(self) -> None:
            self.reads: list[str] = []

        def get(self, key: str) -> ArtifactRecordV1:
            return records[key]

        def read(self, key: str) -> bytes:
            return self.read_bounded_checked(key, before=lambda _: 128 * 1024 * 1024)[1]

        def read_bounded_checked(self, key: str, *, before: Any) -> tuple[Any, bytes]:
            self.reads.append(key)
            record = self.get(key)
            maximum = before(record)
            suffix = ".json" if record.media_type == "application/json" else ".bin"
            path = (
                storage_root
                / "content"
                / record.content_hash[:2]
                / f"{record.content_hash}{suffix}"
            )
            raw = path.read_bytes()
            require(len(raw) <= maximum, f"retained artifact exceeds read bound: {key}")
            require(
                sha256_bytes(raw) == record.content_hash,
                f"retained artifact hash mismatch: {key}",
            )
            return record, raw

    return Reader()


def artifact_content(recordmap: Path) -> Any:
    storage_root = recordmap.parent.parent

    class Content:
        def get(self, content_hash: str, *, media_type: str) -> bytes:
            suffix = ".json" if media_type == "application/json" else ".bin"
            path = (
                storage_root / "content" / content_hash[:2] / f"{content_hash}{suffix}"
            )
            raw = path.read_bytes()
            require(
                sha256_bytes(raw) == content_hash, "retained content blob hash mismatch"
            )
            return raw

    return Content()


def write_candidate_result(name: str, value: Any, *, official: bool) -> None:
    from fundamental_service.serialization import canonical_bytes

    write_once(output_dir(official=official) / name, canonical_bytes(value))
