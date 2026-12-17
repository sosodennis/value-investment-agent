"""Verify V21 retained source bytes and the classified Service refusal."""

from __future__ import annotations

import gzip
import hashlib
import json
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).parent
DERIVED_RECEIPTS = {
    "file-manifest.json",
    "verification-receipt.json",
    "verification-receipt.stdout.json",
}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def source_bytes(name: str) -> bytes:
    return gzip.decompress((ROOT / name).read_bytes())


def main() -> None:
    discovery = json.loads((ROOT / "manifest.json").read_text())
    assert len(discovery["queries"]) == 8
    for query in discovery["queries"]:
        raw = source_bytes(query["path"])
        assert query["http_status"] == 200
        assert sha256(raw) == query["sha256"]

    scope = json.loads((ROOT / "prsi-scope-manifest.json").read_text())
    submission_raw = source_bytes(scope["submissions"]["path"])
    assert sha256(submission_raw) == scope["submissions"]["sha256"]
    assert len(scope["annuals"]) == 5
    assert len(scope["sources"]) == scope["selected_count"] == 11
    for original in scope["sources"]:
        raw = source_bytes(original["path"])
        assert sha256(raw) == original["sha256"]
        assert (
            sha256((ROOT / original["text_path"]).read_bytes())
            == original["text_sha256"]
        )

    index_receipt = json.loads(
        (ROOT / "prsi-fy2023-archive-index-receipt.json").read_text()
    )
    index_raw = source_bytes(index_receipt["stored_path"])
    assert sha256(index_raw) == index_receipt["sha256"]
    zip_receipt = json.loads(
        (ROOT / "prsi-fy2023-archive-zip-receipt.json").read_text()
    )
    zip_raw = source_bytes(zip_receipt["stored_path"])
    assert sha256(zip_raw) == zip_receipt["sha256"]
    with zipfile.ZipFile(BytesIO(zip_raw)) as archive:
        member_names = archive.namelist()
    assert member_names == zip_receipt["members"]
    assert len(member_names) == zip_receipt["member_count"] == 9
    assert not any(
        name.lower().endswith((".xml", ".xsd", ".cal", ".def", ".lab", ".pre"))
        for name in member_names
    )
    archive_capture = json.loads(
        (ROOT / "prsi-fy2023-archive-capture.json").read_text()
    )
    captured_index = archive_capture["sources"]["index"]
    captured_zip = archive_capture["sources"]["filing_zip"]
    assert captured_index["sha256"] == index_receipt["sha256"]
    assert captured_zip["sha256"] == zip_receipt["sha256"]
    assert captured_zip["zip_members"] == member_names

    artifacts = json.loads((ROOT / "service-source-artifacts.json").read_text())
    by_role = {item["artifact_id"].split(":", 1)[0]: item for item in artifacts}
    annual = by_role["annual-discovery"]["value"]
    assert annual["request"]["original_count"] == 5
    assert annual["request"]["valuation_timestamp"] == "2026-12-17T00:00:00Z"
    assert "ANNUAL_XBRL_UNAVAILABLE" in annual["selection"]["issue_codes"]
    fy2023 = next(
        item
        for item in annual["selection"]["dispositions"]
        if item["accession_number"] == "0001493152-23-037255"
    )
    assert fy2023["filing"]["is_xbrl"] is False
    prep = by_role["original-preparation"]["value"]
    assert prep["issue_codes"] == ["ANNUAL_XBRL_UNAVAILABLE"]
    assert prep["filings"] == []
    plan = by_role["original-source-plan"]["value"]
    assert plan["plan"] is None
    assert plan["issue_codes"] == [
        "ANNUAL_XBRL_UNAVAILABLE",
        "ORIGINAL_SOURCE_PLAN_FILINGS_MISSING",
    ]
    failed_harness = json.loads(
        (ROOT / "failed-attempt-config-digest.json").read_text()
    )
    assert failed_harness["exit_code"] == 2
    assert failed_harness["output_bytes_retained"] is False
    assert failed_harness["stderr"] == "source-plan configuration digest differs"
    assert not (ROOT / "failed-attempt-config-digest.stdout").exists()
    assert not (ROOT / "failed-attempt-config-digest.stderr").exists()
    assert not (ROOT / "failed-attempt-config-digest.exit").exists()

    result = {
        "protocol": "issue500-v21-source-refusal-evidence-verification-v1",
        "status": "verified_refusal_evidence",
        "candidate": "PRSI",
        "scope_sources": len(scope["sources"]),
        "annuals": [item["accession"] for item in scope["annuals"]],
        "discovery_queries": len(discovery["queries"]),
        "fy2023_accession": fy2023["accession_number"],
        "fy2023_is_xbrl": False,
        "official_issue_codes": plan["issue_codes"],
        "zip_member_count": len(member_names),
        "zip_contains_xbrl_members": False,
        "archive_capture_http_statuses": [
            captured_index["http_status"],
            captured_zip["http_status"],
        ],
        "service_artifact_ids": [item["artifact_id"] for item in artifacts],
    }
    manifest_path = ROOT / "file-manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        expected = {item["path"]: item for item in manifest["files"]}
        actual_paths = {
            path.relative_to(ROOT).as_posix()
            for path in ROOT.rglob("*")
            if path.is_file() and path.name not in DERIVED_RECEIPTS
        }
        if actual_paths != set(expected) or len(actual_paths) != manifest["file_count"]:
            raise AssertionError("retained V21 files differ from the file manifest")
        for relative, item in expected.items():
            raw = (ROOT / relative).read_bytes()
            if len(raw) != item["bytes"] or sha256(raw) != item["sha256"]:
                raise AssertionError(f"retained file digest differs: {relative}")
        result["file_manifest_count"] = manifest["file_count"]
    output = json.dumps(result, indent=2) + "\n"
    (ROOT / "verification-receipt.json").write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
