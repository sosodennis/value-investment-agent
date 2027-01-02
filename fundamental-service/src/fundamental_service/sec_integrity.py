"""Accession-bound SEC byte integrity and narrowly approved normalization."""

from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import io
import json
import posixpath
import re
import stat
from dataclasses import dataclass
from typing import Literal, Protocol
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile, ZipInfo

from .contracts import RemovedByteRangeV1
from .inline_xbrl import InlineDocumentSetError, submission_html_documents
from .sec_html_representation_registry import (
    REGISTERED_HTML_BLOCK_POLICY,
    registered_html_block_representation,
)
from .serialization import sha256_digest
from .source_errors import SnapshotError


class FilingIntegritySource(Protocol):
    """Byte evidence consumed by the policy; HTTP authority is checked separately."""

    @property
    def uri(self) -> str: ...

    @property
    def content(self) -> bytes: ...

    @property
    def accession_number(self) -> str | None: ...

    @property
    def response_headers(self) -> tuple[tuple[str, str], ...]: ...


_EDGE_SCRIPT_AT_END = re.compile(
    rb'(?P<script><script type="text/javascript"\s+'
    rb'src="/[A-Za-z0-9/_-]+"></script>)'
    rb"(?P<closing></body>(?:\n</html>|</html>)\n?)$"
)
_NORMALIZATION_POLICY_ID = "sec-edgar-akamai-trailing-script-v2"
_NORMALIZATION_RULE = (
    "remove one terminal SEC edge script from an accession-matched primary "
    "document only when archive index size, Akamai response metadata, and "
    "the exact archive member independently prove the representation delta"
)
_SCRIPT_ONLY_POLICY_ID = "sec-edgar-akamai-script-only-v1"
_SCRIPT_ONLY_RULE = (
    "remove one terminal SEC edge script only when the accession index size, "
    "Akamai response metadata and exact ZIP member prove that every remaining "
    "byte, including the original terminal LF, is unchanged"
)
_HTML_TAG_PADDING_POLICY_ID = "sec-edgar-html-tag-line-padding-v1"
_HTML_TAG_PADDING_RULE = (
    "reconstruct the unchanged accession-matched HTML archive member only when "
    "removing ASCII SP/TAB before LF on blank or tag-ending lines, appending "
    "one terminal LF and the exact terminal Akamai script reproduces every "
    "direct-response byte; the SEC index corroborates the script-free size"
)
_HTML_TAG_NBSP_PADDING_POLICY_ID = "sec-edgar-html-tag-line-padding-nbsp-v1"
_HTML_TAG_NBSP_PADDING_RULE = (
    "reconstruct the unchanged accession-matched HTML archive member only when "
    "removing ASCII SP/TAB before LF on blank, tag-ending or exact &#160; "
    "layout-reference suffixes following a tag, appending one terminal LF and "
    "the exact terminal Akamai script reproduces every direct-response byte; "
    "preserve the character references and corroborate the script-free size "
    "with the SEC index"
)
_HTML_TAG_NBSP_SUFFIX = re.compile(rb">(?:[ \t]*&#160;)+$")
_HTML_SUBMISSION_PADDING_POLICY_ID = "sec-edgar-submission-html-line-padding-v1"
_HTML_SUBMISSION_PADDING_RULE = (
    "use the unchanged accession-matched ZIP HTML only when removing every "
    "ASCII SP/TAB suffix before LF and appending one terminal LF reproduces "
    "both the complete submission document and the indexed direct response "
    "after its exact terminal Akamai script is removed; retain the submission "
    "hash and every archive padding offset and hash as independent byte proof"
)
_HTML_CRLF_POLICY_ID = "sec-edgar-submission-html-crlf-v1"
_HTML_CRLF_RULE = (
    "use the unchanged accession-matched ZIP HTML only when replacing every "
    "CRLF with LF reproduces both the complete submission document and the "
    "indexed direct response after its unique terminal Akamai script is removed; "
    "retain all source hashes and the archive CRLF count"
)
_HTML_INTERTAG_LF_RULE = (
    "use the unchanged ZIP HTML for the exact registered issuer, accession and "
    "primary document only when its bound archive, index, complete submission "
    "and scriptless direct hashes reproduce the registered CRLF and block LF "
    "offsets; the pinned schema and context proof establishes this retained "
    "HTML block display representation, not lexical textblock equality or a "
    "generic whitespace rule; preserve every original byte and string, bind the "
    "proof digest and require the registered validation profile and taxonomy cache"
)
_MAX_STAGED_GRAPHICS_BYTES = 32 * 1024 * 1024
_XML_LINE_END_POLICY_ID = "sec-edgar-xbrl-xml10-line-ends-v1"
_XML_LINE_END_RULE = (
    "reconstruct the original archive XML 1.0 XBRL instance from its direct LF "
    "representation only when replacing archive CRLF pairs with LF reproduces "
    "the exact direct response and its indexed size; insert CR bytes only; "
    "preserve all original bytes and validate the reconstructed archive instance"
)
_XML_FINAL_LF_POLICY_ID = "sec-edgar-xbrl-xml10-terminal-lf-v1"
_XML_FINAL_LF_RULE = (
    "remove exactly one direct-response terminal LF after an XML 1.0 XBRL "
    "closing element only when the SEC index confirms the full direct size "
    "and the remaining bytes equal the accession-matched ZIP member exactly; "
    "preserve both representations and validate the unchanged archive instance"
)
_XML_COMBINED_LF_POLICY_ID = "sec-edgar-xbrl-xml10-line-ends-terminal-lf-v1"
_XML_COMBINED_LF_RULE = (
    "reconstruct the unchanged accession-matched archive XML 1.0 XBRL instance "
    "only when replacing its CRLF pairs with LF and appending exactly one LF "
    "after its closing root reproduces every indexed direct-response byte; "
    "retain both representations, the removed LF offset and inserted CR count"
)


