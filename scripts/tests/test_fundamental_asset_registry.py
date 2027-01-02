import json
from collections import Counter
from pathlib import Path
from shutil import copyfile

import pytest
import scripts.fundamental_asset_registry as asset_registry

from scripts.fundamental_asset_registry import (
    EVIDENCE,
    PACKAGE,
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
    packaged_resource_references,
    qualification_resources,
    quarterly_fixture_references,
    equity_reconciliation_references,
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


def test_issue602_delta_and_independent_oracle_have_distinct_evidence_dispositions():
    root = Path(__file__).resolve().parents[2]
    blobs = asset_registry.git_blobs(root, "HEAD")
    references = asset_registry.automatic_admission_references(root, blobs)

    delta = references[asset_registry.CYD_DELTA]
    assert delta["status"] == "replay/qualification"
    assert delta["owner"] == "Fundamental Service SEC taxonomy evidence (#507)"
    assert delta["loader_evidence"]["path"] == asset_registry.ISSUE507_CORE
    assert delta["loader_evidence"]["function"] == "_load_resource_pins"
    assert delta["loader_evidence"]["resource_count"] == 3231
    assert delta["loader_evidence"]["delta_resource_count"] == 2
    assert delta["loader_evidence"]["cache_sha256"] == (
        "ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82"
    )
    assert {row["path"] for row in delta["manifest_evidence"]} == {
        asset_registry.ANNUAL_TAXONOMY_BASE[0],
        asset_registry.ANNUAL_TAXONOMY_BASE[1],
        asset_registry.CYD_DELTA,
    }

    oracle = references[asset_registry.ISSUE602_ORACLE]
    assert oracle["status"] == "evidence"
    assert oracle["production_or_test_consumer"] is False
    assert oracle["consumer_paths"] == [
        asset_registry.ISSUE602_ACCEPTANCE,
        asset_registry.ISSUE602_SOURCE_USE,
    ]
    assert oracle["recovery_locator"] == {
        "revision": asset_registry.ISSUE602_FREEZE_REVISION,
        "path": asset_registry.ISSUE602_ORACLE,
        "blob": blobs[asset_registry.ISSUE602_ORACLE],
    }
    assert "No current comparator is tracked" in oracle["required_replay"]

    incomplete = dict(blobs)
    incomplete.pop(asset_registry.ISSUE602_ORACLE)
    with pytest.raises(ValueError, match="fixture pair is incomplete"):
        asset_registry.automatic_admission_references(root, incomplete)

    incorrect_base = dict(blobs)
    incorrect_base[asset_registry.ANNUAL_TAXONOMY_BASE[0]] = "0" * 40
    with pytest.raises(ValueError, match="base manifest pin differs"):
        asset_registry.automatic_admission_references(root, incorrect_base)


def test_development_trust_root_pair_binds_runtime_mounts_and_schema():
    root = Path(__file__).resolve().parents[2]
    blobs = asset_registry.git_blobs(root, "HEAD")
    references = asset_registry.development_trust_root_references(root, blobs)

    for path, owner, schema_keys in (
        (
            asset_registry.DATA_TRUST_ROOTS,
            asset_registry.DATA_TRUST_ROOTS_OWNER,
            {"verifiers", "mapping_reviewers"},
        ),
        (
            asset_registry.MODEL_TRUST_ROOTS,
            asset_registry.MODEL_TRUST_ROOTS_OWNER,
            {"verifiers"},
        ),
    ):
        row = references[path]
        assert row["status"] == "test"
        assert row["schema_owner"] == owner
        assert set(row["required_keys"]["root"]) == schema_keys
        assert row["consumer_paths"]
        assert (
            row["recovery_locator"]
            == {
                "revision": "HEAD",
                "path": path,
            }
            or row["recovery_locator"]["path"] == path
        )
        assert len(row["negative_controls"]) == 3

    incomplete = dict(blobs)
    incomplete.pop(asset_registry.MODEL_TRUST_ROOTS)
    with pytest.raises(ValueError, match="paired development trust-root fixtures"):
        asset_registry.development_trust_root_references(root, incomplete)

    changed = dict(blobs)
    changed[asset_registry.DATA_TRUST_ROOTS] = "0" * 40
    with pytest.raises(ValueError, match="development trust-root blob differs"):
        asset_registry.development_trust_root_references(root, changed)


def test_jurisdiction_fixture_pair_binds_parser_reader_and_controls():
    root = Path(__file__).resolve().parents[2]
    blobs = asset_registry.git_blobs(root, "HEAD")
    references = asset_registry.jurisdiction_fixture_references(root, blobs)
    assert set(references) == {
        asset_registry.JURISDICTION_XSD,
        asset_registry.JURISDICTION_HTML,
    }
    for path, ref in references.items():
        assert ref["status"] == "test"
        assert ref["consumer_paths"] == [asset_registry.JURISDICTION_TEST]
        assert ref["recovery_locator"]["path"] == path
        assert len(ref["negative_controls"]) == 4
    incomplete = dict(blobs)
    incomplete.pop(asset_registry.JURISDICTION_XSD)
    with pytest.raises(ValueError, match="paired jurisdiction fixtures are incomplete"):
        asset_registry.jurisdiction_fixture_references(root, incomplete)
    changed = dict(blobs)
    changed[asset_registry.JURISDICTION_HTML] = "0" * 40
    with pytest.raises(ValueError, match="jurisdiction fixture blob differs"):
        asset_registry.jurisdiction_fixture_references(root, changed)
    xsd = root / asset_registry.JURISDICTION_XSD
    original = xsd.read_bytes()
    try:
        xsd.write_bytes(
            original.replace(
                b"http://xbrl.sec.gov/dei/2024", b"http://xbrl.example/dei/2024"
            )
        )
        with pytest.raises(ValueError, match="jurisdiction XSD bytes differ"):
            asset_registry.jurisdiction_fixture_references(root, blobs)
    finally:
        xsd.write_bytes(original)
    html = root / asset_registry.JURISDICTION_HTML
    original_html = html.read_bytes()
    try:
        mutated = original_html.replace(
            b'xmlns:dei="http://xbrl.sec.gov/dei/2024"',
            b'xmlns:dei="http://xbrl.sec.gov/dei/2025"',
        )
        assert len(mutated) == len(original_html)
        html.write_bytes(mutated)
        with pytest.raises(ValueError, match="jurisdiction HTML bytes differ"):
            asset_registry.jurisdiction_fixture_references(root, blobs)
    finally:
        html.write_bytes(original_html)


def test_final_unknown_fixtures_bind_distinct_readers_and_integrity():
    root = Path(__file__).resolve().parents[2]
    blobs = asset_registry.git_blobs(root, "HEAD")
    refs = asset_registry.final_unknown_fixture_references(root, blobs)
    assert refs[asset_registry.ANNUAL_TRANSFER_FIXTURE]["status"] == "evidence"
    assert refs[asset_registry.SIMPLE_XBRL]["status"] == "test"
    assert refs[asset_registry.SIMPLE_XBRL]["consumer_paths"] == [
        asset_registry.SIMPLE_XBRL_TEST,
        asset_registry.PARSER_BUDGET_TEST,
    ]
    incomplete = dict(blobs)
    incomplete.pop(asset_registry.SIMPLE_XBRL)
    assert (
        asset_registry.SIMPLE_XBRL
        not in asset_registry.final_unknown_fixture_references(root, incomplete)
    )
    changed = dict(blobs)
    changed[asset_registry.SIMPLE_XBRL] = "0" * 40
    with pytest.raises(ValueError, match="simple XBRL fixture bytes differ"):
        asset_registry.final_unknown_fixture_references(root, changed)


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


@pytest.fixture
def packaged_resource_checkout(tmp_path):
    root = Path(__file__).resolve().parents[2]
    paths = {
        f"{PACKAGE}/dqc_applicability.py",
        f"{PACKAGE}/fiscal_statement_registry.py",
        f"{RESOURCES}/fiscal-statement-registry-v1.json",
        f"{PACKAGE}/health_inputs.py",
        f"{PACKAGE}/peer_publications.py",
        f"{PACKAGE}/segment_inputs.py",
        f"{PACKAGE}/source_use_deployment.py",
        f"{PACKAGE}/application/service.py",
        f"{PACKAGE}/app.py",
        "compose/verification/docker-compose.personal-local-sources.json",
        *(
            f"{RESOURCES}/{name}.json"
            for name in (
                "health-input-registry-v1",
                "peer-cohort-ev-annual-v1",
                "segment-input-registry-v1",
                "personal-local-source-use-v1",
            )
        ),
    }
    for pattern in ("dqc-v31-*.json", "fiscal-coverage-*.json"):
        paths.update(
            str(path.relative_to(root)) for path in (root / RESOURCES).glob(pattern)
        )
    for path in paths:
        copy = tmp_path / path
        copy.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / path, copy)
    repo, root = root, tmp_path
    blobs = dict.fromkeys(paths, "tracked")
    manifest_path = f"{RESOURCES}/fiscal-statement-registry-v1.json"
    manifest = json.loads((root / manifest_path).read_bytes())
    for entry in manifest["sources"]:
        filename = entry["filename"]
        source_path = f"{RESOURCES}/{filename}"
        copyfile(repo / source_path, root / source_path)
        blobs[source_path] = "tracked"
        accession = filename.removeprefix("fiscal-scope-").removesuffix(".json")
        evidence = f"{QUARTERLY_FIXTURES}/golden/sources/{accession}.json"
        (root / evidence).parent.mkdir(parents=True, exist_ok=True)
        copyfile(repo / evidence, root / evidence)
        blobs[evidence] = "tracked"

    return root, blobs


