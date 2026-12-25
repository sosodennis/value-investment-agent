from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from fundamental_service.automatic_mapping import (
    AutomaticMappingRequestV1,
    automatic_mapping_proposal,
    evaluate_automatic_mapping,
)
from fundamental_service.automatic_mapping_evidence import (
    AutomaticMappingEvidenceChecks,
)
from fundamental_service.arelle_parser import fact_semantic_digest
from fundamental_service.contracts import SecIntegrityEvidenceV1
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.facts import canonical_fact_digest
from fundamental_service.original_issuer import OriginalIssuerEvidenceV1
from fundamental_service.retained_annual_mapping import (
    RetainedAnnualMappingCertificateV1,
    RetainedAnnualMappingPolicy,
    _APPROVED,
    retained_annual_mapping_policy,
)
from fundamental_service.sec_rebuild import parsed_facts_to_candidates
from fundamental_service.serialization import canonical_bytes, sha256_digest

from qualification_setup import (
    output_dir,
)


ROOT = Path(__file__).resolve().parent.parent
VALIDATION_EXPORT_SHA256 = (
    "4ae150a133a0b36f556d7683b632b21b902b7b86b3fa8bcbf98e41386e41037b"
)
EXPECTED_ORIGINALS = {
    "0000950170-25-046656": {
        "period_end": "2024-12-31",
        "raw_sha256": "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503",
        "parser_input_sha256": "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226",
        "fact_digest": "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405",
        "lease_note_digest": "791f20850b8de655f23d24bebbddfef9c6b74beda7c0b89b57b49c564e8cc729",
    },
    "0000019871-26-000004": {
        "period_end": "2025-12-31",
        "raw_sha256": "570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1",
        "parser_input_sha256": "59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d",
        "fact_digest": "650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1",
        "lease_note_digest": "c73dbdb0986707ff726dc29ad89ef38c65c6bc237fe3434899982ac2b03f9801",
    },
}
ORIGINAL_CERTIFICATE_SHA256 = (
    "78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8"
)
MAPPING_INPUTS = (
    "4726bfe2ed35f1b12c7c8a3a7ad4847cd69093b58b47c752a8b782655e273e01",
    "760139535a1af73180b11c660f7fb73a85dd8cc34f0d1fef979e921cc05d1c90",
)
ROLES = (
    "current_finance_lease_liabilities",
    "long_term_finance_lease_liabilities",
)


def read_retained(digest: str, content_root: Path) -> bytes:
    for suffix in (".json", ".bin"):
        path = content_root / digest[:2] / f"{digest}{suffix}"
        if path.exists():
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise AssertionError(f"retained hash mismatch: {digest}")
            return raw
    raise FileNotFoundError(digest)


