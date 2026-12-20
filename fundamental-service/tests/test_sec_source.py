import hashlib
import json
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from email.message import Message
from http.client import IncompleteRead
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request

import pytest
from fundamental_service import sec_source
from fundamental_service.contracts import SourceRole
from fundamental_service.replay import ArtifactStore
from fundamental_service.sec_capture import RetainedSecSourceAdapter, SecCaptureScopeV1
from fundamental_service.sec_source import (
    SecEdgarSourceAdapter,
    SecRequestPolicy,
    SecSourceError,
    _open_sec,
)
from fundamental_service.snapshots import FilesystemContentStore


class FakeResponse:
    def __init__(
        self,
        payload: bytes,
        *,
        status: int = 200,
        location: str | None = None,
        media_type: str = "application/json",
    ):
        self._payload = payload
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = media_type
        if location is not None:
            self.headers["Location"] = location

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_registered_plan_primary_404_is_captured_and_replayed_with_exact_identity(
    tmp_path,
):
    uri = "https://www.sec.gov/Archives/edgar/data/789019/000103221000002405/0001.txt"
    payload = b"<html>primary not found</html>"
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        headers = Message()
        headers["Content-Type"] = "text/html"
        headers["Content-Length"] = str(len(payload))
        raise HTTPError(request.full_url, 404, "Not Found", headers, BytesIO(payload))

    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
    )
    scope = SecCaptureScopeV1(
        cik="0000789019",
        accession_number="0001032210-00-002405",
        valuation_timestamp=datetime(2026, 12, 17, tzinfo=timezone.utc),
        source_profile="sec-equity-award-coverage.v3",
    )
    artifacts = ArtifactStore(tmp_path / "receipts")
    content = FilesystemContentStore(tmp_path / "content")
    adapter = RetainedSecSourceAdapter(
        provider,
        scope=scope,
        receipts=artifacts,
        content=content,
        capture_lock=lambda _key: nullcontext(),
    )

    source = adapter.capture_filing(
        cik=scope.cik,
        accession_number=scope.accession_number,
        primary_document="0001.txt",
        filed_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
        accepted_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
        filing_date=datetime(2000, 12, 28, tzinfo=timezone.utc).date(),
        form="S-8 POS",
        allow_not_found=True,
    )
    assert source.http_status == 404
    assert source.uri == uri
    assert source.content == payload
    source_hash = hashlib.sha256(source.content).hexdigest()

    replay = RetainedSecSourceAdapter(
        SecEdgarSourceAdapter(
            SecRequestPolicy(
                user_agent="value-agent test@example.com", min_interval_seconds=0
            ),
            opener=lambda *_args, **_kwargs: pytest.fail(
                "retained 404 response must be replayed without provider I/O"
            ),
        ),
        scope=scope,
        receipts=artifacts,
        content=content,
        capture_lock=lambda _key: nullcontext(),
    ).capture_filing(
        cik=scope.cik,
        accession_number=scope.accession_number,
        primary_document="0001.txt",
        filed_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
        accepted_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
        filing_date=datetime(2000, 12, 28, tzinfo=timezone.utc).date(),
        form="S-8 POS",
        allow_not_found=True,
    )

    assert replay.http_status == source.http_status
    assert replay.uri == source.uri
    assert hashlib.sha256(replay.content).hexdigest() == source_hash
    assert calls == [uri]

    with pytest.raises(SecSourceError) as error:
        provider.capture_filing(
            cik=scope.cik,
            accession_number=scope.accession_number,
            primary_document="0001.txt",
            filed_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
            form="S-8 POS",
        )
    assert error.value.code == "SOURCE_UNAVAILABLE"
    assert calls == [uri, uri]


