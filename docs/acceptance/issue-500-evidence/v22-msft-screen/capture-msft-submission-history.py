#!/usr/bin/env python3
"""Retain SEC submission-history shards referenced by the MSFT source screen."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fundamental_service.sec_source import SecEdgarSourceAdapter, SecRequestPolicy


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
    submissions = json.loads(
        gzip.decompress((args.output_dir / "msft-submissions.json.gz").read_bytes())
    )
    references = submissions["filings"].get("files") or []
    source = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent=_user_agent(args.user_agent_file))
    )
    output = args.output_dir / "history"
    output.mkdir(parents=True, exist_ok=True)
    entries = []
    for reference in references:
        item = source.capture_submission_history(
            cik="0000789019",
            filename=reference["name"],
            deadline_at=datetime.now(UTC) + timedelta(minutes=5),
        )
        compressed = gzip.compress(item.content, compresslevel=9, mtime=0)
        path = output / f"{reference['name']}.gz"
        path.write_bytes(compressed)
        entries.append(
            {
                "uri": item.uri,
                "filename": reference["name"],
                "filing_from": reference["filingFrom"],
                "filing_to": reference["filingTo"],
                "filing_count": reference["filingCount"],
                "http_status": item.http_status,
                "media_type": item.media_type,
                "captured_at": item.captured_at.isoformat(),
                "uncompressed_bytes": len(item.content),
                "uncompressed_sha256": hashlib.sha256(item.content).hexdigest(),
                "stored_path": path.relative_to(args.output_dir).as_posix(),
                "stored_sha256": hashlib.sha256(compressed).hexdigest(),
            }
        )
    manifest = {
        "protocol": "issue500-msft-sec-submission-history-capture-v1",
        "issuer_id": "0000789019",
        "source_submissions_sha256": hashlib.sha256(
            gzip.decompress((args.output_dir / "msft-submissions.json.gz").read_bytes())
        ).hexdigest(),
        "entries": entries,
    }
    (args.output_dir / "history-source-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "captured": len(entries),
                "manifest": str(args.output_dir / "history-source-manifest.json"),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
