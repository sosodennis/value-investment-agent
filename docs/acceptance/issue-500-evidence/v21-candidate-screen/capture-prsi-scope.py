"""Capture PRSI's five annuals and post-year-end scope before Service admission."""

from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import shlex
import time
from datetime import date, datetime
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
    cutoff = datetime.fromisoformat("2026-12-17T00:00:00+00:00")
    cik = "0000079661"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    manifest = {
        "protocol": "issue500-prsi-cutoff-source-scope-v1",
        "issuer_cik": cik,
        "ticker_candidate": "PRSI",
        "security_candidate": "single common stock per annual cover",
        "model": "fcff_dcf-v2",
        "valuation_cutoff": cutoff.isoformat().replace("+00:00", "Z"),
        "latest_fiscal_period": "2026-06-30",
        "annual_years_required": 5,
        "scope_rule": "Five latest accepted 10-Ks plus all 10-Q, 8-K, DEF 14A and S-8 family submissions accepted after latest fiscal year end and no later than cutoff. This capture is not source admission.",
        "submissions_url": url,
        "sources": [],
    }
    with httpx.Client(
        headers={"User-Agent": contact, "Accept": "application/json"},
        timeout=45,
        follow_redirects=True,
    ) as client:
        response, attempts = helper.request_with_retry(client, url)
        response.raise_for_status()
        raw = response.content
        gzip_path = args.output_dir / "prsi-scope-submissions.json.gz"
        stored = gzip.compress(raw, mtime=0)
        gzip_path.write_bytes(stored)
        manifest["submissions"] = {
            "http_attempts": attempts,
            "bytes": len(raw),
            "sha256": helper.digest(raw),
            "path": gzip_path.name,
            "stored_sha256": helper.digest(stored),
        }
        submission = response.json()
        recent = submission["filings"]["recent"]
        rows = []
        for index, form in enumerate(recent["form"]):
            accepted_at = datetime.fromisoformat(recent["acceptanceDateTime"][index])
            report_date = recent["reportDate"][index]
            if accepted_at > cutoff or not report_date:
                continue
            rows.append(
                {
                    "form": form,
                    "accession": recent["accessionNumber"][index],
                    "document": recent["primaryDocument"][index],
                    "report_date": report_date,
                    "accepted_at": recent["acceptanceDateTime"][index],
                    "filed_at": recent["filingDate"][index],
                }
            )
        annuals = sorted(
            {row["report_date"]: row for row in rows if row["form"] == "10-K"}.values(),
            key=lambda row: row["report_date"],
            reverse=True,
        )[:5]
        if len(annuals) != 5:
            raise RuntimeError(f"expected five annuals, found {len(annuals)}")
        newest_period = date.fromisoformat(annuals[0]["report_date"])
        followups = [
            row
            for row in rows
            if row["form"]
            in {
                "10-Q",
                "10-Q/A",
                "8-K",
                "8-K/A",
                "DEF 14A",
                "DEF 14A/A",
                "S-8",
                "S-8/A",
                "S-8 POS",
            }
            and (
                row["form"] in {"S-8", "S-8/A", "S-8 POS"}
                or date.fromisoformat(row["filed_at"]) >= newest_period
            )
        ]
        proxies = [row for row in rows if row["form"] in {"DEF 14A", "DEF 14A/A"}]
        if proxies:
            followups.append(max(proxies, key=lambda row: row["accepted_at"]))
        selected = sorted(
            {row["accession"]: row for row in [*annuals, *followups]}.values(),
            key=lambda row: row["accepted_at"],
        )
        manifest["selected_count"] = len(selected)
        manifest["annuals"] = annuals
        manifest["followup_count"] = len(followups)
        (args.output_dir / "prsi-scope-manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )
        for row in selected:
            accession = row["accession"]
            archive_url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                f"{accession.replace('-', '')}/{row['document']}"
            )
            original, original_attempts = helper.request_with_retry(client, archive_url)
            if original.status_code >= 400:
                manifest.setdefault("failed_sources", []).append(
                    {**row, "url": archive_url, "attempts": original_attempts}
                )
                (args.output_dir / "prsi-scope-manifest.json").write_text(
                    json.dumps(manifest, indent=2) + "\n"
                )
                continue
            suffix = accession.replace("-", "")
            file_path = args.output_dir / f"prsi-{suffix}.html.gz"
            original_gz = gzip.compress(original.content, mtime=0)
            file_path.write_bytes(original_gz)
            text_path = args.output_dir / f"prsi-{suffix}.txt"
            extractor = helper.TextExtractor()
            extractor.feed(original.text)
            text_bytes = ("\n".join(extractor.parts) + "\n").encode()
            text_path.write_bytes(text_bytes)
            entry = {
                **row,
                "url": archive_url,
                "http_status": original.status_code,
                "attempts": original_attempts,
                "bytes": len(original.content),
                "sha256": helper.digest(original.content),
                "path": file_path.name,
                "stored_sha256": helper.digest(original_gz),
                "text_path": text_path.name,
                "text_sha256": helper.digest(text_bytes),
            }
            manifest["sources"].append(entry)
            (args.output_dir / "prsi-scope-manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n"
            )
            print(
                json.dumps(
                    {
                        "form": row["form"],
                        "report_date": row["report_date"],
                        "accession": accession,
                        "status": original.status_code,
                        "sha256": entry["sha256"],
                    }
                )
            )
            time.sleep(0.15)


if __name__ == "__main__":
    main()
