"""Conservative locators and text projection for legacy SEC SGML submissions."""

from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass
from datetime import date, datetime
from html.parser import HTMLParser

from .contracts import (
    SecLegacyDocumentLocatorV1,
    SecSubmissionDocumentLocator,
    SecSubmissionDocumentLocatorV1,
)

_MAX_SUBMISSION_BYTES = 64 * 1024 * 1024
_MAX_HEADER_BYTES = 256 * 1024
_SEC_DOCUMENT = re.compile(
    rb"(?m)^<SEC-DOCUMENT>([0-9]{10}-[0-9]{2}-[0-9]{6})\.txt : ([0-9]{8})\r?$"
)
_SEC_HEADER = re.compile(
    rb"(?ms)^<SEC-HEADER>([0-9]{10}-[0-9]{2}-[0-9]{6})\.hdr\.sgml : ([0-9]{8})\r?\n(.*?)^</SEC-HEADER>\s*$"
)
_DOCUMENT = re.compile(rb"(?ms)^<DOCUMENT>\r?\n(.*?)^</DOCUMENT>[ \t]*\r?$")
_TEXT = re.compile(rb"(?ms)^<TEXT>[ \t]*\r?\n(.*?)^</TEXT>[ \t]*\r?$")
_FIELD = re.compile(rb"(?m)^<([A-Z][A-Z0-9.-]*)>([^\r\n]*)\r?$")
_VISIBLE_SGML_TAG = re.compile(r"<\s*(/?)\s*([A-Za-z][A-Za-z0-9._:-]*)\s*([^<>]*)>")
_SUPPORTED_VISIBLE_TAGS = frozenset({"C", "CAPTION", "PAGE", "S", "TABLE"})


class SecLegacyDocumentError(ValueError):
    """The source does not support exact legacy SEC document extraction."""


@dataclass(frozen=True)
class LegacyVisibleDocumentV1:
    locator: SecSubmissionDocumentLocator
    text: str
    joined_start: int
    joined_end: int


@dataclass(frozen=True)
class SecFilingIndexDocumentV1:
    sequence: int
    description: str
    document_text: str
    document_filename: str | None
    document_type: str


@dataclass(frozen=True)
class _IndexRowV1:
    cells: tuple[str, ...]
    hrefs: tuple[str, ...]


class _SecIndexHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._table_depth = 0
        self._target_depth: int | None = None
        self._target_table_count = 0
        self._rows: list[_IndexRowV1] = []
        self._row_cells: list[str] | None = None
        self._row_hrefs: list[str] = []
        self._cell_text: list[str] | None = None
        self._cell_hrefs: list[str] = []

    @property
    def rows(self) -> tuple[_IndexRowV1, ...]:
        if self._target_table_count != 1 or self._target_depth is not None:
            raise SecLegacyDocumentError(
                "SEC index HTML document table is missing, repeated or incomplete"
            )
        return tuple(self._rows)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag == "table":
            self._table_depth += 1
            if self._target_depth is None and (
                "tableFile" in (attributes.get("class") or "").split()
            ):
                self._target_table_count += 1
                self._target_depth = self._table_depth
        if self._target_depth is None:
            return
        if tag == "tr" and self._table_depth == self._target_depth:
            if self._row_cells is not None:
                raise SecLegacyDocumentError("SEC index HTML rows are nested")
            self._row_cells = []
            self._row_hrefs = []
        elif tag in {"th", "td"} and self._row_cells is not None:
            if self._cell_text is not None:
                raise SecLegacyDocumentError("SEC index HTML cells are nested")
            self._cell_text = []
            self._cell_hrefs = []
        elif tag == "a" and self._cell_text is not None:
            href = attributes.get("href")
            if href is not None:
                self._cell_hrefs.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if self._target_depth is not None and tag in {"th", "td"}:
            if self._cell_text is None or self._row_cells is None:
                raise SecLegacyDocumentError("SEC index HTML cell boundary is invalid")
            self._row_cells.append(" ".join("".join(self._cell_text).split()))
            self._row_hrefs.extend(self._cell_hrefs)
            self._cell_text = None
            self._cell_hrefs = []
        elif self._target_depth is not None and tag == "tr":
            if self._row_cells is None or self._cell_text is not None:
                raise SecLegacyDocumentError("SEC index HTML row boundary is invalid")
            if self._row_cells:
                self._rows.append(
                    _IndexRowV1(tuple(self._row_cells), tuple(self._row_hrefs))
                )
            self._row_cells = None
            self._row_hrefs = []
        if tag == "table":
            if self._table_depth < 1:
                raise SecLegacyDocumentError("SEC index HTML table boundary is invalid")
            if self._target_depth == self._table_depth:
                self._target_depth = None
            self._table_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._cell_text is not None:
            self._cell_text.append(data)


