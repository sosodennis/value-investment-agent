from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

from lxml import html

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "originals" / "manifest.json").read_text())
EXPECTED_ACCESSION = "0001282637-26-000020"
EXPECTED_FILING_SHA256 = (
    "71e7a73ab20d0bd433e4f2bb82225612cb4d2ef2b1384092739f8f500507f408"
)

sources = {item["name"]: item for item in MANIFEST["sources"]}
assert set(sources) == {"filing", "index", "submissions"}
for source in sources.values():
    stored = ROOT / source["retained_file"]
    compressed = stored.read_bytes()
    assert hashlib.sha256(compressed).hexdigest() == source["compressed_sha256"]
    raw = gzip.decompress(compressed)
    assert len(raw) == source["raw_bytes"]
    assert hashlib.sha256(raw).hexdigest() == source["raw_sha256"]

filing = sources["filing"]
assert filing["raw_sha256"] == EXPECTED_FILING_SHA256
raw_filing = gzip.decompress((ROOT / filing["retained_file"]).read_bytes())
text = " ".join(html.fromstring(raw_filing).text_content().split())
required_source_anchors = (
    "outstanding as of September 30, 2026: 9,196,910",
    "36,943 shares of nonvested restricted stock at September 30, 2026",
    "Senior notes - 2.70% due 2031",
    "Revolving credit facility284,000",
    "Senior notes - 3.78% due 2029150,000",
    "September 30, 2026 and December 31, 2025",
)
for anchor in required_source_anchors:
    assert anchor.casefold() in text.casefold(), f"missing filing anchor: {anchor}"

submissions = json.loads(
    gzip.decompress((ROOT / sources["submissions"]["retained_file"]).read_bytes())
)
recent = submissions["filings"]["recent"]
filing_rows = tuple(
    index
    for index, accession in enumerate(recent["accessionNumber"])
    if accession == EXPECTED_ACCESSION
)
assert len(filing_rows) == 1
row = filing_rows[0]
assert recent["form"][row] == "10-Q"
assert recent["reportDate"][row] == "2026-09-30"
assert recent["filingDate"][row] == "2026-10-29"

index_raw = gzip.decompress((ROOT / sources["index"]["retained_file"]).read_bytes())
assert EXPECTED_ACCESSION.encode() in index_raw

print("PASS_SOURCE_PREFLIGHT_NO_GO")
print(f"accession={EXPECTED_ACCESSION}")
print(f"raw_sha256={EXPECTED_FILING_SHA256}")
print("measurement_date=2026-09-30")
print("first_unproved_role=convertible_instruments")
