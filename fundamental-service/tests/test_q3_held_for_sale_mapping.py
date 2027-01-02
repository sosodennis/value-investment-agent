from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.serialization import sha256_digest
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementStructureV1,
)
import fundamental_service.q3_held_for_sale_mapping as held_for_sale_mapping
from fundamental_service.q3_held_for_sale_mapping import map_q3_held_for_sale_assets

CIK = "0000019871"
PERIOD_END = date(2026, 9, 30)
CUTOFF = datetime(2026, 12, 26, 8, 30, tzinfo=UTC)


def _fact(
    concept: str,
    value: str,
    *,
    context_id: str,
    dimensions: tuple[tuple[str, str], ...] = (),
    consolidation_scope: str = "consolidated",
    security_scope: str = "unspecified",
    change: dict[str, object] | None = None,
) -> ParsedXbrlFactV1:
    fact = ParsedXbrlFactV1(
        concept=concept,
        namespace_uri="http://fasb.org/us-gaap/2026",
        value=value,
        context_id=context_id,
        unit="iso4217:USD",
        entity_scheme="http://www.sec.gov/CIK",
        entity_identifier=CIK,
        instant=PERIOD_END,
        decimals="0",
        is_numeric=True,
        dimensions=dimensions,
        dimension_namespace_uris=tuple(
            (axis, "http://fasb.org/us-gaap/2026", "http://chicagorivet.com/20260930")
            for axis, _ in dimensions
        ),
        consolidation_scope=consolidation_scope,
        security_scope=security_scope,
    )
    return fact.model_copy(update=change or {})


def _report(
    *,
    alias_value: str = "179254",
    fastener_value: str = "179254",
    assembly_value: str = "0",
    include_current_assets: bool = True,
    include_current_row: bool = True,
    parent_row_index: int = 11,
    change_current: dict[str, object] | None = None,
    current_row_text: str = "Assets held for sale 179,254 179,254",
    parent_row_text: str = "Total current assets 12,982,607 12,756,093",
    duplicate_alias: bool = False,
) -> ArelleParseReportV1:
    profile = ArelleValidationProfileV1(profile_id="sec-efm-us-dqc-v31.0.3")
    current = _fact(
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroupCurrent",
        "179254",
        context_id="held-for-sale-current",
        change=change_current,
    )
    alias = _fact(
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
        alias_value,
        context_id="held-for-sale-current",
    )
    alias_duplicate = alias.model_copy(deep=True)
    fastener = _fact(
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
        fastener_value,
        context_id="held-for-sale-fastener",
        dimensions=(("us-gaap:StatementBusinessSegmentsAxis", "cvr:FastenerMember"),),
        consolidation_scope="segmented",
        security_scope="segmented",
    )
    assembly = _fact(
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
        assembly_value,
        context_id="held-for-sale-assembly",
        dimensions=(
            ("us-gaap:StatementBusinessSegmentsAxis", "cvr:AssemblyEquipmentMember"),
        ),
        consolidation_scope="segmented",
        security_scope="segmented",
    )
    current_assets = _fact(
        "us-gaap:AssetsCurrent",
        "12982607",
        context_id="current-assets",
    )
    facts = [current, alias, fastener, assembly]
    if duplicate_alias:
        facts.append(alias_duplicate)
    if include_current_assets:
        facts.append(current_assets)

    def occurrence(index: int, fact: ParsedXbrlFactV1) -> XbrlFactOccurrenceV1:
        if fact is alias_duplicate and duplicate_alias:
            return XbrlFactOccurrenceV1(
                fact_digest=sha256_digest(fact),
                concept=fact.concept,
                context_id=fact.context_id,
                document_name="cvr-20260930.htm",
                document_hash="b" * 64,
                element_path=f"/ix/fact-{index}",
                element_id=f"f-{index}",
                table_path=None,
                row_path=None,
                table_index=None,
                row_index=None,
                row_text="",
                hidden=False,
            )
        if fact is alias:
            table_path = "/*/*[2]/*[47]"
            row_path = "/*/*[2]/*[47]/*/ix:nonNumeric/*[6]/ix:continuation/*[1]/*[38]"
            table_index = 13
            row_index = 37
            row_text = "Assets held for sale 179,254 — - 179,254"
        elif fact is current_assets:
            table_path = "/*/*[2]/*[11]/*[8]"
            row_path = "/*/*[2]/*[11]/*[8]/*[12]"
            table_index = 5
            row_index = parent_row_index
            row_text = parent_row_text
        else:
            table_path = "/*/*[2]/*[11]/*[8]"
            row_path = "/*/*[2]/*[11]/*[8]/*[9]" if include_current_row else None
            table_index = 5
            row_index = 8 if include_current_row else None
            row_text = current_row_text
        return XbrlFactOccurrenceV1(
            fact_digest=sha256_digest(fact),
            concept=fact.concept,
            context_id=fact.context_id,
            document_name="cvr-20260930.htm",
            document_hash="b" * 64,
            element_path=f"/ix/fact-{index}",
            element_id=f"f-{index}",
            table_path=table_path,
            row_path=row_path,
            table_index=table_index,
            row_index=row_index,
            row_text=row_text,
            hidden=False,
        )

    occurrences = tuple(occurrence(index, fact) for index, fact in enumerate(facts))
    return ArelleParseReportV1(
        filing_path="/retained/cvr-20260930.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash="b" * 64,
        facts=tuple(facts),
        statement_structure=XbrlStatementStructureV1(
            parser_input_hash="b" * 64,
            relationships=(),
            roles=(),
            concepts=(),
            occurrences=occurrences,
        ),
    )


