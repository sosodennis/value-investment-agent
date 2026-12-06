"""Compare every required automatic publication with the frozen original oracle."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from pathlib import Path


# Frozen annual acceptance surface, independent of production profile helpers.
EXPECTED_ROWS = {
    "income_statement": (
        "revenue",
        "cost_of_revenue",
        "gross_profit",
        "operating_income",
        "income_before_tax",
        "income_tax_expense",
        "net_income",
    ),
    "balance_sheet": (
        "cash_and_equivalents",
        "operating_current_receivables",
        "inventory",
        "current_assets",
        "property_plant_and_equipment",
        "total_assets",
        "operating_current_payables",
        "current_liabilities",
        "total_liabilities",
        "total_equity",
        "liabilities_and_equity",
    ),
    "cash_flow": (
        "operating_cash_flow",
        "investing_cash_flow",
        "financing_cash_flow",
        "effect_of_exchange_rates_on_cash",
        "net_change_in_cash",
        "cash_flow_beginning_balance",
        "cash_flow_ending_balance",
    ),
}


def verify_case(result: dict, health: dict, expected: dict) -> dict:
    """Compare identities and literal original values without production arithmetic."""
    if result.get("protocol") != "annual-statement-preparation-result-v1":
        raise ValueError("required annual publication is missing or an error")
    response = result["response"]
    statements = response["statements"]
    scope = statements["scope"]
    if (
        scope["issuer_id"] != expected["issuer_id"]
        or scope["currency"] != "USD"
        or scope["unit"] != "iso4217:USD"
        or scope["consolidation_scope"] != "consolidated"
        or datetime.fromisoformat(statements["cutoff_at"].replace("Z", "+00:00"))
        != datetime.fromisoformat(expected["cutoff_at"].replace("Z", "+00:00"))
    ):
        raise ValueError("publication issuer, cutoff, unit or scope differs")
    outcomes = statements["source_outcomes"]
    if len(outcomes) != 1 or (
        outcomes[0]["kind"] != "available"
        or outcomes[0]["accession_number"] != expected["accession_number"]
    ):
        raise ValueError("required original outcome is missing, failed or misassigned")
    tables = statements["tables"]
    actual_rows = {
        table["statement"]: tuple(row["definition"]["row_id"] for row in table["rows"])
        for table in tables
    }
    if len(tables) != 3 or actual_rows != EXPECTED_ROWS:
        raise ValueError(
            "the exact three-table profile and row identities are required"
        )
    checked = []
    values = {}
    for witness in expected["required_inputs"]:
        matching = [
            (column, cell)
            for table in tables
            for row in table["rows"]
            if row["definition"]["row_id"] == witness["role"]
            for column, cell in zip(table["columns"], row["cells"], strict=True)
            if column["period"].get("period_start") == witness["period_start"]
            and column["period"].get("period_end") == witness["period_end"]
        ]
        if len(matching) != 1 or matching[0][1]["status"] != "reported":
            raise ValueError(
                "required operating input missing or ambiguous: " + witness["role"]
            )
        _, cell = matching[0]
        fact = cell["fact"]
        context, source = fact["context"], fact["source"]
        if (
            fact["issuer_id"] != expected["issuer_id"]
            or fact["accession_number"] != expected["accession_number"]
            or source["accession_number"] != expected["accession_number"]
            or source["content_hash"] != expected["raw_content_hash"]
            or fact["concept"] != witness["concept"]
            or context["context_id"] != witness["context_id"]
            or fact["period_start"] != witness["period_start"]
            or fact["period_end"] != witness["period_end"]
            or fact["unit"] != witness["unit"]
            or context["dimensions"] != witness["dimensions"]
            or context["consolidation_scope"] != witness["consolidation_scope"]
            or Decimal(fact["value"]) != Decimal(witness["value"])
            or not any(
                ref["role"] == "sec-parser-input-v1"
                and ref["content_hash"] == expected["parser_input_hash"]
                for ref in cell["mapping_evidence_refs"]
            )
        ):
            raise ValueError(
                "required original identity, semantics or value differs: "
                + witness["role"]
            )
        values[witness["role"]] = Decimal(fact["value"])
        checked.append(
            {
                "role": witness["role"],
                "fact_id": fact["fact_id"],
                "value": fact["value"],
            }
        )
    if health.get("contract_version") != "fundamental.health-metrics.v1":
        raise ValueError(
            "required existing operating margin publication is missing or an error"
        )
    binding = health["binding"]
    if (
        binding["manifest_digest"] != response["data_release_manifest_digest"]
        or binding["source_result_digest"] != statements["statement_id"]
        or binding["scope"] != scope
    ):
        raise ValueError("health publication belongs to another annual result")
    periods = {period["period_id"]: period for period in health["periods"]}
    first = expected["required_inputs"][0]
    margins = [
        metric
        for metric in health["metrics"]
        if metric["metric_id"] == "operating_margin"
        and periods[metric["period_id"]]["start"] == first["period_start"]
        and periods[metric["period_id"]]["end"] == first["period_end"]
    ]
    with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)):
        margin = values["operating_income"] / values["revenue"]
    if len(margins) != 1 or (
        margins[0]["status"] != "available"
        or margins[0]["expression"] != "operating_income / revenue"
        or Decimal(margins[0]["value"]) != margin
        or margin != Decimal(expected["operating_margin"])
    ):
        raise ValueError(
            "existing operating margin differs from independent Decimal oracle"
        )
    return {
        "case_id": expected["case_id"],
        "issuer_id": expected["issuer_id"],
        "accession_number": expected["accession_number"],
        "required_inputs": checked,
        "operating_margin": str(margin),
        "manifest_digest": response["data_release_manifest_digest"],
        "statement_id": statements["statement_id"],
        "health_result_id": health["result_id"],
        "quality_status": statements["quality_status"],
    }


def verify_direct_source(result: dict, evidence: dict, expected: dict) -> dict:
    """Compare retained source witnesses and explicit missing outputs independently."""
    required = expected["required_inputs"]
    supporting = expected["direct_source_inputs"]
    if (
        len(required) != 2
        or {item["role"] for item in required} != {"revenue", "operating_income"}
        or len(supporting) != 1
        or supporting[0]["role"] != "costs_and_expenses"
    ):
        raise ValueError("direct revenue requires all three distinct source inputs")
    statements = result["response"]["statements"]
    original, primary = evidence["original"], evidence["primary_scope"]
    report, source = original["report"], original["source"]
    if (
        original["status"] != "matched"
        or source["cik"] != expected["issuer_id"]
        or source["accession_number"] != expected["accession_number"]
        or source["content_hash"] != expected["raw_content_hash"]
        or source["parser_input_hash"] != expected["parser_input_hash"]
        or report["source_content_hash"] != expected["parser_input_hash"]
        or datetime.fromisoformat(original["decision_at"].replace("Z", "+00:00"))
        != datetime.fromisoformat(expected["cutoff_at"].replace("Z", "+00:00"))
        or primary["raw_content_hash"] != expected["raw_content_hash"]
        or primary["parser_input_hash"] != expected["parser_input_hash"]
    ):
        raise ValueError("direct retained original identity differs")
    tables = statements["tables"]
    bound_digests = {}
    for role, value in (
        ("sec-original-issuer-evidence-v1", original),
        ("primary-statement-scope-v1", primary),
    ):
        digest = hashlib.sha256(
            json.dumps(
                value,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode()
        ).hexdigest()
        bound_digests[role] = digest
    checked = []
    locations = []
    roles = set()
    structure = report["statement_structure"]
    for witness in [*required, *supporting]:
        source_digests = {
            item["fact_digest"]
            for item in structure["occurrences"]
            if item["concept"] == witness["concept"]
            and item["context_id"] == witness["context_id"]
            and not item["hidden"]
            and item["table_index"] == witness["table_index"]
            and item["row_index"] == witness["row_index"]
            and item["document_hash"] == expected["parser_input_hash"]
            and item["document_name"] == Path(report["filing_path"]).name
        }
        matches = [
            fact
            for fact in report["facts"]
            if (
                fact["concept"] == witness["concept"]
                and fact["context_id"] == witness["context_id"]
                and fact["period_start"] == witness["period_start"]
                and fact["period_end"] == witness["period_end"]
                and hashlib.sha256(
                    json.dumps(
                        fact, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    ).encode()
                ).hexdigest()
                in source_digests
            )
        ]
        unique = {
            json.dumps(
                fact, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ): fact
            for fact in matches
        }
        if len(unique) != 1:
            raise ValueError("required direct source input missing or ambiguous")
        fact = next(iter(unique.values()))
        if (
            fact["namespace_uri"] != witness["namespace"]
            or fact["unit"] != witness["unit"]
            or fact["dimensions"] != witness["dimensions"]
            or fact["decimals"] != witness["decimals"]
            or fact["entity_identifier"].lstrip("0")
            != expected["issuer_id"].lstrip("0")
            or fact["entity_scheme"] != "http://www.sec.gov/CIK"
            or fact["instant"] is not None
            or fact["consolidation_scope"] != witness["consolidation_scope"]
            or Decimal(fact["value"]) != Decimal(witness["value"])
        ):
            raise ValueError(
                "direct source namespace, precision, scope or value differs"
            )
        digest = hashlib.sha256(
            json.dumps(
                fact, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode()
        ).hexdigest()
        if witness["role"] in {"revenue", "operating_income"}:
            decisions = [
                row for row in primary["rows"] if row["row_id"] == witness["role"]
            ]
            if (
                len(decisions) != 1
                or decisions[0]["category"] != "selected"
                or digest not in decisions[0]["selected_observation_digests"]
            ):
                raise ValueError("required direct source selection is missing")
            decision = decisions[0]
            roles.add(decision["role_uri"])
            matching_cells = [
                cell
                for table in tables
                if table["statement"] == "income_statement"
                for row in table["rows"]
                if row["definition"]["row_id"] == witness["role"]
                for column, cell in zip(table["columns"], row["cells"], strict=True)
                if column["period"].get("period_start") == witness["period_start"]
                and column["period"].get("period_end") == witness["period_end"]
            ]
            if len(matching_cells) != 1 or any(
                not any(
                    ref["role"] == role and ref["content_hash"] == expected_digest
                    for ref in matching_cells[0].get("mapping_evidence_refs", [])
                )
                for role, expected_digest in bound_digests.items()
            ):
                raise ValueError("direct evidence is not bound to the published source")
        occurrences = [
            item
            for item in structure["occurrences"]
            if item["fact_digest"] == digest
            and not item["hidden"]
            and item["table_index"] == witness["table_index"]
            and item["row_index"] == witness["row_index"]
            and item["document_hash"] == expected["parser_input_hash"]
        ]
        if (
            len(occurrences) != 1
            or occurrences[0]["document_name"] != Path(report["filing_path"]).name
        ):
            raise ValueError(
                "direct input is not the required visible primary occurrence"
            )
        occurrence = occurrences[0]
        locations.append((occurrence["document_name"], occurrence["table_path"]))
        cells = [
            cell
            for row in structure["surface_evidence"]["rows"]
            if row["document_name"] == occurrence["document_name"]
            and row["table_path"] == occurrence["table_path"]
            and row["row_path"] == occurrence["row_path"]
            for cell in row["cells"]
            if digest in cell["fact_digests"]
            and not cell["hidden"]
            and not cell["nested_table"]
            and digest not in cell["nil_fact_digests"]
        ]
        if len(cells) != 1:
            raise ValueError("direct input source cell is missing or invalid")
        checked.append(
            {
                "role": witness["role"],
                "value": fact["value"],
                "namespace": fact["namespace_uri"],
                "decimals": fact["decimals"],
            }
        )
    if len(set(locations)) != 1 or len(roles) != 1:
        raise ValueError("direct source inputs belong to different primary statements")
    operating = next(item for item in required if item["role"] == "operating_income")
    revenue = next(item for item in required if item["role"] == "revenue")
    namespace = revenue["namespace"]
    edges = [
        edge
        for edge in structure["relationships"]
        if edge["role_uri"] in roles
        and edge["arcrole"]
        in {
            "http://www.xbrl.org/2003/arcrole/summation-item",
            "https://xbrl.org/2023/arcrole/summation-item",
        }
        and edge["from_concept"] == operating["concept"]
    ]
    if not edges:
        raise ValueError("required direct operating graph is absent")
    for arcrole in {edge["arcrole"] for edge in edges}:
        children = [edge for edge in edges if edge["arcrole"] == arcrole]
        if (
            len(children) != 2
            or any(
                edge["target_role"] is not None
                or edge["from_namespace"] != namespace
                or edge["to_namespace"] != namespace
                for edge in children
            )
            or {(edge["to_concept"], Decimal(edge["weight"])) for edge in children}
            != {
                (revenue["concept"], Decimal(1)),
                (supporting[0]["concept"], Decimal(-1)),
            }
        ):
            raise ValueError(
                "source does not prove the required direct revenue representation"
            )
    for witness in expected["expected_unavailable"]:
        cells = [
            cell
            for table in tables
            for row in table["rows"]
            if row["definition"]["row_id"] == witness["role"]
            for column, cell in zip(table["columns"], row["cells"], strict=True)
            if column["period"].get("period_start") == witness["period_start"]
            and column["period"].get("period_end") == witness["period_end"]
        ]
        if (
            len(cells) != 1
            or cells[0]["status"] != "unavailable"
            or cells[0]["missing"]["status"]
            not in witness["permitted_missing_statuses"]
            or not cells[0]["issue_codes"]
        ):
            raise ValueError("expected unavailable disclosure was invented or lost")
    checks = {
        "assets_liabilities_equity",
        "assets_reported_liabilities_and_equity",
        "cash_categories_to_reported_change",
        "reported_cash_change",
        "cash_rollforward_with_fx",
        "opening_cash_composition",
        "closing_cash_composition",
    }
    balance_checks = {
        "assets_liabilities_equity",
        "assets_reported_liabilities_and_equity",
    }
    for table, required_checks in (
        (tables[1], balance_checks),
        (tables[2], checks - balance_checks),
    ):
        for column in table["columns"]:
            present = [
                check["check_id"]
                for check in statements["reconciliations"]
                if check["period_id"] == column["period_id"]
                and check["statement"] == table["statement"]
                and check["check_id"] in required_checks
            ]
            if len(present) != len(required_checks) or set(present) != required_checks:
                raise ValueError("required statement reconciliation checks are missing")
    if sorted(
        json.dumps(proof, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        for proof in statements.get("cash_evidence", [])
    ) != sorted(
        json.dumps(proof, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        for proof in primary.get("cash_evidence", [])
    ):
        raise ValueError(
            "published cash evidence differs from the primary source decision"
        )
    if not statements.get("cash_evidence"):
        cash_decisions = {row["row_id"]: row for row in primary["rows"]}
        cash_cells = [cell for row in tables[2]["rows"] for cell in row["cells"]]
        if any(cell["status"] != "unavailable" for cell in cash_cells) or any(
            cash_decisions[row["definition"]["row_id"]]["category"] != "unsupported"
            or not cash_decisions[row["definition"]["row_id"]]["reason_codes"]
            for row in tables[2]["rows"]
        ):
            raise ValueError(
                "missing cash source proof must preserve explicit unsupported rows"
            )
    if statements["valuation_eligibility"] != "not_evaluated":
        raise ValueError("required partial evidence or valuation boundary differs")
    return {
        "source_inputs": checked,
        "expected_unavailable": [
            item["role"] for item in expected["expected_unavailable"]
        ],
    }


def verify_results(
    results: dict[str, tuple[dict, dict]],
    oracle: dict,
    case_ids: tuple[str, ...],
    sources: dict[str, dict] | None = None,
) -> dict:
    expected = {case["case_id"]: case for case in oracle["cases"]}
    required = set(case_ids) if case_ids else set(expected)
    if not required <= set(expected) or set(results) != required:
        raise ValueError(
            "required case identities differ; counts alone do not prove coverage"
        )
    source_cases = {
        identity
        for identity in required
        if expected[identity].get("direct_source_inputs")
    }
    if set(sources or {}) != source_cases:
        raise ValueError("required direct source evidence identities differ")
    direct = {
        identity: verify_direct_source(
            results[identity][0], (sources or {})[identity], expected[identity]
        )
        for identity in sorted(source_cases)
    }
    return {
        "status": "pass",
        "scope": "fixed-original-and-Decimal-oracle-only",
        "checked": [
            verify_case(*results[identity], expected[identity])
            for identity in sorted(required)
        ],
        "whole_issue_accepted": False,
        **({"direct_source_checks": direct} if direct else {}),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--case-id", action="append", default=[])
    parser.add_argument(
        "--source", nargs=2, action="append", default=[], metavar=("CASE", "EVIDENCE")
    )
    parser.add_argument(
        "--result",
        nargs=3,
        action="append",
        metavar=("CASE", "ANNUAL", "HEALTH"),
        required=True,
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = {}
    for identity, annual, health in args.result:
        if identity in results:
            parser.error("duplicate case: " + identity)
        results[identity] = (
            json.loads(Path(annual).read_text()),
            json.loads(Path(health).read_text()),
        )
    sources = {}
    for identity, path in args.source:
        if identity in sources:
            parser.error("duplicate source case: " + identity)
        sources[identity] = json.loads(Path(path).read_text())
    result = verify_results(
        results, json.loads(args.oracle.read_text()), tuple(args.case_id), sources
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
