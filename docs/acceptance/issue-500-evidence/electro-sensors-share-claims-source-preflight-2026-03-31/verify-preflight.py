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
    "CIK0000351789.json.gz": "a5b50ced6ea7fe7ff82d03143d88fc77c17db65e935acfd21a46961114f40aa2",
    "0001554855-26-000455-10k.htm.gz": "d570e63e89572d9c75792d0be10a80b0ae55312b41f561191001623811ab8c08",
    "0001554855-26-000735-8k.htm.gz": "bf0b03a09176109c2c105620f91a200016b462980101f3c90878b9bd3e75026a",
    "a04242026_ex2-1.htm.gz": "b6073f04e448d928a1d2e1be025e717937b38c0e8a6412ed06b33c6ccfc428ad",
    "0000897101-26-000148-index.json.gz": "64d91442b49a92f5f5b1f60f71d7ea891558bc038d519d2578a690b3268d6919",
    "a04242026_ex10-1.htm.gz": "abbb5dc5b40468ddcd8004536eef1d221b48fa1db8d8e0bed782a3b80b9d4582",
    "0001554855-26-001042-10q.htm.gz": "5be1da62b1866ac6d426cc8efbb273efd9c92447d10393c4631d0d8038342eb4",
}


def read_verified(name: str) -> bytes:
    content = gzip.decompress((ORIGINALS / name).read_bytes())
    actual = hashlib.sha256(content).hexdigest()
    if actual != EXPECTED[name]:
        raise AssertionError(f"raw SHA-256 differs for {name}: {actual}")
    return content


def visible_text(content: bytes) -> str:
    return re.sub(r"\s+", " ", " ".join(html.fromstring(content).itertext()))


submissions = json.loads(read_verified("CIK0000351789.json.gz"))
annual = visible_text(read_verified("0001554855-26-000455-10k.htm.gz"))
initial_8k = visible_text(read_verified("0001554855-26-000735-8k.htm.gz"))
agreement = visible_text(read_verified("a04242026_ex2-1.htm.gz"))
filing_index = json.loads(read_verified("0000897101-26-000148-index.json.gz"))
voting_agreement = visible_text(read_verified("a04242026_ex10-1.htm.gz"))
q1 = visible_text(read_verified("0001554855-26-001042-10q.htm.gz"))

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
assert submissions["cik"] == "0000351789"
assert filings["0001554855-26-000455"] == ("2026-03-30", "10-K", "2025-12-31")
assert filings["0001554855-26-000735"] == ("2026-04-24", "8-K", "2026-04-20")
assert filings["0001554855-26-001042"] == ("2026-05-14", "10-Q", "2026-03-31")
assert filings["0000897101-26-000148"] == ("2026-04-27", "8-K/A", "2026-04-20")

assert "As of the close of business on March 31, 2026" in agreement
assert "3,532,423 shares of Company Common Stock issued and outstanding" in agreement
assert "no shares of Company Common Stock held in treasury" in agreement
assert "Company Options to purchase an aggregate of 110,000" in agreement
assert (
    "52,500 shares of Company Common Stock underlying outstanding Company RSUs"
    in agreement
)
assert (
    "sets forth a correct and complete list of all Company Equity Awards" in agreement
)
assert "exercise price and the expiration date" in agreement
assert (
    "there are no outstanding subscriptions, options, warrants, calls, convertible securities"
    in agreement
)

filing_names = [item["name"] for item in filing_index["directory"]["item"]]
assert "a04242026_ex2-1.htm" in filing_names
assert "a04242026_ex10-1.htm" in filing_names
assert not any("schedule" in name.casefold() for name in filing_names)
assert "3,532,423" in q1
assert "110,000" in q1
assert "52,500" in q1
assert "50,000" in q1
assert "160,000" in annual
assert "52,500 restricted stock units outstanding" in annual
assert "Outstanding Options to Acquire Shares" in voting_agreement
assert "__________ __, 2026" in voting_agreement
assert "2026-04-20" in initial_8k or "April 20, 2026" in initial_8k

result = {
    "protocol": "issue500-electro-sensors-share-claims-source-preflight-v1",
    "candidate": "Electro-Sensors, Inc.",
    "cik": "0000351789",
    "measurement_date": "2026-03-31",
    "candidate_disposition": "NO_GO",
    "first_unproved_claims_category": "convertible_instruments",
    "additional_unresolved_role": "equity_awards_exact_instrument_terms",
    "first_unproved_judgment": (
        "The exact-date all-holder disclosure schedule is not included in the SEC "
        "filing. A later April 20 no-other-rights representation does not establish "
        "the March 31 absence, and the disclosed aggregate option count/weighted "
        "average strike is not an exact option inventory."
    ),
    "source_hashes_verified": EXPECTED,
    "source_observations": {
        "common_shares_outstanding": {"value": "3532423", "unit": "shares"},
        "treasury_shares": {"value": "0", "unit": "shares"},
        "options": {
            "value": "110000",
            "unit": "options",
            "weighted_average_strike": "4.19",
            "currency": "USD",
        },
        "rsus": {"value": "52500", "unit": "underlying shares"},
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