def verify_submission_index_html(
    raw: bytes,
    *,
    cik: str,
    accession_number: str,
    source_uri: str,
    locators: tuple[SecSubmissionDocumentLocator, ...],
) -> tuple[SecFilingIndexDocumentV1, ...]:
    """Bind SEC index document rows to exact submission sequence identities."""

    if not 1 <= len(raw) <= 16 * 1024 * 1024:
        raise SecLegacyDocumentError("SEC filing index HTML exceeds its byte budget")
    expected_uri = (
        "https://www.sec.gov/Archives/edgar/data/"
        f"{int(cik)}/{accession_number.replace('-', '')}/"
        f"{accession_number}-index.html"
    )
    if source_uri != expected_uri:
        raise SecLegacyDocumentError("SEC filing index HTML URI is not accession-bound")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise SecLegacyDocumentError(
            "SEC filing index HTML encoding is unsupported"
        ) from error
    parser = _SecIndexHtmlParser()
    try:
        parser.feed(text)
        parser.close()
    except (AssertionError, ValueError) as error:
        raise SecLegacyDocumentError("SEC filing index HTML is malformed") from error
    if " ".join(parser.title.split()) != (
        f"EDGAR Filing Documents for {accession_number}"
    ):
        raise SecLegacyDocumentError("SEC filing index HTML title accession differs")
    rows = parser.rows
    if not rows:
        raise SecLegacyDocumentError("SEC filing index HTML document table is empty")
    headers = tuple(item.casefold() for item in rows[0].cells)
    required = ("seq", "description", "document", "type")
    if any(name not in headers for name in required) or len(set(headers)) != len(
        headers
    ):
        raise SecLegacyDocumentError("SEC filing index HTML columns are unsupported")
    positions = {name: headers.index(name) for name in required}
    index_documents: list[SecFilingIndexDocumentV1] = []
    for row in rows[1:]:
        if len(row.cells) != len(headers):
            raise SecLegacyDocumentError("SEC filing index HTML row shape is invalid")
        sequence_text = row.cells[positions["seq"]]
        if not sequence_text:
            continue
        if not re.fullmatch(r"[1-9][0-9]*", sequence_text):
            raise SecLegacyDocumentError("SEC filing index HTML sequence is invalid")
        document_text = row.cells[positions["document"]]
        href_filenames: list[str] = []
        for href in row.hrefs:
            if not href.strip():
                continue
            if href.endswith("/"):
                continue
            href_path = href.rsplit("/", maxsplit=1)[-1]
            if href_path and not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", href_path):
                raise SecLegacyDocumentError(
                    "SEC filing index HTML document link is invalid"
                )
            if href_path:
                href_filenames.append(href_path)
        expected_index_filename = (
            f"{accession_number}-{document_text}" if document_text else None
        )
        if len(href_filenames) > 1 or (
            href_filenames
            and document_text
            and href_filenames[0] not in {document_text, expected_index_filename}
        ):
            raise SecLegacyDocumentError(
                "SEC filing index HTML document links conflict"
            )
        document_filename = document_text or None
        if document_filename is None and href_filenames:
            href_filename = href_filenames[0]
            accession_prefix = f"{accession_number}-"
            if href_filename.startswith(accession_prefix):
                document_filename = href_filename[len(accession_prefix) :]
            elif not href_filename.startswith(f"{accession_number}."):
                document_filename = href_filename
        index_documents.append(
            SecFilingIndexDocumentV1(
                sequence=int(sequence_text),
                description=row.cells[positions["description"]],
                document_text=document_text,
                document_filename=document_filename,
                document_type=row.cells[positions["type"]],
            )
        )
    if tuple(item.sequence for item in index_documents) != tuple(
        range(1, len(index_documents) + 1)
    ) or len(index_documents) != len(locators):
        raise SecLegacyDocumentError(
            "SEC index document rows are missing, repeated or out of sequence"
        )
    for index_document, locator in zip(index_documents, locators, strict=True):
        if (
            index_document.sequence != locator.sequence
            or index_document.document_type != locator.document_type
            or index_document.description != locator.description
            or (
                index_document.document_filename is not None
                and (
                    not isinstance(locator, SecSubmissionDocumentLocatorV1)
                    or locator.document_filename != index_document.document_filename
                )
            )
        ):
            raise SecLegacyDocumentError(
                "SEC filing index document identity differs from complete submission"
            )
    return tuple(index_documents)


