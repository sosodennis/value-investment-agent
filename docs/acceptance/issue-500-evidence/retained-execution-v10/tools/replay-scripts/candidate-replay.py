#!/usr/bin/env python3
"""Replay the exact retained #495 set of 500 annual mapping decisions.

Default mode constructs RetainedAnnualMappingPolicy with the candidate-only
_APPROVED token and the frozen #639 source closure. Pass --official only after
the exact candidate resource has been installed by the root owner. In official
mode qualification_setup calls the real retained_annual_mapping_policy()
loader and requires its installed resource bytes to equal the candidate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from fundamental_service.automatic_mapping import (
    AutomaticMappingRequestV1,
    automatic_mapping_proposals,
)
from fundamental_service.automatic_mapping_batch import (
    StatementMappingBatchDecisionV1,
    StatementMappingBatchRequestV1,
)
from fundamental_service.automatic_mapping_evidence import (
    AutomaticMappingEvidenceChecks,
)
from fundamental_service.mapping_input_storage import read_mapping_batch_input
from fundamental_service.serialization import canonical_bytes, sha256_digest

from qualification_setup import (
    artifact_content_root,
    artifact_reader,
    input_path,
    output_dir,
    policy_inputs,
    retained_inventory,
    write_once,
)


def replay(*, official: bool) -> dict[str, Any]:
    inventory, recordmap = retained_inventory()
    content_root = artifact_content_root()
    reader = artifact_reader(recordmap, content_root=content_root)
    _, executing_sources, policy = policy_inputs(official=official)

    total = 0
    counts: dict[str, int] = {}
    decisions: list[dict[str, str]] = []
    for identity, item in inventory["batches"].items():
        checks = AutomaticMappingEvidenceChecks()
        batch = StatementMappingBatchDecisionV1.model_validate_json(
            Path(item["path"]).read_bytes()
        )
        _, request = read_mapping_batch_input(
            batch.input_digest,
            StatementMappingBatchRequestV1,
            artifacts=reader,
            original_checks=checks.originals,
            input_digests=checks.identities,
        )
        contents = {
            ref.content_hash: reader.read(ref.artifact_id)
            for ref in request.evidence_refs
        }

        for role in batch.roles:
            proposals = automatic_mapping_proposals(
                role.normalized_field,
                mapping_version=request.mapping_version,
                original=request.original,
                observed_only=True,
                input_digests=checks.identities,
            )
            outcomes = role.proposal_decisions()
            if len(proposals) != len(outcomes):
                raise AssertionError(
                    f"retained proposal inventory changed for {identity}/{role.normalized_field}"
                )

            for proposal, outcome in zip(proposals, outcomes, strict=True):
                single = AutomaticMappingRequestV1.model_validate(
                    {
                        "source_revision": request.source_revision,
                        "evaluator_id": request.evaluator_id,
                        "original": request.original,
                        "integrity": request.integrity,
                        "evidence_refs": request.evidence_refs,
                        "security_identity": request.security_identity,
                        "proposal": proposal,
                    },
                    context=checks.originals,
                )
                actual = policy.evaluate(
                    single,
                    contents=contents,
                    evidence_checks=checks,
                )
                actual_bytes = canonical_bytes(actual)
                expected_bytes = reader.read(outcome.decision.artifact_id)
                if actual_bytes != expected_bytes:
                    raise AssertionError(
                        (identity, role.normalized_field, outcome.decision.artifact_id)
                    )

                decisions.append(
                    {
                        "batch": identity,
                        "role": role.normalized_field,
                        "artifact_id": outcome.decision.artifact_id,
                        "expected_digest": outcome.decision.content_hash,
                        "actual_digest": hashlib.sha256(actual_bytes).hexdigest(),
                    }
                )
                total += 1
                counts[actual.status] = counts.get(actual.status, 0) + 1

        print(json.dumps({"batch": identity, "decisions_total": total}), flush=True)

    policy.finish()
    if total != 500 or counts != {"approved": 490, "abstain": 10}:
        raise AssertionError({"decisions": total, "statuses": counts})

    fixture_path = input_path("issue495", "fixture-report.json")
    input_witness = {
        "protocol": "issue622-retained-execution-input-v1",
        "original_certificate_sha256": hashlib.sha256(
            Path(
                "fundamental-service/src/fundamental_service/resources/retained-annual-mapping-31b.json"
            ).read_bytes()
        ).hexdigest(),
        "prior_qualification_sha256": hashlib.sha256(
            Path(
                "fundamental-service/src/fundamental_service/resources/retained-annual-mapping-31b-execution-602.json"
            ).read_bytes()
        ).hexdigest(),
        "fixture_inventory_sha256": hashlib.sha256(
            fixture_path.read_bytes()
        ).hexdigest(),
        "recordmap_sha256": inventory["recordmap"]["sha256"],
        "batch_inputs": {
            identity: hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest()
            for identity, item in inventory["batches"].items()
        },
        "executing_sources_digest": sha256_digest(executing_sources),
    }
    output_witness = {
        "protocol": "issue622-retained-execution-output-v1",
        "decisions": decisions,
        "count": total,
        "statuses": counts,
    }
    destination = output_dir(official=official)
    write_once(destination / "qualification-input.json", canonical_bytes(input_witness))
    write_once(
        destination / "qualification-output.json", canonical_bytes(output_witness)
    )
    write_once(
        destination / "qualification-executing-sources.json",
        canonical_bytes(executing_sources),
    )

    result = {
        "execution_qualification": "deployment_loader"
        if official
        else "candidate_execution_source_snapshot",
        "status": "PASS_SAVED_CANONICAL_500",
        "decisions": total,
        "counts": counts,
        "current_live_authorization": False,
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official", action="store_true")
    arguments = parser.parse_args()
    result = replay(official=arguments.official)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
