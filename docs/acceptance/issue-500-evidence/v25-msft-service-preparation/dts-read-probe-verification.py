from __future__ import annotations

import hashlib
import json
from pathlib import Path


root = Path(__file__).resolve().parent
before = json.loads((root / "dts-read-probe-before.json").read_bytes())
after = json.loads((root / "dts-read-probe.json").read_bytes())
expected_accessions = (
    "0000950170-23-035122",
    "0000950170-24-087843",
    "0000950170-25-100235",
    "0001193125-26-323660",
    "0001564590-22-026876",
)

before_accessions = tuple(
    item["accession_number"] for item in before["current_restore_cold"]["restored"]
)
after_accessions = tuple(
    item["accession_number"] for item in after["restore_pass_1"]["restored"]
)
assert before_accessions == after_accessions == expected_accessions
assert before["originals"] == after["originals"]
assert before["parent_archives"] == after["parent_archives"]

for before_key, after_key in (
    ("current_restore_cold", "restore_pass_1"),
    ("current_restore_repeat", "restore_pass_2"),
):
    old = before[before_key]
    new = after[after_key]
    assert old["restored"] == new["restored"]
    assert old["get_calls"] - new["get_calls"] == sum(
        item["dts_member_count"] for item in after["parent_archives"]
    )

for archive in after["parent_archives"]:
    accession = archive["accession_number"]
    old_calls = next(
        item["get_calls"]
        for item in before["current_restore_cold"]["by_stage_hash_media_type"]
        if item["stage"] == f"restore:{accession}"
        and item["content_hash"] == archive["parent_archive_sha256"]
        and item["media_type"] == archive["parent_archive_media_type"]
    )
    new_calls = next(
        item["get_calls"]
        for item in after["restore_pass_1"]["by_stage_hash_media_type"]
        if item["stage"] == f"restore:{accession}"
        and item["content_hash"] == archive["parent_archive_sha256"]
        and item["media_type"] == archive["parent_archive_media_type"]
    )
    assert old_calls == archive["dts_member_count"] + 1
    assert new_calls == 1

assert before["no_dts_control"] == after["no_dts_control"]
assert before["corrupted_parent_control"] == after["corrupted_parent_control"]
assert before["corrupted_member_control"] == after["corrupted_member_control"]
assert after["restore_pass_1"]["get_calls"] == 33
assert after["restore_pass_1"]["payload_bytes"] == 221_739_390
assert before["current_restore_cold"]["payload_bytes"] - after["restore_pass_1"][
    "payload_bytes"
] == sum(
    item["current_duplicate_parent_bytes_per_restore"]
    for item in after["parent_archives"]
)

before_code_sha256 = "fd5b0c1752fe30feffa4c6a6600c6abdcb59972d0df6f612cfc44f9a183a2db6"
assert (
    hashlib.sha256(
        (
            root.parent.parent.parent.parent
            / "fundamental-service/src/fundamental_service/source_acquisition.py"
        ).read_bytes()
    ).hexdigest()
    == after["source_acquisition_code_sha256"]
)

summary = {
    "protocol": "issue500-v25-msft-dts-read-probe-comparison-v1",
    "before_revision": "2bad057b427de70bb4273e4c933dce4e7719b1bc",
    "before_source_acquisition_sha256": before_code_sha256,
    "after_source_acquisition_sha256": after["source_acquisition_code_sha256"],
    "same_five_validation_artifacts": True,
    "restore_pass_1": {
        "before_get_calls": before["current_restore_cold"]["get_calls"],
        "after_get_calls": after["restore_pass_1"]["get_calls"],
        "before_payload_bytes": before["current_restore_cold"]["payload_bytes"],
        "after_payload_bytes": after["restore_pass_1"]["payload_bytes"],
        "payload_bytes_removed": before["current_restore_cold"]["payload_bytes"]
        - after["restore_pass_1"]["payload_bytes"],
    },
    "restore_pass_2": {
        "before_get_calls": before["current_restore_repeat"]["get_calls"],
        "after_get_calls": after["restore_pass_2"]["get_calls"],
        "before_payload_bytes": before["current_restore_repeat"]["payload_bytes"],
        "after_payload_bytes": after["restore_pass_2"]["payload_bytes"],
        "payload_bytes_removed": before["current_restore_repeat"]["payload_bytes"]
        - after["restore_pass_2"]["payload_bytes"],
    },
    "unchanged_no_dts_control": True,
    "parent_zip_calls_per_accession_before": {
        item["accession_number"]: item["expected_current_parent_gets"]
        for item in before["parent_archives"]
    },
    "parent_zip_calls_per_accession_after": {
        item["accession_number"]: 1 for item in after["parent_archives"]
    },
    "corrupt_archive_and_member_refuse": True,
    "formal_valuation_result_unchanged": "not_rerun; the V25 SEC retry-deadline refusal remains the only formal result for that attempt",
    "rchar_or_docker_block_io_claim": "none; direct content-store payload bytes are reported separately",
}
print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
