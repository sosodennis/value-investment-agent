"""Replay retained Q3 capital owners and build the partial fact set."""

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

from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.contracts import SecParserPreparationResponseV1
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
)
from fundamental_service.parser_action_identity import ParserBuildChecks
from fundamental_service.q3_preferred_stock_mapping import (
    QuarterlyPreferredStockMappingDecisionV1,
)
from fundamental_service.q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
)
from fundamental_service.quarterly_capital_fact_set import QuarterlyCapitalFactSetV1
from fundamental_service.quarterly_mapping import (
    QuarterlyAssetPerimeterDecisionV1,
    QuarterlyAssetPerimeterMappingPreparationRequestV1,
    QuarterlyCapitalFactSetPreparationRequestV1,
    QuarterlyCurrentDebtMappingDecisionV1,
    QuarterlyNoncontrollingInterestMappingPreparationRequestV1,
    QuarterlyPreferredStockMappingPreparationRequestV1,
)
from fundamental_service.serialization import canonical_bytes, sha256_digest

HELPER_PATH = Path("/q3-share-cash-owner-probes-v47.py")
OUTPUT_ROOT = Path("/evidence/q3-current-debt-fact-set-v63")
SOURCE_FILE_PATHS = (
    "accounting_roles.py",
    "app.py",
    "lease_liability_mapping.py",
    "q3_asset_perimeter_mapping.py",
    "q3_cash_mapping.py",
    "q3_common_stock_mapping.py",
    "q3_held_for_sale_mapping.py",
    "q3_lease_mapping.py",
    "q3_noncontrolling_interest_mapping.py",
    "q3_preferred_stock_mapping.py",
    "quarterly_capital_fact_set.py",
    "quarterly_mapping.py",
    "registered_noncontrolling_equity.py",
    "source_acquisition.py",
)


