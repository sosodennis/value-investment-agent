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
VALUATION_CUTOFF = "2026-12-19T23:59:59Z"


def read_user_agent(path: Path) -> str:
    for line in path.expanduser().read_text().splitlines():
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT="):
            return " ".join(shlex.split(line.partition("=")[2]))
    raise ValueError("SEC user-agent is missing")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def store(root: Path, name: str, raw: bytes) -> dict[str, object]:
    compressed = gzip.compress(raw, mtime=0)
    (root / name).write_bytes(compressed)
    return {
        "stored_path": name,
        "stored_sha256": digest(compressed),
        "raw_bytes": len(raw),
        "content_sha256": digest(raw),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-agent-file", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).parent
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent=read_user_agent(args.user_agent_file))
    )
    filed_at = datetime.combine(FILING_DATE, datetime.min.time(), tzinfo=timezone.utc)
    submissions = adapter.capture_submissions(CIK)
    index = adapter.capture_filing_index(
        cik=CIK, accession_number=ACCESSION, filed_at=filed_at
    )
    index_html = adapter.capture_filing_index_html(
        cik=CIK, accession_number=ACCESSION, filed_at=filed_at
    )
    proxy = adapter.capture_filing(
        cik=CIK,
        accession_number=ACCESSION,
        primary_document=PRIMARY_DOCUMENT,
        filed_at=filed_at,
        accepted_at=ACCEPTED_AT,
        filing_date=FILING_DATE,
        form="DEF 14A",
    )
    sources = [submissions, index, index_html, proxy]
    if any(item.http_status != 200 for item in sources):
        raise SystemExit("one or more SEC captures did not return HTTP 200")
    index_json = json.loads(index.content)
    names = [item.get("name") for item in index_json["directory"]["item"]]
    if names.count(PRIMARY_DOCUMENT) != 1:
        raise SystemExit("SEC index does not uniquely bind the primary")
    parsed_html = html.fromstring(index_html.content)
    rows = parsed_html.xpath(
        '//table[contains(concat(" ", normalize-space(@class), " "), " tableFile ")]//tr'
    )
    matches = [
        row
        for row in rows
        if PRIMARY_DOCUMENT in " ".join((row.text_content() or "").split())
        and any(PRIMARY_DOCUMENT in href for href in row.xpath(".//a/@href"))
    ]
    if len(matches) != 1:
        raise SystemExit("SEC HTML index does not uniquely bind the primary")
    records = []
    names_by_id = {
        "sec-submissions": "submissions-response.json.gz",
        "sec-filing-index": "filing-index.json.gz",
        "sec-filing-index-html": "filing-index.html.gz",
        "sec-filing": "proxy.html.gz",
    }
    for source in sources:
        record = {
            "source_id": source.source_id,
            "uri": source.uri,
            "http_status": source.http_status,
            "media_type": source.media_type,
            "available_at": source.available_at.isoformat(),
            "captured_at": source.captured_at.isoformat()
            if source.captured_at
            else None,
            "accession": ACCESSION if source.source_id != "sec-submissions" else None,
            "filing_date": FILING_DATE.isoformat()
            if source.source_id != "sec-submissions"
            else None,
            "primary_document": PRIMARY_DOCUMENT
            if source.source_id != "sec-submissions"
            else None,
            **store(root, names_by_id[source.source_id], source.content),
        }
        records.append(record)
    (root / "source-manifest.json").write_text(
        json.dumps(
            {
                "protocol": "issue500-cvr-cutoff-source-capture-v1",
                "issuer_cik": CIK,
                "accession": ACCESSION,
                "form": "DEF 14A",
                "filing_date": FILING_DATE.isoformat(),
                "accepted_at": ACCEPTED_AT.isoformat(),
                "primary_document": PRIMARY_DOCUMENT,
                "valuation_cutoff": VALUATION_CUTOFF,
                "index_json_primary_name_count": names.count(PRIMARY_DOCUMENT),
                "index_html_primary_row_count": len(matches),
                "sources": records,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "sources": len(records),
                "primary_bound": True,
                "cutoff": VALUATION_CUTOFF,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
