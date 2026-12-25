#!/usr/bin/env python3
"""Requalify the retained CVR working-capital mappings under the current policy.

This read-only audit uses only the two retained validation artifacts and their
retained source bytes. It does not acquire a filing, publish an artifact, or
admit a canonical fact. A nonzero exit means the first mapping gate remained
blocked.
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
ROLES = (
    "operating_current_receivables",
    "inventory",
    "contract_assets",
    "operating_current_payables",
    "accrued_operating_liabilities",
    "deferred_revenue",
)
SOURCE_REVISION = "2f065d61be8a6e93b5f3f0dbf929ad7ebd2ef4e2"
EVALUATOR_ID = "issue500-cvr-mapping-machine"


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
    integrity: SecIntegrityEvidenceV1,
) -> tuple[tuple[ArtifactRefV1, ...], dict[str, bytes], str]:
    hashes = [
        integrity.raw_content_hash,
        integrity.parser_input_hash,
        integrity.archive_hash,
        integrity.archive_index_hash,
    ]
    if integrity.submission_content_hash is not None:
        hashes.append(integrity.submission_content_hash)
    contents = {digest: read_hash(digest) for digest in sorted(set(hashes))}
    refs = []
    for digest in sorted(contents):
        if digest == integrity.archive_hash:
            role = "sec-taxonomy-cache-archive-v1"
        elif digest == integrity.archive_index_hash:
            role = "sec-filing-index-v1"
        elif digest == integrity.parser_input_hash:
            role = "sec-parser-input-v1"
        elif digest == integrity.raw_content_hash:
            role = "sec-filing-source-v1"
        else:
            role = "sec-source-evidence-v1"
        refs.append(
            ArtifactRefV1(
                artifact_id=f"retained-{digest}",
                content_hash=digest,
                media_type="application/octet-stream",
                role=role,
            )
        )
    observed_taxonomy_digest = taxonomy_cache_archive_digest(
        contents[integrity.archive_hash]
    )
    return tuple(refs), contents, observed_taxonomy_digest


def main() -> int:
    policy_digest = automatic_mapping_policy_digest()
    rows: list[dict[str, object]] = []
    for validation_digest in VALIDATIONS:
        envelope = read_json_digest(validation_digest)
        original = OriginalIssuerEvidenceV1.model_validate_json(
            json.dumps(envelope["original"])
        )
        integrity = SecIntegrityEvidenceV1.model_validate_json(
            json.dumps(envelope["integrity"])
        )
        refs, contents, observed_taxonomy_digest = evidence_for(integrity)
        for role in ROLES:
            proposal = automatic_mapping_proposal(
                role, mapping_version="annual-statements-v1", original=original
            )
            if proposal is None:
                rows.append(
                    {
                        "accession": original.source.accession_number,
                        "role": role,
                        "status": "unsupported",
                        "reason_codes": ["MAPPING_PROPOSAL_UNAVAILABLE"],
                    }
                )
                continue
            request = AutomaticMappingRequestV1(
                source_revision=SOURCE_REVISION,
                evaluator_id=EVALUATOR_ID,
                original=original,
                integrity=integrity,
                evidence_refs=refs,
                proposal=proposal,
            )
            decision = evaluate_automatic_mapping(
                request,
                contents=contents,
                evidence_checks=AutomaticMappingEvidenceChecks(),
            )
            rows.append(
                {
                    "accession": original.source.accession_number,
                    "period_end": str(original.report_period_end),
                    "role": role,
                    "status": "eligible-unproved"
                    if decision.status == "approved"
                    else "blocked",
                    "reason_codes": list(decision.reason_codes),
                    "eligible_observation_count": len(
                        decision.eligible_observation_digests
                    ),
                    "current_report_replay_digest": (
                        AutomaticMappingEvidenceChecks().report_replay_digest(
                            original.report
                        )
                    ),
                    "policy_digest": policy_digest,
                    "observed_taxonomy_digest": observed_taxonomy_digest,
                    "required_taxonomy_digest": original.report.taxonomy_cache_hash,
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
