from __future__ import annotations

import hashlib
import inspect
import json
from collections import Counter
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fundamental_service.contracts import SecCapturedSourceEvidenceV1
from fundamental_service.source_errors import SnapshotError
from fundamental_service.source_acquisition import SecAcquisitionUseCase


CONTENT_ROOT = Path("/var/lib/fundamental/content")
PREPARATION_HASH = "4fb5fb3311d8c1af1457c1abca64de96bd21f93c96bc218056abaab6b2c0862b"
PREPARATION_ID = "original-preparation:55c1940e60a3b1ff7cee5e6f77eb5eb0f963e19596c3183c605f0e3bf1df3d19"
LOADER_READS: list[dict[str, Any]] = []


def content_path(content_hash: str, media_type: str) -> Path:
    suffix = ".json" if media_type == "application/json" else ".bin"
    return CONTENT_ROOT / content_hash[:2] / f"{content_hash}{suffix}"


def verified_read(content_hash: str, media_type: str) -> bytes:
    payload = content_path(content_hash, media_type).read_bytes()
    if hashlib.sha256(payload).hexdigest() != content_hash:
        raise RuntimeError(f"retained_content_hash_mismatch:{content_hash}")
    LOADER_READS.append(
        {
            "purpose": "load retained original-preparation inputs",
            "content_hash": content_hash,
            "media_type": media_type,
            "bytes": len(payload),
        }
    )
    return payload


class InstrumentedContentStore:
    def __init__(self, *, corrupt_hash: str | None = None) -> None:
        self.corrupt_hash = corrupt_hash
        self.stage = "unset"
        self.events: list[dict[str, Any]] = []

    def get(self, content_hash: str, *, media_type: str) -> bytes:
        payload = verified_read(content_hash, media_type)
        self.events.append(
            {
                "stage": self.stage,
                "content_hash": content_hash,
                "media_type": media_type,
                "bytes": len(payload),
            }
        )
        if self.corrupt_hash == content_hash:
            return payload[:-1] + bytes([payload[-1] ^ 1])
        return payload


def read_originals() -> list[dict[str, Any]]:
    preparation_bytes = verified_read(PREPARATION_HASH, "application/json")
    preparation = json.loads(preparation_bytes)
    if len(preparation["filings"]) != 5:
        raise RuntimeError("expected_exactly_five_original_validations")
    rows = []
    for selected in preparation["filings"]:
        reference = selected["validation"]
        validation_bytes = verified_read(
            reference["content_hash"], reference["media_type"]
        )
        validation = json.loads(validation_bytes)
        request = validation["request"]
        if hashlib.sha256(validation_bytes).hexdigest() != reference["content_hash"]:
            raise RuntimeError("validation_artifact_hash_mismatch")
        sources = tuple(
            SecCapturedSourceEvidenceV1.model_validate_json(
                json.dumps(item, separators=(",", ":"))
            )
            for item in validation["captured_sources"]
        )
        rows.append(
            {
                "accession_number": request["filing"]["accession_number"],
                "filing_date": date.fromisoformat(request["filing"]["filing_date"]),
                "taxonomy_manifest_id": request["runtime"]["taxonomy_manifest_id"],
                "validation_artifact_id": reference["artifact_id"],
                "validation_content_hash": reference["content_hash"],
                "captured_sources": sources,
            }
        )
    return rows


def restore_sources(
    rows: list[dict[str, Any]],
    *,
    omit_dts: bool = False,
    corrupt_hash: str | None = None,
) -> tuple[InstrumentedContentStore, list[dict[str, Any]]]:
    store = InstrumentedContentStore(corrupt_hash=corrupt_hash)
    owner = object.__new__(SecAcquisitionUseCase)
    owner.content_store = store
    restored = []
    for row in rows:
        sources = row["captured_sources"]
        if omit_dts:
            sources = tuple(
                item for item in sources if item.source_id != "sec-taxonomy"
            )
        store.stage = f"restore:{row['accession_number']}"
        try:
            items = owner._restore_original_sources(
                SimpleNamespace(captured_sources=sources),
                SimpleNamespace(taxonomy_manifest_id=row["taxonomy_manifest_id"]),
                filing_date=row["filing_date"],
            )
        except SnapshotError as error:
            raise RuntimeError(f"restore_refused:{error.code}") from error
        restored.append(
            {
                "accession_number": row["accession_number"],
                "captured_source_count": len(sources),
                "restored_source_count": len(items),
            }
        )
    return store, restored


