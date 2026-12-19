"""Bounded SEC metadata screen for one existing-provider MSFT candidate."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shlex
from datetime import datetime
from pathlib import Path

import httpx

CIK = "0000789019"
CUTOFF = datetime.fromisoformat("2026-12-17T00:00:00+00:00")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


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
    url = f"https://data.sec.gov/submissions/CIK{CIK}.json"
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept": "application/json"},
        timeout=45,
        follow_redirects=True,
    ) as client:
        response = client.get(url)
    response.raise_for_status()
    raw = response.content
    stored = gzip.compress(raw, mtime=0)
    source_path = args.output_dir / "msft-submissions.json.gz"
    source_path.write_bytes(stored)
    payload = response.json()
    recent = payload["filings"]["recent"]
    annuals = []
    for index, form in enumerate(recent["form"]):
        if form not in {"10-K", "10-K/A"}:
            continue
        accepted = datetime.fromisoformat(recent["acceptanceDateTime"][index])
        report_date = recent["reportDate"][index]
        if not report_date or accepted > CUTOFF:
            continue
        annuals.append(
            {
                "form": form,
                "accession": recent["accessionNumber"][index],
                "primary_document": recent["primaryDocument"][index],
                "report_date": report_date,
                "filed_at": recent["filingDate"][index],
                "accepted_at": recent["acceptanceDateTime"][index],
                "is_xbrl": recent["isXBRL"][index],
                "is_inline_xbrl": recent["isInlineXBRL"][index],
            }
        )
    annuals.sort(
        key=lambda item: (item["report_date"], item["accepted_at"]), reverse=True
    )
    selected = annuals[:5]
    entity = {
        "name": payload.get("name"),
        "cik": payload.get("cik"),
        "entity_type": payload.get("entityType"),
        "sic": payload.get("sic"),
        "sic_description": payload.get("sicDescription"),
        "fiscal_year_end": payload.get("fiscalYearEnd"),
        "tickers": payload.get("tickers"),
        "exchanges": payload.get("exchanges"),
        "state_of_incorporation": payload.get("stateOfIncorporation"),
    }
    result = {
        "protocol": "issue500-v22-msft-sec-metadata-screen-v1",
        "candidate": {
            "issuer": "Microsoft Corporation",
            "cik": CIK,
            "ticker": "MSFT",
            "model": "fcff_dcf-v2",
            "valuation_cutoff": CUTOFF.isoformat().replace("+00:00", "Z"),
        },
        "filters": {
            "form": ["10-K", "10-K/A"],
            "accepted_at_lte_cutoff": True,
            "required_annual_count": 5,
            "required_xbrl": True,
            "security_metadata": "SEC submissions identity, ticker and exchange only; not filing-wide class admission",
        },
        "source": {
            "url": str(response.url),
            "http_status": response.status_code,
            "bytes": len(raw),
            "sha256": sha256(raw),
            "stored_path": source_path.name,
            "stored_bytes": len(stored),
            "stored_sha256": sha256(stored),
        },
        "entity": entity,
        "selected_annuals": selected,
        "selection_status": (
            "metadata_candidate_pass"
            if len(selected) == 5 and all(item["is_xbrl"] for item in selected)
            else "metadata_refused"
        ),
        "limitations": [
            "This screen does not admit canonical facts or capital roles.",
            "It does not prove award or convertible completeness.",
            "Formal Service source preparation must validate the originals and market policy.",
        ],
    }
    (args.output_dir / "msft-screen.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "selection_status": result["selection_status"],
                "selected_annuals": selected,
                "entity": entity,
                "source_sha256": result["source"]["sha256"],
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
