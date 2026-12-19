from __future__ import annotations

import gzip
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

from lxml import html

from fundamental_service.equity_coverage import visible_disclosure_text
from fundamental_service.sec_submissions import SecSubmissionsV1
from fundamental_service.source_acquisition import SecAcquisitionUseCase

ROOT = Path(__file__).parent
manifest = json.loads((ROOT / "source-manifest.json").read_bytes())
raw_by_id: dict[str, bytes] = {}
for source in manifest["sources"]:
    stored = (ROOT / source["stored_path"]).read_bytes()
    if hashlib.sha256(stored).hexdigest() != source["stored_sha256"]:
        raise SystemExit(f"stored hash differs: {source['source_id']}")
    raw = gzip.decompress(stored)
    if (
        len(raw) != source["raw_bytes"]
        or hashlib.sha256(raw).hexdigest() != source["content_sha256"]
    ):
        raise SystemExit(f"raw hash differs: {source['source_id']}")
    raw_by_id[source["source_id"]] = raw
index = json.loads(raw_by_id["sec-filing-index"])
primary = manifest["primary_document"]
if [x.get("name") for x in index["directory"]["item"]].count(primary) != 1:
    raise SystemExit("primary is not unique in index.json")
doc = html.fromstring(raw_by_id["sec-filing-index-html"])
rows = doc.xpath(
    '//table[contains(concat(" ", normalize-space(@class), " "), " tableFile ")]//tr'
)
if (
    sum(
        primary in " ".join((r.text_content() or "").split())
        and any(primary in h for h in r.xpath(".//a/@href"))
        for r in rows
    )
    != 1
):
    raise SystemExit("primary is not unique in index.html")
text = visible_disclosure_text(raw_by_id["sec-filing"])
for passage in (
    "The Company does not provide stock awards, option awards, other long-term incentive plan awards",
    "On the record date, there were outstanding 966,132 shares",
    "No shares of any other class of capital stock of the Company are outstanding",
):
    if passage.casefold() not in text.casefold():
        raise SystemExit(f"required passage absent: {passage}")
dated = re.findall(
    r"(?i)(?:no|zero|none)[^.]{0,220}(?:equity )?(?:awards?|options?)[^.]{0,140}(?:outstanding|remain)[^.]{0,100}(?:as of|at)\s+(?:December|January|March|June|September|\d{4})[^.]*",
    text,
)
submissions = SecSubmissionsV1.model_validate_json(raw_by_id["sec-submissions"])

cutoff = datetime.fromisoformat(manifest["valuation_cutoff"].replace("Z", "+00:00"))
period_end = date(2025, 12, 31)
proxy, _ = SecAcquisitionUseCase._select_award_proxy_filings(submissions, cutoff)
plans = SecAcquisitionUseCase._select_award_plan_filings(
    (submissions.filings.recent,), cutoff
)
followups = SecAcquisitionUseCase._select_award_followup_filings(
    (submissions.filings.recent,), period_end, cutoff
)
unique = {x.accession_number for x in (*proxy, *plans, *followups)}
if (len(proxy), len(plans), len(followups), len(unique)) != (1, 0, 5, 6):
    raise SystemExit("selector counts changed")
print(
    json.dumps(
        {
            "protocol": "issue500-cvr-cutoff-source-verification-v1",
            "cutoff": manifest["valuation_cutoff"],
            "sources_hash_verified": len(raw_by_id),
            "selected": {
                "proxy": len(proxy),
                "plans": len(plans),
                "followups": len(followups),
                "unique": len(unique),
            },
            "dated_outstanding_award_claims": dated,
            "coverage_disposition": "insufficient_for_complete_dated_award_scope",
            "positive": False,
        },
        sort_keys=True,
    )
)
