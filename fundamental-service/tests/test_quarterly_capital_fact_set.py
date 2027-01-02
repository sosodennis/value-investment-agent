from datetime import UTC, date, datetime
from decimal import Decimal
import json
from pathlib import Path

import pytest

import fundamental_service.q3_cash_mapping as cash_mapping
import fundamental_service.q3_preferred_stock_mapping as preferred_mapping
import fundamental_service.quarterly_capital_fact_set as capital_fact_set
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.contracts import SourceRecordV1, SourceRole
from fundamental_service.current_debt_mapping import CurrentDebtParserSourceV1
from fundamental_service.q3_cash_mapping import map_q3_cash
from fundamental_service.q3_preferred_stock_mapping import map_q3_preferred_stock
from fundamental_service.quarterly_mapping import (
    QuarterlyCurrentDebtMappingRequestV1,
    map_quarterly_current_debt,
)
from fundamental_service.quarterly_accounting_contracts import (
    Q3_VALIDATION_PROFILE_DIGEST,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.quarterly_capital_fact_set import (
    QuarterlyCapitalFactSetError,
    build_quarterly_capital_fact_set,
)
from fundamental_service.q3_asset_perimeter_mapping import (
    QuarterlyAssetAliasV1,
    QuarterlyAssetPerimeterDecisionV1,
    QuarterlyAssetRowV1,
)
from fundamental_service.sec_source import SEC_TERMS


def test_quarterly_mapping_does_not_reexport_accounting_contract_constant():
    import fundamental_service.quarterly_mapping as quarterly_mapping

    assert not hasattr(quarterly_mapping, "Q3_VALIDATION_PROFILE_DIGEST")


def _report() -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-gaap-v1")
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash="b" * 64,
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


def _source() -> SourceRecordV1:
    accepted_at = datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC)
    return SourceRecordV1(
        source_id="sec-filing",
        uri="https://www.sec.gov/Archives/edgar/data/19871/000001987126000025/cvr-20260930.htm",
        role=SourceRole.FILING,
        available_at=accepted_at,
        captured_at=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        publication_at=accepted_at,
        http_status=200,
        media_type="text/html",
        terms_reference=SEC_TERMS,
        content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_version="2.47.4",
        accession_number="0000019871-26-000025",
        form="10-Q",
        filing_date=accepted_at.date(),
        filed_at=accepted_at,
        filing_version="original",
        received_size=1,
    )


def _cash_decision(
    monkeypatch, report: ArelleParseReportV1 | None = None
) -> tuple[ArelleParseReportV1, object]:
    report = report or _report()
    monkeypatch.setattr(cash_mapping, "Q3_CASH_RAW_CONTENT_HASH", "a" * 64)
    monkeypatch.setattr(cash_mapping, "Q3_CASH_PARSER_INPUT_HASH", "b" * 64)
    monkeypatch.setattr(
        cash_mapping, "Q3_CASH_PARSER_FACT_DIGEST", fact_semantic_digest(report)
    )
    monkeypatch.setattr(
        cash_mapping,
        "Q3_CASH_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    decision = map_q3_cash(
        report,
        source_revision="c" * 40,
        evaluator_id="quarterly-cash-owner-v1",
        raw_content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash=sha256_digest(report),
        cutoff_at=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        artifact_ids=("sec-parser-action-report-v1:" + sha256_digest(report),),
    )
    assert decision.status == "approved"
    return report, decision


def test_quarterly_fact_set_rebuilds_source_bound_candidate_facts(monkeypatch):
    report, decision = _cash_decision(monkeypatch)

    result = build_quarterly_capital_fact_set(
        issuer_id="0000019871",
        security_id="CVR",
        currency="USD",
        source=_source(),
        report=report,
        parser_report_artifact_hash=sha256_digest(report),
        decisions=(decision,),
        valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
    )

    assert result.status == "partial"
    assert len(result.facts) == 1
    fact = result.facts[0]
    assert fact.normalized_field == "cash_and_equivalents"
    assert fact.value == Decimal("633933")
    assert fact.unit == "iso4217:USD"
    assert fact.instant.isoformat() == "2026-09-30"
    assert fact.accession_number == "0000019871-26-000025"
    assert fact.source.content_hash == "a" * 64
    assert "non_operating_assets" in result.missing_evidence
    assert result.parser_report_artifact_hash == sha256_digest(report)
    assert result.parser_replay_digest == report.replay_digest()
    assert result.formal_release_authority is False
    assert result.complete_capital_claims is False
    assert result.complete_award_inventory is False


