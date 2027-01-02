"""Service-owned quarterly mapping preparation boundary tests."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import fundamental_service.q3_cash_mapping as cash_mapping
import fundamental_service.quarterly_mapping as quarterly_mapping
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.app import create_app
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.parser_action_contracts import ParserBuildIdentityV1
from fundamental_service.q3_cash_mapping import (
    QuarterlyCashMappingDecisionV1,
    map_q3_cash,
)
from fundamental_service.q3_common_stock_mapping import (
    QuarterlyCommonSharesMappingDecisionV1,
)
from fundamental_service.q3_lease_mapping import (
    QuarterlyOperatingLeaseMappingDecisionV1,
)
from fundamental_service.q3_held_for_sale_mapping import (
    QuarterlyHeldForSaleAssetMappingDecisionV1,
)
from fundamental_service.q3_asset_perimeter_mapping import (
    QuarterlyAssetAliasV1,
    QuarterlyAssetPerimeterDecisionV1,
    QuarterlyAssetRowV1,
)
from fundamental_service.q3_preferred_stock_mapping import (
    QuarterlyPreferredStockMappingDecisionV1,
)
from fundamental_service.q3_noncontrolling_interest_mapping import (
    QuarterlyNoncontrollingInterestMappingDecisionV1,
)
from fundamental_service.quarterly_capital_fact_set import QuarterlyCapitalFactSetV1
from fundamental_service.quarterly_mapping import (
    QuarterlyCapitalFactSetPreparationRequestV1,
    QuarterlyCashMappingPreparationRequestV1,
    QuarterlyCommonSharesMappingPreparationRequestV1,
    QuarterlyCurrentDebtMappingDecisionV1,
    QuarterlyOperatingLeaseMappingPreparationRequestV1,
    QuarterlyAssetPerimeterMappingPreparationRequestV1,
    QuarterlySourceReceiptRefV1,
    _read_receipt,
)
from fundamental_service.replay import ArtifactStore
from fundamental_service.sec_capture import (
    SecCaptureScopeV1,
    SecResponseReceiptV1,
    sec_response_artifact_id,
)
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.source_errors import SnapshotError
from fundamental_service.source_acquisition import SecAcquisitionUseCase
from fundamental_service.testsupport import auth_headers, make_internal_envelope

BUILD = ParserBuildIdentityV1(
    implementation_digest="b" * 64,
    runtime_digest="c" * 64,
    output_schema_digest="d" * 64,
)
CUTOFF = "2026-12-21T14:15:50.918044Z"


class _Metadata:
    def publish_source_audit(self, **_: object) -> None:
        return None


class _AuditMetadata:
    def __init__(self) -> None:
        self.audits: list[dict[str, object]] = []

    def publish_source_audit(self, **audit: object) -> None:
        self.audits.append(audit)


def _receipt_refs(prefix: str, *, accession: str) -> list[dict[str, object]]:
    source_ids = (
        "sec-filing-index",
        "sec-filing-submission",
        "sec-filing",
        "sec-filing-archive",
        "sec-taxonomy",
    )
    return [
        {
            "source_id": source_id,
            "receipt_ref": ArtifactRefV1(
                artifact_id=f"{prefix}-receipt-{index}",
                content_hash=f"{index + 1:064x}",
                media_type="application/json",
                role="sec-response-receipt-v1",
            ).model_dump(mode="json"),
            "source_content_hash": f"{index + 11:064x}",
            **(
                {"member_name": f"cvr-{accession[-6:]}.xsd"}
                if source_id == "sec-taxonomy"
                else {}
            ),
        }
        for index, source_id in enumerate(source_ids)
    ]


def _action_refs(prefix: str) -> list[dict[str, object]]:
    roles = (
        "sec-parser-action-delivery-v2",
        "sec-parser-action-report-v1",
        "sec-parser-action-result-v2",
        "sec-parser-action-use-v2",
    )
    return [
        ArtifactRefV1(
            artifact_id=f"{prefix}-action-{index}",
            content_hash=f"{index + 31:064x}",
            media_type="application/json",
            role=role,
        ).model_dump(mode="json")
        for index, role in enumerate(roles)
    ]


def _package(prefix: str, *, accession: str) -> dict[str, object]:
    q3 = accession.endswith("000025")
    return {
        "protocol": "fundamental.quarterly-parser-evidence-package.v1",
        "cik": "0000019871",
        "accession_number": accession,
        "form": "10-Q",
        "primary_document": "cvr-20260930.htm" if q3 else "cvr-20260630.htm",
        "period_end": "2026-09-30" if q3 else "2026-06-30",
        "accepted_at": "2026-11-06T16:31:34Z" if q3 else "2026-08-06T21:07:25Z",
        "available_at": "2026-11-06T16:31:34Z" if q3 else "2026-08-06T21:07:25Z",
        "captured_at": (
            "2026-12-21T15:34:56.157301Z" if q3 else "2026-12-21T16:53:19.424138Z"
        ),
        "cutoff_at": CUTOFF,
        "source_profile": "sec-pit-v1",
        "raw_content_hash": (
            "fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce"
            if q3
            else "39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7"
        ),
        "parser_input_hash": (
            "f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e"
            if q3
            else "0c71ed6e3b3c056783aac9d4d584882b2f70c244156f2a8c12e167359ebe7af3"
        ),
        "parser_report_artifact_hash": (
            "780112571aa7372083dc1dfcb93648c0c5788992007f9bbe59d81d2a2e1c930a"
            if q3
            else "e9a3d1786ab4821d951e922cfeb7a9ddd8b8d299d5d2783b0b12e0c39aa4359a"
        ),
        "parser_fact_digest": (
            "ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b"
            if q3
            else "a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe"
        ),
        "parser_version": "2.47.4",
        "validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "parser_build": BUILD.model_dump(mode="json"),
        "source_receipt_refs": _receipt_refs(prefix, accession=accession),
        "parser_action_refs": _action_refs(prefix),
    }


def _request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-current-debt-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-current-debt-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
        "prior": _package("q2", accession="0000019871-26-000022"),
    }


def _cash_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-cash-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-cash-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def _common_share_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-common-shares-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-common-stock-owner-v1",
        "expected_security_id": "CVR",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def _lease_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-operating-lease-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-operating-lease-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def _preferred_stock_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-preferred-stock-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-preferred-stock-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def _held_for_sale_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-held-for-sale-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-held-for-sale-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def _asset_perimeter_request() -> dict[str, object]:
    return {
        "protocol": "fundamental.quarterly-asset-perimeter-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-asset-perimeter-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018",
        "current": _package("q3", accession="0000019871-26-000025"),
    }


def test_public_quarterly_cash_route_dispatches_typed_source_package(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyCashMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("MAPPING_Q3_CASH_EVIDENCE_MISSING",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase, "prepare_quarterly_cash_mapping", prepare
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-cash-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_cash_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_quarterly_cash_route_rejects_other_accession_before_execution(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("a non-Q3 accession reached quarterly cash mapping")

    monkeypatch.setattr(
        SecAcquisitionUseCase, "prepare_quarterly_cash_mapping", prepare
    )
    request = _cash_request()
    request["current"] = _package("q2", accession="0000019871-26-000022")
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-cash-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_public_current_debt_route_persists_current_only_owner_decision(
    tmp_path,
    monkeypatch,
):
    from fundamental_service import source_acquisition
    from fundamental_service.current_debt_mapping import CurrentDebtParserSourceV1
    from fundamental_service.quarterly_mapping import (
        QuarterlyCurrentDebtMappingPreparationRequestV1,
        QuarterlyCurrentDebtMappingRequestV1,
        map_quarterly_current_debt,
    )
    from fundamental_service.quarterly_accounting_contracts import (
        Q3_VALIDATION_PROFILE_DIGEST,
    )

    use_case = object.__new__(SecAcquisitionUseCase)
    store = ArtifactStore(tmp_path / "artifacts")
    metadata = _AuditMetadata()
    use_case.authorized_organizations = frozenset({"organization-test"})
    use_case.capture_store = store
    use_case.metadata = metadata

    preparation = _request()
    preparation.pop("prior")
    typed_preparation = (
        QuarterlyCurrentDebtMappingPreparationRequestV1.model_validate_json(
            json.dumps(preparation)
        )
    )
    fixture_path = (
        Path(__file__).parent
        / "fixtures"
        / "issue500-cvr-current-debt-source-evidence.json"
    )
    fixture = json.loads(fixture_path.read_text())
    current = CurrentDebtParserSourceV1.model_validate_json(
        json.dumps(fixture["sources"]["Q3"])
    )
    owner_decision = map_quarterly_current_debt(
        QuarterlyCurrentDebtMappingRequestV1(
            source_revision=typed_preparation.source_revision,
            evaluator_id=typed_preparation.evaluator_id,
            cutoff_at=current.cutoff_at,
            expected_build=current.parser_build,
            expected_validation_profile_digest=Q3_VALIDATION_PROFILE_DIGEST,
            current=current,
        )
    )
    assert owner_decision.status == "approved", owner_decision.reason_codes

    def prepare(request, *, artifacts):
        assert request.prior is None
        return owner_decision.model_copy(
            update={
                "source_evidence": (request.current,),
                "source_evidence_status": "verified",
                "artifact_ids": tuple(
                    sorted(
                        set(owner_decision.artifact_ids)
                        | {
                            ref.receipt_ref.artifact_id
                            for ref in request.current.source_receipt_refs
                        }
                        | {
                            ref.artifact_id
                            for ref in request.current.parser_action_refs
                        }
                    )
                ),
            }
        )

    monkeypatch.setattr(source_acquisition, "prepare_quarterly_current_debt", prepare)
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(typed_preparation.model_dump(mode="json")),
    )

    assert response.status_code == 200
    returned = QuarterlyCurrentDebtMappingDecisionV1.model_validate_json(
        json.dumps(response.json()["result"])
    )
    assert returned.status == "approved"
    assert returned.source_evidence_status == "verified"
    assert len(returned.source_evidence) == 1
    persisted = QuarterlyCurrentDebtMappingDecisionV1.model_validate_json(
        store.read(returned.artifact_id)
    )
    assert persisted == returned
    assert metadata.audits[-1]["outcome"] == "quarterly-mapping-approved"


def test_public_quarterly_capital_fact_set_route_dispatches_retained_decision_refs(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)
    called: list[QuarterlyCapitalFactSetPreparationRequestV1] = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyCapitalFactSetV1(
            issuer_id=request.current.cik,
            security_id=request.expected_security_id,
            currency="USD",
            valuation_timestamp=request.current.cutoff_at,
            accession_number=request.current.accession_number,
            source_id="sec-filing",
            source_sha256=request.current.raw_content_hash,
            parser_input_sha256=request.current.parser_input_hash,
            parser_report_artifact_id=(
                "sec-parser-action-report-v1:"
                + request.current.parser_report_artifact_hash
            ),
            parser_report_artifact_hash=request.current.parser_report_artifact_hash,
            parser_fact_digest=request.current.parser_fact_digest,
            parser_replay_digest="a" * 64,
            decision_artifact_ids=tuple(
                ref.artifact_id for ref in request.mapping_decision_refs
            ),
            evidence_refs=(request.current.raw_content_hash,),
            missing_evidence=("non_operating_assets",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_capital_fact_set",
        prepare,
    )
    payload = {
        "protocol": "fundamental.quarterly-capital-fact-set-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-capital-fact-set-v1",
        "expected_security_id": "CVR",
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": (
            "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
        ),
        "current": _package("q3", accession="0000019871-26-000025"),
        "mapping_decision_refs": [
            {
                "artifact_id": "quarterly-cash-mapping-decision-v1:" + "a" * 64,
                "content_hash": "a" * 64,
                "media_type": "application/json",
                "role": "quarterly-mapping-decision-v1",
            }
        ],
    }
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-capital-fact-sets",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "partial"
    assert "non_operating_assets" in response.json()["result"]["missing_evidence"]


def test_public_quarterly_capital_fact_set_route_has_typed_openapi_contract():
    operation = create_app().openapi()["paths"]["/v1/data/quarterly-capital-fact-sets"][
        "post"
    ]

    assert operation["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/QuarterlyCapitalFactSetPreparationRequestV1"
    }
    assert operation["responses"]["200"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("QuarterlyCapitalFactSetV1_")


def test_quarterly_decision_contract_preserves_legacy_class_and_union_identity():
    from fundamental_service import quarterly_accounting_contracts
    from fundamental_service import quarterly_capital_fact_set

    assert (
        QuarterlyCurrentDebtMappingDecisionV1
        is quarterly_accounting_contracts.QuarterlyCurrentDebtMappingDecisionV1
        is quarterly_capital_fact_set.QuarterlyCurrentDebtMappingDecisionV1
    )
    assert (
        quarterly_mapping.QuarterlyMappingDecisionArtifactV1
        is quarterly_capital_fact_set.QuarterlyMappingDecisionV1
        is quarterly_accounting_contracts.QuarterlyMappingDecisionV1
    )


def test_public_fact_set_preparation_resolves_canonical_retained_decision_artifacts(
    monkeypatch,
):
    request_body = _cash_request()
    package = request_body["current"]
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-gaap-v1")
    report = ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash=package["parser_input_hash"],
        facts=(
            ParsedXbrlFactV1(
                concept="us-gaap:CashAndCashEquivalentsAtCarryingValue",
                value="633933",
                context_id="cash-context",
                unit="iso4217:USD",
                entity_identifier="0000019871",
                instant=datetime(2026, 9, 30, tzinfo=UTC).date(),
                is_numeric=True,
                consolidation_scope="consolidated",
                security_scope="issuer",
            ),
        ),
    )
    report_hash = sha256_digest(report)
    package["parser_report_artifact_hash"] = report_hash
    for ref in package["parser_action_refs"]:
        if ref["role"] == "sec-parser-action-report-v1":
            ref["artifact_id"] = "sec-parser-action-report-v1:" + report_hash
            ref["content_hash"] = report_hash
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_RAW_CONTENT_HASH", package["raw_content_hash"]
    )
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_INPUT_HASH", package["parser_input_hash"]
    )
    monkeypatch.setattr(
        cash_mapping,
        "Q3_CASH_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        cash_mapping,
        "Q3_CASH_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    decision = map_q3_cash(
        report,
        source_revision="1" * 40,
        evaluator_id="quarterly-cash-owner-v1",
        raw_content_hash=package["raw_content_hash"],
        parser_input_hash=package["parser_input_hash"],
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash=report_hash,
        cutoff_at=datetime.fromisoformat(CUTOFF.replace("Z", "+00:00")),
        artifact_ids=("sec-parser-action-report-v1:" + report_hash,),
    )
    assert decision.status == "approved"

    with TemporaryDirectory() as root:
        artifacts = ArtifactStore(Path(root))
        publication = artifacts.put_with_receipt(
            decision.artifact_id,
            decision,
            dependency_hashes=decision.evidence_refs,
        )
        decision_ref = ArtifactRefV1(
            artifact_id=decision.artifact_id,
            content_hash=publication.artifact.content_hash,
            media_type="application/json",
            role="quarterly-mapping-decision-v1",
        )
        asset_rows = tuple(
            QuarterlyAssetRowV1(
                row_index=row_index,
                source_row_label=f"asset row {row_index}",
                source_concept=f"test:Asset{row_index}",
                amount=Decimal("10") if row_index == 10 else Decimal(0),
                unit="iso4217:USD",
                instant=date(2026, 9, 30),
                reported_decimals=("0",),
                source_fact_digests=(f"{row_index:064x}",),
                parent_row_index=11 if row_index <= 10 else 16,
                disposition=(
                    "bounded_unresolved" if row_index == 10 else "operating_fixed_asset"
                ),
                non_operating_carrying_amount_lower_bound=Decimal(0),
                non_operating_carrying_amount_upper_bound=(
                    Decimal("10") if row_index == 10 else Decimal(0)
                ),
                qualitative_triggers=("TEST_UNRESOLVED",) if row_index == 10 else (),
            )
            for row_index in range(4, 17)
        )
        alias = QuarterlyAssetAliasV1(
            concept="test:OtherAssets",
            amount=Decimal(0),
            unit="iso4217:USD",
            instant=date(2026, 9, 30),
            dimensions=(("test:SegmentAxis", "test:UnallocatedMember"),),
            source_fact_digests=("e" * 64,),
            component_row_indices=(4,),
            overlap_roles=("already_reported_balance_sheet_assets",),
        )
        asset_perimeter = QuarterlyAssetPerimeterDecisionV1(
            request_digest="f" * 64,
            source_revision="1" * 40,
            evaluator_id="quarterly-asset-perimeter-owner-v1",
            status="approved",
            reason_codes=(),
            perimeter_status="source_population_reconciled_bounded",
            issuer_id="0000019871",
            accession_number=request_body["current"]["accession_number"],
            raw_content_hash=request_body["current"]["raw_content_hash"],
            parser_input_hash=request_body["current"]["parser_input_hash"],
            parser_fact_digest=fact_semantic_digest(report),
            parser_report_artifact_hash=report_hash,
            cutoff_at=datetime.fromisoformat(CUTOFF.replace("Z", "+00:00")),
            period_end=date(2026, 9, 30),
            rows=asset_rows,
            segment_other_assets_residual=alias,
            held_for_sale_segment_alias=alias.model_copy(
                update={"concept": "test:HeldForSale", "dimensions": ()}
            ),
            non_operating_assets_carrying_amount_lower_bound=Decimal(0),
            non_operating_assets_carrying_amount_upper_bound=Decimal("10"),
            evidence_refs=("e" * 64,),
        )
        asset_publication = artifacts.put_with_receipt(
            asset_perimeter.artifact_id,
            asset_perimeter,
            dependency_hashes=asset_perimeter.evidence_refs,
        )
        asset_perimeter_ref = ArtifactRefV1(
            artifact_id=asset_perimeter.artifact_id,
            content_hash=asset_publication.artifact.content_hash,
            media_type="application/json",
            role="quarterly-mapping-decision-v1",
        )
        request = QuarterlyCapitalFactSetPreparationRequestV1.model_validate_json(
            json.dumps(
                {
                    "protocol": "fundamental.quarterly-capital-fact-set-preparation.v1",
                    "source_revision": "1" * 40,
                    "evaluator_id": "quarterly-capital-fact-set-v1",
                    "expected_security_id": "CVR",
                    "expected_build": BUILD.model_dump(mode="json"),
                    "expected_validation_profile_digest": (
                        "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
                    ),
                    "current": package,
                    "mapping_decision_refs": (decision_ref.model_dump(mode="json"),),
                    "asset_perimeter_decision_ref": asset_perimeter_ref.model_dump(
                        mode="json"
                    ),
                }
            )
        )
        refs = {item.role: item for item in request.current.parser_action_refs}
        primary = SimpleNamespace(
            uri=(
                "https://www.sec.gov/Archives/edgar/data/19871/"
                "000001987126000025/cvr-20260930.htm"
            ),
            content_hash=request.current.raw_content_hash,
            captured_at=request.current.captured_at,
            http_status=200,
            media_type="text/html",
            declared_size=1,
            received_size=1,
            response_headers=(),
        )
        checked = quarterly_mapping._QuarterlyPackageRead(
            report=report,
            result_ref=refs["sec-parser-action-result-v2"],
            delivery_ref=refs["sec-parser-action-delivery-v2"],
            use_ref=refs["sec-parser-action-use-v2"],
            receipts={"sec-filing": primary},
        )
        monkeypatch.setattr(
            quarterly_mapping,
            "_read_quarterly_package",
            lambda *_args, **_kwargs: checked,
        )

        use_case = object.__new__(SecAcquisitionUseCase)
        use_case.authorized_organizations = frozenset({"organization-test"})
        use_case.capture_store = artifacts
        use_case.metadata = _AuditMetadata()
        client = TestClient(create_app(sec_acquisition=use_case))
        route = "/v1/data/quarterly-capital-fact-sets"
        response = client.post(
            route,
            headers=auth_headers(),
            json=make_internal_envelope(request.model_dump(mode="json")),
        )
        assert response.status_code == 200, response.text
        result = QuarterlyCapitalFactSetV1.model_validate_json(
            json.dumps(response.json()["result"])
        )
        result_id = f"quarterly-capital-fact-set-v1:{sha256_digest(result)}"
        assert artifacts.read(result_id) == canonical_bytes(result)

        mismatched = request.model_copy(update={"source_revision": "2" * 40})
        refused = client.post(
            route,
            headers=auth_headers(),
            json=make_internal_envelope(mismatched.model_dump(mode="json")),
        )
        assert refused.status_code == 500
        assert refused.json()["error"]["code"] == "internal_failure"
        with pytest.raises(SnapshotError) as error:
            quarterly_mapping.prepare_quarterly_capital_fact_set(
                mismatched, artifacts=artifacts
            )
        assert error.value.code == "QUARTERLY_MAPPING_DECISION_IDENTITY_MISMATCH"
        assert [audit["outcome"] for audit in use_case.metadata.audits] == [
            "quarterly-capital-fact-set-partial"
        ]

    assert result.status == "partial"
    assert result.decision_artifact_ids == tuple(
        sorted((decision.artifact_id, asset_perimeter.artifact_id))
    )
    assert result.facts[0].normalized_field == "cash_and_equivalents"
    assert result.facts[0].value == 633933
    assert result.facts[0].unit == "iso4217:USD"
    assert result.parser_report_artifact_hash == report_hash
    assert result.non_operating_asset_perimeter_status == "bounded"
    assert result.non_operating_assets_carrying_amount_lower_bound == Decimal(0)
    assert result.non_operating_assets_carrying_amount_upper_bound == Decimal("10")
    assert "non_operating_assets" in result.missing_evidence
    assert not any(
        fact.normalized_field == "non_operating_assets" for fact in result.facts
    )


def test_public_quarterly_capital_fact_set_route_rejects_duplicate_decision_refs(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("duplicate decision refs reached capital fact-set preparation")

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_capital_fact_set",
        prepare,
    )
    payload = {
        "protocol": "fundamental.quarterly-capital-fact-set-preparation.v1",
        "source_revision": "1" * 40,
        "evaluator_id": "quarterly-capital-fact-set-v1",
        "expected_security_id": "CVR",
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": (
            "6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018"
        ),
        "current": _package("q3", accession="0000019871-26-000025"),
        "mapping_decision_refs": [
            {
                "artifact_id": "quarterly-cash-mapping-decision-v1:" + "a" * 64,
                "content_hash": "a" * 64,
                "media_type": "application/json",
                "role": "quarterly-mapping-decision-v1",
            },
            {
                "artifact_id": "quarterly-cash-mapping-decision-v1:" + "a" * 64,
                "content_hash": "a" * 64,
                "media_type": "application/json",
                "role": "quarterly-mapping-decision-v1",
            },
        ],
    }
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-capital-fact-sets",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_public_quarterly_common_share_route_dispatches_typed_source_package(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyCommonSharesMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("MAPPING_Q3_COMMON_SHARES_EVIDENCE_MISSING",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_common_share_mapping",
        prepare,
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-common-share-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_common_share_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert called[0].expected_security_id == "CVR"
    assert response.json()["result"]["status"] == "abstain"


def test_public_quarterly_preferred_stock_route_dispatches_typed_source_package(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyPreferredStockMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("MAPPING_Q3_PREFERRED_EVIDENCE_MISSING",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_preferred_stock_mapping",
        prepare,
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-preferred-stock-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_preferred_stock_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_quarterly_nci_route_dispatches_typed_source_package(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyNoncontrollingInterestMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("MAPPING_NONCONTROLLING_CONSOLIDATION_WITNESS_MISMATCH",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_noncontrolling_interest_mapping",
        prepare,
    )
    source_package = _package("q3-nci", accession="0000019871-26-000025")
    source_request = {
        "protocol": "fundamental.quarterly-nci-preparation.v1",
        "source_revision": "a" * 40,
        "evaluator_id": "quarterly-noncontrolling-interest-owner-v1",
        "cutoff_at": CUTOFF,
        "expected_build": BUILD.model_dump(mode="json"),
        "expected_validation_profile_digest": source_package[
            "validation_profile_digest"
        ],
        "current": source_package,
    }

    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-noncontrolling-interest-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(source_request),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_quarterly_common_share_route_rejects_other_accession(
    monkeypatch,
):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("a non-Q3 accession reached quarterly common-share mapping")

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_common_share_mapping",
        prepare,
    )
    request = _common_share_request()
    request["current"] = _package("q2", accession="0000019871-26-000022")
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-common-share-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_public_quarterly_lease_route_dispatches_typed_source_package(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyOperatingLeaseMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("PARSER_ACTION_EVIDENCE_INVALID",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase, "prepare_quarterly_operating_lease_mapping", prepare
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-operating-lease-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_lease_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_quarterly_lease_route_rejects_other_accession(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("a non-Q3 accession reached quarterly lease mapping")

    monkeypatch.setattr(
        SecAcquisitionUseCase, "prepare_quarterly_operating_lease_mapping", prepare
    )
    request = _lease_request()
    request["current"] = _package("q2", accession="0000019871-26-000022")
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-operating-lease-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_public_held_for_sale_route_dispatches_typed_source_package(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyHeldForSaleAssetMappingDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("PARSER_ACTION_EVIDENCE_INVALID",),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_held_for_sale_asset_mapping",
        prepare,
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-held-for-sale-asset-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_held_for_sale_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_held_for_sale_route_rejects_other_accession(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("a non-Q3 accession reached held-for-sale mapping")

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_held_for_sale_asset_mapping",
        prepare,
    )
    request = _held_for_sale_request()
    request["current"] = _package("q2", accession="0000019871-26-000022")
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-held-for-sale-asset-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_public_asset_perimeter_route_dispatches_typed_source_package(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)
    called = []

    def prepare(_self, request, **_kwargs):
        called.append(request)
        return QuarterlyAssetPerimeterDecisionV1(
            request_digest="a" * 64,
            source_revision=request.source_revision,
            evaluator_id=request.evaluator_id,
            status="abstain",
            reason_codes=("MAPPING_Q3_ASSET_SOURCE_IDENTITY_MISMATCH",),
            perimeter_status="unresolved",
            issuer_id="0000019871",
            accession_number="0000019871-26-000025",
            raw_content_hash="b" * 64,
            parser_input_hash="c" * 64,
            parser_fact_digest="d" * 64,
            parser_report_artifact_hash="e" * 64,
            cutoff_at=datetime.fromisoformat(CUTOFF.replace("Z", "+00:00")),
            period_end=date(2026, 9, 30),
        )

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_asset_perimeter_mapping",
        prepare,
    )
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-asset-perimeter-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(_asset_perimeter_request()),
    )

    assert response.status_code == 200
    assert len(called) == 1
    assert isinstance(called[0], QuarterlyAssetPerimeterMappingPreparationRequestV1)
    assert called[0].current.accession_number == "0000019871-26-000025"
    assert response.json()["result"]["status"] == "abstain"


def test_public_asset_perimeter_route_rejects_other_accession(monkeypatch):
    use_case = object.__new__(SecAcquisitionUseCase)

    def prepare(*_args, **_kwargs):
        pytest.fail("a non-Q3 accession reached asset-perimeter mapping")

    monkeypatch.setattr(
        SecAcquisitionUseCase,
        "prepare_quarterly_asset_perimeter_mapping",
        prepare,
    )
    request = _asset_perimeter_request()
    request["current"] = _package("q2", accession="0000019871-26-000022")
    response = TestClient(create_app(sec_acquisition=use_case)).post(
        "/v1/data/quarterly-asset-perimeter-mappings",
        headers=auth_headers(),
        json=make_internal_envelope(request),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_asset_perimeter_service_persists_and_audits_parser_refusal():
    request = QuarterlyAssetPerimeterMappingPreparationRequestV1.model_validate_json(
        json.dumps(_asset_perimeter_request())
    )
    metadata = _AuditMetadata()

    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        use_case = object.__new__(SecAcquisitionUseCase)
        use_case.authorized_organizations = frozenset({"organization-test"})
        use_case.capture_store = store
        use_case.metadata = metadata
        result = use_case.prepare_quarterly_asset_perimeter_mapping(
            request,
            caller_principal="principal-test",
            organization_id="organization-test",
            correlation_id="asset-perimeter-test",
            deadline_at=datetime.now(UTC) + timedelta(minutes=1),
        )
        persisted = QuarterlyAssetPerimeterDecisionV1.model_validate_json(
            store.read(result.artifact_id)
        )
        record = store.get(result.artifact_id)

    assert result.status == "abstain"
    assert result.reason_codes == ("PARSER_ACTION_EVIDENCE_INVALID",)
    assert persisted == result
    assert record.dependency_hashes == result.evidence_refs
    assert metadata.audits == [
        {
            "acquisition_key": sha256_digest(request),
            "caller_principal": "principal-test",
            "organization_id": "organization-test",
            "correlation_id": "asset-perimeter-test",
            "source_hashes": result.evidence_refs,
            "outcome": "quarterly-asset-perimeter-abstain",
        }
    ]


def test_quarterly_cash_service_persists_and_audits_refusal_without_retained_evidence():
    request = QuarterlyCashMappingPreparationRequestV1.model_validate_json(
        json.dumps(_cash_request())
    )
    metadata = _AuditMetadata()

    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        use_case = object.__new__(SecAcquisitionUseCase)
        use_case.authorized_organizations = frozenset({"organization-test"})
        use_case.capture_store = store
        use_case.metadata = metadata
        result = use_case.prepare_quarterly_cash_mapping(
            request,
            caller_principal="principal-test",
            organization_id="organization-test",
            correlation_id="correlation-test",
            deadline_at=datetime.now(UTC) + timedelta(minutes=1),
        )

        persisted = QuarterlyCashMappingDecisionV1.model_validate_json(
            store.read(result.artifact_id)
        )
        record = store.get(result.artifact_id)

    assert result.status == "abstain"
    assert result.reason_codes == ("PARSER_ACTION_EVIDENCE_INVALID",)
    assert result.mapping is None
    assert persisted == result
    assert record.dependency_hashes == result.evidence_refs
    assert metadata.audits == [
        {
            "acquisition_key": sha256_digest(request),
            "caller_principal": "principal-test",
            "organization_id": "organization-test",
            "correlation_id": "correlation-test",
            "source_hashes": result.evidence_refs,
            "outcome": "quarterly-cash-mapping-abstain",
        }
    ]


def test_quarterly_common_share_service_persists_and_audits_parser_refusal():
    request = QuarterlyCommonSharesMappingPreparationRequestV1.model_validate_json(
        json.dumps(_common_share_request())
    )
    metadata = _AuditMetadata()

    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        use_case = object.__new__(SecAcquisitionUseCase)
        use_case.authorized_organizations = frozenset({"organization-test"})
        use_case.capture_store = store
        use_case.metadata = metadata
        result = use_case.prepare_quarterly_common_share_mapping(
            request,
            caller_principal="principal-test",
            organization_id="organization-test",
            correlation_id="correlation-test",
            deadline_at=datetime.now(UTC) + timedelta(minutes=1),
        )

        persisted = QuarterlyCommonSharesMappingDecisionV1.model_validate_json(
            store.read(result.artifact_id)
        )
        record = store.get(result.artifact_id)

    assert result.status == "abstain"
    assert result.reason_codes == ("PARSER_ACTION_EVIDENCE_INVALID",)
    assert result.mapping is None
    assert persisted == result
    assert record.dependency_hashes == result.evidence_refs
    assert metadata.audits == [
        {
            "acquisition_key": sha256_digest(request),
            "caller_principal": "principal-test",
            "organization_id": "organization-test",
            "correlation_id": "correlation-test",
            "source_hashes": result.evidence_refs,
            "outcome": "quarterly-common-share-mapping-abstain",
        }
    ]


def test_quarterly_lease_service_persists_and_audits_parser_refusal():
    request = QuarterlyOperatingLeaseMappingPreparationRequestV1.model_validate_json(
        json.dumps(_lease_request())
    )
    metadata = _AuditMetadata()

    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        use_case = object.__new__(SecAcquisitionUseCase)
        use_case.authorized_organizations = frozenset({"organization-test"})
        use_case.capture_store = store
        use_case.metadata = metadata
        result = use_case.prepare_quarterly_operating_lease_mapping(
            request,
            caller_principal="principal-test",
            organization_id="organization-test",
            correlation_id="correlation-test",
            deadline_at=datetime.now(UTC) + timedelta(minutes=1),
        )

        persisted = QuarterlyOperatingLeaseMappingDecisionV1.model_validate_json(
            store.read(result.artifact_id)
        )
        record = store.get(result.artifact_id)

    assert result.status == "abstain"
    assert result.reason_codes == ("PARSER_ACTION_EVIDENCE_INVALID",)
    assert result.mappings == ()
    assert persisted == result
    assert record.dependency_hashes == result.evidence_refs
    assert metadata.audits == [
        {
            "acquisition_key": sha256_digest(request),
            "caller_principal": "principal-test",
            "organization_id": "organization-test",
            "correlation_id": "correlation-test",
            "source_hashes": result.evidence_refs,
            "outcome": "quarterly-operating-lease-mapping-abstain",
        }
    ]


def test_unpersisted_parser_refs_cannot_produce_an_approved_mapping():
    use_case = object.__new__(SecAcquisitionUseCase)
    use_case.authorized_organizations = frozenset({"organization-test"})
    use_case.metadata = _Metadata()
    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        use_case.capture_store = store
        response = TestClient(create_app(sec_acquisition=use_case)).post(
            "/v1/data/quarterly-mappings",
            headers=auth_headers(),
            json=make_internal_envelope(_request()),
        )

    assert response.status_code == 200
    assert response.json()["result"]["status"] == "abstain"
    assert "PARSER_ACTION_EVIDENCE_INVALID" in response.json()["result"]["reason_codes"]
    assert response.json()["result"].get("mapping") is None
    assert [
        item["accession_number"]
        for item in response.json()["result"]["source_evidence"]
    ] == ["0000019871-26-000022", "0000019871-26-000025"]
    assert response.json()["result"]["source_evidence_status"] == "declared"
    assert len(response.json()["result"]["artifact_ids"]) == 18
    assert len(response.json()["result"]["evidence_refs"]) == 14


@pytest.mark.parametrize(
    "field,value",
    (
        ("accession_number", "0000019871-26-000022"),
        ("parser_build", {"implementation_digest": "e" * 64}),
        ("validation_profile_digest", "e" * 64),
        ("cutoff_at", "2026-12-22T14:15:50.918044Z"),
    ),
)
def test_changed_current_package_identity_is_rejected(field, value):
    request = _request()
    if field == "parser_build":
        request["current"][field]["implementation_digest"] = value[
            "implementation_digest"
        ]
    else:
        request["current"][field] = value
    use_case = object.__new__(SecAcquisitionUseCase)
    use_case.authorized_organizations = frozenset({"organization-test"})
    use_case.metadata = _Metadata()
    with TemporaryDirectory() as root:
        use_case.capture_store = ArtifactStore(Path(root))
        response = TestClient(create_app(sec_acquisition=use_case)).post(
            "/v1/data/quarterly-mappings",
            headers=auth_headers(),
            json=make_internal_envelope(request),
        )
    assert response.status_code == 400


@pytest.mark.parametrize("corrupt_receipt", (False, True))
def test_retained_source_receipt_and_body_bytes_are_rechecked(
    corrupt_receipt: bool,
):
    body = b"retained SEC index response"
    body_hash = __import__("hashlib").sha256(body).hexdigest()
    scope = SecCaptureScopeV1(
        cik="0000019871",
        accession_number="0000019871-26-000025",
        valuation_timestamp=__import__("datetime").datetime.fromisoformat(
            "2026-12-21T14:15:50.918044+00:00"
        ),
        source_profile="sec-pit-v1",
    )
    receipt = SecResponseReceiptV1(
        uri="https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/index.json",
        content_hash=body_hash,
        http_status=200,
        media_type="application/json",
        captured_at=scope.valuation_timestamp,
        response_headers=(),
        declared_size=len(body),
        received_size=len(body),
        scope=scope,
    )
    receipt_id = sec_response_artifact_id(scope, receipt.uri)
    with TemporaryDirectory() as root:
        store = ArtifactStore(Path(root))
        source_id = f"retained-source-content:{body_hash}"
        store.put_bytes_with_receipt(source_id, body, (), media_type="application/json")
        receipt_raw = canonical_bytes(receipt)
        store.put_with_receipt(
            receipt_id,
            receipt,
            (body_hash,),
            media_type="application/json",
        )
        ref = QuarterlySourceReceiptRefV1(
            source_id="sec-filing-index",
            receipt_ref=ArtifactRefV1(
                artifact_id=receipt_id,
                content_hash=__import__("hashlib").sha256(receipt_raw).hexdigest(),
                media_type="application/json",
                role="sec-response-receipt-v1",
            ),
            source_content_hash=body_hash,
        )
        assert _read_receipt(ref, artifacts=store)[1] == body
        target_id = receipt_id if corrupt_receipt else source_id
        record = store.get(target_id)
        store._artifact_path(record.content_hash, record.media_type).write_bytes(
            b"mutated retained bytes"
        )
        with pytest.raises(SnapshotError):
            _read_receipt(ref, artifacts=store)


def test_caller_supplied_facts_are_rejected_by_the_package_contract():
    request = _request()
    request["current"]["facts"] = []
    use_case = object.__new__(SecAcquisitionUseCase)
    use_case.authorized_organizations = frozenset({"organization-test"})
    use_case.metadata = _Metadata()
    with TemporaryDirectory() as root:
        use_case.capture_store = ArtifactStore(Path(root))
        response = TestClient(create_app(sec_acquisition=use_case)).post(
            "/v1/data/quarterly-mappings",
            headers=auth_headers(),
            json=make_internal_envelope(request),
        )
    assert response.status_code == 400