@pytest.mark.parametrize("status", [403, 429, 500])
def test_registered_plan_fallback_refuses_other_http_errors(status):
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        headers = Message()
        headers["Content-Type"] = "text/html"
        raise HTTPError(
            request.full_url,
            status,
            "Not Found",
            headers,
            BytesIO(b"not an eligible 404"),
        )

    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com",
            min_interval_seconds=0,
            max_attempts=2,
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    )

    with pytest.raises(SecSourceError) as error:
        provider.capture_filing(
            cik="0000789019",
            accession_number="0001032210-00-002405",
            primary_document="0001.txt",
            filed_at=datetime(2000, 12, 28, tzinfo=timezone.utc),
            form="S-8 POS",
            allow_not_found=True,
        )

    assert error.value.code == (
        "SOURCE_RATE_LIMITED" if status == 429 else "SOURCE_UNAVAILABLE"
    )
    assert len(calls) == (2 if status in {429, 500} else 1)


def test_sec_rate_limit_deadline_error_retains_source_and_retry_metadata(monkeypatch):
    uri = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json"
    now = datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc)
    response_body = BytesIO(b"rate limited")

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(sec_source, "datetime", FixedClock)

    def opener(request, timeout):
        headers = Message()
        headers["Retry-After"] = "3600"
        headers["Content-Type"] = "text/html"
        raise HTTPError(
            request.full_url, 429, "Too Many Requests", headers, response_body
        )

    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
        clock=lambda: now,
    )

    with pytest.raises(SecSourceError) as caught:
        provider.capture_company_facts(
            "0000320193", deadline_at=now + timedelta(seconds=60)
        )

    error = caught.value
    assert error.code == "REQUEST_DEADLINE_EXCEEDED"
    assert error.source_uri == uri
    assert error.http_status == 429
    assert error.attempt_number == 1
    assert error.retry_after_header == "3600"
    assert error.retry_after_seconds == 3600
    assert error.retry_delay_seconds == 3600
    assert error.scheduled_retry_at == now + timedelta(seconds=3600)
    assert error.observed_at == now
    assert error.audit_diagnostics == {
        "protocol": "sec-source-failure-diagnostic-v1",
        "source_uri": uri,
        "http_status": 429,
        "attempt_number": 1,
        "retry_after_header": "3600",
        "retry_after_seconds": 3600,
        "retry_delay_seconds": 3600,
        "scheduled_retry_at": (now + timedelta(seconds=3600)).isoformat(),
        "observed_at": now.isoformat(),
    }
    assert response_body.tell() == 0


@pytest.mark.parametrize(("slot_seconds", "expected_timeout"), [(2, None), (0.5, 0.5)])
def test_zero_delay_sec_slot_rechecks_http_deadline(
    monkeypatch, slot_seconds, expected_timeout
):
    now = datetime(2026, 1, 2, tzinfo=timezone.utc)
    deadline = now + timedelta(seconds=1)
    opened = []

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    def slot(_interval):
        nonlocal now
        now += timedelta(seconds=slot_seconds)
        return 0.0

    def open_response(_request, *, timeout):
        opened.append(timeout)
        return FakeResponse(b'{"entityName":"Example Co"}')

    monkeypatch.setattr(sec_source, "datetime", FixedClock)
    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        request_slot=slot,
        opener=open_response,
    )
    if expected_timeout is None:
        with pytest.raises(SecSourceError, match="deadline"):
            provider.capture_company_facts("0000320193", deadline_at=deadline)
        assert not opened
    else:
        provider.capture_company_facts("0000320193", deadline_at=deadline)
        assert opened == [expected_timeout]


