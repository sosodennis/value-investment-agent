"""Replay retained Q3 debt evidence through the public Service route."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import importlib.util
import json
import os
import sys
import uuid
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
)
from fundamental_service.parser_action_identity import ParserBuildChecks
from fundamental_service.quarterly_accounting_contracts import (
    QuarterlyCurrentDebtMappingDecisionV1,
)
from fundamental_service.quarterly_mapping import (
    QuarterlyCurrentDebtMappingPreparationRequestV1,
)
from fundamental_service.serialization import canonical_bytes
from fundamental_service.content_publication import (
    configured_content_publication_access,
)


HELPER_PATH = Path("/q3-share-cash-owner-probes-v47.py")
OUTPUT_ROOT = Path("/evidence/q3-current-debt-public-route")
CUTOFF_AT = "2026-12-26T08:30:40.918930+00:00"


def load_helper(source_revision: str):
    os.environ["CVR_Q3_SOURCE_REVISION"] = source_revision
    spec = importlib.util.spec_from_file_location(
        "q3_share_cash_owner_helpers", HELPER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("retained Q3 parser helper is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, value: object) -> str:
    payload = canonical_bytes(value)
    if path.exists():
        if path.read_bytes() != payload:
            raise RuntimeError(f"refusing to replace retained evidence: {path}")
    else:
        path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


async def read_audits(database_url: str, correlation_ids: tuple[str, ...]):
    engine = create_async_engine(database_url, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT correlation_id, outcome, source_hashes "
                    "FROM fundamental.source_acquisition_audits "
                    "WHERE correlation_id = ANY(:correlation_ids) "
                    "ORDER BY correlation_id"
                ),
                {"correlation_ids": list(correlation_ids)},
            )
            return [dict(row._mapping) for row in result]
    finally:
        await engine.dispose()


def main(source_revision: str) -> int:
    helper = load_helper(source_revision)
    run_root = OUTPUT_ROOT / f"run-{uuid.uuid4().hex}"
    run_root.mkdir(parents=True, exist_ok=False)
    database_url = os.environ["FUNDAMENTAL_SERVICE_DATABASE_URL"]
    data_root = Path(os.environ["FUNDAMENTAL_SERVICE_DATA_ROOT"])
    metadata = PostgresMetadataStore(database_url, auto_migrate=False)
    metadata.start()
    content = PostgresContentStore(
        data_root / "content",
        metadata,
        publication_access=configured_content_publication_access(),
    )
    artifacts = PostgresArtifactStore(metadata, content)
    seeded_receipts, seeded_content = helper.seed_retained_source_receipts(
        artifacts, content
    )
    build = ParserBuildChecks().current()
    preparation_request = helper.SecParserPreparationRequestV1(
        cik="0000019871",
        cutoff_at=helper.CUTOFF,
        filing=helper.SecFilingSelectorV1(
            accession_number=helper.ACCESSION,
            forms=("10-Q",),
        ),
        source_selection_policy="sec-pit-v1",
        legal_use_profile="sec-public-us-v1",
        parser_version="2.47.4",
        validation_profile_id="sec-efm-us-dqc-v31.0.3",
        taxonomy_manifest_id=os.environ["FUNDAMENTAL_SEC_TAXONOMY_MANIFEST_ID"],
        taxonomy_version=os.environ["FUNDAMENTAL_SEC_TAXONOMY_VERSION"],
        policy_version="sec-public-pit-v1",
        parser_action_delivery=helper.ParserActionDeliveryRequestV1(
            delivery_revision=source_revision,
            expected_build=build,
        ),
    )
    preparation_payload = preparation_request.model_dump(mode="json")
    write_json(run_root / "parser-preparation-request.json", preparation_payload)
    preparation_status, preparation_body = helper.post_internal_json(
        "/v1/data/parser-preparations",
        preparation_payload,
        correlation_id=helper.PARSER_PREPARATION_CORRELATION_ID,
    )
    if preparation_status != 200:
        try:
            response_value = json.loads(preparation_body)
        except json.JSONDecodeError:
            response_value = {
                "body_base64": base64.b64encode(preparation_body).decode("ascii")
            }
        write_json(
            run_root / "parser-preparation-refusal.json",
            {
                "protocol": "issue500-q3-current-debt-parser-attempt-v1",
                "http_status": preparation_status,
                "request_sha256": hashlib.sha256(
                    canonical_bytes(preparation_payload)
                ).hexdigest(),
                "response_sha256": hashlib.sha256(preparation_body).hexdigest(),
                "response": response_value,
            },
        )
        raise RuntimeError(
            f"parser preparation returned HTTP {preparation_status}: "
            f"{preparation_body.decode('utf-8', errors='replace')}"
        )
    preparation_sha256 = write_json(
        run_root / "parser-preparation-response.json",
        json.loads(preparation_body),
    )
    prepared = helper.SecParserPreparationResponseV1.model_validate_json(
        json.dumps(json.loads(preparation_body)["result"])
    )
    if (
        prepared.accession_number != "0000019871-26-000025"
        or prepared.integrity_evidence.raw_content_hash
        != "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
        or prepared.integrity_evidence.network_attempt_count != 0
    ):
        raise RuntimeError("parser preparation did not retain the expected Q3 source")
    package = helper.parser_package(
        prepared,
        artifacts=artifacts,
        current_build=build,
    )
    mapping_request = QuarterlyCurrentDebtMappingPreparationRequestV1(
        source_revision=source_revision,
        evaluator_id="quarterly-current-debt-owner-v1",
        cutoff_at=prepared.cutoff_at,
        expected_build=build,
        expected_validation_profile_digest=prepared.validation_profile_digest,
        current=package,
    )
    mapping_payload = mapping_request.model_dump(mode="json")
    write_json(run_root / "current-debt-mapping-request.json", mapping_payload)
    mapping_correlation_id = (
        f"issue500-q3-current-debt-{source_revision[:12]}-{uuid.uuid4().hex}"
    )
    mapping_status, mapping_body = helper.post_internal_json(
        "/v1/data/quarterly-mappings",
        mapping_payload,
        correlation_id=mapping_correlation_id,
    )
    if mapping_status != 200:
        try:
            response_value = json.loads(mapping_body)
        except json.JSONDecodeError:
            response_value = {
                "body_base64": base64.b64encode(mapping_body).decode("ascii")
            }
        write_json(
            run_root / "current-debt-mapping-refusal.json",
            {
                "protocol": "issue500-q3-current-debt-mapping-attempt-v1",
                "http_status": mapping_status,
                "request_sha256": hashlib.sha256(
                    canonical_bytes(mapping_payload)
                ).hexdigest(),
                "response_sha256": hashlib.sha256(mapping_body).hexdigest(),
                "response": response_value,
            },
        )
        raise RuntimeError(
            f"quarterly current-debt route returned HTTP {mapping_status}: "
            f"{mapping_body.decode('utf-8', errors='replace')}"
        )
    decision = QuarterlyCurrentDebtMappingDecisionV1.model_validate_json(
        json.dumps(json.loads(mapping_body)["result"])
    )
    if decision.status != "approved" or decision.mapping is None:
        raise RuntimeError(
            "quarterly current-debt route abstained: "
            + ", ".join(decision.reason_codes)
        )
    if len(decision.source_evidence) != 1:
        raise RuntimeError("current-debt decision admitted unexpected prior evidence")
    classification = (
        decision.mapping.accounting_rules.periods[0]
        .components[0]
        .current_debt_classification
    )
    if (
        classification is None
        or classification.prior_instrument is not None
        or classification.selected_value != "1500000"
        or classification.measurement_period_end.isoformat() != "2026-09-30"
        or not any(
            passage.reason_code == "prior_facility_paid_off_before_current_measurement"
            for passage in classification.narrative_passages
        )
    ):
        raise RuntimeError("approved debt decision differs from Q3 source evidence")

    record = artifacts.get(decision.artifact_id)
    stored_bytes = artifacts.read(decision.artifact_id)
    if (
        record.status != "valid"
        or record.retention != "evidence"
        or hashlib.sha256(stored_bytes).hexdigest() != record.content_hash
        or stored_bytes != canonical_bytes(decision)
    ):
        raise RuntimeError("persisted current-debt decision failed read-back")

    correlation_ids = (
        helper.PARSER_PREPARATION_CORRELATION_ID,
        mapping_correlation_id,
    )
    audits = asyncio.run(read_audits(database_url, correlation_ids))
    outcomes = {row["correlation_id"]: row["outcome"] for row in audits}
    if outcomes.get(mapping_correlation_id) != "quarterly-mapping-approved":
        raise RuntimeError("current-debt source audit did not record approval")

    closure_ids = tuple(
        sorted(
            {ref.receipt_ref.artifact_id for ref in package.source_receipt_refs}
            | {ref.artifact_id for ref in package.parser_action_refs}
            | {decision.artifact_id}
        )
    )
    closure_entries = []
    for artifact_id in closure_ids:
        artifact_record = artifacts.get(artifact_id)
        body = artifacts.read(artifact_id)
        body_digest = hashlib.sha256(body).hexdigest()
        if body_digest != artifact_record.content_hash:
            raise RuntimeError(f"retained artifact changed: {artifact_id}")
        closure_entries.append(
            {
                "artifact_id": artifact_id,
                "content_hash": body_digest,
                "byte_length": len(body),
                "record": artifact_record.model_dump(mode="json"),
                "body_base64": base64.b64encode(body).decode("ascii"),
            }
        )
    closure = {
        "protocol": "issue500-q3-current-debt-artifact-closure-v1",
        "artifacts": closure_entries,
    }
    closure_sha256 = write_json(
        run_root / "artifact-closure.json",
        closure,
    )
    mapping_response_sha256 = write_json(
        run_root / "current-debt-mapping-response.json",
        json.loads(mapping_body),
    )
    summary = {
        "protocol": "issue500-q3-current-debt-public-route-v1",
        "source_revision": source_revision,
        "cutoff_at": prepared.cutoff_at,
        "accession_number": prepared.accession_number,
        "raw_content_hash": prepared.integrity_evidence.raw_content_hash,
        "parser_input_hash": package.parser_input_hash,
        "parser_report_artifact_hash": package.parser_report_artifact_hash,
        "parser_fact_digest": package.parser_fact_digest,
        "parser_build": build.model_dump(mode="json"),
        "network_attempt_count": prepared.integrity_evidence.network_attempt_count,
        "seeded_receipts": seeded_receipts,
        "seeded_source_contents": seeded_content,
        "mapping_status": decision.status,
        "mapping_artifact_id": decision.artifact_id,
        "mapping_artifact_content_hash": record.content_hash,
        "parser_preparation_response_sha256": preparation_sha256,
        "mapping_response_sha256": mapping_response_sha256,
        "selected_value": classification.selected_value,
        "selected_unit": classification.selected_unit,
        "period_end": classification.measurement_period_end,
        "prior_parser_package_count": 0,
        "persisted_artifact_status": record.status,
        "audit_outcomes": outcomes,
        "closure_artifact_count": len(closure_entries),
        "closure_sha256": closure_sha256,
        "run_root": str(run_root),
    }
    summary_sha256 = write_json(
        run_root / "summary.json",
        summary,
    )
    print(
        json.dumps(
            {**summary, "summary_sha256": summary_sha256},
            default=lambda value: (
                value.isoformat() if hasattr(value, "isoformat") else str(value)
            ),
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: run-q3-current-debt-owner.py SOURCE_REVISION")
    raise SystemExit(main(sys.argv[1]))
