import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from fundamental_service.serialization import sha256_digest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
V53_ROOT = REPOSITORY_ROOT / "docs/acceptance/issue-500-evidence/retained-execution-v53"
V54_ROOT = REPOSITORY_ROOT / "docs/acceptance/issue-500-evidence/retained-execution-v54"
V55_ROOT = REPOSITORY_ROOT / "docs/acceptance/issue-500-evidence/retained-execution-v55"
V56_ROOT = REPOSITORY_ROOT / "docs/acceptance/issue-500-evidence/retained-execution-v56"
PREDECESSOR_IMPLEMENTATION_COMMITS = {
    53: "9c23a194696e733a06719919d9538e88cc4b6e55",
    54: "12c9221ffaefa9e42978fb7c90cb4f7a831c6086",
    55: "30687e34ccbff6953087292e762bd7f00029776d",
}
PACKAGE_ROOT = REPOSITORY_ROOT / "fundamental-service/src/fundamental_service"


def _write_json(path: Path, value: dict[str, object]) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def _verification_sandbox(
    tmp_path: Path, *, version: int = 53
) -> tuple[Path, Path, Path]:
    sandbox = tmp_path / "repository"
    bundle = (
        sandbox / f"docs/acceptance/issue-500-evidence/retained-execution-v{version}"
    )
    shutil.copytree(
        {53: V53_ROOT, 54: V54_ROOT, 55: V55_ROOT, 56: V56_ROOT}[version],
        bundle,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    package = sandbox / "fundamental-service/src/fundamental_service"
    shutil.copytree(
        PACKAGE_ROOT, package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
    )
    if version in PREDECESSOR_IMPLEMENTATION_COMMITS:
        revision = PREDECESSOR_IMPLEMENTATION_COMMITS[version]
        source = subprocess.check_output(
            [
                "git",
                "show",
                f"{revision}:fundamental-service/src/fundamental_service/equity_coverage.py",
            ],
            cwd=REPOSITORY_ROOT,
        )
        (package / "equity_coverage.py").write_bytes(source)
    if version == 55:
        loader = subprocess.check_output(
            [
                "git",
                "show",
                "e692edeff2999dbac53c6e966cde9e014faef39e:"
                "fundamental-service/src/fundamental_service/retained_annual_mapping.py",
            ],
            cwd=REPOSITORY_ROOT,
        )
        (package / "retained_annual_mapping.py").write_bytes(loader)
    shutil.copy2(
        REPOSITORY_ROOT / "fundamental-service/uv.lock",
        sandbox / "fundamental-service/uv.lock",
    )

    locator = sandbox / "private-replay-locator.json"
    locator.write_bytes(b"synthetic retained replay locator for verifier test")
    qualification_input_path = bundle / "qualification-input.json"
    qualification_input = json.loads(qualification_input_path.read_bytes())
    qualification_input["private_replay_locator_sha256"] = hashlib.sha256(
        locator.read_bytes()
    ).hexdigest()
    _write_json(qualification_input_path, qualification_input)

    resource_path = bundle / "candidate-resource.json"
    resource = json.loads(resource_path.read_bytes())
    resource["qualification_input_digest"] = sha256_digest(qualification_input)
    _write_json(resource_path, resource)
    _write_json(
        package
        / f"resources/retained-annual-mapping-31b-execution-500-v{version}.json",
        resource,
    )
    _update_sandbox_loader_pin(bundle, package, version=version)
    if version >= 55:
        _commit_sandbox_installation(sandbox, bundle, package, version=version)
    return sandbox, bundle, locator


def _commit_sandbox_installation(
    sandbox: Path, bundle: Path, package: Path, *, version: int
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=sandbox, check=True)
    subprocess.run(
        [
            "git",
            "add",
            "--",
            str(package / "retained_annual_mapping.py"),
            str(
                package
                / f"resources/retained-annual-mapping-31b-execution-500-v{version}.json"
            ),
        ],
        cwd=sandbox,
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Qualification Test",
            "-c",
            "user.email=qualification-test@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-q",
            "--no-gpg-sign",
            "-m",
            "Install test qualification",
        ],
        cwd=sandbox,
        check=True,
    )
    identity_path = bundle / "official/code-identity.json"
    identity = json.loads(identity_path.read_bytes())
    identity["repository_revision"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=sandbox, text=True
    ).strip()
    _write_json(identity_path, identity)


def _update_sandbox_loader_pin(bundle: Path, package: Path, *, version: int) -> None:
    resource_path = (
        package / f"resources/retained-annual-mapping-31b-execution-500-v{version}.json"
    )
    resource_sha256 = hashlib.sha256(resource_path.read_bytes()).hexdigest()
    loader_path = package / "retained_annual_mapping.py"
    loader = loader_path.read_text()
    pin_start = loader.index(f"_BRIDGE_DIRECT_AWARD_V{version}_QUALIFICATION_SHA256")
    pin_value_start = loader.index('"', pin_start) + 1
    pin_value_end = loader.index('"', pin_value_start)
    loader_path.write_text(
        loader[:pin_value_start] + resource_sha256 + loader[pin_value_end:]
    )

    official_identity_path = bundle / "official/code-identity.json"
    official_identity = json.loads(official_identity_path.read_bytes())
    official_identity["retained_annual_mapping_loader_sha256"] = hashlib.sha256(
        loader_path.read_bytes()
    ).hexdigest()
    _write_json(official_identity_path, official_identity)


