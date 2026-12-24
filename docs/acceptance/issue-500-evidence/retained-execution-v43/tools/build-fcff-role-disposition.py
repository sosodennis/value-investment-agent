from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from fundamental_service.serialization import sha256_digest


ROLE_FACTS = (
    (
        "FY2023",
        "0000950170-25-046656",
        "revenue",
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "31507722",
    ),
    (
        "FY2023",
        "0000950170-25-046656",
        "operating_income",
        "us-gaap:OperatingIncomeLoss",
        "-5837246",
    ),
    (
        "FY2023",
        "0000950170-25-046656",
        "income_before_tax",
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
        "-5729012",
    ),
    (
        "FY2023",
        "0000950170-25-046656",
        "income_tax_expense",
        "us-gaap:IncomeTaxExpenseBenefit",
        "-1327428",
    ),
    (
        "FY2023",
        "0000950170-25-046656",
        "depreciation_and_amortization",
        "us-gaap:Depreciation",
        "1275078",
    ),
    (
        "FY2023",
        "0000950170-25-046656",
        "capital_expenditure",
        "us-gaap:PaymentsToAcquireProductiveAssets",
        "1078367",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "revenue",
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "26986627",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "operating_income",
        "us-gaap:OperatingIncomeLoss",
        "-5164054",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "income_before_tax",
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "-5043388",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "income_tax_expense",
        "us-gaap:IncomeTaxExpenseBenefit",
        "572226",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "depreciation_and_amortization",
        "us-gaap:Depreciation",
        "1173476",
    ),
    (
        "FY2024",
        "0000019871-26-000004",
        "capital_expenditure",
        "us-gaap:PaymentsToAcquireProductiveAssets",
        "651398",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "revenue",
        "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
        "27890260",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "operating_income",
        "us-gaap:OperatingIncomeLoss",
        "-1196717",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "income_before_tax",
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "-1178310",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "income_tax_expense",
        "us-gaap:IncomeTaxExpenseBenefit",
        "-95096",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "depreciation_and_amortization",
        "us-gaap:Depreciation",
        "1217647",
    ),
    (
        "FY2025",
        "0000019871-26-000004",
        "capital_expenditure",
        "us-gaap:PaymentsToAcquireProductiveAssets",
        "331669",
    ),
)

OWNER_BY_ROLE = {
    "revenue": "automatic_mapping.evaluate_automatic_mapping and registered_revenue.select_registered_revenue",
    "operating_income": "automatic_mapping.evaluate_automatic_mapping",
    "income_before_tax": "automatic_mapping.evaluate_automatic_mapping and registered income-before-tax selector",
    "income_tax_expense": "automatic_mapping.evaluate_automatic_mapping",
    "depreciation_and_amortization": "automatic_mapping.evaluate_automatic_mapping and registered_depreciation.select_registered_depreciation",
    "capital_expenditure": "automatic_mapping.evaluate_automatic_mapping and registered_capital_expenditure.select_registered_capital_expenditure",
}

EXPECTED_SOURCE_HASHES = {
    "0000950170-25-046656": "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503",
    "0000019871-26-000004": "570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1",
}


def read_json(path: Path) -> Any:
    return json.loads(path.read_bytes())


