"""Capture a bounded SEC discovery round; hits do not establish admission."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shlex
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

QUERIES = (
    '"no stock-based compensation plans"',
    '"does not have any stock option plans"',
    '"no outstanding equity awards"',
    '"no equity compensation plans"',
    '"does not maintain any equity compensation"',
    '"no stock-based payment agreements"',
    '"no share-based compensation"',
    '"no outstanding stock options"',
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-agent-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    user_agent = next(
        " ".join(shlex.split(line.partition("=")[2]))
        for line in args.user_agent_file.expanduser().read_text().splitlines()
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT=")
    )
    if "@" not in user_agent:
        raise ValueError("configured SEC contact is required")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "protocol": "issue500-bounded-sec-discovery-v21",
        "captured_at": datetime.now(UTC).isoformat(),
        "selection": {
            "model": "fcff_dcf-v2",
            "required": [
                "operating nonfinancial issuer",
                "single modeled common security",
                "source-owned exact award scope",
                "latest three annual originals passing active validation",
            ],
            "discovery_only": True,
            "maximum_requests": len(QUERIES),
            "page_limit": 100,
            "date_range": ["2023-01-01", "2026-12-16"],
        },
        "queries": [],
    }
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept": "application/json"},
        timeout=45,
        follow_redirects=True,
    ) as client:
        for index, query in enumerate(QUERIES, 1):
            response = client.get(
                "https://efts.sec.gov/LATEST/search-index",
                params={
                    "q": query,
                    "forms": "10-K",
                    "dateRange": "custom",
                    "startdt": "2023-01-01",
                    "enddt": "2026-12-16",
                    "from": 0,
                    "size": 100,
                },
            )
            raw = response.content
            stored = gzip.compress(raw, mtime=0)
            path = args.output_dir / f"query-{index}.json.gz"
            path.write_bytes(stored)
            parsed = response.json() if response.status_code == 200 else {}
            hits = parsed.get("hits", {})
            issuers = {}
            for hit in hits.get("hits", []):
                source = hit["_source"]
                key = ",".join(source.get("ciks", []))
                issuers.setdefault(
                    key,
                    {
                        "names": source.get("display_names", []),
                        "accessions": [],
                    },
                )["accessions"].append(source.get("adsh"))
            entry = {
                "query": query,
                "url": str(response.url),
                "http_status": response.status_code,
                "path": path.name,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "stored_sha256": hashlib.sha256(stored).hexdigest(),
                "total": hits.get("total"),
                "returned": len(hits.get("hits", [])),
                "timed_out": parsed.get("timed_out"),
                "issuers": issuers,
            }
            manifest["queries"].append(entry)
            (args.output_dir / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n"
            )
            print(
                json.dumps(
                    {
                        "query": query,
                        "status": response.status_code,
                        "total": hits.get("total"),
                        "issuers": issuers,
                    }
                )
            )
            time.sleep(0.25)


if __name__ == "__main__":
    main()
