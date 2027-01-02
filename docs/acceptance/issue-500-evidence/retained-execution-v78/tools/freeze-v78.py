from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from fundamental_service.serialization import sha256_digest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path.cwd().resolve()
PACKAGE = REPOSITORY / "fundamental-service/src/fundamental_service"
PREDECESSOR = PACKAGE / "resources/retained-annual-mapping-31b-execution-500-v77.json"
PREDECESSOR_ROOT = (
    REPOSITORY / "docs/acceptance/issue-500-evidence/retained-execution-v77"
)
PREDECESSOR_COPY = PREDECESSOR_ROOT / "candidate-resource.json"
EXPECTED_CHANGED_SOURCES = {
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


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path: Path, value: object) -> None:
    encoded = json.dumps(value, sort_keys=True, indent=2).encode() + b"\n"
    if path.exists():
        if path.read_bytes() != encoded:
            raise RuntimeError(f"refusing to replace frozen evidence: {path}")
        return
    path.write_bytes(encoded)


predecessor_raw = PREDECESSOR.read_bytes()
predecessor = json.loads(predecessor_raw)
predecessor_sha256 = hashlib.sha256(predecessor_raw).hexdigest()
if predecessor_sha256 != digest(PREDECESSOR_COPY):
    raise RuntimeError("installed v77 predecessor differs from its retained resource")
if predecessor["qualification_id"] != "issue500-original31b-execution-v77":
    raise RuntimeError("V78 predecessor is not the qualified v77 resource")

source_names = set(predecessor["executing_sources"])
executing_sources = {name: digest(PACKAGE / name) for name in sorted(source_names)}
changed_sources = {
    name: {
        "before": predecessor["executing_sources"].get(name),
        "after": current_hash,
        "before_exists": name in predecessor["executing_sources"],
    }
    for name, current_hash in executing_sources.items()
    if predecessor["executing_sources"].get(name) != current_hash
}
if set(changed_sources) != EXPECTED_CHANGED_SOURCES:
    raise RuntimeError(
        "V78 changed execution sources differ from the clean capability cutover: "
        f"{sorted(changed_sources)}"
    )

candidate_revision = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=REPOSITORY, text=True
).strip()
branch_base_revision = subprocess.check_output(
    ["git", "merge-base", "origin/main", "HEAD"], cwd=REPOSITORY, text=True
).strip()
candidate_loader_sha256 = digest(PACKAGE / "retained_annual_mapping.py")
predecessor_official_identity = json.loads(
    (PREDECESSOR_ROOT / "official/code-identity.json").read_bytes()
)
outside_closure_changes = {
    "retained_annual_mapping.py": {
        "before_sha256": predecessor_official_identity[
            "retained_annual_mapping_loader_sha256"
        ],
        "after_sha256": candidate_loader_sha256,
        "before_exists": True,
    }
}
qualification_tool_source_hashes = {
    name: digest(ROOT / "tools" / name)
    for name in (
        "freeze-v78.py",
        "build-candidate-resource.py",
        "verify-v78.py",
    )
}

freeze = {
    "protocol": "issue500-retained-annual-successor-freeze-v78",
    "candidate_revision": candidate_revision,
    "branch_base_revision": branch_base_revision,
    "predecessor_qualification_id": predecessor["qualification_id"],
    "predecessor_resource_sha256": predecessor_sha256,
    "executing_source_count": len(executing_sources),
    "executing_closure_digest": sha256_digest(executing_sources),
    "changed_executing_sources": changed_sources,
    "outside_closure_changes": outside_closure_changes,
    "qualification_tool_source_hashes": qualification_tool_source_hashes,
    "revalidation_disposition": "full-candidate-and-installed-loader-replay",
}
write_once(ROOT / "executing-sources-frozen.json", executing_sources)
write_once(ROOT / "changed-executing-sources.json", changed_sources)
write_once(ROOT / "source-freeze.json", freeze)
print(json.dumps(freeze, sort_keys=True))
