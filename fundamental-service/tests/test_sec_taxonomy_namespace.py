from pathlib import Path
from zipfile import ZipFile
from datetime import UTC, date, datetime, timedelta
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from fundamental_service import sec_taxonomy_namespace
from fundamental_service.source_errors import SnapshotError
from fundamental_service.source_acquisition import SecAcquisitionUseCase
from fundamental_service.annual_discovery import AnnualFilingV1
from fundamental_service.replay import ArtifactStore
from fundamental_service.snapshots import FilesystemContentStore
from fundamental_service.sec_source import (
    SecEdgarSourceAdapter,
    SecRequestPolicy,
    _SecResponse,
)
from fundamental_service.original_preparation import OriginalValidationRuntimeV1


def namespace(members):
    return sec_taxonomy_namespace.package_us_gaap_namespace(
        members, schema_filename="issuer.xsd", documents=("issuer.htm",)
    )


def test_namespace_comes_from_exact_schema_import_not_issuer_or_filing_year():
    members = {
        "issuer.xsd": b'<schema xmlns="http://www.w3.org/2001/XMLSchema"><import namespace="http://fasb.org/us-gaap/2023"/></schema>',
        "issuer.htm": b'<html xmlns:gaap="http://fasb.org/us-gaap/2023"/>',
    }
    assert namespace(members) == "http://fasb.org/us-gaap/2023"


@pytest.mark.parametrize(
    "schema,document",
    [
        (b"<schema/>", b"<html/>"),
        (b"<schema>", b"<html/>"),
        (b"<schema/>", b'<html xmlns:gaap="http://fasb.org/us-gaap/2023"/>'),
        (
            b'<schema xmlns="http://www.w3.org/2001/XMLSchema"><import namespace="https://example.org/us-gaap/2023"/></schema>',
            b"<html/>",
        ),
        (
            b'<schema xmlns="http://www.w3.org/2001/XMLSchema"><import namespace="http://fasb.org/us-gaap/2023"/></schema>',
            b'<html xmlns:gaap="http://fasb.org/us-gaap/2024"/>',
        ),
        (
            b'<!DOCTYPE schema [<!ENTITY ns "http://fasb.org/us-gaap/2023">]><schema/>',
            b"<html/>",
        ),
    ],
)
def test_missing_malformed_foreign_and_conflicting_namespaces_refuse(schema, document):
    with pytest.raises(SnapshotError) as error:
        namespace({"issuer.xsd": schema, "issuer.htm": document})
    assert error.value.code == "SOURCE_TAXONOMY_NAMESPACE_INVALID"


def test_real_development_archive_resolves_without_a_primary_row_registration():
    path = (
        Path(__file__).parent
        / "fixtures/sec-edgar/tesla-2024-original-0001628280-24-002390-xbrl.zip"
    )
    with ZipFile(path) as package:
        members = {
            name: package.read(name)
            for name in ("tsla-20231231.xsd", "tsla-20231231.htm")
        }
    assert (
        sec_taxonomy_namespace.package_us_gaap_namespace(
            members,
            schema_filename="tsla-20231231.xsd",
            documents=("tsla-20231231.htm",),
        )
        == "http://fasb.org/us-gaap/2023"
    )


def source_case(tmp_path, monkeypatch):
    fixture = Path(__file__).parent / "fixtures/sec-edgar"
    archive = (
        fixture / "tesla-2024-original-0001628280-24-002390-xbrl.zip"
    ).read_bytes()
    filing = AnnualFilingV1(
        accession_number="0001628280-24-002390",
        filing_date=date(2024, 1, 29),
        accepted_at=datetime(2024, 1, 27, 2, 0, 20, tzinfo=UTC),
        report_period_end=date(2023, 12, 31),
        primary_document="tsla-20231231.htm",
        is_xbrl=True,
        is_inline_xbrl=True,
    )
    owner = object.__new__(SecAcquisitionUseCase)
    owner.content_store = FilesystemContentStore(tmp_path / "content")
    owner.capture_store = ArtifactStore(tmp_path / "artifacts")
    owner.adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="Unit test tests@example.com")
    )
    calls = []

    def request(uri, *, deadline_at=None):
        calls.append(uri)
        return _SecResponse(
            archive,
            200,
            "application/zip",
            datetime(2026, 12, 4, tzinfo=UTC),
            (),
            len(archive),
        )

    monkeypatch.setattr(owner.adapter, "_request", request)
    monkeypatch.setattr(owner, "_capture_lock", lambda _: nullcontext())
    monkeypatch.setattr(
        owner,
        "_capture_original_package",
        lambda **_: SimpleNamespace(
            xbrl_entrypoint=filing.primary_document,
            inline_documents=(),
            dts_filenames=("tsla-20231231.xsd",),
            archive_filename=filing.accession_number + "-xbrl.zip",
        ),
    )
    owner.settings = SimpleNamespace(
        supported_filing_years=(2024,),
        supported_filing_forms=("10-K",),
        dqc_v18_ruleset_catalog=None,
        dqc_ruleset_catalog=SimpleNamespace(
            bindings=(
                SimpleNamespace(taxonomy_namespace="http://fasb.org/us-gaap/2023"),
            )
        ),
    )
    runtime = OriginalValidationRuntimeV1(
        declared_source_revision="a" * 40,
        taxonomy_manifest_id="test",
        taxonomy_version="2023",
        taxonomy_cache_sha256="b" * 64,
        validation_profile_digest="c" * 64,
        supported_filing_years=(2024,),
        supported_filing_forms=("10-K",),
        source_max_response_bytes=24_000_000,
        source_max_submission_bytes=64_000_000,
        python_version="3.12.12",
        pydantic_version="2.14.2",
    )
    monkeypatch.setattr(owner, "original_validation_runtime", lambda **_: runtime)
    return owner, filing, runtime, calls