def test_packaged_resource_references_require_runtime_reads(packaged_resource_checkout):
    root, blobs = packaged_resource_checkout
    fiscal_manifest = f"{RESOURCES}/fiscal-statement-registry-v1.json"
    refs = packaged_resource_references(root, blobs)
    expected = {
        path
        for path in blobs
        if Path(path).name.startswith(("dqc-v31-", "fiscal-coverage-"))
    }
    assert expected <= refs.keys()
    assert len(expected) == 6
    for path in expected:
        ref = refs[path]
        assert ref["pinned_sha256"] == sha256((root / path).read_bytes())
        assert ref["read_line"] > 0
        if "/fiscal-coverage-" in path:
            assert ref["manifest"] == fiscal_manifest
            assert ref["consumer"] == "selected_fiscal_coverage"
            assert ref["selection"]["period_ends"]
        else:
            assert ref["manifest"] is None
            assert ref["consumer"] == "evaluate_dqc_applicability"


def test_packaged_resource_ignores_filename_without_reader(packaged_resource_checkout):
    root, blobs = packaged_resource_checkout
    path = root / PACKAGE / "dqc_applicability.py"
    path.write_text(path.read_text().replace("_CATALOG_PATH.read_bytes()", "b''", 1))
    with pytest.raises(
        ValueError, match=r"missing resource reader expression.*_document_dates"
    ):
        packaged_resource_references(root, blobs)


