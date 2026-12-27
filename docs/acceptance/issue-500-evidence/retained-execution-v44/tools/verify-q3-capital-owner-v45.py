from __future__ import annotations

import base64
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_bytes())


def digest_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def digest_file(path: Path) -> str:
    return digest_bytes(path.read_bytes())


if len(sys.argv) != 4:
    raise SystemExit(
        "usage: verify-q3-capital-owner-v45.py RESULT_JSON CLOSURE_JSON RUNTIME_TUPLE_JSON"
    )

result_path = Path(sys.argv[1]).resolve()
closure_path = Path(sys.argv[2]).resolve()
runtime_tuple_path = Path(sys.argv[3]).resolve()
result = read_json(result_path)
closure = read_json(closure_path)
runtime_tuple = read_json(runtime_tuple_path)
source_owner = read_json(ROOT / "source-owner-result.json")

assert result["source_revision"] == "1bfe986b3c4b48c83a3eac128702d9ff00836481"
expected_service_source_hashes = {
    "accounting_roles.py": "2a7bad8468d5983b7c9e1fd49caf6d6b26e8cc75e064fd3c633dd94603d2ec0e",
    "app.py": "deac41c2d23b81e80044c65f5d5f8d2b9283bc98e7a4cba2baa93154d25528b0",
    "lease_liability_mapping.py": "d9eb8e86427296c9a765b3d3e1728677533ca9715d8656336e1bf1c0933c3772",
    "quarterly_mapping.py": "99b1b83064ba3c1688bd6f4e48224013db748906d5bf85cc27bc71848fe7217a",
    "source_acquisition.py": "d44334d5927ba8a31c755fe85e1dfd103f6f752d9384d0fa733ac80683b0dc8c",
    "q3_lease_mapping.py": "460a09f6dc346ba03de1220494393e144b087402b1d2d3505bb4c155f31faae8",
}
assert result["source_file_hashes"] == expected_service_source_hashes
assert runtime_tuple["service_image_id"].startswith("sha256:")
assert runtime_tuple["service_container_id"]
assert (
    runtime_tuple["compose_project"]
    == "value-investment-agent-denniswong-500-q3-capital-v45"
)
assert runtime_tuple["service_health"] == "healthy"
assert runtime_tuple["ready_status"] == 200
assert runtime_tuple["service_image_source_hashes"] == result["source_file_hashes"]
assert runtime_tuple["runtime_runner_sha256"] == digest_file(
    ROOT / "tools/run-q3-share-cash-owner-probes-v45.py"
)
assert runtime_tuple["runtime_overlay_sha256"] == digest_file(
    Path(
        "/Users/denniswong/.codex/issue-evidence/500-qualified/"
        "q3-capital-roles-v46/runtime/runtime-v45-overlay.yml"
    )
)
assert result["positive_owner_results_match"] is True
assert result["audit_rows_match"] is True
assert result["parser_preparation"]["http_status"] == 200
preparation_body = base64.b64decode(
    result["parser_preparation"]["response_body_base64"], validate=True
)
assert digest_bytes(preparation_body) == result["parser_preparation"]["response_sha256"]
preparation_response = json.loads(preparation_body)
assert (
    preparation_response["result"]["parser_fact_digest"]
    == result["parser_preparation"]["parser_fact_digest"]
)
assert (
    result["parser_preparation"]["source_raw_hash"]
    == source_owner["raw_content_sha256"]
)
assert (
    result["parser_preparation"]["parser_input_hash"]
    == source_owner["parser_input_sha256"]
)
assert (
    result["parser_preparation"]["parser_fact_digest"]
    == source_owner["parser_fact_digest"]
)
assert result["parser_preparation"]["report_artifact_hash"] in {
    ref["content_hash"]
    for ref in result["parser_preparation"]["parser_action_refs"]
    if ref["role"] == "sec-parser-action-report-v1"
}

cash = result["cash"]["decision"]
shares = result["common_shares"]["decision"]
leases = result["operating_leases"]["decision"]
assert result["cash"]["http_status"] == 200
assert cash["status"] == "approved"
assert cash["value"] == "633933"
assert cash["unit"] == "iso4217:USD"
assert cash["instant"] == "2026-09-30"
assert result["common_shares"]["http_status"] == 200
assert shares["status"] == "approved"
assert shares["value"] == "966132"
assert shares["unit"] == "xbrli:shares"
assert shares["instant"] == "2026-11-04"
assert shares["security_id"] == "CVR"
assert result["operating_leases"]["http_status"] == 200
assert leases["status"] == "approved"
assert leases["current_value"] == "106158"
assert leases["noncurrent_value"] == "262787"
assert leases["total_value"] == "368945"
assert Decimal(leases["current_value"]) + Decimal(
    leases["noncurrent_value"]
) == Decimal(leases["total_value"])
assert leases["unit"] == "iso4217:USD"
assert leases["instant"] == "2026-09-30"

overlap = leases["working_capital_overlap_evidence"]
expected_overlap = source_owner["working_capital_overlap_evidence"]
for field in (
    "accession_number",
    "issuer_id",
    "period_end",
    "unit",
    "current_value",
    "gross_current_liabilities_value",
    "current_fact_digest",
    "gross_current_liabilities_fact_digest",
    "document_hash",
):
    assert overlap[field] == expected_overlap[field]
assert overlap["current_row_index"] == 23
assert overlap["gross_current_liabilities_row_index"] == 26
assert overlap["table_index"] == expected_overlap["table_index"] == 5
assert overlap["current_row_path"] == expected_overlap["current_row_path"]
assert (
    overlap["gross_current_liabilities_row_path"]
    == expected_overlap["gross_current_liabilities_row_path"]
)
assert overlap["current_row_text"].startswith(
    "Current portion of operating lease liability 106,158"
)
assert overlap["gross_current_liabilities_row_text"].startswith(
    "Total current liabilities 5,085,246"
)

