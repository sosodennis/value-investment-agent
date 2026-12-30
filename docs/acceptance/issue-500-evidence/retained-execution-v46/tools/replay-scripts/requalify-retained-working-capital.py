#!/usr/bin/env python3
"""Requalify retained CVR working-capital mappings under the current policy.

The audit resolves each retained mapping input and consumes its complete exact
evidence reference set, including the taxonomy cache archive. It does not
acquire a filing, publish an artifact, or admit a canonical fact.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fundamental_service.automatic_mapping import (
    AutomaticMappingRequestV1,
    automatic_mapping_policy_digest,
    automatic_mapping_proposal,
    evaluate_automatic_mapping,
)
from fundamental_service.automatic_mapping_evidence import (
    AutomaticMappingEvidenceChecks,
)
from fundamental_service.contracts import SecIntegrityEvidenceV1
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.original_issuer import OriginalIssuerEvidenceV1
from fundamental_service.taxonomy_evidence import taxonomy_cache_archive_digest


RETAINED = Path("/retained/content")
VALIDATIONS = (
    "ef512e03ffab5c462c6e3379b15d2083e39359e7e238415158a91da2d62b260f",
    "f2714ea64dc396ab5aac8d746edca9c623c1f31940a0087e5f85cb52aac2f223",
)
MAPPING_INPUTS = (
    "4726bfe2ed35f1b12c7c8a3a7ad4847cd69093b58b47c752a8b782655e273e01",
    "760139535a1af73180b11c660f7fb73a85dd8cc34f0d1fef979e921cc05d1c90",
)
ROLES = (
    "operating_current_receivables",
    "inventory",
    "contract_assets",
    "operating_current_payables",
    "accrued_operating_liabilities",
    "deferred_revenue",
)


def read_hash(digest: str) -> bytes:
    for suffix in (".bin", ".json"):
        path = RETAINED / digest[:2] / f"{digest}{suffix}"
        if path.exists():
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != digest:
                raise AssertionError(f"retained content hash mismatch: {digest}")
            return content
    raise FileNotFoundError(digest)


def read_json_digest(digest: str) -> object:
    return json.loads(read_hash(digest))


def evidence_for(
    evidence_refs: tuple[ArtifactRefV1, ...],
) -> tuple[dict[str, bytes], str, ArtifactRefV1]:
    contents = {ref.content_hash: read_hash(ref.content_hash) for ref in evidence_refs}
    taxonomy_refs = tuple(
        ref for ref in evidence_refs if ref.role == "sec-taxonomy-cache-archive-v1"
    )
    if len(taxonomy_refs) != 1:
        raise AssertionError("retained mapping input must carry one taxonomy archive")
    taxonomy_ref = taxonomy_refs[0]
    observed_taxonomy_digest = taxonomy_cache_archive_digest(
        contents[taxonomy_ref.content_hash]
    )
    return contents, observed_taxonomy_digest, taxonomy_ref


def main() -> int:
    policy_digest = automatic_mapping_policy_digest()
    originals: dict[str, tuple[OriginalIssuerEvidenceV1, SecIntegrityEvidenceV1]] = {}
    for validation_digest in VALIDATIONS:
        envelope = read_json_digest(validation_digest)
        original = OriginalIssuerEvidenceV1.model_validate_json(
            json.dumps(envelope["original"])
        )
        integrity = SecIntegrityEvidenceV1.model_validate_json(
            json.dumps(envelope["integrity"])
        )
        originals[original.source.accession_number] = original, integrity

    rows: list[dict[str, object]] = []
    for input_digest in MAPPING_INPUTS:
        envelope = read_json_digest(input_digest)
        request_payload = envelope["request"]
        accession = request_payload["integrity"]["accession_number"]
        original, integrity = originals[accession]
        refs = tuple(
            ArtifactRefV1.model_validate(ref)
            for ref in request_payload["evidence_refs"]
        )
        contents, observed_taxonomy_digest, taxonomy_ref = evidence_for(refs)
        for role in ROLES:
            proposal = automatic_mapping_proposal(
                role, mapping_version="annual-statements-v1", original=original
            )
            if proposal is None:
                rows.append(
                    {
                        "accession": accession,
                        "role": role,
                        "status": "unsupported",
                        "reason_codes": ["MAPPING_PROPOSAL_UNAVAILABLE"],
                    }
                )
                continue
            request = AutomaticMappingRequestV1(
                source_revision=request_payload["source_revision"],
                evaluator_id=request_payload["evaluator_id"],
                original=original,
                integrity=integrity,
                evidence_refs=refs,
                proposal=proposal,
            )
            checks = AutomaticMappingEvidenceChecks()
            decision = evaluate_automatic_mapping(
                request, contents=contents, evidence_checks=checks
            )
            rows.append(
                {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                    "status": "approved-current-policy"
                    if decision.status == "approved"
                    else "blocked",
                    "reason_codes": list(decision.reason_codes),
                    "eligible_observation_count": len(
                        decision.eligible_observation_digests
                    ),
                    "current_report_replay_digest": checks.report_replay_digest(
                        original.report
                    ),
                    "policy_digest": policy_digest,
                    "observed_taxonomy_digest": observed_taxonomy_digest,
                    "required_taxonomy_digest": original.report.taxonomy_cache_hash,
                    "taxonomy_artifact_id": taxonomy_ref.artifact_id,
                    "taxonomy_content_hash": taxonomy_ref.content_hash,
                }
            )

    blocked = [row for row in rows if row["status"] == "blocked"]
    print(
        json.dumps(
            {
                "status": "BLOCKED" if blocked else "PASS_REQUALIFIED",
                "policy_digest": policy_digest,
                "rows": rows,
                "first_failure": blocked[0] if blocked else None,
            },
            sort_keys=True,
        )
    )
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
