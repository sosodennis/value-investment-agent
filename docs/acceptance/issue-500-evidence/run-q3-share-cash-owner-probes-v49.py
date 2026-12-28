"""Replay retained CVR Q3 evidence and verify the 9/30 share owner decision."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import text

from shared.internal_services import InternalPrincipal, build_internal_context

from fundamental_service.arelle_parser import fact_semantic_digest
from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.contracts import (
    SecFilingSelectorV1,
    SecParserPreparationRequestV1,
    SecParserPreparationResponseV1,
)
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
)
from fundamental_service.parser_action_contracts import (
    ParserActionDeliveryRequestV1,
    ParserActionDeliveryV2,
    ParserActionResultV2,
    ParserActionUseV2,
)
from fundamental_service.parser_action_evidence import read_parser_action_result
from fundamental_service.parser_action_identity import ParserBuildChecks
from fundamental_service.q3_cash_mapping import QuarterlyCashMappingDecisionV1
from fundamental_service.q3_common_stock_mapping import (
    QuarterlyCommonSharesMappingDecisionV1,
)
from fundamental_service.q3_preferred_stock_mapping import (
    QuarterlyPreferredStockMappingDecisionV1,
)
from fundamental_service.q3_lease_mapping import (
    QuarterlyOperatingLeaseMappingDecisionV1,
)
from fundamental_service.q3_held_for_sale_mapping import (
    QuarterlyHeldForSaleAssetMappingDecisionV1,
)
from fundamental_service.quarterly_mapping import (
    QuarterlyCashMappingPreparationRequestV1,
    QuarterlyCommonSharesMappingPreparationRequestV1,
    QuarterlyHeldForSaleAssetMappingPreparationRequestV1,
    QuarterlyPreferredStockMappingPreparationRequestV1,
    QuarterlyOperatingLeaseMappingPreparationRequestV1,
    QuarterlyParserEvidencePackageV1,
    QuarterlySourceReceiptRefV1,
)
from fundamental_service.sec_capture import SecResponseReceiptV1
from fundamental_service.serialization import canonical_bytes, sha256_digest

ACCESSION = "0000019871-26-000025"
CUTOFF = datetime.fromisoformat("2026-12-26T08:30:40.918930+00:00")
SOURCE_REVISION = os.environ["CVR_Q3_SOURCE_REVISION"]
EVIDENCE_ROOT = Path("/q3-evidence")
FUNDAMENTAL_PACKAGE_ROOT = (
    Path(__import__("fundamental_service").__file__).resolve().parent
)
SOURCE_FILE_PATHS = (
    "accounting_roles.py",
    "app.py",
    "lease_liability_mapping.py",
    "q3_cash_mapping.py",
    "q3_common_stock_mapping.py",
    "q3_preferred_stock_mapping.py",
    "quarterly_mapping.py",
    "source_acquisition.py",
    "q3_lease_mapping.py",
    "q3_held_for_sale_mapping.py",
)
PROBE_RUN_ID = uuid.uuid4().hex
PREFERRED_STOCK_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-preferred-stock"
)
PARSER_PREPARATION_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-parser-preparation"
)
CASH_MAPPING_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-cash-mapping"
)
COMMON_SHARES_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-common-shares"
)
OPERATING_LEASES_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-operating-leases"
)
HELD_FOR_SALE_CORRELATION_ID = (
    f"issue500-q3-share-cash-{SOURCE_REVISION[:12]}-{PROBE_RUN_ID}-held-for-sale"
)

RECEIPT_IDS = {
    "sec-filing-index": (
        "sec-response:087261c734a38bdc658c915216fca3d9fd53a6909bbb135dc9a555f6cf4e16da"
    ),
    "sec-filing-submission": (
        "sec-response:84402acc3c6d11f2bbb35c11faf8779c65a35ea357c49fccb0ccca778aeb28a7"
    ),
    "sec-filing": (
        "sec-response:35f064ed886040a23ea9ac0f4bbf19c053d59a908840a3dafc1daaa4824da856"
    ),
    "sec-filing-archive": (
        "sec-response:ba4042706e9c15b7a90ae6b393414c2480a989176b2955cddc8560054ee80d2c"
    ),
}


def seed_retained_source_receipts(
    artifacts: PostgresArtifactStore,
    content: PostgresContentStore,
) -> tuple[int, int]:
    artifact_root = EVIDENCE_ROOT / "artifacts"
    content_root = EVIDENCE_ROOT / "content"
    rows = tuple(
        json.loads(line)
        for line in (artifact_root / ".artifact-records.jsonl").read_text().splitlines()
        if line.strip()
    )
    receipt_count = 0
    source_content_count = 0
    seen_content: set[tuple[str, str]] = set()
    for row in rows:
        artifact_id = row["artifact_id"]
        if not artifact_id.startswith(("sec-response:", "sec-archived-response:")):
            continue
        media_key = hashlib.sha256(row["media_type"].encode()).hexdigest()[:16]
        artifact_path = artifact_root / f"{row['content_hash']}.{media_key}.artifact"
        receipt_bytes = artifact_path.read_bytes()
        if hashlib.sha256(receipt_bytes).hexdigest() != row["content_hash"]:
            raise RuntimeError(f"retained receipt hash mismatch: {artifact_id}")
        receipt = json.loads(receipt_bytes)
        scope = receipt.get("scope", {})
        if (
            receipt.get("accession_number") != ACCESSION
            and scope.get("accession_number") != ACCESSION
        ):
            continue
        source_hash = receipt["content_hash"]
        suffix = ".json" if receipt["media_type"] == "application/json" else ".bin"
        source_path = content_root / source_hash[:2] / f"{source_hash}{suffix}"
        source_bytes = source_path.read_bytes()
        if (
            len(source_bytes) != receipt["received_size"]
            or hashlib.sha256(source_bytes).hexdigest() != source_hash
        ):
            raise RuntimeError(f"retained source hash mismatch: {artifact_id}")
        if (source_hash, receipt["media_type"]) not in seen_content:
            if (
                content.put(source_bytes, media_type=receipt["media_type"])
                != source_hash
            ):
                raise RuntimeError(f"service source identity changed: {artifact_id}")
            seen_content.add((source_hash, receipt["media_type"]))
            source_content_count += 1
        artifacts.put_bytes_with_receipt(
            artifact_id,
            receipt_bytes,
            tuple(row["dependency_hashes"]),
            media_type=row["media_type"],
            retention=row["retention"],
        )
        receipt_count += 1
    return receipt_count, source_content_count


def post_internal_json(
    path: str,
    payload: dict[str, object],
    *,
    correlation_id: str,
) -> tuple[int, bytes]:
    organization_id = (
        os.environ["FUNDAMENTAL_SERVICE_INGESTION_ORGANIZATIONS"].split(",")[0].strip()
    )
    token = os.environ["FUNDAMENTAL_SERVICE_TOKEN"]
    context = build_internal_context(
        principal=InternalPrincipal(
            subject_id="codex-issue500-q3-owner-acceptance",
            organization_id=organization_id,
            membership_id="issue500-q3-owner-acceptance",
        ),
        correlation_id=correlation_id,
        deadline_at=datetime.now(UTC) + timedelta(seconds=240),
        audience="fundamental-service",
        signing_key=token,
    )
    request_body = canonical_bytes(
        {"context": context.model_dump(mode="json"), "input": payload}
    )
    request = urllib.request.Request(
        f"http://127.0.0.1:8080{path}",
        data=request_body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Organization-ID": organization_id,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=260) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def parser_package(
    prepared: SecParserPreparationResponseV1,
    *,
    artifacts: PostgresArtifactStore,
    current_build,
) -> QuarterlyParserEvidencePackageV1:
    normalized_actions = []
    for ref in prepared.parser_action_refs:
        if ref.role != "sec-parser-action-result-v2":
            continue
        report, result, _ = read_parser_action_result(
            ref.artifact_id,
            artifacts=artifacts,
        )
        if (
            isinstance(result, ParserActionResultV2)
            and result.request.representation == "normalized"
        ):
            normalized_actions.append((ref, report, result))
    if len(normalized_actions) != 1:
        raise RuntimeError("parser preparation did not return one normalized action")
    result_ref, report, result = normalized_actions[0]
    delivery_pairs = tuple(
        (
            ref,
            ParserActionDeliveryV2.model_validate_json(artifacts.read(ref.artifact_id)),
        )
        for ref in prepared.parser_action_refs
        if ref.role == "sec-parser-action-delivery-v2"
    )
    delivery_ref, delivery = next(
        (
            pair
            for pair in delivery_pairs
            if pair[1].action_key == result.request.digest
            and pair[1].result_artifact_id == result.artifact_id
        )
    )
    report_ref = next(
        ref
        for ref in prepared.parser_action_refs
        if ref.role == "sec-parser-action-report-v1"
        and ref.content_hash == result.report_content_hash
    )
    binding_digest = __import__(
        "fundamental_service.serialization",
        fromlist=["sha256_digest"],
    ).sha256_digest(delivery)
    use_ref = next(
        ref
        for ref in prepared.parser_action_refs
        if ref.role == "sec-parser-action-use-v2"
        and (
            use := ParserActionUseV2.model_validate_json(
                artifacts.read(ref.artifact_id)
            )
        ).action_key
        == result.request.digest
        and use.result_artifact_id == result.artifact_id
        and use.delivery_binding_digest == binding_digest
    )
    parser_refs = (delivery_ref, report_ref, result_ref, use_ref)
    source_evidence = {item.source_id: item for item in prepared.source_evidence}
    source_refs = []
    receipts = {}
    for source_id, artifact_id in RECEIPT_IDS.items():
        record = artifacts.get(artifact_id)
        receipt = SecResponseReceiptV1.model_validate_json(artifacts.read(artifact_id))
        evidence = source_evidence[source_id]
        if receipt.content_hash != evidence.content_hash:
            raise RuntimeError(f"parser preparation source changed: {source_id}")
        receipts[source_id] = receipt
        source_refs.append(
            QuarterlySourceReceiptRefV1(
                source_id=source_id,
                receipt_ref=ArtifactRefV1(
                    artifact_id=artifact_id,
                    content_hash=record.content_hash,
                    media_type=record.media_type,
                    role="sec-response-receipt-v1",
                ),
                source_content_hash=receipt.content_hash,
            )
        )
    archive_ref = next(
        ref.receipt_ref for ref in source_refs if ref.source_id == "sec-filing-archive"
    )
    source_refs.append(
        QuarterlySourceReceiptRefV1(
            source_id="sec-taxonomy",
            receipt_ref=archive_ref,
            source_content_hash=source_evidence["sec-taxonomy"].content_hash,
            member_name="cvr-20260930.xsd",
        )
    )
    package = QuarterlyParserEvidencePackageV1(
        cik=prepared.cik,
        accession_number=prepared.accession_number,
        form=prepared.form,
        primary_document=prepared.primary_document,
        period_end=date(2026, 9, 30),
        accepted_at=prepared.accepted_at,
        available_at=prepared.accepted_at,
        captured_at=receipts["sec-filing-submission"].captured_at,
        cutoff_at=prepared.cutoff_at,
        source_profile="sec-pit-v1",
        raw_content_hash=prepared.integrity_evidence.raw_content_hash,
        parser_input_hash=result.request.source_content_hash,
        parser_report_artifact_hash=result.report_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        parser_version=prepared.parser_version,
        validation_profile_digest=prepared.validation_profile_digest,
        parser_build=current_build,
        source_receipt_refs=tuple(source_refs),
        parser_action_refs=parser_refs,
    )
    return package


def share_fact_value(report, concept: str, expected_digest: str) -> Decimal:
    observations = {
        sha256_digest(fact): Decimal(fact.value)
        for fact in report.facts
        if fact.concept == concept
        and fact.instant == date(2026, 9, 30)
        and fact.unit == "xbrli:shares"
        and not fact.dimensions
    }
    if tuple(sorted(observations)) != (expected_digest,):
        raise RuntimeError(f"unexpected retained share facts for {concept}")
    return observations[expected_digest]


async def audit_rows(
    metadata, correlation_ids: tuple[str, ...]
) -> list[dict[str, object]]:
    async with metadata._runner._engine.connect() as connection:
        result = await connection.execute(
            text(
                "SELECT correlation_id, outcome, source_hashes "
                "FROM fundamental.source_acquisition_audits "
                "WHERE correlation_id = ANY(:correlation_ids) ORDER BY correlation_id"
            ),
            {"correlation_ids": list(correlation_ids)},
        )
        return [dict(row) for row in result.mappings().all()]


def export_artifact_closure(
    artifacts: PostgresArtifactStore,
    artifact_ids: tuple[str, ...],
) -> tuple[str, str, int]:
    entries = []
    for artifact_id in sorted(set(artifact_ids)):
        record = artifacts.get(artifact_id)
        body = artifacts.read(artifact_id)
        body_hash = hashlib.sha256(body).hexdigest()
        if body_hash != record.content_hash or record.status != "valid":
            raise RuntimeError(f"artifact closure verification failed: {artifact_id}")
        entries.append(
            {
                "body_base64": base64.b64encode(body).decode("ascii"),
                "body_sha256": body_hash,
                "byte_length": len(body),
                "record": record.model_dump(mode="json"),
            }
        )
    closure = {
        "artifacts": entries,
        "protocol": "issue500-q3-share-cash-owner-closure-export-v2",
    }
    closure_bytes = canonical_bytes(closure)
    closure_path = Path("/tmp/issue500-q3-share-cash-owner-artifact-closure.json")
    closure_path.write_bytes(closure_bytes)
    return (
        str(closure_path),
        hashlib.sha256(closure_bytes).hexdigest(),
        len(entries),
    )


def main() -> int:
    database_url = os.environ["FUNDAMENTAL_SERVICE_DATABASE_URL"]
    data_root = Path(os.environ["FUNDAMENTAL_SERVICE_DATA_ROOT"])
    metadata = PostgresMetadataStore(database_url, auto_migrate=False)
    metadata.start()
    try:
        content = PostgresContentStore(
            data_root / "content",
            metadata,
            publication_access=configured_content_publication_access(),
        )
        artifacts = PostgresArtifactStore(metadata, content)
        receipt_count, source_content_count = seed_retained_source_receipts(
            artifacts,
            content,
        )
        build = ParserBuildChecks().current()
        source_file_hashes = {
            name: hashlib.sha256(
                (FUNDAMENTAL_PACKAGE_ROOT / name).read_bytes()
            ).hexdigest()
            for name in SOURCE_FILE_PATHS
        }
        preparation_request = SecParserPreparationRequestV1(
            cik="0000019871",
            cutoff_at=CUTOFF,
            filing=SecFilingSelectorV1(
                accession_number=ACCESSION,
                forms=("10-Q",),
            ),
            source_selection_policy="sec-pit-v1",
            legal_use_profile="sec-public-us-v1",
            parser_version="2.47.4",
            validation_profile_id="sec-efm-us-dqc-v31.0.3",
            taxonomy_manifest_id=os.environ["FUNDAMENTAL_SEC_TAXONOMY_MANIFEST_ID"],
            taxonomy_version=os.environ["FUNDAMENTAL_SEC_TAXONOMY_VERSION"],
            policy_version="sec-public-pit-v1",
            parser_action_delivery=ParserActionDeliveryRequestV1(
                delivery_revision=SOURCE_REVISION,
                expected_build=build,
            ),
        )
        prep_status, prep_body = post_internal_json(
            "/v1/data/parser-preparations",
            preparation_request.model_dump(mode="json"),
            correlation_id=PARSER_PREPARATION_CORRELATION_ID,
        )
        if prep_status != 200:
            raise RuntimeError(
                f"parser preparation returned HTTP {prep_status}: "
                f"{prep_body.decode('utf-8', errors='replace')}"
            )
        prepared = SecParserPreparationResponseV1.model_validate_json(
            json.dumps(json.loads(prep_body)["result"])
        )
        package = parser_package(prepared, artifacts=artifacts, current_build=build)
        normalized_result_ref = next(
            item
            for item in package.parser_action_refs
            if item.role == "sec-parser-action-result-v2"
        )
        parser_report, _, _ = read_parser_action_result(
            normalized_result_ref.artifact_id,
            artifacts=artifacts,
        )
        cash_request = QuarterlyCashMappingPreparationRequestV1(
            source_revision=SOURCE_REVISION,
            evaluator_id="quarterly-cash-owner-v1",
            cutoff_at=CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        share_request = QuarterlyCommonSharesMappingPreparationRequestV1(
            source_revision=SOURCE_REVISION,
            evaluator_id="quarterly-common-stock-owner-v1",
            expected_security_id="CVR",
            cutoff_at=CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        lease_request = QuarterlyOperatingLeaseMappingPreparationRequestV1(
            source_revision=SOURCE_REVISION,
            evaluator_id="quarterly-operating-lease-owner-v1",
            cutoff_at=CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        preferred_stock_request = QuarterlyPreferredStockMappingPreparationRequestV1(
            source_revision=SOURCE_REVISION,
            evaluator_id="quarterly-preferred-stock-owner-v1",
            cutoff_at=CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        held_for_sale_request = QuarterlyHeldForSaleAssetMappingPreparationRequestV1(
            source_revision=SOURCE_REVISION,
            evaluator_id="quarterly-held-for-sale-owner-v1",
            cutoff_at=CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        cash_status, cash_body = post_internal_json(
            "/v1/data/quarterly-cash-mappings",
            cash_request.model_dump(mode="json"),
            correlation_id=CASH_MAPPING_CORRELATION_ID,
        )
        share_status, share_body = post_internal_json(
            "/v1/data/quarterly-common-share-mappings",
            share_request.model_dump(mode="json"),
            correlation_id=COMMON_SHARES_CORRELATION_ID,
        )
        lease_status, lease_body = post_internal_json(
            "/v1/data/quarterly-operating-lease-mappings",
            lease_request.model_dump(mode="json"),
            correlation_id=OPERATING_LEASES_CORRELATION_ID,
        )
        preferred_stock_status, preferred_stock_body = post_internal_json(
            "/v1/data/quarterly-preferred-stock-mappings",
            preferred_stock_request.model_dump(mode="json"),
            correlation_id=PREFERRED_STOCK_CORRELATION_ID,
        )
        held_for_sale_status, held_for_sale_body = post_internal_json(
            "/v1/data/quarterly-held-for-sale-asset-mappings",
            held_for_sale_request.model_dump(mode="json"),
            correlation_id=HELD_FOR_SALE_CORRELATION_ID,
        )
        if (
            cash_status != 200
            or share_status != 200
            or lease_status != 200
            or preferred_stock_status != 200
            or held_for_sale_status != 200
        ):
            raise RuntimeError(
                "owner route returned "
                "cash="
                f"{cash_status}, shares={share_status}, leases={lease_status}, "
                f"preferred_stock={preferred_stock_status}, held_for_sale={held_for_sale_status}"
            )
        cash = QuarterlyCashMappingDecisionV1.model_validate_json(
            json.dumps(json.loads(cash_body)["result"])
        )
        shares = QuarterlyCommonSharesMappingDecisionV1.model_validate_json(
            json.dumps(json.loads(share_body)["result"])
        )
        issued_shares = share_fact_value(
            parser_report,
            "us-gaap:CommonStockSharesIssued",
            "e291ce7b03a55b0e608b95a9f188bcfb49e28d22bdf5147e29be3156d66ddea7",
        )
        treasury_shares = share_fact_value(
            parser_report,
            "us-gaap:TreasuryStockCommonShares",
            "e09b0a5339d18599d7996db15e0bdbbbf5f520929c573cf9e489712c33ccac53",
        )
        outstanding_shares = share_fact_value(
            parser_report,
            "us-gaap:CommonStockSharesOutstanding",
            "ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e",
        )
        share_reconciliation_matches = (
            issued_shares == Decimal(1138096)
            and treasury_shares == Decimal(171964)
            and outstanding_shares == Decimal(966132)
            and issued_shares - treasury_shares == outstanding_shares
        )
        leases = QuarterlyOperatingLeaseMappingDecisionV1.model_validate_json(
            json.dumps(json.loads(lease_body)["result"])
        )
        preferred_stock = QuarterlyPreferredStockMappingDecisionV1.model_validate_json(
            json.dumps(json.loads(preferred_stock_body)["result"])
        )
        held_for_sale = QuarterlyHeldForSaleAssetMappingDecisionV1.model_validate_json(
            json.dumps(json.loads(held_for_sale_body)["result"])
        )
        cash_matches_expected = cash.status == "approved" and cash.value == 633933
        shares_match_expected = (
            shares.status == "approved"
            and shares.value == 966132
            and shares.instant == date(2026, 9, 30)
            and shares.security_id == "CVR"
            and shares.eligible_observation_digests
            == ("ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e",)
        )
        leases_match_expected = (
            leases.status == "approved"
            and leases.current_value == 106158
            and leases.noncurrent_value == 262787
            and leases.total_value == 368945
            and leases.current_value + leases.noncurrent_value == leases.total_value
            and leases.instant == date(2026, 9, 30)
            and leases.unit == "iso4217:USD"
            and leases.working_capital_overlap_evidence is not None
            and leases.working_capital_overlap_evidence.current_value == 106158
            and leases.working_capital_overlap_evidence.gross_current_liabilities_value
            == 5085246
            and leases.working_capital_overlap_evidence.current_row_index
            < leases.working_capital_overlap_evidence.gross_current_liabilities_row_index
        )
        preferred_stock_matches_expected = (
            preferred_stock.status == "approved"
            and preferred_stock.value == 0
            and preferred_stock.unit == "xbrli:shares"
            and preferred_stock.instant == date(2026, 9, 30)
            and preferred_stock.perimeter_status == "none_outstanding_witness"
        )
        held_for_sale_matches_expected = (
            held_for_sale.status == "approved"
            and held_for_sale.value == 179254
            and held_for_sale.unit == "iso4217:USD"
            and held_for_sale.instant == date(2026, 9, 30)
            and held_for_sale.perimeter_status == "single_observed_asset"
            and held_for_sale.row_evidence is not None
            and held_for_sale.row_evidence.parent_value == 12982607
            and held_for_sale.row_evidence.table_index == 5
            and held_for_sale.row_evidence.row_index == 8
            and held_for_sale.row_evidence.parent_row_index == 11
            and held_for_sale.row_evidence.segment_values
            == {"cvr:AssemblyEquipmentMember": 0, "cvr:FastenerMember": 179254}
        )
        persisted = []
        for decision in (cash, shares, leases, preferred_stock, held_for_sale):
            record = artifacts.get(decision.artifact_id)
            body = artifacts.read(decision.artifact_id)
            if hashlib.sha256(body).hexdigest() != record.content_hash:
                raise RuntimeError(
                    f"persisted decision hash mismatch: {decision.artifact_id}"
                )
            if body != canonical_bytes(decision):
                raise RuntimeError(
                    f"persisted decision bytes differ: {decision.artifact_id}"
                )
            persisted.append(
                {
                    "artifact_id": decision.artifact_id,
                    "content_hash": record.content_hash,
                }
            )
        correlations = (
            CASH_MAPPING_CORRELATION_ID,
            COMMON_SHARES_CORRELATION_ID,
            OPERATING_LEASES_CORRELATION_ID,
            HELD_FOR_SALE_CORRELATION_ID,
            PREFERRED_STOCK_CORRELATION_ID,
        )
        audits = metadata._runner.run(audit_rows(metadata, correlations))
        audits_by_correlation = {audit["correlation_id"]: audit for audit in audits}
        audit_expectations = (
            (
                CASH_MAPPING_CORRELATION_ID,
                "quarterly-cash-mapping-approved",
                cash.evidence_refs,
            ),
            (
                COMMON_SHARES_CORRELATION_ID,
                "quarterly-common-share-mapping-approved",
                shares.evidence_refs,
            ),
            (
                OPERATING_LEASES_CORRELATION_ID,
                "quarterly-operating-lease-mapping-approved",
                leases.evidence_refs,
            ),
            (
                HELD_FOR_SALE_CORRELATION_ID,
                "quarterly-held-for-sale-mapping-approved",
                held_for_sale.evidence_refs,
            ),
            (
                PREFERRED_STOCK_CORRELATION_ID,
                "quarterly-preferred-stock-mapping-approved",
                preferred_stock.evidence_refs,
            ),
        )
        audits_match_expected = len(audits) == len(audit_expectations) and all(
            audits_by_correlation.get(correlation_id, {}).get("outcome") == outcome
            and tuple(
                sorted(set(audits_by_correlation[correlation_id]["source_hashes"]))
            )
            == expected_hashes
            for correlation_id, outcome, expected_hashes in audit_expectations
        )
        artifact_ids = tuple(
            sorted(
                set(RECEIPT_IDS.values())
                | {item.artifact_id for item in prepared.parser_action_refs}
                | {
                    cash.artifact_id,
                    shares.artifact_id,
                    leases.artifact_id,
                    held_for_sale.artifact_id,
                    preferred_stock.artifact_id,
                }
            )
        )
        closure_path, closure_digest, closure_artifact_count = export_artifact_closure(
            artifacts, artifact_ids
        )
        output = {
            "source_revision": SOURCE_REVISION,
            "source_file_hashes": source_file_hashes,
            "probe_run_id": PROBE_RUN_ID,
            "positive_owner_results_match": cash_matches_expected
            and shares_match_expected
            and share_reconciliation_matches
            and leases_match_expected
            and preferred_stock_matches_expected
            and held_for_sale_matches_expected,
            "share_reconciliation": {
                "measurement_date": "2026-09-30",
                "unit": "xbrli:shares",
                "issued": str(issued_shares),
                "treasury": str(treasury_shares),
                "outstanding": str(outstanding_shares),
                "eligible_observation_digests": list(
                    shares.eligible_observation_digests
                ),
                "reconciliation_matches": share_reconciliation_matches,
            },
            "audit_rows_match": audits_match_expected,
            "parser_build": build.model_dump(mode="json"),
            "artifact_closure": {
                "container_path": closure_path,
                "sha256": closure_digest,
                "artifact_count": closure_artifact_count,
            },
            "source_receipt_artifact_count": receipt_count,
            "source_content_count": source_content_count,
            "parser_preparation": {
                "http_status": prep_status,
                "response_sha256": hashlib.sha256(prep_body).hexdigest(),
                "response_body_base64": base64.b64encode(prep_body).decode("ascii"),
                "report_artifact_hash": package.parser_report_artifact_hash,
                "parser_fact_digest": prepared.parser_fact_digest,
                "source_raw_hash": prepared.integrity_evidence.raw_content_hash,
                "parser_input_hash": prepared.integrity_evidence.parser_input_hash,
                "parser_action_refs": [
                    item.model_dump(mode="json") for item in prepared.parser_action_refs
                ],
            },
            "cash": {
                "http_status": cash_status,
                "response_sha256": hashlib.sha256(cash_body).hexdigest(),
                "response_body_base64": base64.b64encode(cash_body).decode("ascii"),
                "decision": cash.model_dump(mode="json"),
            },
            "common_shares": {
                "http_status": share_status,
                "response_sha256": hashlib.sha256(share_body).hexdigest(),
                "response_body_base64": base64.b64encode(share_body).decode("ascii"),
                "decision": shares.model_dump(mode="json"),
            },
            "operating_leases": {
                "http_status": lease_status,
                "response_sha256": hashlib.sha256(lease_body).hexdigest(),
                "response_body_base64": base64.b64encode(lease_body).decode("ascii"),
                "decision": leases.model_dump(mode="json"),
            },
            "preferred_stock": {
                "http_status": preferred_stock_status,
                "response_sha256": hashlib.sha256(preferred_stock_body).hexdigest(),
                "response_body_base64": base64.b64encode(preferred_stock_body).decode(
                    "ascii"
                ),
                "decision": preferred_stock.model_dump(mode="json"),
            },
            "held_for_sale_asset": {
                "http_status": held_for_sale_status,
                "response_sha256": hashlib.sha256(held_for_sale_body).hexdigest(),
                "response_body_base64": base64.b64encode(held_for_sale_body).decode(
                    "ascii"
                ),
                "decision": held_for_sale.model_dump(mode="json"),
            },
            "persisted_decisions": persisted,
            "audits": [
                {
                    "correlation_id": audit["correlation_id"],
                    "outcome": audit["outcome"],
                    "source_hash_count": len(audit["source_hashes"]),
                    "source_hashes": audit["source_hashes"],
                }
                for audit in audits
            ],
        }
        print(json.dumps(output, sort_keys=True, separators=(",", ":")))
        return (
            0
            if (
                cash_matches_expected
                and shares_match_expected
                and leases_match_expected
                and preferred_stock_matches_expected
                and held_for_sale_matches_expected
                and audits_match_expected
            )
            else 2
        )
    finally:
        metadata.close()


if __name__ == "__main__":
    sys.exit(main())