@pytest.mark.parametrize("chunked", [False, True])
@pytest.mark.parametrize("size", [16, 20, 21])
def test_full_submission_uses_its_own_bounded_budget(tmp_path, chunked, size):
    payload = b"s" * size

    def opener(request, timeout):
        response = FakeResponse(payload)
        if chunked:
            response.read = BytesIO(payload).read
        return response

    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com",
            min_interval_seconds=0,
            max_response_bytes=10,
            max_submission_bytes=20,
        ),
        opener=opener,
    )
    artifacts = ArtifactStore(tmp_path / "artifacts")
    adapter = RetainedSecSourceAdapter(
        provider,
        scope=SecCaptureScopeV1(
            cik="0000000001",
            accession_number="0000000001-26-000001",
            valuation_timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc),
            source_profile="submission-budget-test-v1",
        ),
        receipts=artifacts,
        content=FilesystemContentStore(tmp_path / "content"),
        capture_lock=lambda _: nullcontext(),
    )
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    params = {
        "cik": "0000000001",
        "accession_number": "0000000001-26-000001",
        "filed_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
    }
    if size <= 20:
        assert adapter.capture_filing_submission(**params).content == payload
        assert len(adapter.observed_responses) == 1
    else:
        with pytest.raises(SecSourceError) as raised:
            adapter.capture_filing_submission(**params)
        assert raised.value.code == "SOURCE_RESPONSE_TOO_LARGE"
        assert not adapter.observed_responses
        assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    for capture in (
        lambda: adapter.capture_filing(**params, primary_document="primary.htm"),
        lambda: adapter.capture_submissions("0000000001"),
    ):
        with pytest.raises(SecSourceError) as raised:
            capture()
        assert raised.value.code == "SOURCE_RESPONSE_TOO_LARGE"


@pytest.mark.parametrize("budget", [0, -1])
def test_submission_budget_must_be_positive(budget):
    with pytest.raises(ValueError):
        SecRequestPolicy(
            user_agent="value-agent test@example.com", max_submission_bytes=budget
        )


def test_companyfacts_capture_is_public_and_hashable():
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, request.headers["User-agent"], timeout))
        return FakeResponse(json.dumps({"entityName": "Example"}).encode())

    source = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    ).capture_company_facts(
        "0000320193", captured_at=datetime(2026, 1, 1, tzinfo=timezone.utc)
    )
    assert source.source_id == "sec-companyfacts"
    assert source.uri.endswith("CIK0000320193.json")
    assert calls[0][1] == "value-agent test@example.com"


def test_submission_history_capture_uses_the_registered_issuer_endpoint():
    payload = b'{"accessionNumber":[]}'
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(payload)

    source = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
    ).capture_submission_history(
        cik="0000320193", filename="CIK0000320193-submissions-001.json"
    )
    assert source.source_id == "sec-submissions-history"
    assert source.role is SourceRole.ACQUISITION
    assert source.content == payload
    assert calls == [
        "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json"
    ]


@pytest.mark.parametrize(
    "filename",
    [
        "CIK0000000001-submissions-001.json",
        "../CIK0000320193-submissions-001.json",
        "CIK0000320193-submissions-001.json?extra=1",
        "https://example.com/CIK0000320193-submissions-001.json",
    ],
)
def test_submission_history_rejects_foreign_or_noncanonical_filename_without_io(
    filename,
):
    calls = []
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: calls.append(True),
    )
    with pytest.raises(SecSourceError) as error:
        adapter.capture_submission_history(cik="0000320193", filename=filename)
    assert error.value.code == "SOURCE_URI_NOT_ALLOWED"
    assert calls == []


def test_company_ticker_directory_capture_is_exact_and_hashable():
    payload = b'{"0":{"cik_str":320193,"ticker":"AAPL","title":"Apple Inc."}}'
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, request.headers["User-agent"], timeout))
        return FakeResponse(payload)

    source = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    ).capture_company_tickers()

    assert source.source_id == "sec-company-tickers"
    assert source.role is SourceRole.ACQUISITION
    assert source.uri == "https://www.sec.gov/files/company_tickers.json"
    assert (
        hashlib.sha256(source.content).hexdigest()
        == hashlib.sha256(payload).hexdigest()
    )
    assert calls[0][0] == source.uri
    assert calls[0][1] == "value-agent test@example.com"


