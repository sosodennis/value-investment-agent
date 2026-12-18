import gzip
import hashlib
import json
import re
from datetime import UTC, date, datetime
from hashlib import sha256
from pathlib import Path

import pytest
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.equity_coverage import (
    AutomaticAwardCoverageEvidenceV1,
    CoverageDisclosureV1,
    _bind_legacy_disclosure_locations,
)
from fundamental_service.sec_legacy_document import (
    SecLegacyDocumentError,
    extract_legacy_document_body,
    locate_legacy_submission_documents,
    locate_named_submission_documents,
    project_legacy_submission_documents,
    visible_legacy_document_text,
    verify_submission_index_html,
)
from fundamental_service.sec_submissions import SecRecentFilingsV1, SecSubmissionsV1
from fundamental_service.source_acquisition import (
    MAX_AUTOMATIC_AWARD_SOURCE_FILINGS,
    SecAcquisitionUseCase,
    _legacy_submission_index_is_bound,
)

_ROOT = (
    Path(__file__).resolve().parents[2]
    / "docs/acceptance/issue-500-evidence/v22-msft-screen"
)
_MANIFEST = json.loads((_ROOT / "award-submission-manifest.json").read_text())


def _case(item):
    raw = gzip.decompress((_ROOT / item["stored_path"]).read_bytes())
    locators = locate_legacy_submission_documents(
        raw,
        cik="0000789019",
        accession_number=item["accession"],
        filing_form=item["form"],
        filing_date=date.fromisoformat(item["filing_date"]),
        source_uri=item["uri"],
    )
    return raw, locators


def test_all_five_retained_msft_submissions_replay_every_document():
    expected = {
        "0000891020-96-001495": ("S-8", "EX-4", "EX-5", "EX-23.1"),
        "0000891020-96-001496": ("S-8 POS", "EX-4", "EX-5", "EX-23.1"),
        "0001032210-98-000956": ("S-8", "EX-4", "EX-5", "EX-23.1"),
        "0001032210-99-000435": (
            "S-8",
            "EX-5.1",
            "EX-5.2",
            "EX-23.1",
            "EX-99.1",
        ),
        "0001032210-99-001676": ("S-8", "EX-5.1", "EX-23.1", "EX-99.1"),
    }
    plan_text = {
        "0000891020-96-001495": "1997 EMPLOYEE STOCK PURCHASE PLAN",
        "0000891020-96-001496": "1991 STOCK OPTION PLAN",
        "0001032210-98-000956": "1998 SPECIAL STOCK AWARD PROGRAM",
        "0001032210-99-000435": "SAVINGS PLUS 401(K) PLAN",
        "0001032210-99-001676": "NON-EMPLOYEE DIRECTOR STOCK OPTION PLAN",
    }
    assert len(_MANIFEST["items"]) == 5
    for item in _MANIFEST["items"]:
        raw, locators = _case(item)
        assert tuple(value.sequence for value in locators) == tuple(
            range(1, len(locators) + 1)
        )
        assert (
            tuple(value.document_type for value in locators)
            == expected[item["accession"]]
        )
        assert all(
            value.source_submission_sha256
            and value.body_sha256
            and value.source_submission_uri == item["uri"]
            for value in locators
        )
        text = " ".join(
            visible_legacy_document_text(extract_legacy_document_body(raw, value))
            for value in locators
        )
        assert plan_text[item["accession"]] in text.upper()


