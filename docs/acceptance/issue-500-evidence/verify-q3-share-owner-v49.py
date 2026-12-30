"""Verify retained public Q3 share-owner output and its artifact closure."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path

ACCESSION = "0000019871-26-000025"
SOURCE_REVISION = "68213a25b73bef6944973ff97c7b23c5a8dbdfdf"
RAW_SOURCE_SHA256 = "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
PARSER_INPUT_SHA256 = "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
PARSER_FACT_DIGEST = "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
OUTSTANDING_FACT_DIGEST = (
    "ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    output_path = args.evidence_directory / "owner-output.jsonl"
    closure_path = args.evidence_directory / "artifact-closure.json"
    output_bytes = output_path.read_bytes()
    closure_bytes = closure_path.read_bytes()
    output = json.loads(output_bytes)
    closure = json.loads(closure_bytes)
    decision = output["common_shares"]["decision"]
    decision_id = next(
        item["artifact_id"]
        for item in output["persisted_decisions"]
        if item["artifact_id"].startswith("quarterly-common-shares-decision-v1:")
    )
    decision_hash = next(
        item["content_hash"]
        for item in output["persisted_decisions"]
        if item["artifact_id"] == decision_id
    )

    assert output["source_revision"] == SOURCE_REVISION
    assert output["positive_owner_results_match"] is True
    assert output["audit_rows_match"] is True
    assert output["parser_preparation"]["source_raw_hash"] == RAW_SOURCE_SHA256
    assert output["parser_preparation"]["parser_input_hash"] == PARSER_INPUT_SHA256
    assert output["parser_preparation"]["parser_fact_digest"] == PARSER_FACT_DIGEST
    assert output["share_reconciliation"] == {
        "eligible_observation_digests": [OUTSTANDING_FACT_DIGEST],
        "issued": "1138096",
        "measurement_date": "2026-09-30",
        "outstanding": "966132",
        "reconciliation_matches": True,
        "treasury": "171964",
        "unit": "xbrli:shares",
    }
    assert decision["status"] == "approved"
    assert decision["instant"] == "2026-09-30"
    assert decision["security_id"] == "CVR"
    assert decision["value"] == "966132"
    assert decision["unit"] == "xbrli:shares"
    assert decision["eligible_observation_digests"] == [OUTSTANDING_FACT_DIGEST]
    assert decision_id.endswith(decision_hash)
    assert len(closure["artifacts"]) == output["artifact_closure"]["artifact_count"]
    assert (
        hashlib.sha256(closure_bytes).hexdigest()
        == output["artifact_closure"]["sha256"]
    )
    closure_by_id = {}
    closure_payloads = {}
    for entry in closure["artifacts"]:
        body = base64.b64decode(entry["body_base64"], validate=True)
        body_hash = hashlib.sha256(body).hexdigest()
        record = entry["record"]
        assert len(body) == entry["byte_length"]
        assert body_hash == entry["body_sha256"] == record["content_hash"]
        assert record["status"] == "valid"
        closure_by_id[record["artifact_id"]] = body_hash
        closure_payloads[record["artifact_id"]] = json.loads(body)
    assert closure_by_id[decision_id] == decision_hash
    assert closure_payloads[decision_id] == decision

    print(
        json.dumps(
            {
                "accession": ACCESSION,
                "artifact_closure_sha256": hashlib.sha256(closure_bytes).hexdigest(),
                "artifact_count": len(closure["artifacts"]),
                "audit_rows_match": output["audit_rows_match"],
                "common_share_decision_artifact_id": decision_id,
                "common_shares": decision["value"],
                "cutoff": "2026-12-26T08:30:40.918930Z",
                "measurement_date": decision["instant"],
                "output_sha256": hashlib.sha256(output_bytes).hexdigest(),
                "positive_owner_results_match": output["positive_owner_results_match"],
                "share_reconciliation": output["share_reconciliation"],
                "status": "PASS_RETAINED_Q3_SHARE_OWNER_V49",
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
