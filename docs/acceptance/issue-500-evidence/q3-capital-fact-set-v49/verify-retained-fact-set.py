from __future__ import annotations

import argparse
import base64
import hashlib
import json
from datetime import datetime
from pathlib import Path

from pydantic import TypeAdapter

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    fact_semantic_digest,
)
from fundamental_service.contracts import SourceRecordV1, SourceRole
from fundamental_service.quarterly_capital_fact_set import (
    build_quarterly_capital_fact_set,
)
from fundamental_service.quarterly_mapping import QuarterlyMappingDecisionArtifactV1
from fundamental_service.sec_capture import SecResponseReceiptV1
from fundamental_service.sec_source import SEC_TERMS
from fundamental_service.serialization import canonical_bytes, sha256_digest


EXPECTED_CLOSURE_SHA256 = (
    "638c87f6c9a0c4e2a54a3aadfdd2d1de5303c3cb763bc0fa78cb8911db5f3386"
)
EXPECTED_REPORT_ARTIFACT_ID = (
    "sec-parser-action-report-v1:"
    "888a11c979db591a69ca96078eb7d60416917473ef5d5bd74a6cbdfe97f671b9"
)
EXPECTED_RAW_SOURCE_SHA256 = (
    "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
)
EXPECTED_PARSER_INPUT_SHA256 = (
    "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
)
EXPECTED_PARSER_FACT_DIGEST = (
    "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
)
EXPECTED_DECISION_IDS = (
    "quarterly-cash-mapping-decision-v1:"
    "ac2a5ad95dcfa540a7ce3e104cfbd52ec627df5b1c35e4f1cfaf037aaaa03a5d",
    "quarterly-common-shares-decision-v1:"
    "7ec93204e6f9dbc3cee871aa91caae21287f526699561abb69bc30516b3980b0",
    "quarterly-held-for-sale-asset-decision-v1:"
    "4ceaeac52418bb40df9eea2b3da236cee44245016d5eb5af4f69b1088e0edcc4",
    "quarterly-operating-lease-decision-v1:"
    "00afaf41f4188a558dbca3c0817df119111387d789be6a4fbaaf24fb3d5c1268",
    "quarterly-preferred-stock-decision-v1:"
    "3064314b8350a9973ccf11ee966a0248638e96a7b568241fa825748361c637aa",
)


def read_json(path: Path) -> object:
    return json.loads(path.read_bytes())


