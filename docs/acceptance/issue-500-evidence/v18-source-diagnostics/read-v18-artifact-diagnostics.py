"""Summarize official v18 artifacts from the exact Fundamental Service runtime."""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

from src.shared.internal_services import InternalPrincipal, build_internal_context

BASE_URL = "http://127.0.0.1:8080"
ORGANIZATION = "issue500-cvr"
SUBJECT = "issue500-v18-diagnostic-reader"
RUN_RECEIPT = Path("/tmp/issue500-v18-issuer-preparation-run.json")
RUN_OUTPUT = Path("/tmp/issue500-v18-issuer-preparation-output.json")
OUTPUT = Path("/tmp/issue500-v18-official-artifact-diagnostics.json")
ARTIFACTS = {
    "annual_discovery": {
        "id": "annual-discovery:ae2a1adf0f91f063e00bc92a28f421a09587804ea45a64dce2245a897cbb0f86",
        "sha256": "6a4e3f0c8071c1045e932af8570d31f2cba45acdb6bcc0b2dad9443e3fd67592",
    },
    "preparation": {
        "id": "original-preparation:13b63311cd576209a45ef8d77f29265ca22fdf23a5552087bf5f028503841fc3",
        "sha256": "0d4231cc6342ea3b04cf2a9a08c026e1dea8e41450abc595364b0cfc52120a49",
    },
    "source_plan": {
        "id": "original-source-plan:26364f3275828f40a0f49843002a5d80f9c923ff352af070cacd55c5c03aca6c",
        "sha256": "9c295765bf445ca1accb815d9dd90f25a790dd08be121e2c7f617d855bc40592",
    },
    "validation_fy2025": {
        "id": "original-validation:13728d6c1381fda52194d16ed56227fdd4512861fa785b56749b453ad1b17242",
        "sha256": "20f922fd37f70a4455191096ed5b428e45a7329995b7620b2a8c259c41be78ce",
        "period_end": "2025-12-31",
        "accession_number": "0000019871-26-000004",
    },
    "validation_fy2024": {
        "id": "original-validation:6ed11d9e560231bb9e51fd4f74aac31533df2b799d98cba1f0b2aeb75634ba67",
        "sha256": "e2caa37ac1db4b1e9163af72e78fffd0ee6ff284f315d907cb2e136cc5aacdd5",
        "period_end": "2024-12-31",
        "accession_number": "0000950170-25-046656",
    },
    "validation_fy2023": {
        "id": "original-validation:65397389b03db784f82eed223cc2e50f09406f4656577a917aa2cae8cc95eba1",
        "sha256": "8283372c9e481fc39a854c623be60b631b70af5c8e7ed58a51347213dca586c5",
        "period_end": "2023-12-31",
        "accession_number": "0001193125-24-080560",
    },
    "parser_rejection": {
        "id": "sec-ingestion-rejection-000119312524080560-86e8f913b3aca9eb344e62bca59bf03564f6b07913a62d7336e9e073a01222c2",
        "sha256": "86e8f913b3aca9eb344e62bca59bf03564f6b07913a62d7336e9e073a01222c2",
    },
}


def get_artifact(
    artifact_id: str, *, content: bool, context: object, token: str
) -> tuple[bytes, int]:
    suffix = "/content" if content else ""
    body = json.dumps(
        {"context": context.model_dump(mode="json"), "input": {}},
        separators=(",", ":"),
    ).encode()
    request = Request(
        f"{BASE_URL}/v1/artifacts/{artifact_id}{suffix}",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "X-Organization-ID": ORGANIZATION,
            "Content-Type": "application/json",
            "Accept": "application/json" if not content else "*/*",
        },
        method="GET",
    )
    with urlopen(request, timeout=120) as response:
        return response.read(), response.status


