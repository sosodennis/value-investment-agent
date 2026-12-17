from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import shlex
import time
from datetime import UTC, date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

import httpx


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.hidden_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self.hidden_depth:
            self.hidden_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.hidden_depth and data.strip():
            self.parts.append(" ".join(data.split()))


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def store_gzip(root: Path, name: str, body: bytes) -> dict[str, int | str]:
    stored = gzip.compress(body, mtime=0)
    path = root / f"{name}.gz"
    path.write_bytes(stored)
    return {
        "path": path.name,
        "bytes": len(body),
        "sha256": digest(body),
        "stored_bytes": len(stored),
        "stored_sha256": digest(stored),
    }


def request_with_retry(
    client: httpx.Client, url: str, *, params: dict[str, str] | None = None
) -> tuple[httpx.Response, list[dict[str, int | str]]]:
    attempts = []
    for attempt_number in range(1, 4):
        response = client.get(url, params=params)
        attempts.append(
            {
                "attempt": attempt_number,
                "http_status": response.status_code,
                "bytes": len(response.content),
                "sha256": digest(response.content),
            }
        )
        if response.status_code not in {429, 500, 502, 503, 504}:
            return response, attempts
        if attempt_number < 3:
            time.sleep(float(attempt_number))
    return response, attempts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--valuation-cutoff", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--user-agent-file", type=Path)
    args = parser.parse_args()
    cutoff = datetime.fromisoformat(args.valuation_cutoff.replace("Z", "+00:00"))
    if cutoff.tzinfo is None or cutoff.utcoffset() is None:
        raise SystemExit("valuation cutoff must include a UTC offset")
    user_agent = os.environ.get("FUNDAMENTAL_SEC_USER_AGENT", "")
    if not user_agent and args.user_agent_file is not None:
        for line in args.user_agent_file.read_text().splitlines():
            if line.startswith("FUNDAMENTAL_SEC_USER_AGENT="):
                user_agent = " ".join(shlex.split(line.partition("=")[2]))
                break
    if not user_agent.strip() or "@" not in user_agent:
        raise SystemExit("FUNDAMENTAL_SEC_USER_AGENT must identify a contact")

    root = args.output_dir
    root.mkdir(parents=True, exist_ok=True)
    query = '"no equity compensation plans"'
    query_end = (cutoff.astimezone(UTC).date() - timedelta(days=1)).isoformat()
    manifest: dict[str, object] = {
        "protocol": "issue500-whlt-candidate-source-capture-v1",
        "captured_at": datetime.now(UTC).isoformat(),
        "valuation_cutoff": cutoff.astimezone(UTC).isoformat(),
        "query_date_range": {
            "start": "2023-01-01",
            "end": query_end,
            "availability_limit": "SEC full-text search is date-bounded and does not filter by the exact intraday valuation cutoff.",
        },
        "issuer_cik": "0001025771",
        "query": query,
        "query_source": {},
        "submissions_source": {},
        "annual_originals": [],
    }
    headers = {"User-Agent": user_agent, "Accept": "application/json"}
    with httpx.Client(timeout=45, follow_redirects=True, headers=headers) as client:
        response, attempts = request_with_retry(
            client,
            "https://efts.sec.gov/LATEST/search-index",
            params={
                "q": query,
                "forms": "10-K",
                "dateRange": "custom",
                "startdt": "2023-01-01",
                "enddt": query_end,
            },
        )
        response.raise_for_status()
        query_body = response.content
        query_json = response.json()
        query_hits = query_json.get("hits", {}).get("hits", [])
        candidates = [
            item
            for item in query_hits
            if "0001025771" in item.get("_source", {}).get("ciks", [])
        ]
        if not candidates:
            raise SystemExit(
                "frozen WHLT candidate was not present in the search response"
            )
        manifest["query_source"] = {
            **store_gzip(root, "query-whlt", query_body),
            "url": str(response.url),
            "http_status": response.status_code,
            "attempts": attempts,
            "timed_out": query_json.get("timed_out"),
            "total": query_json.get("hits", {}).get("total"),
            "matching_hits": [
                {
                    "ciks": item.get("_source", {}).get("ciks"),
                    "accession": item.get("_source", {}).get("adsh"),
                    "form": item.get("_source", {}).get("form"),
                    "file_date": item.get("_source", {}).get("file_date"),
                    "period_ending": item.get("_source", {}).get("period_ending"),
                    "display_names": item.get("_source", {}).get("display_names"),
                }
                for item in candidates
            ],
        }

        submissions_url = "https://data.sec.gov/submissions/CIK0001025771.json"
        response, attempts = request_with_retry(client, submissions_url)
        response.raise_for_status()
        submissions_body = response.content
        submissions = response.json()
        manifest["submissions_source"] = {
            **store_gzip(root, "whlt-submissions", submissions_body),
            "url": submissions_url,
            "http_status": response.status_code,
            "attempts": attempts,
            "company_name": submissions.get("name"),
            "sic": submissions.get("sic"),
            "sic_description": submissions.get("sicDescription"),
            "tickers": submissions.get("tickers"),
        }
        recent = submissions["filings"]["recent"]
        annuals: list[dict[str, str]] = []
        for index, form in enumerate(recent["form"]):
            accepted_at = datetime.fromisoformat(
                recent["acceptanceDateTime"][index].replace("Z", "+00:00")
            )
            report_date = recent["reportDate"][index]
            if (
                form != "10-K"
                or accepted_at > cutoff
                or not report_date
                or date.fromisoformat(report_date) > cutoff.date()
            ):
                continue
            annuals.append(
                {
                    "form": form,
                    "period_end": report_date,
                    "accepted_at": recent["acceptanceDateTime"][index],
                    "accession": recent["accessionNumber"][index],
                    "document": recent["primaryDocument"][index],
                }
            )
        annuals.sort(
            key=lambda item: datetime.fromisoformat(
                item["accepted_at"].replace("Z", "+00:00")
            ),
            reverse=True,
        )
        annuals = annuals[:3]
        expected_periods = ["2025-12-31", "2024-12-31", "2023-12-31"]
        if [item["period_end"] for item in annuals] != expected_periods:
            raise SystemExit(
                "latest three WHLT originals differ from the frozen periods"
            )

        for annual in annuals:
            accession = annual["accession"].replace("-", "")
            url = (
                "https://www.sec.gov/Archives/edgar/data/1025771/"
                f"{accession}/{annual['document']}"
            )
            response, attempts = request_with_retry(client, url, params=None)
            response.raise_for_status()
            original = response.content
            stem = f"whlt-{annual['period_end']}-10k"
            raw_source = store_gzip(root, stem + ".html", original)
            extractor = TextExtractor()
            extractor.feed(original.decode("utf-8", errors="replace"))
            extracted = ("\n".join(extractor.parts) + "\n").encode()
            text_path = root / f"{stem}.txt"
            text_path.write_bytes(extracted)
            manifest["annual_originals"].append(
                {
                    **annual,
                    "source_url": url,
                    "http_status": response.status_code,
                    "attempts": attempts,
                    "raw_source": raw_source,
                    "text_path": text_path.name,
                    "text_bytes": len(extracted),
                    "text_sha256": digest(extracted),
                }
            )
            time.sleep(0.2)

    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        json.dumps(
            {
                "manifest": str(manifest_path),
                "manifest_sha256": digest(manifest_path.read_bytes()),
                "query_hits": len(manifest["query_source"]["matching_hits"]),
                "annual_originals": [
                    {
                        "accession": item["accession"],
                        "period_end": item["period_end"],
                        "accepted_at": item["accepted_at"],
                        "raw_sha256": item["raw_source"]["sha256"],
                    }
                    for item in manifest["annual_originals"]
                ],
            },
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
