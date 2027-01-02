"""Shared, identity-checked inputs for the #500 candidate and installed replays."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from fundamental_service.retained_annual_mapping import (
    _APPROVED,
    RetainedAnnualMappingCertificateV1,
    RetainedAnnualMappingPolicy,
    retained_annual_mapping_policy,
)
from fundamental_service.serialization import canonical_bytes, sha256_digest

EVIDENCE_DIR = Path(__file__).resolve().parent
FIXTURE_SHA256 = "ba1300687edaca89a4ada92b9d728c6e50f913b69ba68fdd0f1b921250d2a1dd"
RECORDMAP_SHA256 = "709b3995909097519ad884d097f5e243976d15ad4562bc81b8cc2c9933b03e42"
ORIGINAL_CERTIFICATE_SHA256 = (
    "78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8"
)
QUALIFICATION_602_SHA256 = (
    "c75076e004cd44cc83df2cbdd8823886dd780f31d861968626b440a8b0605711"
)
PREDECESSOR_RESOURCE_NAME = "retained-annual-mapping-31b-execution-500-v79.json"
CANDIDATE_RESOURCE_NAME = "retained-annual-mapping-31b-execution-500-v80.json"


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


def replay_input_locator() -> dict[str, Any]:
    configured = os.environ.get("ISSUE500_REPLAY_INPUT_LOCATOR")
    require(
        configured is not None,
        "set ISSUE500_REPLAY_INPUT_LOCATOR to a local locator for retained inputs",
    )
    locator = read_json(Path(configured).resolve())
    require(
        locator.get("protocol") == "issue500-replay-input-locator-v1",
        "retained input locator protocol differs",
    )
    return locator


def input_path(*parts: str) -> Path:
    return run_root().joinpath("inputs", *parts)


def baseline_input_path() -> Path:
    return input_path("issue621", "qualification-input.json")


def external_file_path(locator: dict[str, Any], item: dict[str, Any]) -> Path:
    key = item["locator_key"]
    if key in {"fixture_report", "recordmap", "data_release_manifests"}:
        return Path(locator[key]).resolve()
    if key in {"batch_inputs", "operator_inputs"}:
        return Path(locator[key][item["subkey"]]).resolve()
    raise AssertionError(f"unsupported replay input locator key {key}")


def data_release_manifests_path() -> Path:
    return Path(replay_input_locator()["data_release_manifests"]).resolve()


def fixture_report_path() -> Path:
    return Path(replay_input_locator()["fixture_report"]).resolve()


def artifact_content_root() -> Path:
    locator = replay_input_locator()
    content_root = Path(locator["artifact_content_root"]).resolve()
    require(content_root.is_dir(), "configured artifact content root is unavailable")
    return content_root


def verify_external_content_inputs() -> dict[str, Any]:
    manifest = read_json(run_root() / "replay-input-manifest.json")
    locator = replay_input_locator()
    external_ids = {item["id"] for item in manifest["external_files"]}
    expected_external_ids = {
        "fixture_report",
        "recordmap",
        "data_release_manifests",
        *(f"batch_input:{key}" for key in locator["batch_inputs"]),
        *(f"operator_input:{key}" for key in locator["operator_inputs"]),
    }
    require(
        external_ids == expected_external_ids and len(external_ids) == 27,
        "retained external input manifest is incomplete or duplicated",
    )
    require(
        manifest["external_file_count"] == len(manifest["external_files"]),
        "retained external input count differs from its manifest",
    )
    root = run_root()
    readset = read_json(root / "inputs/issue495/content-readset.json")
    expected_content = {
        item["path"]: (item["size"], item["path"].split("/")[-1].split(".")[0])
        for item in readset["objects"]
    }
    actual_content = {
        item["path"]: (item["size"], item["sha256"])
        for item in manifest["external_content_objects"]
    }
    require(
        actual_content == expected_content
        and len(actual_content) == len(readset["objects"]) == 78,
        "retained content object manifest differs from the frozen read set",
    )
    require(
        manifest["external_content_object_count"] == len(actual_content)
        and manifest["external_content_bytes"]
        == sum(size for size, _ in actual_content.values()),
        "retained content object count or byte total differs",
    )
    expected_local_paths = {
        path.relative_to(root).as_posix()
        for path in (root / "inputs").rglob("*")
        if path.is_file()
    }
    actual_local_paths = {item["path"] for item in manifest["local_inputs"]}
    require(
        actual_local_paths == expected_local_paths
        and len(actual_local_paths) == len(manifest["local_inputs"]),
        "retained local input manifest is incomplete or duplicated",
    )
    for item in manifest["external_files"]:
        path = external_file_path(locator, item)
        require(path.is_file(), f"missing retained external input {item['id']}")
        require(
            path.stat().st_size == item["size"],
            f"size mismatch for retained external input {item['id']}",
        )
        require(
            sha256_file(path) == item["sha256"],
            f"hash mismatch for retained external input {item['id']}",
        )
    content_root = artifact_content_root()
    for item in manifest["local_inputs"]:
        path = run_root() / item["path"]
        require(path.is_file(), f"missing retained local input {item['path']}")
        require(
            path.stat().st_size == item["size"], f"size mismatch for {item['path']}"
        )
        require(
            sha256_file(path) == item["sha256"], f"hash mismatch for {item['path']}"
        )
    for item in manifest["external_content_objects"]:
        path = content_root / item["path"]
        require(path.is_file(), f"missing retained content object {item['path']}")
        require(
            path.stat().st_size == item["size"], f"size mismatch for {item['path']}"
        )
        require(
            sha256_file(path) == item["sha256"], f"hash mismatch for {item['path']}"
        )
    return manifest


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
        "automatic_mapping_evidence": "automatic_mapping_evidence.py",
        "mapping_computation": "mapping_computation.py",
        "statement_cash": "statement_cash.py",
        "statement_cash_membership": "statement_cash_membership.py",
        "statement_profiles": "statement_profiles.py",
        "statement_releases": "statement_releases.py",
        "content_publication": "content_publication.py",
        "snapshots": "snapshots.py",
        "source_errors": "source_errors.py",
        "metadata": "metadata.py",
        "metadata_budget": "metadata_budget.py",
        "quarterly_accounting_contracts": "quarterly_accounting_contracts.py",
        "quarterly_capital_fact_set": "quarterly_capital_fact_set.py",
        "quarterly_mapping": "quarterly_mapping.py",
        "arelle_parser": "arelle_parser.py",
        "award_disclosures": "award_disclosures.py",
        "parser_output_contracts": "parser_output_contracts.py",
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
            "path": module_path.relative_to(repository).as_posix(),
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
        "retained_annual_mapping_loader_sha256": sha256_file(
            package_root / "retained_annual_mapping.py"
        ),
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
        candidate_resource = run_root() / "candidate-resource.json"
        require(
            installed.read_bytes() == candidate_resource.read_bytes(),
            "installed V80 candidate qualification differs from the final resource bytes",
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
    if not content.endswith(b"\n"):
        content = content + b"\n"
    if path.exists():
        require(
            path.read_bytes() == content,
            f"refusing to replace existing evidence {path}",
        )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def retained_inventory() -> tuple[dict[str, Any], Path]:
    verify_external_content_inputs()
    locator = replay_input_locator()
    fixture_raw = Path(locator["fixture_report"]).read_bytes()
    require(
        sha256_bytes(fixture_raw) == FIXTURE_SHA256,
        "retained #495 inventory hash changed",
    )
    inventory = json.loads(fixture_raw)
    recordmap = Path(locator["recordmap"]).resolve()
    require(
        sha256_file(recordmap) == RECORDMAP_SHA256 == inventory["recordmap"]["sha256"],
        "retained #495 artifact record map changed",
    )
    baseline_input = read_json(baseline_input_path())
    require(
        {
            identity: sha256_file(Path(locator["batch_inputs"][identity]))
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
    for identity, item in inventory["batches"].items():
        item["path"] = str(Path(locator["batch_inputs"][identity]).resolve())
    for case in inventory["cases"]:
        case["operator_path"] = str(
            Path(locator["operator_inputs"][case["case"]]).resolve()
        )
    return inventory, recordmap


def artifact_reader(recordmap: Path, *, content_root: Path | None = None) -> Any:
    from fundamental_service.replay import ArtifactRecordV1

    selected_content_root = content_root or (recordmap.parent.parent / "content")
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
                selected_content_root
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


def artifact_content(recordmap: Path, *, content_root: Path | None = None) -> Any:
    selected_content_root = content_root or (recordmap.parent.parent / "content")

    class Content:
        def get(self, content_hash: str, *, media_type: str) -> bytes:
            suffix = ".json" if media_type == "application/json" else ".bin"
            path = selected_content_root / content_hash[:2] / f"{content_hash}{suffix}"
            raw = path.read_bytes()
            require(
                sha256_bytes(raw) == content_hash, "retained content blob hash mismatch"
            )
            return raw

    return Content()


def write_candidate_result(name: str, value: Any, *, official: bool) -> None:
    from fundamental_service.serialization import canonical_bytes

    write_once(output_dir(official=official) / name, canonical_bytes(value))
