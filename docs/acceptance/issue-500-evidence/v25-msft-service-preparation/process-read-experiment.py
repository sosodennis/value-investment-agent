from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fundamental_service.contracts import SecCapturedSourceEvidenceV1
from fundamental_service.snapshots import CapturedSource
from fundamental_service.source_errors import SnapshotError
import fundamental_service.source_acquisition as source_acquisition_module
from fundamental_service.source_acquisition import SecAcquisitionUseCase


CONTENT_ROOT = Path("/var/lib/fundamental/content")
PREPARATION_HASH = "4fb5fb3311d8c1af1457c1abca64de96bd21f93c96bc218056abaab6b2c0862b"
PREPARATION_ID = "original-preparation:55c1940e60a3b1ff7cee5e6f77eb5eb0f963e19596c3183c605f0e3bf1df3d19"
BASELINE_REVISION = "2bad057b427de70bb4273e4c933dce4e7719b1bc"
BASELINE_SOURCE_SHA256 = (
    "fd5b0c1752fe30feffa4c6a6600c6abdcb59972d0df6f612cfc44f9a183a2db6"
)
BASELINE_PREPARATION_SOURCE_SHA256 = (
    "7e7facd00d1b43406880ecd9515f128ff1a69c0b65fcb823517335bcd54ffaad"
)
PROBE_IMAGE = "value-investment-agent-issue500-v21-prsi-fundamental-service:latest"
PROBE_IMAGE_ID = (
    "sha256:f72a54cf2c7bb7c28071b5618b9d9e97628bca9234f383f23fdd45783ecc35c2"
)
PARSER_INVOCATIONS = 0


def content_path(content_hash: str, media_type: str) -> Path:
    suffix = ".json" if media_type == "application/json" else ".bin"
    return CONTENT_ROOT / content_hash[:2] / f"{content_hash}{suffix}"


def read_process_io() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path("/proc/self/io").read_text().splitlines():
        key, raw = line.split(":", 1)
        values[key] = int(raw.strip())
    return values


class CountingContentStore:
    def __init__(self, *, corrupt_hash: str | None = None) -> None:
        self.corrupt_hash = corrupt_hash
        self.calls: list[dict[str, Any]] = []
        self.hash_bytes = 0
        self.hash_cpu_ns = 0
        self.caller_hash_bytes = 0
        self.caller_hash_cpu_ns = 0

    def get(self, content_hash: str, *, media_type: str) -> bytes:
        payload = content_path(content_hash, media_type).read_bytes()
        started = time.process_time_ns()
        actual = hashlib.sha256(payload).hexdigest()
        self.hash_cpu_ns += time.process_time_ns() - started
        self.hash_bytes += len(payload)
        if actual != content_hash:
            raise SnapshotError("SOURCE_HASH_MISMATCH", "retained bytes differ")
        self.calls.append(
            {
                "content_hash": content_hash,
                "media_type": media_type,
                "payload_bytes": len(payload),
            }
        )
        if self.corrupt_hash == content_hash:
            return payload[:-1] + bytes((payload[-1] ^ 1,))
        return payload

    def caller_sha256(self, payload: bytes) -> str:
        started = time.process_time_ns()
        digest = hashlib.sha256(payload).hexdigest()
        self.caller_hash_cpu_ns += time.process_time_ns() - started
        self.caller_hash_bytes += len(payload)
        return digest


