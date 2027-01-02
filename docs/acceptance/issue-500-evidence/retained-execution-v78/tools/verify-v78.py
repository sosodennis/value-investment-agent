from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from fundamental_service.retained_annual_mapping import retained_annual_mapping_policy
from fundamental_service.serialization import sha256_digest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE_ROOT = REPOSITORY / "fundamental-service/src/fundamental_service"
OFFICIAL_ROOT = ROOT / "official"
PREDECESSOR_ROOT = (
    REPOSITORY / "docs/acceptance/issue-500-evidence/retained-execution-v77"
)
RESOURCE_PATH = (
    PACKAGE_ROOT / "resources/retained-annual-mapping-31b-execution-500-v78.json"
)
PREDECESSOR_PATH = (
    PACKAGE_ROOT / "resources/retained-annual-mapping-31b-execution-500-v77.json"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_bytes())


def verify_code_identity(
    identity: dict[str, object], current_sources: dict[str, str]
) -> None:
    modules = identity["modules"]
    for module_identity in modules.values():
        source_name = Path(module_identity["path"]).name
        assert module_identity["path"] == (
            f"fundamental-service/src/fundamental_service/{source_name}"
        )
        assert current_sources[source_name] == module_identity["sha256"]
    assert (
        modules["parser_output_contracts"]["sha256"]
        == (current_sources["parser_output_contracts.py"])
    )


def verify_revision_files(revision: object, paths: tuple[Path, ...]) -> None:
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise AssertionError("Replay must identify a full Git commit")
    for path in paths:
        relative_path = path.relative_to(REPOSITORY).as_posix()
        committed = subprocess.check_output(
            ["git", "show", f"{revision}:{relative_path}"], cwd=REPOSITORY
        )
        assert hashlib.sha256(committed).hexdigest() == digest(
            path
        ), f"Replay commit does not contain the verified {relative_path}"


resource = read_json(ROOT / "candidate-resource.json")
installed_resource = read_json(RESOURCE_PATH)
freeze = read_json(ROOT / "source-freeze.json")
frozen_sources = read_json(ROOT / "executing-sources-frozen.json")
changed = read_json(ROOT / "changed-executing-sources.json")
qualification_input = read_json(ROOT / "qualification-input.json")
qualification_output = read_json(ROOT / "qualification-output.json")
role_inventory = read_json(ROOT / "predecessor-role-inventory.json")
candidate_identity_path = ROOT / "code-identity.json"
candidate_identity = read_json(candidate_identity_path)
official_identity = read_json(OFFICIAL_ROOT / "code-identity.json")
predecessor = read_json(PREDECESSOR_PATH)
predecessor_copy_path = PREDECESSOR_ROOT / "candidate-resource.json"

current_sources = {name: digest(PACKAGE_ROOT / name) for name in sorted(frozen_sources)}
closure_digest = sha256_digest(current_sources)

candidate_mapping_path = ROOT / "candidate/qualification-output.json"
official_mapping_path = OFFICIAL_ROOT / "qualification-output.json"
candidate_historical_path = ROOT / "candidate/historical-output.json"
official_historical_path = OFFICIAL_ROOT / "historical-output.json"
candidate_mapping = read_json(candidate_mapping_path)
official_mapping = read_json(official_mapping_path)
candidate_historical = read_json(candidate_historical_path)
official_historical = read_json(official_historical_path)
predecessor_candidate_mapping = read_json(
    PREDECESSOR_ROOT / "candidate/qualification-output.json"
)
predecessor_candidate_historical = read_json(
    PREDECESSOR_ROOT / "candidate/historical-output.json"
)
predecessor_official_mapping = read_json(
    PREDECESSOR_ROOT / "official/qualification-output.json"
)
predecessor_official_historical = read_json(
    PREDECESSOR_ROOT / "official/historical-output.json"
)