def write_once(path: Path, content: bytes) -> None:
    if path.exists():
        if path.read_bytes() != content:
            raise SystemExit(f"refusing to replace existing evidence {path}")
        return
    path.write_bytes(content)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validations", type=Path, required=True)
    parser.add_argument("--source-preparation", type=Path, required=True)
    parser.add_argument("--raw-original-review", type=Path, required=True)
    args = parser.parse_args()

    validation_items = read_json(args.validations)
    validations_by_accession = {
        item["payload"]["original"]["source"]["accession_number"]: item
        for item in validation_items
    }
    if set(validations_by_accession) != set(EXPECTED_SOURCE_HASHES):
        raise SystemExit("validation accessions differ from the frozen source set")

    preparation = read_json(args.source_preparation)
    preparation_payload = preparation["payload"]
    raw_original_review = read_json(args.raw_original_review)
    if (
        raw_original_review.get("protocol")
        != "issue500-retained-cvr-original-convertible-text-review-v2"
        or raw_original_review.get("first_required_role") != "convertible_instruments"
    ):
        raise SystemExit("retained raw-original role review protocol differs")
    raw_review_by_accession = {
        item["accession"]: item for item in raw_original_review["sources"]
    }
    if set(raw_review_by_accession) != set(EXPECTED_SOURCE_HASHES):
        raise SystemExit("raw-original review accessions differ from fixed sources")
    for accession, expected_sha256 in EXPECTED_SOURCE_HASHES.items():
        source_review = raw_review_by_accession[accession]
        term_counts = source_review["full_html_text_term_counts"]
        if (
            source_review["raw_sha256"] != expected_sha256
            or source_review["exact_fixed_source_match"] is not True
            or source_review["explicit_all_holder_convertible_absence_witness_found"]
            is not False
            or any(count != 0 for count in term_counts.values())
        ):
            raise SystemExit(f"raw-original review differs for {accession}")
    outcomes = {
        outcome["accession_number"]: outcome
        for outcome in preparation_payload["source_outcomes"]
    }
    if set(outcomes) != set(EXPECTED_SOURCE_HASHES):
        raise SystemExit(
            "source-preparation accessions differ from the frozen source set"
        )

    mapping_batch_by_accession: dict[str, dict[str, str]] = {}
    for accession, outcome in outcomes.items():
        reference = outcome["mapping_evidence_ref"]
        mapping_batch_by_accession[accession] = {
            "artifact_id": reference["artifact_id"],
            "sha256": reference["content_hash"],
        }
        if "convertible_instruments" not in outcome["missing_evidence"]:
            raise SystemExit(
                f"{accession} no longer abstains at convertible_instruments"
            )

    rows: list[dict[str, Any]] = []
    for period, accession, role, concept, expected_value in ROLE_FACTS:
        item = validations_by_accession[accession]
        source = item["payload"]["original"]["source"]
        if source["content_hash"] != EXPECTED_SOURCE_HASHES[accession]:
            raise SystemExit(f"{accession} raw source hash differs")
        period_year = period[-4:]
        period_start = f"{period_year}-01-01"
        period_end = f"{period_year}-12-31"
        facts = item["payload"]["original"]["report"]["facts"]
        matches = [
            fact
            for fact in facts
            if fact.get("concept") == concept
            and fact.get("period_start") == period_start
            and fact.get("period_end") == period_end
            and fact.get("value") == expected_value
            and fact.get("unit") == "iso4217:USD"
            and not fact.get("dimensions")
        ]
        unique = {sha256_digest(fact): fact for fact in matches}
        if len(unique) != 1:
            raise SystemExit(f"{period}/{role} has {len(unique)} exact source facts")
        observation_digest, fact = next(iter(unique.items()))
        rows.append(
            {
                "period": period,
                "period_start": period_start,
                "period_end": period_end,
                "role": role,
                "disposition": "eligible_at_automatic_mapping_owner",
                "present": True,
                "eligible": True,
                "missing": False,
                "conflict": False,
                "unsupported": False,
                "value": fact["value"],
                "unit": fact["unit"],
                "currency": "USD",
                "concept": fact["concept"],
                "observation_sha256": observation_digest,
                "source": {
                    "issuer_cik": source["cik"],
                    "accession": accession,
                    "raw_sha256": source["content_hash"],
                    "uri": source["uri"],
                    "available_at": source["available_at"],
                    "captured_at": source["captured_at"],
                    "parser_input_sha256": source["parser_input_hash"],
                },
                "validation_artifact": {
                    "artifact_id": item["artifact_id"],
                    "sha256": item["record"]["content_hash"],
                },
                "mapping_batch_artifact": mapping_batch_by_accession[accession],
                "owner": OWNER_BY_ROLE[role],
                "scope": "Mapping-level historical observation. No canonical valuation release or formal FCFF calculation.",
            }
        )

    stop_sources = []
    for accession in ("0000950170-25-046656", "0000019871-26-000004"):
        item = validations_by_accession[accession]
        original = item["payload"]["original"]
        source = original["source"]
        comparison_period = (
            " includes FY2023 comparison"
            if accession == "0000950170-25-046656"
            else " includes FY2024 comparison"
        )
        facts = original["report"]["facts"]
        convert_named_fact_count = sum(
            1
            for fact in facts
            if "convert" in str(fact.get("concept", "")).casefold()
            or "convert" in str(fact.get("value", "")).casefold()
        )
        stop_sources.append(
            {
                "period": f"FY{original['report_period_end'][:4]} source,{comparison_period}",
                "accession": accession,
                "raw_sha256": source["content_hash"],
                "validation_artifact_id": item["artifact_id"],
                "validation_artifact_sha256": item["record"]["content_hash"],
                "parser_fact_count": len(facts),
                "convert_named_fact_count": convert_named_fact_count,
                "available_at": source["available_at"],
                "currency": "USD",
            }
        )
        if convert_named_fact_count != 0:
            raise SystemExit(f"{accession} has a convert-named parsed fact")

    source_preparation_path = args.source_preparation.resolve()
    stop = {
        "role": "convertible_instruments",
        "disposition": "missing_and_unsupported",
        "present": False,
        "eligible": False,
        "missing": True,
        "conflict": False,
        "unsupported": True,
        "owner": "automatic source preparation / valuation_preparation capital bridge gate",
        "reason": "Neither exact retained filing contains convertible, conversion, debenture, or exchangeable-note wording in full HTML text, and neither parser fact set has a qualifying convertible fact observation. This does not supply an explicit all-holder absence witness. No CVR registered all-holder absence rule exists.",
        "preparation_status": preparation_payload["status"],
        "preparation_issue_codes": preparation_payload["issue_codes"],
        "preparation_artifact_id": preparation["artifact_id"],
        "preparation_artifact_sha256": hashlib.sha256(
            source_preparation_path.read_bytes()
        ).hexdigest(),
        "raw_original_text_review": {
            "protocol": raw_original_review["protocol"],
            "artifact_file": args.raw_original_review.name,
            "artifact_file_sha256": hashlib.sha256(
                args.raw_original_review.read_bytes()
            ).hexdigest(),
            "sources": [
                {
                    "accession": accession,
                    "raw_sha256": raw_review_by_accession[accession]["raw_sha256"],
                    "raw_bytes": raw_review_by_accession[accession]["raw_bytes"],
                    "full_html_text_term_counts": raw_review_by_accession[accession][
                        "full_html_text_term_counts"
                    ],
                    "explicit_all_holder_convertible_absence_witness_found": False,
                }
                for accession in (
                    "0000950170-25-046656",
                    "0000019871-26-000004",
                )
            ],
        },
        "sources": stop_sources,
        "stop_condition": "Stop at convertible_instruments. Do not classify later capital roles or produce a release, calculation, positive workspace result, or Decimal oracle until a retained source with an eligible observation or formal all-holder absence witness is admitted.",
    }
    artifact = {
        "protocol": "issue500-cvr-fcff-role-disposition-v43",
        "issuer": {
            "name": "Chicago Rivet & Machine Co.",
            "cik": "0000019871",
            "ticker": "CVR",
            "security": "Common Stock, par value $1.00 per share",
        },
        "model": {"id": "fcff_dcf", "version": "fcff_dcf-v2"},
        "valuation_cutoff": "2026-12-16T13:02:47Z",
        "currency": "USD",
        "annual_history": {
            "status": "six_required_fcff_history_roles_eligible_at_automatic_mapping_owner",
            "periods": ["FY2023", "FY2024", "FY2025"],
            "roles": rows,
            "formal_fcff_admission": "blocked. Source preparation has no preparation or calculation artifact",
        },
        "first_required_role_stop": stop,
    }
    output = Path(__file__).resolve().parents[1] / "fcff-role-disposition-v43.json"
    write_once(output, json.dumps(artifact, sort_keys=True, indent=2).encode() + b"\n")
    print(
        json.dumps(
            {
                "output": output.as_posix(),
                "role_count": len(rows),
                "first_missing_role": stop["role"],
                "status": preparation_payload["status"],
                "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