assert closure["protocol"] == "issue500-q3-share-cash-owner-closure-export-v1"
assert len(closure["artifacts"]) == result["artifact_closure"]["artifact_count"] == 15
assert digest_file(closure_path) == result["artifact_closure"]["sha256"]
receipt_artifact_ids = {
    "sec-response:087261c734a38bdc658c915216fca3d9fd53a6909bbb135dc9a555f6cf4e16da",
    "sec-response:84402acc3c6d11f2bbb35c11faf8779c65a35ea357c49fccb0ccca778aeb28a7",
    "sec-response:35f064ed886040a23ea9ac0f4bbf19c053d59a908840a3dafc1daaa4824da856",
    "sec-response:ba4042706e9c15b7a90ae6b393414c2480a989176b2955cddc8560054ee80d2c",
}
expected_artifact_ids = (
    receipt_artifact_ids
    | {ref["artifact_id"] for ref in result["parser_preparation"]["parser_action_refs"]}
    | {item["artifact_id"] for item in result["persisted_decisions"]}
)
records: dict[str, dict[str, object]] = {}
artifact_bodies: dict[str, bytes] = {}
for item in closure["artifacts"]:
    body = base64.b64decode(item["body_base64"], validate=True)
    record = item["record"]
    body_hash = digest_bytes(body)
    assert len(body) == item["byte_length"]
    assert body_hash == item["body_sha256"] == record["content_hash"]
    assert record["artifact_id"] not in records
    records[record["artifact_id"]] = record
    artifact_bodies[record["artifact_id"]] = body
assert set(records) == expected_artifact_ids
for ref in result["parser_preparation"]["parser_action_refs"]:
    assert records[ref["artifact_id"]]["content_hash"] == ref["content_hash"]

persisted = {
    item["artifact_id"]: item["content_hash"] for item in result["persisted_decisions"]
}
assert len(persisted) == 3
decision_payloads = (cash, shares, leases)
persisted_payloads = []
for artifact_id, content_hash in persisted.items():
    assert artifact_id in records
    assert records[artifact_id]["content_hash"] == content_hash
    persisted_decision = json.loads(artifact_bodies[artifact_id])
    persisted_payloads.append(json.dumps(persisted_decision, sort_keys=True))
assert sorted(persisted_payloads) == sorted(
    json.dumps(decision, sort_keys=True) for decision in decision_payloads
)

for response_name, decision_name in (
    ("cash", "cash"),
    ("common_shares", "common_shares"),
    ("operating_leases", "operating_leases"),
):
    response = result[response_name]
    response_body = base64.b64decode(response["response_body_base64"], validate=True)
    assert digest_bytes(response_body) == response["response_sha256"]
    assert response["http_status"] == 200
    assert json.loads(response_body)["result"] == result[decision_name]["decision"]

audits_by_outcome = {audit["outcome"]: audit for audit in result["audits"]}
expected_audits = (
    ("quarterly-cash-mapping-approved", cash),
    ("quarterly-common-share-mapping-approved", shares),
    ("quarterly-operating-lease-mapping-approved", leases),
)
assert set(audits_by_outcome) == {outcome for outcome, _ in expected_audits}
for outcome, decision in expected_audits:
    audit = audits_by_outcome[outcome]
    assert audit["source_hash_count"] == len(audit["source_hashes"])
    assert sorted(set(audit["source_hashes"])) == sorted(set(decision["evidence_refs"]))

summary = {
    "protocol": "issue500-q3-capital-owner-service-verification-v45",
    "service_source_revision": result["source_revision"],
    "issuer_id": source_owner["issuer_id"],
    "accession_number": source_owner["accession_number"],
    "raw_source_sha256": result["parser_preparation"]["source_raw_hash"],
    "parser_input_sha256": result["parser_preparation"]["parser_input_hash"],
    "parser_fact_digest": result["parser_preparation"]["parser_fact_digest"],
    "parser_report_artifact_hash": result["parser_preparation"]["report_artifact_hash"],
    "cash": {
        "status": cash["status"],
        "value": cash["value"],
        "unit": cash["unit"],
        "instant": cash["instant"],
    },
    "common_shares": {
        "status": shares["status"],
        "value": shares["value"],
        "unit": shares["unit"],
        "instant": shares["instant"],
        "security_id": shares["security_id"],
    },
    "operating_leases": {
        "status": leases["status"],
        "current_value": leases["current_value"],
        "noncurrent_value": leases["noncurrent_value"],
        "total_value": leases["total_value"],
        "unit": leases["unit"],
        "instant": leases["instant"],
        "overlap_current_row_index": overlap["current_row_index"],
        "overlap_total_current_liabilities_row_index": overlap[
            "gross_current_liabilities_row_index"
        ],
    },
    "persisted_decisions": result["persisted_decisions"],
    "audit_rows": result["audits"],
    "runtime_output_sha256": digest_file(result_path),
    "artifact_closure_sha256": digest_file(closure_path),
    "artifact_closure_count": len(closure["artifacts"]),
    "runtime_tuple_sha256": digest_file(runtime_tuple_path),
    "service_image_id": runtime_tuple["service_image_id"],
    "service_container_id": runtime_tuple["service_container_id"],
    "compose_config_hash": runtime_tuple["compose_config_hash"],
    "source_file_hashes": result["source_file_hashes"],
    "positive_owner_routes_verified": True,
    "formal_release_or_valuation_authority": False,
}
destination = ROOT / "q3-capital-owner-runtime-verification-v45.json"
destination.write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
print(json.dumps(summary, sort_keys=True))