def test_all_five_retained_msft_index_html_rows_bind_every_submission_document():
    index_manifest = json.loads((_ROOT / "award-index-html-manifest.json").read_bytes())
    indexed = {item["accession"]: item for item in index_manifest["items"]}
    assert len(indexed) == 5
    for item in _MANIFEST["items"]:
        raw, locators = _case(item)
        index_item = indexed[item["accession"]]
        html_raw = gzip.decompress((_ROOT / index_item["stored_path"]).read_bytes())
        rows = verify_submission_index_html(
            html_raw,
            cik="0000789019",
            accession_number=item["accession"],
            source_uri=index_item["uri"],
            locators=locators,
        )
        assert tuple(row.sequence for row in rows) == tuple(
            locator.sequence for locator in locators
        )
        assert tuple(row.document_type for row in rows) == tuple(
            locator.document_type for locator in locators
        )
        assert tuple(row.description for row in rows) == tuple(
            locator.description for locator in locators
        )
        assert all(
            raw[locator.body_byte_start : locator.body_byte_end]
            and hashlib.sha256(
                raw[locator.body_byte_start : locator.body_byte_end]
            ).hexdigest()
            == locator.body_sha256
            for locator in locators
        )
    second = next(
        item
        for item in _MANIFEST["items"]
        if item["accession"] == "0000891020-96-001496"
    )
    _, second_locators = _case(second)
    assert second_locators[0].document_type == "S-8 POS"
    assert second["form"] == "S-8"
    assert second["form"] != second_locators[0].document_type


@pytest.mark.parametrize(
    ("mutate", "source_accession"),
    [
        (
            lambda raw: raw.replace(
                b"EDGAR Filing Documents for 0000891020-96-001495",
                b"EDGAR Filing Documents for 0000891020-96-001496",
                1,
            ),
            "0000891020-96-001495",
        ),
        (
            lambda raw: raw.replace(
                b'<td scope="row">2</td>',
                b'<td scope="row">1</td>',
                1,
            ),
            "0000891020-96-001495",
        ),
        (
            lambda raw: raw.replace(
                b"1997 EMPLOYEE STOCK PURCHASE PLAN",
                b"WRONG PLAN DESCRIPTION",
                1,
            ),
            "0000891020-96-001495",
        ),
        (
            lambda raw: raw.replace(b"EX-4</td>", b"EX-99.1</td>", 1),
            "0000891020-96-001495",
        ),
        (
            lambda raw: raw.replace(b'<td scope="row">2</td>', b"", 1),
            "0000891020-96-001495",
        ),
    ],
    ids=(
        "wrong-accession",
        "duplicate-sequence",
        "wrong-description",
        "wrong-type",
        "missing-row",
    ),
)
def test_sec_filing_index_html_refuses_mismatched_document_rows(
    mutate, source_accession
):
    item = next(
        item for item in _MANIFEST["items"] if item["accession"] == source_accession
    )
    manifest = json.loads((_ROOT / "award-index-html-manifest.json").read_bytes())
    index_item = next(
        value for value in manifest["items"] if value["accession"] == source_accession
    )
    _, locators = _case(item)
    changed_html = mutate(
        gzip.decompress((_ROOT / index_item["stored_path"]).read_bytes())
    )
    with pytest.raises(SecLegacyDocumentError):
        verify_submission_index_html(
            changed_html,
            cik="0000789019",
            accession_number=source_accession,
            source_uri=index_item["uri"],
            locators=locators,
        )


def test_sec_filing_index_html_refuses_accession_uri_substitution():
    item = _MANIFEST["items"][0]
    index_item = next(
        value
        for value in json.loads(
            (_ROOT / "award-index-html-manifest.json").read_bytes()
        )["items"]
        if value["accession"] == item["accession"]
    )
    raw = gzip.decompress((_ROOT / index_item["stored_path"]).read_bytes())
    _, locators = _case(item)
    with pytest.raises(SecLegacyDocumentError, match="URI"):
        verify_submission_index_html(
            raw,
            cik="0000789019",
            accession_number=item["accession"],
            source_uri=index_item["uri"].replace(
                item["accession"], "0000891020-96-001496"
            ),
            locators=locators,
        )


