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
    "0001079973-26-000713-ex8k.htm": "6f3432f29b858cd1aab08f68bb83363a1768fa26071ab782718c7d312ab836ff",
    "0001079973-26-001085-nnup_10q-063026.htm.gz": "a33c07283dccd63fb1d4a1d617d39db6e427cd319fac17ed26a104a87d4cbe52",
    "0001079973-26-001472-nnup_10q-093026.htm.gz": "0ccff77c815f75e00258e77c87791ced30550a0618810515429d3d5b2495108b",
    "CIK0000888981.json.gz": "477f92876fcf6c64424c950b6529d797f31fb003bfc435b0d1f450162bc610c3",
}


def read_verified(name: str) -> bytes:
    stored = (ORIGINALS / name).read_bytes()
    content = gzip.decompress(stored) if name.endswith(".gz") else stored
    actual = hashlib.sha256(content).hexdigest()
    if actual != EXPECTED[name]:
        raise AssertionError(f"raw SHA-256 differs for {name}: {actual}")
    return content


def visible_text(content: bytes) -> str:
    return re.sub(r"\s+", " ", " ".join(html.fromstring(content).itertext()))


agreement = visible_text(read_verified("0001079973-26-000713-ex8k.htm"))
q2 = visible_text(read_verified("0001079973-26-001085-nnup_10q-063026.htm.gz"))
q3 = visible_text(read_verified("0001079973-26-001472-nnup_10q-093026.htm.gz"))
submissions = json.loads(read_verified("CIK0000888981.json.gz"))

assert "FORM OF STOCK PURCHASE AGREEMENT" in agreement
assert "There are no outstanding options, warrants or other rights" in agreement
assert "securities convertible into or exchangeable or exercisable" in agreement
assert "As of June 30, 2026 and 2025, 41,930 and 41,930 unvested" in q2
assert "11,743,364 and 10,835,123 shares issued and outstanding at June 30, 2026" in q2
assert "As of September 30, 2026 and 2025, 20,000 and 41,930 unvested" in q3
assert (
    "11,906,664 and 10,835,123 shares issued and outstanding at September 30, 2026"
    in q3
)
assert "3,000,000 shares authorized; none issued and outstanding" in q3
assert submissions["cik"] == "0000888981"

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
assert filings["0001079973-26-001472"] == ("2026-11-12", "10-Q", "2026-09-30")
assert filings["0001079973-26-001085"] == ("2026-08-13", "10-Q", "2026-06-30")
assert filings["0001079973-26-000713"] == ("2026-05-21", "8-K", "2026-05-18")

result = {
    "protocol": "issue500-nnup-share-claims-source-preflight-v1",
    "candidate": "Nocopi Technologies, Inc.",
    "cik": "0000888981",
    "measurement_date": "2026-09-30",
    "candidate_disposition": "NO_GO",
    "first_unproved_claims_category": "convertible_instruments",
    "first_unproved_judgment": (
        "No executed issuer-wide source binds absence of convertible instruments "
        "to September 30, 2026. The May 18 purchase agreement exhibit is a form."
    ),
    "source_hashes_verified": EXPECTED,
    "source_observations": {
        "common_shares_outstanding": {"value": "11906664", "unit": "shares"},
        "unvested_rsus": {"value": "20000", "unit": "shares"},
        "preferred_shares_outstanding": {"value": "0", "unit": "shares"},
    },
    "public_share_claims_owner_invoked": False,
    "reason_owner_not_invoked": (
        "The only broad issuer absence statement is in a document titled FORM OF "
        "STOCK PURCHASE AGREEMENT and is not an executed issuer certification."
    ),
    "positive_candidate_tuple_frozen": False,
    "new_issue500_acceptance_items": 0,
}
receipt = ROOT / "preflight-receipt.json"
encoded = json.dumps(result, sort_keys=True, indent=2) + "\n"
if receipt.exists() and receipt.read_text() != encoded:
    raise RuntimeError("refusing to replace an existing preflight receipt")
receipt.write_text(encoded)
print(json.dumps(result, sort_keys=True))