def _one_header_value(header: bytes, name: bytes) -> str:
    values = re.findall(
        rb"(?m)^[ \t]*" + re.escape(name) + rb":[ \t]*([^\r\n]+)\r?$", header
    )
    if len(values) != 1:
        raise SecLegacyDocumentError(
            "SEC submission header field is missing or repeated"
        )
    try:
        return values[0].decode("ascii").strip()
    except UnicodeDecodeError as error:
        raise SecLegacyDocumentError("SEC submission header is not ASCII") from error


def _locate_submission_documents(
    raw: bytes,
    *,
    cik: str,
    accession_number: str,
    filing_form: str,
    filing_date: date,
    source_uri: str,
    primary_document: str | None,
) -> tuple[SecSubmissionDocumentLocator, ...]:
    """Bind every embedded document body to exact complete accession bytes."""

    if not 1 <= len(raw) <= _MAX_SUBMISSION_BYTES or not raw.isascii():
        raise SecLegacyDocumentError("legacy SEC submission must be bounded ASCII")
    expected_cik = str(int(cik)).zfill(10)
    expected_uri = (
        "https://www.sec.gov/Archives/edgar/data/"
        f"{int(cik)}/{accession_number.replace('-', '')}/{accession_number}.txt"
    )
    if (
        not re.fullmatch(r"[0-9]{10}", expected_cik)
        or source_uri != expected_uri
        or filing_form not in {"S-8", "S-8/A", "S-8 POS"}
    ):
        raise SecLegacyDocumentError("legacy SEC submission source identity is invalid")
    document_headers = tuple(_SEC_DOCUMENT.finditer(raw))
    sec_headers = tuple(_SEC_HEADER.finditer(raw[:_MAX_HEADER_BYTES]))
    document_closures = tuple(re.finditer(rb"(?m)^</SEC-DOCUMENT>[ \t]*\r?$", raw))
    trailing_envelope = (
        raw[document_closures[0].end() :].strip() if document_closures else b""
    )
    if (
        len(document_headers) != 1
        or len(sec_headers) != 1
        or len(document_closures) != 1
        or trailing_envelope not in {b"", b"-----END PRIVACY-ENHANCED MESSAGE-----"}
    ):
        raise SecLegacyDocumentError(
            "SEC submission envelope is incomplete or ambiguous"
        )
    document_header = document_headers[0]
    sec_header = sec_headers[0]
    try:
        document_accession = document_header.group(1).decode("ascii")
        document_day = datetime.strptime(
            document_header.group(2).decode("ascii"), "%Y%m%d"
        ).date()
        header_accession = sec_header.group(1).decode("ascii")
        header_day = datetime.strptime(
            sec_header.group(2).decode("ascii"), "%Y%m%d"
        ).date()
    except (UnicodeDecodeError, ValueError) as error:
        raise SecLegacyDocumentError(
            "SEC submission envelope identity is invalid"
        ) from error
    header = sec_header.group(3)
    header_form = _one_header_value(header, b"CONFORMED SUBMISSION TYPE")
    header_form_type = _one_header_value(header, b"FORM TYPE")
    header_cik = _one_header_value(header, b"CENTRAL INDEX KEY").zfill(10)
    header_filed = _one_header_value(header, b"FILED AS OF DATE")
    try:
        header_filed_date = datetime.strptime(header_filed, "%Y%m%d").date()
    except ValueError as error:
        raise SecLegacyDocumentError("SEC submission filing date is invalid") from error
    if (
        document_accession != accession_number
        or header_accession != accession_number
        or document_day != header_day
        or header_cik != expected_cik
        or header_form not in {"S-8", "S-8/A", "S-8 POS"}
        or header_form != filing_form
        or header_form_type != filing_form
        or header_filed_date != filing_date
    ):
        raise SecLegacyDocumentError(
            "SEC submission header differs from its accession metadata"
        )

    public_count = _one_header_value(header, b"PUBLIC DOCUMENT COUNT")
    if not re.fullmatch(r"[1-9][0-9]*", public_count):
        raise SecLegacyDocumentError("SEC public document count is invalid")
    matches = tuple(_DOCUMENT.finditer(raw))
    opening_count = len(re.findall(rb"(?m)^<DOCUMENT>\r?$", raw))
    closing_count = len(re.findall(rb"(?m)^</DOCUMENT>[ \t]*\r?$", raw))
    if (
        len(matches) != int(public_count)
        or opening_count != len(matches)
        or closing_count != len(matches)
    ):
        raise SecLegacyDocumentError(
            "SEC document blocks do not match the declared count"
        )
    filename_tags_present = bool(re.search(rb"(?mi)^<FILENAME>", raw))
    if filename_tags_present != (primary_document is not None):
        raise SecLegacyDocumentError(
            "SEC submission filename identity does not match the selected parser"
        )

    submission_hash = hashlib.sha256(raw).hexdigest()
    locators: list[SecSubmissionDocumentLocator] = []
    sequences: list[int] = []
    filenames: list[str] = []
    for block in matches:
        block_content = block.group(1)
        text_blocks = tuple(_TEXT.finditer(block_content))
        if len(text_blocks) != 1:
            raise SecLegacyDocumentError("SEC document body is missing or ambiguous")
        metadata = block_content[: text_blocks[0].start()]
        fields: dict[str, str] = {}
        for match in _FIELD.finditer(metadata):
            key = match.group(1).decode("ascii")
            try:
                value = match.group(2).decode("ascii").strip()
            except UnicodeDecodeError as error:
                raise SecLegacyDocumentError(
                    "SEC document metadata is not ASCII"
                ) from error
            if key in fields:
                raise SecLegacyDocumentError("SEC document metadata field is repeated")
            fields[key] = value
        sequence_text = fields.get("SEQUENCE")
        document_type = fields.get("TYPE")
        description = fields.get("DESCRIPTION")
        filename = fields.get("FILENAME")
        if (
            sequence_text is None
            or not re.fullmatch(r"[1-9][0-9]*", sequence_text)
            or not document_type
            or not description
            or (primary_document is not None and filename is None)
        ):
            raise SecLegacyDocumentError("SEC document identity or body is incomplete")
        expected_fields = {"TYPE", "SEQUENCE", "DESCRIPTION"}
        if primary_document is not None:
            expected_fields.add("FILENAME")
        if set(fields) != expected_fields:
            raise SecLegacyDocumentError(
                "SEC document has unsupported or missing metadata fields"
            )
        if filename is not None and not re.fullmatch(
            r"[A-Za-z0-9_.-]{1,200}", filename
        ):
            raise SecLegacyDocumentError("SEC document filename is invalid")
        sequence = int(sequence_text)
        sequences.append(sequence)
        if filename is not None:
            filenames.append(filename)
        text_block = text_blocks[0]
        body_start = block.start(1) + text_block.start(1)
        body_end = block.start(1) + text_block.end(1)
        body = raw[body_start:body_end]
        if not body:
            raise SecLegacyDocumentError("SEC document body is empty")
        locator: SecSubmissionDocumentLocator
        if filename is None:
            locator = SecLegacyDocumentLocatorV1(
                accession_number=accession_number,
                sequence=sequence,
                document_type=document_type,
                description=description,
                source_submission_uri=source_uri,
                source_submission_sha256=submission_hash,
                body_byte_start=body_start,
                body_byte_end=body_end,
                body_sha256=hashlib.sha256(body).hexdigest(),
            )
        else:
            locator = SecSubmissionDocumentLocatorV1(
                accession_number=accession_number,
                sequence=sequence,
                document_type=document_type,
                description=description,
                source_submission_uri=source_uri,
                source_submission_sha256=submission_hash,
                body_byte_start=body_start,
                body_byte_end=body_end,
                body_sha256=hashlib.sha256(body).hexdigest(),
                document_filename=filename,
            )
        locators.append(locator)
    if sequences != list(range(1, len(matches) + 1)):
        raise SecLegacyDocumentError(
            "SEC document sequences are missing, duplicate, or unordered"
        )
    if primary_document is not None and (
        len(filenames) != len(set(filenames))
        or filenames.count(primary_document) != 1
        or not isinstance(locators[0], SecSubmissionDocumentLocatorV1)
        or locators[0].document_filename != primary_document
    ):
        raise SecLegacyDocumentError(
            "SEC primary document filename is missing, repeated, or not sequence 1"
        )
    if locators[0].document_type not in {"S-8", "S-8/A", "S-8 POS"}:
        raise SecLegacyDocumentError(
            "sequence 1 is not an SEC registered-plan document"
        )
    return tuple(locators)


