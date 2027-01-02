"""Source-bound CVR Q3 asset-perimeter mapping decisions."""

from datetime import UTC, date, datetime
from decimal import Decimal

import fundamental_service.q3_asset_perimeter_mapping as asset_mapping
from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    fact_semantic_digest,
)
from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.serialization import sha256_digest
from fundamental_service.xbrl_statement_structure import (
    XbrlFactOccurrenceV1,
    XbrlStatementCellV1,
    XbrlStatementRowV1,
    XbrlStatementStructureV1,
    XbrlStatementSurfaceV1,
)


SOURCE_REVISION = "a" * 40
RAW_HASH = "b" * 64
PARSER_INPUT_HASH = "c" * 64
CUTOFF = datetime(2026, 12, 26, 8, 30, tzinfo=UTC)
PERIOD_END = date(2026, 9, 30)
AR_ALLOWANCE_CONCEPT = "us-gaap:AllowanceForDoubtfulAccountsReceivableCurrent"

BALANCE_SHEET_ROWS = {
    4: ("Cash and cash equivalents", "us-gaap:CashAndCashEquivalentsAtCarryingValue"),
    5: ("Accounts receivable", "us-gaap:AccountsReceivableNetCurrent"),
    6: ("Contract assets", "us-gaap:ContractWithCustomerAssetNetCurrent"),
    7: ("Inventories, net", "us-gaap:InventoryNet"),
    8: (
        "Assets held for sale",
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroupCurrent",
    ),
    9: ("Income taxes receivable", "us-gaap:PrepaidTaxes"),
    10: ("Other current assets", "us-gaap:OtherAssetsCurrent"),
    11: ("Total current assets", "us-gaap:AssetsCurrent"),
    12: ("Property, plant and equipment, net", "us-gaap:PropertyPlantAndEquipmentNet"),
    13: ("Deferred income taxes, net", "us-gaap:DeferredIncomeTaxAssetsNet"),
    14: (
        "Operating lease right-of-use asset, net",
        "us-gaap:OperatingLeaseRightOfUseAsset",
    ),
    15: ("Deposits with vendors", "cvr:DepositsWithVendorsNoncurrent"),
    16: ("Total assets", "us-gaap:Assets"),
}