def main() -> None:
    token = os.environ["FUNDAMENTAL_SERVICE_TOKEN"]
    context = build_internal_context(
        principal=InternalPrincipal(
            subject_id=SUBJECT,
            organization_id=ORGANIZATION,
            membership_id=SUBJECT,
        ),
        correlation_id="issue500-v18-artifact-diagnostics",
        deadline_at=datetime.now(UTC) + timedelta(seconds=120),
        audience="fundamental-service",
        signing_key=token,
    )
    if not RUN_RECEIPT.is_file():
        raise SystemExit(f"missing runner receipt: {RUN_RECEIPT}")

    records: dict[str, dict[str, object]] = {}
    contents: dict[str, dict[str, object]] = {}
    content_hashes: dict[str, str] = {}
    reads: list[dict[str, object]] = []
    for name, descriptor in ARTIFACTS.items():
        for is_content in (False, True):
            raw, status = get_artifact(
                descriptor["id"], content=is_content, context=context, token=token
            )
            expected_sha = descriptor["sha256"]
            actual_sha = hashlib.sha256(raw).hexdigest()
            if status != 200:
                raise SystemExit(f"artifact GET failed ({status}): {name}")
            value = json.loads(raw)
            kind = "content" if is_content else "metadata"
            if is_content:
                if actual_sha != expected_sha:
                    raise SystemExit(f"artifact content hash mismatch: {name}")
                contents[name] = value
                content_hashes[name] = actual_sha
            else:
                record = value["result"]
                if (
                    record["artifact_id"] != descriptor["id"]
                    or record["content_hash"] != expected_sha
                ):
                    raise SystemExit(f"artifact metadata identity mismatch: {name}")
                records[name] = record
            reads.append(
                {
                    "name": name,
                    "artifact_id": descriptor["id"],
                    "endpoint": f"/v1/artifacts/{{artifact_id}}{'/content' if is_content else ''}",
                    "http_status": status,
                    "bytes": len(raw),
                    "sha256": actual_sha,
                    "kind": kind,
                }
            )

    preparation = contents["preparation"]
    annual_ref = preparation["request"]["annual"]
    if (
        annual_ref["artifact_id"] != ARTIFACTS["annual_discovery"]["id"]
        or annual_ref["content_hash"] != content_hashes["annual_discovery"]
        or annual_ref["content_hash"] not in records["preparation"]["dependency_hashes"]
    ):
        raise SystemExit("preparation annual-discovery reference differs from parent")

    validation_by_id = {
        ARTIFACTS[name]["id"]: name
        for name in ("validation_fy2025", "validation_fy2024", "validation_fy2023")
    }
    filings: list[dict[str, object]] = []
    for filing in preparation["filings"]:
        ref = filing["validation"]
        name = validation_by_id[ref["artifact_id"]]
        descriptor = ARTIFACTS[name]
        validation = contents[name]
        child_metadata = records[name]
        child_content_hash = content_hashes[name]
        validation_accession = validation["request"]["filing"]["accession_number"]
        if (
            ref["artifact_id"] != descriptor["id"]
            or validation_accession != descriptor["accession_number"]
            or ref["content_hash"] != descriptor["sha256"]
            or ref["content_hash"] != child_metadata["content_hash"]
            or ref["content_hash"] != child_content_hash
            or ref["content_hash"] not in records["preparation"]["dependency_hashes"]
        ):
            raise SystemExit(
                f"preparation validation reference differs from child content: {name}"
            )
        original = validation.get("original") or {}
        report = original.get("report") or {}
        filings.append(
            {
                "period_end": descriptor["period_end"],
                "accession_number": descriptor["accession_number"],
                "status": "validated" if not validation["issue_codes"] else "blocked",
                "issue_codes": validation["issue_codes"],
                "identity_present": filing["identity"] is not None,
                "validation_artifact_id": ref["artifact_id"],
                "validation_content_sha256": ref["content_hash"],
                "fact_count": len(report.get("facts") or ()),
            }
        )

    rejection = contents["parser_rejection"]
    integrity = rejection["integrity_evidence"]
    failed_validation = contents["validation_fy2023"]
    failure_ref = failed_validation.get("failure_evidence")
    if (
        failure_ref is None
        or failure_ref["artifact_id"] != ARTIFACTS["parser_rejection"]["id"]
        or failure_ref["content_hash"] != content_hashes["parser_rejection"]
        or failure_ref["content_hash"]
        not in records["validation_fy2023"]["dependency_hashes"]
    ):
        raise SystemExit("FY2023 validation failure reference differs from rejection")
    plan_request_ref = contents["source_plan"]["request"]["original_preparation"]
    if (
        plan_request_ref["artifact_id"] != records["preparation"]["artifact_id"]
        or plan_request_ref["content_hash"] != content_hashes["preparation"]
        or plan_request_ref["content_hash"]
        not in records["source_plan"]["dependency_hashes"]
    ):
        raise SystemExit("source-plan preparation reference differs from parent")
    blocking = Counter(
        finding["code"] for finding in integrity["findings"] if finding["blocks"]
    )
    runner_result = json.loads(RUN_RECEIPT.read_text())
    runner_output = json.loads(RUN_OUTPUT.read_text())
    source_plan_wrote = runner_output.get("source_plan_wrote")
    if not isinstance(source_plan_wrote, bool):
        raise SystemExit("issuer preparation omitted source-plan write disposition")
    receipt = {
        "protocol": "issue500-v18-official-artifact-diagnostics-v1",
        "product_acceptance": "blocked_after_source_plan_compilation_before_release",
        "issuer": {"cik": "0000019871", "ticker": "CVR"},
        "model": {"model_id": "fcff_dcf", "model_version": "fcff_dcf-v2"},
        "valuation_timestamp": "2026-12-17T00:54:00Z",
        "runner": runner_result,
        "runner_result": {
            "status": runner_output["status"],
            "source_plan_wrote": source_plan_wrote,
            "source_plan_issue_codes": runner_output["source_plan_issue_codes"],
        },
        "preparation": {
            "artifact_id": records["preparation"]["artifact_id"],
            "content_sha256": records["preparation"]["content_hash"],
            "issue_codes": preparation["issue_codes"],
            "status": "blocked",
            "filings": filings,
        },
        "source_plan": {
            "artifact_id": records["source_plan"]["artifact_id"],
            "content_sha256": records["source_plan"]["content_hash"],
            "issue_codes": contents["source_plan"]["issue_codes"],
            "compilation_wrote": source_plan_wrote,
            "plan_present": contents["source_plan"]["plan"] is not None,
        },
        "checked_parent_edges": [
            {
                "parent": records["preparation"]["artifact_id"],
                "child": records["annual_discovery"]["artifact_id"],
                "content_sha256": content_hashes["annual_discovery"],
                "matches_reference_and_dependency": True,
            },
            *[
                {
                    "parent": records["preparation"]["artifact_id"],
                    "child": records[name]["artifact_id"],
                    "content_sha256": content_hashes[name],
                    "matches_reference_and_dependency": True,
                }
                for name in (
                    "validation_fy2025",
                    "validation_fy2024",
                    "validation_fy2023",
                )
            ],
            {
                "parent": records["validation_fy2023"]["artifact_id"],
                "child": records["parser_rejection"]["artifact_id"],
                "content_sha256": content_hashes["parser_rejection"],
                "matches_failure_reference_and_dependency": True,
            },
            {
                "parent": records["source_plan"]["artifact_id"],
                "child": records["preparation"]["artifact_id"],
                "content_sha256": content_hashes["preparation"],
                "matches_request_reference_and_dependency": True,
            },
        ],
        "parser_rejection": {
            "artifact_id": records["parser_rejection"]["artifact_id"],
            "content_sha256": records["parser_rejection"]["content_hash"],
            "error_code": rejection["error_code"],
            "accession_number": integrity["accession_number"],
            "validation_profile": integrity["efm_profile"],
            "dqc_version": integrity["dqc_version"],
            "taxonomy_manifest_sha256": integrity["taxonomy_manifest_hash"],
            "raw_response_sha256": integrity["raw_content_hash"],
            "archive_sha256": integrity["archive_hash"],
            "archive_member": integrity["archive_member_name"],
            "archive_member_sha256": integrity["archive_member_hash"],
            "parser_input_sha256": integrity["parser_input_hash"],
            "archive_fact_count": integrity["archive_fact_count"],
            "normalized_fact_count": integrity["normalized_fact_count"],
            "quality_decision": integrity["quality_decision"],
            "finding_count": len(integrity["findings"]),
            "blocking_finding_count": sum(blocking.values()),
            "blocking_finding_codes": dict(sorted(blocking.items())),
        },
        "artifact_reads": reads,
        "limitations": [
            "The 2025 and 2024 original validations passed; the 2023 original produced no identity because validation was blocked.",
            "Source-plan compilation completed and wrote an artifact with no plan. No accounting-role preparation, capital coverage evaluation, market acquisition, release, calculation, or workspace positive occurred in v18.",
            "Parser validation findings do not establish missing capital roles or valuation refusal.",
        ],
    }
    OUTPUT.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    print(json.dumps(receipt, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
