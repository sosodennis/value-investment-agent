from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from fundamental_service.automatic_mapping import AutomaticMappingDecisionV1
from fundamental_service.issuer_release_evidence import original_rebuilt_facts
from fundamental_service.original_issuer import (
    OriginalIssuerEvidenceV1,
    compose_issuer_operating_source,
)

RETAINED = Path("/retained/content")
ROLES = {
    "operating_current_receivables",
    "inventory",
    "contract_assets",
    "operating_current_payables",
    "accrued_operating_liabilities",
    "deferred_revenue",
}
BATCHES = (
    "055cfb8872109cac9134b7a69066d93d17ce513aab3355f1ab8e225557bf1077",
    "462796f6e6266560dcc5dd52ae8fd49cb4f7c923a2897a0723ae8cb576560223",
)
VALIDATIONS = (
    "ef512e03ffab5c462c6e3379b15d2083e39359e7e238415158a91da2d62b260f",
    "f2714ea64dc396ab5aac8d746edca9c623c1f31940a0087e5f85cb52aac2f223",
)


def read_digest(digest: str) -> object:
    return json.loads((RETAINED / digest[:2] / f"{digest}.json").read_bytes())


def main() -> None:
    originals = tuple(
        OriginalIssuerEvidenceV1.model_validate_json(
            json.dumps(read_digest(digest)["original"])
        )
        for digest in VALIDATIONS
    )
    report_replays = tuple(original.report.replay_digest() for original in originals)
    snapshot = compose_issuer_operating_source(
        originals,
        valuation_timestamp=datetime(2026, 12, 16, 13, 2, 47, tzinfo=UTC),
    )
    mappings = {}
    approved_rows = 0
    for batch_digest in BATCHES:
        for role in read_digest(batch_digest)["roles"]:
            if role["normalized_field"] not in ROLES:
                continue
            assert role["status"] == "approved"
            decision = AutomaticMappingDecisionV1.model_validate_json(
                json.dumps(read_digest(role["decision"]["content_hash"]))
            )
            mappings[decision.mapping.decision_id] = decision.mapping
            approved_rows += 1
    try:
        facts = original_rebuilt_facts(snapshot, mappings)
    except Exception as error:
        print(
            json.dumps(
                {
                    "status": "BLOCKED_PARSER_REPORT_MISMATCH",
                    "approved_mapping_rows": approved_rows,
                    "mapping_count": len(mappings),
                    "current_validation_report_replays": report_replays,
                    "required_mapping_report_replays": (
                        "bf6de5163e523ea848e370b7750649d737d453bceafeec5945054ced96bf4a02",
                        "0f435bb108d2233a7aefedb3a2ebad244ce08b565ff86ed4e0d3e995a7ca9a22",
                    ),
                    "error_type": type(error).__name__,
                    "error": str(error),
                },
                sort_keys=True,
            )
        )
        raise
    counts = Counter(fact.normalized_field for fact in facts)
    print(
        json.dumps(
            {
                "status": "PASS_REBUILT_CANDIDATE_FACTS",
                "approved_mapping_rows": approved_rows,
                "mapping_count": len(mappings),
                "fact_count": len(facts),
                "role_counts": dict(sorted(counts.items())),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