def load_retained_originals() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    started_io = read_process_io()
    started_cpu = time.process_time_ns()
    prep_bytes = content_path(PREPARATION_HASH, "application/json").read_bytes()
    if hashlib.sha256(prep_bytes).hexdigest() != PREPARATION_HASH:
        raise RuntimeError("preparation_hash_mismatch")
    prep = json.loads(prep_bytes)
    rows: list[dict[str, Any]] = []
    loader_hash_bytes = len(prep_bytes)
    loader_hash_cpu_ns = time.process_time_ns() - started_cpu
    validation_refs = []
    for item in prep["filings"]:
        reference = item["validation"]
        raw = content_path(
            reference["content_hash"], reference["media_type"]
        ).read_bytes()
        hash_started = time.process_time_ns()
        digest = hashlib.sha256(raw).hexdigest()
        loader_hash_cpu_ns += time.process_time_ns() - hash_started
        loader_hash_bytes += len(raw)
        if digest != reference["content_hash"]:
            raise RuntimeError("validation_hash_mismatch")
        validation = json.loads(raw)
        request = validation["request"]
        integrity = validation.get("integrity") or {}
        rows.append(
            {
                "accession_number": request["filing"]["accession_number"],
                "filing_date": date.fromisoformat(request["filing"]["filing_date"]),
                "taxonomy_manifest_id": request["runtime"]["taxonomy_manifest_id"],
                "validation_artifact_id": reference["artifact_id"],
                "validation_content_hash": reference["content_hash"],
                "validation_source_references": tuple(
                    [
                        (source["content_hash"], source["media_type"])
                        for source in validation.get("responses", ())
                    ]
                    + [
                        (source["content_hash"], source["media_type"])
                        for source in validation.get("captured_sources", ())
                    ]
                    + [
                        (
                            digest,
                            "application/json"
                            if integrity.get("inline_documents")
                            and digest == integrity.get("parser_input_hash")
                            else validation.get("primary_media_type")
                            or "application/octet-stream",
                        )
                        for digest in (integrity.get("parser_content_hashes", ()))
                    ]
                ),
                "captured_sources": tuple(
                    SecCapturedSourceEvidenceV1.model_validate_json(
                        json.dumps(source, separators=(",", ":"))
                    )
                    for source in validation["captured_sources"]
                ),
            }
        )
        validation_refs.append(
            {
                "artifact_id": reference["artifact_id"],
                "content_hash": reference["content_hash"],
                "bytes": len(raw),
            }
        )
    ended_io = read_process_io()
    loader = {
        "rchar": ended_io["rchar"] - started_io["rchar"],
        "syscr": ended_io["syscr"] - started_io["syscr"],
        "read_bytes": ended_io["read_bytes"] - started_io["read_bytes"],
        "wchar": ended_io["wchar"] - started_io["wchar"],
        "write_bytes": ended_io["write_bytes"] - started_io["write_bytes"],
        "get_calls": 1 + len(validation_refs),
        "payload_bytes": len(prep_bytes)
        + sum(item["bytes"] for item in validation_refs),
        "hash_bytes": loader_hash_bytes,
        "hash_cpu_ns": loader_hash_cpu_ns,
        "preparation_artifact_id": PREPARATION_ID,
        "validation_artifacts": validation_refs,
    }
    if len(rows) != 5:
        raise RuntimeError("expected_five_originals")
    return rows, loader


def baseline_restore(
    row: dict[str, Any], content_store: CountingContentStore
) -> tuple[CapturedSource, ...]:
    """Mirror the pre-memo `_restore_original_sources` implementation."""
    restored = []
    sources = row["captured_sources"]
    by_uri = {item.uri: item for item in sources}
    for retained in sources:
        content = content_store.get(
            retained.content_hash, media_type=retained.media_type
        )
        if content_store.caller_sha256(content) != retained.content_hash:
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "retained source bytes differ"
            )
        response = (
            by_uri[retained.uri.split("#member=", 1)[0]]
            if retained.source_id == "sec-taxonomy"
            else retained
        )
        response_content = (
            content_store.get(response.content_hash, media_type=response.media_type)
            if response is not retained
            else content
        )
        if len(response_content) != retained.received_size:
            raise SnapshotError(
                "ORIGINAL_PREPARATION_INVALID", "retained response size differs"
            )
        restored.append(
            CapturedSource(
                source_id=retained.source_id,
                uri=retained.uri,
                role=retained.role,
                content=content,
                media_type=retained.media_type,
                http_status=retained.http_status,
                available_at=retained.available_at,
                captured_at=retained.captured_at,
                publication_at=retained.publication_at,
                accession_number=retained.accession_number,
                form=retained.form,
                filed_at=retained.filed_at,
                filing_version=retained.accession_number,
                taxonomy_manifest_id=(
                    row["taxonomy_manifest_id"]
                    if retained.source_id == "sec-taxonomy"
                    else None
                ),
                response_headers=retained.response_headers,
                declared_size=retained.declared_size,
                received_size=retained.received_size,
            )
        )
    return tuple(restored)


