from __future__ import annotations

import gzip
import hashlib
import io
import json
from datetime import date
from pathlib import Path
import zipfile

from fundamental_service.sec_legacy_document import (
    extract_legacy_document_body,
    locate_named_submission_documents,
    verify_submission_index_html,
    visible_legacy_document_text,
)

root = Path(__file__).resolve().parent
freeze = json.loads((root / "source-freeze.json").read_bytes())
expected = {
    "protocol": "issue500-v24-msft-primary-document-404-source-freeze-v1",
    "issuer_cik": "0000789019",
    "accession_number": "0001032210-00-002405",
    "form": "S-8 POS",
    "filing_date": "2000-12-28",
    "primary_document": "0001.txt",
    "primary_description": "POST-EFFECTIVE AMENDMENT NO. 2",
    "source_cutoff": "2026-12-17T00:00:00Z",
}
for key, value in expected.items():
    assert freeze.get(key) == value, (key, freeze.get(key), value)

responses = {item["stored_path"]: item for item in freeze["items"]}
for relative, item in responses.items():
    compressed = (root / relative).read_bytes()
    raw = gzip.decompress(compressed)
    assert hashlib.sha256(compressed).hexdigest() == item["compressed_sha256"]
    assert hashlib.sha256(raw).hexdigest() == item["raw_sha256"]
    assert len(raw) == item["raw_size"]

index = json.loads(gzip.decompress((root / "index.json.gz").read_bytes()))
names = [item["name"] for item in index["directory"]["item"]]
assert names.count("0001.txt") == 1
assert names.count("0001032210-00-002405.txt") == 1
assert responses["primary-404-body.html.gz"]["http_status"] == 404
assert responses["primary-404-headers.txt.gz"]["http_status"] == 404
assert responses["submission.txt.gz"]["http_status"] == 200

submission = gzip.decompress((root / "submission.txt.gz").read_bytes())
uri = responses["submission.txt.gz"]["uri"]
locators = locate_named_submission_documents(
    submission,
    cik=freeze["issuer_cik"],
    accession_number=freeze["accession_number"],
    filing_form=freeze["form"],
    filing_date=date.fromisoformat(freeze["filing_date"]),
    source_uri=uri,
    primary_document=freeze["primary_document"],
)
locator = locators[0]
assert locator.sequence == 1
assert locator.document_filename == "0001.txt"
assert locator.document_type == "S-8 POS"
assert locator.description == freeze["primary_description"]
assert locator.source_submission_sha256 == responses["submission.txt.gz"]["raw_sha256"]
body = extract_legacy_document_body(submission, locator)
assert hashlib.sha256(body).hexdigest() == locator.body_sha256
visible = visible_legacy_document_text(body)
assert "POST EFFECTIVE AMENDMENT NO. 2" in visible
index_item = next(
    item for item in freeze["items"] if item["stored_path"] == "index.html.gz"
)
index_html = gzip.decompress((root / index_item["stored_path"]).read_bytes())
index_rows = verify_submission_index_html(
    index_html,
    cik=freeze["issuer_cik"],
    accession_number=freeze["accession_number"],
    source_uri=index_item["uri"],
    locators=locators,
)
assert len(index_rows) == len(locators)
assert index_rows[0].document_filename == "0001.txt"

archive = gzip.decompress((root / "accession.zip.gz").read_bytes())
with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
    member_name = "0001032210-00-002405-0001.txt"
    assert bundle.namelist().count(member_name) == 1
    archive_member = bundle.read(member_name)
assert archive_member != body

print(
    "PASS v24 accession="
    f"{freeze['accession_number']} indexed_primary={freeze['primary_document']} "
    f"http404=true sequence=1 submission_sha256={locator.source_submission_sha256} "
    f"body_sha256={locator.body_sha256} zip_member_sha256="
    f"{hashlib.sha256(archive_member).hexdigest()} zip_bytes_differ=true "
    f"source_status=handoff_only"
)