def test_company_ticker_directory_rejects_noncanonical_uri():
    calls = []
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: calls.append(True),
    )

    with pytest.raises(SecSourceError) as error:
        adapter.capture_json(
            source_id="sec-company-tickers",
            uri="https://www.sec.gov/files/company_tickers.json?redirect=example.test",
        )

    assert error.value.code == "SOURCE_URI_NOT_ALLOWED"
    assert calls == []


def test_rate_limit_retries_then_returns_stable_error():
    attempts = 0

    def opener(_request, timeout):
        assert timeout == 30.0
        nonlocal attempts
        attempts += 1
        raise OSError("offline")

    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com",
            max_attempts=2,
            min_interval_seconds=0,
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    )
    with pytest.raises(SecSourceError, match="failed after retries") as error:
        adapter.capture_company_facts("1")
    assert error.value.code == "SOURCE_UNAVAILABLE"
    assert attempts == 2


def test_invalid_user_agent_and_cik_fail_before_network():
    with pytest.raises(ValueError):
        SecRequestPolicy(user_agent="anonymous")
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: None,
    )
    with pytest.raises(ValueError):
        adapter.capture_company_facts("not-a-cik")


def test_sec_source_rejects_uri_that_does_not_match_registered_endpoint():
    calls = []
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: calls.append(True),
    )
    with pytest.raises(SecSourceError) as error:
        adapter.capture_json(
            source_id="sec-companyfacts",
            uri="https://example.test/companyfacts.json",
        )
    assert error.value.code == "SOURCE_URI_NOT_ALLOWED"
    assert calls == []


def test_sec_source_rejects_redirect_before_following_off_host_location():
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(
            b"",
            status=302,
            location="https://evil.example/Archives/edgar/data/1/index.json",
        )

    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    )
    with pytest.raises(SecSourceError) as error:
        adapter.capture_json(
            source_id="sec-submissions",
            uri="https://data.sec.gov/submissions/CIK0000000001.json",
        )

    assert error.value.code == "SOURCE_REDIRECT_NOT_ALLOWED"
    assert calls == ["https://data.sec.gov/submissions/CIK0000000001.json"]


def test_default_sec_transport_does_not_follow_redirect_to_another_origin():
    destination_requests = []

    class DestinationHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            destination_requests.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_args):
            return

    destination_server = ThreadingHTTPServer(("127.0.0.1", 0), DestinationHandler)
    destination = f"http://127.0.0.1:{destination_server.server_address[1]}/redirected"

    class RedirectHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", destination)
            self.end_headers()

        def log_message(self, *_args):
            return

    redirect_server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    servers = (destination_server, redirect_server)
    threads = tuple(
        Thread(target=server.serve_forever, daemon=True) for server in servers
    )
    try:
        for thread in threads:
            thread.start()
        request = Request(
            f"http://127.0.0.1:{redirect_server.server_address[1]}/source"
        )
        with pytest.raises(HTTPError) as error:
            _open_sec(request, timeout=2)

        assert error.value.code == 302
        assert destination_requests == []
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
        for thread in threads:
            thread.join(timeout=2)


def test_filing_resource_capture_preserves_dts_role_and_metadata():
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=lambda *_args, **_kwargs: FakeResponse(
            b"<schema/>",
        ),
        sleep=lambda _seconds: None,
    )
    filed_at = datetime(2024, 11, 1, 10, 1, 36, tzinfo=timezone.utc)
    source = adapter.capture_filing_resource(
        cik="0000320193",
        accession_number="0000320193-24-000123",
        filename="aapl-20240928.xsd",
        filed_at=filed_at,
        taxonomy_manifest_id="manifest-v1",
    )
    assert source.source_id == "sec-taxonomy"
    assert source.role is SourceRole.TAXONOMY
    assert source.uri.endswith("/aapl-20240928.xsd")
    assert source.filed_at == filed_at
    assert source.taxonomy_manifest_id == "manifest-v1"


