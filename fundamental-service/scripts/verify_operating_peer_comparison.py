"""Check every required peer witness against the pre-implementation original oracle."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path


def verify_peer_result(result: dict, freeze: dict) -> dict:
    if result.get("contract_version") != "fundamental.operating-peers.v1":
        raise ValueError("required peer result is missing or is an error response")
    if result["cohort"]["cutoff_at"].replace("+00:00", "Z") != freeze["cutoff_at"]:
        raise ValueError("comparison cutoff differs")
    expected_issuers = {
        freeze["target"]["issuer_id"],
        *(item["issuer_id"] for item in freeze["included"]),
    }
    companies = {
        company["binding"]["scope"]["issuer_id"]: company
        for company in result["companies"]
    }
    if len(companies) != len(result["companies"]) or set(companies) != expected_issuers:
        raise ValueError("required issuer set differs")
    cells = {}
    for cell in result["cells"]:
        key = (
            cell["issuer_id"],
            cell["period"]["start"],
            cell["period"]["end"],
            cell["metric_id"],
        )
        if key in cells:
            raise ValueError("repeated issuer/period/metric")
        cells[key] = cell
    expected_cells = [
        w for w in freeze["required_witnesses"] if w["metric_id"] != "net_income"
    ]
    if set(cells) != {
        (w["issuer_id"], w["period_start"], w["period_end"], w["metric_id"])
        for w in expected_cells
    }:
        raise ValueError("required comparison identities differ")
    checked = []
    for witness in freeze["required_witnesses"]:
        issuer = witness["issuer_id"]
        company = companies[issuer]
        periods = {p["period_id"]: p for p in company["periods"]}
        if any(
            item["operand"]["period_id"] not in periods
            for item in result["original_inputs"]
            if item["issuer_id"] == issuer
        ):
            raise ValueError("original witness is assigned to another company's period")
        if witness["metric_id"] == "operating_margin":
            cell = cells[
                (
                    issuer,
                    witness["period_start"],
                    witness["period_end"],
                    witness["metric_id"],
                )
            ]
            if (
                cell["status"] != "available"
                or Decimal(cell["value"]) != Decimal(witness["value"])
                or cell["unit"] != witness["unit"]
                or cell["expression"] != witness["formula"]
            ):
                raise ValueError(
                    "operating margin value, unit or formula differs: "
                    + witness["witness_id"]
                )
        else:
            inputs = [
                item["operand"]
                for item in result["original_inputs"]
                if item["issuer_id"] == issuer
                and (operand := item["operand"])["role"] == witness["metric_id"]
                and operand["status"] == "available"
                and periods[operand["period_id"]]["start"] == witness["period_start"]
                and periods[operand["period_id"]]["end"] == witness["period_end"]
            ]
            if len(inputs) != 1:
                raise ValueError(
                    "required original operand missing or ambiguous: "
                    + witness["witness_id"]
                )
            operand = inputs[0]
            bridges = [
                bridge
                for bridge in result["disclosure_bridges"]
                if bridge["issuer_id"] == issuer
                and bridge["period"]["start"] == witness["period_start"]
                and bridge["period"]["end"] == witness["period_end"]
                and bridge["role"] == witness["metric_id"]
                and bridge["original_input_id"] == operand["input_id"]
            ]
            if len(bridges) != 1 or bridges[0]["status"] not in {
                "same_disclosure",
                "equivalent_comparative",
            }:
                raise ValueError(
                    "required original-to-selected disclosure bridge missing: "
                    + witness["witness_id"]
                )
            bridge = bridges[0]
            selected = [
                item
                for item in company["inputs"]
                if item["input_id"] == bridge["selected_input_id"]
                and item["status"] == "available"
            ]
            if (
                len(selected) != 1
                or selected[0]["role"] != witness["metric_id"]
                or selected[0]["period_id"] != operand["period_id"]
                or Decimal(selected[0]["value"]) != Decimal(operand["value"])
                or selected[0]["unit"] != operand["unit"]
            ):
                raise ValueError(
                    "selected comparative differs from original witness: "
                    + witness["witness_id"]
                )
            if (
                Decimal(operand["value"]) != Decimal(witness["value"])
                or operand["unit"] != witness["unit"]
            ):
                raise ValueError(
                    "original operand value/unit differs: " + witness["witness_id"]
                )
            evidence = operand["evidence"]
            if evidence["kind"] == "canonical_fact":
                fact = evidence["fact"]
                accession, content_hash, context = (
                    fact["accession_number"],
                    fact["source"]["content_hash"],
                    fact["context"]["context_id"],
                )
            elif evidence["kind"] == "health_source_mapping":
                fact = evidence["fact"]
                accession, content_hash, context = (
                    evidence["accession_number"],
                    evidence["source_content_hash"],
                    fact["context_id"],
                )
            else:
                raise ValueError("annual operand lacks reviewed original provenance")
            if (accession, content_hash, fact["concept"], context) != (
                witness["accession_number"],
                witness["primary_sha256"],
                witness["concept"],
                witness["context_id"],
            ):
                raise ValueError(
                    "original evidence identity differs: " + witness["witness_id"]
                )
            if witness["metric_id"] != "net_income":
                cell = cells[
                    (
                        issuer,
                        witness["period_start"],
                        witness["period_end"],
                        witness["metric_id"],
                    )
                ]
                if (
                    cell["status"] != "available"
                    or Decimal(cell["value"]) != Decimal(witness["value"])
                    or bridge["selected_input_id"] not in cell["input_ids"]
                ):
                    raise ValueError(
                        "comparison value/operand binding differs: "
                        + witness["witness_id"]
                    )
        checked.append(witness["witness_id"])
    markets = result["market_metrics"]
    expected_markets = {
        (issuer, period["start"], period["end"], metric)
        for issuer in expected_issuers
        for period in freeze["coverage"]["periods"]
        for metric in ("price_to_earnings", "ev_to_revenue", "ev_to_ebitda")
    }
    actual_markets = {
        (
            market["issuer_id"],
            market["period"]["start"],
            market["period"]["end"],
            market["metric_id"],
        )
        for market in markets
    }
    if len(markets) != len(expected_markets) or actual_markets != expected_markets:
        raise ValueError("market applicability result is incomplete")
    for market in markets:
        if "value" in market:
            raise ValueError("unavailable market multiple contains a fabricated value")
        negative_pe = (
            market["issuer_id"] == "0001874178"
            and market["metric_id"] == "price_to_earnings"
        )
        if negative_pe:
            if (
                market["status"] != "not_applicable"
                or "non_positive_earnings" not in market["reason_codes"]
            ):
                raise ValueError("negative earnings P/E lacks not-applicable semantics")
        elif (
            market["status"] != "unavailable"
            or "missing_quote" not in market["reason_codes"]
        ):
            raise ValueError("missing quote semantics differ")
    excluded = {
        member["issuer_id"]
        for member in result["cohort"]["members"]
        if member["kind"] == "excluded"
    }
    if excluded != {member["issuer_id"] for member in freeze["excluded"]}:
        raise ValueError("exclusion identities differ")
    return {
        "status": "passed",
        "result_id": result["result_id"],
        "checked_witnesses": checked,
        "issuers": sorted(companies),
        "cutoff_at": freeze["cutoff_at"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = verify_peer_result(
            json.loads(args.result.read_text()), json.loads(args.freeze.read_text())
        )
    except (ValueError, KeyError, TypeError) as error:
        args.output.write_text(
            json.dumps({"status": "failed", "reason": str(error)}, indent=2) + "\n"
        )
        raise SystemExit(str(error)) from error
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