def _report(monkeypatch, *, missing_row: int | None = None, conflict: bool = False):
    values = {
        "us-gaap:CashAndCashEquivalentsAtCarryingValue": "633933",
        "us-gaap:AccountsReceivableNetCurrent": "4906713",
        "us-gaap:ContractWithCustomerAssetNetCurrent": "13907",
        "us-gaap:InventoryNet": "6731913",
        "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroupCurrent": "179254",
        "us-gaap:PrepaidTaxes": "602",
        "us-gaap:OtherAssetsCurrent": "516285",
        "us-gaap:AssetsCurrent": "12982607",
        "us-gaap:PropertyPlantAndEquipmentNet": "9116403",
        "us-gaap:DeferredIncomeTaxAssetsNet": "1001242",
        "us-gaap:OperatingLeaseRightOfUseAsset": "322197",
        "cvr:DepositsWithVendorsNoncurrent": "43970",
        "us-gaap:Assets": "23466419",
    }
    facts = [
        ParsedXbrlFactV1(
            concept=concept,
            namespace_uri=(
                "http://chicagorivet.com/20260930"
                if concept.startswith("cvr:")
                else "http://fasb.org/us-gaap/2026"
            ),
            value=value,
            context_id="balance-sheet-q3",
            unit="iso4217:USD",
            decimals="0",
            entity_scheme="http://www.sec.gov/CIK",
            entity_identifier="0000019871",
            instant=PERIOD_END,
            is_numeric=True,
            consolidation_scope="consolidated",
            security_scope="unspecified",
        )
        for concept, value in values.items()
    ]
    contract_asset = next(
        fact
        for fact in facts
        if fact.concept == "us-gaap:ContractWithCustomerAssetNetCurrent"
    )
    facts.append(contract_asset.model_copy(update={"decimals": "INF"}))
    facts.extend(
        (
            ParsedXbrlFactV1(
                concept="us-gaap:AllowanceForDoubtfulAccountsReceivableCurrent",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="128188",
                context_id="receivable-allowance-q3",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                is_numeric=True,
                consolidation_scope="consolidated",
                security_scope="unspecified",
            ),
            ParsedXbrlFactV1(
                concept="us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="179254",
                context_id="held-for-sale-fastener",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                dimensions=(
                    ("us-gaap:StatementBusinessSegmentsAxis", "cvr:FastenerMember"),
                ),
                is_numeric=True,
                consolidation_scope="segmented",
                security_scope="segmented",
            ),
            ParsedXbrlFactV1(
                concept="us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="0",
                context_id="held-for-sale-assembly-equipment",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                dimensions=(
                    (
                        "us-gaap:StatementBusinessSegmentsAxis",
                        "cvr:AssemblyEquipmentMember",
                    ),
                ),
                is_numeric=True,
                consolidation_scope="segmented",
                security_scope="segmented",
            ),
            ParsedXbrlFactV1(
                concept="us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="179254",
                context_id="held-for-sale-consolidated-alias",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                is_numeric=True,
                consolidation_scope="consolidated",
                security_scope="unspecified",
            ),
            ParsedXbrlFactV1(
                concept="us-gaap:OtherAssets",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="2532136",
                context_id="other-assets-unallocated-segment",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                dimensions=(
                    (
                        "us-gaap:StatementBusinessSegmentsAxis",
                        "cvr:UnallocatedCorporateMember",
                    ),
                ),
                is_numeric=True,
                consolidation_scope="segmented",
                security_scope="segmented",
            ),
            ParsedXbrlFactV1(
                concept="us-gaap:OtherAssets",
                namespace_uri="http://fasb.org/us-gaap/2026",
                value="2532136",
                context_id="other-assets-consolidated-alias",
                unit="iso4217:USD",
                decimals="0",
                entity_scheme="http://www.sec.gov/CIK",
                entity_identifier="0000019871",
                instant=PERIOD_END,
                is_numeric=True,
                consolidation_scope="consolidated",
                security_scope="unspecified",
            ),
        )
    )
    if conflict:
        facts.append(
            facts[0].model_copy(
                update={
                    "value": "633934",
                    "context_id": "conflicting-cash",
                }
            )
        )

    digest = fact_semantic_digest(
        ArelleParseReportV1(
            filing_path="/retained/cvr-q3.htm",
            parser_version="2.47.4",
            taxonomy_version="us-gaap-2026",
            validation_profile=(
                profile := ArelleValidationProfileV1(profile_id="sec-efm-us-gaap-v1")
            ),
            validation_profile_digest=profile.digest(),
            parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
            offline=True,
            source_content_hash=PARSER_INPUT_HASH,
            facts=tuple(facts),
        )
    )
    monkeypatch.setattr(asset_mapping, "Q3_ASSET_RAW_CONTENT_HASH", RAW_HASH)
    monkeypatch.setattr(asset_mapping, "Q3_ASSET_PARSER_INPUT_HASH", PARSER_INPUT_HASH)
    monkeypatch.setattr(asset_mapping, "Q3_ASSET_PARSER_FACT_DIGEST", digest)
    monkeypatch.setattr(
        asset_mapping,
        "Q3_ASSET_VALIDATION_PROFILE_DIGEST",
        profile.digest(),
    )

    row_indices_by_concept = {
        concept: index for index, (_, concept) in BALANCE_SHEET_ROWS.items()
    }
    occurrences = []
    for index, fact in enumerate(facts):
        row_index = row_indices_by_concept.get(fact.concept)
        table_path = "/html/body/table"
        if fact.concept == contract_asset.concept and fact.decimals == "INF":
            occurrences.append(
                XbrlFactOccurrenceV1(
                    fact_digest=sha256_digest(fact),
                    concept=fact.concept,
                    context_id=fact.context_id,
                    document_name="cvr-q3.htm",
                    document_hash=RAW_HASH,
                    element_path="/html/body/hidden/contract-asset",
                    element_id=None,
                    table_path=None,
                    row_path=None,
                    table_index=None,
                    row_index=None,
                    row_text="",
                    hidden=True,
                )
            )
            continue
        if fact.concept == AR_ALLOWANCE_CONCEPT:
            row_index = 5
        elif fact.concept in {
            "us-gaap:AssetsHeldForSaleNotPartOfDisposalGroup",
            "us-gaap:OtherAssets",
        }:
            row_index = 2
            table_path = "/html/body/segment-table"
        elif row_index is None:
            row_index = 0
        element_path = f"/html/body/table/row-{row_index}/fact-{index}"
        occurrences.append(
            XbrlFactOccurrenceV1(
                fact_digest=sha256_digest(fact),
                concept=fact.concept,
                context_id=fact.context_id,
                document_name="cvr-q3.htm",
                document_hash=RAW_HASH,
                element_path=element_path,
                element_id=None,
                table_path=table_path,
                row_path=f"/html/body/table/row-{row_index}",
                table_index=5,
                row_index=row_index,
                row_text="asset row",
                hidden=False,
            )
        )
    surface_rows = []
    for row_index in range(17):
        matching_facts = tuple(
            sha256_digest(fact)
            for fact in facts
            if any(
                occurrence.row_index == row_index
                and occurrence.fact_digest == sha256_digest(fact)
                for occurrence in occurrences
            )
        )
        label = BALANCE_SHEET_ROWS.get(row_index, ("", ""))[0]
        if missing_row == row_index:
            label = "unclassified asset"
        surface_rows.append(
            XbrlStatementRowV1(
                document_name="cvr-q3.htm",
                document_hash=RAW_HASH,
                table_path="/html/body/table",
                row_path=f"/html/body/table/row-{row_index}",
                row_index=row_index,
                cells=(
                    XbrlStatementCellV1(
                        cell_path=f"/html/body/table/row-{row_index}/label",
                        column_index=0,
                        colspan=1,
                        rowspan=1,
                        text=label,
                        unmapped_text=(),
                        fact_digests=(),
                        nil_fact_digests=(),
                        hidden=False,
                        nested_table=False,
                    ),
                    XbrlStatementCellV1(
                        cell_path=f"/html/body/table/row-{row_index}/value",
                        column_index=1,
                        colspan=1,
                        rowspan=1,
                        text="0"
                        if row_index in row_indices_by_concept.values()
                        else "",
                        unmapped_text=(),
                        fact_digests=matching_facts,
                        nil_fact_digests=(),
                        hidden=False,
                        nested_table=False,
                    ),
                ),
            )
        )
    structure = XbrlStatementStructureV1(
        parser_input_hash=PARSER_INPUT_HASH,
        relationships=(),
        roles=(),
        concepts=(),
        occurrences=tuple(occurrences),
        surface_evidence=XbrlStatementSurfaceV1(
            parser_input_hash=PARSER_INPUT_HASH,
            rows=tuple(surface_rows),
        ),
    )
    return ArelleParseReportV1(
        filing_path="/retained/cvr-q3.htm",
        parser_version="2.47.4",
        taxonomy_version="us-gaap-2026",
        validation_profile=profile,
        validation_profile_digest=profile.digest(),
        parsed_at=datetime(2026, 12, 26, 8, 30, tzinfo=UTC),
        offline=True,
        source_content_hash=PARSER_INPUT_HASH,
        facts=tuple(facts),
        statement_structure=structure,
    )


