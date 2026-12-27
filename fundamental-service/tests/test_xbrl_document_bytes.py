import hashlib
from zipfile import ZipFile

import pytest

from fundamental_service.xbrl_document_bytes import (
    document_content_hash,
    read_document_bytes,
)


def test_read_document_bytes_returns_exact_archive_member(tmp_path):
    archive_path = tmp_path / "cvr-xbrl.zip"
    member = "cvr-20221231_pre.xml"
    content = b"<link:linkbase xmlns:link='http://www.xbrl.org/2003/linkbase'/>"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr(member, content)

    member_reference = f"{archive_path}/{member}"

    assert read_document_bytes(member_reference) == content
    assert (
        document_content_hash(member_reference) == hashlib.sha256(content).hexdigest()
    )


def test_read_document_bytes_preserves_local_file_behavior(tmp_path):
    file_path = tmp_path / "cvr-20221231_pre.xml"
    content = b"<link:linkbase xmlns:link='http://www.xbrl.org/2003/linkbase'/>"
    file_path.write_bytes(content)

    assert read_document_bytes(str(file_path)) == content


def test_read_document_bytes_refuses_a_missing_archive_member(tmp_path):
    archive_path = tmp_path / "cvr-xbrl.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("present.xml", b"<root/>")

    with pytest.raises(FileNotFoundError):
        read_document_bytes(f"{archive_path}/missing.xml")


def test_read_document_bytes_refuses_duplicate_archive_members(tmp_path):
    archive_path = tmp_path / "cvr-xbrl.zip"
    with pytest.warns(UserWarning, match="Duplicate name"):
        with ZipFile(archive_path, "w") as archive:
            archive.writestr("duplicate.xml", b"<first/>")
            archive.writestr("duplicate.xml", b"<second/>")

    with pytest.raises(ValueError, match="ambiguous"):
        read_document_bytes(f"{archive_path}/duplicate.xml")


def test_read_document_bytes_uses_the_outer_archive_when_member_name_has_zip(tmp_path):
    inner_archive_path = tmp_path / "nested.zip"
    content = b"<root/>"
    with ZipFile(inner_archive_path, "w") as inner_archive:
        inner_archive.writestr("member.xml", content)

    archive_path = tmp_path / "outer.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.write(inner_archive_path, "nested.zip")

    assert read_document_bytes(f"{archive_path}/nested.zip/member.xml") == content


def test_read_document_bytes_matches_backslash_separated_archive_members(tmp_path):
    archive_path = tmp_path / "windows.zip"
    content = b"<root/>"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("folder\\member.xml", content)

    assert read_document_bytes(f"{archive_path}/folder/member.xml") == content


def test_read_document_bytes_refuses_separator_normalization_collisions(tmp_path):
    archive_path = tmp_path / "ambiguous.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("folder\\member.xml", b"<first/>")
        archive.writestr("folder/member.xml", b"<second/>")

    with pytest.raises(ValueError, match="ambiguous"):
        read_document_bytes(f"{archive_path}/folder/member.xml")
