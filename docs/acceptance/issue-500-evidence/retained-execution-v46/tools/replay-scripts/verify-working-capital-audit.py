from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--retained", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(args.audit.read_bytes())
    by_period = {}
    for row in audit["rows"]:
        by_period.setdefault(
            (row["period"], row["source"]["validation_artifact_sha256"]), []
        ).append(row)

    validated = 0
    for (_, validation_sha), rows in sorted(by_period.items()):
        path = args.retained / "content" / validation_sha[:2] / f"{validation_sha}.json"
        payload = json.loads(path.read_bytes())
        original = payload["original"]
        assert original["source"]["content_hash"] == rows[0]["source"]["raw_sha256"]
        facts = original["report"]["facts"]
        for row in rows:
            expected_concept = row["concept_or_registered_selector"]
            if expected_concept.startswith("registered:"):
                concepts = {
                    "us-gaap:AccruedLiabilitiesCurrent",
                    "us-gaap:EmployeeRelatedLiabilitiesCurrent",
                }
            else:
                concepts = {expected_concept}
            matches = [
                fact
                for fact in facts
                if fact["concept"] in concepts
                and fact.get("instant") == row["period_end"]
                and fact.get("period_start") is None
                and fact.get("period_end") is None
                and fact["unit"] == row["unit"]
                and not fact["dimensions"]
            ]
            if expected_concept.startswith("registered:"):
                matches = [
                    fact
                    for fact in matches
                    if fact["concept"] == "us-gaap:AccruedLiabilitiesCurrent"
                ]
            assert matches, (row["role"], row["period"])
            assert any(fact["value"] == row["value"] for fact in matches), (
                row["role"],
                row["period"],
            )
            validated += 1
    assert validated == 18
    print(
        json.dumps(
            {"validated_rows": validated, "status": "PASS_RETAINED_WC_FACTS"},
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