assert resource == installed_resource
assert resource["qualification_id"] == "issue500-original31b-execution-v78"
assert predecessor["qualification_id"] == "issue500-original31b-execution-v77"
assert freeze["predecessor_qualification_id"] == predecessor["qualification_id"]
assert digest(PREDECESSOR_PATH) == freeze["predecessor_resource_sha256"]
assert digest(PREDECESSOR_PATH) == digest(predecessor_copy_path)
assert current_sources == frozen_sources
assert current_sources.keys() == predecessor["executing_sources"].keys()
assert (
    {
        name
        for name, digest in current_sources.items()
        if digest != predecessor["executing_sources"].get(name)
    }
    == set(changed)
    == {
        "arelle_parser.py",
        "automatic_data_release.py",
        "automatic_mapping.py",
        "automatic_mapping_disclosures.py",
        "automatic_mapping_runner.py",
        "automatic_source_mapping.py",
        "award_disclosure_mapping.py",
        "common_stock_mapping.py",
        "composite_debt_mapping.py",
        "current_debt_mapping.py",
        "equity_coverage.py",
        "facts.py",
        "ingestion.py",
        "issuer_classification.py",
        "issuer_identity.py",
        "issuer_release_evidence.py",
        "lease_liability_mapping.py",
        "mapping_input_identity.py",
        "mapping_input_storage.py",
        "metadata.py",
        "original_preparation.py",
        "parser_action_evidence.py",
        "parser_action_identity.py",
        "parser_actions.py",
        "preparation_runner.py",
        "primary_statement_scope.py",
        "q3_asset_perimeter_mapping.py",
        "q3_lease_mapping.py",
        "quarterly_capital_fact_set.py",
        "quarterly_mapping.py",
        "registered_accrued_operating_liabilities.py",
        "registered_capital_expenditure.py",
        "registered_depreciation.py",
        "registered_investment_assets.py",
        "registered_liability_residuals.py",
        "registered_noncontrolling_equity.py",
        "registered_revenue.py",
        "registered_statement_rows.py",
        "regulatory_validation.py",
        "replay.py",
        "sec_capture.py",
        "sec_classification_source.py",
        "sec_integrity.py",
        "sec_jurisdiction_source.py",
        "sec_rebuild.py",
        "sec_source.py",
        "snapshots.py",
        "source_acquisition.py",
        "standard_accounting_representations.py",
        "statement_cash.py",
        "statement_cash_membership.py",
        "statement_equity.py",
        "statement_issuer_scope.py",
    }
)
assert closure_digest == resource["executing_closure_digest"]
if resource["executing_sources"] != current_sources:
    raise AssertionError("V78 resource source map differs from frozen closure")
assert freeze["executing_source_count"] == len(current_sources)
assert freeze["changed_executing_sources"] == changed
assert qualification_input["changed_executing_sources"] == changed
assert qualification_input["executing_closure_digest"] == closure_digest
for source_name, source_hashes in changed.items():
    if source_hashes.get("before_exists") is False:
        assert source_name not in predecessor["executing_sources"]
        assert source_hashes["before"] is None
    else:
        assert predecessor["executing_sources"][source_name] == source_hashes["before"]
    assert frozen_sources[source_name] == source_hashes["after"]

assert sha256_digest(qualification_input) == resource["qualification_input_digest"]
assert sha256_digest(qualification_output) == resource["qualification_output_digest"]
assert qualification_input["candidate_revision"] == freeze["candidate_revision"]
assert qualification_input["branch_base_revision"] == freeze["branch_base_revision"]
assert (
    qualification_input["outside_closure_changes"] == freeze["outside_closure_changes"]
)
qualification_tool_source_hashes = {
    name: digest(ROOT / "tools" / name)
    for name in (
        "freeze-v78.py",
        "build-candidate-resource.py",
        "verify-v78.py",
    )
}
assert (
    qualification_input["qualification_tool_source_hashes"]
    == freeze["qualification_tool_source_hashes"]
    == qualification_tool_source_hashes
)
assert (
    qualification_input["predecessor_qualification_id"]
    == predecessor["qualification_id"]
)
assert qualification_input["predecessor_resource_sha256"] == digest(PREDECESSOR_PATH)
assert qualification_input["source_freeze_sha256"] == digest(
    ROOT / "source-freeze.json"
)
assert qualification_input["predecessor_role_inventory_sha256"] == digest(
    ROOT / "predecessor-role-inventory.json"
)
assert qualification_input["replay_input_manifest_sha256"] == digest(
    ROOT / "replay-input-manifest.json"
)
assert qualification_input["candidate_code_identity_sha256"] == digest(
    candidate_identity_path
)
assert qualification_input["uv_lock_sha256"] == digest(
    REPOSITORY / "fundamental-service/uv.lock"
)
locator_path = os.environ.get("ISSUE500_REPLAY_INPUT_LOCATOR")
if not locator_path:
    raise AssertionError(
        "ISSUE500_REPLAY_INPUT_LOCATOR is required for receipt verification"
    )
assert qualification_input["private_replay_locator_sha256"] == digest(
    Path(locator_path)
)

replay_tool_paths = {
    "candidate-historical.py": ROOT / "tools/replay-scripts/candidate-historical.py",
    "candidate-replay.py": ROOT / "tools/replay-scripts/candidate-replay.py",
    "qualification_setup.py": ROOT / "tools/replay-scripts/qualification_setup.py",
}
assert qualification_input["replay_tool_source_hashes"] == {
    name: digest(path) for name, path in replay_tool_paths.items()
}

candidate_revision = qualification_input["candidate_revision"]
installation_revision = official_identity["repository_revision"]
assert candidate_identity["repository_revision"] == candidate_revision
assert (
    installation_revision != candidate_revision
), "Installed replay must identify the installation commit"
verify_revision_files(
    installation_revision,
    (PACKAGE_ROOT / "retained_annual_mapping.py", RESOURCE_PATH),
)
verify_revision_files(
    candidate_revision,
    tuple(PACKAGE_ROOT / source_name for source_name in changed),
)
candidate_loader_bytes = subprocess.check_output(
    [
        "git",
        "show",
        f"{candidate_revision}:fundamental-service/src/fundamental_service/retained_annual_mapping.py",
    ],
    cwd=REPOSITORY,
)
assert (
    hashlib.sha256(candidate_loader_bytes).hexdigest()
    == candidate_identity["retained_annual_mapping_loader_sha256"]
)
verify_code_identity(candidate_identity, current_sources)
verify_code_identity(official_identity, current_sources)
assert (
    candidate_identity["retained_annual_mapping_loader_sha256"]
    == freeze["outside_closure_changes"]["retained_annual_mapping.py"]["after_sha256"]
)
assert candidate_identity["profile_id"] == "us-gaap-nonfinancial-annual-v4"
assert candidate_identity["cash_policy"] == "source-primary-cash-relations-v2"
assert official_identity["retained_annual_mapping_loader_sha256"] == digest(
    PACKAGE_ROOT / "retained_annual_mapping.py"
)

