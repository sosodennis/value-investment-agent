"""Replay retained TAYD annual XBRL originals through the pinned SEC parser."""

from __future__ import annotations

import argparse
import gzip
import json
import tempfile
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from fundamental_service.arelle_parser import (
    ArelleValidationProfileV1,
    _directory_hash,
    parse_filing_offline,
)
from fundamental_service.dqc_applicability import (
    DqcFilingContextV1,
    dqc_applicability_policy_digest,
)
from fundamental_service.dqc_rulesets import DqcRulesetCatalogV1
from fundamental_service.regulatory_validation import bind_dqc_filing_context

_RESOURCES = Path("/Users/denniswong/.codex/issue-evidence/504/runtime/resources")
_BASE = Path(
    "/Users/denniswong/.codex/issue-evidence/500-qualified/research/"
    "tayd-annual-history-originals-20261228"
)
_CACHE = Path(
    "/Users/denniswong/.codex/issue-evidence/500-qualified/"
    "cvr-release-preflight.Iapqa0/exact-taxonomy-cache"
)
_PROFILE_SOURCE = Path(
    "/Users/denniswong/.codex/issue-evidence/500-qualified/coverage-closure/"
    "brid2025-parser-report.json"
)
_SOURCES = {
    "0001376474-24-000456": {
        "filing_date": date(2024, 8, 15),
        "primary_document": "tayd-20240531.htm",
        "primary_sha256": (
            "bad7e896597e76e0dfe9223f80ac304c2eb21bf1b05a85e4c21d3e419a97339f"
        ),
        "archive_sha256": (
            "6418d805a5a0b781e61d455f8fe65bac7fd5533a263bb26df9f36fa56bbb17fa"
        ),
    },
    "0001376474-25-000751": {
        "filing_date": date(2025, 8, 15),
        "primary_document": "tayd-20250531_10k.htm",
        "primary_sha256": (
            "5779e2206c618d4d16b9ac83942135e92451652c5742d8c4816f38ca06bf3967"
        ),
        "archive_sha256": (
            "9622e60a26f306c1e7b724e43b898656dfb8f51e3c00b75da89db87d6c9ac803"
        ),
    },
    "0001376474-26-000567": {
        "filing_date": date(2026, 8, 18),
        "primary_document": "tayd-20260531_10k.htm",
        "primary_sha256": (
            "3ecb5c365071acb4db86af64f7c3969fe9d5e0492b7d40a4a3e4abbbd7848d20"
        ),
        "archive_sha256": (
            "e2444b55d77261df0e7235ed6e30b0960fc3d0f93aecec1e324882acb5e45aae"
        ),
    },
}


def _profile() -> ArelleValidationProfileV1:
    raw = json.loads(_PROFILE_SOURCE.read_text())["validation_profile"]
    bindings = []
    for year in (2023, 2024, 2025, 2026):
        ruleset = _RESOURCES / f"v31/dqc-us-{year}-V31-ruleset.zip"
        bindings.append(
            {
                "path": str(ruleset),
                "sha256": sha256(ruleset.read_bytes()).hexdigest(),
                "taxonomy_namespace": f"http://fasb.org/us-gaap/{year}",
            }
        )
    catalog = DqcRulesetCatalogV1.model_validate(
        {
            "protocol": "dqc-us-full-ruleset-catalog-v1",
            "dqc_version": "v31.0.3",
            "bindings": bindings,
        }
    )
    ruleset = _RESOURCES / "v31/dqc-us-2025-V31-ruleset.zip"
    raw.update(
        {
            "profile_id": "issue500-tayd-annual-sec-efm-v1",
            "dqc_ruleset_path": str(ruleset),
            "dqc_ruleset_sha256": sha256(ruleset.read_bytes()).hexdigest(),
            "dqc_ruleset_catalog": catalog.model_dump(mode="json"),
            "dqc_applicability_digest": dqc_applicability_policy_digest(),
            "edgar_plugin_dir": str(_RESOURCES / "EDGAR"),
            "edgar_plugin_sha256": _directory_hash(_RESOURCES / "EDGAR"),
            "xule_plugin_dir": str(_RESOURCES / "xule"),
            "xule_plugin_sha256": _directory_hash(_RESOURCES / "xule"),
        }
    )
    return ArelleValidationProfileV1.model_validate(raw)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("accession", choices=tuple(_SOURCES))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = _SOURCES[args.accession]
    archive_path = _BASE / f"{args.accession}-xbrl.zip"
    archive_bytes = archive_path.read_bytes()
    if sha256(archive_bytes).hexdigest() != source["archive_sha256"]:
        raise ValueError("retained TAYD XBRL archive hash differs")

    with ZipFile(archive_path) as archive:
        primary_bytes = archive.read(source["primary_document"])
        if sha256(primary_bytes).hexdigest() != source["primary_sha256"]:
            raise ValueError("retained TAYD primary document hash differs")
        with tempfile.TemporaryDirectory(prefix="tayd-retained-") as temp_dir:
            root = Path(temp_dir)
            for member in archive.infolist():
                if Path(member.filename).name != member.filename:
                    raise ValueError("SEC XBRL archive contains a non-root member")
                archive.extract(member, root)
            report = parse_filing_offline(
                root / source["primary_document"],
                profile=_profile(),
                taxonomy_version="us-gaap-2020-2026",
                taxonomy_cache_dir=_CACHE,
                deadline_at=datetime.now(UTC) + timedelta(minutes=30),
            )

    report = bind_dqc_filing_context(
        report,
        DqcFilingContextV1(
            issuer_id="0000096536",
            accession_number=args.accession,
            filing_date=source["filing_date"],
            policy_digest=dqc_applicability_policy_digest(),
        ),
    )
    report_bytes = report.model_dump_json().encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(report_bytes, compresslevel=9, mtime=0))
    print(
        json.dumps(
            {
                "accession": args.accession,
                "archive_sha256": source["archive_sha256"],
                "primary_sha256": source["primary_sha256"],
                "report_sha256": sha256(report_bytes).hexdigest(),
                "report_gzip_sha256": sha256(args.output.read_bytes()).hexdigest(),
                "fact_count": len(report.facts),
                "finding_count": len(report.findings),
                "blocking_finding_codes": report.blocking_finding_codes(),
                "filing_date": source["filing_date"].isoformat(),
                "dqc_context": report.dqc_filing_context.model_dump(mode="json"),
                "formal_release_admission": False,
            },
            sort_keys=True,
        )
    )
    if report.blocking_finding_codes():
        raise SystemExit(2)


if __name__ == "__main__":
    main()