def test_filing_index_html_capture_is_accession_bound_reference_evidence():
    calls = []
    accepted = datetime(2000, 12, 28, 5, tzinfo=timezone.utc)

    def opener(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(b"<html>index</html>", media_type="text/html")

    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
    )

    source = adapter.capture_filing_index_html(
        cik="0000789019",
        accession_number="0001032210-00-002405",
        filed_at=accepted,
    )

    assert calls == [
        "https://www.sec.gov/Archives/edgar/data/789019/"
        "000103221000002405/0001032210-00-002405-index.html"
    ]
    assert source.source_id == "sec-filing-index-html"
    assert source.role is SourceRole.REFERENCE
    assert source.media_type == "text/html"
    assert source.accession_number == "0001032210-00-002405"
    assert source.available_at == source.publication_at == accepted


def test_filing_submission_capture_is_accession_bound_and_preserves_original_bytes():
    payload = b"<SEC-DOCUMENT>0000320193-24-000123.txt</SEC-DOCUMENT>"
    calls = []

    def opener(request, timeout):
        calls.append(request.full_url)
        response = FakeResponse(payload)
        response.headers.replace_header("Content-Type", "text/plain")
        return response

    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=opener,
        sleep=lambda _seconds: None,
    )
    filed_at = datetime(2024, 11, 1, 10, 1, 36, tzinfo=timezone.utc)
    accepted_at = datetime(2024, 11, 1, 10, 2, 5, tzinfo=timezone.utc)
    source = adapter.capture_filing_submission(
        cik="0000320193",
        accession_number="0000320193-24-000123",
        filed_at=filed_at,
        accepted_at=accepted_at,
        filing_date=filed_at.date(),
    )

    assert source.source_id == "sec-filing-submission"
    assert source.role is SourceRole.FILING
    assert source.uri == (
        "https://www.sec.gov/Archives/edgar/data/320193/"
        "000032019324000123/0000320193-24-000123.txt"
    )
    assert source.content == payload
    assert source.media_type == "text/plain"
    assert source.accession_number == "0000320193-24-000123"
    assert source.available_at == accepted_at
    assert source.filed_at == filed_at
    assert source.received_size == len(payload)
    assert calls == [source.uri]


@pytest.mark.parametrize("accession_number", ["not-an-accession"])
def test_filing_submission_capture_rejects_malformed_accession_before_io(
    accession_number,
):
    calls = []
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: calls.append(True),
    )
    with pytest.raises(ValueError, match="accession number"):
        adapter.capture_filing_submission(
            cik="0000320193",
            accession_number=accession_number,
            filed_at=datetime(2024, 11, 1, tzinfo=timezone.utc),
        )
    assert calls == []


def test_filing_archive_capture_is_accession_bound_and_preserves_provenance():
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com", min_interval_seconds=0
        ),
        opener=lambda request, timeout: FakeResponse(b"PK\\x03\\x04archive"),
        sleep=lambda _seconds: None,
    )
    filed_at = datetime(2024, 11, 1, 10, 1, 36, tzinfo=timezone.utc)
    source = adapter.capture_filing_archive(
        cik="0000320193",
        accession_number="0000320193-24-000123",
        filename="0000320193-24-000123-xbrl.zip",
        filed_at=filed_at,
    )
    assert source.source_id == "sec-filing-archive"
    assert source.role is SourceRole.FILING
    assert source.uri.endswith("/0000320193-24-000123-xbrl.zip")
    assert source.content == b"PK\\x03\\x04archive"
    assert source.filed_at == filed_at

    with pytest.raises(ValueError, match="match the SEC accession"):
        adapter.capture_filing_archive(
            cik="0000320193",
            accession_number="0000320193-24-000123",
            filename="other-accession-xbrl.zip",
            filed_at=filed_at,
        )


def test_sec_policy_rejects_non_sec_base_url_and_archive_host():
    with pytest.raises(ValueError, match="base_url"):
        SecRequestPolicy(
            user_agent="value-agent test@example.com",
            base_url="https://example.test",
        )
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: pytest.fail("network must not be attempted"),
    )
    with pytest.raises(SecSourceError) as error:
        adapter.capture_json(
            source_id="sec-submissions",
            uri="https://evil.example/Archives/edgar/data/1/index.json",
        )
    assert error.value.code == "SOURCE_URI_NOT_ALLOWED"


