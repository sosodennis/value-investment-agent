import asyncio
import base64
from datetime import UTC, datetime

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fundamental_service import persistence_recovery as recovery
from fundamental_service.data_releases import (
    DataReleaseError,
    DataReleaseTrustRootsV1,
    DataReleaseVerifierV1,
)
from fundamental_service.fiscal_release_contracts import FiscalReleaseVerificationV2
from fundamental_service.release.publication_codec import verify_fiscal_signature
from fundamental_service.serialization import canonical_bytes, sha256_digest


def roots(key, suite):
    public = base64.b64encode(key.public_key().public_bytes_raw()).decode()
    return DataReleaseTrustRootsV1(
        verifiers={
            "same-verifier": DataReleaseVerifierV1(
                workflow_identity="retained-workflow",
                verification_suite_digest=suite,
                public_key_ed25519_base64=public,
            )
        },
        mapping_reviewers={"mapping": public},
    )


def signed(key, suite, *, workflow="retained-workflow"):
    def reference(role):
        return {
            "role": role,
            "artifact_id": role + ":" + "c" * 64,
            "content_hash": "c" * 64,
            "media_type": "application/json",
        }

    body = {
        "protocol": "fundamental.fiscal-release-verification.v2",
        "manifest_digest": "d" * 64,
        "checked_ref": reference("fiscal-release-checks-v2"),
        "canary_ref": reference("fiscal-release-canary-v2"),
        "candidate_correctness_digest": "e" * 64,
        "replay_contract_digest": "f" * 64,
        "replay_executable_digest": "a" * 64,
        "verification_suite_digest": suite,
        "source_revision": "b" * 40,
        "verification_run_id": "synthetic-recovery-trust-test",
        "workflow_identity": workflow,
        "verifier_id": "same-verifier",
    }
    body["verification_digest"] = sha256_digest(body)
    return FiscalReleaseVerificationV2.model_validate(
        {**body, "signature": key.sign(canonical_bytes(body)).hex()}
    )


def test_explicit_retained_suites_verify_without_changing_current_trust():
    key = Ed25519PrivateKey.generate()
    current, historical = roots(key, "a" * 64), roots(key, "b" * 64)
    bindings = recovery._recovery_verifier_bindings((current, historical, historical))
    for suite in ("a" * 64, "b" * 64):
        verification = signed(key, suite)
        original = canonical_bytes(verification)
        selected = bindings[
            (verification.verifier_id, verification.workflow_identity, suite)
        ]
        verify_fiscal_signature(verification, selected)
        assert canonical_bytes(verification) == original
    with pytest.raises(DataReleaseError) as rejected:
        verify_fiscal_signature(signed(key, "b" * 64), current)
    assert rejected.value.code == "DATA_RELEASE_VERIFIER_MISMATCH"
    assert recovery._recovery_verifier_bindings(current) == {
        ("same-verifier", "retained-workflow", "a" * 64): current
    }
    assert recovery._recovery_verifier_bindings(None) == {}


@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_keys_for_one_complete_binding_refuse_before_io(reverse):
    first = roots(Ed25519PrivateKey.generate(), "a" * 64)
    second = roots(Ed25519PrivateKey.generate(), "a" * 64)
    supplied = (second, first) if reverse else (first, second)
    before = recovery._OPERATION_DEADLINE.get()
    with pytest.raises(recovery.RecoveryError, match="conflicting keys"):
        asyncio.run(
            recovery.export_backup(
                "unreachable",
                None,
                None,
                source_revision="a" * 40,
                release_trust_roots=supplied,
            )
        )
    assert recovery._OPERATION_DEADLINE.get() == before


def test_retained_binding_does_not_allow_unknown_scope_or_invalid_signature():
    key = Ed25519PrivateKey.generate()
    configured = roots(key, "a" * 64)
    bindings = recovery._recovery_verifier_bindings((configured,))
    assert ("same-verifier", "other-workflow", "a" * 64) not in bindings
    assert ("same-verifier", "retained-workflow", "b" * 64) not in bindings
    with pytest.raises(DataReleaseError) as rejected:
        verify_fiscal_signature(
            signed(Ed25519PrivateKey.generate(), "a" * 64), configured
        )
    assert rejected.value.code == "DATA_RELEASE_VERIFICATION_SIGNATURE_INVALID"


@pytest.mark.parametrize("count", [1, 2])
def test_cli_loads_explicit_roots_and_preserves_entry_deadline(
    monkeypatch, tmp_path, count
):
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_DATABASE_URL", "private-dsn")
    monkeypatch.setenv("FUNDAMENTAL_SERVICE_DATA_ROOT", str(tmp_path))
    key = Ed25519PrivateKey.generate()
    supplied = (roots(key, "a" * 64), roots(key, "b" * 64))[:count]
    argv = []
    for index, root in enumerate(supplied):
        path = tmp_path / f"roots-{index}.json"
        path.write_bytes(canonical_bytes(root))
        argv += ["--release-trust-roots", str(path)]
    observed = {}
    load_started = []
    original_read = recovery._read_regular_file

    def read(path, maximum):
        load_started.append(datetime.now(UTC))
        return original_read(path, maximum)

    async def export(*args, **kwargs):
        observed.update(kwargs)
        raise recovery.RecoveryError("stop before database access")

    monkeypatch.setattr(recovery, "_read_regular_file", read)
    monkeypatch.setattr(recovery, "export_backup", export)
    assert (
        recovery.main(
            [
                *argv,
                "export",
                "--destination",
                str(tmp_path / "backup"),
                "--source-revision",
                "a" * 40,
            ]
        )
        == 2
    )
    assert observed["release_trust_roots"] == supplied
    assert (observed["deadline_at"] - load_started[0]).total_seconds() <= 300


@pytest.mark.parametrize("invalid", ["symlink", "oversized", "too-many"])
def test_cli_refuses_invalid_root_inputs_before_export(
    monkeypatch, tmp_path, capsys, invalid
):
    path = tmp_path / "roots.json"
    argv = ["--release-trust-roots", str(path)]
    if invalid == "symlink":
        target = tmp_path / "secret-file"
        target.write_text("private-secret")
        path.symlink_to(target)
    elif invalid == "oversized":
        path.write_bytes(b"x" * (1024 * 1024 + 1))
    else:
        argv *= 17

    async def export(*args, **kwargs):
        pytest.fail("invalid external roots reached export")

    monkeypatch.setattr(recovery, "export_backup", export)
    assert (
        recovery.main(
            [
                *argv,
                "export",
                "--destination",
                str(tmp_path / "backup"),
                "--source-revision",
                "a" * 40,
            ]
        )
        == 2
    )
    assert "private-secret" not in capsys.readouterr().err