def output_digest(sources: tuple[CapturedSource, ...]) -> str:
    return hashlib.sha256(
        json.dumps(
            [
                {
                    "source_id": source.source_id,
                    "uri": source.uri,
                    "role": source.role.value,
                    "content_sha256": hashlib.sha256(source.content).hexdigest(),
                    "content_bytes": len(source.content),
                    "media_type": source.media_type,
                    "http_status": source.http_status,
                    "available_at": source.available_at.isoformat(),
                    "captured_at": source.captured_at.isoformat()
                    if source.captured_at
                    else None,
                    "publication_at": source.publication_at.isoformat()
                    if source.publication_at
                    else None,
                    "accession_number": source.accession_number,
                    "form": source.form,
                    "filed_at": source.filed_at.isoformat()
                    if source.filed_at
                    else None,
                    "filing_version": source.filing_version,
                    "taxonomy_manifest_id": source.taxonomy_manifest_id,
                    "response_headers": source.response_headers,
                    "declared_size": source.declared_size,
                    "received_size": source.received_size,
                }
                for source in sources
            ],
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def run_pass(
    rows: list[dict[str, Any]],
    *,
    implementation: str,
    corrupt_hash: str | None = None,
) -> dict[str, Any]:
    store = CountingContentStore(corrupt_hash=corrupt_hash)
    owner = object.__new__(SecAcquisitionUseCase)
    owner.content_store = store
    outputs = []
    started_io = read_process_io()
    started_cpu = time.process_time_ns()
    for row in rows:
        started = time.process_time_ns()
        original_hashlib = source_acquisition_module.hashlib
        source_acquisition_module.hashlib = SimpleNamespace(
            sha256=lambda payload=b"": SimpleNamespace(
                hexdigest=lambda: store.caller_sha256(payload)
            )
        )
        try:
            if implementation == "before":
                output = baseline_restore(row, store)
            else:
                output = owner._restore_original_sources(
                    SimpleNamespace(captured_sources=row["captured_sources"]),
                    SimpleNamespace(taxonomy_manifest_id=row["taxonomy_manifest_id"]),
                    filing_date=row["filing_date"],
                )
        except SnapshotError as error:
            outputs.append(
                {
                    "accession_number": row["accession_number"],
                    "refused": True,
                    "issue_code": error.code,
                    "wall_cpu_ns": time.process_time_ns() - started,
                }
            )
        else:
            outputs.append(
                {
                    "accession_number": row["accession_number"],
                    "refused": False,
                    "source_count": len(output),
                    "output_digest": output_digest(output),
                    "wall_cpu_ns": time.process_time_ns() - started,
                }
            )
        finally:
            source_acquisition_module.hashlib = original_hashlib
    ended_io = read_process_io()
    return {
        "implementation": implementation,
        "proc_io": {
            key: ended_io[key] - started_io[key]
            for key in ("rchar", "syscr", "read_bytes", "wchar", "write_bytes")
        },
        "content_store": {
            "get_calls": len(store.calls),
            "payload_bytes": sum(item["payload_bytes"] for item in store.calls),
            "hash_bytes": store.hash_bytes + store.caller_hash_bytes,
            "store_hash_bytes": store.hash_bytes,
            "caller_hash_bytes": store.caller_hash_bytes,
            "store_hash_cpu_ns": store.hash_cpu_ns,
            "caller_hash_cpu_ns": store.caller_hash_cpu_ns,
            "calls_by_stage_and_identity": _summarize_calls(store.calls),
        },
        "python_cpu_ns": time.process_time_ns() - started_cpu,
        "parser_invocations": PARSER_INVOCATIONS,
        "outputs": outputs,
    }


def run_validation_source_checks(
    rows: list[dict[str, Any]], *, deduplicate_within_validation: bool
) -> dict[str, Any]:
    """Measure the source-content portion of read_validation on retained inputs."""
    store = CountingContentStore()
    source_io_start = read_process_io()
    source_cpu_start = time.process_time_ns()
    for row in rows:
        seen: set[tuple[str, str]] = set()
        for content_hash, media_type in row["validation_source_references"]:
            identity = (content_hash, media_type)
            if deduplicate_within_validation and identity in seen:
                continue
            payload = store.get(content_hash, media_type=media_type)
            if store.caller_sha256(payload) != content_hash:
                raise SnapshotError("ORIGINAL_PREPARATION_INVALID", "source differs")
            if deduplicate_within_validation:
                seen.add(identity)
    source_io_end = read_process_io()
    source_checks = {
        "proc_io": {
            key: source_io_end[key] - source_io_start[key]
            for key in ("rchar", "syscr", "read_bytes", "wchar", "write_bytes")
        },
        "get_calls": len(store.calls),
        "payload_bytes": sum(item["payload_bytes"] for item in store.calls),
        "store_hash_bytes": store.hash_bytes,
        "caller_hash_bytes": store.caller_hash_bytes,
        "hash_bytes": store.hash_bytes + store.caller_hash_bytes,
        "store_hash_cpu_ns": store.hash_cpu_ns,
        "caller_hash_cpu_ns": store.caller_hash_cpu_ns,
        "python_cpu_ns": time.process_time_ns() - source_cpu_start,
        "calls_by_stage_and_identity": _summarize_calls(store.calls),
    }

    close_store = CountingContentStore()
    close_io_start = read_process_io()
    close_cpu_start = time.process_time_ns()
    unique_identities = sorted(
        {identity for row in rows for identity in row["validation_source_references"]}
    )
    for content_hash, media_type in unique_identities:
        payload = close_store.get(content_hash, media_type=media_type)
        if close_store.caller_sha256(payload) != content_hash:
            raise SnapshotError("ORIGINAL_PREPARATION_INVALID", "source differs")
    close_io_end = read_process_io()
    closing_verification = {
        "proc_io": {
            key: close_io_end[key] - close_io_start[key]
            for key in ("rchar", "syscr", "read_bytes", "wchar", "write_bytes")
        },
        "get_calls": len(close_store.calls),
        "payload_bytes": sum(item["payload_bytes"] for item in close_store.calls),
        "store_hash_bytes": close_store.hash_bytes,
        "caller_hash_bytes": close_store.caller_hash_bytes,
        "hash_bytes": close_store.hash_bytes + close_store.caller_hash_bytes,
        "store_hash_cpu_ns": close_store.hash_cpu_ns,
        "caller_hash_cpu_ns": close_store.caller_hash_cpu_ns,
        "python_cpu_ns": time.process_time_ns() - close_cpu_start,
        "calls_by_stage_and_identity": _summarize_calls(close_store.calls),
    }
    return {
        "scope": "replay of read_validation source and parser-content hash references from retained JSON, plus one unique-set close verification",
        "deduplicate_within_validation": deduplicate_within_validation,
        "validation_references": sum(
            len(row["validation_source_references"]) for row in rows
        ),
        "unique_hash_media_type_pairs": len(unique_identities),
        "unique_hash_media_type_digest": hashlib.sha256(
            json.dumps(unique_identities, separators=(",", ":")).encode()
        ).hexdigest(),
        "source_checks": source_checks,
        "closing_verification": closing_verification,
        "combined_proc_rchar": (
            source_checks["proc_io"]["rchar"] + closing_verification["proc_io"]["rchar"]
        ),
        "combined_content_get_calls": (
            source_checks["get_calls"] + closing_verification["get_calls"]
        ),
        "combined_payload_bytes": (
            source_checks["payload_bytes"] + closing_verification["payload_bytes"]
        ),
        "combined_hash_bytes": (
            source_checks["hash_bytes"] + closing_verification["hash_bytes"]
        ),
    }


def _summarize_calls(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: Counter[tuple[str, str]] = Counter(
        (item["content_hash"], item["media_type"]) for item in calls
    )
    return [
        {
            "content_hash": content_hash,
            "media_type": media_type,
            "get_calls": count,
            "payload_bytes_per_call": next(
                item["payload_bytes"]
                for item in calls
                if item["content_hash"] == content_hash
                and item["media_type"] == media_type
            ),
        }
        for (content_hash, media_type), count in sorted(counts.items())
    ]


def run_control(
    rows: list[dict[str, Any]], *, implementation: str, source_index: int
) -> dict[str, Any]:
    row = rows[0]
    source = row["captured_sources"][source_index]
    return run_pass(
        rows[:1], implementation=implementation, corrupt_hash=source.content_hash
    )


def main() -> None:
    rows, loader_stage = load_retained_originals()
    before_first = run_pass(rows, implementation="before")
    before_warm = run_pass(rows, implementation="before")
    after_first = run_pass(rows, implementation="after")
    after_warm = run_pass(rows, implementation="after")
    validation_baseline = run_validation_source_checks(
        rows, deduplicate_within_validation=False
    )
    validation_candidate = run_validation_source_checks(
        rows, deduplicate_within_validation=True
    )
    no_dts_row = {
        **rows[0],
        "captured_sources": tuple(
            source
            for source in rows[0]["captured_sources"]
            if source.source_id != "sec-taxonomy"
        ),
    }
    no_dts_before = run_pass([no_dts_row], implementation="before")
    no_dts_after = run_pass([no_dts_row], implementation="after")
    corrupt_archive_before = run_control(rows, implementation="before", source_index=2)
    corrupt_archive_after = run_control(rows, implementation="after", source_index=2)
    corrupt_member_before = run_control(rows, implementation="before", source_index=4)
    corrupt_member_after = run_control(rows, implementation="after", source_index=4)
    no_dts_before_outputs = {
        item["accession_number"]: item.get("output_digest")
        for item in no_dts_before["outputs"]
    }
    no_dts_after_outputs = {
        item["accession_number"]: item.get("output_digest")
        for item in no_dts_after["outputs"]
    }
    baseline_outputs = {
        item["accession_number"]: item["output_digest"]
        for item in before_first["outputs"]
        if not item["refused"]
    }
    candidate_outputs = {
        item["accession_number"]: item["output_digest"]
        for item in after_first["outputs"]
        if not item["refused"]
    }
    if baseline_outputs != candidate_outputs:
        raise RuntimeError("restore_output_digest_changed")
    if no_dts_before_outputs != no_dts_after_outputs:
        raise RuntimeError("no_dts_control_output_digest_changed")
    if (
        validation_baseline["unique_hash_media_type_digest"]
        != validation_candidate["unique_hash_media_type_digest"]
    ):
        raise RuntimeError("validation_source_identity_set_changed")
    expected_candidate_gets = sum(
        len(set(row["validation_source_references"])) for row in rows
    )
    if (
        validation_baseline["source_checks"]["get_calls"]
        != validation_baseline["validation_references"]
        or validation_candidate["source_checks"]["get_calls"] != expected_candidate_gets
        or validation_candidate["closing_verification"]["get_calls"]
        != validation_candidate["unique_hash_media_type_pairs"]
    ):
        raise RuntimeError("validation_read_count_mismatch")

    def control_outcome(run: dict[str, Any]) -> tuple[tuple[Any, ...], ...]:
        return tuple(
            (
                item["accession_number"],
                item["refused"],
                item.get("issue_code"),
                item.get("output_digest"),
            )
            for item in run["outputs"]
        )

    if (
        control_outcome(corrupt_archive_before)
        != control_outcome(corrupt_archive_after)
        or control_outcome(corrupt_member_before)
        != control_outcome(corrupt_member_after)
        or not all(
            control["outputs"][0]["refused"]
            and control["outputs"][0]["issue_code"] == "ORIGINAL_PREPARATION_INVALID"
            for control in (
                corrupt_archive_before,
                corrupt_archive_after,
                corrupt_member_before,
                corrupt_member_after,
            )
        )
    ):
        raise RuntimeError("corruption_control_changed")
    source_file = Path(
        "/worktree/fundamental-service/src/fundamental_service/source_acquisition.py"
    )
    preparation_source_file = Path(
        "/worktree/fundamental-service/src/fundamental_service/original_preparation.py"
    )
    result = {
        "protocol": "issue500-v25-msft-process-read-experiment-v3",
        "probe_runtime": {
            "container_image": PROBE_IMAGE,
            "container_image_id": PROBE_IMAGE_ID,
            "network": "none",
            "database": "not started",
            "source_volume_mount": "read-only",
            "worktree_mount": "read-only",
            "cpu_limit": 2,
            "memory_limit_bytes": 2147483648,
        },
        "network": "none",
        "database": "not started; no PostgreSQL calls",
        "source_volume": "mounted read-only",
        "input_preparation_artifact_id": PREPARATION_ID,
        "input_preparation_content_hash": PREPARATION_HASH,
        "input_validation_artifacts": [
            {
                "accession_number": row["accession_number"],
                "artifact_id": row["validation_artifact_id"],
                "content_hash": row["validation_content_hash"],
                "captured_sources": len(row["captured_sources"]),
            }
            for row in rows
        ],
        "retained_validation_artifact_loader_stage": loader_stage,
        "baseline": {
            "revision": BASELINE_REVISION,
            "source_acquisition_sha256": BASELINE_SOURCE_SHA256,
            "original_preparation_sha256": BASELINE_PREPARATION_SOURCE_SHA256,
            "restore_first_pass": before_first,
            "restore_warm_repeat": before_warm,
            "no_dts_control": no_dts_before,
            "corrupt_parent_control": corrupt_archive_before,
            "corrupt_member_control": corrupt_member_before,
        },
        "candidate": {
            "source_acquisition_sha256": hashlib.sha256(
                source_file.read_bytes()
            ).hexdigest(),
            "restore_first_pass": after_first,
            "restore_warm_repeat": after_warm,
            "no_dts_control": no_dts_after,
            "corrupt_parent_control": corrupt_archive_after,
            "corrupt_member_control": corrupt_member_after,
        },
        "original_preparation_read_validation_source_checks": {
            "baseline": validation_baseline,
            "candidate": validation_candidate,
            "reference_owner_source_sha256": hashlib.sha256(
                preparation_source_file.read_bytes()
            ).hexdigest(),
            "probe_script_sha256": hashlib.sha256(
                Path(__file__).read_bytes()
            ).hexdigest(),
        },
        "parser_invocations_in_probe": 0,
        "postgres_io": "not measured; database not started",
        "docker_block_io": "not measured; no build/runtime container I/O counter baseline",
        "host_page_cache_state": "unknown; no global cache drop or shared daemon action",
        "limitation": "The read_validation source-reference loop is replayed from real retained validation JSON, not invoked as a full OriginalPreparation.read_validation call. Its process rchar excludes artifact-store metadata reads, PostgreSQL, parser work, SEC socket reads, and repeated outer calls. The actual scoped owner behavior is covered by test_original_preparation_reads.py. This is not the full Fundamental preparation, release, calculation, or product workflow and does not attribute the earlier 17GB process rchar sample.",
    }
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
