"""Bind independent #625 cash source evidence to the #639 cohort.

Source, archive, and taxonomy inputs come from frozen independent records.
This exporter does not import the statement service or read publication output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

HTML = "{http://www.w3.org/1999/xhtml}"
IX = "{http://www.xbrl.org/2013/inlineXBRL}"
LINK = "{http://www.xbrl.org/2003/linkbase}"
XLINK = "{http://www.w3.org/1999/xlink}"
USD = "{http://www.xbrl.org/2003/iso4217}USD"
ACTIVITIES = ("operating_cash_flow", "investing_cash_flow", "financing_cash_flow")
FX = "effect_of_exchange_rates_on_cash"
CHANGE = "net_change_in_cash"
OPENING = "cash_flow_beginning_balance"
CLOSING = "cash_flow_ending_balance"
CASH_ROWS = (*ACTIVITIES, FX, CHANGE, OPENING, CLOSING)
TREATMENTS = {
    "explicitly_including": "including",
    "explicitly_excluding": "excluding",
    "attributable_to_continuing_operation": "excluding",
    "not_specified": "not_specified",
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_bytes())


def write_json(path: Path, value: dict) -> str:
    data = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError(
                f"refusing to replace a different oracle artifact at {path}"
            ) from None
    return sha(data)


def text(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def member_cells(table: ET.Element) -> list[tuple[int, int, int, ET.Element]]:
    """Lay out source HTML cells using physical rowspan and colspan coordinates."""
    occupied: dict[int, int] = {}
    cells = []
    for row_index, row in enumerate(table.iter(HTML + "tr")):
        column = 0
        for cell in row:
            if cell.tag not in {HTML + "td", HTML + "th"}:
                continue
            width = int(cell.get("colspan", "1"))
            height = int(cell.get("rowspan", "1"))
            if not 1 <= width <= 1000 or not 1 <= height <= 1000:
                raise ValueError("invalid cell span in original")
            while any(
                occupied.get(c, -1) >= row_index for c in range(column, column + width)
            ):
                column += 1
            end = column + width
            cells.append((row_index, column, end, cell))
            for c in range(column, end):
                occupied[c] = row_index + height - 1
            column = end
    return cells


def expected_period(role: str, case: dict) -> dict:
    if role == OPENING:
        return {
            "instant": (
                date.fromisoformat(case["fiscal_start"]) - timedelta(days=1)
            ).isoformat()
        }
    if role == CLOSING:
        return {"instant": case["fiscal_end"]}
    return {"startDate": case["fiscal_start"], "endDate": case["fiscal_end"]}


def exact_locations(
    html: bytes, case: dict, oracle: dict
) -> tuple[list[int], dict[str, dict], dict]:
    if (
        sha(html) != case["metadata_original_sha256"]
        or sha(html) != oracle["source"]["sha256"]
    ):
        raise ValueError("original XML bytes differ from the frozen source")
    root = ET.fromstring(html)
    tables = list(root.iter(HTML + "table"))
    members = [
        item["table_index_zero_based"]
        for item in oracle["independent_primary_tables"]["cash_flow"]
    ]
    if len(members) < 2 or members != sorted(set(members)):
        raise ValueError(
            "the independent oracle must identify ordered distinct cash members"
        )
    year = case["fiscal_end"][:4]
    annual_columns = {}
    physical: dict[str, list[tuple[int, int, int, int, ET.Element]]] = {}
    element_ids = Counter(node.get("id") for node in root.iter(IX + "nonFraction"))
    for table_index in members:
        cells = member_cells(tables[table_index])
        first_value = min(
            row
            for row, _, _, cell in cells
            if cell.find(".//" + IX + "nonFraction") is not None
        )
        headers = [
            (row, start, end)
            for row, start, end, cell in cells
            if row < first_value and text(cell) == year
        ]
        if len(headers) != 1:
            raise ValueError(
                f"cash member {table_index} lacks a unique printed annual column"
            )
        annual_columns[table_index] = headers[0]
        for row, start, end, cell in cells:
            for node in cell.iter(IX + "nonFraction"):
                element_id = node.get("id")
                if element_id is not None:
                    physical.setdefault(element_id, []).append(
                        (table_index, row, start, end, node)
                    )

    chosen, reviewed = {}, {}
    for row in oracle["required_row_expectations"]:
        role = row["row_id"]
        if row["statement"] != "cash_flow":
            continue
        period = expected_period(role, case)
        if (
            row["expected_period"] != period
            or row["source_disclosure_status"] != "reported_numeric"
        ):
            raise ValueError(
                f"{role} lacks the required independent numeric observation"
            )
        selections, attempts = [], []
        for witness in row["primary_witnesses"]:
            element_id = witness["fact_id"]
            locations = physical.get(element_id, [])
            if element_ids[element_id] != 1 or len(locations) != 1:
                raise ValueError(f"{role} lacks one source element at {element_id}")
            table, row_index, cell_start, cell_end, node = locations[0]
            header_row, annual_start, annual_end = annual_columns[table]
            amount = Decimal(witness["decimal_value"])
            if (
                table != witness["table_index_zero_based"]
                or row_index != witness["row_index_zero_based"]
                or sha(ET.tostring(node)) != witness["fact_xml_sha256"]
                or node.get("name") != witness["concept_qname"]
                or node.get("contextRef") != witness["context_ref"]
                or node.get("decimals") != witness["decimals"]
                or witness["context"]["period"] != period
                or witness["context"]["dimensions"]
                or witness["context"]["issuer_id"].zfill(10) != case["cik"]
                or witness["context"]["entity_scheme"] != "http://www.sec.gov/CIK"
                or [unit["expanded_qname"] for unit in witness["unit"]["measures"]]
                != [USD]
                or witness["nil"]
                or witness["hidden"]
                or witness["textblock_ancestors"]
                or not amount.is_finite()
                or amount != Decimal(row["expected_decimal"])
            ):
                raise ValueError(
                    f"{role} has a changed or ineligible frozen source witness"
                )
            in_annual_column = annual_start <= cell_start < cell_end <= annual_end
            attempts.append(
                {
                    "element_id": element_id,
                    "table_index": table,
                    "row_index": row_index,
                    "source_cell_span": [cell_start, cell_end],
                    "annual_header_row": header_row,
                    "annual_column_span": [annual_start, annual_end],
                    "in_annual_column": in_annual_column,
                }
            )
            if in_annual_column:
                selections.append(witness)
        if len(selections) != 1:
            raise ValueError(
                f"{role} lacks a unique frozen occurrence in its annual column"
            )
        chosen[role] = selections[0]
        reviewed[role] = attempts
    if set(chosen) != set(CASH_ROWS):
        raise ValueError("expected exactly seven current-period cash rows")
    return members, chosen, reviewed


def cash_field(role: str, witness: dict, definitions: dict[str, dict]) -> dict:
    namespace, _, name = witness["concept_expanded_qname"][1:].partition("}")
    definition = definitions[witness["concept_expanded_qname"]]
    treatments = definition["bounded_definition_claims"]
    scope = (
        {
            "kind": "activity",
            "activity": role.removesuffix("_cash_flow"),
            "discontinued_operations": TREATMENTS[
                treatments["discontinued_operations_treatment"]
            ],
        }
        if role in ACTIVITIES
        else {
            "kind": "cash_measure",
            "measure": "exchange_effect"
            if role == FX
            else "reported_change"
            if role == CHANGE
            else "balance",
            "restricted_cash": "including"
            if "RestrictedCash" in name
            else "not_specified",
            "disposal_group": TREATMENTS[treatments["disposal_group_treatment"]],
            "discontinued_operations": TREATMENTS[
                treatments["discontinued_operations_treatment"]
            ],
        }
    )
    period = witness["context"]["period"]
    return {
        "status": "reported",
        "concept_qname": witness["concept_qname"],
        "concept_namespace": namespace,
        "context_id": witness["context_ref"],
        "value_usd": witness["decimal_value"],
        "decimals": witness["decimals"],
        "unit": "iso4217:USD",
        "dimensions": [],
        "period_start": period.get("startDate"),
        "period_end": period.get("endDate"),
        "instant": period.get("instant"),
        "scope": scope,
        "source_occurrences": [
            {
                "element_id": witness["fact_id"],
                "table_index": witness["table_index_zero_based"],
                "row_index": witness["row_index_zero_based"],
            }
        ],
    }


def link_arcs(raw: bytes, role: str, kind: str) -> list[tuple[str, str, ET.Element]]:
    root = ET.fromstring(raw)
    links = [
        link
        for link in root.iter(LINK + kind + "Link")
        if link.get(XLINK + "role") == role
    ]
    if len(links) != 1:
        raise ValueError(
            f"expected one {kind} link for the independently reviewed cash role"
        )
    link = links[0]
    locators = {
        item.get(XLINK + "label"): item.get(XLINK + "href", "")
        .rpartition("#")[2]
        .replace("_", ":", 1)
        for item in link.findall(LINK + "loc")
    }
    return [
        (locators[arc.get(XLINK + "from")], locators[arc.get(XLINK + "to")], arc)
        for arc in link.findall(LINK + kind + "Arc")
    ]


def relation_checks(
    fields: dict[str, dict], presentation: bytes, calculation: bytes, role: str
) -> dict:
    subtotal = fields[CHANGE]["concept_qname"]
    expected_components = Counter(
        (fields[key]["concept_qname"], Decimal(1)) for key in (*ACTIVITIES, FX)
    )
    arcs = link_arcs(calculation, role, "calculation")
    if (
        Counter(
            (child, Decimal(arc.get("weight", "NaN")))
            for parent, child, arc in arcs
            if parent == subtotal
        )
        != expected_components
    ):
        raise ValueError(
            "independent calculation linkbase differs from the four-operand subtotal"
        )
    paths = link_arcs(presentation, role, "presentation")
    for key, label in (
        (CHANGE, "totalLabel"),
        (OPENING, "periodStartLabel"),
        (CLOSING, "periodEndLabel"),
    ):
        if (
            sum(
                child == fields[key]["concept_qname"]
                and arc.get("preferredLabel")
                == "http://www.xbrl.org/2003/role/" + label
                for _, child, arc in paths
            )
            != 1
        ):
            raise ValueError(f"{key} lacks a unique matching linkbase label")
    amounts = {key: Decimal(value["value_usd"]) for key, value in fields.items()}
    if sum((amounts[key] for key in (*ACTIVITIES, FX)), Decimal(0)) != amounts[CHANGE]:
        raise ValueError("independent Decimal subtotal differs")
    boundary, change, fx = (fields[key]["scope"] for key in (OPENING, CHANGE, FX))
    if boundary != fields[CLOSING]["scope"]:
        raise ValueError("the independently reviewed opening and closing scopes differ")
    # A continuing-operation boundary cannot establish a change including discontinued operations.
    compatible = boundary["discontinued_operations"] == fx[
        "discontinued_operations"
    ] and (
        change["discontinued_operations"]
        in (boundary["discontinued_operations"], "not_specified")
    )
    if compatible and amounts[OPENING] + amounts[CHANGE] != amounts[CLOSING]:
        raise ValueError("independent Decimal endpoint rollforward differs")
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
    if compatible:
        for name in ("reported_cash_change", "cash_rollforward_with_fx"):
            checks[name] = {"status": "passed", "kind": name}
    return checks


def retained_case(
    case: dict, old_cohort: dict, baseline: Path
) -> tuple[dict, dict, dict, str]:
    identity = case["case_id"]
    old_case = next(item for item in old_cohort["cases"] if item["case_id"] == identity)
    for key in (
        "cik",
        "accession_number",
        "form",
        "fiscal_start",
        "fiscal_end",
        "cutoff_at",
        "accepted_at",
        "metadata_original_sha256",
    ):
        if old_case[key] != case[key]:
            raise ValueError(f"{identity} differs from the original cohort on {key}")
    index = read_json(baseline / "oracle" / "index.json")
    entry = next(item for item in index["cases"] if item["case_id"] == identity)
    source_raw = (baseline / "oracle" / entry["path"]).read_bytes()
    relations = read_json(baseline / "relations" / "index.json")
    relation_entry = next(
        item for item in relations["cases"] if item["case_id"] == identity
    )
    relation_raw = (baseline / "relations" / relation_entry["file"]).read_bytes()
    source, relation = json.loads(source_raw), json.loads(relation_raw)
    if (
        sha(source_raw) != entry["sha256"]
        or sha(relation_raw) != relation_entry["sha256"]
        or entry["source_sha256"] != case["metadata_original_sha256"]
        or source["independent_original_oracle_sha256"]
        != entry["independent_original_oracle_sha256"]
        or relation["source_oracle_sha256"]
        != entry["independent_original_oracle_sha256"]
        or relation_entry["source_oracle_sha256"]
        != entry["independent_original_oracle_sha256"]
        or not source["no_production_financial_helpers"]
        or not source["no_production_output_read"]
        or source["required_row_count"] != 25
        or len(source["required_row_expectations"]) != 25
    ):
        raise ValueError(f"{identity} differs from its frozen #625 oracle index")
    return source, relation, entry, sha(relation_raw)


def export_seen(
    cohort_path: Path,
    baseline: Path,
    original_dir: Path,
    definitions_path: Path,
    archives: dict[str, tuple[Path, str]],
    output: Path,
) -> None:
    cohort = read_json(cohort_path)
    cohort_sha = sha(cohort_path.read_bytes())
    baseline_path = baseline / "issue625-cohort.json"
    if sha(baseline_path.read_bytes()) != cohort["retained_baseline_cohort_sha256"]:
        raise ValueError("retained baseline cohort differs from the declared input")
    old_cohort = read_json(baseline_path)
    definitions = {
        concept["expanded_qname"]: concept
        for year in read_json(definitions_path)["years"]
        for concept in year["concepts"].values()
    }
    seen = set(cohort["development_case_ids"]) | set(cohort["control_case_ids"])
    if set(archives) != set(cohort["development_case_ids"]):
        raise ValueError("supply one pinned archive for each seen continuation case")
    source_entries, relation_entries, reviews = [], [], {}
    for case in cohort["cases"]:
        identity = case["case_id"]
        if identity not in seen:
            continue
        source, relation, original_entry, relation_sha = retained_case(
            case, old_cohort, baseline
        )
        source["cohort_sha256"] = cohort_sha
        relation["cohort_sha256"] = cohort_sha
        if identity in archives:
            html = (original_dir / f"{identity}-original.htm").read_bytes()
            members, selected, location_review = exact_locations(html, case, source)
            fields = {
                role: cash_field(role, selected[role], definitions)
                for role in CASH_ROWS
            }
            archive, archive_sha = archives[identity]
            if sha(archive.read_bytes()) != archive_sha:
                raise ValueError(
                    "retained SEC archive differed from its content address"
                )
            member_name = case["primary_document"]
            file_stem = member_name.rsplit(".", 1)[0]
            with ZipFile(archive) as package:
                parser_hash = sha(package.read(member_name))
                presentation = package.read(file_stem + "_pre.xml")
                calculation = package.read(file_stem + "_cal.xml")
            if relation["equity"]["parser_input_hash"] != parser_hash:
                raise ValueError(
                    "retained parser member differs from the frozen #625 identity"
                )
            roles = {
                item.get(XLINK + "role", "")
                for item in ET.fromstring(presentation).iter(LINK + "presentationLink")
                if item.get(XLINK + "role", "").rsplit("/", 1)[-1].casefold()
                == "consolidatedstatementsofcashflows"
            }
            if len(roles) != 1:
                raise ValueError("independent statement presentation role is ambiguous")
            checks = relation_checks(
                fields, presentation, calculation, next(iter(roles))
            )
            relation["cash"] = {
                "case_id": identity,
                "issuer_id": case["cik"],
                "accession_number": case["accession_number"],
                "cutoff_at": case["cutoff_at"],
                "raw_content_hash": sha(html),
                "parser_input_hash": parser_hash,
                "original_sec_accepted_at": case["accepted_at"],
                "period_start": case["fiscal_start"],
                "period_end": case["fiscal_end"],
                "continuation_member_indices": members,
                "fields": fields,
                "checks": checks,
            }
            predicates = relation["additional_predicates"]
            predicates.pop("cash_unavailable_cells", None)
            predicates.pop("source_disclosed_but_unadmitted_cash_rows", None)
            predicates.update(
                cash_current_proof_status="proved",
                cash_missing_required_rows=[],
                cash_relation_states=checks,
            )
            relation.pop("cash_verifier_limit", None)
            relation["financial_expectations_source"] = (
                "frozen_independent_XML_Decimal_taxonomy_and_SEC_linkbase"
            )
            reviews[identity] = {
                "source_sha256": sha(html),
                "archive_sha256": archive_sha,
                "parser_input_hash": parser_hash,
                "presentation_linkbase_sha256": sha(presentation),
                "calculation_linkbase_sha256": sha(calculation),
                "source_occurrence_reviews": location_review,
                "relation_states": checks,
                "composition_evidence": "Independent primary-table membership supplies no composition scope bridge.",
                "scope_evidence": (
                    "2024 endpoints and FX explicitly exclude disposal groups and discontinued operations. The reported change does not state those categories. The same role links three activity amounts plus FX to that change and labels both endpoints."
                    if checks["reported_cash_change"]["status"] == "passed"
                    else "2025 endpoints and FX describe continuing operations. Reported change includes discontinued operations. Arithmetic agreement does not bridge those populations."
                ),
            }
        source_path = output / "source" / f"{identity}.json"
        relation_path = output / "relations" / f"{identity}.json"
        source_entries.append(
            {
                **original_entry,
                "path": source_path.name,
                "sha256": write_json(source_path, source),
                "retained_625_export_sha256": original_entry["sha256"],
            }
        )
        relation_entries.append(
            {
                "case_id": identity,
                "file": relation_path.name,
                "sha256": write_json(relation_path, relation),
                "source_oracle_sha256": original_entry[
                    "independent_original_oracle_sha256"
                ],
                "retained_625_relation_sha256": relation_sha,
                "cash_supported": relation["cash"] is not None,
                "equity_supported": relation["equity"] is not None,
            }
        )
    if Counter(item["case_id"] for item in source_entries) != Counter(seen):
        raise ValueError(
            "seen oracle must retain both development cases and all three controls"
        )
    write_json(
        output / "source" / "index.json",
        {
            "schema_version": "cash-continuation-source-index-v1",
            "cohort_sha256": cohort_sha,
            "retained_625_index_sha256": sha(
                (baseline / "oracle" / "index.json").read_bytes()
            ),
            "cases": source_entries,
        },
    )
    write_json(
        output / "relations" / "index.json",
        {
            "schema_version": "cash-continuation-relation-index-v1",
            "cohort_sha256": cohort_sha,
            "retained_625_index_sha256": sha(
                (baseline / "relations" / "index.json").read_bytes()
            ),
            "cases": relation_entries,
        },
    )
    write_json(
        output / "source-review.json",
        {
            "schema_version": "cash-continuation-seen-source-review-v1",
            "cohort_sha256": cohort_sha,
            "taxonomy_review_sha256": sha(definitions_path.read_bytes()),
            "independent_case_exported": False,
            "cases": reviews,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--original-dir", type=Path, required=True)
    parser.add_argument("--definitions", type=Path, required=True)
    parser.add_argument(
        "--archive",
        nargs=3,
        action="append",
        required=True,
        metavar=("CASE", "ZIP", "SHA256"),
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archives = {
        identity: (Path(path), digest) for identity, path, digest in args.archive
    }
    if len(archives) != len(args.archive):
        raise ValueError("duplicate archive case")
    export_seen(
        args.cohort,
        args.baseline,
        args.original_dir,
        args.definitions,
        archives,
        args.output,
    )


if __name__ == "__main__":
    main()