def locate_legacy_submission_documents(
    raw: bytes,
    *,
    cik: str,
    accession_number: str,
    filing_form: str,
    filing_date: date,
    source_uri: str,
) -> tuple[SecLegacyDocumentLocatorV1, ...]:
    """Bind filename-free embedded documents to their complete submission."""

    locators = _locate_submission_documents(
        raw,
        cik=cik,
        accession_number=accession_number,
        filing_form=filing_form,
        filing_date=filing_date,
        source_uri=source_uri,
        primary_document=None,
    )
    if any(not isinstance(item, SecLegacyDocumentLocatorV1) for item in locators):
        raise SecLegacyDocumentError("SEC legacy locator protocol changed unexpectedly")
    return tuple(
        item for item in locators if isinstance(item, SecLegacyDocumentLocatorV1)
    )


def locate_named_submission_documents(
    raw: bytes,
    *,
    cik: str,
    accession_number: str,
    filing_form: str,
    filing_date: date,
    source_uri: str,
    primary_document: str,
) -> tuple[SecSubmissionDocumentLocatorV1, ...]:
    """Require every document filename and bind the indexed primary to sequence 1."""

    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", primary_document):
        raise SecLegacyDocumentError("SEC primary document filename is invalid")
    locators = _locate_submission_documents(
        raw,
        cik=cik,
        accession_number=accession_number,
        filing_form=filing_form,
        filing_date=filing_date,
        source_uri=source_uri,
        primary_document=primary_document,
    )
    if any(not isinstance(item, SecSubmissionDocumentLocatorV1) for item in locators):
        raise SecLegacyDocumentError("SEC named locator protocol changed unexpectedly")
    return tuple(
        item for item in locators if isinstance(item, SecSubmissionDocumentLocatorV1)
    )


