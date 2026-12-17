"""Capture PRSI FY2023 SEC archive index and package for source refusal review."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shlex
import zipfile
from io import BytesIO
from pathlib import Path

import httpx

CIK = "0000079661"
ACCESSION = "0001493152-23-037255"
ACCESSION_PATH = ACCESSION.replace("-", "")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def retain(output_dir: Path, name: str, raw: bytes) -> dict[str, int | str]:
    path = output_dir / name
    stored = gzip.compress(raw, mtime=0)
    path.write_bytes(stored)
    return {
        "path": name,
        "bytes": len(raw),
        "sha256": sha256(raw),
        "stored_sha256": sha256(stored),
        "stored_bytes": len(stored),
    }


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
        raise ValueError("configured SEC contact required")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    base = f"https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{ACCESSION_PATH}"
    urls = {
        "index": f"{base}/index.json",
        "filing_zip": f"{base}/{ACCESSION}.zip",
    }
    result = {
        "protocol": "issue500-sec-filing-archive-package-capture-v1",
        "issuer_cik": CIK,
        "accession": ACCESSION,
        "sources": {},
    }
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept": "application/json"},
        timeout=60,
        follow_redirects=True,
    ) as client:
        for key, url in urls.items():
            response = client.get(url)
            response.raise_for_status()
            raw = response.content
            entry = {
                "url": str(response.url),
                "http_status": response.status_code,
                **retain(
                    args.output_dir,
                    "prsi-fy2023-archive-index.json.gz"
                    if key == "index"
                    else "prsi-fy2023-archive.zip.gz",
                    raw,
                ),
            }
            if key == "index":
                index = response.json()
                entry["members"] = index.get("directory", {}).get("item", [])
            else:
                with zipfile.ZipFile(BytesIO(raw)) as archive:
                    entry["zip_members"] = archive.namelist()
                entry["zip_member_count"] = len(entry["zip_members"])
            result["sources"][key] = entry
    (args.output_dir / "prsi-fy2023-archive-capture.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                key: {
                    "http_status": value["http_status"],
                    "bytes": value["bytes"],
                    "sha256": value["sha256"],
                    "zip_member_count": value.get("zip_member_count"),
                }
                for key, value in result["sources"].items()
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
