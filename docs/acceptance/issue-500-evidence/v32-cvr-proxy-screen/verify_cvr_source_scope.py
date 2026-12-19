from __future__ import annotations

import gzip
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from fundamental_service.sec_submissions import SecSubmissionsV1
from fundamental_service.source_acquisition import SecAcquisitionUseCase

ROOT = Path(__file__).parent
manifest = json.loads((ROOT / "submissions-source-manifest.json").read_bytes())
stored = (ROOT / manifest["stored_path"]).read_bytes()
if hashlib.sha256(stored).hexdigest() != manifest["stored_sha256"]:
    raise SystemExit("stored submissions response hash differs")
raw = gzip.decompress(stored)
if len(raw) != manifest["raw_bytes"]:
    raise SystemExit("submissions response byte length differs")
if hashlib.sha256(raw).hexdigest() != manifest["content_sha256"]:
    raise SystemExit("submissions response content hash differs")

submissions = SecSubmissionsV1.model_validate_json(raw)
if str(submissions.cik).zfill(10) != manifest["issuer_cik"]:
    raise SystemExit("submissions CIK differs")
if submissions.filings.files:
    raise SystemExit("screen input unexpectedly includes historical shards")
cutoff = datetime.fromisoformat(manifest["valuation_cutoff"].replace("Z", "+00:00"))
period_end = date.fromisoformat("2025-12-31")
proxy, _ = SecAcquisitionUseCase._select_award_proxy_filings(submissions, cutoff)
plans = SecAcquisitionUseCase._select_award_plan_filings(
    (submissions.filings.recent,), cutoff
)
followups = SecAcquisitionUseCase._select_award_followup_filings(
    (submissions.filings.recent,), period_end, cutoff
)
union = {item.accession_number: item for item in (*proxy, *plans, *followups)}
if len(union) != len(proxy) + len(plans) + len(followups):
    raise SystemExit("source categories unexpectedly overlap")
if (
    len(proxy),
    len(plans),
    len(followups),
    len(union),
) != (1, 0, 5, 6):
    raise SystemExit("retained CVR source selection counts differ")
if len(union) >= 40:
    raise SystemExit("CVR exceeds the automatic 40-filing source bound")
selected_proxy = proxy[0]
if (
    selected_proxy.accession_number != "0000019871-26-000010"
    or selected_proxy.form != "DEF 14A"
    or selected_proxy.primary_document != "cvr-20260402.htm"
):
    raise SystemExit("current CVR proxy differs from the frozen source identity")

print(
    json.dumps(
        {
            "protocol": "issue500-cvr-source-selection-verification-v1",
            "submissions_sha256": manifest["content_sha256"],
            "cutoff": manifest["valuation_cutoff"],
            "period_end": period_end.isoformat(),
            "recent_rows": len(submissions.filings.recent.accessionNumber),
            "historical_shards": 0,
            "proxy_count": len(proxy),
            "plan_count": len(plans),
            "followup_count": len(followups),
            "unique_selected_count": len(union),
            "selected_proxy": {
                "accession": selected_proxy.accession_number,
                "form": selected_proxy.form,
                "primary_document": selected_proxy.primary_document,
            },
            "within_40_filing_bound": True,
            "positive": False,
        },
        sort_keys=True,
    )
)