@pytest.mark.parametrize("prefix", ["dqc-v31-assertion", "fiscal-coverage-"])
def test_packaged_resource_rejects_missing_or_changed_bytes(
    packaged_resource_checkout, prefix
):
    root, blobs = packaged_resource_checkout
    path = next(path for path in sorted(blobs) if Path(path).name.startswith(prefix))
    with pytest.raises(ValueError, match="untracked packaged resource"):
        packaged_resource_references(
            root, {key: value for key, value in blobs.items() if key != path}
        )
    (root / path).write_bytes(b"{}")
    with pytest.raises(ValueError, match="packaged resource pin mismatch"):
        packaged_resource_references(root, blobs)


def test_unlisted_fiscal_resource_is_not_a_manifest_member(packaged_resource_checkout):
    root, blobs = packaged_resource_checkout
    path = root / RESOURCES / "fiscal-statement-registry-v1.json"
    manifest = json.loads(path.read_bytes())
    row = manifest["coverage"].pop()
    path.write_bytes(canonical_json(manifest))

    refs = packaged_resource_references(root, blobs)
    assert f"{RESOURCES}/{row['filename']}" not in refs


def test_installed_fiscal_registry_binds_each_reviewed_original(
    packaged_resource_checkout,
):
    root, blobs = packaged_resource_checkout
    manifest_path = f"{RESOURCES}/fiscal-statement-registry-v1.json"
    manifest = json.loads((root / manifest_path).read_bytes())
    refs = packaged_resource_references(root, blobs)
    assert manifest_path in refs
    assert refs[manifest_path]["reader"] == "fiscal_statement_registry"
    scopes = [
        value for value in refs.values() if value["consumer"] == "fiscal_primary_scopes"
    ]
    assert len(scopes) == len(manifest["sources"]) == 33
    for scope in scopes:
        original = scope["reviewed_original"]
        assert original["receipt_path"] in blobs
        assert original["archive"]["media_type"] == "application/zip"
        assert (
            original["archive"]["scope"]["accession_number"]
            == scope["selection"]["accession_number"]
        )
        assert original["archive"]["received_size"] > 0
        assert original["primary_member_sha256"]
        assert (
            original["availability"]["accepted_at"]
            <= original["availability"]["cutoff"]
        )


def test_fiscal_source_references_require_actual_source_reader(
    packaged_resource_checkout,
):
    root, blobs = packaged_resource_checkout
    owner = root / PACKAGE / "fiscal_statement_registry.py"
    owner.write_text(
        owner.read_text().replace("for item in registry.sources", "for item in ()")
    )
    with pytest.raises(
        ValueError, match="missing resource reader expression.*fiscal_primary_scopes"
    ):
        packaged_resource_references(root, blobs)


def test_fiscal_source_references_refuse_duplicate_accessions_and_changed_receipt(
    packaged_resource_checkout,
):
    root, blobs = packaged_resource_checkout
    path = root / RESOURCES / "fiscal-statement-registry-v1.json"
    original = path.read_bytes()
    manifest = json.loads(original)
    manifest["sources"].append(manifest["sources"][0])
    path.write_bytes(canonical_json(manifest))
    with pytest.raises(ValueError, match="duplicate packaged fiscal source accession"):
        packaged_resource_references(root, blobs)
    path.write_bytes(original)

    accession = manifest["sources"][0]["filename"].removeprefix("fiscal-scope-")
    receipt = root / QUARTERLY_FIXTURES / "golden/sources" / accession
    receipt_path = str(receipt.relative_to(root))
    tracked_without_original = {
        key: value for key, value in blobs.items() if key != receipt_path
    }
    scope = f"{RESOURCES}/{manifest['sources'][0]['filename']}"
    assert (
        packaged_resource_references(root, tracked_without_original)[scope][
            "reviewed_original"
        ]
        is None
    )

    receipt.write_bytes(receipt.read_bytes() + b" ")
    with pytest.raises(ValueError, match="reviewed fiscal original digest mismatch"):
        packaged_resource_references(root, blobs)


