"""Capture index metadata for the five frozen MSFT annual originals."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shlex
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).parent
CIK = "0000789019"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-agent-file", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "msft-screen.json").read_text())
    if manifest["selection_status"] != "metadata_candidate_pass":
        raise SystemExit("MSFT did not pass the annual metadata filter")
    user_agent = next(
        " ".join(shlex.split(line.partition("=")[2]))
        for line in args.user_agent_file.expanduser().read_text().splitlines()
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT=")
    )
    records = []
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept": "application/json"},
        timeout=45,
        follow_redirects=True,
    ) as client:
        for annual in manifest["selected_annuals"]:
            accession_path = annual["accession"].replace("-", "")
            url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(CIK)}/"
                f"{accession_path}/index.json"
            )
            response = client.get(url)
            response.raise_for_status()
            raw = response.content
            name = f"msft-{annual['report_date']}-index.json.gz"
            stored = gzip.compress(raw, mtime=0)
            (ROOT / name).write_bytes(stored)
            items = response.json().get("directory", {}).get("item", [])
            members = [item["name"] for item in items]
            record = {
                "accession": annual["accession"],
                "report_date": annual["report_date"],
                "index_url": str(response.url),
                "http_status": response.status_code,
                "bytes": len(raw),
                "sha256": sha256(raw),
                "stored_path": name,
                "stored_sha256": sha256(stored),
                "members": members,
                "xbrl_member_count": sum(
                    item.lower().endswith(
                        (".xml", ".xsd", ".zip", ".cal", ".def", ".lab", ".pre")
                    )
                    for item in members
                ),
            }
            records.append(record)
            print(
                json.dumps(
                    {
                        "accession": annual["accession"],
                        "period": annual["report_date"],
                        "status": response.status_code,
                        "members": len(members),
                        "xbrl_members": record["xbrl_member_count"],
                        "sha256": record["sha256"],
                    }
                )
            )
            time.sleep(0.15)
    output = {
        "protocol": "issue500-v22-msft-annual-index-screen-v1",
        "candidate": manifest["candidate"],
        "source": manifest["source"],
        "annual_index_count": len(records),
        "all_http_200": all(item["http_status"] == 200 for item in records),
        "all_have_xbrl_members": all(item["xbrl_member_count"] > 0 for item in records),
        "indexes": records,
    }
    (ROOT / "msft-annual-index-screen.json").write_text(
        json.dumps(output, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