installed_policy = retained_annual_mapping_policy()
assert installed_policy._executing_sources == resource["executing_sources"]
assert candidate_mapping == official_mapping
assert candidate_mapping == predecessor_candidate_mapping
assert candidate_mapping == predecessor_official_mapping
assert candidate_historical == predecessor_candidate_historical
assert {
    key: value
    for key, value in candidate_historical.items()
    if key != "retained_reprojection"
} == {
    key: value
    for key, value in predecessor_official_historical.items()
    if key != "retained_reprojection"
}
assert {
    key: value
    for key, value in candidate_historical.items()
    if key != "retained_reprojection"
} == {
    key: value
    for key, value in official_historical.items()
    if key != "retained_reprojection"
}
assert candidate_historical["retained_reprojection"] == (
    "candidate_execution_source_snapshot"
)
assert official_historical["retained_reprojection"] == "deployment_loader"
assert candidate_mapping["count"] == 500
assert candidate_mapping["statuses"] == {"approved": 490, "abstain": 10}
assert qualification_output["mapping_status"] == "PASS_SAVED_CANONICAL_500"
assert qualification_output["mapping_decisions"] == candidate_mapping["count"]
assert qualification_output["mapping_statuses"] == candidate_mapping["statuses"]
assert qualification_input["mapping_output_sha256"] == digest(candidate_mapping_path)
assert qualification_input["historical_output_sha256"] == digest(
    candidate_historical_path
)
assert qualification_output["mapping_output_sha256"] == digest(candidate_mapping_path)
assert qualification_output["historical_output_sha256"] == digest(
    candidate_historical_path
)
assert official_historical["status"] == "PASS"
assert len(official_historical["cases"]) == 4
historical_classifications = sum(
    len(case["v1_classifications"]) for case in official_historical["cases"]
)
assert historical_classifications == 20
assert qualification_output["historical_status"] == "PASS"
assert qualification_output["historical_publications"] == len(
    official_historical["cases"]
)
assert qualification_output["historical_classifications"] == historical_classifications
assert qualification_output["authority_limit"] == (
    "no new release, publication, calculation or valuation authority"
)
assert qualification_output["source_probe_is_positive_valuation"] is False
assert role_inventory["decision_count"] == 500
assert role_inventory["lease_role_counts"] == {}
assert qualification_input["revalidation_disposition"] == (
    "full-candidate-and-installed-loader-replay"
)

summary = {
    "protocol": "issue500-retained-annual-verification-v78",
    "qualification_id": resource["qualification_id"],
    "resource_sha256": digest(RESOURCE_PATH),
    "predecessor_id": predecessor["qualification_id"],
    "predecessor_sha256": digest(PREDECESSOR_PATH),
    "executing_source_count": len(current_sources),
    "executing_closure_digest": closure_digest,
    "mapping_decisions": candidate_mapping["count"],
    "mapping_statuses": candidate_mapping["statuses"],
    "candidate_mapping_sha256": digest(candidate_mapping_path),
    "official_mapping_sha256": digest(official_mapping_path),
    "candidate_historical_sha256": digest(candidate_historical_path),
    "official_historical_sha256": digest(official_historical_path),
    "historical_publications": len(official_historical["cases"]),
    "historical_classifications": historical_classifications,
    "candidate_revision": candidate_revision,
    "installation_revision": installation_revision,
    "installed_code_identity_sha256": digest(OFFICIAL_ROOT / "code-identity.json"),
    "candidate_code_identity_sha256": digest(candidate_identity_path),
    "candidate_loader_sha256": candidate_identity[
        "retained_annual_mapping_loader_sha256"
    ],
    "official_loader_sha256": official_identity[
        "retained_annual_mapping_loader_sha256"
    ],
    "verifier_sha256": digest(ROOT / "tools/verify-v78.py"),
    "qualification_input_digest": resource["qualification_input_digest"],
    "qualification_output_digest": resource["qualification_output_digest"],
    "private_replay_locator_sha256": qualification_input[
        "private_replay_locator_sha256"
    ],
    "private_replay_locator_verified": True,
    "installed_loader_policy_verified": True,
    "source_probe_is_positive_valuation": False,
    "status": "PASS_CANDIDATE_AND_INSTALLED_LOADER",
}
summary_path = ROOT / "verification-summary.json"
summary_path.write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
print(json.dumps(summary, sort_keys=True))