@pytest.mark.parametrize(
    ("filename", "reader", "consumer"),
    [
        ("health-input-registry-v1.json", "mapping_profile", "supplemental_inputs"),
        (
            "peer-cohort-ev-annual-v1.json",
            "peer_cohort",
            "prepare_peer_comparison",
        ),
        ("segment-input-registry-v1.json", "segment_mapping_profile", "segment_inputs"),
        (
            "personal-local-source-use-v1.json",
            "load_runtime_source_use_policy",
            "create_runtime_app",
        ),
    ],
)
def test_final_runtime_profiles_bind_reader_and_caller(
    packaged_resource_checkout, filename, reader, consumer
):
    root, blobs = packaged_resource_checkout
    path = f"{RESOURCES}/{filename}"
    ref = packaged_resource_references(root, blobs)[path]
    assert ref["reader"] == reader
    assert ref["consumer"] == consumer
    assert ref["read_line"] > 0
    assert ref["selection_line"] > 0

    owner = root / ref["owner_path"]
    source = owner.read_text()
    owner.write_text(source.replace(".read_bytes()", ".read_text()"))
    with pytest.raises(ValueError, match="missing resource reader expression"):
        packaged_resource_references(root, blobs)


def test_opt_in_source_policy_requires_exact_manifest_pin(packaged_resource_checkout):
    root, blobs = packaged_resource_checkout
    filename = "personal-local-source-use-v1.json"
    path = f"{RESOURCES}/{filename}"
    ref = packaged_resource_references(root, blobs)[path]
    manifest = root / ref["manifest"]
    content = manifest.read_text()
    manifest.write_text(
        content.replace(ref["selection"]["canonical_policy_digest"], "0" * 64)
    )
    with pytest.raises(ValueError, match="personal-local source policy pin mismatch"):
        packaged_resource_references(root, blobs)
    manifest.unlink()
    with pytest.raises(FileNotFoundError):
        packaged_resource_references(root, blobs)


def test_historical_qualification_uses_exact_old_reader_and_predecessor(
    tmp_path, monkeypatch
):
    from scripts import fundamental_asset_registry as registry

    repo = Path(__file__).resolve().parents[2]
    names = {
        version: f"{RESOURCES}/retained-annual-mapping-31b-execution-500-{version}.json"
        for version in ("v6", "sec-identity-v1")
    }
    for path in names.values():
        destination = tmp_path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(repo / path, destination)
    git = registry.git

    def read_snapshot(_root, *args):
        return git(repo, *args)

    monkeypatch.setattr(registry, "git", read_snapshot)
    blobs = dict.fromkeys(names.values(), "tracked")
    refs = registry.historical_qualification_resources(tmp_path, blobs)
    v6 = refs[names["v6"]]
    identity = refs[names["sec-identity-v1"]]
    assert v6["executing_source_count"] == 69
    assert v6["source_revisions"].keys() == {"equity_coverage.py"}
    assert v6["predecessors"][0]["path"].endswith("-v5.json")
    assert identity["executing_source_count"] == 81
    assert identity["predecessors"][0]["path"].endswith("-v49.json")

    path = tmp_path / names["sec-identity-v1"]
    raw = path.read_bytes()
    path.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="historical loader pin mismatch"):
        registry.historical_qualification_resources(tmp_path, blobs)
    path.write_bytes(raw)

    def read_broken_predecessor(_root, *args):
        raw = read_snapshot(repo, *args)
        return raw + " " if args[-1].endswith("-v49.json") else raw

    monkeypatch.setattr(registry, "git", read_broken_predecessor)
    with pytest.raises(ValueError, match="historical predecessor pin mismatch"):
        registry.historical_qualification_resources(tmp_path, blobs)


@pytest.fixture
def cash_oracle_checkout(tmp_path):
    from shutil import copytree

    root = Path(__file__).resolve().parents[2]
    cohort = "fundamental-service/tests/fixtures/cash-continuations"
    copytree(root / cohort, tmp_path / cohort)
    for path in (
        "fundamental-service/scripts/cash_continuations.py",
        "fundamental-service/scripts/provider_baseline.py",
        "fundamental-service/scripts/export_independent_cash_continuation.py",
        "fundamental-service/tests/test_cash_continuation_caller.py",
        "docs/acceptance/issue-639-runtime.json",
    ):
        destination = tmp_path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / path, destination)
    return tmp_path, {
        path.relative_to(tmp_path).as_posix(): "tracked"
        for path in tmp_path.rglob("*")
        if path.is_file()
    }


def test_cash_oracle_references_bind_each_index_member_and_receipt(
    cash_oracle_checkout,
):
    from scripts import fundamental_asset_registry as registry

    root, blobs = cash_oracle_checkout
    refs = registry.cash_oracle_references(root, blobs)
    assert len(refs) == 17
    sample = refs[f"{registry.CASH_ORACLES}/source/uber_fy2024.json"]
    assert sample["status"] == "replay/qualification"
    assert sample["case_id"] == "uber_fy2024"
    assert sample["read_line"] > 0
    assert sample["manifest"].endswith("/source/index.json")
    assert (
        refs[f"{registry.CASH_ORACLES}/relations/uber_fy2023.json"]["status"]
        == "evidence"
    )
    assert (
        refs[f"{registry.CASH_ORACLES}/independent-unseal-receipt.json"]["status"]
        == "evidence"
    )


