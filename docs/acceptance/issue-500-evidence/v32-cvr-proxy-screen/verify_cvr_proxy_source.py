from __future__ import annotations

import gzip
import hashlib
import json
import re
from pathlib import Path

from lxml import html

from fundamental_service.equity_coverage import visible_disclosure_text

ROOT = Path(__file__).parent
manifest = json.loads((ROOT / "source-manifest.json").read_bytes())
if manifest["accession"] != "0000019871-26-000010":
    raise SystemExit("accession identity differs")
if manifest["primary_document"] != "cvr-20260402.htm":
    raise SystemExit("primary document identity differs")

raw_by_id: dict[str, bytes] = {}
for source in manifest["sources"]:
    stored = (ROOT / source["stored_path"]).read_bytes()
    if hashlib.sha256(stored).hexdigest() != source["stored_sha256"]:
        raise SystemExit(f"stored hash differs: {source['stored_path']}")
    raw = gzip.decompress(stored)
    if len(raw) != source["received_bytes"]:
        raise SystemExit(f"raw byte length differs: {source['source_id']}")
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise SystemExit(f"raw source hash differs: {source['source_id']}")
    raw_by_id[source["source_id"]] = raw

primary = manifest["primary_document"]
index = json.loads(raw_by_id["sec-filing-index"])
names = [row["name"] for row in index["directory"]["item"]]
if names.count(primary) != 1:
    raise SystemExit("index.json does not uniquely list the primary")
index_html = html.fromstring(raw_by_id["sec-filing-index-html"])
rows = index_html.xpath(
    '//table[contains(concat(" ", normalize-space(@class), " "), " tableFile ")]//tr'
)
matched = [
    row
    for row in rows
    if primary in " ".join((row.text_content() or "").split())
    and any(primary in href for href in row.xpath(".//a/@href"))
]
if len(matched) != 1:
    raise SystemExit("index.html does not uniquely bind primary row and href")

text = visible_disclosure_text(raw_by_id["sec-filing"])
required_passages = (
    "The Company does not provide stock awards, option awards, other long-term incentive plan awards",
    "The Company does not provide stock awards, option awards, other long-term incentive plan awards or defined benefit pension or non-qualified deferred compensation to its directors",
    "On the record date, there were outstanding 966,132 shares",
    "No shares of any other class of capital stock of the Company are outstanding",
)
for passage in required_passages:
    if passage.casefold() not in text.casefold():
        raise SystemExit(f"expected proxy passage is absent: {passage}")

dated_outstanding_claims = re.findall(
    r"(?i)(?:no|zero|none)[^.]{0,180}(?:equity )?(?:awards?|options?)[^.]{0,120}"
    r"(?:outstanding|remain)[^.]{0,100}(?:as of|at)\s+(?:December|January|March|June|September|\d{4})[^.]*",
    text,
)
print(
    json.dumps(
        {
            "protocol": "issue500-cvr-proxy-source-verification-v1",
            "accession": manifest["accession"],
            "sources_hash_verified": len(raw_by_id),
            "primary_bound_by_both_indexes": True,
            "required_disclosure_passages": len(required_passages),
            "explicit_dated_outstanding_award_claims": dated_outstanding_claims,
            "coverage_disposition": "insufficient_for_complete_dated_award_absence",
            "positive": False,
        },
        sort_keys=True,
    )
)