def _run_verifier(
    sandbox: Path, bundle: Path, locator: Path
) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    package_source = sandbox / "fundamental-service/src"
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(package_source), environment.get("PYTHONPATH", "")]
    )
    environment["ISSUE500_REPLAY_INPUT_LOCATOR"] = str(locator)
    version = int(bundle.name.rsplit("v", 1)[-1])
    verifier = bundle / "tools" / f"verify-v{version}.py"
    runner = "\n".join(
        (
            "import runpy, sys",
            "sys.meta_path[:] = [finder for finder in sys.meta_path if type(finder).__module__ != '_virtualenv']",
            "sys.path.insert(0, str(__import__('pathlib').Path.cwd() / 'fundamental-service/src'))",
            "import fundamental_service",
            "expected = __import__('pathlib').Path.cwd() / 'fundamental-service/src/fundamental_service'",
            "if __import__('pathlib').Path(fundamental_service.__file__).resolve().parent != expected.resolve():",
            "    raise RuntimeError(f'verifier imported {fundamental_service.__file__}, expected {expected}')",
            "runpy.run_path(sys.argv[1], run_name='__main__')",
        )
    )
    return subprocess.run(
        [sys.executable, "-c", runner, str(verifier)],
        cwd=sandbox,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def _tamper_receipt(path: Path) -> None:
    if path.suffix == ".json":
        receipt = json.loads(path.read_bytes())
        receipt["tamper_probe"] = True
        _write_json(path, receipt)
        return
    path.write_bytes(path.read_bytes() + b"\n")


def test_active_retained_verifier_rejects_candidate_revision_as_installation(tmp_path):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=56)
    identity_path = bundle / "official/code-identity.json"
    identity = json.loads(identity_path.read_bytes())
    candidate_identity = json.loads((bundle / "code-identity.json").read_bytes())
    identity["repository_revision"] = candidate_identity["repository_revision"]
    _write_json(identity_path, identity)

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0
    assert "Installed replay must identify the installation commit" in result.stderr


def test_active_retained_verifier_rejects_uncommitted_loader_bytes(tmp_path):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=56)
    loader = (
        sandbox
        / "fundamental-service/src/fundamental_service/retained_annual_mapping.py"
    )
    loader.write_bytes(loader.read_bytes() + b"\n# Edited after installation.\n")
    identity_path = bundle / "official/code-identity.json"
    identity = json.loads(identity_path.read_bytes())
    identity["retained_annual_mapping_loader_sha256"] = hashlib.sha256(
        loader.read_bytes()
    ).hexdigest()
    _write_json(identity_path, identity)

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0
    assert "Installed replay commit does not contain the verified" in result.stderr


def test_active_retained_verifier_accepts_a_complete_receipt_chain(tmp_path):
    version = 56
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode == 0, result.stderr
    assert "PASS_CANDIDATE_AND_INSTALLED_LOADER" in result.stdout


@pytest.mark.parametrize("version", [53, 54, 55, 56])
def test_retained_verifier_rejects_resource_source_map_outside_frozen_closure(
    tmp_path, version
):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)
    resource_path = bundle / "candidate-resource.json"
    resource = json.loads(resource_path.read_bytes())
    resource["executing_sources"]["q3_asset_perimeter_mapping.py"] = "0" * 64
    _write_json(resource_path, resource)
    package = sandbox / "fundamental-service/src/fundamental_service"
    _write_json(
        package
        / f"resources/retained-annual-mapping-31b-execution-500-v{version}.json",
        resource,
    )
    _update_sandbox_loader_pin(bundle, package, version=version)

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0
    assert (
        f"V{version} resource source map differs from frozen closure" in result.stderr
    )


@pytest.mark.parametrize("version", [53, 54, 55, 56])
def test_retained_verifier_rejects_resource_outside_installed_loader_pin(
    tmp_path, version
):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)
    resource_path = bundle / "candidate-resource.json"
    resource = json.loads(resource_path.read_bytes())
    resource["original_certificate_sha256"] = "0" * 64
    _write_json(resource_path, resource)
    package = sandbox / "fundamental-service/src/fundamental_service"
    _write_json(
        package
        / f"resources/retained-annual-mapping-31b-execution-500-v{version}.json",
        resource,
    )

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0


@pytest.mark.parametrize(
    "relative_path",
    [
        "qualification-input.json",
        "qualification-output.json",
        "source-freeze.json",
        "replay-input-manifest.json",
        "code-identity.json",
        "tools/replay-scripts/candidate-replay.py",
    ],
)
@pytest.mark.parametrize("version", [53, 54, 55, 56])
def test_retained_verifier_rejects_changed_repo_receipt_inputs(
    tmp_path, relative_path, version
):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)
    _tamper_receipt(bundle / relative_path)

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0


@pytest.mark.parametrize("version", [53, 54, 55, 56])
def test_retained_verifier_rejects_a_changed_uv_lock(tmp_path, version):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)
    lock_path = sandbox / "fundamental-service/uv.lock"
    lock_path.write_bytes(lock_path.read_bytes() + b"\n")

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0


@pytest.mark.parametrize("version", [53, 54, 55, 56])
def test_retained_verifier_rejects_a_changed_private_locator(tmp_path, version):
    sandbox, bundle, locator = _verification_sandbox(tmp_path, version=version)
    locator.write_bytes(locator.read_bytes() + b"changed")

    result = _run_verifier(sandbox, bundle, locator)

    assert result.returncode != 0