@pytest.mark.parametrize("mutation", ["missing", "tamper", "reader"])
def test_cash_oracle_references_refuse_broken_chain(cash_oracle_checkout, mutation):
    from scripts import fundamental_asset_registry as registry

    root, blobs = cash_oracle_checkout
    path = f"{registry.CASH_ORACLES}/source/apple_fy2024.json"
    match = "cash oracle manifest mismatch"
    if mutation == "missing":
        (root / path).unlink()
        match = "untracked or absent cash oracle"
    elif mutation == "tamper":
        with (root / path).open("ab") as handle:
            handle.write(b" ")
    else:
        reader = root / "fundamental-service/scripts/cash_continuations.py"
        reader.write_text(reader.read_text().replace("oracle_file.read_bytes()", "b''"))
        match = "missing resource reader expression"
    with pytest.raises(ValueError, match=match):
        registry.cash_oracle_references(root, blobs)


def test_provider_baseline_separates_replay_reads_from_indexed_refusals():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.provider_baseline_references(root, registry.git_blobs(root, "HEAD"))
    fixture = "fundamental-service/tests/fixtures/provider-baseline"
    assert Counter(row["status"] for row in refs.values()) == {
        "replay/qualification": 16,
        "evidence": 9,
    }
    published = refs[f"{fixture}/oracle/apple_fy2023.json"]
    refused = refs[f"{fixture}/oracle/costco_fy2023.json"]
    relation = refs[f"{fixture}/relations/uber_fy2025.json"]
    assert published["manifest"] == f"{fixture}/oracle/index.json"
    assert published["read_line"] > 0
    assert refused["outcome"] == "correct_refusal"
    assert refused["read_line"] is None
    assert relation["manifest"] == f"{fixture}/relations/index.json"
    assert relation["test_ref"]["node_id"].endswith(
        "::test_actual_disclosed_continuation_preserves_unadmitted_outcome"
    )


@pytest.mark.parametrize(
    ("relative", "mutation", "message"),
    [
        ("oracle/apple_fy2023.json", "delete", "absent provider baseline input"),
        (
            "oracle/costco_fy2023.json",
            "corrupt",
            "provider baseline member hash differs",
        ),
        (
            "relations/uber_fy2025.json",
            "corrupt",
            "provider baseline member hash differs",
        ),
        ("oracle/index.json", "misbind", "provider baseline member path differs"),
        ("relations/index.json", "misbind", "provider baseline relation index differs"),
    ],
)
def test_provider_baseline_refuses_broken_manifest_chain(
    tmp_path, relative, mutation, message
):
    from shutil import copytree

    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    fixture = "fundamental-service/tests/fixtures/provider-baseline"
    copytree(root / fixture, tmp_path / fixture)
    for path in (
        "docs/acceptance/issue-625-results.json",
        "fundamental-service/scripts/provider_baseline.py",
        "fundamental-service/tests/test_provider_baseline.py",
    ):
        destination = tmp_path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / path, destination)
    blobs = {
        file.relative_to(tmp_path).as_posix(): "tracked"
        for file in tmp_path.rglob("*")
        if file.is_file()
    }
    path = tmp_path / fixture / relative
    if mutation == "delete":
        path.unlink()
    elif mutation == "corrupt":
        path.write_bytes(path.read_bytes() + b" ")
    else:
        doc = json.loads(path.read_bytes())
        field = "path" if relative.startswith("oracle") else "file"
        doc["cases"][0][field] = doc["cases"][1][field]
        path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match=message):
        registry.provider_baseline_references(tmp_path, blobs)


def test_sec_capture_registers_manifest_members_and_keeps_external_archive_outside():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.sec_capture_references(root, registry.git_blobs(root, "HEAD"))
    fixture = "fundamental-service/tests/fixtures/sec-edgar"
    assert Counter(row["section"] for row in refs.values()) == {
        "manifest": 1,
        "sources": 11,
        "test_fixtures": 1,
    }
    assert f"{fixture}/arelle-taxonomy-cache-2024.zip" not in refs
    microsoft = refs[f"{fixture}/microsoft-2024-original-xbrl-test-package.zip"]
    assert microsoft["pinned_sha256"].startswith("9315745e")
    assert all("external_public_evidence" != row["section"] for row in refs.values())
    reference = refs[f"{fixture}/apple-2024-original-index.json"]
    assert len(reference["test_refs"]) == 1
    amendment = refs[f"{fixture}/tesla-2025-amendment-tm252787d2_10ka.htm"]
    assert amendment["source"]["amends_accession"] == "0001628280-25-003063"
    assert any(
        row["node_id"].endswith("[tsla-fy2024-amendment]")
        for row in amendment["test_refs"]
    )


