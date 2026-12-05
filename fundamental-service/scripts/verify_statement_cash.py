"""Compare installed cash publications with independent original/Decimal answers.

This tool imports no Service selectors, financial policy or projection helpers.
An expected missing disclosure is distinct from a required numeric success.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from verify_automatic_admission import EXPECTED_ROWS

OPERAND_ROWS = {
    "opening": "cash_flow_beginning_balance",
    "closing": "cash_flow_ending_balance",
    "reported_change": "net_change_in_cash",
    "reported_fx": "effect_of_exchange_rates_on_cash",
    "operating": "operating_cash_flow",
    "investing": "investing_cash_flow",
    "financing": "financing_cash_flow",
}
OPERANDS = {
    "reported_cash_change": ("opening", "reported_change", "closing"),
    "activities_only": ("operating", "investing", "financing", "reported_change"),
    "activities_with_fx": (
        "operating",
        "investing",
        "financing",
        "reported_fx",
        "reported_change",
    ),
    "cash_rollforward_with_fx": (
        "opening",
        "operating",
        "investing",
        "financing",
        "reported_fx",
        "closing",
    ),
    "opening_cash_composition": (
        "cash_and_equivalents",
        "restricted_current",
        "restricted_noncurrent",
        "reported_total",
    ),
    "closing_cash_composition": (
        "cash_and_equivalents",
        "restricted_current",
        "restricted_noncurrent",
        "reported_total",
    ),
}
COMPONENTS = {
    "cash_and_equivalents": "us-gaap:CashAndCashEquivalentsAtCarryingValue",
    "restricted_current": "us-gaap:RestrictedCashCurrent",
    "restricted_noncurrent": "us-gaap:RestrictedCashNoncurrent",
}


def digest(value: dict) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()


def instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def number(value: object) -> Decimal:
    if not isinstance(value, str):
        raise ValueError("a required amount must be a Decimal string")
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("a required amount must be finite")
    return result


def compare_observation(observation: dict, expected: dict) -> None:
    exact = {
        "concept": "concept_qname",
        "namespace": "concept_namespace",
        "context_id": "context_id",
        "period_start": "period_start",
        "period_end": "period_end",
        "instant": "instant",
        "unit": "unit",
        "decimals": "decimals",
    }
    if any(
        observation[key] != expected[field] for key, field in exact.items()
    ) or number(observation["value"]) != number(expected["value_usd"]):
        raise ValueError("cash observation source, period, precision or value differs")
    if observation["scope"] != expected["scope"]:
        raise ValueError("intrinsic cash scope differs")
    if not observation["occurrence_digests"] or not observation["source_cells"]:
        raise ValueError("cash observation has no visible source witness")


def compare_fields(proof: dict, cells: dict, expected: dict) -> dict:
    proof_digest = digest(proof)
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    decisions = {item["row_id"]: item for item in proof["rows"]}
    selected = {}
    for role, witness in expected["fields"].items():
        cell, decision = cells[role], decisions[role]
        if witness["status"] == "missing":
            if (
                cell["status"] != "unavailable"
                or cell["missing"]["status"] != "missing"
                or decision["category"] != "missing"
                or decision["selected_observation_digests"]
            ):
                raise ValueError(
                    "an expected missing disclosure was replaced or concealed"
                )
            continue
        if cell["status"] != "reported" or decision["category"] != "selected":
            raise ValueError("required numeric cash input is unavailable: " + role)
        fact, ref = cell["fact"], cell.get("cash_proof_ref")
        if (
            not ref
            or ref["proof_digest"] != proof_digest
            or ref["row_id"] != role
            or ref["observation_digest"] not in decision["selected_observation_digests"]
        ):
            raise ValueError("selected cash input does not join its source proof")
        observation = observations[ref["observation_digest"]]
        compare_observation(observation, witness)
        if (
            cell.get("cash_scope") != witness["scope"]
            or fact["concept"] != witness["concept_qname"]
            or fact["context"]["context_id"] != witness["context_id"]
            or fact["context"]["dimensions"] != witness["dimensions"]
            or fact["context"]["consolidation_scope"] != "consolidated"
        ):
            raise ValueError("selected cash fact has different source meaning")
        if (
            fact["issuer_id"] != expected["issuer_id"]
            or fact["accession_number"] != expected["accession_number"]
            or fact["source"]["content_hash"] != expected["raw_content_hash"]
            or fact["source"]["accession_number"] != expected["accession_number"]
            or fact["unit"] != witness["unit"]
            or number(fact["value"]) != number(witness["value_usd"])
            or fact["period_start"] != witness["period_start"]
            or fact["instant"] != witness["instant"]
            or fact["period_end"] != (witness["period_end"] or witness["instant"])
            or fact["decimals"]
            != (None if witness["decimals"] == "INF" else int(witness["decimals"]))
        ):
            raise ValueError("selected cash fact identity, period or value differs")
        if not any(
            r["role"] == "sec-parser-input-v1"
            and r["content_hash"] == expected["parser_input_hash"]
            for r in cell["mapping_evidence_refs"]
        ):
            raise ValueError("selected cash input lacks its exact parser input")
        selected[role] = cell
    return selected


def compare_checks(
    statement: dict, proof: dict, selected: dict, period_id: str, expected: dict
) -> None:
    proof_digest = digest(proof)
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    checks = [
        c
        for c in statement["reconciliations"]
        if c["statement"] == "cash_flow" and c["period_id"] == period_id
    ]
    relations = {r["check_id"]: r for r in proof["relations"]}
    if (
        len(checks) != 5
        or {c["check_id"] for c in checks} != set(expected["checks"])
        or len(relations) != 5
        or set(relations) != set(expected["checks"])
    ):
        raise ValueError("required cash checks are missing, duplicated or misassigned")
    for check in checks:
        required = expected["checks"][check["check_id"]]
        relation = relations[check["check_id"]]
        if check["status"] != required["status"]:
            raise ValueError("cash relation applicability differs")
        if required["status"] == "unresolved":
            if (
                relation["status"] != "unresolved"
                or check["difference"] is not None
                or check["tolerance"] is not None
                or not check["issue_codes"]
            ):
                raise ValueError("an unresolved cash scope was silently equated")
            continue
        operands = relation.get("operands", {})
        kind = required["kind"]
        if (
            relation["status"] != "supported"
            or operands.get("kind") != kind
            or set(operands) != {"kind", *OPERANDS[kind]}
            or check.get("cash_evidence_digest") != proof_digest
            or not relation["presentation_edge_digests"]
            or not relation["covered_row_digests"]
        ):
            raise ValueError(
                "supported cash relation lacks exact operand/source evidence"
            )
        amounts, bounds, fact_ids = [], [], []
        for key in OPERANDS[kind]:
            obs = observations[operands[key]]
            if key in COMPONENTS:
                matches = [
                    f
                    for f in required["components"]
                    if f["concept_qname"] == COMPONENTS[key]
                ]
                if len(matches) != 1:
                    raise ValueError("required cash composition input is missing")
                compare_observation(obs, matches[0])
            else:
                role = (
                    OPERAND_ROWS[key]
                    if key != "reported_total"
                    else "cash_flow_beginning_balance"
                    if kind == "opening_cash_composition"
                    else "cash_flow_ending_balance"
                )
                if (
                    operands[key]
                    != selected[role]["cash_proof_ref"]["observation_digest"]
                ):
                    raise ValueError(
                        "cash relation operand differs from selected input"
                    )
                fact_ids.append(selected[role]["fact"]["fact_id"])
            amounts.append(number(obs["value"]))
            bounds.append(
                Decimal(0)
                if obs["decimals"] == "INF"
                else Decimal(5).scaleb(-int(obs["decimals"]) - 1)
            )
        residual = sum(amounts[:-1], Decimal(0)) - amounts[-1]
        tolerance = sum(bounds, Decimal(0))
        if (
            len(set(operands[key] for key in OPERANDS[kind])) != len(OPERANDS[kind])
            or check["input_fact_ids"] != fact_ids
            or number(check["difference"]) != residual
            or residual != 0
            or number(check["tolerance"]) != tolerance
            or check["severity"] != "info"
            or check["issue_codes"]
        ):
            raise ValueError(
                "cash check inputs, independent Decimal or precision differs"
            )


def verify_case(result: dict, expected: dict) -> dict:
    if (
        result.get("protocol") != "annual-statement-preparation-result-v1"
        or result.get("error")
        or result.get("errors")
    ):
        raise ValueError("required cash publication is missing or an error")
    statement = result["response"]["statements"]
    scope = statement["scope"]
    if (
        scope["issuer_id"] != expected["issuer_id"]
        or scope["currency"] != "USD"
        or scope["unit"] != "iso4217:USD"
        or scope["consolidation_scope"] != "consolidated"
        or instant(statement["cutoff_at"]) != instant(expected["cutoff_at"])
    ):
        raise ValueError("cash publication issuer, cutoff or currency differs")
    profile = statement["profile"]
    if (
        profile["profile_id"] != "us-gaap-nonfinancial-annual-v3"
        or profile["reconciliation_policy"]
        != "source-cash-relations-reported-decimals-v3"
    ):
        raise ValueError(
            "cash publication requires the current source accounting profile"
        )
    tables = statement["tables"]
    if (
        len(tables) != 3
        or {
            t["statement"]: tuple(r["definition"]["row_id"] for r in t["rows"])
            for t in tables
        }
        != EXPECTED_ROWS
    ):
        raise ValueError("the exact 25 rows and three statements are required")
    outcomes = statement["source_outcomes"]
    if (
        len(outcomes) != 1
        or outcomes[0]["kind"] != "available"
        or outcomes[0]["accession_number"] != expected["accession_number"]
    ):
        raise ValueError("required original outcome is missing, failed or misassigned")
    proofs = [
        p
        for p in statement.get("cash_evidence", [])
        if p["source"]["period_start"] == expected["period_start"]
        and p["source"]["period_end"] == expected["period_end"]
    ]
    if len(proofs) != 1 or proofs[0]["status"] != "proved":
        raise ValueError("required annual source cash proof is missing or ambiguous")
    proof = proofs[0]
    source = proof["source"]
    for key in (
        "issuer_id",
        "accession_number",
        "raw_content_hash",
        "parser_input_hash",
        "period_start",
        "period_end",
    ):
        if source[key] != expected[key]:
            raise ValueError("cash proof source identity differs: " + key)
    if (
        instant(source["cutoff_at"]) != instant(expected["cutoff_at"])
        or instant(source["available_at"])
        != instant(expected["original_sec_accepted_at"])
        or instant(outcomes[0]["available_at"]) != instant(source["available_at"])
    ):
        raise ValueError("cash proof source availability or cutoff differs")
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    decisions = {item["row_id"]: item for item in proof["rows"]}
    if (
        len(observations) != len(proof["observations"])
        or len(decisions) != 7
        or set(decisions) != set(EXPECTED_ROWS["cash_flow"])
    ):
        raise ValueError("cash proof inventory is incomplete or duplicated")
    table = next(t for t in tables if t["statement"] == "cash_flow")
    columns = [
        c
        for c in table["columns"]
        if c["period"].get("period_start") == expected["period_start"]
        and c["period"].get("period_end") == expected["period_end"]
    ]
    if len(columns) != 1:
        raise ValueError("required annual cash period is missing or ambiguous")
    period_id = columns[0]["period_id"]
    cells = {
        r["definition"]["row_id"]: next(
            c for c in r["cells"] if c["period_id"] == period_id
        )
        for r in table["rows"]
    }
    selected = compare_fields(proof, cells, expected)
    compare_checks(statement, proof, selected, period_id, expected)
    return {
        "case_id": expected["case_id"],
        "checked_rows": list(expected["fields"]),
        "statement_id": statement["statement_id"],
        "manifest_digest": result["response"]["data_release_manifest_digest"],
        "quality_status": statement["quality_status"],
    }


def verify_results(results: dict[str, dict], expected: dict[str, dict]) -> dict:
    if not expected or set(results) != set(expected):
        raise ValueError(
            "required case identities differ; counts do not prove coverage"
        )
    return {
        "status": "pass",
        "cases": [verify_case(results[key], expected[key]) for key in sorted(expected)],
        "whole_issue_accepted": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument(
        "--result", nargs=2, action="append", required=True, metavar=("CASE", "JSON")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(args.oracle.read_text())["cases"]
    expected = {case["case_id"]: case for case in cases}
    if len(expected) != len(cases):
        raise ValueError("duplicate oracle case identity")
    results = {}
    for identity, path in args.result:
        if identity in results:
            raise ValueError("duplicate result identity")
        results[identity] = json.loads(Path(path).read_text())
    args.output.write_text(
        json.dumps(verify_results(results, expected), indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
