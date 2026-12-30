#!/usr/bin/env python3
"""Replay four retained annual releases and their 20 v1 classifications.

Default mode uses the frozen candidate RetainedAnnualMappingPolicy. Pass
--official only after the root owner installs the exact candidate resource.
Both modes keep ordinary saved reads separate from explicit release and
classification reproduction.
"""

from __future__ import annotations

import argparse
import json
import socket
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

from pydantic import TypeAdapter
from qualification_setup import (
    artifact_content,
    artifact_content_root,
    artifact_reader,
    data_release_manifests_path,
    input_path,
    output_dir,
    policy_inputs,
    read_json,
    retained_inventory,
    sha256_file,
    write_once,
)

from fundamental_service import automatic_mapping as mapping
from fundamental_service import issuer_classification as classification
from fundamental_service import retained_annual_mapping as retained
from fundamental_service import sec_classification_source as header
from fundamental_service import sec_jurisdiction_source as jurisdiction
from fundamental_service import sec_source as sec
from fundamental_service import statement_issuer_scope as scope
from fundamental_service import statement_releases as releases
from fundamental_service.contracts import SecCapturedSourceEvidenceV1
from fundamental_service.data_releases import DataReleaseManifestV1
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.statement_published import read_published_statement_result
from fundamental_service.statement_releases import read_statement_release


def forbidden(*args: Any, **kwargs: Any) -> Any:
    raise AssertionError(
        "ordinary saved read invoked source, parser, or current policy"
    )


def read_ref(ref: Any, recordmap: Path, content_root: Path) -> bytes:
    reader = artifact_reader(recordmap, content_root=content_root)
    record = reader.get(ref.artifact_id)
    if record.content_hash != ref.content_hash or record.media_type != ref.media_type:
        raise AssertionError("retained reference differs from its artifact record")
    if record.retention != "evidence" or record.status != "valid":
        raise AssertionError("retained reference is not a valid evidence artifact")
    return reader.read(ref.artifact_id)


def replay_v1_classifications(
    manifest: Any, envelope: Any, recordmap: Path, content_root: Path
) -> list[dict[str, str]]:
    expected_accessions = {
        outcome.accession_number
        for outcome in envelope.projection.source_outcomes
        if isinstance(outcome, releases.StatementAvailableSourceV1)
    }
    saved_refs = tuple(
        ref
        for ref in manifest.artifact_refs
        if ref.role == "annual-statement-issuer-classification-v1"
    )
    if len(saved_refs) != len(expected_accessions):
        raise AssertionError(
            "retained classification set differs from available annual statements"
        )

    saved_accessions: set[str] = set()
    replayed: list[dict[str, str]] = []
    content = artifact_content(recordmap, content_root=content_root)
    for ref in saved_refs:
        raw = read_ref(ref, recordmap, content_root)
        saved = classification.IssuerClassificationEvidenceV1.model_validate_json(raw)
        accession = saved.request.accession_number
        if accession in saved_accessions or accession not in expected_accessions:
            raise AssertionError(
                f"unexpected or duplicate classification accession {accession}"
            )
        saved_accessions.add(accession)

        (outcome,) = tuple(
            item
            for item in envelope.projection.source_outcomes
            if item.accession_number == accession
        )
        validation = json.loads(read_ref(outcome.outcome_ref, recordmap, content_root))
        request = validation["request"]
        if saved.status != "matched" or saved.provider_id != "sec-submission-header":
            raise AssertionError(
                f"unexpected saved classification identity for {accession}"
            )
        if (
            request["valuation_timestamp"]
            != saved.request.valuation_at.isoformat().replace("+00:00", "Z")
            or request["cik"] != saved.request.issuer_id
            or request["filing"]["accession_number"] != accession
            or request["filing"]["report_period_end"]
            != str(saved.request.report_period_end)
        ):
            raise AssertionError(
                f"saved classification request binding differs for {accession}"
            )

        captures = TypeAdapter(tuple[SecCapturedSourceEvidenceV1, ...]).validate_json(
            canonical_bytes(validation["captured_sources"])
        )
        with (
            patch.object(scope, "classify_original_jurisdiction", forbidden),
            patch.object(scope, "original_jurisdiction_source", forbidden),
        ):
            actual = scope.reproduce_statement_issuer_classification(
                request=saved.request,
                captured_sources=captures,
                content=content,
            )
        if canonical_bytes(actual) != raw or canonical_bytes(saved) != raw:
            raise AssertionError(
                f"retained classification reproduction differs for {accession}"
            )
        scope.require_statement_issuer_scope(actual)
        replayed.append(
            {
                "accession": accession,
                "artifact_sha256": ref.content_hash,
                "classification_output_digest": actual.output_digest,
                "provider": actual.provider_id,
            }
        )

    if saved_accessions != expected_accessions:
        raise AssertionError("retained classification set is incomplete")
    return sorted(replayed, key=lambda item: item["accession"])