@pytest.mark.parametrize(
    ("name", "mutation", "message"),
    [
        (
            "apple-2024-original-aapl-20240928.htm",
            "missing",
            "absent SEC capture member",
        ),
        (
            "tesla-2025-amendment-0001104659-25-042659-xbrl.zip",
            "corrupt",
            "SEC capture member hash differs",
        ),
        ("capture_manifest.json", "corrupt", "SEC capture manifest pin differs"),
        ("test_arelle_parser.py", "reader", "missing resource reader expression"),
    ],
)
def test_sec_capture_rejects_broken_manifest_or_consumer(
    tmp_path, name, mutation, message
):
    from shutil import copytree

    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    fixture = "fundamental-service/tests/fixtures/sec-edgar"
    copytree(root / fixture, tmp_path / fixture)
    for path in (
        "fundamental-service/tests/test_arelle_parser.py",
        "fundamental-service/tests/test_sec_rebuild.py",
        "fundamental-service/tests/test_calibration.py",
        "fundamental-service/tests/test_ingestion.py",
        "fundamental-service/tests/test_issue_507_evidence_values.py",
        "fundamental-service/scripts/issue_507_dts_evidence_core.py",
    ):
        destination = tmp_path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / path, destination)
    blobs = {
        document.relative_to(tmp_path).as_posix(): "tracked"
        for document in tmp_path.rglob("*")
        if document.is_file()
    }
    path = tmp_path / fixture / name
    if mutation == "missing":
        path.unlink()
    elif mutation == "corrupt":
        path.write_bytes(path.read_bytes() + b" ")
    else:
        path = tmp_path / "fundamental-service/tests" / name
        path.write_text(
            path.read_text().replace("(fixture_root / path).read_bytes()", 'b""')
        )
    with pytest.raises(ValueError, match=message):
        registry.sec_capture_references(tmp_path, blobs)


def test_public_source_capture_tracks_integrity_and_direct_fdic_consumers():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.public_source_references(root, registry.git_blobs(root, "HEAD"))
    fixture = "fundamental-service/tests/fixtures/public-sources"
    assert {Path(path).name for path in refs} == {
        "alfred-dgs10-vintage-2025-01-03.csv",
        "bls-cpi-2025.json",
        "fdic-institution-sample.json",
        "fdic-jpmorgan-financials-20260630.json",
        "fred-dgs10-2025.csv",
        "manifest.json",
        "treasury-yields-2025.csv",
    }
    assert len(refs[f"{fixture}/fdic-institution-sample.json"]["test_refs"]) == 1
    report = refs[f"{fixture}/fdic-jpmorgan-financials-20260630.json"]
    assert report["source"]["bytes"] == 695
    assert report["source"]["source_id"] == "fdic-bankfind"
    for ref in (report, refs[f"{fixture}/manifest.json"]):
        assert {test["node_id"].split("::")[1] for test in ref["test_refs"]} == {
            "test_captured_macro_and_vintage_fixtures_have_stable_hashes",
            "test_captured_fdic_report_does_not_claim_issuer_mapping",
            "test_fdic_parser_rejects_hash_and_certificate_mismatch",
        }


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("missing", "absent public source capture member"),
        ("hash", "public source capture member hash differs"),
        ("length", "public source capture member byte length differs"),
        ("consumer", "missing resource reader expression"),
    ],
)
def test_public_source_capture_rejects_invalid_evidence(tmp_path, case, message):
    from shutil import copytree

    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    fixture = "fundamental-service/tests/fixtures/public-sources"
    copytree(root / fixture, tmp_path / fixture)
    for name in ("test_public_source.py", "test_bank_family.py"):
        path = Path("fundamental-service/tests") / name
        copyfile(root / path, tmp_path / path)
    blobs = {
        path.relative_to(tmp_path).as_posix(): "tracked"
        for path in tmp_path.rglob("*")
        if path.is_file()
    }
    report = tmp_path / fixture / "fdic-jpmorgan-financials-20260630.json"
    if case == "missing":
        report.unlink()
    elif case == "hash":
        report.write_bytes(report.read_bytes().replace(b"JPMORGAN", b"XPMORGAN"))
    elif case == "length":
        manifest = report.with_name("manifest.json")
        data = json.loads(manifest.read_bytes())
        row = next(row for row in data["sources"] if row["path"].endswith(report.name))
        row["bytes"] = 694
        manifest.write_text(json.dumps(data))
    else:
        owner = tmp_path / "fundamental-service/tests/test_public_source.py"
        owner.write_text(
            owner.read_text().replace("(fixture_root / path).read_bytes()", 'b""')
        )
    with pytest.raises(ValueError, match=message):
        registry.public_source_references(tmp_path, blobs)


def test_source_coverage_distinguishes_cli_inputs_from_evidence_and_navigation():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.source_coverage_references(root, registry.git_blobs(root, "HEAD"))
    refs = {Path(path).name: row for path, row in refs.items()}
    assert {name: row["status"] for name, row in refs.items()} == {
        "README.md": "evidence",
        "issue493-evidence.json": "evidence",
        "issue493-cohort.json": "replay/qualification",
        "issue493-matrix.json": "replay/qualification",
    }
    assert refs["issue493-cohort.json"]["reader_ref"]["option"] == "--cohort"
    assert refs["issue493-matrix.json"]["reader_ref"]["option"] == "--matrix"
    assert "reader_ref" not in refs["issue493-evidence.json"]
    assert "reader_ref" not in refs["README.md"]
    assert refs["issue493-evidence.json"]["archive"]["file_count"] == 50