def test_sec_source_rejects_custom_port():
    adapter = SecEdgarSourceAdapter(
        SecRequestPolicy(user_agent="value-agent test@example.com"),
        opener=lambda *_args, **_kwargs: pytest.fail("network must not be attempted"),
    )
    with pytest.raises(SecSourceError) as error:
        adapter.capture_json(
            source_id="sec-companyfacts",
            uri="https://data.sec.gov:443/api/xbrl/companyfacts/CIK0000000001.json",
        )
    assert error.value.code == "SOURCE_URI_NOT_ALLOWED"


@pytest.mark.parametrize(
    ("failures", "max_attempts", "succeeds"),
    [(1, 3, True), (3, 3, False), (1, 1, False)],
)
def test_truncated_chunked_response_retries_without_retaining_partial_bytes(
    tmp_path, failures, max_attempts, succeeds
):
    payload = b'{"padding":"' + b"x" * (1024 * 1024 + 64) + b'"}'
    attempts = []
    responses = []
    delays = []

    class ChunkedHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            attempts.append(self.path)
            truncated = len(attempts) <= failures
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Connection", "close")
            self.end_headers()
            declared = len(payload) + 100 if truncated else len(payload)
            self.wfile.write(f"{declared:X}\r\n".encode() + payload)
            if not truncated:
                self.wfile.write(b"\r\n0\r\n\r\n")
            self.close_connection = True

        def log_message(self, *_args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), ChunkedHandler)
    thread = Thread(target=server.serve_forever, daemon=True)

    def opener(_request, timeout):
        response = _open_sec(
            Request(f"http://127.0.0.1:{server.server_address[1]}/original"),
            timeout=timeout,
        )
        responses.append(response)
        return response

    provider = SecEdgarSourceAdapter(
        SecRequestPolicy(
            user_agent="value-agent test@example.com",
            min_interval_seconds=0,
            max_attempts=max_attempts,
            timeout_seconds=2,
        ),
        opener=opener,
        sleep=delays.append,
    )
    receipts = ArtifactStore(tmp_path / "receipts")
    adapter = RetainedSecSourceAdapter(
        provider,
        scope=SecCaptureScopeV1(
            cik="0001539778",
            accession_number="0001477932-16-007985",
            valuation_timestamp=datetime(2016, 1, 12, tzinfo=timezone.utc),
            source_profile="truncated-transfer-test-v1",
        ),
        receipts=receipts,
        content=FilesystemContentStore(tmp_path / "content"),
        capture_lock=lambda _key: nullcontext(),
    )
    initial = {
        p: (p.read_bytes(), p.stat().st_mtime_ns)
        for p in tmp_path.rglob("*")
        if p.is_file()
    }
    try:
        thread.start()
        if succeeds:
            source = adapter.capture_submissions("0001539778")
            assert source.content == payload
            assert len(attempts) == failures + 1
            before = {
                p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in tmp_path.rglob("*")
                if p.is_file()
            }
            assert adapter.capture_submissions("0001539778") == source
            assert len(attempts) == failures + 1
            assert {
                p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in tmp_path.rglob("*")
                if p.is_file()
            } == before
            assert len(receipts._records) == 1
        else:
            with pytest.raises(SecSourceError) as error:
                adapter.capture_submissions("0001539778")
            assert error.value.code == "SOURCE_UNAVAILABLE"
            assert error.value.retryable is True
            assert isinstance(error.value.__cause__, IncompleteRead)
            assert len(attempts) == max_attempts
            assert not receipts._records
            assert {
                p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in tmp_path.rglob("*")
                if p.is_file()
            } == initial
        assert delays == [2**i for i in range(len(attempts) - 1)]
        assert all(response.isclosed() for response in responses)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