def load_policy(*, official: bool) -> Any:
    repository = Path.cwd().resolve()
    package_root = repository / "fundamental-service/src/fundamental_service"
    frozen_sources_path = ROOT / "executing-sources-frozen.json"
    frozen_sources = json.loads(frozen_sources_path.read_bytes())
    current_sources = {
        name: hashlib.sha256((package_root / name).read_bytes()).hexdigest()
        for name in sorted(frozen_sources)
    }
    if current_sources != frozen_sources:
        raise AssertionError("executing source bytes differ from the V49 freeze")

    if official:
        return retained_annual_mapping_policy()

    certificate_path = package_root / "resources/retained-annual-mapping-31b.json"
    certificate_raw = certificate_path.read_bytes()
    if hashlib.sha256(certificate_raw).hexdigest() != ORIGINAL_CERTIFICATE_SHA256:
        raise AssertionError("retained annual certificate hash differs")
    certificate = RetainedAnnualMappingCertificateV1.model_validate_json(
        certificate_raw
    )
    candidate_certificate = certificate.model_copy(
        update={
            "executing_sources": frozen_sources,
            "executing_closure_digest": sha256_digest(frozen_sources),
        }
    )
    return RetainedAnnualMappingPolicy(
        candidate_certificate,
        approval=_APPROVED,
        executing_sources=frozen_sources,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--official", action="store_true")
    arguments = parser.parse_args()

    content_root = Path(os.environ["ISSUE500_CVR_CONTENT_ROOT"]).resolve()
    validation_export_path = Path(
        os.environ["ISSUE500_CVR_VALIDATION_EXPORT"]
    ).resolve()
    validation_export_raw = validation_export_path.read_bytes()
    validation_export_sha256 = hashlib.sha256(validation_export_raw).hexdigest()
    if validation_export_sha256 != VALIDATION_EXPORT_SHA256:
        raise AssertionError("retained CVR validation export hash differs")

    policy = load_policy(official=arguments.official)
    validation_by_accession: dict[
        str, tuple[Any, SecIntegrityEvidenceV1, dict[str, Any]]
    ] = {}
    for validation_artifact in json.loads(validation_export_raw):
        payload = validation_artifact["payload"]
        validation_record = validation_artifact["record"]
        validation_payload_raw = canonical_bytes(payload)
        validation_payload_sha256 = hashlib.sha256(validation_payload_raw).hexdigest()
        if validation_payload_sha256 != validation_record["content_hash"]:
            raise AssertionError("retained CVR validation artifact hash differs")
        if validation_record["status"] != "valid":
            raise AssertionError("retained CVR validation artifact is not valid")
        original = OriginalIssuerEvidenceV1.model_validate_json(
            canonical_bytes(payload["original"])
        )
        integrity = SecIntegrityEvidenceV1.model_validate_json(
            canonical_bytes(payload["integrity"])
        )
        accession = original.source.accession_number
        expected = EXPECTED_ORIGINALS.get(accession)
        if expected is None:
            continue
        actual = {
            "period_end": str(original.report_period_end),
            "raw_sha256": original.source.content_hash,
            "parser_input_sha256": original.source.parser_input_hash,
            "fact_digest": fact_semantic_digest(original.report),
        }
        for key, value in actual.items():
            if value != expected[key]:
                raise AssertionError(
                    f"retained CVR source identity differs: {accession}/{key}"
                )
        lease_notes = tuple(
            fact
            for fact in original.report.facts
            if fact.concept == "us-gaap:LesseeOperatingLeasesTextBlock"
            and not fact.is_numeric
        )
        if (
            len(lease_notes) != 1
            or sha256_digest(lease_notes[0]) != expected["lease_note_digest"]
        ):
            raise AssertionError(
                f"retained CVR lease-note identity differs: {accession}"
            )
        validation_by_accession[accession] = (
            original,
            integrity,
            {
                "artifact_id": validation_record["artifact_id"],
                "content_sha256": validation_payload_sha256,
            },
        )
    if set(validation_by_accession) != set(EXPECTED_ORIGINALS):
        raise AssertionError("retained CVR validation export is incomplete")

    records: list[dict[str, Any]] = []
    mapping_inputs = []
    for mapping_input_digest in MAPPING_INPUTS:
        envelope = json.loads(read_retained(mapping_input_digest, content_root))
        input_payload = envelope["request"]
        accession = input_payload["integrity"]["accession_number"]
        original, integrity, validation_artifact = validation_by_accession[accession]
        if (
            input_payload["integrity"]["raw_content_hash"]
            != original.source.content_hash
            or input_payload["integrity"]["parser_input_hash"]
            != original.source.parser_input_hash
        ):
            raise AssertionError(
                f"retained mapping input differs from original: {accession}"
            )
        mapping_inputs.append(
            (
                original.report_period_end,
                mapping_input_digest,
                input_payload,
                original,
                integrity,
                validation_artifact,
            )
        )

    stopped_at: dict[str, str] | None = None
    for (
        _,
        mapping_input_digest,
        input_payload,
        original,
        integrity,
        validation_artifact,
    ) in sorted(mapping_inputs, key=lambda item: item[0]):
        accession = original.source.accession_number
        evidence_refs = tuple(
            ArtifactRefV1.model_validate(ref) for ref in input_payload["evidence_refs"]
        )
        contents = {
            ref.content_hash: read_retained(ref.content_hash, content_root)
            for ref in evidence_refs
        }
        for role in ROLES:
            proposal = automatic_mapping_proposal(
                role,
                mapping_version=input_payload["proposal"]["mapping_version"],
                original=original,
            )
            if proposal is None:
                record = {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                    "status": "abstain",
                    "reason_codes": ["MAPPING_PROPOSAL_UNAVAILABLE"],
                    "value": None,
                    "unit": None,
                    "cik": original.source.cik,
                    "source_sha256": original.source.content_hash,
                    "parser_input_sha256": original.source.parser_input_hash,
                    "parser_fact_digest": fact_semantic_digest(original.report),
                    "validation_artifact_id": validation_artifact["artifact_id"],
                    "validation_content_sha256": validation_artifact["content_sha256"],
                    "mapping_input_sha256": mapping_input_digest,
                    "mapping_input_refs": [
                        {
                            "artifact_id": ref.artifact_id,
                            "content_hash": ref.content_hash,
                            "role": ref.role,
                        }
                        for ref in evidence_refs
                    ],
                    "mapping_policy_version": None,
                    "mapping_policy_digest": None,
                    "mapping_id": None,
                    "mapping_digest": None,
                    "eligible_observation_digests": [],
                    "absence_passages": [],
                }
                records.append(record)
                stopped_at = {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                }
                break
            request = AutomaticMappingRequestV1(
                source_revision=input_payload["source_revision"],
                evaluator_id=input_payload["evaluator_id"],
                original=original,
                integrity=integrity,
                evidence_refs=evidence_refs,
                proposal=proposal,
            )
            checks = AutomaticMappingEvidenceChecks()
            decision = evaluate_automatic_mapping(
                request,
                contents=contents,
                evidence_checks=checks,
            )
            mapping = decision.mapping
            record: dict[str, Any] = {
                "accession": accession,
                "period_end": str(original.report_period_end),
                "role": role,
                "status": decision.status,
                "reason_codes": list(decision.reason_codes),
                "value": None,
                "unit": None,
                "cik": original.source.cik,
                "source_sha256": original.source.content_hash,
                "parser_input_sha256": original.source.parser_input_hash,
                "parser_fact_digest": fact_semantic_digest(original.report),
                "parser_replay_digest": checks.report_replay_digest(original.report),
                "lease_note_digest": EXPECTED_ORIGINALS[accession]["lease_note_digest"],
                "validation_artifact_id": validation_artifact["artifact_id"],
                "validation_content_sha256": validation_artifact["content_sha256"],
                "mapping_input_sha256": mapping_input_digest,
                "mapping_input_refs": [
                    {
                        "artifact_id": ref.artifact_id,
                        "content_hash": ref.content_hash,
                        "media_type": ref.media_type,
                        "role": ref.role,
                    }
                    for ref in evidence_refs
                ],
                "mapping_policy_version": decision.policy_version,
                "mapping_policy_digest": decision.policy_digest,
                "mapping_id": mapping.decision_id if mapping is not None else None,
                "mapping_digest": sha256_digest(mapping)
                if mapping is not None
                else None,
                "eligible_observation_digests": list(
                    decision.eligible_observation_digests
                ),
            }
            if decision.status == "approved" and mapping is not None:
                candidates = parsed_facts_to_candidates(
                    original.report,
                    source=original.source,
                    issuer_id=original.source.cik,
                    normalized_field=role,
                    mapping=mapping,
                )
                rules = mapping.accounting_rules
                if rules is None or len(candidates) != len(rules.periods):
                    raise AssertionError(
                        f"finance-lease period count differs for {accession}/{role}"
                    )
                for candidate in candidates:
                    rule = next(
                        item
                        for item in rules.periods
                        if item.period.period_end == candidate.instant
                    )
                    period_record = {
                        **record,
                        "period_end": str(candidate.instant),
                        "unit": rules.unit,
                        "value": str(candidate.value),
                        "candidate_fact_digest": canonical_fact_digest(candidate),
                        "absence_passages": [
                            passage.model_dump(mode="json")
                            for passage in rule.absence_passages
                        ],
                    }
                    if candidate.value != 0:
                        raise AssertionError(
                            f"finance-lease result differs for {accession}/{role}/{candidate.instant}"
                        )
                    records.append(period_record)
            else:
                records.append(record)
            if decision.status != "approved" or mapping is None:
                stopped_at = {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                }
                break
        if stopped_at is not None:
            break
    policy.finish()

    expected = (
        {("0000950170-25-046656", "2023-12-31", role) for role in ROLES}
        | {("0000950170-25-046656", "2024-12-31", role) for role in ROLES}
        | {("0000019871-26-000004", "2025-12-31", role) for role in ROLES}
    )
    observed = {
        (item["accession"], item["period_end"], item["role"]) for item in records
    }
    if len(observed) != len(records):
        raise AssertionError("finance-lease role/period output is repeated")
    if stopped_at is None and observed != expected:
        raise AssertionError("finance-lease role/period set is incomplete")

    result = {
        "protocol": "issue500-cvr-finance-lease-absence-replay-v1",
        "execution_qualification": (
            "deployment_loader"
            if arguments.official
            else "candidate_execution_source_snapshot"
        ),
        "status": (
            "PASS_ALL_REQUIRED_ABSENCE_MAPPINGS"
            if stopped_at is None
            else "ABSTAINED_FIRST_REQUIRED_ROLE"
        ),
        "source_probe_is_positive_valuation": False,
        "formal_release_admitted": False,
        "validation_export_sha256": validation_export_sha256,
        "mapping_policy_digest": (
            records[0]["mapping_policy_digest"] if records else None
        ),
        "required_role_decision_count": len(expected),
        "processed_role_decision_count": len(records),
        "first_abstention": stopped_at,
        "records": records,
    }
    destination = output_dir(official=arguments.official)
    path = destination / "finance-lease-absence-output.json"
    raw = canonical_bytes(result) + b"\n"
    if path.exists() and path.read_bytes() != raw:
        raise AssertionError(f"refusing to replace existing evidence {path}")
    path.write_bytes(raw)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
