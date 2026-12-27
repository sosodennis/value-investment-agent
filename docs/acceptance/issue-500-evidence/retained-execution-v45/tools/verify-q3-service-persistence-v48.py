from __future__ import annotations

import json
import os
from pathlib import Path

from sqlalchemy import text

from fundamental_service.content_publication import (
    configured_content_publication_access,
)
from fundamental_service.metadata import (
    PostgresArtifactStore,
    PostgresContentStore,
    PostgresMetadataStore,
)

RESULT_PATH = Path("/evidence/service-owner-result.json")


def read_audits(metadata: PostgresMetadataStore, correlations: tuple[str, ...]):
    async def query():
        async with metadata._runner._engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT correlation_id, outcome, source_hashes "
                    "FROM fundamental.source_acquisition_audits "
                    "WHERE correlation_id = ANY(:correlation_ids) "
                    "ORDER BY correlation_id"
                ),
                {"correlation_ids": list(correlations)},
            )
            return [dict(row) for row in result.mappings().all()]

    return metadata._runner.run(query())


result = json.loads(RESULT_PATH.read_bytes())
metadata = PostgresMetadataStore(
    os.environ["FUNDAMENTAL_SERVICE_DATABASE_URL"],
    auto_migrate=False,
)
metadata.start()
try:
    content = PostgresContentStore(
        Path(os.environ["FUNDAMENTAL_SERVICE_DATA_ROOT"]) / "content",
        metadata,
        publication_access=configured_content_publication_access(),
    )
    artifacts = PostgresArtifactStore(metadata, content)
    decisions = (
        result["cash"]["decision"],
        result["common_shares"]["decision"],
        result["operating_leases"]["decision"],
        result["preferred_stock"]["decision"],
        result["held_for_sale_asset"]["decision"],
    )
    persisted = {
        item["artifact_id"]: item["content_hash"]
        for item in result["persisted_decisions"]
    }
    assert len(persisted) == 5
    persisted_payloads = []
    for artifact_id, content_hash in persisted.items():
        record = artifacts.get(artifact_id)
        body = artifacts.read(artifact_id)
        assert record.content_hash == content_hash
        persisted_payloads.append(json.dumps(json.loads(body), sort_keys=True))
    assert sorted(persisted_payloads) == sorted(
        json.dumps(decision, sort_keys=True) for decision in decisions
    )

    expected_audits = {item["correlation_id"]: item for item in result["audits"]}
    actual_audits = read_audits(metadata, tuple(expected_audits))
    assert len(actual_audits) == 5
    for actual in actual_audits:
        expected = expected_audits[actual["correlation_id"]]
        assert actual["outcome"] == expected["outcome"]
        assert sorted(set(actual["source_hashes"])) == sorted(
            set(expected["source_hashes"])
        )

    print(
        json.dumps(
            {
                "protocol": "issue500-q3-service-persistence-recheck-v48",
                "decision_artifacts_verified": len(persisted),
                "audit_rows_verified": len(actual_audits),
                "status": "PASS",
            },
            sort_keys=True,
        )
    )
finally:
    metadata.close()