def test_legacy_disclosure_rebinds_joined_offset_to_exact_sequence_body():
    item = _MANIFEST["items"][0]
    raw, locators = _case(item)
    documents = project_legacy_submission_documents(raw, locators)
    document = documents[1]
    match = re.search(r"1997 EMPLOYEE STOCK PURCHASE PLAN", document.text)
    assert match is not None
    joined_start = document.joined_start + match.start()
    joined_end = document.joined_start + match.end()
    ref = ArtifactRefV1(
        artifact_id="legacy-submission",
        content_hash=locators[0].source_submission_sha256,
        media_type="text/plain",
        role="empty-award-original-v1",
    )
    disclosure = CoverageDisclosureV1(
        source=ref,
        section="exhibit_inventory",
        start=joined_start,
        end=joined_end,
        passage_sha256=sha256(
            " ".join(item.text for item in documents)[joined_start:joined_end].encode()
        ).hexdigest(),
        original_location="plan exhibit",
    )

    (bound_rule,) = _bind_legacy_disclosure_locations(
        (
            AutomaticAwardCoverageEvidenceV1(
                rule_id="all-registered-plans-terminated-v1",
                disclosures=(disclosure,),
            ),
        ),
        documents_by_source={ref.content_hash: documents},
    )

    (bound,) = bound_rule.disclosures
    assert bound.legacy_document_locator == locators[1]
    assert bound.locator_version == "sec-legacy-visible-text-v1"
    assert bound.start < bound.end
    assert bound.original_location.startswith("SEC sequence 2 EX-4")
    component = documents[1]
    assert sha256(component.text[bound.start : bound.end].encode()).hexdigest() == (
        bound.passage_sha256
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda raw: raw.replace(b"<SEQUENCE>1", b"<SEQUENCE>9", 1),
        lambda raw: raw.replace(b"<SEQUENCE>2", b"<SEQUENCE>1", 1),
        lambda raw: raw.replace(b"<DESCRIPTION>FORM S-8", b"<DESCRIPTION>", 1),
    ],
    ids=("wrong-sequence", "duplicate-sequence", "missing-description"),
)
def test_legacy_document_parser_refuses_ambiguous_or_incomplete_metadata(mutate):
    item = _MANIFEST["items"][0]
    raw = gzip.decompress((_ROOT / item["stored_path"]).read_bytes())

    with pytest.raises(SecLegacyDocumentError):
        locate_legacy_submission_documents(
            mutate(raw),
            cik="0000789019",
            accession_number=item["accession"],
            filing_form=item["form"],
            filing_date=date.fromisoformat(item["filing_date"]),
            source_uri=item["uri"],
        )


def test_legacy_document_body_hash_refuses_changed_original_bytes():
    item = _MANIFEST["items"][0]
    raw, locators = _case(item)
    changed = bytearray(raw)
    changed[locators[0].body_byte_start] ^= 1
    changed_raw = bytes(changed)
    changed_locator = locators[0].model_copy(
        update={"source_submission_sha256": hashlib.sha256(changed_raw).hexdigest()}
    )

    with pytest.raises(SecLegacyDocumentError, match="body hash differs"):
        extract_legacy_document_body(changed_raw, changed_locator)


def test_legacy_document_source_identity_refuses_accession_substitution():
    first = _MANIFEST["items"][0]
    second = _MANIFEST["items"][1]
    raw = gzip.decompress((_ROOT / first["stored_path"]).read_bytes())

    with pytest.raises(SecLegacyDocumentError, match="header differs"):
        locate_legacy_submission_documents(
            raw,
            cik="0000789019",
            accession_number=second["accession"],
            filing_form=second["form"],
            filing_date=date.fromisoformat(second["filing_date"]),
            source_uri=second["uri"],
        )


def _synthetic_legacy_submission(form: str) -> tuple[bytes, str, date]:
    accession = "0000789019-26-000001"
    filed_date = date(2026, 11, 22)
    source_uri = (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000078901926000001/0000789019-26-000001.txt"
    )
    raw = (
        f"<SEC-DOCUMENT>{accession}.txt : 20261122\n"
        f"<SEC-HEADER>{accession}.hdr.sgml : 20261122\n"
        f"ACCESSION NUMBER:\t{accession}\n"
        f"CONFORMED SUBMISSION TYPE:\t{form}\n"
        "PUBLIC DOCUMENT COUNT:\t1\n"
        "FILED AS OF DATE:\t20261122\n"
        "FILER:\n\n\tCOMPANY DATA:\n"
        "\t\tCENTRAL INDEX KEY:\t0000789019\n"
        "\tFILING VALUES:\n"
        f"\t\tFORM TYPE:\t{form}\n"
        "</SEC-HEADER>\n"
        "<DOCUMENT>\n"
        f"<TYPE>{form}\n"
        "<SEQUENCE>1\n"
        "<DESCRIPTION>AMENDED REGISTERED PLAN\n"
        "<TEXT>\nAmended employee stock option plan.\n</TEXT>\n"
        "</DOCUMENT>\n</SEC-DOCUMENT>\n"
    ).encode("ascii")
    return raw, source_uri, filed_date


