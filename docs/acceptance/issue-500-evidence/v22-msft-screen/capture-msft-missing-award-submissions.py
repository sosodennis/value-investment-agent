#!/usr/bin/env python3
"""Capture original SEC submission text for the five empty-primary S-8 rows."""

from __future__ import annotations

import gzip
import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from fundamental_service.sec_source import SecEdgarSourceAdapter, SecRequestPolicy
from fundamental_service.sec_submissions import SecRecentFilingsV1, SecSubmissionsV1


ACCESSIONS = {
    "0001032210-99-001676",
    "0001032210-99-000435",
    "0001032210-98-000956",
    "0000891020-96-001496",
    "0000891020-96-001495",
}


def _user_agent(path: Path) -> str:
    for line in path.read_text().splitlines():
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT="):
            return line.partition("=")[2].strip().strip('"').strip("'")
    raise ValueError("user-agent file does not contain FUNDAMENTAL_SEC_USER_AGENT")


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-agent-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    recent = SecSubmissionsV1.model_validate_json(
        gzip.decompress((args.output_dir / "msft-submissions.json.gz").read_bytes())
    ).filings.recent
    manifest = json.loads(
        (args.output_dir / "history-source-manifest.json").read_text()
    )
    rows = [recent]
    rows.extend(
        SecRecentFilingsV1.model_validate(
            json.loads(
                gzip.decompress((args.output_dir / item["stored_path"]).read_bytes())
            )
        )
        for item in manifest["entries"]
    )
    filings = {}
    for group in rows:
        group.require_aligned_columns()
        for i, accession in enumerate(group.accessionNumber):
            if accession in ACCESSIONS:
                filings[accession] = {
                    "accession": accession,
                    "form": group.form[i],
                    "filing_date": group.filingDate[i],
                    "acceptance_datetime": group.acceptanceDateTime[i],
                    "primary_document": group.primaryDocument[i],
                }
    if set(filings) != ACCESSIONS or any(
        item["primary_document"] for item in filings.values()
    ):
        raise ValueError("frozen empty-primary S-8 source scope differs")

    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent=_user_agent(args.user_agent_file))
    )
    output = args.output_dir / "award-submissions"
    output.mkdir(parents=True, exist_ok=True)
    captured = []
    for accession, filing in sorted(filings.items()):
        accepted = datetime.fromisoformat(
            filing["acceptance_datetime"].replace("Z", "+00:00")
        )
        filed = date.fromisoformat(filing["filing_date"])
        source = adapter.capture_filing_submission(
            cik="0000789019",
            accession_number=accession,
            filed_at=accepted,
            accepted_at=accepted,
            filing_date=filed,
            form="S-8",
            deadline_at=datetime.now(UTC) + timedelta(minutes=3),
        )
        relative = Path("award-submissions") / f"{accession.replace('-', '')}.txt.gz"
        dest = args.output_dir / relative
        compressed = gzip.compress(source.content, compresslevel=9, mtime=0)
        dest.write_bytes(compressed)
        captured.append(
            {
                **filing,
                "uri": source.uri,
                "http_status": source.http_status,
                "media_type": source.media_type,
                "captured_at": source.captured_at.isoformat(),
                "uncompressed_bytes": len(source.content),
                "uncompressed_sha256": hashlib.sha256(source.content).hexdigest(),
                "stored_path": relative.as_posix(),
                "stored_sha256": hashlib.sha256(compressed).hexdigest(),
            }
        )
    (args.output_dir / "award-submission-manifest.json").write_text(
        json.dumps(
            {
                "protocol": "issue500-msft-empty-primary-s8-originals-v1",
                "items": captured,
            },
            indent=2,
        )
        + "\n"
    )
    print(json.dumps({"captured": len(captured)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
