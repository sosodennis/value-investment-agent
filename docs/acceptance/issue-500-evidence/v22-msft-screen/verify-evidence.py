#!/usr/bin/env python3
"""Verify retained V22 SEC screens and formal Service refusal artifacts."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from lxml import html


ROOT = Path(__file__).resolve().parent
PREPARATION = ROOT / "formal-preparation"
LEGACY_AWARD_ACCESSIONS = {
    "0000891020-96-001495",
    "0000891020-96-001496",
    "0001032210-98-000956",
    "0001032210-99-000435",
    "0001032210-99-001676",
}


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_gzip_json(path: Path) -> tuple[dict[str, object], bytes]:
    raw = gzip.decompress(path.read_bytes())
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value, raw


def verify_legacy_award_primary_documents() -> None:
    submissions = json.loads((ROOT / "award-submission-manifest.json").read_text())
    indexes = json.loads((ROOT / "award-index-html-manifest.json").read_text())
    archives = json.loads((ROOT / "award-archive-manifest.json").read_text())
    if {item["accession"] for item in submissions["items"]} != LEGACY_AWARD_ACCESSIONS:
        raise ValueError("legacy award submission scope differs")
    if {item["accession"] for item in indexes["items"]} != LEGACY_AWARD_ACCESSIONS:
        raise ValueError("legacy award index scope differs")
    if {item["accession"] for item in archives["items"]} != LEGACY_AWARD_ACCESSIONS:
        raise ValueError("legacy award archive scope differs")

    submission_by_accession = {item["accession"]: item for item in submissions["items"]}
    index_by_accession = {item["accession"]: item for item in indexes["items"]}
    archive_by_accession = {item["accession"]: item for item in archives["items"]}
    for accession in LEGACY_AWARD_ACCESSIONS:
        filing = submission_by_accession[accession]
        if filing["primary_document"] != "":
            raise ValueError(f"expected blank primary document: {accession}")

        submission = gzip.decompress((ROOT / filing["stored_path"]).read_bytes())
        if (
            len(submission) != filing["uncompressed_bytes"]
            or sha256(submission) != filing["uncompressed_sha256"]
            or accession.encode() not in submission
            or b"<FILENAME>" in submission.upper()
        ):
            raise ValueError(f"legacy SEC submission identity differs: {accession}")
        documents = re.findall(
            rb"(?is)<TYPE>\s*([^\r\n]+)\r?\n<SEQUENCE>\s*(\d+)\r?\n"
            rb"<DESCRIPTION>\s*([^\r\n]+)",
            submission,
        )
        primaries = [item for item in documents if item[1] == b"1"]
        if len(primaries) != 1 or primaries[0][0].strip() not in {
            b"S-8",
            b"S-8 POS",
        }:
            raise ValueError(f"legacy SEC sequence-1 evidence differs: {accession}")

        index = index_by_accession[accession]
        index_bytes = gzip.decompress((ROOT / index["stored_path"]).read_bytes())
        if (
            len(index_bytes) != index["uncompressed_bytes"]
            or sha256(index_bytes) != index["uncompressed_sha256"]
            or index["http_status"] != 200
            or index["media_type"] != "text/html"
        ):
            raise ValueError(f"legacy SEC index capture differs: {accession}")
        document = html.fromstring(index_bytes)
        primary_rows = []
        for row in document.xpath('//table[contains(@class, "tableFile")]//tr'):
            cells = row.xpath("./th|./td")
            values = [" ".join(" ".join(cell.itertext()).split()) for cell in cells]
            if values and values[0] == "1":
                primary_rows.append((values, cells))
        if len(primary_rows) != 1:
            raise ValueError(f"legacy SEC index lacks unique sequence 1: {accession}")
        values, cells = primary_rows[0]
        document_links = cells[2].xpath(".//a/@href")
        if (
            len(values) < 5
            or values[3] not in {"S-8", "S-8 POS"}
            or values[2]
            or len(document_links) != 1
            or not document_links[0].endswith("/")
        ):
            raise ValueError(f"legacy SEC index does not name sequence 1: {accession}")

        archive = archive_by_accession[accession]
        archive_bytes = gzip.decompress((ROOT / archive["stored_path"]).read_bytes())
        if (
            len(archive_bytes) != archive["bytes"]
            or sha256(archive_bytes) != archive["sha256"]
            or archive["http_status"] != 200
            or archive["media_type"] != "application/zip"
        ):
            raise ValueError(f"legacy SEC archive capture differs: {accession}")
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as source_archive:
            expected_members = {
                f"{accession}-index.json",
                f"{accession}.txt",
            }
            if set(source_archive.namelist()) != expected_members:
                raise ValueError(f"legacy SEC archive members differ: {accession}")
            archive_index = json.loads(source_archive.read(f"{accession}-index.json"))
            archive_documents = archive_index["filing-docs"]["document"]
            archive_primaries = [
                item for item in archive_documents if item.get("sequence") == "1"
            ]
            if (
                len(archive_primaries) != 1
                or archive_primaries[0].get("type") not in {"S-8", "S-8 POS"}
                or "undefined" not in archive_primaries[0].get("file-href", "")
            ):
                raise ValueError(
                    f"legacy SEC archive index does not name sequence 1: {accession}"
                )

    analysis = json.loads((ROOT / "award-metadata-analysis.json").read_text())
    outcomes = {item["scope"]: item for item in analysis["outcomes"]}
    registered_plans = outcomes["registered-plans"]
    bad_rows = registered_plans["bad_rows"]
    if (
        registered_plans["status"] != "refused"
        or registered_plans["code"] != "FILING_METADATA_INVALID"
        or {item["accession"] for item in bad_rows} != LEGACY_AWARD_ACCESSIONS
        or any(
            item.get("invalid_field") != "primaryDocument"
            or item.get("primary_document") != ""
            for item in bad_rows
        )
        or outcomes["award-followups"]["status"] != "selected"
    ):
        raise ValueError("formal Service award metadata decision differs")

    if (ROOT / "award-metadata-analysis-exit-code.txt").read_text().strip() != "0":
        raise ValueError("formal Service award metadata replay did not complete")
    if (PREPARATION / "attempt-6-exit-code.txt").read_text().strip() != "2":
        raise ValueError("formal Service preparation refusal exit differs")
    if (
        b"SEC award filing metadata is incomplete or invalid"
        not in (PREPARATION / "attempt-6-stderr.txt").read_bytes()
    ):
        raise ValueError("formal Service preparation refusal evidence is missing")
    if (PREPARATION / "attempt-7-exit-code.txt").read_text().strip() != "2":
        raise ValueError("fresh-runtime Service deadline exit differs")
    if (
        b"exceeded the issuer preparation deadline"
        not in (PREPARATION / "attempt-7-stderr.txt").read_bytes()
    ):
        raise ValueError("fresh-runtime Service deadline evidence is missing")
    if (PREPARATION / "attempt-8-exit-code.txt").read_text().strip() != "2":
        raise ValueError("fresh-runtime Service source refusal exit differs")
    if (
        b"SEC award filing metadata is incomplete or invalid"
        not in (PREPARATION / "attempt-8-stderr.txt").read_bytes()
    ):
        raise ValueError("fresh-runtime Service source refusal evidence is missing")


def main() -> int:
    runtime = json.loads((PREPARATION / "runtime-attempt-5.json").read_text())
    if (
        runtime.get("protocol") != "issue500-v22-msft-runtime-tuple-v1"
        or runtime.get("service_code_head")
        != "d9dbdcb39f183ff0387c67b0e55b62450e1d981e"
        or runtime.get("project") != "value-investment-agent-denniswong-500-v22b-msft"
        or runtime.get("service_url") != "http://127.0.0.1:19921"
        or runtime.get("postgres_port") != "127.0.0.1:19922"
        or runtime.get("readyz", {}).get("status_code") != 200
        or runtime.get("readyz", {}).get("body", {}).get("status") != "ready"
        or not runtime.get("readyz", {})
        .get("body", {})
        .get("capabilities", {})
        .get("identity_resolution_configured")
        or runtime.get("service_container", {}).get("health") != "healthy"
        or runtime.get("postgres_container", {}).get("health") != "healthy"
    ):
        raise ValueError("fresh-runtime source refusal tuple differs")
    cleanup = json.loads((PREPARATION / "runtime-cleanup.json").read_text())
    if (
        cleanup.get("down_exit_codes")
        != {
            "value-investment-agent-denniswong-500-v22b-msft": 0,
            "value-investment-agent-issue500-v22-msft": 0,
        }
        or cleanup.get("down_rmi_local_exit_codes")
        != {
            "value-investment-agent-denniswong-500-v22b-msft": 0,
            "value-investment-agent-issue500-v22-msft": 0,
        }
        or not cleanup.get("removed_networks")
        or cleanup.get("removed_volumes")
        or not cleanup.get("named_volumes_preserved")
        or not cleanup.get("local_images_removed")
        or not cleanup.get("temporary_runtime_inputs_removed")
        or any(
            item.get("post_cleanup_containers")
            or item.get("post_cleanup_networks")
            or not item.get("all_named_volumes_preserved")
            for item in cleanup.get("projects", {}).values()
        )
    ):
        raise ValueError("fresh-runtime cleanup receipt differs")

    screen = json.loads((ROOT / "msft-screen.json").read_text())
    submission_raw = gzip.decompress((ROOT / "msft-submissions.json.gz").read_bytes())
    if sha256(submission_raw) != screen["source"]["sha256"]:
        raise ValueError("SEC submissions response hash differs")

    annual = json.loads((ROOT / "msft-annual-index-screen.json").read_text())
    if not annual["all_http_200"] or not annual["all_have_xbrl_members"]:
        raise ValueError("annual metadata screen no longer passes its frozen filters")
    for item in annual["indexes"]:
        raw = gzip.decompress((ROOT / item["stored_path"]).read_bytes())
        if sha256(raw) != item["sha256"]:
            raise ValueError(f"SEC filing index hash differs: {item['accession']}")

    verify_legacy_award_primary_documents()

    stdout, stdout_bytes = read_gzip_json(PREPARATION / "attempt-2-stdout.json.gz")
    if stdout.get("status") != "blocked":
        raise ValueError("attempt 2 must retain its old-image blocked result")
    if PREPARATION.joinpath("attempt-2-exit-code.txt").read_text().strip() != "0":
        raise ValueError("attempt 2 Service command exit differs")
    if PREPARATION.joinpath("attempt-2-stderr.txt").read_bytes() != b"":
        raise ValueError("attempt 2 stderr differs")

    prep, _ = read_gzip_json(
        PREPARATION / "attempt-2-original-preparation-evidence.json.gz"
    )
    validations = [item["validation"] for item in prep["filings"]]
    if len(validations) != 5:
        raise ValueError("formal preparation did not retain five annual validations")
    retained_index = json.loads(
        (PREPARATION / "retained-service-artifact-index.json").read_text()
    )
    volume_receipt = json.loads(
        (PREPARATION / "retained-artifact-volume-receipt.json").read_text()
    )
    retained = {item["content_hash"]: item for item in retained_index["items"]}
    checks = volume_receipt["checks"]
    if (
        volume_receipt["volume"]
        != "value-investment-agent-issue500-v22-msft_fundamental-service-data"
    ):
        raise ValueError("validation artifacts are not bound to the V22 named volume")
    if len(checks) != 5 or any(check["exit_code"] != 0 for check in checks):
        raise ValueError("named-volume artifact hash checks did not all pass")
    for reference in validations:
        digest = reference["content_hash"]
        artifact = PREPARATION / f"validation-{digest}.json.gz"
        if artifact.is_file():
            _, raw = read_gzip_json(artifact)
            if sha256(raw) != digest:
                raise ValueError(f"original validation artifact hash differs: {digest}")
        elif (
            digest not in retained
            or retained[digest]["retained_in_volume"] != volume_receipt["volume"]
            or not any(digest in check["stdout"] for check in checks)
        ):
            raise ValueError(f"original validation artifact was not retained: {digest}")

    compilation, _ = read_gzip_json(
        PREPARATION / "attempt-2-source-plan-compilation.json.gz"
    )
    if "DQC_TAXONOMY_RULESET_UNAVAILABLE" not in compilation["issue_codes"]:
        raise ValueError("expected v31-only runtime refusal is missing")
    if compilation.get("plan") is not None:
        raise ValueError("a blocked preparation cannot contain an executable plan")
    if stdout.get("preparation") is not None:
        raise ValueError("a blocked source plan cannot have downstream preparation")

    attempt3, attempt3_raw = read_gzip_json(
        PREPARATION / "attempt-3-original-preparation-artifact.json.gz"
    )
    if (
        sha256(attempt3_raw)
        != "8fa42c4313ac4ae096a4b390590ed317be9e73e3fb2f27773863f3ee9ad9bc9d"
    ):
        raise ValueError("attempt 3 original preparation artifact hash differs")
    if attempt3["issue_codes"] or len(attempt3["filings"]) != 5:
        raise ValueError("attempt 3 did not retain five source-valid originals")
    lineage = json.loads(
        (PREPARATION / "attempt-3-validation-lineage.json").read_text()
    )
    entries = lineage["items"]
    indexed_hashes = {
        item["validation"]["content_hash"] for item in attempt3["filings"]
    }
    lineage_hashes = {item["content_hash"] for item in entries}
    if len(entries) != 5 or any(
        item["issue_codes"]
        or item["quality_decision"] != "pass"
        or item["identity_status"] != "matched"
        for item in entries
    ):
        raise ValueError("attempt 3 validation lineage is incomplete or refused")
    if indexed_hashes != lineage_hashes:
        raise ValueError("attempt 3 validation references and lineage differ")
    profiles = {item["validation_profile_id"] for item in entries}
    if profiles != {
        "sec-efm-us-dqc-v18-xule30055-build-v1",
        "sec-efm-us-dqc-v31.0.3",
    }:
        raise ValueError("attempt 3 did not select both expected DQC profiles")
    volume_receipt = json.loads(
        (PREPARATION / "attempt-3-retained-validation-receipt.json").read_text()
    )
    if len(volume_receipt["checks"]) != 5 or any(
        check["exit_code"] != 0 for check in volume_receipt["checks"]
    ):
        raise ValueError("attempt 3 validation content hashes were not verified")
    checked_hashes = {check["stdout"].split()[0] for check in volume_receipt["checks"]}
    if checked_hashes != lineage_hashes:
        raise ValueError("attempt 3 volume receipt does not cover its validations")
    if PREPARATION.joinpath("attempt-3-exit-code.txt").read_text().strip() != "2":
        raise ValueError("attempt 3 source-plan refusal exit differs")
    if (
        b"ANNUAL_DISCOVERY_INPUT_INVALID"
        not in (PREPARATION / "attempt-3-stderr.txt").read_bytes()
    ):
        raise ValueError("attempt 3 source-plan contract refusal is missing")
    if (
        "source plan components must share issuer, date and runtime profile"
        not in (PREPARATION / "attempt-3-child-traceback.txt").read_text()
    ):
        raise ValueError("attempt 3 source-plan validator evidence is missing")

    for path in ROOT.rglob("*.gz"):
        gzip.decompress(path.read_bytes())
    expected_hashes: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.name == "sha256sums.txt":
            continue
        value = path.read_bytes()
        relative = path.relative_to(ROOT).as_posix()
        expected_hashes.append(f"{sha256(value)}  {relative}")
        if path.suffix == ".gz":
            raw = gzip.decompress(value)
            expected_hashes.append(
                f"{sha256(raw)}  {relative} [uncompressed {len(raw)} bytes]"
            )
    if (ROOT / "sha256sums.txt").read_text().splitlines() != expected_hashes:
        raise ValueError("V22 evidence manifest differs")
    print("verified_v22_msft_screen_and_service_source_refusal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