def replay(*, official: bool) -> dict[str, Any]:
    inventory, recordmap = retained_inventory()
    content_root = artifact_content_root()
    certificate, _, policy = policy_inputs(official=official)

    manifests_path = data_release_manifests_path()
    manifests = {
        row[0]: DataReleaseManifestV1.model_validate_json(row[3])
        for line in manifests_path.read_text().splitlines()
        if (row := json.loads(line))
    }
    expected_history = read_json(
        input_path("issue500-v5", "candidate-historical-output.json")
    )
    if (
        expected_history.get("status") != "PASS"
        or len(expected_history.get("cases", [])) != 4
    ):
        raise AssertionError("retained #500 v5 historical baseline is incomplete")
    expected_cases = {case["case"]: case for case in expected_history["cases"]}
    if len(expected_cases) != 4:
        raise AssertionError("retained #500 v5 historical baseline repeats a case")
    expected_inputs = {
        case: {"manifest_digest": value["manifest_digest"]}
        for case, value in expected_cases.items()
    }
    observed_inputs = {
        case["case"]: {"manifest_digest": case["manifest"]}
        for case in inventory["cases"]
    }
    if len(inventory["cases"]) != 4 or len(observed_inputs) != 4:
        raise AssertionError("retained #495 historical case set repeats or omits cases")
    if observed_inputs != expected_inputs:
        raise AssertionError(
            "retained #495 publication set differs from the #500 v5 baseline"
        )

    checked: list[dict[str, Any]] = []
    blocked = (
        (socket.socket, "connect"),
        (mapping, "evaluate_automatic_mapping"),
        (retained, "retained_annual_mapping_policy"),
        (classification, "classify_original_jurisdiction"),
        (scope, "classify_original_jurisdiction"),
        (jurisdiction, "original_jurisdiction_source"),
        (scope, "original_jurisdiction_source"),
        (header.SecSubmissionClassificationProvider, "reproduce_classification"),
        (releases, "reproduce_statement_issuer_classification"),
        (releases, "verify_statement_release_membership"),
        (releases, "_verify_statement_release_membership"),
        (sec, "_open_sec"),
    )

    for case in inventory["cases"]:
        operator_path = Path(case["operator_path"])
        if sha256_file(operator_path) != case["operator_sha256"]:
            raise AssertionError(f"retained operator input changed for {case['case']}")
        expected_result = read_json(operator_path)["response"]["statements"]
        if (
            sha256_digest(expected_result)
            != expected_cases[case["case"]]["expected_result_sha256"]
        ):
            raise AssertionError(
                f"retained operator result differs from #500 v5 for {case['case']}"
            )
        manifest = manifests[case["manifest"]]
        reader = artifact_reader(recordmap, content_root=content_root)

        with ExitStack() as stack:
            for owner, attribute in blocked:
                stack.enter_context(patch.object(owner, attribute, forbidden))
            saved_result = read_published_statement_result(
                manifest,
                artifacts=reader,
                check_deadline=lambda: None,
            )
            if canonical_bytes(saved_result) != canonical_bytes(expected_result):
                raise AssertionError(f"ordinary saved read differs for {case['case']}")
            (release_ref,) = tuple(
                ref
                for ref in manifest.artifact_refs
                if ref.role == releases.STATEMENT_RELEASE_ROLE
            )
            if reader.reads != [release_ref.artifact_id]:
                raise AssertionError(
                    f"ordinary read touched unexpected artifacts for {case['case']}"
                )

        envelope = read_statement_release(
            manifest,
            artifacts=artifact_reader(recordmap, content_root=content_root),
            retained_mapping=policy,
            source_revision=certificate.source_revision,
        )
        if canonical_bytes(envelope.statements) != canonical_bytes(expected_result):
            raise AssertionError(
                f"historical envelope reproduction differs for {case['case']}"
            )
        checked.append(
            {
                "case": case["case"],
                "manifest_digest": manifest.manifest_digest,
                "statement_id": saved_result.statement_id,
                "expected_result_sha256": sha256_digest(expected_result),
                "saved_result_sha256": sha256_digest(saved_result),
                "envelope_result_sha256": sha256_digest(envelope.statements),
                "release_envelope_content_sha256": release_ref.content_hash,
                "ordinary_saved_artifact_reads": reader.reads,
                "v1_classifications": replay_v1_classifications(
                    manifest, envelope, recordmap, content_root
                ),
            }
        )

    policy.finish()
    classification_count = sum(len(case["v1_classifications"]) for case in checked)
    if len(checked) != 4 or classification_count != 20:
        raise AssertionError(
            {
                "historical_publications": len(checked),
                "v1_classifications": classification_count,
            }
        )

    result = {
        "retained_reprojection": "deployment_loader"
        if official
        else "candidate_execution_source_snapshot",
        "status": "PASS",
        "cases": checked,
        "ordinary_saved_read": True,
        "network_parser_current_policy_forbidden": True,
        "full_release_membership_forbidden": True,
        "current_live_authorization": False,
    }
    write_once(
        output_dir(official=official) / "historical-output.json",
        canonical_bytes(result),
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official", action="store_true")
    arguments = parser.parse_args()
    result = replay(official=arguments.official)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