def read_closure_artifact(
    artifacts: dict[str, dict[str, object]], artifact_id: str
) -> tuple[dict[str, object], bytes]:
    item = artifacts[artifact_id]
    body = base64.b64decode(str(item["body_base64"]), validate=True)
    record = item["record"]
    assert isinstance(record, dict)
    body_hash = hashlib.sha256(body).hexdigest()
    assert body_hash == item["body_sha256"] == record["content_hash"]
    return record, body


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--raw-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()

    closure_path = arguments.evidence_root / "artifact-closure.json"
    closure = read_json(closure_path)
    assert isinstance(closure, dict)
    assert sha256_digest(closure) == EXPECTED_CLOSURE_SHA256
    assert closure["protocol"] == "issue500-q3-share-cash-owner-closure-export-v2"
    closure_artifacts = closure["artifacts"]
    assert isinstance(closure_artifacts, list) and len(closure_artifacts) == 17
    artifacts = {
        item["record"]["artifact_id"]: item
        for item in closure_artifacts
        if isinstance(item, dict)
        and isinstance(item.get("record"), dict)
        and isinstance(item["record"].get("artifact_id"), str)
    }

    _, report_bytes = read_closure_artifact(artifacts, EXPECTED_REPORT_ARTIFACT_ID)
    report = ArelleParseReportV1.model_validate_json(report_bytes)
    report_hash = hashlib.sha256(report_bytes).hexdigest()
    assert report_hash == EXPECTED_REPORT_ARTIFACT_ID.rsplit(":", 1)[1]
    assert (
        sha256_digest(report.model_dump(mode="json", exclude_none=False)) == report_hash
    )
    assert fact_semantic_digest(report) == EXPECTED_PARSER_FACT_DIGEST
    assert report.source_content_hash == EXPECTED_PARSER_INPUT_SHA256

    primary_receipt_id = (
        "sec-response:35f064ed886040a23ea9ac0f4bbf19c053d59a908840a3dafc1daaa4824da856"
    )
    _, primary_receipt_bytes = read_closure_artifact(artifacts, primary_receipt_id)
    primary_receipt = SecResponseReceiptV1.model_validate_json(primary_receipt_bytes)
    raw_source_hash = hashlib.sha256(arguments.raw_source.read_bytes()).hexdigest()
    assert raw_source_hash == EXPECTED_RAW_SOURCE_SHA256
    accepted_at = datetime.fromisoformat("2026-11-06T16:31:34+00:00")
    source = SourceRecordV1(
        source_id="sec-filing",
        uri=primary_receipt.uri,
        role=SourceRole.FILING,
        available_at=accepted_at,
        captured_at=primary_receipt.captured_at,
        publication_at=accepted_at,
        http_status=primary_receipt.http_status,
        media_type=primary_receipt.media_type,
        terms_reference=SEC_TERMS,
        content_hash=raw_source_hash,
        parser_input_hash=EXPECTED_PARSER_INPUT_SHA256,
        parser_version=report.parser_version,
        accession_number="0000019871-26-000025",
        form="10-Q",
        filing_date=accepted_at.date(),
        filed_at=accepted_at,
        filing_version="original",
        declared_size=arguments.raw_source.stat().st_size,
        received_size=arguments.raw_source.stat().st_size,
        response_headers=primary_receipt.response_headers,
    )

    decision_adapter = TypeAdapter(QuarterlyMappingDecisionArtifactV1)
    decisions = []
    for artifact_id in EXPECTED_DECISION_IDS:
        _, decision_bytes = read_closure_artifact(artifacts, artifact_id)
        decision = decision_adapter.validate_json(decision_bytes)
        assert decision.artifact_id == artifact_id
        assert EXPECTED_REPORT_ARTIFACT_ID in decision.artifact_ids
        assert report_hash in decision.evidence_refs
        decisions.append(decision)

    fact_set = build_quarterly_capital_fact_set(
        issuer_id="0000019871",
        security_id="CVR",
        currency="USD",
        source=source,
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=tuple(decisions),
        valuation_timestamp=datetime.fromisoformat("2026-12-26T08:30:40.918930+00:00"),
    )
    facts_by_role = {fact.normalized_field: fact for fact in fact_set.facts}
    expected_values = {
        "cash_and_equivalents": ("633933", "iso4217:USD", "2026-09-30", None),
        "common_shares_outstanding": ("966132", "xbrli:shares", "2026-11-04", "CVR"),
        "current_operating_lease_liabilities": (
            "106158",
            "iso4217:USD",
            "2026-09-30",
            None,
        ),
        "held_for_sale_assets": ("179254", "iso4217:USD", "2026-09-30", None),
        "long_term_operating_lease_liabilities": (
            "262787",
            "iso4217:USD",
            "2026-09-30",
            None,
        ),
        "preferred_shares_outstanding": ("0", "xbrli:shares", "2026-09-30", None),
    }
    assert set(facts_by_role) == set(expected_values)
    for role, (value, unit, instant, security_id) in expected_values.items():
        fact = facts_by_role[role]
        assert str(fact.value) == value
        assert fact.unit == unit
        assert fact.instant is not None and fact.instant.isoformat() == instant
        assert fact.security_id == security_id
        assert fact.source.content_hash == raw_source_hash
    assert not fact_set.conflicts
    assert {
        "non_operating_assets",
        "current_interest_bearing_debt",
        "preferred_claims",
        "noncontrolling_interests",
    }.issubset(fact_set.missing_evidence)
    assert not fact_set.formal_release_authority
    assert not fact_set.complete_capital_claims
    assert not fact_set.complete_award_inventory

    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    output_bytes = canonical_bytes(fact_set) + b"\n"
    arguments.output.write_bytes(output_bytes)
    output_sha256 = hashlib.sha256(output_bytes).hexdigest()
    summary = {
        "protocol": "issue500-retained-q3-capital-fact-set-verification-v49",
        "status": "PASS_PARTIAL_SOURCE_BOUND_FACT_SET",
        "artifact_closure_sha256": EXPECTED_CLOSURE_SHA256,
        "raw_source_sha256": raw_source_hash,
        "parser_report_artifact_id": EXPECTED_REPORT_ARTIFACT_ID,
        "parser_report_artifact_sha256": report_hash,
        "parser_fact_digest": fact_semantic_digest(report),
        "decision_artifact_ids": tuple(sorted(fact_set.decision_artifact_ids)),
        "present_roles": fact_set.present_roles,
        "eligible_roles": fact_set.eligible_roles,
        "missing_roles": fact_set.missing_evidence,
        "unsupported_roles": fact_set.unsupported_evidence,
        "conflicts": fact_set.conflicts,
        "fact_set_sha256": sha256_digest(fact_set),
        "fact_set_file_sha256": output_sha256,
        "formal_release_authority": fact_set.formal_release_authority,
        "complete_capital_claims": fact_set.complete_capital_claims,
        "complete_award_inventory": fact_set.complete_award_inventory,
    }
    summary_path = arguments.output.with_name("verification-summary.json")
    summary_path.write_bytes(canonical_bytes(summary) + b"\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