def _is_xml10_xbrl(content: bytes) -> bool:
    if not re.match(rb"<\?xml\s+version\s*=\s*(['\"])1\.0\1(?:\s|\?>)", content):
        return False
    if b"<!DOCTYPE" in content:
        return False
    try:
        root = next(ElementTree.iterparse(io.BytesIO(content), events=("start",)))[1]
    except (ElementTree.ParseError, StopIteration):
        return False
    return root.tag == "{http://www.xbrl.org/2003/instance}xbrl"


class _ImageSourceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.sources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._capture(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._capture(tag, attrs)

    def _capture(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "img":
            return
        source = next((value for name, value in attrs if name.lower() == "src"), None)
        if source:
            self.sources.append(source)


def extract_referenced_graphics(
    *,
    html_content: bytes,
    archive_content: bytes,
    primary_document: str,
    max_total_bytes: int = _MAX_STAGED_GRAPHICS_BYTES,
) -> tuple[tuple[str, bytes], ...]:
    """Read local image references from the accession-matched SEC archive.

    External and unresolved references are left for Arelle's EFM validation to
    reject. Archive paths are never written directly from untrusted HTML.
    """
    parser = _ImageSourceParser()
    parser.feed(html_content.decode("utf-8", errors="replace"))
    parser.close()

    requested_paths: set[str] = set()
    for source in parser.sources:
        parsed = urlsplit(source)
        if (
            parsed.scheme
            or parsed.netloc
            or parsed.path.startswith("/")
            or "\\" in parsed.path
        ):
            continue
        decoded_path = unquote(parsed.path)
        if (
            not decoded_path
            or decoded_path.startswith("/")
            or "\x00" in decoded_path
            or "\\" in decoded_path
        ):
            continue
        archive_path = posixpath.normpath(
            posixpath.join(posixpath.dirname(primary_document), decoded_path)
        )
        if archive_path in {"", ".", ".."} or archive_path.startswith("../"):
            continue
        requested_paths.add(archive_path)

    if not requested_paths:
        return ()

    try:
        with ZipFile(io.BytesIO(archive_content)) as package:
            info_by_name: dict[str, list[ZipInfo]] = {}
            for info in package.infolist():
                if info.filename in requested_paths:
                    info_by_name.setdefault(info.filename, []).append(info)
            resources: list[tuple[str, bytes]] = []
            total_bytes = 0
            for archive_path in sorted(requested_paths):
                matches = info_by_name.get(archive_path, [])
                if not matches:
                    continue
                if len(matches) != 1:
                    raise SnapshotError(
                        "SOURCE_ARCHIVE_RESOURCE_AMBIGUOUS",
                        "SEC archive contains duplicate referenced image paths",
                    )
                info = matches[0]
                file_type = stat.S_IFMT(info.external_attr >> 16)
                if info.is_dir() or file_type not in {0, stat.S_IFREG}:
                    raise SnapshotError(
                        "SOURCE_ARCHIVE_RESOURCE_INVALID",
                        "SEC archive referenced image is not a regular file",
                    )
                total_bytes += info.file_size
                if total_bytes > max_total_bytes:
                    raise SnapshotError(
                        "SOURCE_ARCHIVE_RESOURCE_LIMIT",
                        "referenced SEC images exceed the offline staging limit",
                    )
                resources.append((archive_path, package.read(info)))
            return tuple(resources)
    except (BadZipFile, OSError) as error:
        raise SnapshotError(
            "SOURCE_ARCHIVE_INVALID", "SEC XBRL archive is invalid"
        ) from error


@dataclass(frozen=True)
class SecIntegrityAssessment:
    relation: Literal["exact", "normalized"]
    normalized_content: bytes
    declared_primary_size: int
    archive_member_name: str
    archive_member: bytes
    raw_content_hash: str
    archive_index_hash: str
    archive_hash: str
    archive_member_hash: str
    normalized_content_hash: str
    removed_ranges: tuple[RemovedByteRangeV1, ...]
    normalization_policy_id: str | None
    normalization_rule_signature: str | None
    normalization_reason: str | None
    submission_content_hash: str | None = None


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _submission_html_hash(
    *,
    raw_response: FilingIntegritySource,
    archive_index: FilingIntegritySource,
    member_name: str,
    content: bytes,
    submission_source: FilingIntegritySource | None,
) -> str | None:
    accession = raw_response.accession_number
    if (
        submission_source is None
        or not accession
        or re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession) is None
        or submission_source.accession_number != accession
        or submission_source.uri
        != archive_index.uri.rsplit("/", 1)[0] + f"/{accession}.txt"
        or not re.match(
            rb"<SEC-DOCUMENT>" + re.escape(accession.encode()) + rb"\.txt[\s:]",
            submission_source.content,
        )
    ):
        return None
    try:
        documents = dict(submission_html_documents(submission_source.content))
    except InlineDocumentSetError:
        return None
    if documents.get(member_name) != content:
        return None
    return _digest(submission_source.content)


def require_registered_html_resource_scope(
    *,
    normalization_policy_id: str | None,
    archive_member_hash: str,
    validation_profile_digest: str,
    taxonomy_cache_hash: str | None,
) -> None:
    if normalization_policy_id != REGISTERED_HTML_BLOCK_POLICY:
        return
    registered = registered_html_block_representation(archive_member_hash)
    if (
        registered is None
        or validation_profile_digest != registered.validation_profile_digest
        or taxonomy_cache_hash != registered.taxonomy_cache_hash
    ):
        raise SnapshotError(
            "SOURCE_HTML_REPRESENTATION_RESOURCE_SCOPE_MISMATCH",
            "registered HTML representation requires its exact validation resources",
        )


def _html_line_representation(
    *,
    raw_response: FilingIntegritySource,
    archive_index: FilingIntegritySource,
    archive: FilingIntegritySource,
    member_name: str,
    member: bytes,
    declared_size: int,
    submission_source: FilingIntegritySource | None,
) -> SecIntegrityAssessment | None:
    raw = raw_response.content
    if (
        not raw_response.uri.endswith((".htm", ".html"))
        or raw_response.uri != archive_index.uri.rsplit("/", 1)[0] + "/" + member_name
        or dict(raw_response.response_headers).get("x-akamai-transformed") != "0 - 0 -"
        or b"\r\n" not in member
        or b"\r" in member.replace(b"\r\n", b"")
        or b"\r" in raw
    ):
        return None
    match = _EDGE_SCRIPT_AT_END.search(raw)
    if match is None or raw.count(match.group("script")) != 1:
        return None
    script_start, script_end = match.span("script")
    direct = raw[:script_start] + raw[script_end:]
    if len(direct) != declared_size or not direct.endswith(
        (b"</body></html>\n", b"</body>\n</html>\n")
    ):
        return None
    submission_hash = _submission_html_hash(
        raw_response=raw_response,
        archive_index=archive_index,
        member_name=member_name,
        content=direct,
        submission_source=submission_source,
    )
    if submission_hash is None:
        return None
    line_ended_member = member.replace(b"\r\n", b"\n")
    registered = None
    removed: tuple[int, ...] = ()
    if line_ended_member != direct:
        registered = registered_html_block_representation(_digest(member))
        if registered is None:
            raise SnapshotError(
                "SOURCE_HTML_REPRESENTATION_UNREGISTERED",
                "HTML LF differences require an exact retained source registration",
            )
        base_uri = (
            "https://www.sec.gov/Archives/edgar/data/"
            f"{int(registered.issuer_id)}/{registered.accession_number.replace('-', '')}"
        )
        if (
            raw_response.accession_number != registered.accession_number
            or member_name != registered.primary_document
            or raw_response.uri != base_uri + "/" + registered.primary_document
            or archive_index.uri != base_uri + "/index.json"
            or archive.uri != base_uri + f"/{registered.accession_number}-xbrl.zip"
            or _digest(archive_index.content) != registered.archive_index_hash
            or _digest(archive.content) != registered.archive_hash
            or _digest(direct) != registered.scriptless_primary_hash
            or submission_hash != registered.submission_hash
            or member.count(b"\r\n") != registered.archive_crlf_count
        ):
            raise SnapshotError(
                "SOURCE_HTML_REPRESENTATION_PROOF_MISMATCH",
                "HTML source bytes differ from the registered representation proof",
            )
        removed = registered.deleted_lf_offsets
        chunks = []
        position = 0
        for offset in removed:
            if line_ended_member[offset - 1 : offset + 2] != b">\n<":
                raise SnapshotError(
                    "SOURCE_HTML_REPRESENTATION_PROOF_MISMATCH",
                    "registered HTML block LF offsets do not match the original",
                )
            chunks.append(line_ended_member[position:offset])
            position = offset + 1
        chunks.append(line_ended_member[position:])
        if b"".join(chunks) != direct:
            raise SnapshotError(
                "SOURCE_HTML_REPRESENTATION_PROOF_MISMATCH",
                "registered HTML block LF reconstruction differs from source bytes",
            )
    policy_id, rule = (
        (REGISTERED_HTML_BLOCK_POLICY, _HTML_INTERTAG_LF_RULE)
        if registered is not None
        else (_HTML_CRLF_POLICY_ID, _HTML_CRLF_RULE)
    )
    raw_hash = _digest(raw)
    index_hash = _digest(archive_index.content)
    archive_hash = _digest(archive.content)
    member_hash = _digest(member)
    return SecIntegrityAssessment(
        relation="normalized",
        normalized_content=member,
        declared_primary_size=declared_size,
        archive_member_name=member_name,
        archive_member=member,
        raw_content_hash=raw_hash,
        archive_index_hash=index_hash,
        archive_hash=archive_hash,
        archive_member_hash=member_hash,
        normalized_content_hash=member_hash,
        removed_ranges=(
            RemovedByteRangeV1(
                start=script_start,
                end=script_end,
                content_hash=_digest(match.group("script")),
            ),
        ),
        normalization_policy_id=policy_id,
        normalization_rule_signature=sha256_digest(
            {
                "policy_id": policy_id,
                "rule": rule,
                "accession": raw_response.accession_number,
                "primary_document": member_name,
                "declared_size": declared_size,
                "required_header": ("x-akamai-transformed", "0 - 0 -"),
                "script_shape": _EDGE_SCRIPT_AT_END.pattern.decode("ascii"),
                "raw_content_hash": raw_hash,
                "archive_index_hash": index_hash,
                "archive_hash": archive_hash,
                "archive_member_hash": member_hash,
                "submission_content_hash": submission_hash,
                "archive_crlf_count": member.count(b"\r\n"),
                "lf_member_deleted_intertag_lf_offsets": removed,
                **(
                    {
                        "issuer_id": registered.issuer_id,
                        "registration_proof_digest": registered.proof_digest,
                        "validation_profile_digest": registered.validation_profile_digest,
                        "taxonomy_cache_hash": registered.taxonomy_cache_hash,
                    }
                    if registered is not None
                    else {}
                ),
            }
        ),
        normalization_reason=rule,
        submission_content_hash=submission_hash,
    )


def _html_tag_line_padding(
    *,
    raw_response: FilingIntegritySource,
    archive_index: FilingIntegritySource,
    archive: FilingIntegritySource,
    member_name: str,
    member: bytes,
    declared_size: int,
    submission_source: FilingIntegritySource | None,
) -> SecIntegrityAssessment | None:
    raw = raw_response.content
    if (
        not raw_response.uri.endswith((".htm", ".html"))
        or dict(raw_response.response_headers).get("x-akamai-transformed") != "0 - 0 -"
        or b"\r" in member
        or not member.endswith((b"</body></html>", b"</body>\n</html>"))
    ):
        return None
    match = _EDGE_SCRIPT_AT_END.search(raw)
    if match is None:
        return None
    script_start, script_end = match.span("script")
    without_script = raw[:script_start] + raw[script_end:]
    if len(without_script) != declared_size:
        return None

    chunks = []
    padding_ranges = []
    position = 0
    has_nbsp_suffix = False
    needs_submission = False
    for padding in re.finditer(rb"[ \t]+(?=\n)", member):
        start, end = padding.span()
        line_start = member.rfind(b"\n", 0, start) + 1
        prefix = member[line_start:start]
        if prefix and not prefix.endswith(b">"):
            if _HTML_TAG_NBSP_SUFFIX.search(prefix) is None:
                needs_submission = True
            else:
                has_nbsp_suffix = True
        chunks.append(member[position:start])
        padding_ranges.append((start, end, _digest(padding.group())))
        position = end
    if not padding_ranges:
        return None
    chunks.append(member[position:])
    if b"".join(chunks) + b"\n" != without_script:
        return None

    submission_hash = None
    if needs_submission:
        submission_hash = _submission_html_hash(
            raw_response=raw_response,
            archive_index=archive_index,
            member_name=member_name,
            content=without_script,
            submission_source=submission_source,
        )
        if submission_hash is None:
            return None

    raw_hash = _digest(raw)
    index_hash = _digest(archive_index.content)
    archive_hash = _digest(archive.content)
    member_hash = _digest(member)
    policy_id, rule = (
        (_HTML_SUBMISSION_PADDING_POLICY_ID, _HTML_SUBMISSION_PADDING_RULE)
        if needs_submission
        else (_HTML_TAG_NBSP_PADDING_POLICY_ID, _HTML_TAG_NBSP_PADDING_RULE)
        if has_nbsp_suffix
        else (_HTML_TAG_PADDING_POLICY_ID, _HTML_TAG_PADDING_RULE)
    )
    rule_payload = {
        "policy_id": policy_id,
        "rule": rule,
        "accession": raw_response.accession_number,
        "primary_document": raw_response.uri.rsplit("/", 1)[-1],
        "declared_size": declared_size,
        "required_header": ("x-akamai-transformed", "0 - 0 -"),
        "script_shape": _EDGE_SCRIPT_AT_END.pattern.decode("ascii"),
        "raw_content_hash": raw_hash,
        "archive_index_hash": index_hash,
        "archive_hash": archive_hash,
        "archive_member_hash": member_hash,
        "archive_padding_ranges": padding_ranges,
    }
    if has_nbsp_suffix:
        rule_payload["permitted_nbsp_suffix"] = _HTML_TAG_NBSP_SUFFIX.pattern.decode(
            "ascii"
        )
    if submission_hash is not None:
        rule_payload["submission_content_hash"] = submission_hash
    return SecIntegrityAssessment(
        relation="normalized",
        normalized_content=member,
        declared_primary_size=declared_size,
        archive_member_name=member_name,
        archive_member=member,
        raw_content_hash=raw_hash,
        archive_index_hash=index_hash,
        archive_hash=archive_hash,
        archive_member_hash=member_hash,
        normalized_content_hash=member_hash,
        removed_ranges=(
            RemovedByteRangeV1(
                start=script_start,
                end=script_end,
                content_hash=_digest(match.group("script")),
            ),
            RemovedByteRangeV1(
                start=len(raw) - 1, end=len(raw), content_hash=_digest(b"\n")
            ),
        ),
        normalization_policy_id=policy_id,
        normalization_rule_signature=sha256_digest(rule_payload),
        normalization_reason=rule,
        submission_content_hash=submission_hash,
    )


def assess_filing_response(
    *,
    raw_response: FilingIntegritySource,
    archive_index: FilingIntegritySource,
    archive: FilingIntegritySource,
    submission_source: FilingIntegritySource | None = None,
) -> SecIntegrityAssessment:
    """Match raw response, SEC archive index, and XBRL ZIP member.

    Versioned rules cover a terminal Akamai script/final LF and the exact
    XML 1.0 CRLF/LF, terminal LF and their exact combined representation
    differences. They reconstruct the original accession-matched archive bytes.
    HTML tag-line padding and submission-proven line representations have
    separate exact archive reconstruction rules.
    Every other mismatch blocks.
    """
    try:
        index_data = json.loads(archive_index.content)
        entries = index_data["directory"]["item"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise SnapshotError(
            "SOURCE_ARCHIVE_INDEX_INVALID", "SEC filing index is invalid"
        ) from error
    if not isinstance(entries, list):
        raise SnapshotError(
            "SOURCE_ARCHIVE_INDEX_INVALID", "SEC filing index has no item list"
        )
    expected_accession = raw_response.accession_number
    if (
        not expected_accession
        or archive_index.accession_number != expected_accession
        or archive.accession_number != expected_accession
        or archive_index.uri.rsplit("/", 1)[0] != archive.uri.rsplit("/", 1)[0]
    ):
        raise SnapshotError(
            "SOURCE_ARCHIVE_ACCESSION_MISMATCH",
            "SEC index and archive must belong to the same filing accession",
        )
    primary_name = raw_response.uri.rsplit("/", 1)[-1]
    matches = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("name") == primary_name
    ]
    if len(matches) != 1:
        raise SnapshotError(
            "SOURCE_ARCHIVE_INDEX_MISMATCH",
            "SEC index does not uniquely identify the primary document",
        )
    entry = matches[0]
    declared = entry.get("size")
    if not isinstance(declared, str) or not declared.isdecimal():
        raise SnapshotError(
            "SOURCE_ARCHIVE_SIZE_MISSING",
            "SEC index does not declare the primary document size",
        )
    declared_size = int(declared)
    archive_name = f"{expected_accession}-xbrl.zip"
    archive_entries = [
        item
        for item in entries
        if isinstance(item, dict) and item.get("name") == archive_name
    ]
    if len(archive_entries) != 1 or archive_entries[0].get("size") != str(
        len(archive.content)
    ):
        raise SnapshotError(
            "SOURCE_ARCHIVE_SIZE_MISMATCH",
            "SEC index archive entry does not match received ZIP bytes",
        )
    try:
        with ZipFile(io.BytesIO(archive.content)) as package:
            member_names = [
                name
                for name in package.namelist()
                if name.rsplit("/", 1)[-1] == primary_name
            ]
            if len(member_names) != 1:
                raise SnapshotError(
                    "SOURCE_ARCHIVE_MEMBER_MISMATCH",
                    "accession XBRL ZIP does not uniquely contain the primary document",
                )
            member_name = member_names[0]
            member = package.read(member_name)
    except (BadZipFile, OSError) as error:
        raise SnapshotError(
            "SOURCE_ARCHIVE_INVALID", "SEC XBRL archive is invalid"
        ) from error

    raw = raw_response.content
    raw_hash = _digest(raw)
    archive_hash = _digest(archive.content)
    member_hash = _digest(member)
    index_hash = _digest(archive_index.content)
    if (
        primary_name.endswith(".xml")
        and len(raw) == declared_size
        and raw == member + b"\n"
        and re.search(rb"</(?:[A-Za-z_][A-Za-z0-9_.-]*:)?xbrl>$", member)
        and _is_xml10_xbrl(member)
    ):
        return SecIntegrityAssessment(
            relation="normalized",
            normalized_content=member,
            declared_primary_size=declared_size,
            archive_member_name=member_name,
            archive_member=member,
            raw_content_hash=raw_hash,
            archive_index_hash=index_hash,
            archive_hash=archive_hash,
            archive_member_hash=member_hash,
            normalized_content_hash=member_hash,
            removed_ranges=(
                RemovedByteRangeV1(
                    start=len(member), end=len(raw), content_hash=_digest(b"\n")
                ),
            ),
            normalization_policy_id=_XML_FINAL_LF_POLICY_ID,
            normalization_rule_signature=sha256_digest(
                {
                    "policy_id": _XML_FINAL_LF_POLICY_ID,
                    "rule": _XML_FINAL_LF_RULE,
                    "accession": expected_accession,
                    "primary_document": primary_name,
                    "declared_size": declared_size,
                    "raw_content_hash": raw_hash,
                    "archive_index_hash": index_hash,
                    "archive_hash": archive_hash,
                    "archive_member_hash": member_hash,
                    "removed_lf_offset": len(member),
                }
            ),
            normalization_reason=_XML_FINAL_LF_RULE,
        )
    line_ended_member = member.replace(b"\r\n", b"\n")
    combined_lf = (
        raw == line_ended_member + b"\n"
        and re.search(rb"</(?:[A-Za-z_][A-Za-z0-9_.-]*:)?xbrl>$", member) is not None
    )
    if (
        primary_name.endswith(".xml")
        and len(raw) == declared_size
        and b"\r\n" in member
        and b"\r" not in raw
        and (raw == line_ended_member or combined_lf)
        and _is_xml10_xbrl(raw)
    ):
        policy_id = (
            _XML_COMBINED_LF_POLICY_ID if combined_lf else _XML_LINE_END_POLICY_ID
        )
        rule = _XML_COMBINED_LF_RULE if combined_lf else _XML_LINE_END_RULE
        return SecIntegrityAssessment(
            relation="normalized",
            normalized_content=member,
            declared_primary_size=declared_size,
            archive_member_name=member_name,
            archive_member=member,
            raw_content_hash=raw_hash,
            archive_index_hash=index_hash,
            archive_hash=archive_hash,
            archive_member_hash=member_hash,
            normalized_content_hash=member_hash,
            removed_ranges=(
                (
                    RemovedByteRangeV1(
                        start=len(raw) - 1,
                        end=len(raw),
                        content_hash=_digest(b"\n"),
                    ),
                )
                if combined_lf
                else ()
            ),
            normalization_policy_id=policy_id,
            normalization_rule_signature=sha256_digest(
                {
                    "policy_id": policy_id,
                    "rule": rule,
                    "accession": expected_accession,
                    "primary_document": primary_name,
                    "declared_size": declared_size,
                    "raw_content_hash": raw_hash,
                    "archive_index_hash": index_hash,
                    "archive_hash": archive_hash,
                    "archive_member_hash": member_hash,
                    "inserted_cr_count": member.count(b"\r\n"),
                    **({"removed_lf_offset": len(raw) - 1} if combined_lf else {}),
                }
            ),
            normalization_reason=rule,
        )
    html_representation = _html_line_representation(
        raw_response=raw_response,
        archive_index=archive_index,
        archive=archive,
        member_name=member_name,
        member=member,
        declared_size=declared_size,
        submission_source=submission_source,
    )
    if html_representation is not None:
        return html_representation
    html_padding = _html_tag_line_padding(
        raw_response=raw_response,
        archive_index=archive_index,
        archive=archive,
        member_name=member_name,
        member=member,
        declared_size=declared_size,
        submission_source=submission_source,
    )
    if html_padding is not None:
        return html_padding
    if len(member) > declared_size or declared_size - len(member) > 1:
        raise SnapshotError(
            "SOURCE_ARCHIVE_SIZE_MISMATCH",
            "SEC index size and archive member size are inconsistent",
        )
    if raw == member:
        if len(raw) != declared_size:
            raise SnapshotError(
                "SOURCE_INTEGRITY_MISMATCH",
                "exact direct response does not match SEC index size",
            )
        return SecIntegrityAssessment(
            relation="exact",
            normalized_content=raw,
            declared_primary_size=declared_size,
            archive_member_name=member_name,
            archive_member=member,
            raw_content_hash=raw_hash,
            archive_index_hash=index_hash,
            archive_hash=archive_hash,
            archive_member_hash=member_hash,
            normalized_content_hash=raw_hash,
            removed_ranges=(),
            normalization_policy_id=None,
            normalization_rule_signature=None,
            normalization_reason=None,
        )

    headers = dict(raw_response.response_headers)
    if headers.get("x-akamai-transformed") != "0 - 0 -":
        raise SnapshotError(
            "SOURCE_INTEGRITY_MISMATCH",
            "SEC direct response differs without the expected Akamai metadata",
        )
    match = _EDGE_SCRIPT_AT_END.search(raw)
    if match is None or _EDGE_SCRIPT_AT_END.search(raw, match.start() + 1) is not None:
        raise SnapshotError(
            "SOURCE_INTEGRITY_MISMATCH",
            "SEC direct response does not match the approved terminal script shape",
        )
    script = match.group("script")
    script_start, script_end = match.span("script")
    without_script = raw[:script_start] + raw[script_end:]
    if len(without_script) != declared_size or not without_script.endswith(
        (b"</body></html>\n", b"</body>\n</html>\n")
    ):
        raise SnapshotError(
            "SOURCE_INTEGRITY_MISMATCH",
            "SEC index size does not corroborate the exact script removal",
        )
    policy_id = _NORMALIZATION_POLICY_ID
    rule = _NORMALIZATION_RULE
    normalized = without_script
    removed_ranges: tuple[RemovedByteRangeV1, ...] = (
        RemovedByteRangeV1(
            start=script_start,
            end=script_end,
            content_hash=_digest(script),
        ),
    )
    if without_script == member:
        policy_id = _SCRIPT_ONLY_POLICY_ID
        rule = _SCRIPT_ONLY_RULE
    else:
        normalized = without_script[:-1]
        removed_ranges = (
            *removed_ranges,
            RemovedByteRangeV1(
                start=len(raw) - 1,
                end=len(raw),
                content_hash=_digest(b"\n"),
            ),
        )
    if normalized != member:
        raise SnapshotError(
            "SOURCE_INTEGRITY_MISMATCH",
            "approved SEC response normalization does not reproduce archive bytes",
        )
    rule_payload = {
        "policy_id": policy_id,
        "rule": rule,
        "script_shape": _EDGE_SCRIPT_AT_END.pattern.decode("ascii"),
        "accession": raw_response.accession_number,
        "primary_document": primary_name,
        "required_header": ("x-akamai-transformed", "0 - 0 -"),
        "declared_size": declared_size,
        "archive_member_hash": member_hash,
    }
    if policy_id == _SCRIPT_ONLY_POLICY_ID:
        rule_payload.update(
            raw_content_hash=raw_hash,
            archive_index_hash=index_hash,
            archive_hash=archive_hash,
            removed_script_start=script_start,
            removed_script_end=script_end,
            removed_script_hash=_digest(script),
        )
    return SecIntegrityAssessment(
        relation="normalized",
        normalized_content=normalized,
        declared_primary_size=declared_size,
        archive_member_name=member_name,
        archive_member=member,
        raw_content_hash=raw_hash,
        archive_index_hash=index_hash,
        archive_hash=archive_hash,
        archive_member_hash=member_hash,
        normalized_content_hash=_digest(normalized),
        removed_ranges=removed_ranges,
        normalization_policy_id=policy_id,
        normalization_rule_signature=sha256_digest(rule_payload),
        normalization_reason=rule,
    )
