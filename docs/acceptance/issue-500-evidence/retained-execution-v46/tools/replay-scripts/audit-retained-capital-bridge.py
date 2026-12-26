#!/usr/bin/env python3
"""Audit retained capital bridge roles through the public mapping entrypoint.

This is a bounded, read-only audit. It records direct and registered mapping
dispositions for the retained FY2024 and FY2025 originals. It does not admit
canonical facts, publish a release, or run a calculation.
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

# Ordered by the capital bridge dependency. The first non-approved required
# role is the formal stop point for this audit.
REQUIRED_ROLES = (
    "current_assets",
    "current_liabilities",
    "cash_and_equivalents",
    "non_operating_assets",
    "long_term_interest_bearing_debt",
    "current_interest_bearing_debt",
    "current_finance_lease_liabilities",
    "long_term_finance_lease_liabilities",
    "current_operating_lease_liabilities",
    "long_term_operating_lease_liabilities",
    "preferred_claims",
    "noncontrolling_interests",
    "convertible_instruments",
    "common_shares_outstanding",
    "equity_award_quantity",
    "equity_award_exercise_price",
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


def classify(reason_codes: tuple[str, ...]) -> str:
    joined = " ".join(reason_codes)
    if "CONFLICT" in joined or "MIXED" in joined:
        return "conflict"
    if "MISSING" in joined or "UNAVAILABLE" in joined:
        return "missing"
    if "UNSUPPORTED" in joined or "SCOPE_UNREVIEWED" in joined:
        return "unsupported"
    return "abstain"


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
        contents = {ref.content_hash: read_hash(ref.content_hash) for ref in refs}
        checks = AutomaticMappingEvidenceChecks()
        parser_replay_digest = checks.report_replay_digest(original.report)
        artifact_ids = tuple(ref.artifact_id for ref in refs)
        fact_by_digest = {sha256_digest(fact): fact for fact in original.report.facts}

        for role in REQUIRED_ROLES:
            proposal = automatic_mapping_proposal(
                role, mapping_version="annual-statements-v1", original=original
            )
            if proposal is None:
                rows.append(
                    {
                        "accession": accession,
                        "period_end": str(original.report_period_end),
                        "role": role,
                        "owner": "automatic_mapping_proposal",
                        "status": "unsupported-proposal",
                        "disposition": "unsupported",
                        "reason_codes": ["MAPPING_PROPOSAL_UNAVAILABLE"],
                        "eligible_observation_count": 0,
                        "observations": [],
                        "raw_sha256": original.source.content_hash,
                        "parser_input_sha256": integrity.parser_input_hash,
                        "parser_replay_digest": parser_replay_digest,
                        "artifact_ids": artifact_ids,
                        "unit": None,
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
            decision = evaluate_automatic_mapping(
                request, contents=contents, evidence_checks=checks
            )
            observations = []
            for digest in decision.eligible_observation_digests:
                fact = fact_by_digest.get(digest)
                if fact is None:
                    observations.append({"observation_digest": digest})
                    continue
                observations.append(
                    {
                        "observation_digest": digest,
                        "concept": fact.concept,
                        "value": str(fact.value),
                        "unit": fact.unit,
                        "period_start": str(fact.period_start)
                        if fact.period_start
                        else None,
                        "period_end": str(fact.period_end) if fact.period_end else None,
                        "instant": str(fact.instant) if fact.instant else None,
                    }
                )
            disposition = (
                "eligible"
                if decision.status == "approved"
                else classify(decision.reason_codes)
            )
            rows.append(
                {
                    "accession": accession,
                    "period_end": str(original.report_period_end),
                    "role": role,
                    "owner": "evaluate_automatic_mapping",
                    "status": decision.status,
                    "disposition": disposition,
                    "reason_codes": list(decision.reason_codes),
                    "eligible_observation_count": len(
                        decision.eligible_observation_digests
                    ),
                    "observations": observations,
                    "raw_sha256": original.source.content_hash,
                    "parser_input_sha256": integrity.parser_input_hash,
                    "parser_replay_digest": parser_replay_digest,
                    "artifact_ids": artifact_ids,
                    "unit": proposal.accounting_rules.unit
                    if proposal.accounting_rules
                    else None,
                    "source_concept": proposal.source_concept,
                }
            )

    first_failure = None
    for role in REQUIRED_ROLES:
        matching = [row for row in rows if row["role"] == role]
        if any(row["status"] != "approved" for row in matching):
            first_failure = {
                "role": role,
                "rows": matching,
                "disposition": "NO_GO",
            }
            break

    output = {
        "protocol": "issue500-retained-capital-bridge-audit-v1",
        "status": "NO_GO" if first_failure else "PASS_CAPITAL_BRIDGE_CANDIDATE",
        "policy_digest": policy_digest,
        "required_roles": list(REQUIRED_ROLES),
        "rows": rows,
        "first_failure": first_failure,
        "first_unproved_judgment": (
            "Whether unsupported preferred, convertible, NCI, debt and lease roles can be established "
            "by retained source-bound evidence or complete absence witnesses remains unproved."
            if first_failure
            else "Whether this candidate matrix can be admitted into a trusted issuer release remains unproved."
        ),
        "next_owner_action": (
            "Capital bridge and automatic mapping owners must provide a source-bound producer or complete "
            "absence witness for the first failing role before policy binding."
            if first_failure
            else "Issuer release owner must verify membership and all remaining #500 gates."
        ),
        "stop_condition": "Stop before release, calculation, workspace acceptance, or Decimal oracle.",
    }
    print(json.dumps(output, sort_keys=True))
    return 1 if first_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