def test_legacy_document_parser_accepts_exact_s8_amendment_header():
    accession = "0000789019-26-000001"
    raw, source_uri, filed_date = _synthetic_legacy_submission("S-8/A")

    locators = locate_legacy_submission_documents(
        raw,
        cik="0000789019",
        accession_number=accession,
        filing_form="S-8/A",
        filing_date=filed_date,
        source_uri=source_uri,
    )

    assert locators[0].document_type == "S-8/A"
    assert "Amended employee stock option plan" in visible_legacy_document_text(
        extract_legacy_document_body(raw, locators[0])
    )


def test_legacy_document_parser_rejects_header_form_conflict():
    accession = "0000789019-26-000001"
    raw, source_uri, filed_date = _synthetic_legacy_submission("S-8/A")
    conflicting = raw.replace(
        b"CONFORMED SUBMISSION TYPE:\tS-8/A",
        b"CONFORMED SUBMISSION TYPE:\tS-8",
        1,
    )

    with pytest.raises(SecLegacyDocumentError, match="header differs"):
        locate_legacy_submission_documents(
            conflicting,
            cik="0000789019",
            accession_number=accession,
            filing_form="S-8/A",
            filing_date=filed_date,
            source_uri=source_uri,
        )


def test_legacy_visible_text_refuses_unknown_html_or_control_markup():
    with pytest.raises(SecLegacyDocumentError, match="unsupported markup"):
        visible_legacy_document_text(b"Award scope <script>hidden</script>")
    with pytest.raises(SecLegacyDocumentError, match="angle-bracket syntax"):
        visible_legacy_document_text(b"Award scope <UNKNOWN")
    with pytest.raises(SecLegacyDocumentError, match="encoding or controls"):
        visible_legacy_document_text(b"Award scope\x00")


def test_named_msft_submission_reproduces_indexed_primary_from_exact_original():
    root = (
        Path(__file__).resolve().parents[2]
        / "docs/acceptance/issue-500-evidence/v24-msft-primary-404"
    )
    raw = gzip.decompress((root / "submission.txt.gz").read_bytes())
    uri = (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000103221000002405/0001032210-00-002405.txt"
    )

    locators = locate_named_submission_documents(
        raw,
        cik="0000789019",
        accession_number="0001032210-00-002405",
        filing_form="S-8 POS",
        filing_date=date(2000, 12, 28),
        source_uri=uri,
        primary_document="0001.txt",
    )

    assert locators[0].sequence == 1
    assert locators[0].document_filename == "0001.txt"
    assert locators[0].document_type == "S-8 POS"
    assert locators[0].description == "POST-EFFECTIVE AMENDMENT NO. 2"
    assert locators[0].source_submission_sha256 == hashlib.sha256(raw).hexdigest()
    body = extract_legacy_document_body(raw, locators[0])
    assert hashlib.sha256(body).hexdigest() == locators[0].body_sha256
    assert body == raw[locators[0].body_byte_start : locators[0].body_byte_end]
    assert "POST EFFECTIVE AMENDMENT NO. 2" in visible_legacy_document_text(body)


