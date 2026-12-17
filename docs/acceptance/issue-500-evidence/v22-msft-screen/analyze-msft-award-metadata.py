#!/usr/bin/env python3
"""Run the Service award-filing selector over retained SEC submission bytes."""

from __future__ import annotations

import gzip
import json
import re
from datetime import UTC, date, datetime
from pathlib import Path

from fundamental_service.operations import ServiceError
from fundamental_service.sec_submissions import SecRecentFilingsV1, SecSubmissionsV1
from fundamental_service.source_acquisition import SecAcquisitionUseCase


ROOT = Path(__file__).resolve().parent
CUTOFF = datetime(2026, 12, 17, tzinfo=UTC)
S8_FORMS = frozenset({"S-8", "S-8/A", "S-8 POS"})
FOLLOWUP_FORMS = frozenset({"10-K/A", "10-Q", "10-Q/A", "8-K", "8-K/A"})


def _bad_rows(
    rows: tuple[SecRecentFilingsV1, ...],
    *,
    forms: frozenset[str],
    filed_on_or_after: date | None,
) -> list[dict[str, object]]:
    found = []
    for source_index, group in enumerate(rows):
        for index, form in enumerate(group.form):
            if form not in forms:
                continue
            values = {
                "source_index": source_index,
                "row_index": index,
                "form": form,
                "accession": group.accessionNumber[index],
                "filing_date": group.filingDate[index],
                "acceptance_datetime": group.acceptanceDateTime[index],
                "primary_document": group.primaryDocument[index],
            }
            try:
                filed = date.fromisoformat(group.filingDate[index])
            except (IndexError, ValueError, TypeError):
                values["invalid_field"] = "filingDate"
                found.append(values)
                continue
            if filed_on_or_after is not None and filed < filed_on_or_after:
                continue
            try:
                accepted_raw = group.acceptanceDateTime[index]
                if accepted_raw is None:
                    raise ValueError
                accepted = datetime.fromisoformat(accepted_raw.replace("Z", "+00:00"))
            except (IndexError, ValueError, TypeError, AttributeError):
                values["invalid_field"] = "acceptanceDateTime"
                found.append(values)
                continue
            accession = values["accession"]
            document = values["primary_document"]
            if not isinstance(accession, str) or not re.fullmatch(
                r"\d{10}-\d{2}-\d{6}", accession
            ):
                values["invalid_field"] = "accessionNumber"
                found.append(values)
            elif (
                not isinstance(document, str)
                or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", document)
                or document in {".", ".."}
            ):
                values["invalid_field"] = "primaryDocument"
                found.append(values)
            elif accepted.tzinfo is None:
                values["invalid_field"] = "acceptanceDateTime_timezone"
                found.append(values)
    return found


def main() -> int:
    submissions = SecSubmissionsV1.model_validate_json(
        gzip.decompress((ROOT / "msft-submissions.json.gz").read_bytes())
    )
    manifest = json.loads((ROOT / "history-source-manifest.json").read_text())
    history_rows = tuple(
        SecRecentFilingsV1.model_validate(
            json.loads(gzip.decompress((ROOT / item["stored_path"]).read_bytes()))
        )
        for item in manifest["entries"]
    )
    rows = (submissions.filings.recent, *history_rows)
    outcomes = []
    for name, forms, since in (
        ("registered-plans", S8_FORMS, None),
        ("award-followups", FOLLOWUP_FORMS, date(2022, 6, 30)),
    ):
        try:
            selected = SecAcquisitionUseCase._select_scoped_award_filings(
                rows,
                valuation_timestamp=CUTOFF,
                forms=forms,
                filed_on_or_after=since,
            )
            outcomes.append(
                {
                    "scope": name,
                    "status": "selected",
                    "filings": [item.__dict__ for item in selected],
                }
            )
        except ServiceError as error:
            outcomes.append(
                {
                    "scope": name,
                    "status": "refused",
                    "code": error.code,
                    "message": str(error),
                    "bad_rows": _bad_rows(rows, forms=forms, filed_on_or_after=since),
                }
            )
    print(
        json.dumps(
            {
                "protocol": "issue500-msft-award-metadata-analysis-v1",
                "cutoff": CUTOFF.isoformat(),
                "outcomes": outcomes,
            },
            indent=2,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