def test_registered_cvr_q3_asset_perimeter_returns_source_bound_range(monkeypatch):
    report = _report(monkeypatch)

    decision = asset_mapping.map_q3_asset_perimeter(
        report,
        source_revision=SOURCE_REVISION,
        evaluator_id="quarterly-asset-perimeter-owner-v1",
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_INPUT_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="d" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "d" * 64,),
    )

    assert decision.status == "approved", decision.reason_codes
    assert decision.perimeter_status == "source_population_reconciled_bounded"
    assert decision.accession_number == "0000019871-26-000025"
    assert decision.raw_content_hash == RAW_HASH
    assert decision.parser_input_hash == PARSER_INPUT_HASH
    assert decision.period_end == PERIOD_END
    assert decision.unit == "iso4217:USD"
    assert decision.non_operating_assets_carrying_amount_lower_bound == Decimal("0")
    assert decision.non_operating_assets_carrying_amount_upper_bound == Decimal(
        "1741353"
    )
    assert {row.row_index for row in decision.rows} == set(range(4, 17))
    assert len(decision.evidence_refs) >= len(decision.rows)
    assert all(row.source_fact_digests for row in decision.rows)

    other_current_assets = next(row for row in decision.rows if row.row_index == 10)
    assert other_current_assets.disposition == "bounded_unresolved"
    assert other_current_assets.overlap_roles == ("operating_working_capital",)
    assert other_current_assets.non_operating_carrying_amount_upper_bound == Decimal(
        "516285"
    )
    assert other_current_assets.non_operating_carrying_amount_lower_bound == Decimal(
        "0"
    )

    contract_assets = next(row for row in decision.rows if row.row_index == 6)
    assert len(contract_assets.source_fact_digests) == 1
    assert len(contract_assets.supporting_fact_digests) == 1
    assert contract_assets.reported_decimals == ("0", "INF")
    receivables = next(row for row in decision.rows if row.row_index == 5)
    assert len(receivables.supporting_fact_digests) == 1

    segment_residual = decision.segment_other_assets_residual
    assert segment_residual.amount == Decimal("2532136")
    assert segment_residual.disposition == "subtotal_alias"
    assert "cash_and_equivalents" in segment_residual.overlap_roles
    assert "other_current_assets" in segment_residual.overlap_roles


