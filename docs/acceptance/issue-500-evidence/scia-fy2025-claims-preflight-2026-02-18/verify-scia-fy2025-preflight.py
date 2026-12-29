from __future__ import annotations

import gzip
import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from fundamental_service.equity_coverage import (
    SHARE_CLAIM_CATEGORIES,
    _absence_passage_matches,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "originals" / "0001104659-26-015820-scia-20251231x10k.htm.gz"
EXPECTED_RAW_SHA256 = "30d11ae510211a37c780d7d6d3745c941335e97bf68e1ba276e8104f8d715ed4"
MEASUREMENT_DATE = date(2025, 12, 31)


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
        concept = attrs.get("name", "")
        if any(
            label in concept.casefold()
            for label in ("sharesissued", "sharesoutstanding", "treasuryshares")
        ):
            self.inline_facts.append(
                {
                    "concept": concept,
                    "context_ref": attrs.get("contextref", ""),
                    "unit_ref": attrs.get("unitref", ""),
                    "value": "".join(value_parts).strip(),
                }
            )


def main() -> None:
    with gzip.open(SOURCE, "rb") as source_file:
        raw = source_file.read()
    raw_sha256 = hashlib.sha256(raw).hexdigest()
    if raw_sha256 != EXPECTED_RAW_SHA256:
        raise SystemExit(f"source SHA mismatch: {raw_sha256}")

    parser = FilingText()
    parser.feed(raw.decode("utf-8", errors="replace"))
    filing_text = re.sub(r"\s+", " ", " ".join(parser.text_parts).replace("’", "'"))
    if "4,483,407 shares issued and outstanding" not in filing_text:
        raise SystemExit("dated common-share statement not found")
    if (
        "As of December 31, 2025, there were no preferred shares outstanding"
        not in filing_text
    ):
        raise SystemExit("dated preferred-share statement not found")
    if "There are no outstanding options as of December 31, 2025" not in filing_text:
        raise SystemExit("dated option statement not found")

    claim_witnesses = {
        category: _absence_passage_matches(
            category, filing_text, measurement_date=MEASUREMENT_DATE
        )
        for category in SHARE_CLAIM_CATEGORIES
        if category != "common_shares_outstanding"
    }
    first_unproved_category = next(
        category for category, matched in claim_witnesses.items() if not matched
    )
    report = {
        "accession": "0001104659-26-015820",
        "issuer_cik": "0000830616",
        "measurement_date": MEASUREMENT_DATE.isoformat(),
        "raw_sha256": raw_sha256,
        "common_share_statement_present": True,
        "share_claim_absence_witnesses": claim_witnesses,
        "first_unproved_required_category": first_unproved_category,
        "candidate_disposition": "NO_GO",
        "formal_release_admission": False,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
