"""Read exact captured local or SEC XBRL archive-member bytes."""

from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path
from zipfile import ZipFile, is_zipfile


def _normalized_archive_member(archive: ZipFile, member_name: str) -> str | None:
    normalized_name = member_name.replace("\\", "/")
    matches = tuple(
        name
        for name in archive.namelist()
        if name.replace("\\", "/") == normalized_name
    )
    if len(matches) > 1:
        raise ValueError(f"XBRL archive member is ambiguous: {member_name}")
    return matches[0] if matches else None


def _read_archive_member(archive_bytes: bytes, member_name: str) -> bytes:
    segments = member_name.replace("\\", "/").split("/")
    with ZipFile(io.BytesIO(archive_bytes)) as archive:
        for index in range(1, len(segments)):
            prefix = "/".join(segments[:index])
            archive_member = _normalized_archive_member(archive, prefix)
            if archive_member is None:
                continue
            embedded_bytes = archive.read(archive_member)
            if is_zipfile(io.BytesIO(embedded_bytes)):
                return _read_archive_member(embedded_bytes, "/".join(segments[index:]))
            break

        archive_member = _normalized_archive_member(archive, "/".join(segments))
        if archive_member is None:
            raise FileNotFoundError(member_name)
        return archive.read(archive_member)


def read_document_bytes(filename: str) -> bytes:
    path = Path(filename)
    if path.is_file():
        return path.read_bytes()

    normalized = filename.replace("\\", "/")
    archive_path = None
    member_name = ""
    for marker in re.finditer(r"\.zip/", normalized, flags=re.IGNORECASE):
        candidate_path = Path(normalized[: marker.start() + len(".zip")])
        if candidate_path.is_file():
            archive_path = candidate_path
            member_name = normalized[marker.end() :]
            break
    if archive_path is None:
        raise FileNotFoundError(filename)

    try:
        return _read_archive_member(archive_path.read_bytes(), member_name)
    except FileNotFoundError as error:
        raise FileNotFoundError(filename) from error


def document_content_hash(filename: str) -> str:
    return hashlib.sha256(read_document_bytes(filename)).hexdigest()
