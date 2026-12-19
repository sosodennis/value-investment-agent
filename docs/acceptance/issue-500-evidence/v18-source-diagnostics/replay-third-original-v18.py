import hashlib
import json
import os
import stat
from datetime import UTC, date, datetime, timedelta
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from fundamental_service.arelle_parser import parse_filing_offline
from fundamental_service.dqc_applicability import (
    DqcFilingContextV1,
    dqc_applicability_policy_digest,
)
from fundamental_service.dqc_rulesets import DqcRulesetCatalogV1
from fundamental_service.facts import fact_semantic_digest
from fundamental_service.regulatory_validation import bind_dqc_filing_context
from fundamental_service.source_acquisition import (
    SecAcquisitionSettings,
    SecAcquisitionUseCase,
)


def main():
    root = Path("/var/lib/fundamental/issue625/issue625_tesla_fy2023_c6252906")
    archive = (
        root
        / "content/49/49f1e271dd8d9ad32ca6b48c5c7b61dc68899208917c24a1ad197c5b5f69ddc0.bin"
    )
    expected_archive_sha256 = (
        "49f1e271dd8d9ad32ca6b48c5c7b61dc68899208917c24a1ad197c5b5f69ddc0"
    )
    expected_member_sha256 = (
        "405c67db81cf8015601c5fac98031d578bc5aea82b04fde9d51e1509a372fbff"
    )
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected_archive_sha256:
        raise ValueError("retained SEC archive hash differs")
    source_dir = Path("/tmp/issue500-v18-third-original/archive")
    source_dir.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as package:
        seen: set[str] = set()
        for member in package.infolist():
            relative = PurePosixPath(member.filename)
            if (
                relative.is_absolute()
                or ".." in relative.parts
                or member.filename in seen
                or stat.S_ISLNK(member.external_attr >> 16)
            ):
                raise ValueError("retained SEC archive member path is unsafe")
            seen.add(member.filename)
            if member.is_dir():
                continue
            target = source_dir.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(member))
    source = source_dir / "d45311d10k.htm"
    if hashlib.sha256(source.read_bytes()).hexdigest() != expected_member_sha256:
        raise ValueError("retained SEC archive primary member hash differs")
    settings = SecAcquisitionSettings(
        taxonomy_cache_dir=Path(os.environ["FUNDAMENTAL_SEC_TAXONOMY_CACHE_DIR"]),
        taxonomy_manifest_id=os.environ["FUNDAMENTAL_SEC_TAXONOMY_MANIFEST_ID"],
        taxonomy_version=os.environ["FUNDAMENTAL_SEC_TAXONOMY_VERSION"],
        taxonomy_cache_sha256=os.environ["FUNDAMENTAL_SEC_TAXONOMY_CACHE_SHA256"],
        edgar_plugin_dir=Path(os.environ["FUNDAMENTAL_SEC_EDGAR_PLUGIN_DIR"]),
        xule_plugin_dir=Path(os.environ["FUNDAMENTAL_SEC_XULE_PLUGIN_DIR"]),
        dqc_ruleset_path=Path(os.environ["FUNDAMENTAL_SEC_DQC_RULESET_PATH"]),
        edgar_plugin_sha256=os.environ["FUNDAMENTAL_SEC_EDGAR_PLUGIN_SHA256"],
        xule_plugin_sha256=os.environ["FUNDAMENTAL_SEC_XULE_PLUGIN_SHA256"],
        dqc_ruleset_sha256=os.environ["FUNDAMENTAL_SEC_DQC_RULESET_SHA256"],
        supported_filing_years=tuple(
            sorted(
                int(x)
                for x in os.environ["FUNDAMENTAL_SEC_SUPPORTED_FILING_YEARS"].split(",")
            )
        ),
        supported_filing_forms=tuple(
            sorted(
                x
                for x in os.environ["FUNDAMENTAL_SEC_SUPPORTED_FILING_FORMS"].split(",")
            )
        ),
        dqc_ruleset_catalog=DqcRulesetCatalogV1.model_validate_json(
            Path(os.environ["FUNDAMENTAL_SEC_DQC_RULESET_CATALOG_PATH"]).read_bytes()
        ),
        dqc_v18_ruleset_catalog=DqcRulesetCatalogV1.model_validate_json(
            Path(
                os.environ["FUNDAMENTAL_SEC_DQC_V18_RULESET_CATALOG_PATH"]
            ).read_bytes()
        ),
    )
    owner = object.__new__(SecAcquisitionUseCase)
    owner.settings = settings
    profile = owner._profile_for_id("sec-efm-us-dqc-v31.0.3")
    report = parse_filing_offline(
        source,
        profile=profile,
        taxonomy_version=settings.taxonomy_version,
        taxonomy_cache_dir=settings.taxonomy_cache_dir,
        source_content_hash=expected_member_sha256,
        deadline_at=datetime.now(UTC) + timedelta(minutes=12),
    )
    report = bind_dqc_filing_context(
        report,
        DqcFilingContextV1(
            issuer_id="0000019871",
            accession_number="0001193125-24-080560",
            filing_date=date(2024, 3, 28),
            dqc_version="v31.0.3",
            policy_digest=dqc_applicability_policy_digest(profile.dqc_version),
        ),
    )
    rejection_path = Path(
        "/tmp/issue500-v18-retained/sec-parser-rejection-content.json"
    )
    rejection_raw = rejection_path.read_bytes()
    expected_rejection_hash = (
        "86e8f913b3aca9eb344e62bca59bf03564f6b07913a62d7336e9e073a01222c2"
    )
    if hashlib.sha256(rejection_raw).hexdigest() != expected_rejection_hash:
        raise ValueError("retained official rejection artifact hash differs")
    rejection = json.loads(rejection_raw)
    official_integrity = rejection["integrity_evidence"]
    replay_fact_digest = fact_semantic_digest(report)
    official_fact_digests = {
        "normalized": official_integrity["normalized_fact_digest"],
        "archive": official_integrity["archive_fact_digest"],
    }
    if any(value != replay_fact_digest for value in official_fact_digests.values()):
        raise ValueError(
            "independent fact semantic digest differs from Service receipt"
        )
    official_parser_markers = tuple(
        item
        for item in rejection["integrity_evidence"]["validation_evidence"]
        if item.startswith("sec-parser-action-v2:")
    )
    if (
        len(official_parser_markers) != 2
        or not official_parser_markers[0].startswith("sec-parser-action-v2:normalized:")
        or not official_parser_markers[1].startswith("sec-parser-action-v2:archive:")
    ):
        raise ValueError(
            "official normalized/archive parser action markers are incomplete"
        )
    archive_marked_report = report.model_copy(
        update={
            "validation_evidence": (
                *report.validation_evidence,
                official_parser_markers[1],
            )
        }
    )
    normalized_marked_report = report.model_copy(
        update={
            "validation_evidence": (
                *report.validation_evidence,
                *official_parser_markers,
            )
        }
    )
    findings = [
        {
            "code": finding.code,
            "severity": finding.severity,
            "rule_severity": finding.rule_severity,
            "rule_effective_date": finding.rule_effective_date.isoformat()
            if finding.rule_effective_date
            else None,
            "blocks": report.finding_blocks(finding),
            "message": finding.message,
        }
        for finding in report.findings
    ]
    result = {
        "protocol": "issue500-v18-third-original-parser-replay-v1",
        "accession_number": "0001193125-24-080560",
        "source_path": str(source),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "archive_member": source.name,
        "profile_id": profile.profile_id,
        "profile_digest": profile.digest(),
        "taxonomy_cache_sha256": settings.taxonomy_cache_sha256,
        "source_content_hash": report.source_content_hash,
        "parser_replay_digest": report.replay_digest(),
        "fact_semantic_digest": replay_fact_digest,
        "official_fact_digests": official_fact_digests,
        "fact_semantic_digest_matches_official": True,
        "validation_evidence": list(report.validation_evidence),
        "official_parser_action_markers": list(official_parser_markers),
        "replay_digest_with_archive_marker": archive_marked_report.replay_digest(),
        "replay_digest_with_normalized_and_archive_markers": normalized_marked_report.replay_digest(),
        "official_parser_replay_digests": rejection["parser_replay_digests"],
        "archive_replay_digest_matches_official": archive_marked_report.replay_digest()
        in rejection["parser_replay_digests"],
        "normalized_replay_digest_matches_official": normalized_marked_report.replay_digest()
        in rejection["parser_replay_digests"],
        "fact_count": len(report.facts),
        "dqc_filing_context": report.dqc_filing_context.model_dump(mode="json"),
        "finding_count": len(findings),
        "blocking_finding_count": sum(item["blocks"] for item in findings),
        "blocking_codes": sorted({item["code"] for item in findings if item["blocks"]}),
        "findings": findings,
        "profile_name": profile.profile_id,
        "source_name": source.name,
    }
    out = Path("/tmp/issue500-v18-third-original-parser-replay.json")
    out.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(
        json.dumps({k: v for k, v in result.items() if k != "findings"}, sort_keys=True)
    )
    print("diagnostics_path=" + str(out))


if __name__ == "__main__":
    main()
