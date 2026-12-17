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


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def store_raw_source(
    output_dir: Path, filename: str, raw: bytes
) -> dict[str, int | str]:
    path = output_dir / f"{filename}.gz"
    stored = gzip.compress(raw, mtime=0)
    path.write_bytes(stored)
    return {
        "path": path.name,
        "bytes": len(raw),
        "sha256": sha256(raw),
        "stored_bytes": len(stored),
        "stored_sha256": sha256(stored),
    }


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

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    queries = (
        '"does not have any equity compensation plans or arrangements"',
        '"do not have any equity compensation plans or arrangements"',
        '"no equity compensation plans or arrangements"',
    )
    query_date_range_end = (
        cutoff.astimezone(UTC).date() - timedelta(days=1)
    ).isoformat()
    manifest: dict[str, object] = {
        "protocol": "issue500-sec-equity-absence-candidate-search-v1",
        "captured_at": datetime.now(UTC).isoformat(),
        "valuation_cutoff": cutoff.astimezone(UTC).isoformat(),
        "query_date_range": {
            "start": "2023-01-01",
            "end": query_date_range_end,
            "availability_limit": "SEC full-text search is date-bounded and does not filter by the exact intraday valuation cutoff.",
        },
        "endpoint": "https://efts.sec.gov/LATEST/search-index",
        "user_agent_source": (
            "FUNDAMENTAL_SEC_USER_AGENT environment variable"
            if os.environ.get("FUNDAMENTAL_SEC_USER_AGENT")
            else "configured SEC environment file"
        ),
        "queries": [],
        "genc_originals": [],
    }
    headers = {"User-Agent": user_agent, "Accept": "application/json"}
    with httpx.Client(timeout=45, follow_redirects=True, headers=headers) as client:
        for index, query in enumerate(queries, start=1):
            query_attempts = []
            for attempt_number in range(1, 4):
                response = client.get(
                    str(manifest["endpoint"]),
                    params={
                        "q": query,
                        "forms": "10-K",
                        "dateRange": "custom",
                        "startdt": "2023-01-01",
                        "enddt": query_date_range_end,
                    },
                )
                attempt = {
                    "attempt": attempt_number,
                    "http_status": response.status_code,
                    "bytes": len(response.content),
                    "sha256": sha256(response.content),
                }
                query_attempts.append(attempt)
                if response.status_code not in {429, 500, 502, 503, 504}:
                    break
                if attempt_number < 3:
                    time.sleep(float(attempt_number))
            response.raise_for_status()
            body = response.content
            stored_source = store_raw_source(output_dir, f"query-{index}.json", body)
            parsed = response.json()
            hits = parsed.get("hits", {}).get("hits", [])
            results = [
                {
                    "ciks": hit.get("_source", {}).get("ciks"),
                    "accession": hit.get("_source", {}).get("adsh"),
                    "form": hit.get("_source", {}).get("form"),
                    "file_date": hit.get("_source", {}).get("file_date"),
                    "display_names": hit.get("_source", {}).get("display_names"),
                }
                for hit in hits
            ]
            entry = {
                "query": query,
                "final_url": str(response.url),
                "http_status": response.status_code,
                "http_attempts": query_attempts,
                **stored_source,
                "total": parsed.get("hits", {}).get("total"),
                "timed_out": parsed.get("timed_out"),
                "results": results,
            }
            manifest["queries"].append(entry)
            print(json.dumps(entry, separators=(",", ":")))
            time.sleep(0.2)

        submissions_url = "https://data.sec.gov/submissions/CIK0000064472.json"
        response = client.get(submissions_url, headers={"Accept": "application/json"})
        response.raise_for_status()
        body = response.content
        stored_submissions = store_raw_source(output_dir, "genc-submissions.json", body)
        submissions = response.json()
        recent = submissions["filings"]["recent"]
        annuals: list[dict[str, str]] = []
        for index, form in enumerate(recent["form"]):
            accepted_at = datetime.fromisoformat(
                recent["acceptanceDateTime"][index].replace("Z", "+00:00")
            )
            if (
                form != "10-K"
                or accepted_at > cutoff
                or recent["reportDate"][index] == ""
                or date.fromisoformat(recent["reportDate"][index]) > cutoff.date()
            ):
                continue
            annuals.append(
                {
                    "form": form,
                    "period_end": recent["reportDate"][index],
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
        if len(annuals) != 3:
            raise SystemExit("GENC has fewer than three annual originals by cutoff")

        manifest["genc_submissions"] = {
            "url": submissions_url,
            "http_status": response.status_code,
            **stored_submissions,
        }
        for row in annuals:
            accession = row["accession"].replace("-", "")
            url = (
                "https://www.sec.gov/Archives/edgar/data/64472/"
                f"{accession}/{row['document']}"
            )
            response = client.get(url, headers={"Accept": "text/html"})
            response.raise_for_status()
            raw = response.content
            stem = f"genc-{row['period_end']}-10k"
            stored_original = store_raw_source(output_dir, stem + ".html", raw)
            extractor = TextExtractor()
            extractor.feed(raw.decode("utf-8", errors="replace"))
            text = "\n".join(extractor.parts) + "\n"
            text_path = output_dir / f"{stem}.txt"
            text_bytes = text.encode()
            text_path.write_bytes(text_bytes)
            entry = {
                **row,
                "source_url": url,
                "http_status": response.status_code,
                "raw_source": stored_original,
                "text_path": text_path.name,
                "text_bytes": len(text_bytes),
                "text_sha256": sha256(text_bytes),
            }
            manifest["genc_originals"].append(entry)
            print(json.dumps(entry, separators=(",", ":")))
            time.sleep(0.2)

    original_screen = {
        "protocol": "issue500-genc-candidate-original-screen-v1",
        "captured_at": manifest["captured_at"],
        "issuer_cik": "0000064472",
        "cutoff": cutoff.astimezone(UTC).isoformat(),
        "selection_basis": "latest three SEC submissions annual originals available by cutoff",
        "files": manifest["genc_originals"],
    }
    original_screen_path = output_dir / "genc-original-screen.json"
    original_screen_bytes = (json.dumps(original_screen, indent=2) + "\n").encode()
    original_screen_path.write_bytes(original_screen_bytes)
    manifest_path = output_dir / "manifest.json"
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode()
    manifest_path.write_bytes(manifest_bytes)
    print(
        json.dumps(
            {"manifest": manifest_path.name, "sha256": sha256(manifest_bytes)},
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
