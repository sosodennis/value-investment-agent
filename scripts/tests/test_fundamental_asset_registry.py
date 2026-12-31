from pathlib import Path

import pytest

from scripts.fundamental_asset_registry import (
    EVIDENCE,
    QUARTERLY_FIXTURES,
    QUARTERLY_MANIFEST,
    QUARTERLY_PROJECTION_NODE,
    QUARTERLY_PROJECTION_TEST,
    QUARTERLY_REFERENCE,
    QUARTERLY_REFERENCE_TEST,
    RESOURCES,
    asset_status,
    canonical_json,
    loader_links,
    package_data_matches,
    qualification_resources,
    quarterly_fixture_references,
    sha256,
    verifier_tool_reads,
)
from scripts.fundamental_asset_registry import test_consumers as collect_test_consumers


def qualification(tmp_path: Path, filename: str, identity: str) -> str:
    sources = {"mapping.py": sha256(b"module")}
    raw = canonical_json(
        {
            "qualification_id": identity,
            "executing_sources": sources,
            "executing_closure_digest": sha256(canonical_json(sources)),
        }
    )
    destination = tmp_path / RESOURCES / filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    return sha256(raw)


def test_dynamic_path_read_and_predecessor_pin(tmp_path):
    first = "retained-annual-mapping-31b-execution-500-v70.json"
    second = "retained-annual-mapping-31b-execution-500-v71.json"
    first_sha = qualification(tmp_path, first, "issue500-original31b-execution-v70")
    second_sha = qualification(tmp_path, second, "issue500-original31b-execution-v71")
    source = f"""
_FIRST = {first_sha!r}
_SECOND = {second_sha!r}

def retained_annual_mapping_policy():
    path = base.with_name({first!r})
    prior_raw = path.read_bytes()
    if hashlib.sha256(prior_raw).hexdigest() != _FIRST:
        raise ValueError()
    prior = Contract.model_validate_json(prior_raw)
    current_raw = path.with_name({second!r}).read_bytes()
    if hashlib.sha256(current_raw).hexdigest() != _SECOND:
        raise ValueError()
    current = Contract.model_validate_json(current_raw)
    if (
        set(prior.executing_sources) != set(current.executing_sources)
        or sha256_digest(current.executing_sources) != current.executing_closure_digest
    ):
        raise ValueError()
"""
    refs = loader_links(source)
    assert refs[second]["pin"] == "_SECOND"
    resources = qualification_resources(tmp_path, refs)
    assert resources[second]["predecessors"] == [
        {"path": f"{RESOURCES}/{first}", "sha256": first_sha}
    ]
    with pytest.raises(ValueError, match="missing or forward predecessor"):
        qualification_resources(tmp_path, {second: refs[second]})

    path = tmp_path / RESOURCES / first
    path.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="loader pin mismatch"):
        qualification_resources(tmp_path, refs)
    path.write_bytes(
        canonical_json(
            {
                "qualification_id": "issue500-original31b-execution-v70",
                "executing_sources": {},
                "executing_closure_digest": "incorrect",
            }
        )
    )
    refs[first]["pinned_sha256"] = sha256(path.read_bytes())
    with pytest.raises(ValueError, match="executing-source closure mismatch"):
        qualification_resources(tmp_path, refs)


def test_unread_path_declaration_cannot_make_a_runtime_claim():
    with pytest.raises(ValueError, match="no verified SHA pin"):
        loader_links("""
def retained_annual_mapping_policy():
    path = base.with_name("retained-annual-mapping-31b-execution-500-v70.json")
""")


def test_package_data_without_loader_or_test_is_retained_as_unknown():
    assert package_data_matches("resources/shipped.json", ["resources/*.json"])
    assert not package_data_matches(
        "resources/nested/shipped.json", ["resources/*.json"]
    )
    status, rationale = asset_status(
        loader=False, test=False, retained=False, archived=False, packaged=True
    )
    assert status == "unknown"
    assert "Shipped as package data" in rationale
    assert (
        asset_status(
            loader=False, test=False, retained=False, archived=False, packaged=False
        )[0]
        == "unknown"
    )


def test_replay_test_loads_bundle_and_direct_resource(tmp_path):
    test_path = "fundamental-service/tests/test_example.py"
    source = tmp_path / test_path
    source.parent.mkdir(parents=True)
    bundle = f"{EVIDENCE}/retained-execution-v53"
    resource = "retained-annual-mapping-31b-execution-500-v45.json"
    source.write_text(
        f"BUNDLE = root / {bundle!r}\n"
        f"def test_verifier():\n"
        f"    copytree(BUNDLE, scratch)\n"
        f"    assert (resources / {resource!r}).read_bytes()\n"
        f"    assert (tests / 'fixtures/company/sample.json').read_bytes()\n"
    )
    assert collect_test_consumers(tmp_path, {test_path: "blob"}) == sorted(
        [
            (bundle, test_path),
            (resource, test_path),
            ("fixtures/company/sample.json", test_path),
        ]
    )


