"""Compare installed annual publications to independently frozen source answers."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def verify_case(result: dict, expected: dict) -> dict:
    if result.get("protocol") != "annual-statement-preparation-result-v1":
        raise ValueError("required publication is missing or an error")
    statements = result["response"]["statements"]
    scope = statements["scope"]
    if (
        scope["issuer_id"] != expected["issuer_id"]
        or scope["unit"] != "iso4217:USD"
        or scope["currency"] != "USD"
        or datetime.fromisoformat(statements["cutoff_at"].replace("Z", "+00:00"))
        != datetime.fromisoformat(expected["cutoff_at"].replace("Z", "+00:00"))
    ):
        raise ValueError("publication scope or cutoff differs")
    outcomes = statements["source_outcomes"]
    if (
        len(outcomes) != 1
        or outcomes[0]["kind"] != "available"
        or outcomes[0]["accession_number"] != expected["accession_number"]
    ):
        raise ValueError("required original outcome is absent, failed or misassigned")
    checks = [
        check
        for check in statements["reconciliations"]
        if check["check_id"] == "assets_liabilities_equity"
    ]
    if (
        len(checks) != 1
        or checks[0]["status"] != "passed"
        or Decimal(checks[0]["difference"]) != 0
    ):
        raise ValueError("complete balance relation did not pass exactly")
    proof = checks[0].get("equity_evidence")
    if proof is None or proof["status"] != "proved":
        raise ValueError("complete source accounting evidence is required")
    source = proof["source"]
    for field in (
        "issuer_id",
        "accession_number",
        "raw_content_hash",
        "parser_input_hash",
        "instant",
    ):
        if source[field] != expected[field]:
            raise ValueError("source identity differs: " + field)
    if proof["parent_equity_definition"] != "parent-excluding-nci-and-temporary-equity":
        raise ValueError("parent equity definition differs")
    observations = proof["observations"]
    by_digest = {item["observation_digest"]: item for item in observations}
    if len(by_digest) != len(observations):
        raise ValueError("duplicate source observations")
    checked = []
    for role, witness in expected["facts"].items():
        numeric_zero = (
            witness.get("disclosure_status")
            == "reported_numeric_zero_from_original_fixed_zero_transform"
        )
        if witness.get("disclosure_status") != "reported_numeric" and not numeric_zero:
            continue
        matches = [
            item for item in observations if item["concept"] == witness["concept_qname"]
        ]
        if len(matches) != 1:
            raise ValueError("required component is missing or ambiguous: " + role)
        actual = matches[0]
        if numeric_zero and (
            Decimal(actual["value"]) != 0
            or actual["observation_digest"]
            not in proof.get("reported_zero_disclosures", [])
            or actual["observation_digest"] in proof["excluded_nil_disclosures"]
            or actual["observation_digest"]
            in {term["observation_digest"] for term in proof["components"]}
        ):
            raise ValueError("reported-zero disclosure identity differs: " + role)
        if (
            actual["namespace"] != witness["concept_namespace"]
            or actual["instant"] != witness["instant"]
            or actual["context_id"] != witness["context_id"]
            or actual["unit"] != witness["unit_measure"]
            or actual["decimals"] != witness["decimals"]
            or Decimal(actual["value"]) != Decimal(witness["value_usd"])
            or not actual["element_paths"]
            or not actual["document_hashes"]
        ):
            raise ValueError("component source, definition or value differs: " + role)
        checked.append(role)
    rhs = sum(
        (
            Decimal(by_digest[term["observation_digest"]]["value"])
            for term in proof["components"]
        ),
        Decimal(0),
    )
    if rhs != Decimal(expected["facts"]["assets"]["value_usd"]):
        raise ValueError("independent component sum differs from reported assets")
    scopes = [scope for term in proof["components"] for scope in term["scopes"]]
    if len(scopes) != len(set(scopes)) or set(scopes) & set(
        proof["absent_reported_scopes"]
    ):
        raise ValueError("component scopes overlap")
    cells = [
        cell
        for table in statements["tables"]
        for row in table["rows"]
        if row["definition"]["row_id"] == "total_equity"
        for cell in row["cells"]
    ]
    if (
        len(cells) != 1
        or cells[0]["status"] != "reported"
        or Decimal(cells[0]["fact"]["value"])
        != Decimal(expected["facts"]["parent_equity"]["value_usd"])
    ):
        raise ValueError("parent equity display changed meaning or value")
    if sum(len(table["rows"]) for table in statements["tables"]) != 25:
        raise ValueError("annual display row coverage changed")
    balance_checks = [
        check
        for check in statements["reconciliations"]
        if check["statement"] == "balance_sheet"
    ]
    required = {
        "assets_liabilities_equity",
        "assets_reported_liabilities_and_equity",
    } | {
        f"{equation['check_id']}_{index}"
        for index, equation in enumerate(proof["corroborations"])
    }
    if (
        len(balance_checks) != len(required)
        or {check["check_id"] for check in balance_checks} != required
    ):
        raise ValueError("required balance check identities are missing or duplicated")
    for check in balance_checks:
        if (
            check["status"] not in {"passed", "rounding"}
            or check["severity"] == "error"
            or check["period_id"] != checks[0]["period_id"]
            or check.get("equity_evidence") != proof
            or check["difference"] is None
            or check["tolerance"] is None
            or not Decimal(check["difference"]).is_finite()
            or not Decimal(check["tolerance"]).is_finite()
            or Decimal(check["tolerance"]) < 0
            or abs(Decimal(check["difference"])) > Decimal(check["tolerance"])
            or set(check["issue_codes"]) - {"STATEMENT_REPORTED_ROUNDING"}
        ):
            raise ValueError("a required equity check is unresolved, invalid or failed")
    return {
        "case_id": expected["case_id"],
        "checked_roles": checked,
        "manifest_digest": result["response"]["data_release_manifest_digest"],
        "statement_id": statements["statement_id"],
        "quality_status": statements["quality_status"],
    }


def verify_results(results: dict[str, dict], expected: dict[str, dict]) -> dict:
    if not expected or set(results) != set(expected):
        raise ValueError(
            "required case identities differ; counts do not prove coverage"
        )
    return {
        "status": "pass",
        "cases": [verify_case(results[key], expected[key]) for key in sorted(expected)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument(
        "--result", nargs=2, action="append", required=True, metavar=("CASE", "JSON")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    expected = {
        case["case_id"]: case for case in json.loads(args.oracle.read_text())["cases"]
    }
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