@pytest.mark.parametrize(
    ("primary_document", "mutate"),
    [
        ("0002.txt", lambda raw: raw),
        (
            "0001.txt",
            lambda raw: raw.replace(
                b"</SEC-DOCUMENT>",
                b"<DOCUMENT>\n<TYPE>EX-4\n<SEQUENCE>2\n<FILENAME>0001.txt\n"
                b"<DESCRIPTION>Duplicate plan exhibit\n<TEXT>plan\n</TEXT>\n"
                b"</DOCUMENT>\n</SEC-DOCUMENT>",
                1,
            ).replace(b"PUBLIC DOCUMENT COUNT:\t1", b"PUBLIC DOCUMENT COUNT:\t2", 1),
        ),
        (
            "0001.txt",
            lambda raw: raw.replace(b"<FILENAME>0001.txt\n", b"", 1),
        ),
        (
            "0001.txt",
            lambda raw: raw.replace(b"<SEQUENCE>1", b"<SEQUENCE>2", 1),
        ),
    ],
    ids=(
        "index-substitution",
        "duplicate-filename",
        "missing-filename",
        "wrong-sequence",
    ),
)
def test_named_msft_submission_refuses_inconsistent_document_identity(
    primary_document, mutate
):
    root = (
        Path(__file__).resolve().parents[2]
        / "docs/acceptance/issue-500-evidence/v24-msft-primary-404"
    )
    raw = mutate(gzip.decompress((root / "submission.txt.gz").read_bytes()))
    uri = (
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000103221000002405/0001032210-00-002405.txt"
    )

    with pytest.raises(SecLegacyDocumentError):
        locate_named_submission_documents(
            raw,
            cik="0000789019",
            accession_number="0001032210-00-002405",
            filing_form="S-8 POS",
            filing_date=date(2000, 12, 28),
            source_uri=uri,
            primary_document=primary_document,
        )


def test_frozen_msft_source_scope_fits_bounded_automatic_award_capture():
    submissions = SecSubmissionsV1.model_validate_json(
        gzip.decompress((_ROOT / "msft-submissions.json.gz").read_bytes())
    )
    history_manifest = json.loads((_ROOT / "history-source-manifest.json").read_text())
    history_rows = tuple(
        SecRecentFilingsV1.model_validate_json(
            gzip.decompress((_ROOT / item["stored_path"]).read_bytes())
        )
        for item in history_manifest["entries"]
    )
    source_rows = (submissions.filings.recent, *history_rows)
    cutoff_at = datetime(2026, 12, 17, tzinfo=UTC)
    annual_accession = "0001193125-26-323660"
    period_end = SecAcquisitionUseCase._report_period_end_from_submissions(
        source_rows, annual_accession
    )
    proxies, _ = SecAcquisitionUseCase._select_award_proxy_filings(
        submissions, cutoff_at, history_rows=history_rows
    )
    plans = SecAcquisitionUseCase._select_award_plan_filings(source_rows, cutoff_at)
    followups = SecAcquisitionUseCase._select_award_followup_filings(
        source_rows, period_end, cutoff_at
    )
    selected = {item.accession_number: item for item in (*proxies, *plans, *followups)}

    assert period_end == date(2026, 6, 30)
    assert len(plans) == 26
    assert sum(item.primary_document is None for item in plans) == 5
    assert len(followups) == 8
    assert len(selected) == 37
    assert len(selected) <= MAX_AUTOMATIC_AWARD_SOURCE_FILINGS
    assert len(selected) + 5 <= 46


@pytest.mark.parametrize("item", _MANIFEST["items"], ids=lambda item: item["accession"])
def test_frozen_msft_sec_index_lists_html_index_and_submission(item):
    index_file = (
        _ROOT / f"award-indexes/{item['accession'].replace('-', '')}-index.json.gz"
    )
    index = json.loads(gzip.decompress(index_file.read_bytes()))
    names = [entry["name"] for entry in index["directory"]["item"]]

    assert f"{item['accession']}-index.json" in names
    assert f"{item['accession']}.txt" in names
    assert _legacy_submission_index_is_bound(names, item["accession"])
    assert f"{item['accession']}-index.html" in names


def test_legacy_sec_index_binding_refuses_missing_or_repeated_members():
    accession = "0000891020-96-001495"
    valid = [f"{accession}-index.html", f"{accession}.txt"]

    assert not _legacy_submission_index_is_bound(valid[:-1], accession)
    assert not _legacy_submission_index_is_bound([*valid, valid[0]], accession)
    assert not _legacy_submission_index_is_bound(
        [f"{accession}-index.html", valid[1]], accession
    )