def test_verifier_tool_read_requires_the_hashing_path():
    source = """
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

note = "freeze-decoy.py"
unread_path = ROOT / "tools" / "freeze-unread.py"
qualification_tool_source_hashes = {
    name: digest(ROOT / "tools" / name)
    for name in ("freeze-v70.py", "verify-v70.py")
}
"""
    expected = ["tools/freeze-v70.py", "tools/verify-v70.py"]
    assert verifier_tool_reads(source) == expected
    assert verifier_tool_reads(source.replace("path.read_bytes()", "b'unread'")) == []
    assert verifier_tool_reads(source.replace("digest(ROOT", "str(ROOT")) == []


@pytest.fixture
def quarterly_manifest_checkout(tmp_path):
    source = tmp_path / QUARTERLY_PROJECTION_TEST
    source.parent.mkdir(parents=True)
    source.write_text(
        f"@pytest.mark.parametrize('case_id', ['apple'])\n"
        f"def {QUARTERLY_PROJECTION_NODE}(case_id):\n"
        "    for path in (fixtures / 'golden' / 'quarter' / case_id).glob('*.json'):\n"
        "        path.read_bytes()\n"
    )
    (tmp_path / QUARTERLY_REFERENCE_TEST).write_text(
        "def test_cohort_basis_and_availability_covers_every_published_cell():\n"
        "    for path in (fixtures / 'golden/sources').glob('*.json'):\n"
        "        path.read_bytes()\n"
    )
    names = (
        "golden/quarter/apple/index.json",
        "golden/ttm/apple/2026-09-30.json",
        "golden/quarter/uncollected/index.json",
        "golden/sources/accession.json",
    )
    shards = {}
    blobs = dict.fromkeys(
        (
            QUARTERLY_PROJECTION_TEST,
            QUARTERLY_REFERENCE_TEST,
            QUARTERLY_MANIFEST,
            QUARTERLY_REFERENCE,
        ),
        "unused",
    )
    for name in (*names, "golden/quarter/apple/unlisted.json"):
        path = f"{QUARTERLY_FIXTURES}/{name}"
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        raw = b"{}\n"
        file.write_bytes(raw)
        blobs[path] = "unused"
        if name in names:
            shards[name] = {"bytes": len(raw), "sha256": sha256(raw)}
    (tmp_path / QUARTERLY_MANIFEST).write_bytes(
        canonical_json(
            {
                "protocol": "issue495-independent-decimal-golden-v1",
                "inputs": {},
                "shards": shards,
            }
        )
    )
    return tmp_path, blobs


def test_quarterly_manifest_binds_dynamic_test_shards(quarterly_manifest_checkout):
    root, blobs = quarterly_manifest_checkout
    refs = quarterly_fixture_references(root, blobs)
    assert refs[f"{QUARTERLY_FIXTURES}/golden/quarter/apple/index.json"] == {
        "role": "shard",
        "test_ref": {
            "node_id": f"{QUARTERLY_PROJECTION_TEST}::{QUARTERLY_PROJECTION_NODE}[apple]",
            "line": 2,
            "selection": "golden/quarter/apple/*.json",
        },
    }
    assert refs[f"{QUARTERLY_FIXTURES}/golden/ttm/apple/2026-09-30.json"]["test_ref"]
    assert (
        refs[f"{QUARTERLY_FIXTURES}/golden/quarter/uncollected/index.json"]["test_ref"]
        is None
    )
    assert f"{QUARTERLY_FIXTURES}/golden/quarter/apple/unlisted.json" not in refs
    source_ref = refs[f"{QUARTERLY_FIXTURES}/golden/sources/accession.json"]["test_ref"]
    assert source_ref["node_id"] == (
        f"{QUARTERLY_REFERENCE_TEST}::test_cohort_basis_and_availability_covers_every_published_cell"
    )


def test_quarterly_manifest_rejects_quarantined_and_changed_shards(
    quarterly_manifest_checkout,
):
    root, blobs = quarterly_manifest_checkout
    path = f"{QUARTERLY_FIXTURES}/golden/quarter/apple/index.json"
    remaining = {name: blob for name, blob in blobs.items() if name != path}
    (root / path).rename(root / "quarantined.json")
    with pytest.raises(
        ValueError, match="quarterly manifest references an untracked path"
    ):
        quarterly_fixture_references(root, remaining)

    (root / "quarantined.json").rename(root / path)
    (root / path).write_bytes(b"[]\n")
    with pytest.raises(ValueError, match="quarterly fixture manifest mismatch"):
        quarterly_fixture_references(root, blobs)