def test_quarterly_fact_set_keeps_asset_bound_separate_from_scalar_fact(monkeypatch):
    report, cash_decision = _cash_decision(monkeypatch)
    source = _source()
    report_hash = sha256_digest(report.model_dump(mode="json", exclude_none=False))
    rows = tuple(
        QuarterlyAssetRowV1(
            row_index=row_index,
            source_row_label=f"asset row {row_index}",
            source_concept=f"test:Asset{row_index}",
            amount=Decimal("20") if row_index == 10 else Decimal(0),
            unit="iso4217:USD",
            instant=date(2026, 9, 30),
            reported_decimals=("0",),
            source_fact_digests=(f"{row_index:064x}",),
            parent_row_index=11 if row_index <= 10 else 16,
            disposition=(
                "bounded_unresolved" if row_index == 10 else "operating_fixed_asset"
            ),
            non_operating_carrying_amount_lower_bound=Decimal(0),
            non_operating_carrying_amount_upper_bound=Decimal("20")
            if row_index == 10
            else Decimal(0),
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
        source_fact_digests=("f" * 64,),
        component_row_indices=(4,),
        overlap_roles=("already_reported_balance_sheet_assets",),
    )
    perimeter = QuarterlyAssetPerimeterDecisionV1(
        request_digest="e" * 64,
        source_revision="c" * 40,
        evaluator_id="quarterly-asset-perimeter-owner-v1",
        status="approved",
        reason_codes=(),
        perimeter_status="source_population_reconciled_bounded",
        issuer_id="0000019871",
        accession_number=source.accession_number,
        raw_content_hash=source.content_hash,
        parser_input_hash=source.parser_input_hash,
        parser_fact_digest=fact_semantic_digest(report),
        parser_report_artifact_hash=report_hash,
        cutoff_at=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        period_end=date(2026, 9, 30),
        rows=rows,
        segment_other_assets_residual=alias,
        held_for_sale_segment_alias=alias.model_copy(
            update={"concept": "test:HeldForSale", "dimensions": ()}
        ),
        non_operating_assets_carrying_amount_lower_bound=Decimal(0),
        non_operating_assets_carrying_amount_upper_bound=Decimal("20"),
        evidence_refs=("e" * 64,),
    )

    result = build_quarterly_capital_fact_set(
        issuer_id="0000019871",
        security_id="CVR",
        currency="USD",
        source=source,
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=(cash_decision,),
        valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        asset_perimeter=perimeter,
    )

    assert result.status == "partial"
    assert result.non_operating_asset_perimeter_status == "bounded"
    assert result.non_operating_assets_carrying_amount_lower_bound == Decimal(0)
    assert result.non_operating_assets_carrying_amount_upper_bound == Decimal("20")
    assert result.asset_perimeter_decision_artifact_id == perimeter.artifact_id
    assert perimeter.artifact_id in result.decision_artifact_ids
    assert perimeter.artifact_id not in result.evidence_refs
    assert sha256_digest(perimeter) in result.evidence_refs
    assert "non_operating_assets" in result.missing_evidence
    assert not any(
        fact.normalized_field == "non_operating_assets" for fact in result.facts
    )
    assert "non_operating_assets_point_value_unresolved" in result.unsupported_evidence
    assert result.complete_capital_claims is False
    assert result.formal_release_authority is False


def test_quarterly_fact_set_rejects_asset_bounds_from_another_parser_report(
    monkeypatch,
):
    report, cash_decision = _cash_decision(monkeypatch)
    source = _source()
    changed_report = report.model_copy(
        update={"parsed_at": datetime(2026, 12, 26, 8, 31, tzinfo=UTC)}
    )
    decision = QuarterlyAssetPerimeterDecisionV1.model_validate_json(
        json.dumps(
            {
                "request_digest": "e" * 64,
                "source_revision": "c" * 40,
                "evaluator_id": "quarterly-asset-perimeter-owner-v1",
                "status": "approved",
                "reason_codes": [],
                "perimeter_status": "source_population_reconciled_bounded",
                "issuer_id": "0000019871",
                "accession_number": source.accession_number,
                "raw_content_hash": source.content_hash,
                "parser_input_hash": source.parser_input_hash,
                "parser_fact_digest": fact_semantic_digest(report),
                "parser_report_artifact_hash": sha256_digest(
                    report.model_dump(mode="json", exclude_none=False)
                ),
                "cutoff_at": "2026-12-26T08:30:40Z",
                "period_end": "2026-09-30",
                "rows": [
                    {
                        "row_index": row_index,
                        "source_row_label": f"asset row {row_index}",
                        "source_concept": f"test:Asset{row_index}",
                        "amount": "0",
                        "unit": "iso4217:USD",
                        "instant": "2026-09-30",
                        "reported_decimals": ["0"],
                        "source_fact_digests": [f"{row_index:064x}"],
                        "parent_row_index": 11 if row_index <= 10 else 16,
                        "disposition": "operating_fixed_asset",
                        "non_operating_carrying_amount_lower_bound": "0",
                        "non_operating_carrying_amount_upper_bound": "0",
                    }
                    for row_index in range(4, 17)
                ],
                "segment_other_assets_residual": {
                    "concept": "test:OtherAssets",
                    "amount": "0",
                    "unit": "iso4217:USD",
                    "instant": "2026-09-30",
                    "dimensions": [],
                    "source_fact_digests": ["f" * 64],
                    "component_row_indices": [4],
                    "overlap_roles": [],
                },
                "held_for_sale_segment_alias": {
                    "concept": "test:HeldForSale",
                    "amount": "0",
                    "unit": "iso4217:USD",
                    "instant": "2026-09-30",
                    "dimensions": [],
                    "source_fact_digests": ["f" * 64],
                    "component_row_indices": [8],
                    "overlap_roles": [],
                },
                "non_operating_assets_carrying_amount_lower_bound": "0",
                "non_operating_assets_carrying_amount_upper_bound": "0",
                "evidence_refs": ["f" * 64],
            }
        )
    )

    with pytest.raises(QuarterlyCapitalFactSetError) as error:
        build_quarterly_capital_fact_set(
            issuer_id="0000019871",
            security_id="CVR",
            currency="USD",
            source=source,
            report=changed_report,
            parser_report_artifact_hash=sha256_digest(
                changed_report.model_dump(mode="json", exclude_none=False)
            ),
            decisions=(cash_decision,),
            valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
            asset_perimeter=decision,
        )

    assert error.value.code == "QUARTERLY_FACT_SET_ASSET_PERIMETER_IDENTITY_MISMATCH"


def test_quarterly_fact_set_rebuilds_current_debt_candidate_from_approved_owner(
    monkeypatch,
):
    fixture_path = (
        Path(__file__).parent
        / "fixtures"
        / "issue500-cvr-current-debt-source-evidence.json"
    )
    fixture = json.loads(fixture_path.read_text())
    current = CurrentDebtParserSourceV1.model_validate_json(
        json.dumps(fixture["sources"]["Q3"])
    )
    report = _report().model_copy(
        update={
            "source_content_hash": current.parser_input_hash,
            "facts": current.facts,
        }
    )
    report_hash = sha256_digest(report)
    current = current.model_copy(update={"parser_report_artifact_hash": report_hash})
    monkeypatch.setattr(
        capital_fact_set,
        "fact_semantic_digest",
        lambda _report: current.parser_fact_digest,
    )
    decision = map_quarterly_current_debt(
        QuarterlyCurrentDebtMappingRequestV1(
            source_revision="c" * 40,
            evaluator_id="quarterly-current-debt-owner-v1",
            cutoff_at=current.cutoff_at,
            expected_build=current.parser_build,
            expected_validation_profile_digest=Q3_VALIDATION_PROFILE_DIGEST,
            current=current,
        ),
        source_artifact_ids=(f"sec-parser-action-report-v1:{report_hash}",),
        source_content_hashes=(report_hash,),
    )
    assert decision.status == "approved", decision.reason_codes
    source = _source().model_copy(
        update={
            "content_hash": current.raw_content_hash,
            "parser_input_hash": current.parser_input_hash,
            "available_at": current.available_at,
            "captured_at": current.captured_at,
            "publication_at": current.available_at,
            "accession_number": current.accession_number,
            "filing_date": current.available_at.date(),
            "filed_at": current.available_at,
        }
    )

    result = build_quarterly_capital_fact_set(
        issuer_id="0000019871",
        security_id="CVR",
        currency="USD",
        source=source,
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=(decision,),
        valuation_timestamp=current.cutoff_at,
    )

    debt_facts = tuple(
        fact
        for fact in result.facts
        if fact.normalized_field == "current_interest_bearing_debt"
    )
    assert len(debt_facts) == 1
    assert debt_facts[0].value == Decimal("1500000")
    assert debt_facts[0].unit == "iso4217:USD"
    assert debt_facts[0].instant.isoformat() == "2026-09-30"
    assert "current_interest_bearing_debt" in result.present_roles
    assert "current_interest_bearing_debt" in result.eligible_roles
    assert "current_interest_bearing_debt" not in result.missing_evidence
    assert "current_interest_bearing_debt" not in result.unsupported_evidence

    long_term_debt_facts = tuple(
        fact
        for fact in result.facts
        if fact.normalized_field == "long_term_interest_bearing_debt"
    )
    assert len(long_term_debt_facts) == 1
    assert long_term_debt_facts[0].value == Decimal("0")
    assert long_term_debt_facts[0].unit == "iso4217:USD"
    assert long_term_debt_facts[0].instant.isoformat() == "2026-09-30"
    assert "long_term_interest_bearing_debt" in result.present_roles
    assert "long_term_interest_bearing_debt" in result.eligible_roles
    assert "long_term_interest_bearing_debt" not in result.missing_evidence
    assert "long_term_interest_bearing_debt" not in result.unsupported_evidence


def test_quarterly_fact_set_refuses_decision_for_another_parser_report(monkeypatch):
    report, decision = _cash_decision(monkeypatch)
    changed_report = report.model_copy(
        update={"parsed_at": datetime(2026, 12, 26, 8, 31, tzinfo=UTC)}
    )

    with pytest.raises(QuarterlyCapitalFactSetError) as error:
        build_quarterly_capital_fact_set(
            issuer_id="0000019871",
            security_id="CVR",
            currency="USD",
            source=_source(),
            report=changed_report,
            parser_report_artifact_hash=sha256_digest(report),
            decisions=(decision,),
            valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        )

    assert error.value.code == "QUARTERLY_FACT_SET_REPORT_ARTIFACT_MISMATCH"


def test_quarterly_fact_set_derives_zero_preferred_claims_from_no_outstanding_shares(
    monkeypatch,
):
    cash_report = _report()
    preferred_fact = ParsedXbrlFactV1(
        concept="us-gaap:PreferredStockSharesOutstanding",
        value="0",
        context_id="preferred-stock-balance",
        unit="xbrli:shares",
        entity_identifier="0000019871",
        instant=datetime(2026, 9, 30, tzinfo=UTC).date(),
        is_numeric=True,
        consolidation_scope="consolidated",
        security_scope="unspecified",
    )
    preferred_authorized_fact = preferred_fact.model_copy(
        update={
            "concept": "us-gaap:PreferredStockSharesAuthorized",
            "value": "500000",
        }
    )
    preferred_value_fact = preferred_fact.model_copy(
        update={
            "concept": "us-gaap:PreferredStockValue",
            "value": "",
            "unit": "iso4217:USD",
        }
    )
    report = cash_report.model_copy(
        update={
            "facts": (
                *cash_report.facts,
                preferred_fact,
                preferred_authorized_fact,
                preferred_value_fact,
            )
        }
    )
    report_hash = sha256_digest(report)
    report_ref = "sec-parser-action-report-v1:" + report_hash
    cash_decision = _cash_decision(monkeypatch, report)[1]
    monkeypatch.setattr(preferred_mapping, "Q3_PREFERRED_RAW_CONTENT_HASH", "a" * 64)
    monkeypatch.setattr(preferred_mapping, "Q3_PREFERRED_PARSER_INPUT_HASH", "b" * 64)
    monkeypatch.setattr(
        preferred_mapping,
        "Q3_PREFERRED_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        preferred_mapping,
        "Q3_PREFERRED_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    preferred_decision = map_q3_preferred_stock(
        report,
        source_revision="c" * 40,
        evaluator_id="quarterly-preferred-stock-owner-v1",
        raw_content_hash="a" * 64,
        parser_input_hash="b" * 64,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash=report_hash,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
        artifact_ids=(report_ref,),
    )

    result = build_quarterly_capital_fact_set(
        issuer_id="0000019871",
        security_id="CVR",
        currency="USD",
        source=_source(),
        report=report,
        parser_report_artifact_hash=report_hash,
        decisions=(cash_decision, preferred_decision),
        valuation_timestamp=datetime(2026, 12, 26, 8, 30, 40, tzinfo=UTC),
    )

    preferred_fact_set = next(
        fact
        for fact in result.facts
        if fact.normalized_field == "preferred_shares_outstanding"
    )
    assert preferred_fact_set.value == Decimal("0")
    assert preferred_fact_set.unit == "xbrli:shares"
    preferred_claim_fact_set = next(
        fact for fact in result.facts if fact.normalized_field == "preferred_claims"
    )
    assert preferred_claim_fact_set.value == Decimal("0")
    assert preferred_claim_fact_set.unit == "iso4217:USD"
    assert preferred_claim_fact_set.instant.isoformat() == "2026-09-30"
    assert "preferred_claims" in result.eligible_roles
    assert "preferred_claims" not in result.missing_evidence
