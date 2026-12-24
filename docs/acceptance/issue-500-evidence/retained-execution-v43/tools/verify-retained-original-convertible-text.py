from __future__ import annotations

import argparse
import hashlib
import json
import re
from html import unescape
from pathlib import Path


SOURCES = (
    {
        "period": "FY2024 source, with FY2023 comparative",
        "accession": "0000950170-25-046656",
        "uri": "https://www.sec.gov/Archives/edgar/data/19871/000095017025046656/cvr-20241231.htm",
        "expected_sha256": "9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503",
        "expected_bytes": 1629155,
        "available_at": "2025-03-28T19:03:09Z",
    },
    {
        "period": "FY2025 source, with FY2024 comparative",
        "accession": "0000019871-26-000004",
        "uri": "https://www.sec.gov/Archives/edgar/data/19871/000001987126000004/cvr-20251231.htm",
        "expected_sha256": "570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1",
        "expected_bytes": 1929260,
        "available_at": "2026-03-24T19:31:53Z",
    },
)

TERM_PATTERNS = {
    "convert_word_stem": r"\bconvert\w*\b",
    "debenture_word_stem": r"\bdebenture\w*\b",
    "exchangeable_word_stem": r"\bexchangeable\w*\b",
}


def filing_text(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    text = re.sub(r"<script\b[^>]*>.*?</script\s*>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<style\b[^>]*>.*?</style\s*>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", unescape(text))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fy2024-raw", type=Path, required=True)
    parser.add_argument("--fy2025-raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    input_paths = (args.fy2024_raw, args.fy2025_raw)
    source_results = []
    for source, path in zip(SOURCES, input_paths, strict=True):
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != source["expected_sha256"] or len(raw) != source["expected_bytes"]:
            raise SystemExit(
                f"retained source identity differs for {source['accession']}"
            )
        text = filing_text(raw)
        term_counts = {
            term: len(tuple(re.finditer(pattern, text, flags=re.I)))
            for term, pattern in TERM_PATTERNS.items()
        }
        source_results.append(
            {
                "period": source["period"],
                "accession": source["accession"],
                "uri": source["uri"],
                "raw_sha256": digest,
                "raw_bytes": len(raw),
                "available_at": source["available_at"],
                "exact_fixed_source_match": True,
                "full_html_text_term_counts": term_counts,
                "explicit_all_holder_convertible_absence_witness_found": False,
            }
        )

    result = {
        "protocol": "issue500-retained-cvr-original-convertible-text-review-v2",
        "source_access": "local retained raw filing blobs in the V41 service data volume",
        "sources": source_results,
        "disposition": "missing_and_unsupported",
        "first_required_role": "convertible_instruments",
        "reason": "Both exact retained original filings have no convert-stem, debenture, or exchangeable wording in full HTML text. This provides no explicit all-holder absence witness, and no CVR registered all-holder absence rule exists.",
        "stop_condition": "Stop at convertible_instruments until an eligible observation or formal all-holder absence witness is admitted by the owning source and mapping functions.",
    }
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(
        json.dumps(
            {
                "output": args.output.as_posix(),
                "first_required_role": result["first_required_role"],
                "disposition": result["disposition"],
                "sources": [
                    {
                        "accession": item["accession"],
                        "raw_sha256": item["raw_sha256"],
                        "term_counts": item["full_html_text_term_counts"],
                    }
                    for item in source_results
                ],
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