@pytest.mark.parametrize(
    ("path", "message"),
    [
        (
            "fundamental-service/tests/fixtures/source-coverage/issue493-matrix.json",
            "source-coverage replay input hash differs",
        ),
        (
            "fundamental-service/docs/reproduce-source-coverage.md",
            "source-coverage guide link missing",
        ),
    ],
)
def test_source_coverage_rejects_broken_replay_pin_or_navigation(
    tmp_path, path, message
):
    import subprocess

    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    # Register the real repository files in scratch, changing just one input.
    blobs = registry.git_blobs(root, "HEAD")
    fixture = "fundamental-service/tests/fixtures/source-coverage/"
    manifest = json.loads((root / fixture / "issue493-evidence.json").read_bytes())
    needed = set(manifest["repository_inputs"])
    needed.update(name for name in blobs if name.startswith(fixture))
    needed.update(
        (
            "fundamental-service/docs/reproduce-source-coverage.md",
            "fundamental-service/scripts/reproduce_source_coverage.py",
            "fundamental-service/scripts/verify_source_research_matrix.py",
            "fundamental-service/tests/test_source_coverage.py",
        )
    )
    git_directory = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root,
        text=True,
    ).strip()
    (tmp_path / ".git").write_text(f"gitdir: {git_directory}\n")
    for name in needed:
        copied = tmp_path / name
        copied.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / name, copied)
    changed = tmp_path / path
    if path.endswith(".md"):
        changed.write_text(
            changed.read_text().replace("source-coverage/README.md", "old.md")
        )
    else:
        changed.write_bytes(changed.read_bytes() + b" ")
    with pytest.raises(ValueError, match=message):
        registry.source_coverage_references(tmp_path, blobs)


def test_annual_statements_distinguishes_reader_and_navigation_evidence():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.annual_statement_references(root, registry.git_blobs(root, "HEAD"))
    refs = {Path(path).name: row for path, row in refs.items()}
    assert {name: row["status"] for name, row in refs.items()} == {
        "README.md": "evidence",
        "issue494-boundary-cases.json": "test",
        "issue494-sec-taxonomy-resources-part-1.json": "replay/qualification",
        "issue494-sec-taxonomy-resources-part-2.json": "replay/qualification",
        "issue522-ecd-taxonomy-resource-delta.json": "replay/qualification",
        "issue612-cash-oracle.json": "replay/qualification",
    }
    assert "reader_refs" not in refs["README.md"]
    delta = refs["issue522-ecd-taxonomy-resource-delta.json"]
    assert len(delta["base_manifests"]) == 2
    assert delta["resource_count"] == 1
    assert all("issue_507" not in r["path"] for r in delta["reader_refs"])
    assert refs["issue612-cash-oracle.json"]["case_ids"] == [
        "apple_fy2024",
        "microsoft_fy2024",
        "tesla_fy2023",
        "tesla_fy2024",
        "texas_instruments_fy2024",
    ]


def test_annual_statements_rejects_a_changed_base_fragment(tmp_path):
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    blobs = registry.git_blobs(root, "HEAD")
    refs = registry.annual_statement_references(root, blobs)
    for path in refs:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / path, target)
    base = tmp_path / registry.ANNUAL_TAXONOMY_BASE[0]
    raw = base.read_bytes()
    assert b"fbcd82" in raw
    base.write_bytes(raw.replace(b"fbcd82", b"0bcd82", 1))
    with pytest.raises(ValueError, match="annual taxonomy base manifest hash differs"):
        registry.annual_statement_references(tmp_path, blobs)


def test_issue613_oracle_is_evidence_only_and_binds_frozen_review():
    root = Path(__file__).resolve().parents[2]
    refs = equity_reconciliation_references(
        root, asset_registry.git_blobs(root, "HEAD")
    )
    oracle = refs[asset_registry.ISSUE613_ORACLE]
    assert oracle["status"] == "evidence"
    assert oracle["consumer_paths"] == [
        asset_registry.ISSUE613_ACCEPTANCE,
        asset_registry.ISSUE613_RUNTIME,
    ]
    assert oracle["protocol"] == "statement-equity-independent-oracle-v1"
    assert oracle["frozen_before_production_rules"] is True
    assert oracle["case_ids"] == [
        "tesla_fy2023",
        "tesla_fy2024",
    ]
    assert "no production comparator" in oracle["required_replay"]


def test_golden_cohort_binds_live_release_gate_and_schema():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.verification_cohort_references(
        root, registry.git_blobs(root, "HEAD")
    )
    cohort = refs[registry.GOLDEN_COHORT]
    assert cohort["status"] == "live/runtime"
    assert (
        cohort["owner"] == "Fundamental Service independent verification release gate"
    )
    assert cohort["schema"] == {
        "schema_version": "fundamental-verification-cohort-v1",
        "cohort_id": "fundamental-engineering-cohort-v1",
        "case_count": 21,
        "positive_count": 10,
        "abstain_or_degraded_count": 11,
        "source_snapshot_ids": [
            "apple-2024-original",
            "tesla-2024-original",
            "tesla-2025-amendment",
        ],
    }
    assert cohort["reader_ref"]["function"] == "run_release_gate"
    assert cohort["ci_ref"]["job"] == "fundamental-service-release-gate"
    assert len(cohort["test_refs"]) == 2