def test_source_owner_resolves_runtime_from_retained_package_and_repeats_without_io(
    tmp_path, monkeypatch
):
    owner, filing, runtime, calls = source_case(tmp_path, monkeypatch)
    kwargs = dict(
        cik="0001318605",
        filing=filing,
        cutoff_at=datetime(2024, 11, 2, tzinfo=UTC),
        source_revision="a" * 40,
        deadline_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    first = owner.statement_original_runtime(**kwargs)
    assert first.runtime == runtime
    assert first.us_gaap_namespace == "http://fasb.org/us-gaap/2023"
    assert not first.issue_codes and len(first.responses) == 1
    before = {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    again = owner.statement_original_runtime(**kwargs)
    assert again == first and len(calls) == 1
    assert {
        str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()
    } == before


def test_unconfigured_catalog_retains_a_refusal_without_fabricating_a_runtime(
    tmp_path, monkeypatch
):
    owner, filing, _, calls = source_case(tmp_path, monkeypatch)
    owner.settings.dqc_ruleset_catalog = None
    result = owner.statement_original_runtime(
        cik="0001318605",
        filing=filing,
        cutoff_at=datetime(2024, 11, 2, tzinfo=UTC),
        source_revision="a" * 40,
        deadline_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    assert result.runtime is None and not result.retryable
    assert result.issue_codes == ("STATEMENT_VALIDATION_NAMESPACE_UNAVAILABLE",)
    assert len(calls) == 1 and result.responses
    assert owner.capture_store.read(result.artifact_id)


def test_cutoff_refusal_happens_before_source_io_and_is_retained(tmp_path, monkeypatch):
    owner, filing, _, calls = source_case(tmp_path, monkeypatch)
    result = owner.statement_original_runtime(
        cik="0001318605",
        filing=filing,
        cutoff_at=filing.accepted_at - timedelta(seconds=1),
        source_revision="a" * 40,
        deadline_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    assert result.issue_codes == ("ORIGINAL_FILING_NOT_ELIGIBLE",)
    assert result.runtime is None and not result.responses and not calls


def test_temporary_source_failure_stays_retryable_and_can_resume(tmp_path, monkeypatch):
    from fundamental_service.sec_source import SecSourceError

    owner, filing, _, calls = source_case(tmp_path, monkeypatch)
    original = owner.adapter._request

    def fail(*args, **kwargs):
        raise SecSourceError("SOURCE_UNAVAILABLE", "temporary", retryable=True)

    monkeypatch.setattr(owner.adapter, "_request", fail)
    kwargs = dict(
        cik="0001318605",
        filing=filing,
        cutoff_at=datetime(2024, 11, 2, tzinfo=UTC),
        source_revision="a" * 40,
        deadline_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    refused = owner.statement_original_runtime(**kwargs)
    assert refused.retryable and refused.issue_codes == ("SOURCE_UNAVAILABLE",)
    assert refused.runtime is None
    monkeypatch.setattr(owner.adapter, "_request", original)
    recovered = owner.statement_original_runtime(**kwargs)
    assert recovered.runtime is not None and not recovered.issue_codes
    assert recovered.artifact_id != refused.artifact_id and len(calls) == 1
    assert owner.capture_store.read(refused.artifact_id)
