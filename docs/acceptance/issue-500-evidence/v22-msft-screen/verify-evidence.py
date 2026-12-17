#!/usr/bin/env python3
"""Verify retained V22 SEC screens and formal Service refusal artifacts."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREPARATION = ROOT / "formal-preparation"


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_gzip_json(path: Path) -> tuple[dict[str, object], bytes]:
    raw = gzip.decompress(path.read_bytes())
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value, raw


def main() -> int:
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
    print("verified_v22_msft_screen_and_old_image_refusal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
