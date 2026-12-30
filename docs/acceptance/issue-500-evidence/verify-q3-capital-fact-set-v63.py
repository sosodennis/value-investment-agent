"""Verify the public current-head Q3 partial capital fact-set receipt."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
from datetime import datetime
from pathlib import Path

SOURCE_REVISION = "84176708b49f2bbcb1a02a7bc7a5074363814077"
ACCESSION = "0000019871-26-000025"
RAW_SOURCE_SHA256 = "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
PARSER_INPUT_SHA256 = "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
PARSER_FACT_DIGEST = "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
COMMON_SHARE_FACT_DIGEST = (
    "ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    output_path = args.evidence_directory / "capital-fact-set.jsonl"
    output_bytes = output_path.read_bytes()
    output = json.loads(output_bytes)
    run_root = (
        args.evidence_directory
        / "q3-current-debt-fact-set-v63"
        / Path(output["run_root"]).name
    )
    closure_path = run_root / "artifact-closure.json"
    closure_bytes = closure_path.read_bytes()
    closure = json.loads(closure_bytes)
    aggregate = output["partial_fact_set"]
    aggregate_id = output["aggregate_artifact_id"]
    aggregate_hash = output["aggregate_artifact_content_hash"]

    assert output["source_revision"] == SOURCE_REVISION
    assert output["accession_number"] == ACCESSION
    assert output["raw_content_hash"] == RAW_SOURCE_SHA256
    assert output["parser_input_hash"] == PARSER_INPUT_SHA256
    assert output["parser_fact_digest"] == PARSER_FACT_DIGEST
    assert output["cutoff_at"] == "2026-12-26T08:30:40.918930+00:00"
    assert output["network_attempt_count"] == 0
    assert set(output["mapping_statuses"].values()) == {"approved"}
    assert output["current_debt_status"] == "approved"
    assert set(output["audit_outcomes"].values()) == {
        "quarterly-cash-mapping-approved",
        "quarterly-common-share-mapping-approved",
        "quarterly-operating-lease-mapping-approved",
        "quarterly-preferred-stock-mapping-approved",
        "quarterly-noncontrolling-interest-mapping-approved",
        "quarterly-held-for-sale-mapping-approved",
        "quarterly-asset-perimeter-approved",
        "quarterly-mapping-approved",
        "quarterly-capital-fact-set-partial",
    }
    assert aggregate["status"] == "partial"
    assert aggregate["issuer_id"] == "0000019871"
    assert aggregate["security_id"] == "CVR"
    assert aggregate["formal_release_authority"] is False
    assert aggregate["complete_capital_claims"] is False
    assert aggregate["complete_award_inventory"] is False
    assert {
        "convertible_instruments",
        "non_operating_assets",
        "other_share_classes",
    } <= set(aggregate["missing_evidence"])
    assert (
        "non_operating_assets_point_value_unresolved"
        in aggregate["unsupported_evidence"]
    )
    assert (
        "same_instant_all_holder_award_and_convertible_inventory"
        in aggregate["unsupported_evidence"]
    )
    assert output["non_operating_asset_carrying_amount_bounds"] == {
        "decision_artifact_id": aggregate["asset_perimeter_decision_artifact_id"],
        "lower": "0",
        "period_end": "2026-09-30",
        "unit": "iso4217:USD",
        "upper": "1741353",
    }
    assert not any(
        fact["normalized_field"] == "non_operating_assets"
        for fact in aggregate["facts"]
    )
    shares = tuple(
        fact
        for fact in aggregate["facts"]
        if fact["normalized_field"] == "common_shares_outstanding"
    )
    assert len(shares) == 1
    share = shares[0]
    assert share["value"] == "966132"
    assert share["unit"] == "xbrli:shares"
    assert share["instant"] == "2026-09-30"
    assert share["source"]["accession_number"] == ACCESSION
    assert share["source"]["content_hash"] == RAW_SOURCE_SHA256
    assert share["mapping"]["observation_scope"]["observation_digests"] == [
        COMMON_SHARE_FACT_DIGEST
    ]

    assert len(closure["artifacts"]) == output["closure_artifact_count"]
    assert hashlib.sha256(closure_bytes).hexdigest() == output["closure_sha256"]
    closure_by_id = {}
    closure_payloads = {}
    for entry in closure["artifacts"]:
        body = base64.b64decode(entry["body_base64"], validate=True)
        body_hash = hashlib.sha256(body).hexdigest()
        record = entry["record"]
        assert len(body) == entry["byte_length"]
        assert body_hash == entry["content_hash"] == record["content_hash"]
        assert record["status"] == "valid"
        closure_by_id[record["artifact_id"]] = body_hash
        closure_payloads[record["artifact_id"]] = json.loads(body)
    assert closure_by_id[aggregate_id] == aggregate_hash
    assert closure_payloads[aggregate_id] == aggregate
    required_artifact_ids = {
        aggregate_id,
        output["current_debt_artifact_id"],
        aggregate["parser_report_artifact_id"],
        aggregate["asset_perimeter_decision_artifact_id"],
        *aggregate["decision_artifact_ids"],
    }
    assert required_artifact_ids <= closure_by_id.keys()

    summary_bytes = (run_root / "summary.json").read_bytes()
    assert hashlib.sha256(summary_bytes).hexdigest() == output["summary_sha256"]
    summary = json.loads(summary_bytes)
    expected_summary = {
        key: value for key, value in output.items() if key != "summary_sha256"
    }
    assert set(summary) == set(expected_summary)
    assert all(
        summary[key] == expected_summary[key] for key in summary if key != "cutoff_at"
    )
    assert datetime.fromisoformat(summary["cutoff_at"].replace("Z", "+00:00")) == (
        datetime.fromisoformat(expected_summary["cutoff_at"].replace("Z", "+00:00"))
    )

    repository_root = Path(__file__).resolve().parents[3]
    for relative_path, expected_hash in output["source_file_hashes"].items():
        source_path = (
            repository_root
            / "fundamental-service"
            / "src"
            / "fundamental_service"
            / relative_path
        )
        source_bytes = source_path.read_bytes()
        assert hashlib.sha256(source_bytes).hexdigest() == expected_hash

    print(
        json.dumps(
            {
                "accession": ACCESSION,
                "aggregate_artifact_id": aggregate_id,
                "aggregate_content_hash": aggregate_hash,
                "artifact_closure_sha256": hashlib.sha256(closure_bytes).hexdigest(),
                "artifact_count": len(closure["artifacts"]),
                "complete_award_inventory": aggregate["complete_award_inventory"],
                "complete_capital_claims": aggregate["complete_capital_claims"],
                "formal_release_authority": aggregate["formal_release_authority"],
                "missing_roles": aggregate["missing_evidence"],
                "share_value": share["value"],
                "share_instant": share["instant"],
                "status": "PASS_CURRENT_HEAD_PARTIAL_CAPITAL_FACT_SET",
                "unsupported_evidence": aggregate["unsupported_evidence"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