def extract_legacy_document_body(
    raw: bytes, locator: SecSubmissionDocumentLocator
) -> bytes:
    if hashlib.sha256(
        raw
    ).hexdigest() != locator.source_submission_sha256 or locator.body_byte_end > len(
        raw
    ):
        raise SecLegacyDocumentError(
            "legacy SEC locator differs from its source submission"
        )
    body = raw[locator.body_byte_start : locator.body_byte_end]
    if hashlib.sha256(body).hexdigest() != locator.body_sha256:
        raise SecLegacyDocumentError("legacy SEC document body hash differs")
    return body


def visible_legacy_document_text(body: bytes) -> str:
    """Project supported ASCII SGML formatting tags while refusing unknown markup."""

    if not body.isascii() or any(
        byte < 32 and byte not in {9, 10, 12, 13} for byte in body
    ):
        raise SecLegacyDocumentError(
            "legacy SEC document body has unsupported encoding or controls"
        )
    text = body.decode("ascii")

    def replace_tag(match: re.Match[str]) -> str:
        name = match.group(2).upper()
        attributes = match.group(3).strip()
        if name not in _SUPPORTED_VISIBLE_TAGS or attributes:
            raise SecLegacyDocumentError(
                "legacy SEC document contains unsupported markup"
            )
        return " "

    text = _VISIBLE_SGML_TAG.sub(replace_tag, text)
    text = html.unescape(text.replace("\f", " "))
    if "<" in text or ">" in text:
        raise SecLegacyDocumentError(
            "legacy SEC document contains unrecognized angle-bracket syntax"
        )
    return " ".join(text.split())


def visible_legacy_submission_text(
    raw: bytes, locators: tuple[SecSubmissionDocumentLocator, ...]
) -> str:
    """Recheck every byte locator and join each embedded filing document once."""

    return " ".join(
        item.text for item in project_legacy_submission_documents(raw, locators)
    )


def project_legacy_submission_documents(
    raw: bytes, locators: tuple[SecSubmissionDocumentLocator, ...]
) -> tuple[LegacyVisibleDocumentV1, ...]:
    """Project each exact document and retain joined-text to component offsets."""

    if not locators:
        raise SecLegacyDocumentError("legacy SEC submission requires document locators")
    documents: list[LegacyVisibleDocumentV1] = []
    cursor = 0
    for locator in locators:
        text = visible_legacy_document_text(extract_legacy_document_body(raw, locator))
        if not text:
            continue
        joined_start = cursor
        joined_end = joined_start + len(text)
        documents.append(
            LegacyVisibleDocumentV1(
                locator=locator,
                text=text,
                joined_start=joined_start,
                joined_end=joined_end,
            )
        )
        cursor = joined_end + 1
    return tuple(documents)