def summarize_events(events: list[dict[str, Any]]) -> dict[str, Any]:
    counts: Counter[tuple[str, str, str]] = Counter()
    byte_counts: Counter[tuple[str, str, str]] = Counter()
    for item in events:
        key = (item["stage"], item["content_hash"], item["media_type"])
        counts[key] += 1
        byte_counts[key] += item["bytes"]
    return {
        "get_calls": len(events),
        "payload_bytes": sum(item["bytes"] for item in events),
        "unique_hash_media_type_pairs": len(
            {(item["content_hash"], item["media_type"]) for item in events}
        ),
        "by_stage_hash_media_type": [
            {
                "stage": stage,
                "content_hash": content_hash,
                "media_type": media_type,
                "get_calls": count,
                "payload_bytes": byte_counts[(stage, content_hash, media_type)],
            }
            for (stage, content_hash, media_type), count in sorted(counts.items())
        ],
    }


def parent_archive_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for row in rows:
        archives = [
            item
            for item in row["captured_sources"]
            if item.source_id == "sec-filing-archive"
        ]
        dts_members = [
            item for item in row["captured_sources"] if item.source_id == "sec-taxonomy"
        ]
        if len(archives) != 1:
            raise RuntimeError("expected_one_archive_source_per_filing")
        archive = archives[0]
        expected_parent_gets = len(dts_members) + 1
        result.append(
            {
                "accession_number": row["accession_number"],
                "parent_archive_sha256": archive.content_hash,
                "parent_archive_media_type": archive.media_type,
                "parent_archive_bytes": archive.received_size,
                "dts_member_count": len(dts_members),
                "current_parent_get_formula": "N_dts_members + 1",
                "expected_current_parent_gets": expected_parent_gets,
                "current_duplicate_parent_bytes_per_restore": archive.received_size
                * len(dts_members),
                "dts_members": [
                    {
                        "name": item.uri.rsplit("#member=", 1)[-1],
                        "content_sha256": item.content_hash,
                        "media_type": item.media_type,
                        "received_size": item.received_size,
                    }
                    for item in dts_members
                ],
            }
        )
    return result


def run_corruption_control(
    row: dict[str, Any], source: SecCapturedSourceEvidenceV1
) -> dict[str, Any]:
    store = InstrumentedContentStore(corrupt_hash=source.content_hash)
    owner = object.__new__(SecAcquisitionUseCase)
    owner.content_store = store
    store.stage = f"corruption-control:{row['accession_number']}"
    try:
        owner._restore_original_sources(
            SimpleNamespace(captured_sources=row["captured_sources"]),
            SimpleNamespace(taxonomy_manifest_id=row["taxonomy_manifest_id"]),
            filing_date=row["filing_date"],
        )
    except SnapshotError as error:
        return {
            "refused": True,
            "issue_code": error.code,
            "get_calls": len(store.events),
        }
    raise RuntimeError("corrupted_source_was_accepted")


def main() -> None:
    rows = read_originals()
    first = rows[0]
    dts = next(
        item for item in first["captured_sources"] if item.source_id == "sec-taxonomy"
    )
    archive = next(
        item
        for item in first["captured_sources"]
        if item.source_id == "sec-filing-archive"
    )
    cold_store, restored = restore_sources(rows)
    repeat_store, repeated = restore_sources(rows)
    no_dts_store, no_dts_restored = restore_sources(rows, omit_dts=True)
    archive_control = run_corruption_control(first, archive)
    member_control = run_corruption_control(first, dts)
    result = {
        "protocol": "issue500-v25-msft-dts-parent-read-probe-v1",
        "measurement_scope": "actual retained V25 original-preparation artifact; direct source-owner _restore_original_sources calls only",
        "preparation_artifact_id": PREPARATION_ID,
        "preparation_content_hash": PREPARATION_HASH,
        "read_only": True,
        "network_requests": 0,
        "originals": [
            {
                "accession_number": row["accession_number"],
                "validation_artifact_id": row["validation_artifact_id"],
                "validation_content_hash": row["validation_content_hash"],
                "captured_source_count": len(row["captured_sources"]),
            }
            for row in rows
        ],
        "parent_archives": parent_archive_summary(rows),
        "restore_pass_1": {
            **summarize_events(cold_store.events),
            "restored": restored,
        },
        "restore_pass_2": {
            **summarize_events(repeat_store.events),
            "restored": repeated,
        },
        "no_dts_control": {
            **summarize_events(no_dts_store.events),
            "restored": no_dts_restored,
        },
        "corrupted_parent_control": archive_control,
        "corrupted_member_control": member_control,
        "retained_input_loader_reads": {
            "get_calls": len(LOADER_READS),
            "payload_bytes": sum(item["bytes"] for item in LOADER_READS),
            "reads": LOADER_READS,
        },
        "source_acquisition_code_sha256": hashlib.sha256(
            Path(inspect.getsourcefile(SecAcquisitionUseCase)).read_bytes()
        ).hexdigest(),
        "block_device_io_measured": False,
        "postgres_metadata_io_measured": False,
        "limitation": "The probe counts source content-file payload reads separately from retained validation-artifact loader reads. It does not equate these bytes with process rchar or Docker BLOCK I/O. The host filesystem page-cache state is unknown.",
    }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