@pytest.mark.parametrize("mutation", ["missing", "tamper", "schema", "duplicate"])
def test_golden_cohort_rejects_integrity_mutations(tmp_path, mutation):
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    path = registry.GOLDEN_COHORT
    destination = tmp_path / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    copyfile(root / path, destination)
    blobs = {path: "e768051ceb7918a4cc14752b4a26853dae76657e"}
    if mutation == "missing":
        destination.unlink()
        blobs = {f"{registry.VERIFICATION_FIXTURES}/other.json": "other"}
    elif mutation == "tamper":
        raw = destination.read_bytes()
        destination.write_bytes(raw[:-1] + (b" " if raw[-1:] != b" " else b"!"))
    else:
        payload = json.loads(destination.read_bytes())
        if mutation == "schema":
            payload["schema_version"] = "wrong-v1"
        else:
            payload["cases"].append(payload["cases"][0])
        destination.write_bytes(canonical_json(payload))
    with pytest.raises(ValueError, match="golden cohort|absent"):
        registry.verification_cohort_references(tmp_path, blobs)


def test_cvr_current_debt_fixture_is_a_test_asset_with_historical_identity():
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    refs = registry.cvr_current_debt_references(root, registry.git_blobs(root, "HEAD"))
    asset = refs[registry.CVR_CURRENT_DEBT_FIXTURE]
    assert asset["status"] == "test"
    assert asset["owner"] == "Fundamental Service CVR current-debt mapping owner"
    assert asset["schema"]["source_identities"] == {
        "Q2": {"accession_number": "0000019871-26-000022", "period_end": "2026-06-30"},
        "Q3": {"accession_number": "0000019871-26-000025", "period_end": "2026-09-30"},
    }
    assert (
        asset["schema"]["q3_mapped_fact"]["normalized_field"]
        == "current_interest_bearing_debt"
    )
    assert asset["historical_evidence"]["sha256"] == registry.CVR_V31_FIXTURE_SHA256
    assert len(asset["reader_refs"]) == 4
    assert len(asset["test_refs"]) == 6
    assert "does not establish cutoff-bound common shares" in asset["claims_boundary"]


@pytest.mark.parametrize(
    ("mutation", "expected_message"),
    [
        ("missing", "absent CVR current-debt fixture"),
        ("tamper", "fixture bytes or Git blob differs"),
        ("issuer", "issuer/period/security differs"),
        ("period", "issuer/period/security differs"),
        ("security", "issuer/period/security differs"),
        ("debt_role", "Q3 mapped debt role differs"),
    ],
)
def test_cvr_current_debt_registry_refuses_mutated_source_identity(
    tmp_path, mutation, expected_message
):
    from scripts import fundamental_asset_registry as registry

    root = Path(__file__).resolve().parents[2]
    path = registry.CVR_CURRENT_DEBT_FIXTURE
    destination = tmp_path / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    copyfile(root / path, destination)
    blobs = {path: "4520d5fc603e31567ba6f14e137bcd4cb30d191e"}
    if mutation == "missing":
        destination.unlink()
        blobs = {
            "fundamental-service/tests/fixtures/other.json": "other",
            registry.CVR_CURRENT_DEBT_OWNER_TEST: "test-owner",
        }
    elif mutation == "tamper":
        raw = destination.read_bytes()
        destination.write_bytes(raw[:-1] + (b" " if raw[-1:] != b" " else b"!"))
    else:
        payload = json.loads(destination.read_bytes())
        source = payload["sources"]["Q3"]
        if mutation == "issuer":
            source["cik"] = "0000000000"
        elif mutation == "period":
            source["period_end"] = "2026-08-31"
        elif mutation == "security":
            source["security_id"] = "CVR-OTHER"
        else:
            for fact in source["facts"]:
                if fact.get("concept") == "us-gaap:OtherLiabilitiesCurrent":
                    fact["concept"] = "us-gaap:DebtInstrumentCarryingAmount"
                    break
        destination.write_bytes(canonical_json(payload))
    with pytest.raises(ValueError, match=expected_message):
        registry.cvr_current_debt_references(tmp_path, blobs)


@pytest.mark.parametrize("mutation", ["missing", "tamper", "wrong_protocol"])
def test_issue613_oracle_rejects_mutated_evidence(tmp_path, mutation):
    root = Path(__file__).resolve().parents[2]
    path = asset_registry.ISSUE613_ORACLE
    for relative in (
        path,
        asset_registry.ISSUE613_ACCEPTANCE,
        asset_registry.ISSUE613_RUNTIME,
    ):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(root / relative, destination)
    blobs = {path: "d21871aa3cf412958769fdd6a4b4884d4793d795"}
    if mutation == "missing":
        (tmp_path / path).unlink()
        blobs = {f"{asset_registry.EQUITY_RECONCILIATION}/other.json": "other"}
    elif mutation == "tamper":
        raw = (tmp_path / path).read_bytes()
        (tmp_path / path).write_bytes(raw[:-1] + (b" " if raw[-1:] != b" " else b"!"))
    else:
        raw = json.loads((tmp_path / path).read_bytes())
        raw["protocol"] = "wrong-v1"
        (tmp_path / path).write_bytes(canonical_json(raw))
    with pytest.raises(ValueError, match="issue613 oracle|absent"):
        equity_reconciliation_references(tmp_path, blobs)