def load_helper(source_revision: str):
    os.environ["CVR_Q3_SOURCE_REVISION"] = source_revision
    spec = importlib.util.spec_from_file_location(
        "q3_capital_owner_helpers", HELPER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("retained Q3 owner helpers are unavailable")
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


def artifact_reference(artifacts, decision) -> ArtifactRefV1:
    record = artifacts.get(decision.artifact_id)
    return ArtifactRefV1(
        artifact_id=decision.artifact_id,
        content_hash=record.content_hash,
        media_type=record.media_type,
        role="quarterly-mapping-decision-v1",
    )


def main(source_revision: str, current_debt_run: Path) -> int:
    helper = load_helper(source_revision)
    run_root = OUTPUT_ROOT / f"run-{uuid.uuid4().hex}"
    run_root.mkdir(parents=True, exist_ok=False)
    debt_summary = json.loads((current_debt_run / "summary.json").read_bytes())
    if (
        debt_summary.get("mapping_status") != "approved"
        or debt_summary.get("source_revision") != source_revision
        or debt_summary.get("prior_parser_package_count") != 0
        or debt_summary.get("raw_content_hash")
        != "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
    ):
        raise RuntimeError("retained current-debt decision summary differs")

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
        build = ParserBuildChecks().current()
        prepared_response = json.loads(
            (current_debt_run / "parser-preparation-response.json").read_bytes()
        )
        prepared = SecParserPreparationResponseV1.model_validate_json(
            json.dumps(prepared_response["result"])
        )
        package = helper.parser_package(
            prepared,
            artifacts=artifacts,
            current_build=build,
        )
        debt_decision = QuarterlyCurrentDebtMappingDecisionV1.model_validate_json(
            artifacts.read(debt_summary["mapping_artifact_id"])
        )
        if (
            debt_decision.status != "approved"
            or len(debt_decision.source_evidence) != 1
            or debt_decision.artifact_id != debt_summary["mapping_artifact_id"]
        ):
            raise RuntimeError("persisted current-debt decision differs")

        requests = (
            (
                "cash",
                "/v1/data/quarterly-cash-mappings",
                helper.QuarterlyCashMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-cash-owner-v1",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                helper.QuarterlyCashMappingDecisionV1,
            ),
            (
                "common_shares",
                "/v1/data/quarterly-common-share-mappings",
                helper.QuarterlyCommonSharesMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-common-stock-owner-v1",
                    expected_security_id="CVR",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                helper.QuarterlyCommonSharesMappingDecisionV1,
            ),
            (
                "operating_leases",
                "/v1/data/quarterly-operating-lease-mappings",
                helper.QuarterlyOperatingLeaseMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-operating-lease-owner-v1",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                helper.QuarterlyOperatingLeaseMappingDecisionV1,
            ),
            (
                "preferred_stock",
                "/v1/data/quarterly-preferred-stock-mappings",
                QuarterlyPreferredStockMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-preferred-stock-owner-v1",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                QuarterlyPreferredStockMappingDecisionV1,
            ),
            (
                "noncontrolling_interests",
                "/v1/data/quarterly-noncontrolling-interest-mappings",
                QuarterlyNoncontrollingInterestMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-noncontrolling-interest-owner-v1",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                QuarterlyNoncontrollingInterestMappingDecisionV1,
            ),
            (
                "held_for_sale",
                "/v1/data/quarterly-held-for-sale-asset-mappings",
                helper.QuarterlyHeldForSaleAssetMappingPreparationRequestV1(
                    source_revision=source_revision,
                    evaluator_id="quarterly-held-for-sale-owner-v1",
                    cutoff_at=helper.CUTOFF,
                    expected_build=build,
                    expected_validation_profile_digest=prepared.validation_profile_digest,
                    current=package,
                ),
                helper.QuarterlyHeldForSaleAssetMappingDecisionV1,
            ),
        )
        decisions = {}
        correlation_ids = []
        responses = {}
        for name, route, request, response_type in requests:
            correlation_id = (
                f"issue500-q3-capital-{source_revision[:12]}-{uuid.uuid4().hex}-{name}"
            )
            payload = request.model_dump(mode="json")
            write_json(run_root / f"{name}-mapping-request.json", payload)
            status, body = helper.post_internal_json(
                route,
                payload,
                correlation_id=correlation_id,
            )
            if status != 200:
                raise RuntimeError(
                    f"{name} mapping returned HTTP {status}: "
                    f"{body.decode('utf-8', errors='replace')}"
                )
            decision = response_type.model_validate_json(
                json.dumps(json.loads(body)["result"])
            )
            if decision.status != "approved":
                raise RuntimeError(f"{name} mapping abstained: {decision.reason_codes}")
            stored = artifacts.read(decision.artifact_id)
            record = artifacts.get(decision.artifact_id)
            if (
                record.status != "valid"
                or stored != canonical_bytes(decision)
                or hashlib.sha256(stored).hexdigest() != record.content_hash
            ):
                raise RuntimeError(f"persisted {name} mapping failed read-back")
            decisions[name] = decision
            responses[name] = body
            correlation_ids.append(correlation_id)
            write_json(run_root / f"{name}-mapping-response.json", json.loads(body))

        shares = decisions["common_shares"]
        if (
            shares.instant.isoformat() != "2026-09-30"
            or shares.value != 966132
            or shares.unit != "xbrli:shares"
            or shares.eligible_observation_digests
            != ("ff9897570edbc3e19fd7e070ced3dcfbb9bc12981345f12b376d237cf9b8204e",)
        ):
            raise RuntimeError(
                "common-share owner did not select the Q3 balance-date fact"
            )

        asset_perimeter_request = QuarterlyAssetPerimeterMappingPreparationRequestV1(
            source_revision=source_revision,
            evaluator_id="quarterly-asset-perimeter-owner-v1",
            cutoff_at=helper.CUTOFF,
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
        )
        asset_perimeter_correlation_id = (
            f"issue500-q3-capital-{source_revision[:12]}-"
            f"{uuid.uuid4().hex}-asset-perimeter"
        )
        asset_perimeter_payload = asset_perimeter_request.model_dump(mode="json")
        write_json(
            run_root / "asset-perimeter-mapping-request.json", asset_perimeter_payload
        )
        asset_perimeter_status, asset_perimeter_body = helper.post_internal_json(
            "/v1/data/quarterly-asset-perimeter-mappings",
            asset_perimeter_payload,
            correlation_id=asset_perimeter_correlation_id,
        )
        if asset_perimeter_status != 200:
            raise RuntimeError(
                f"asset perimeter mapping returned HTTP {asset_perimeter_status}: "
                f"{asset_perimeter_body.decode('utf-8', errors='replace')}"
            )
        asset_perimeter = QuarterlyAssetPerimeterDecisionV1.model_validate_json(
            json.dumps(json.loads(asset_perimeter_body)["result"])
        )
        if (
            asset_perimeter.status != "approved"
            or asset_perimeter.perimeter_status
            != "source_population_reconciled_bounded"
            or asset_perimeter.non_operating_assets_carrying_amount_lower_bound != 0
            or asset_perimeter.non_operating_assets_carrying_amount_upper_bound
            != 1741353
            or asset_perimeter.accession_number != "0000019871-26-000025"
            or asset_perimeter.raw_content_hash
            != "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
        ):
            raise RuntimeError(
                "asset-perimeter owner decision differs: "
                + ", ".join(asset_perimeter.reason_codes)
            )
        stored_asset_perimeter = artifacts.read(asset_perimeter.artifact_id)
        asset_perimeter_record = artifacts.get(asset_perimeter.artifact_id)
        if (
            asset_perimeter_record.status != "valid"
            or stored_asset_perimeter != canonical_bytes(asset_perimeter)
            or hashlib.sha256(stored_asset_perimeter).hexdigest()
            != asset_perimeter_record.content_hash
        ):
            raise RuntimeError("persisted asset-perimeter decision failed read-back")
        asset_perimeter_ref = artifact_reference(artifacts, asset_perimeter)
        write_json(
            run_root / "asset-perimeter-mapping-response.json",
            json.loads(asset_perimeter_body),
        )

        decision_refs = tuple(
            artifact_reference(artifacts, decision)
            for decision in (
                decisions["cash"],
                decisions["common_shares"],
                decisions["operating_leases"],
                decisions["preferred_stock"],
                decisions["noncontrolling_interests"],
                decisions["held_for_sale"],
                debt_decision,
            )
        )
        aggregate_request = QuarterlyCapitalFactSetPreparationRequestV1(
            source_revision=source_revision,
            evaluator_id="quarterly-capital-fact-set-v1",
            expected_security_id="CVR",
            expected_build=build,
            expected_validation_profile_digest=prepared.validation_profile_digest,
            current=package,
            mapping_decision_refs=decision_refs,
            asset_perimeter_decision_ref=asset_perimeter_ref,
        )
        aggregate_correlation_id = (
            f"issue500-q3-capital-{source_revision[:12]}-{uuid.uuid4().hex}-fact-set"
        )
        aggregate_payload = aggregate_request.model_dump(mode="json")
        write_json(run_root / "capital-fact-set-request.json", aggregate_payload)
        status, aggregate_body = helper.post_internal_json(
            "/v1/data/quarterly-capital-fact-sets",
            aggregate_payload,
            correlation_id=aggregate_correlation_id,
        )
        if status != 200:
            raise RuntimeError(
                f"capital fact-set route returned HTTP {status}: "
                f"{aggregate_body.decode('utf-8', errors='replace')}"
            )
        aggregate = QuarterlyCapitalFactSetV1.model_validate_json(
            json.dumps(json.loads(aggregate_body)["result"])
        )
        aggregate_artifact_id = (
            f"quarterly-capital-fact-set-v1:{sha256_digest(aggregate)}"
        )
        aggregate_record = artifacts.get(aggregate_artifact_id)
        aggregate_stored = artifacts.read(aggregate_artifact_id)
        if (
            aggregate_record.status != "valid"
            or aggregate_stored != canonical_bytes(aggregate)
            or hashlib.sha256(aggregate_stored).hexdigest()
            != aggregate_record.content_hash
        ):
            raise RuntimeError("persisted capital fact set failed read-back")
        expected_facts = {
            ("cash_and_equivalents", "633933", "iso4217:USD", "2026-09-30"),
            ("common_shares_outstanding", "966132", "xbrli:shares", "2026-09-30"),
            (
                "current_operating_lease_liabilities",
                "106158",
                "iso4217:USD",
                "2026-09-30",
            ),
            (
                "long_term_operating_lease_liabilities",
                "262787",
                "iso4217:USD",
                "2026-09-30",
            ),
            (
                "current_finance_lease_liabilities",
                "0",
                "iso4217:USD",
                "2026-09-30",
            ),
            (
                "long_term_finance_lease_liabilities",
                "0",
                "iso4217:USD",
                "2026-09-30",
            ),
            ("preferred_shares_outstanding", "0", "xbrli:shares", "2026-09-30"),
            ("preferred_claims", "0", "iso4217:USD", "2026-09-30"),
            ("noncontrolling_interests", "0", "iso4217:USD", "2026-09-30"),
            ("held_for_sale_assets", "179254", "iso4217:USD", "2026-09-30"),
            (
                "current_interest_bearing_debt",
                "1500000",
                "iso4217:USD",
                "2026-09-30",
            ),
            (
                "long_term_interest_bearing_debt",
                "0",
                "iso4217:USD",
                "2026-09-30",
            ),
        }
        actual_facts = {
            (
                fact.normalized_field,
                str(fact.value),
                fact.unit,
                fact.instant.isoformat(),
            )
            for fact in aggregate.facts
        }
        if (
            aggregate.status != "partial"
            or aggregate.issuer_id != "0000019871"
            or aggregate.security_id != "CVR"
            or aggregate.accession_number != "0000019871-26-000025"
            or actual_facts != expected_facts
            or tuple(aggregate.decision_artifact_ids)
            != tuple(
                sorted(
                    {
                        *(ref.artifact_id for ref in decision_refs),
                        asset_perimeter.artifact_id,
                    }
                )
            )
            or "current_interest_bearing_debt" not in aggregate.present_roles
            or "current_interest_bearing_debt" not in aggregate.eligible_roles
            or "current_interest_bearing_debt" in aggregate.missing_evidence
            or "current_interest_bearing_debt" in aggregate.unsupported_evidence
            or "long_term_interest_bearing_debt" not in aggregate.present_roles
            or "long_term_interest_bearing_debt" not in aggregate.eligible_roles
            or "long_term_interest_bearing_debt" in aggregate.missing_evidence
            or "long_term_interest_bearing_debt" in aggregate.unsupported_evidence
            or "preferred_claims" not in aggregate.present_roles
            or "preferred_claims" not in aggregate.eligible_roles
            or "preferred_claims" in aggregate.missing_evidence
            or "preferred_claims" in aggregate.unsupported_evidence
            or "noncontrolling_interests" not in aggregate.present_roles
            or "noncontrolling_interests" not in aggregate.eligible_roles
            or "noncontrolling_interests" in aggregate.missing_evidence
            or "noncontrolling_interests" in aggregate.unsupported_evidence
            or aggregate.conflicts
            or "current_finance_lease_liabilities" not in aggregate.present_roles
            or "current_finance_lease_liabilities" not in aggregate.eligible_roles
            or "current_finance_lease_liabilities" in aggregate.missing_evidence
            or "current_finance_lease_liabilities" in aggregate.unsupported_evidence
            or "long_term_finance_lease_liabilities" not in aggregate.present_roles
            or "long_term_finance_lease_liabilities" not in aggregate.eligible_roles
            or "long_term_finance_lease_liabilities" in aggregate.missing_evidence
            or "long_term_finance_lease_liabilities" in aggregate.unsupported_evidence
            or "non_operating_assets" not in aggregate.missing_evidence
            or aggregate.non_operating_asset_perimeter_status != "bounded"
            or aggregate.non_operating_assets_carrying_amount_lower_bound != 0
            or aggregate.non_operating_assets_carrying_amount_upper_bound != 1741353
            or aggregate.asset_perimeter_decision_artifact_id
            != asset_perimeter.artifact_id
            or any(
                fact.normalized_field == "non_operating_assets"
                for fact in aggregate.facts
            )
            or "non_operating_assets_point_value_unresolved"
            not in aggregate.unsupported_evidence
            or aggregate.formal_release_authority
            or aggregate.complete_capital_claims
            or aggregate.complete_award_inventory
        ):
            raise RuntimeError("partial capital fact set differs from owner decisions")

        correlation_ids.extend(
            (
                asset_perimeter_correlation_id,
                debt_summary_correlation_id(debt_summary),
                aggregate_correlation_id,
            )
        )
        audits = await_audits(database_url, tuple(correlation_ids))
        expected_outcomes = {
            correlation_ids[0]: "quarterly-cash-mapping-approved",
            correlation_ids[1]: "quarterly-common-share-mapping-approved",
            correlation_ids[2]: "quarterly-operating-lease-mapping-approved",
            correlation_ids[3]: "quarterly-preferred-stock-mapping-approved",
            correlation_ids[4]: "quarterly-noncontrolling-interest-mapping-approved",
            correlation_ids[5]: "quarterly-held-for-sale-mapping-approved",
            asset_perimeter_correlation_id: "quarterly-asset-perimeter-approved",
            debt_summary_correlation_id(debt_summary): "quarterly-mapping-approved",
            aggregate_correlation_id: "quarterly-capital-fact-set-partial",
        }
        observed_outcomes = {row["correlation_id"]: row["outcome"] for row in audits}
        aggregate_audits = [
            row for row in audits if row["correlation_id"] == aggregate_correlation_id
        ]
        decisions_by_correlation = {
            correlation_id: decision
            for correlation_id, decision in zip(
                correlation_ids[: len(requests)], decisions.values(), strict=True
            )
        }
        decisions_by_correlation[debt_summary_correlation_id(debt_summary)] = (
            debt_decision
        )
        decisions_by_correlation[asset_perimeter_correlation_id] = asset_perimeter
        decisions_by_correlation[aggregate_correlation_id] = aggregate
        expected_sources = {
            correlation_id: tuple(sorted(decision.evidence_refs))
            for correlation_id, decision in decisions_by_correlation.items()
        }
        observed_sources = {
            row["correlation_id"]: tuple(sorted(row["source_hashes"])) for row in audits
        }
        if (
            len(audits) != len(correlation_ids)
            or observed_outcomes != expected_outcomes
            or observed_sources != expected_sources
            or len(aggregate_audits) != 1
        ):
            raise RuntimeError(
                "public owner audit records differ from the submitted routes"
            )

        closure_ids = tuple(
            sorted(
                {ref.receipt_ref.artifact_id for ref in package.source_receipt_refs}
                | {ref.artifact_id for ref in package.parser_action_refs}
                | {ref.artifact_id for ref in decision_refs}
                | {asset_perimeter_ref.artifact_id}
                | {aggregate_artifact_id}
            )
        )
        closure_entries = []
        for artifact_id in closure_ids:
            record = artifacts.get(artifact_id)
            body = artifacts.read(artifact_id)
            body_digest = hashlib.sha256(body).hexdigest()
            if body_digest != record.content_hash:
                raise RuntimeError(f"retained artifact changed: {artifact_id}")
            closure_entries.append(
                {
                    "artifact_id": artifact_id,
                    "content_hash": body_digest,
                    "byte_length": len(body),
                    "record": record.model_dump(mode="json"),
                    "body_base64": base64.b64encode(body).decode("ascii"),
                }
            )
        closure = {
            "protocol": "issue500-q3-current-debt-fact-set-artifact-closure-v1",
            "artifacts": closure_entries,
        }
        closure_hash = write_json(run_root / "artifact-closure.json", closure)
        write_json(
            run_root / "capital-fact-set-response.json", json.loads(aggregate_body)
        )
        summary = {
            "protocol": "issue500-q3-current-debt-fact-set-public-route-v1",
            "source_revision": source_revision,
            "source_file_hashes": {
                name: hashlib.sha256(
                    (helper.FUNDAMENTAL_PACKAGE_ROOT / name).read_bytes()
                ).hexdigest()
                for name in SOURCE_FILE_PATHS
            },
            "cutoff_at": prepared.cutoff_at,
            "accession_number": prepared.accession_number,
            "raw_content_hash": prepared.integrity_evidence.raw_content_hash,
            "parser_input_hash": package.parser_input_hash,
            "parser_report_artifact_hash": package.parser_report_artifact_hash,
            "parser_fact_digest": package.parser_fact_digest,
            "network_attempt_count": prepared.integrity_evidence.network_attempt_count,
            "mapping_statuses": {
                name: decision.status for name, decision in decisions.items()
            },
            "asset_perimeter_status": asset_perimeter.status,
            "non_operating_asset_carrying_amount_bounds": {
                "lower": str(
                    asset_perimeter.non_operating_assets_carrying_amount_lower_bound
                ),
                "upper": str(
                    asset_perimeter.non_operating_assets_carrying_amount_upper_bound
                ),
                "unit": asset_perimeter.unit,
                "period_end": asset_perimeter.period_end.isoformat(),
                "decision_artifact_id": asset_perimeter.artifact_id,
            },
            "current_debt_status": debt_decision.status,
            "current_debt_artifact_id": debt_decision.artifact_id,
            "aggregate_artifact_id": aggregate_artifact_id,
            "aggregate_artifact_content_hash": aggregate_record.content_hash,
            "partial_fact_set": aggregate.model_dump(mode="json"),
            "aggregate_response_sha256": hashlib.sha256(aggregate_body).hexdigest(),
            "audit_outcomes": observed_outcomes,
            "audit_records": [
                {
                    "correlation_id": row["correlation_id"],
                    "outcome": row["outcome"],
                    "source_hashes": sorted(row["source_hashes"]),
                }
                for row in audits
            ],
            "closure_artifact_count": len(closure_entries),
            "closure_sha256": closure_hash,
            "run_root": str(run_root),
        }
        summary_hash = write_json(run_root / "summary.json", summary)
        print(
            json.dumps(
                {**summary, "summary_sha256": summary_hash},
                default=lambda value: (
                    value.isoformat() if hasattr(value, "isoformat") else str(value)
                ),
                sort_keys=True,
            )
        )
        return 0
    finally:
        metadata.close()


def debt_summary_correlation_id(summary: dict[str, object]) -> str:
    for correlation_id, outcome in summary["audit_outcomes"].items():
        if outcome == "quarterly-mapping-approved":
            return str(correlation_id)
    raise RuntimeError("current-debt audit correlation is absent")


def await_audits(database_url: str, correlation_ids: tuple[str, ...]):
    return asyncio.run(read_audits(database_url, correlation_ids))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: run-q3-current-debt-fact-set.py SOURCE_REVISION CURRENT_DEBT_RUN_DIR"
        )
    raise SystemExit(main(sys.argv[1], Path(sys.argv[2])))
