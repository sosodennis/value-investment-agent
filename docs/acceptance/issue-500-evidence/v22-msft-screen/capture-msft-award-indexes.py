#!/usr/bin/env python3
"""Capture exact SEC indexes for MSFT S-8 rows with an empty primary document."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fundamental_service.sec_source import SecEdgarSourceAdapter, SecRequestPolicy


ACCESSIONS = (
    "0001032210-99-001676",
    "0001032210-99-000435",
    "0001032210-98-000956",
    "0000891020-96-001496",
    "0000891020-96-001495",
)


def _user_agent(path: Path) -> str:
    for line in path.read_text().splitlines():
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise ValueError("user-agent file does not contain FUNDAMENTAL_SEC_USER_AGENT")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-agent-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent=_user_agent(args.user_agent_file))
    )
    output = args.output_dir / "award-indexes"
    output.mkdir(parents=True, exist_ok=True)
    items = []
    for accession in ACCESSIONS:
        cik = "0000789019"
        response = adapter.capture_filing_index(
            cik=cik,
            accession_number=accession,
            deadline_at=datetime.now(UTC) + timedelta(minutes=3),
        )
        filename = f"{accession.replace('-', '')}-index.json.gz"
        path = output / filename
        compressed = gzip.compress(response.content, compresslevel=9, mtime=0)
        path.write_bytes(compressed)
        items.append(
            {
                "cik": cik,
                "accession": accession,
                "uri": response.uri,
                "http_status": response.http_status,
                "media_type": response.media_type,
                "captured_at": response.captured_at.isoformat(),
                "uncompressed_bytes": len(response.content),
                "uncompressed_sha256": hashlib.sha256(response.content).hexdigest(),
                "stored_path": path.relative_to(args.output_dir).as_posix(),
                "stored_sha256": hashlib.sha256(compressed).hexdigest(),
            }
        )
    (args.output_dir / "award-index-manifest.json").write_text(
        json.dumps(
            {
                "protocol": "issue500-msft-missing-primary-award-indexes-v1",
                "items": items,
            },
            indent=2,
        )
        + "\n"
    )
    print(json.dumps({"captured": len(items)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
