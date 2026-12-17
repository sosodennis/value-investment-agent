"""Retain latest annual originals for the two V21 operating candidates."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shlex
from datetime import UTC, datetime
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-agent-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    helper_path = (
        Path(__file__).parent.parent / "v20-candidate-screen/capture-whlt-v20.py"
    )
    spec = importlib.util.spec_from_file_location("v20_capture", helper_path)
    assert spec is not None and spec.loader is not None
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    contact = next(
        " ".join(shlex.split(line.partition("=")[2]))
        for line in args.user_agent_file.expanduser().read_text().splitlines()
        if line.startswith("FUNDAMENTAL_SEC_USER_AGENT=")
    )
    if "@" not in contact:
        raise ValueError("configured SEC contact required")
    cutoff = datetime.now(UTC)
    manifest = {
        "protocol": "issue500-v21-two-operating-candidate-original-screen",
        "cutoff": cutoff.isoformat(),
        "model": "fcff_dcf-v2",
        "status": "discovery_only",
        "selection": "Two nonfinancial operating candidates from retained query 4; original semantics and single-security scope remain unproved.",
        "candidates": [
            {"cik": "0000784539", "symbol": "EACO"},
            {"cik": "0000079661", "symbol": "PRSI"},
        ],
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    target = args.output_dir / "originals-manifest.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n")
    with httpx.Client(
        headers={"User-Agent": contact}, timeout=45, follow_redirects=True
    ) as client:
        for candidate in manifest["candidates"]:
            cik, stem = candidate["cik"], candidate["symbol"].lower()
            url = f"https://data.sec.gov/submissions/CIK{cik}.json"
            response, attempts = helper.request_with_retry(client, url)
            candidate["submissions"] = {
                "url": url,
                "attempts": attempts,
                **helper.store_gzip(
                    args.output_dir, f"{stem}-submissions.json", response.content
                ),
            }
            response.raise_for_status()
            recent = response.json()["filings"]["recent"]
            rows = [
                {
                    k: recent[k][i]
                    for k in [
                        "accessionNumber",
                        "primaryDocument",
                        "reportDate",
                        "acceptanceDateTime",
                    ]
                }
                for i, form in enumerate(recent["form"])
                if form == "10-K"
                and datetime.fromisoformat(recent["acceptanceDateTime"][i]) <= cutoff
            ]
            row = max(rows, key=lambda r: r["acceptanceDateTime"])
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{row['accessionNumber'].replace('-', '')}/{row['primaryDocument']}"
            response, attempts = helper.request_with_retry(client, url)
            response.raise_for_status()
            extractor = helper.TextExtractor()
            extractor.feed(response.text)
            text = ("\n".join(extractor.parts) + "\n").encode()
            text_path = args.output_dir / f"{stem}-latest-10k.txt"
            text_path.write_bytes(text)
            candidate["original"] = {
                **row,
                "url": url,
                "attempts": attempts,
                **helper.store_gzip(
                    args.output_dir, f"{stem}-latest-10k.html", response.content
                ),
                "text_path": text_path.name,
                "text_sha256": helper.digest(text),
            }
            target.write_text(json.dumps(manifest, indent=2) + "\n")
            print(json.dumps(candidate))


if __name__ == "__main__":
    main()
