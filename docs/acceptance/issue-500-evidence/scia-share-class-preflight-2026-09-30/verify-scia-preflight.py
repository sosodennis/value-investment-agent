from __future__ import annotations

import hashlib
import gzip
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from fundamental_service.equity_coverage import _absence_passage_matches


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "originals" / "0001104659-26-119901-scia-20260930x10q.htm.gz"
EXPECTED_SHA256 = "4b9b2eb815b11a4de3e3aa91f0967beca8ecf4be57af5b6962a16216a90c4654"


class FilingText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.text_parts: list[str] = []
        self.inline_facts: list[dict[str, str]] = []
        self._fact_stack: list[tuple[dict[str, str], list[str]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() == "ix:nonfraction":
            self._fact_stack.append(
                ({key.casefold(): value or "" for key, value in attrs}, [])
            )

    def handle_data(self, data: str) -> None:
        self.text_parts.append(data)
        for _, value_parts in self._fact_stack:
            value_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() != "ix:nonfraction" or not self._fact_stack:
            return
        attrs, value_parts = self._fact_stack.pop()
        self.inline_facts.append(
            {
                "concept": attrs.get("name", ""),
                "context_ref": attrs.get("contextref", ""),
                "unit_ref": attrs.get("unitref", ""),
                "value": "".join(value_parts).strip(),
            }
        )


def main() -> None:
    with gzip.open(SOURCE, "rb") as source_file:
        raw = source_file.read()
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != EXPECTED_SHA256:
        raise SystemExit(f"source SHA mismatch: {actual_sha256}")

    parser = FilingText()
    parser.feed(raw.decode("utf-8", errors="replace"))
    filing_text = re.sub(r"\s+", " ", " ".join(parser.text_parts).replace("’", "'"))

    balance_sheet_start = filing_text.casefold().find(
        "condensed balance sheets liabilities and shareholders' equity"
    )
    if balance_sheet_start < 0:
        raise SystemExit("balance-sheet section not found")
    balance_sheet = filing_text[balance_sheet_start : balance_sheet_start + 5000]
    issued_row = re.search(
        r"common stock, no par value, authorized 15,000,000 shares; "
        r"([\d,]+) and ([\d,]+) shares issued, respectively",
        balance_sheet,
        re.IGNORECASE,
    )
    treasury_row = re.search(
        r"treasury stock, at cost \(\s*([\d,]+) and "
        r"([\d,]+) common shares, respectively\s*\)",
        balance_sheet,
        re.IGNORECASE,
    )
    if issued_row is None or treasury_row is None:
        raise SystemExit("issued-share or treasury-share balance-sheet row not found")

    xbrl_share_facts = [
        fact
        for fact in parser.inline_facts
        if fact["concept"].casefold()
        in {
            "us-gaap:commonstocksharesissued",
            "us-gaap:commonstocksharesoutstanding",
            "dei:entitycommonstocksharesoutstanding",
        }
    ]
    class_witness = _absence_passage_matches(
        "other_share_classes",
        filing_text,
        measurement_date=date(2026, 9, 30),
    )

    report = {
        "accession": "0001104659-26-119901",
        "issuer": "SCI Engineered Materials, Inc.",
        "measurement_date": "2026-09-30",
        "raw_sha256": actual_sha256,
        "balance_sheet_share_rows": {
            "common_shares_issued_current": issued_row.group(1),
            "common_shares_issued_comparative": issued_row.group(2),
            "treasury_common_shares_current": treasury_row.group(1),
            "treasury_common_shares_comparative": treasury_row.group(2),
        },
        "inline_xbrl_share_facts": xbrl_share_facts,
        "owner_rule_result": {
            "rule_id": "issuer-wide-balance-sheet-single-common-class-v1",
            "other_share_classes_witness_detected": class_witness,
        },
        "share_count_disposition": "conflict_requires_owner_resolution",
        "overall_candidate_disposition": "NO_GO",
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