def test_asset_perimeter_abstains_when_statement_row_is_missing(monkeypatch):
    report = _report(monkeypatch, missing_row=10)

    decision = asset_mapping.map_q3_asset_perimeter(
        report,
        source_revision=SOURCE_REVISION,
        evaluator_id="quarterly-asset-perimeter-owner-v1",
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_INPUT_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="d" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "d" * 64,),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_ASSET_STATEMENT_ROW_UNCLASSIFIED",)


def test_asset_perimeter_abstains_on_conflicting_consolidated_balance(monkeypatch):
    report = _report(monkeypatch, conflict=True)

    decision = asset_mapping.map_q3_asset_perimeter(
        report,
        source_revision=SOURCE_REVISION,
        evaluator_id="quarterly-asset-perimeter-owner-v1",
        raw_content_hash=RAW_HASH,
        parser_input_hash=PARSER_INPUT_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="d" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "d" * 64,),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_ASSET_OBSERVATION_CONFLICT",)


def test_asset_perimeter_never_uses_an_older_or_changed_original(monkeypatch):
    report = _report(monkeypatch)

    decision = asset_mapping.map_q3_asset_perimeter(
        report,
        source_revision=SOURCE_REVISION,
        evaluator_id="quarterly-asset-perimeter-owner-v1",
        raw_content_hash="e" * 64,
        parser_input_hash=PARSER_INPUT_HASH,
        parser_fact_digest=fact_semantic_digest(report),
        report_artifact_hash="d" * 64,
        available_at=datetime(2026, 11, 6, 16, 31, 34, tzinfo=UTC),
        cutoff_at=CUTOFF,
        artifact_ids=("sec-parser-action-report-v1:" + "d" * 64,),
    )

    assert decision.status == "abstain"
    assert decision.reason_codes == ("MAPPING_Q3_ASSET_SOURCE_IDENTITY_MISMATCH",)
