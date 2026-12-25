#!/usr/bin/env python3
"""Rebuild retained FCFF historical candidate facts without calculation.

The audit consumes exact retained mapping-input evidence refs, evaluates the
current public mapping owner, and rebuilds the shared original-source facts.
It grants no release, calculation, or valuation authority.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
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
from fundamental_service.issuer_release_evidence import original_rebuilt_facts
from fundamental_service.original_issuer import (
    OriginalIssuerEvidenceV1,
    compose_issuer_operating_source,
)
from fundamental_service.serialization import sha256_digest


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
    "revenue",
    "operating_income",
    "income_before_tax",
    "income_tax_expense",
    "depreciation_and_amortization",
    "capital_expenditure",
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

    source_originals: list[OriginalIssuerEvidenceV1] = []
    mappings = {}
    approvals = []
    for input_digest in MAPPING_INPUTS:
        envelope = read_json_digest(input_digest)
        request_payload = envelope["request"]
        accession = request_payload["integrity"]["accession_number"]
        original, integrity = originals[accession]
        source_originals.append(original)
        refs = tuple(
            ArtifactRefV1.model_validate(ref)
            for ref in request_payload["evidence_refs"]
        )
        contents = {ref.content_hash: read_hash(ref.content_hash) for ref in refs}
        for role in ROLES:
            proposal = automatic_mapping_proposal(
                role, mapping_version="annual-statements-v1", original=original
            )
            if proposal is None:
                raise AssertionError(f"unsupported proposal: {accession}:{role}")
            request = AutomaticMappingRequestV1(
                source_revision=request_payload["source_revision"],
                evaluator_id=request_payload["evaluator_id"],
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
            if decision.status != "approved" or decision.mapping is None:
                raise AssertionError(
                    f"mapping refused: {accession}:{role}:{decision.reason_codes}"
                )
            mappings[decision.mapping.decision_id] = decision.mapping
            approvals.append(
                {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                    "mapping_id": decision.mapping.decision_id,
                }
            )

    snapshot = compose_issuer_operating_source(
        tuple(source_originals),
        valuation_timestamp=datetime(2026, 12, 16, 13, 2, 47, tzinfo=UTC),
    )
    facts = original_rebuilt_facts(snapshot, mappings)
    rows = [
        {
            "role": fact.normalized_field,
            "period": str(fact.instant or fact.period_end),
            "value": str(fact.value),
            "unit": fact.unit,
            "accession": fact.source.accession_number,
            "source_sha256": fact.source.content_hash,
            "fact_id": fact.fact_id,
        }
        for fact in sorted(
            facts,
            key=lambda item: (
                item.normalized_field,
                str(item.instant or item.period_end),
                item.fact_id,
            ),
        )
    ]
    print(
        json.dumps(
            {
                "status": "PASS_REBUILT_FCFF_CANDIDATE_FACTS",
                "policy_digest": policy_digest,
                "mapping_count": len(mappings),
                "fact_count": len(facts),
                "role_counts": dict(
                    sorted(Counter(fact.normalized_field for fact in facts).items())
                ),
                "fact_set_digest": sha256_digest(facts),
                "approvals": approvals,
                "facts": rows,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
