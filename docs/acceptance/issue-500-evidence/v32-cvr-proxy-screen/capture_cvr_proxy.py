from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shlex
from datetime import date, datetime, timezone
from pathlib import Path

from lxml import html

from fundamental_service.sec_source import SecEdgarSourceAdapter, SecRequestPolicy

CIK = "0000019871"
ACCESSION = "0000019871-26-000010"
FILING_DATE = date(2026, 4, 3)
ACCEPTED_AT = datetime(2026, 4, 2, 23, 35, 29, tzinfo=timezone.utc)
PRIMARY_DOCUMENT = "cvr-20260402.htm"


def read_user_agent(path: Path) -> str:
    for line in path.expanduser().read_text().splitlines():
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT="):
            return " ".join(shlex.split(line.partition("=")[2]))
    raise ValueError("SEC user-agent is missing from the configured file")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-agent-file", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).parent
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent=read_user_agent(args.user_agent_file))
    )
    sources = (
        adapter.capture_filing_index(
            cik=CIK,
            accession_number=ACCESSION,
            filed_at=datetime.combine(
                FILING_DATE, datetime.min.time(), tzinfo=timezone.utc
            ),
        ),
        adapter.capture_filing_index_html(
            cik=CIK,
            accession_number=ACCESSION,
            filed_at=datetime.combine(
                FILING_DATE, datetime.min.time(), tzinfo=timezone.utc
            ),
        ),
        adapter.capture_filing(
            cik=CIK,
            accession_number=ACCESSION,
            primary_document=PRIMARY_DOCUMENT,
            filed_at=datetime.combine(
                FILING_DATE, datetime.min.time(), tzinfo=timezone.utc
            ),
            accepted_at=ACCEPTED_AT,
            filing_date=FILING_DATE,
            form="DEF 14A",
        ),
    )
    source_by_id = {item.source_id: item for item in sources}
    if len(source_by_id) != 3 or any(item.http_status != 200 for item in sources):
        raise SystemExit("SEC proxy capture did not return three HTTP 200 originals")
    index = json.loads(source_by_id["sec-filing-index"].content)
    names = [item.get("name") for item in index.get("directory", {}).get("item", [])]
    if names.count(PRIMARY_DOCUMENT) != 1:
        raise SystemExit(
            "SEC accession index does not uniquely list the submissions primary"
        )
    document = html.fromstring(source_by_id["sec-filing-index-html"].content)
    rows = document.xpath(
        '//table[contains(concat(" ", normalize-space(@class), " "), " tableFile ")]//tr'
    )
    matching_rows = [
        row
        for row in rows
        if PRIMARY_DOCUMENT in " ".join((row.text_content() or "").split())
        and any(PRIMARY_DOCUMENT in href for href in row.xpath(".//a/@href"))
    ]
    if len(matching_rows) != 1:
        raise SystemExit(
            "SEC accession HTML does not uniquely list the submissions primary"
        )

    records = []
    for source in sources:
        stored_name = (
            f"{source.source_id}.json.gz"
            if source.media_type == "application/json"
            else (
                "filing-index.html.gz"
                if source.source_id == "sec-filing-index-html"
                else "proxy.html.gz"
            )
        )
        stored = gzip.compress(source.content, mtime=0)
        (root / stored_name).write_bytes(stored)
        records.append(
            {
                "source_id": source.source_id,
                "uri": source.uri,
                "accession": ACCESSION,
                "form": "DEF 14A",
                "primary_document": PRIMARY_DOCUMENT,
                "filed_at": FILING_DATE.isoformat(),
                "available_at": source.available_at.isoformat(),
                "captured_at": source.captured_at.isoformat()
                if source.captured_at
                else None,
                "http_status": source.http_status,
                "media_type": source.media_type,
                "received_bytes": len(source.content),
                "sha256": digest(source.content),
                "stored_path": stored_name,
                "stored_sha256": digest(stored),
                "response_headers": list(source.response_headers),
            }
        )
    manifest = {
        "protocol": "issue500-cvr-proxy-source-screen-v1",
        "issuer_cik": CIK,
        "accession": ACCESSION,
        "form": "DEF 14A",
        "filing_date": FILING_DATE.isoformat(),
        "accepted_at": ACCEPTED_AT.isoformat(),
        "primary_document": PRIMARY_DOCUMENT,
        "index_json_primary_name_count": names.count(PRIMARY_DOCUMENT),
        "index_html_primary_row_count": len(matching_rows),
        "sources": records,
    }
    (root / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print(
        json.dumps(
            {
                "accession": ACCESSION,
                "sources": [
                    {
                        "source_id": row["source_id"],
                        "bytes": row["received_bytes"],
                        "sha256": row["sha256"],
                    }
                    for row in records
                ],
                "primary_bound_in_both_indexes": True,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