@pytest.fixture
def source_report(monkeypatch) -> ArelleParseReportV1:
    report = _report(duplicate_alias=True)
    monkeypatch.setattr(
        held_for_sale_mapping, "Q3_HELD_FOR_SALE_RAW_CONTENT_HASH", "a" * 64
    )
    monkeypatch.setattr(
        held_for_sale_mapping, "Q3_HELD_FOR_SALE_PARSER_INPUT_HASH", "b" * 64
    )
    monkeypatch.setattr(
        held_for_sale_mapping,
        "Q3_HELD_FOR_SALE_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        held_for_sale_mapping,
        "Q3_HELD_FOR_SALE_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    return report


def _map(report: ArelleParseReportV1):
    return map_q3_held_for_sale_assets(
        report,
        source_revision="a" * 40,
        evaluator_id="quarterly-held-for-sale-owner-v1",
        raw_content_hash=held_for_sale_mapping.Q3_HELD_FOR_SALE_RAW_CONTENT_HASH,
        parser_input_hash=report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="c" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "e" * 64,),
    )


def test_q3_held_for_sale_owner_binds_one_consolidated_row_without_claiming_perimeter(
    source_report: ArelleParseReportV1,
):
    decision = _map(source_report)

    assert decision.status == "approved"
    assert decision.value == Decimal("179254")
    assert decision.unit == "iso4217:USD"
    assert decision.instant == PERIOD_END
    assert decision.perimeter_status == "single_observed_asset"
    assert decision.row_evidence is not None
    assert decision.row_evidence.table_index == 5
    assert decision.row_evidence.row_index == 8
    assert decision.row_evidence.alias_table_index == 13
    assert decision.row_evidence.alias_row_index == 37
    assert decision.row_evidence.parent_row_index == 11
    assert decision.row_evidence.alias_value == Decimal("179254")
    assert decision.row_evidence.segment_values == {
        "cvr:AssemblyEquipmentMember": Decimal("0"),
        "cvr:FastenerMember": Decimal("179254"),
    }
    assert decision.mapping is not None
    assert decision.mapping.normalized_field == "held_for_sale_assets"


@pytest.mark.parametrize(
    "report,reason",
    [
        (_report(alias_value="179255"), "MAPPING_Q3_HELD_FOR_SALE_ALIAS_CONFLICT"),
        (_report(fastener_value="179253"), "MAPPING_Q3_HELD_FOR_SALE_SEGMENT_CONFLICT"),
        (
            _report(include_current_assets=False),
            "MAPPING_Q3_HELD_FOR_SALE_CURRENT_ASSETS_PARENT_MISSING",
        ),
        (
            _report(include_current_row=False),
            "MAPPING_Q3_HELD_FOR_SALE_ROW_EVIDENCE_MISSING",
        ),
        (
            _report(parent_row_index=8),
            "MAPPING_Q3_HELD_FOR_SALE_ROW_EVIDENCE_AMBIGUOUS",
        ),
        (
            _report(current_row_text="Assets held for sale 179,255 179,255"),
            "MAPPING_Q3_HELD_FOR_SALE_ROW_EVIDENCE_AMBIGUOUS",
        ),
        (
            _report(change_current={"unit": "xbrli:shares"}),
            "MAPPING_Q3_HELD_FOR_SALE_EVIDENCE_MISSING",
        ),
        (
            _report(change_current={"instant": date(2026, 12, 31)}),
            "MAPPING_Q3_HELD_FOR_SALE_EVIDENCE_MISSING",
        ),
    ],
)
def test_q3_held_for_sale_owner_abstains_when_alias_segment_or_parent_proof_fails(
    monkeypatch,
    report: ArelleParseReportV1,
    reason: str,
):
    monkeypatch.setattr(
        held_for_sale_mapping, "Q3_HELD_FOR_SALE_RAW_CONTENT_HASH", "a" * 64
    )
    monkeypatch.setattr(
        held_for_sale_mapping, "Q3_HELD_FOR_SALE_PARSER_INPUT_HASH", "b" * 64
    )
    monkeypatch.setattr(
        held_for_sale_mapping,
        "Q3_HELD_FOR_SALE_PARSER_FACT_DIGEST",
        fact_semantic_digest(report),
    )
    monkeypatch.setattr(
        held_for_sale_mapping,
        "Q3_HELD_FOR_SALE_VALIDATION_PROFILE_DIGEST",
        report.validation_profile_digest,
    )
    decision = _map(report)

    assert decision.status == "abstain"
    assert decision.reason_codes == (reason,)
    assert decision.mapping is None


def test_q3_held_for_sale_owner_rejects_source_and_cutoff_mismatch(
    source_report: ArelleParseReportV1,
):
    changed_source = map_q3_held_for_sale_assets(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-held-for-sale-owner-v1",
        raw_content_hash="f" * 64,
        parser_input_hash=source_report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(source_report),
        report_artifact_hash="c" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
    )
    after_cutoff = map_q3_held_for_sale_assets(
        source_report,
        source_revision="a" * 40,
        evaluator_id="quarterly-held-for-sale-owner-v1",
        raw_content_hash=held_for_sale_mapping.Q3_HELD_FOR_SALE_RAW_CONTENT_HASH,
        parser_input_hash=source_report.source_content_hash,
        parser_fact_digest=fact_semantic_digest(source_report),
        report_artifact_hash="c" * 64,
        available_at=datetime(2026, 12, 27, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
    )

    assert changed_source.status == "abstain"
    assert changed_source.reason_codes == (
        "MAPPING_Q3_HELD_FOR_SALE_SOURCE_IDENTITY_MISMATCH",
    )
    assert after_cutoff.status == "abstain"
    assert after_cutoff.reason_codes == (
        "MAPPING_Q3_HELD_FOR_SALE_SOURCE_AFTER_CUTOFF",
    )
