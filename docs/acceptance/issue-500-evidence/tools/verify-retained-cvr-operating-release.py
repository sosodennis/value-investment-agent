from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

RELEASE_READBACK_SHA256 = (
    "6ba2d750518af9f57d036174e426c84e15ed91b90711b785765f485d0290134c"
)
FCFF_ROLE_DISPOSITION_SHA256 = (
    "c0a15091d9f5387785e4789c902816c440ff754236768f2874c32250cfaa6554"
)
CUTOFF = "2026-12-26T08:30:40.918930Z"
EXPECTED_REQUIREMENTS_DIGEST = (
    "090407d0babbd7717639a8fb5f9157c43a95254ff8a2996ee09ee73dbb7cfbef"
)
EXPECTED_MANIFEST_DIGEST = (
    "667c9da1c3659384642490388de305b38ad7fdea253bcada886562ce0abf6c14"
)
EXPECTED_SOURCE_MANIFEST_DIGEST = (
    "2de3e34c9e22db998b085c455ebcfd06d5ca57b8aeb50097922852d0c140d2c7"
)
EXPECTED_FACT_SET_DIGEST = (
    "dc4a118b7b2fbf4b67e14214a08e31c661cc38761b60f97f0e1ccac75bd592e8"
)
EXPECTED_VERIFIER_ID = "issue500-cvr-operating-acceptance-release-20261226"
EXPECTED_VERIFICATION_SUITE = (
    "0c231b0fd98184cf89048091471eb5b0e000bb3e583bb6c313022336e6315101"
)
EXPECTED_GATE_IDS = {
    "manifest-integrity-v1",
    "mapping-review-v1",
    "offline-replay-v1",
    "quality-policy-v1",
    "read-only-canary-v1",
    "regulatory-validation-v1",
    "snapshot-fact-membership-v1",
    "taxonomy-parser-compatibility-v1",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise TypeError(f"expected a JSON object in {path}")
    return value


def verify_release(readback_path: Path, disposition_path: Path) -> dict[str, Any]:
    if sha256(readback_path) != RELEASE_READBACK_SHA256:
        raise ValueError("retained release readback SHA-256 differs")
    if sha256(disposition_path) != FCFF_ROLE_DISPOSITION_SHA256:
        raise ValueError("retained FCFF role disposition SHA-256 differs")

    readback = load_json(readback_path)
    disposition = load_json(disposition_path)
    manifest = readback["manifest"]
    verification = readback["verification"]
    identity = manifest["identity_resolution"]["identity"]

    if identity != {
        "currency": "USD",
        "domicile": "US",
        "issuer_id": "0000019871",
        "issuer_name": "CHICAGO RIVET & MACHINE CO",
        "reporting_basis": "us-gaap",
        "security_id": "CVR",
        "share_class": "CVR",
    }:
        raise ValueError("issuer operating release identity differs")
    if manifest["release_id"] != "issue500-cvr-staging-20261226":
        raise ValueError("issuer operating release id differs")
    if manifest["model_id"] != "fcff_dcf" or manifest["model_version"] != "fcff_dcf-v2":
        raise ValueError("issuer operating release model differs")
    if manifest["requirements_profile_digest"] != EXPECTED_REQUIREMENTS_DIGEST:
        raise ValueError("issuer operating requirements profile differs")
    if manifest["manifest_digest"] != EXPECTED_MANIFEST_DIGEST:
        raise ValueError("issuer operating manifest digest differs")
    if verification["manifest_digest"] != EXPECTED_MANIFEST_DIGEST:
        raise ValueError("verification receipt is bound to a different manifest")
    if verification["verifier_id"] != EXPECTED_VERIFIER_ID:
        raise ValueError("issuer operating verifier identity differs")
    if verification["verification_suite_digest"] != EXPECTED_VERIFICATION_SUITE:
        raise ValueError("issuer operating verification suite differs")
    if set(verification["passed_gate_ids"]) != EXPECTED_GATE_IDS:
        raise ValueError("issuer operating verification gate set differs")
    if not verification.get("signature") or len(verification["mapping_reviews"]) != 24:
        raise ValueError("issuer operating verification receipt is incomplete")

    facts = readback["facts"]
    mappings = readback["mappings"]
    if len(facts) != 36 or len(mappings) != 24:
        raise ValueError("issuer operating fact or mapping count differs")
    if any(fact["available_at"] > CUTOFF for fact in facts):
        raise ValueError("issuer operating fact became available after the cutoff")
    if any(
        source["available_at"] > CUTOFF
        for source in manifest["identity_resolution"]["source_evidence"]
    ):
        raise ValueError("issuer identity evidence became available after the cutoff")
    if any(
        original["decision_at"] != CUTOFF
        for source in readback["sources"]
        for original in source["originals"]
    ):
        raise ValueError("issuer operating original uses a different decision cutoff")
    fact_counts = Counter(fact["normalized_field"] for fact in facts)
    required_fields = set(manifest["required_fields"])
    if len(required_fields) != 12 or any(
        fact_counts[field] != 3 for field in required_fields
    ):
        raise ValueError(
            "issuer operating release does not cover three periods per required role"
        )

    snapshot = manifest["snapshot_refs"]
    if (
        len(snapshot) != 1
        or snapshot[0]["manifest_digest"] != EXPECTED_SOURCE_MANIFEST_DIGEST
    ):
        raise ValueError("issuer operating snapshot reference differs")
    if snapshot[0]["fact_set_digest"] != EXPECTED_FACT_SET_DIGEST:
        raise ValueError("issuer operating source fact-set digest differs")
    snapshot_fact_ids = {fact["fact_id"] for fact in snapshot[0]["facts"]}
    if snapshot_fact_ids != {fact["fact_id"] for fact in facts}:
        raise ValueError("release facts differ from source snapshot membership")

    mapping_by_id = {mapping["decision_id"]: mapping for mapping in mappings}
    mapping_ref_ids = {mapping["mapping_id"] for mapping in manifest["mapping_refs"]}
    if mapping_ref_ids != set(mapping_by_id):
        raise ValueError("manifest mapping membership differs from release mappings")
    review_ids = {review["mapping_id"] for review in verification["mapping_reviews"]}
    if review_ids != mapping_ref_ids:
        raise ValueError("verification reviews differ from release mapping membership")
    for mapping in mappings:
        if mapping["status"] != "approved":
            raise ValueError("issuer operating release contains a non-approved mapping")

    annual_rows = disposition["annual_history"]["roles"]
    if len(annual_rows) != 18:
        raise ValueError("FCFF annual owner disposition does not contain 18 rows")
    release_by_period_role = {
        (fact["normalized_field"], fact["period_start"], fact["period_end"]): fact
        for fact in facts
    }
    concept_selection_differences = []
    for row in annual_rows:
        key = (row["role"], row["period_start"], row["period_end"])
        fact = release_by_period_role[key]
        mapping = mapping_by_id[fact["mapping_decision_id"]]
        if (
            fact["value"] != row["value"]
            or fact["currency"] != row["currency"]
            or fact["unit"] != row["unit"]
            or fact["quality"] != "verified"
            or fact["issuer_id"] != "0000019871"
            or fact["accession_number"] != row["source"]["accession"]
            or fact["source"]["content_hash"] != row["source"]["raw_sha256"]
            or fact["available_at"] != row["source"]["available_at"]
            or fact["context"]["start_date"] != row["period_start"]
            or fact["context"]["end_date"] != row["period_end"]
            or mapping["normalized_field"] != row["role"]
            or mapping["observation_scope"]["accession_number"]
            != row["source"]["accession"]
            or mapping["observation_scope"]["raw_content_hash"]
            != row["source"]["raw_sha256"]
            or mapping["observation_scope"]["parser_input_hash"]
            != row["source"]["parser_input_sha256"]
            or not row["eligible"]
            or row["missing"]
            or row["conflict"]
            or row["unsupported"]
        ):
            raise ValueError(
                f"annual release fact differs from owner disposition {key}"
            )
        if fact["concept"] != row["concept"]:
            concept_selection_differences.append(
                {
                    "role": row["role"],
                    "period": row["period"],
                    "owner_concept": row["concept"],
                    "release_concept": fact["concept"],
                    "mapping_decision_id": mapping["decision_id"],
                }
            )

    return {
        "status": "PASS_RETAINED_FCFF_INPUT_ROLE_ADMISSION",
        "readback_sha256": sha256(readback_path),
        "manifest_digest": manifest["manifest_digest"],
        "verification_digest": verification["verification_digest"],
        "valuation_cutoff": CUTOFF,
        "model_id": manifest["model_id"],
        "model_version": manifest["model_version"],
        "requirements_profile_digest": manifest["requirements_profile_digest"],
        "source_snapshot_id": snapshot[0]["snapshot_id"],
        "source_manifest_digest": snapshot[0]["manifest_digest"],
        "source_fact_set_digest": snapshot[0]["fact_set_digest"],
        "required_role_count": len(required_fields),
        "release_fact_count": len(facts),
        "approved_mapping_count": len(mappings),
        "matched_annual_fcff_role_rows": len(annual_rows),
        "concept_selection_differences": concept_selection_differences,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify retained CVR annual FCFF input roles in the signed operating release."
    )
    parser.add_argument("release_readback", type=Path)
    parser.add_argument("fcff_role_disposition", type=Path)
    arguments = parser.parse_args()
    print(
        json.dumps(
            verify_release(arguments.release_readback, arguments.fcff_role_disposition),
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
