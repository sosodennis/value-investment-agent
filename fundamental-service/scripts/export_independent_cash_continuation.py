"""Extend the immutable #639 oracle with its independently frozen annual original."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path
from zipfile import ZipFile

from export_cash_continuation_oracles import (
    ACTIVITIES,
    CASH_ROWS,
    CHANGE,
    CLOSING,
    FX,
    HTML,
    IX,
    OPENING,
    USD,
    cash_field,
    exact_locations,
    expected_period,
    link_arcs,
    read_json,
    sha,
    text,
    write_json,
)

# Financial line identities reviewed against the frozen primary statements and
# #625's independent source rubric. Unsupported alternatives stay in the census.
INCOME_CONCEPTS = {
    "revenue": ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"),
    "cost_of_revenue": ("CostOfRevenue", "CostOfGoodsAndServicesSold"),
    "gross_profit": ("GrossProfit",),
    "operating_income": ("OperatingIncomeLoss",),
    "income_before_tax": (
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    ),
    "income_tax_expense": ("IncomeTaxExpenseBenefit",),
    "net_income": ("NetIncomeLoss",),
}
BALANCE_CONCEPTS = {
    "cash_and_equivalents": ("CashAndCashEquivalentsAtCarryingValue",),
    "operating_current_receivables": ("AccountsReceivableNetCurrent",),
    "inventory": ("InventoryNet",),
    "current_assets": ("AssetsCurrent",),
    "property_plant_and_equipment": ("PropertyPlantAndEquipmentNet",),
    "total_assets": ("Assets",),
    "operating_current_payables": ("AccountsPayableCurrent",),
    "current_liabilities": ("LiabilitiesCurrent",),
    "total_liabilities": ("Liabilities",),
    "total_equity": ("StockholdersEquity",),
    "liabilities_and_equity": ("LiabilitiesAndStockholdersEquity",),
}
EQUITY_CONCEPTS = {
    "assets": "Assets",
    "liabilities": "Liabilities",
    "parent_equity": "StockholdersEquity",
    "permanent_nci": "NonredeemableNoncontrollingInterest",
    "temporary_redeemable_nci": "RedeemableNoncontrollingInterestEquityCarryingAmount",
    "consolidated_permanent_equity": "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "reported_total_liabilities_and_equity": "LiabilitiesAndStockholdersEquity",
}
CASH_COMPOSITION_CONCEPTS = (
    "CashAndCashEquivalentsAtCarryingValue",
    "RestrictedCashAndCashEquivalentsAtCarryingValue",
    "RestrictedCashAndCashEquivalentsNoncurrent",
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
)


def verified_inventory(directory: Path, expected_manifest: str) -> dict:
    manifest_path = directory / "freeze-manifest.json"
    manifest = read_json(manifest_path)
    if (
        sha(manifest_path.read_bytes()) != expected_manifest
        or manifest["production_code_or_helpers_used"]
        or manifest["production_output_read"]
        or manifest["production_rules_tuned"]
    ):
        raise ValueError("the independent source freeze changed")
    identities = {item["path"] for item in manifest["files"]}
    if len(identities) != len(manifest["files"]):
        raise ValueError("the source freeze contains duplicated paths")
    for item in manifest["files"]:
        path = (directory / item["path"]).resolve()
        if not path.is_relative_to(directory.resolve()):
            raise ValueError("the source freeze contains an external path")
        raw = path.read_bytes()
        if len(raw) != item["bytes"] or sha(raw) != item["sha256"]:
            raise ValueError(f"frozen source bytes changed: {item['path']}")
    return manifest


def independent_occurrences(original: bytes, census: list[dict]) -> list[dict]:
    document = ET.fromstring(original)
    node_ids = list(document.iter(IX + "nonFraction"))
    tables = list(document.iter(HTML + "table"))
    locations = {
        node.get("id"): (table_index, row_index)
        for table_index, table in enumerate(tables)
        for row_index, row in enumerate(table.iter(HTML + "tr"))
        for node in row.iter(IX + "nonFraction")
        if node.get("id") is not None
    }
    ids = Counter(node.get("id") for node in node_ids)
    witnesses = []
    for ordinal, (source, node) in enumerate(zip(census, node_ids, strict=True)):
        attrs = source["attributes"]
        identity = source["fact_id"]
        if (
            source["numeric_occurrence_zero_based"] != ordinal
            or identity != node.get("id")
            or attrs != node.attrib
        ):
            raise ValueError("source occurrence differs from the frozen census")
        table, row = locations.get(identity, (None, None))
        if ids[identity] == 1 and (
            table != source["table_index_zero_based"]
            or source["row_text"] is not None
            and row is None
        ):
            raise ValueError(f"physical source occurrence differs: {identity}")
        context = source["context"]
        if context is not None:
            context = {**context, "issuer_id": context["entity_id"]}
        witnesses.append(
            {
                "source_occurrence_index_zero_based": ordinal,
                "fact_id": identity,
                "concept_qname": source["concept_qname"],
                "concept_expanded_qname": source["expanded_qname"],
                "context_ref": attrs.get("contextRef"),
                "context": context,
                "unit": {
                    "unit_id": source["unit"]["unit_id"],
                    "measures": source["unit"]["measures"],
                }
                if source["unit"] is not None
                else None,
                "nil": source["nil"],
                "decimal_value": source["decimal_value"],
                "decimals": source["reported_decimals"],
                "scale": source["reported_scale"],
                "table_index_zero_based": source["table_index_zero_based"],
                "row_index_zero_based": row,
                "hidden": bool(
                    source["ix_hidden_ancestors"] or source["hidden_styles"]
                ),
                "textblock_ancestors": source["textblock_ancestors"],
                "fact_xml_sha256": sha(ET.tostring(node)),
            }
        )
    return witnesses


def eligible(witness: dict, case: dict) -> bool:
    context = witness["context"]
    return bool(
        context
        and context["issuer_id"].zfill(10) == case["cik"]
        and context["entity_scheme"] == "http://www.sec.gov/CIK"
        and not context["dimensions"]
        and not witness["hidden"]
        and not witness["textblock_ancestors"]
        and witness["unit"]
        and [m["expanded_qname"] for m in witness["unit"]["measures"]] == [USD]
    )


def row_answer(
    case: dict,
    witnesses: list[dict],
    statement: str,
    row_id: str,
    period: dict,
    concepts: tuple[str, ...],
    tables: list[int],
    selected_id: str | None = None,
) -> dict:
    candidates = [
        item
        for item in witnesses
        if item["concept_qname"] in concepts
        and item["context"]
        and item["context"]["period"] == period
    ]
    primary = [
        item
        for item in candidates
        if eligible(item, case)
        and item["table_index_zero_based"] in tables
        and (selected_id is None or item["fact_id"] == selected_id)
    ]
    if len(primary) > 1 or any(item["decimal_value"] is None for item in primary):
        raise ValueError(f"the independent primary witness is ambiguous: {row_id}")
    return {
        "row_id": row_id,
        "statement": statement,
        "expected_period": period,
        "source_disclosure_status": (
            "reported_numeric"
            if primary
            else "no_separately_reported_supported_primary_concept_observed"
        ),
        "expected_decimal": primary[0]["decimal_value"] if primary else None,
        "primary_witnesses": primary,
        "all_exact_period_candidate_occurrences": [
            item["source_occurrence_index_zero_based"] for item in candidates
        ],
        "production_admission_status": "not_observed",
    }


def frozen_cash_checks(
    frozen: dict, fields: dict, presentation: bytes, calculation: bytes
) -> tuple[dict, dict]:
    role = frozen["schema_cash_role"][0]["attributes"]["roleURI"]
    subtotal = fields[CHANGE]["concept_qname"]
    links = link_arcs(calculation, role, "calculation")
    required = Counter(
        (fields[row]["concept_qname"], Decimal(1)) for row in (*ACTIVITIES, FX)
    )
    actual = Counter(
        (child, Decimal(arc.get("weight", "NaN")))
        for parent, child, arc in links
        if parent == subtotal
    )
    if required != actual:
        raise ValueError("independent cash subtotal arc inventory differs")
    arcs = link_arcs(presentation, role, "presentation")
    anchor = {}
    for row in (CHANGE, OPENING, CLOSING):
        matches = [
            (parent, arc.get("preferredLabel"))
            for parent, child, arc in arcs
            if child == fields[row]["concept_qname"]
        ]
        if len(matches) != 1:
            raise ValueError(f"independent cash role requires one placement for {row}")
        anchor[row] = {"parent": matches[0][0], "preferred_label": matches[0][1]}
    checks = {
        "cash_categories_to_reported_change": {
            "status": "passed",
            "kind": "activities_with_fx",
        },
        "reported_cash_change": {"status": "unresolved"},
        "cash_rollforward_with_fx": {"status": "unresolved"},
        "opening_cash_composition": {"status": "unresolved"},
        "closing_cash_composition": {"status": "unresolved"},
    }
    with localcontext() as arithmetic:
        arithmetic.prec = 80
        amounts = {
            role: Decimal(record["value_usd"]) for role, record in fields.items()
        }
        if (
            sum(amounts[row] for row in (*ACTIVITIES, FX)) != amounts[CHANGE]
            or amounts[OPENING] + amounts[CHANGE] != amounts[CLOSING]
        ):
            raise ValueError("cash amounts do not reproduce the frozen arithmetic")
    if fields[OPENING]["scope"]["discontinued_operations"] != "including" or (
        fields[CLOSING]["scope"]["discontinued_operations"] != "excluding"
    ):
        raise ValueError(
            "the frozen endpoint populations differ from their definitions"
        )
    return checks, anchor


def export_case(
    case: dict,
    cohort_sha: str,
    freeze: Path,
    archive_path: Path,
    archive_sha: str,
    definitions_path: Path,
    manifest: dict,
) -> tuple[dict, dict, dict]:
    identity = case["case_id"]
    oracle_raw = (freeze / "source-decimal-oracle.json").read_bytes()
    oracle = json.loads(oracle_raw)
    original = (freeze / f"{identity}-original.htm").read_bytes()
    if (
        oracle["case_id"] != identity
        or manifest["case_id"] != identity
        or sha(original) != case["metadata_original_sha256"]
        or len(original) != case["metadata_original_bytes"]
        or oracle["source_receipt"]["sha256"] != sha(original)
        or oracle["source_receipt"]["url"] != case["source_url"]
        or oracle["annual_period"]
        != {"start": case["fiscal_start"], "end": case["fiscal_end"]}
    ):
        raise ValueError("independent source does not bind the frozen cohort case")
    definitions = {
        concept["expanded_qname"]: concept
        for year in read_json(definitions_path)["years"]
        for concept in year["concepts"].values()
    }
    census = json.loads((freeze / "all-numeric-source-occurrences.json").read_bytes())
    if not isinstance(census, list):
        raise ValueError("independent occurrence inventory must be an array")
    witnesses = independent_occurrences(original, census)
    document = ET.fromstring(original)
    tables = list(document.iter(HTML + "table"))
    anchors = {
        "income_statement": [29],
        "balance_sheet": [28],
        "cash_flow": oracle["primary_physical_tables_zero_based"],
    }
    if not text(tables[29]).startswith(
        "Year Ended December 31,202120222023Revenue"
    ) or not text(tables[28]).startswith(
        "As of December 31, 2022As of December 31, 2023AssetsCash and cash equivalents"
    ):
        raise ValueError("the independently reviewed primary table headings changed")
    source = {
        "schema_version": "cash-continuation-independent-source-v1",
        **{
            key: case[key]
            for key in (
                "case_id",
                "cik",
                "accession_number",
                "form",
                "fiscal_start",
                "fiscal_end",
                "cutoff_at",
                "sample_role",
            )
        },
        "cohort_sha256": cohort_sha,
        "independent_original_oracle_sha256": sha(oracle_raw),
        "source": {
            "url": case["source_url"],
            "sha256": sha(original),
            "bytes": len(original),
        },
        "independent_primary_tables": {
            kind: [
                {
                    "table_index_zero_based": index,
                    "table_text_prefix": text(tables[index])[:450],
                }
                for index in indices
            ]
            for kind, indices in anchors.items()
        },
        "no_production_financial_helpers": True,
        "no_production_output_read": True,
    }
    rows = []
    for statement, concepts in (
        ("income_statement", INCOME_CONCEPTS),
        ("balance_sheet", BALANCE_CONCEPTS),
    ):
        period = expected_period(
            CLOSING if statement == "balance_sheet" else CHANGE, case
        )
        for row_id, names in concepts.items():
            rows.append(
                row_answer(
                    case,
                    witnesses,
                    statement,
                    row_id,
                    period,
                    tuple("us-gaap:" + name for name in names),
                    anchors[statement],
                )
            )
    frozen_rows = {row["row_id"]: row for row in oracle["rows"]}
    for row_id in CASH_ROWS:
        answer = frozen_rows[row_id]
        witness = answer["primary_witness"]
        row = row_answer(
            case,
            witnesses,
            "cash_flow",
            row_id,
            expected_period(row_id, case),
            (witness["concept_qname"],),
            anchors["cash_flow"],
            witness["fact_id"],
        )
        if (
            row["expected_decimal"] != answer["expected_decimal"]
            or row["primary_witnesses"][0]["source_occurrence_index_zero_based"]
            != witness["numeric_occurrence_zero_based"]
            or definitions[witness["expanded_qname"]]["definition"]
            != answer["official_definition"]
        ):
            raise ValueError(f"the frozen {row_id} witness or definition changed")
        rows.append(row)
    source.update(required_row_count=len(rows), required_row_expectations=rows)
    members, chosen, locations = exact_locations(original, case, source)
    fields = {row: cash_field(row, chosen[row], definitions) for row in CASH_ROWS}
    archive_raw = archive_path.read_bytes()
    if sha(archive_raw) != archive_sha:
        raise ValueError("supplementary SEC archive differs from its captured digest")
    with ZipFile(archive_path) as archive:
        input_raw = archive.read(case["primary_document"])
        if independent_occurrences(input_raw, census) != witnesses:
            raise ValueError(
                "the archived instance changes an independent source witness"
            )
        graphs = [archive.read(record["filename"]) for record in oracle["cash_graphs"]]
    if [sha(raw) for raw in graphs] != [
        record["source_sha256"] for record in oracle["cash_graphs"]
    ]:
        raise ValueError("supplementary SEC archive changes a frozen official linkbase")
    checks, graph_placements = frozen_cash_checks(oracle, fields, graphs[0], graphs[1])
    composition_index = oracle["composition_physical_table_zero_based"]
    composition = {}
    for instant in (fields[OPENING]["instant"], fields[CLOSING]["instant"]):
        facts = {
            concept: row_answer(
                case,
                witnesses,
                "cash_flow",
                concept,
                {"instant": instant},
                ("us-gaap:" + concept,),
                [composition_index],
            )
            for concept in CASH_COMPOSITION_CONCEPTS
        }
        values = [
            Decimal(facts[concept]["expected_decimal"])
            for concept in CASH_COMPOSITION_CONCEPTS
        ]
        if sum(values[:-1]) != values[-1]:
            raise ValueError("independent supplemental composition arithmetic differs")
        composition[instant] = facts
    source["decimal_arithmetic_observations"] = oracle["independent_decimal_relations"]
    shared = {
        "case_id": identity,
        "issuer_id": case["cik"],
        "accession_number": case["accession_number"],
        "cutoff_at": case["cutoff_at"],
        "raw_content_hash": sha(original),
        "parser_input_hash": sha(input_raw),
    }
    equity = {}
    for role, concept in EQUITY_CONCEPTS.items():
        answer = row_answer(
            case,
            witnesses,
            "balance_sheet",
            role,
            expected_period(CLOSING, case),
            ("us-gaap:" + concept,),
            anchors["balance_sheet"],
        )
        (witness,) = answer["primary_witnesses"]
        equity[role] = {
            "disclosure_status": answer["source_disclosure_status"],
            "concept_qname": witness["concept_qname"],
            "concept_namespace": witness["concept_expanded_qname"][1:].split("}")[0],
            "instant": case["fiscal_end"],
            "context_id": witness["context_ref"],
            "unit_measure": "iso4217:USD",
            "decimals": witness["decimals"],
            "value_usd": witness["decimal_value"],
        }
    amounts = {role: Decimal(item["value_usd"]) for role, item in equity.items()}
    if (
        amounts["liabilities"]
        + amounts["parent_equity"]
        + amounts["permanent_nci"]
        + amounts["temporary_redeemable_nci"]
        != amounts["assets"]
        or amounts["parent_equity"] + amounts["permanent_nci"]
        != amounts["consolidated_permanent_equity"]
        or amounts["reported_total_liabilities_and_equity"] != amounts["assets"]
    ):
        raise ValueError("source equity scopes do not reproduce the required relations")
    relation = {
        "schema_version": "cash-continuation-independent-relations-v1",
        "case_id": identity,
        "cohort_sha256": cohort_sha,
        "source_oracle_sha256": sha(oracle_raw),
        "financial_expectations_source": "frozen_independent_XML_Decimal_taxonomy_and_SEC_linkbase",
        "cash": {
            **shared,
            "original_sec_accepted_at": case["accepted_at"],
            "period_start": case["fiscal_start"],
            "period_end": case["fiscal_end"],
            "continuation_member_indices": members,
            "fields": fields,
            "checks": checks,
        },
        "equity": {**shared, "instant": case["fiscal_end"], "facts": equity},
        "additional_predicates": {
            "cash_current_proof_status": "proved",
            "cash_missing_required_rows": [],
            "cash_relation_states": checks,
            "equity_proof_status": "proved",
            "parent_equity_definition": "parent-excluding-nci-and-temporary-equity",
            "equity_component_scope_multiset": [
                ["liabilities"],
                ["parent_permanent"],
                ["nci_permanent"],
                ["nci_temporary"],
            ],
            "equity_absent_reported_scopes": ["parent_temporary"],
            "equity_reported_zero_disclosure_count": 0,
            "equity_excluded_nil_disclosure_count": 1,
            "equity_corroboration_count": 2,
            "current_quality_status": "provisional",
            "activated": False,
            "valuation_eligibility": "not_evaluated",
        },
        "unmeasured_or_unapproved": [
            "cost",
            "guard_controls",
            "final_cohort_acceptance",
        ],
    }
    review = {
        "source_sha256": sha(original),
        "archive_sha256": archive_sha,
        "parser_input_hash": sha(input_raw),
        "presentation_linkbase_sha256": sha(graphs[0]),
        "calculation_linkbase_sha256": sha(graphs[1]),
        "source_occurrence_reviews": locations,
        "frozen_cash_graph_anchor_placements": graph_placements,
        "relation_states": checks,
        "independent_scope_review": oracle["semantic_review"],
        "composition_table_index": composition_index,
        "composition_source_occurrences": composition,
        "composition_review": "The separate note role proves its own total. The opening note total excludes disposal and discontinued cash while the primary opening includes both. The closing note reports the same excluded-population total. It uses RestrictedCashAndCashEquivalentsAtCarryingValue and RestrictedCashAndCashEquivalentsNoncurrent at the component rows. The bounded composition check requires independently supported component identities.",
        "independent_source_oracle_sha256": sha(oracle_raw),
    }
    return source, relation, review


def export(
    cohort_path: Path,
    freeze: Path,
    seen: Path,
    archive: Path,
    archive_sha: str,
    definitions: Path,
    output: Path,
) -> None:
    cohort = read_json(cohort_path)
    cohort_sha = sha(cohort_path.read_bytes())
    manifest = verified_inventory(freeze, cohort["independent_freeze_sha256"])
    (case_id,) = cohort["independent_case_ids"]
    (case,) = [record for record in cohort["cases"] if record["case_id"] == case_id]
    source, relation, review = export_case(
        case, cohort_sha, freeze, archive, archive_sha, definitions, manifest
    )
    output.mkdir(parents=True, exist_ok=True)
    for segment, extra, field, metadata in (
        (
            "source",
            source,
            "path",
            {
                "independent_original_oracle_sha256": source[
                    "independent_original_oracle_sha256"
                ],
                "source_sha256": source["source"]["sha256"],
            },
        ),
        (
            "relations",
            relation,
            "file",
            {
                "source_oracle_sha256": relation["source_oracle_sha256"],
                "cash_supported": True,
                "equity_supported": True,
            },
        ),
    ):
        former = seen / segment / "index.json"
        index = read_json(former)
        if index["cohort_sha256"] != cohort_sha:
            raise ValueError("the five-case index differs from the frozen cohort")
        folder = output / segment
        folder.mkdir(exist_ok=True)
        entries = {item["case_id"]: item for item in index["cases"]}
        for item in entries.values():
            raw = (former.parent / item[field]).read_bytes()
            if sha(raw) != item["sha256"]:
                raise ValueError("prior-case oracle bytes changed")
            path = folder / item[field]
            if not path.exists():
                with path.open("xb") as handle:
                    handle.write(raw)
            elif path.read_bytes() != raw:
                raise ValueError("refusing to overwrite prior-case oracle bytes")
        filename = f"{case_id}.json"
        entries[case_id] = {
            "case_id": case_id,
            field: filename,
            "sha256": write_json(folder / filename, extra),
            **metadata,
        }
        write_json(
            folder / "index.json",
            {
                **index,
                "independent_source_freeze_sha256": cohort["independent_freeze_sha256"],
                "prior_five_case_index_sha256": sha(former.read_bytes()),
                "cases": [entries[record["case_id"]] for record in cohort["cases"]],
            },
        )
    former_review = read_json(seen / "source-review.json")
    write_json(
        output / "source-review.json",
        {
            **former_review,
            "schema_version": "cash-continuation-six-case-source-review-v1",
            "independent_case_exported": True,
            "cases": {**former_review["cases"], case_id: review},
        },
    )
    # The manifest publishes only hashes and metadata. HTTP capture receipts stay in the retained local input.
    write_json(
        output / "independent-freeze-inventory.json",
        {
            "freeze_manifest_sha256": cohort["independent_freeze_sha256"],
            "verified_file_count": len(manifest["files"]),
            **{
                key: manifest[key]
                for key in (
                    "base_commit",
                    "case_id",
                    "frozen_at",
                    "protocol",
                    "files",
                    "production_code_or_helpers_used",
                    "production_output_read",
                    "production_rules_tuned",
                )
            },
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cohort", "freeze", "seen", "archive", "definitions", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--archive-sha256", required=True)
    args = parser.parse_args()
    export(
        args.cohort,
        args.freeze,
        args.seen,
        args.archive,
        args.archive_sha256,
        args.definitions,
        args.output,
    )


if __name__ == "__main__":
    main()
