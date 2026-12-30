from __future__ import annotations

import gzip
import hashlib
import json
import re
from pathlib import Path

from lxml import html

ROOT = Path(__file__).resolve().parent
ORIGINALS = ROOT / "originals"
EXPECTED = {
    "trkg20260930_10k.htm.gz": "9b958377aae273b9114044395e7c5b2bf488690928570433dea144c0bdc3b53d",
    "index.json.gz": "68c6e9058623f3b0d027397d23cded7a20e9814afd4b7a5eb6794ad24aa3d497",
    "CIK0001045942.json.gz": "fa3ba47ebe348752f8cca5b31ec905a0e3dab0b2e8bbee0395e8b1520d224b50",
}


def read_verified(name: str) -> bytes:
    content = gzip.decompress((ORIGINALS / name).read_bytes())
    actual = hashlib.sha256(content).hexdigest()
    if actual != EXPECTED[name]:
        raise AssertionError(f"raw SHA-256 differs for {name}: {actual}")
    return content


filing = re.sub(
    r"\s+",
    " ",
    " ".join(html.fromstring(read_verified("trkg20260930_10k.htm.gz")).itertext()),
)
index = json.loads(read_verified("index.json.gz"))
submissions = json.loads(read_verified("CIK0001045942.json.gz"))
recent = submissions["filings"]["recent"]
filings = {
    accession: (filing_date, form, report_date)
    for accession, filing_date, form, report_date in zip(
        recent["accessionNumber"],
        recent["filingDate"],
        recent["form"],
        recent["reportDate"],
    )
}

assert submissions["cik"] == "0001045942"
assert filings["0001437749-26-040556"] == ("2026-12-22", "10-K", "2026-09-30")
assert "trkg20260930_10k.htm" in {item["name"] for item in index["directory"]["item"]}
assert "46,065,185 and 11,863,758 shares outstanding" in filing
assert "20,000,000 shares authorized; 0 shares outstanding" in filing
assert "1,200,000 shares authorized; 0 shares outstanding" in filing
assert (
    "There were no outstanding options under the 2012 Plan or the 2022 Plan" in filing
)
assert (
    "following the August 21, 2026 restricted stock grants, the Prefunded Warrants were exercisable for 1,200,389"
    in filing
)
assert "Chatham Warrants 1,079,108 0.0001 10 Liability" in filing
assert "PIPE Warrants 750,000 0.35 10 Equity" in filing
assert (
    "Each of the PIPE Warrants entitles the holder to purchase 375,000 shares" in filing
)

result = {
    "protocol": "issue500-track-group-share-claims-preflight-v1",
    "candidate": "Track Group, Inc.",
    "cik": "0001045942",
    "measurement_date": "2026-09-30",
    "candidate_disposition": "NO_GO",
    "first_failing_claims_category": "warrants",
    "conflict": {
        "instrument": "Chatham prefunded warrant",
        "narrative_count": "1200389",
        "financial_note_table_count": "1079108",
        "unit": "shares issuable",
        "period": "2026-09-30",
    },
    "source_hashes_verified": EXPECTED,
    "source_observations": {
        "common_shares_outstanding": {"value": "46065185", "unit": "shares"},
        "preferred_shares_outstanding": {"value": "0", "unit": "shares"},
        "options_outstanding": {"value": "0", "unit": "options"},
        "chatham_prefunded_warrant": {
            "reported_counts": ["1079108", "1200389"],
            "unit": "shares issuable",
        },
        "pipe_warrants": {"value": "750000", "unit": "shares issuable"},
    },
    "public_share_claims_owner_invoked": False,
    "positive_candidate_tuple_frozen": False,
    "new_issue500_acceptance_items": 0,
}
receipt = ROOT / "preflight-receipt.json"
encoded = json.dumps(result, sort_keys=True, indent=2) + "\n"
if receipt.exists() and receipt.read_text() != encoded:
    raise RuntimeError("refusing to replace an existing preflight receipt")
receipt.write_text(encoded)
print(json.dumps(result, sort_keys=True))
