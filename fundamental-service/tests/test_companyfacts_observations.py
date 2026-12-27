import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from fundamental_service.companyfacts_observations import (
    parse_companyfacts_role_evidence,
)
from fundamental_service.contracts import (
    IdentityV1,
    QualityStatus,
    ResolvedFiscalPeriodV1,
    SourceRecordV1,
    SourceRole,
    SourceSnapshotV1,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.snapshots import CapturedSource
from fundamental_service.source_acquisition import SecAcquisitionUseCase
from fundamental_service.sec_source import SEC_TERMS


UTC = timezone.utc
AS_OF = datetime(2024, 3, 1, tzinfo=UTC)
FILED_AT = datetime(2024, 1, 29, 21, 34, 42, tzinfo=UTC)
ACCESSION = "0001628280-24-002390"
FILING_HASH = "a" * 64
COMPANYFACTS_URI = "https://data.sec.gov/api/xbrl/companyfacts/CIK0001318605.json"


def snapshot(
    *,
    available_at: datetime = FILED_AT,
    include_period: bool = True,
    include_filing_date: bool = True,
    filing_date: date | None = None,
) -> SourceSnapshotV1:
    identity = IdentityV1(
        issuer_id="0001318605",
        issuer_name="Tesla, Inc.",
        domicile="US",
        reporting_basis="us-gaap",
        security_id="TSLA",
        share_class="TSLA",
        currency="USD",
    )
    source_record = SourceRecordV1(
        source_id="sec-filing",
        uri=(
            "https://www.sec.gov/Archives/edgar/data/1318605/"
            "000162828024002390/tsla-20231231.htm"
        ),
        role=SourceRole.FILING,
        available_at=available_at,
        captured_at=datetime(2026, 12, 14, tzinfo=UTC),
        publication_at=available_at,
        http_status=200,
        media_type="text/html",
        terms_reference="sec-public",
        content_hash=FILING_HASH,
        parser_version="arelle-2.47.4",
        accession_number=ACCESSION,
        form="10-K",
        filing_date=(filing_date or available_at.date())
        if include_filing_date
        else None,
        filed_at=available_at,
        filing_version=ACCESSION,
    )
    period = ResolvedFiscalPeriodV1(
        fiscal_year=2023,
        period_start=date(2023, 1, 1),
        period_end=date(2023, 12, 31),
        available_at=available_at,
    )
    payload = {
        "contract_version": "fundamental.v1",
        "snapshot_id": "snapshot-tesla-fy2023",
        "identity": identity,
        "valuation_timestamp": AS_OF,
        "resolved_fiscal_periods": (period,) if include_period else (),
        "captured_at": datetime(2026, 12, 14, tzinfo=UTC),
        "source_records": (source_record,),
        "parser_version": "arelle-2.47.4",
        "policy_version": "pit-v1",
        "coverage_status": QualityStatus.PROVISIONAL,
        "issues": (),
    }
    unchecked = SourceSnapshotV1.model_construct(**payload, manifest_digest="0" * 64)
    return SourceSnapshotV1(
        **payload,
        manifest_digest=sha256_digest(
            unchecked.model_dump(exclude={"manifest_digest", "snapshot_id"})
        ),
    )


def body_with(*, cash_rows=None, company_cik=1318605) -> bytes:
    cash_rows = cash_rows or [
        {
            "end": "2023-12-31",
            "val": 16398000000,
            "accn": ACCESSION,
            "fy": 2023,
            "fp": "FY",
            "form": "10-K",
            "filed": "2024-01-29",
        }
    ]
    payload = {
        "cik": company_cik,
        "entityName": "Tesla, Inc.",
        "facts": {
            "us-gaap": {
                "CashAndCashEquivalentsAtCarryingValue": {
                    "label": "Cash and Cash Equivalents, at Carrying Value",
                    "units": {"USD": cash_rows},
                },
                "OperatingIncomeLoss": {
                    "label": "Operating Income (Loss)",
                    "units": {
                        "USD": [
                            {
                                "start": "2023-01-01",
                                "end": "2023-12-31",
                                "val": 8891000000,
                                "accn": ACCESSION,
                                "fy": 2023,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2024-01-29",
                            }
                        ]
                    },
                },
                "PreferredStockValue": {
                    "label": "Preferred Stock, Value, Issued",
                    "units": {
                        "USD": [
                            {
                                "end": "2023-12-31",
                                "val": 0,
                                "accn": ACCESSION,
                                "fy": 2023,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2024-01-29",
                            }
                        ]
                    },
                },
                "CommonStockSharesOutstanding": {
                    "label": "Common Stock, Shares, Outstanding",
                    "units": {
                        "shares": [
                            {
                                "end": "2023-12-31",
                                "val": 3185000000,
                                "accn": ACCESSION,
                                "fy": 2023,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2024-01-29",
                            }
                        ]
                    },
                },
            }
        },
    }
    return json.dumps(payload, separators=(",", ":")).encode()


def parse(
    body: bytes,
    *,
    source_snapshot: SourceSnapshotV1 | None = None,
    media_type: str = "application/json",
    http_status: int = 200,
):
    return parse_companyfacts_role_evidence(
        body,
        source_uri=COMPANYFACTS_URI,
        source_hash=hashlib.sha256(body).hexdigest(),
        http_status=http_status,
        media_type=media_type,
        captured_at=datetime(2026, 12, 14, 10, 0, tzinfo=UTC),
        response_available_at=datetime(2026, 12, 14, 10, 0, tzinfo=UTC),
        terms_reference=SEC_TERMS,
        identity=(source_snapshot or snapshot()).identity,
        snapshot=source_snapshot or snapshot(),
        data_release_manifest_digest="b" * 64,
        model_id="fcff_dcf",
    )


def role(result, name: str):
    return next(item for item in result.roles if item.role == name)


def test_companyfacts_rows_remain_partial_source_candidates_with_exact_provenance():
    raw = body_with()

    result = parse(raw)

    assert result.status == "partial"
    assert result.eligibility == "not_evaluated"
    assert result.capture is not None
    assert result.capture.source_hash == hashlib.sha256(raw).hexdigest()
    assert result.capture.terms_reference == SEC_TERMS
    cash_role = role(result, "cash_and_equivalents")
    assert cash_role.status == "partial"
    cash = next(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash.value == Decimal("16398000000")
    assert cash.unit == "USD"
    assert cash.currency == "USD"
    assert cash.accession_number == ACCESSION
    assert cash.content_hash == result.capture.source_hash
    assert cash.filing_source_hash == FILING_HASH
    assert cash.available_at == FILED_AT
    assert cash.cutoff_at == AS_OF
    assert cash.context_status == "not_provided_by_companyfacts"
    assert cash.dimensions_status == "not_provided_by_companyfacts"
    assert cash.observation_status == "candidate"

    zero_preferred = next(
        item for item in result.observations if item.role == "preferred_claims"
    )
    assert zero_preferred.value == Decimal("0")
    share_count = next(
        item for item in result.observations if item.role == "common_shares_outstanding"
    )
    assert share_count.value == Decimal("3185000000")
    assert share_count.observation_status == "rejected"
    assert "COMPANYFACTS_SHARE_COUNT_NOT_AT_VALUATION_DATE" in share_count.issue_codes
    missing_contract_assets = role(result, "contract_assets")
    assert missing_contract_assets.status == "missing"
    assert "COMPANYFACTS_OBSERVATION_NOT_FOUND" in missing_contract_assets.issue_codes
    assert not any(item.role == "contract_assets" for item in result.observations)


def test_companyfacts_preferred_shares_do_not_fill_common_equivalent_share_role():
    payload = json.loads(body_with())
    payload["facts"]["us-gaap"]["PreferredStockSharesOutstanding"] = {
        "label": "Preferred Stock, Shares Outstanding",
        "units": {
            "shares": [
                {
                    "end": "2023-12-31",
                    "val": 0,
                    "accn": ACCESSION,
                    "fy": 2023,
                    "fp": "FY",
                    "form": "10-K",
                    "filed": "2024-01-29",
                }
            ]
        },
    }

    result = parse(json.dumps(payload, separators=(",", ":")).encode())

    other_classes = role(result, "other_share_classes")
    assert other_classes.status == "unsupported"
    assert other_classes.issue_codes == ("COMPANYFACTS_ROLE_UNMAPPED",)
    assert not any(
        observation.role == "other_share_classes" for observation in result.observations
    )
    preferred_claim = role(result, "preferred_claims")
    assert preferred_claim.status == "partial"
    preferred_value = next(
        observation
        for observation in result.observations
        if observation.role == "preferred_claims"
    )
    assert preferred_value.value == Decimal("0")


def test_companyfacts_candidates_survive_when_snapshot_periods_are_unresolved():
    result = parse(body_with(), source_snapshot=snapshot(include_period=False))

    assert result.status == "partial"
    assert result.eligibility == "not_evaluated"
    assert "COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE" in result.issue_codes
    assert result.filing_witnesses[0].periods == ()
    cash_role = role(result, "cash_and_equivalents")
    assert cash_role.status == "partial"
    assert "COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE" in cash_role.issue_codes
    cash = next(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash.period_end == date(2023, 12, 31)
    assert cash.observation_status == "candidate"
    assert "COMPANYFACTS_SNAPSHOT_PERIOD_UNAVAILABLE" in cash.issue_codes


def test_companyfacts_filed_date_survives_when_snapshot_witness_date_is_missing():
    snapshot_available_at = datetime(2024, 1, 27, 2, 0, 20, tzinfo=UTC)
    result = parse(
        body_with(),
        source_snapshot=snapshot(
            available_at=snapshot_available_at,
            include_period=False,
            include_filing_date=False,
        ),
    )

    cash = next(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash.observation_status == "rejected"
    assert cash.filing_date == date(2024, 1, 29)
    assert cash.filed_at is None
    assert cash.available_at is None
    assert "COMPANYFACTS_AVAILABILITY_UNBOUND" in cash.issue_codes
    assert "COMPANYFACTS_FILING_DATE_UNBOUND" in cash.issue_codes
    witness = next(
        item for item in result.filing_witnesses if item.accession_number == ACCESSION
    )
    assert witness.filing_date is None


def test_companyfacts_duplicate_observations_are_retained_as_a_conflict():
    row = {
        "end": "2023-12-31",
        "val": 16398000000,
        "accn": ACCESSION,
        "fy": 2023,
        "fp": "FY",
        "form": "10-K",
        "filed": "2024-01-29",
    }
    result = parse(body_with(cash_rows=[row, row]))

    cash_role = role(result, "cash_and_equivalents")
    cash_rows = tuple(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash_role.status == "conflict"
    assert len(cash_rows) == 2
    assert cash_rows[0].source_occurrence_index != cash_rows[1].source_occurrence_index
    assert cash_rows[0].observation_id != cash_rows[1].observation_id


def test_companyfacts_wrong_issuer_refuses_without_admitting_rows():
    result = parse(body_with(company_cik=320193))

    assert result.status == "refused"
    assert result.eligibility == "not_evaluated"
    assert result.issue_codes == ("COMPANYFACTS_ISSUER_MISMATCH",)
    assert result.observations == ()


def test_companyfacts_late_filing_is_refused_at_valuation_cutoff():
    late_snapshot = snapshot(available_at=datetime(2024, 3, 2, tzinfo=UTC))

    result = parse(body_with(), source_snapshot=late_snapshot)

    assert result.status == "refused"
    assert "COMPANYFACTS_FILING_WITNESS_UNAVAILABLE" in result.issue_codes
    assert result.observations == ()


@pytest.mark.parametrize(
    ("media_type", "http_status", "issue"),
    [
        ("text/html", 200, "COMPANYFACTS_MEDIA_TYPE_INVALID"),
        ("application/json", 503, "COMPANYFACTS_HTTP_STATUS_INVALID"),
    ],
)
def test_companyfacts_response_failures_are_refused(media_type, http_status, issue):
    result = parse(body_with(), media_type=media_type, http_status=http_status)

    assert result.status == "refused"
    assert issue in result.issue_codes
    assert result.observations == ()


def test_companyfacts_wrong_unit_is_retained_as_rejected_candidate():
    raw = body_with()
    payload = json.loads(raw)
    cash = payload["facts"]["us-gaap"]["CashAndCashEquivalentsAtCarryingValue"]["units"]
    cash["EUR"] = cash.pop("USD")
    altered = json.dumps(payload, separators=(",", ":")).encode()

    result = parse(altered)

    cash_role = role(result, "cash_and_equivalents")
    cash_row = next(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash_role.status == "partial"
    assert cash_row.observation_status == "rejected"
    assert cash_row.unit == "EUR"
    assert "COMPANYFACTS_UNIT_UNSUPPORTED" in cash_row.issue_codes


def test_companyfacts_wrong_period_is_retained_as_rejected_candidate():
    raw = body_with()
    payload = json.loads(raw)
    operating_income = payload["facts"]["us-gaap"]["OperatingIncomeLoss"]["units"][
        "USD"
    ][0]
    operating_income["start"] = "2023-02-01"
    altered = json.dumps(payload, separators=(",", ":")).encode()

    result = parse(altered)

    row = next(item for item in result.observations if item.role == "operating_income")
    assert row.observation_status == "rejected"
    assert row.period_start == date(2023, 2, 1)
    assert "COMPANYFACTS_PERIOD_MISMATCH" in row.issue_codes


def test_companyfacts_context_limits_are_digest_bound():
    result = parse(body_with())

    mutated = result.model_copy(
        update={"issue_codes": ("CONTEXT_VERIFIED",)}, deep=True
    )
    with pytest.raises(ValueError, match="CompanyFacts evidence digest"):
        mutated.model_validate(mutated.model_dump())


def test_sec_acquisition_owner_retains_the_response_before_returning_evidence():
    raw = body_with()
    stored: dict[str, bytes] = {}
    audits: list[dict[str, object]] = []

    class ContentStore:
        def put(self, content: bytes, *, media_type: str) -> str:
            assert media_type == "application/json"
            digest = hashlib.sha256(content).hexdigest()
            stored[digest] = content
            return digest

    class Adapter:
        def capture_company_facts(self, cik: str, *, captured_at, deadline_at):
            assert cik == "0001318605"
            assert deadline_at > captured_at
            return CapturedSource(
                source_id="sec-companyfacts",
                uri=COMPANYFACTS_URI,
                role=SourceRole.FACTS,
                content=raw,
                media_type="application/json",
                http_status=200,
                available_at=datetime(2026, 12, 14, 10, 0, tzinfo=UTC),
                captured_at=captured_at,
                publication_at=datetime(2026, 12, 14, 10, 0, tzinfo=UTC),
                received_size=len(raw),
            )

    class Metadata:
        def publish_source_audit(self, **kwargs):
            audits.append(kwargs)

    acquisition = SecAcquisitionUseCase.__new__(SecAcquisitionUseCase)
    acquisition.adapter = Adapter()
    acquisition.content_store = ContentStore()
    acquisition.metadata = Metadata()
    acquisition.authorized_organizations = frozenset({"org-1"})

    result = acquisition.capture_companyfacts_role_evidence(
        snapshot=snapshot(),
        data_release_manifest_digest="b" * 64,
        model_id="fcff_dcf",
        caller_principal="user-1",
        organization_id="org-1",
        correlation_id="request-1",
        deadline_at=datetime.now(UTC) + timedelta(minutes=1),
    )

    assert result.status == "partial"
    assert result.capture is not None
    assert stored[result.capture.source_hash] == raw
    assert audits[-1]["source_hashes"] == (result.capture.source_hash,)
    assert audits[-1]["outcome"] == "partial"


@pytest.mark.parametrize("cutoff", [datetime(2024, 1, 28, tzinfo=UTC), AS_OF])
def test_unbound_filing_time_cannot_make_a_later_disclosure_available(cutoff):
    source = snapshot(
        available_at=datetime(2024, 1, 27, 2, 0, 20, tzinfo=UTC),
        include_filing_date=False,
    ).model_copy(update={"valuation_timestamp": cutoff})
    result = parse(body_with(), source_snapshot=source)
    assert result.observations
    assert all(item.observation_status == "rejected" for item in result.observations)
    assert all(item.available_at is None for item in result.observations)


def test_single_nci_concept_is_partial_and_two_observed_concepts_conflict():
    payload = json.loads(body_with())
    us_gaap = payload["facts"]["us-gaap"]
    us_gaap["MinorityInterest"] = {
        "units": {
            "USD": [
                {
                    "end": "2023-12-31",
                    "val": 733000000,
                    "accn": ACCESSION,
                    "form": "10-K",
                    "filed": "2024-01-29",
                }
            ]
        }
    }
    single = parse(json.dumps(payload).encode())
    assert role(single, "noncontrolling_interests").status == "partial"
    us_gaap["RedeemableNoncontrollingInterestEquityCarryingAmount"] = {
        "units": {
            "USD": [
                {
                    "end": "2023-12-31",
                    "val": 242000000,
                    "accn": ACCESSION,
                    "form": "10-K",
                    "filed": "2024-01-29",
                }
            ]
        }
    }
    both = parse(json.dumps(payload).encode())
    assert role(both, "noncontrolling_interests").status == "conflict"


def test_rejected_prior_nci_concept_does_not_conflict_with_current_observation():
    payload = json.loads(body_with())
    for concept, end, value in (
        ("MinorityInterest", "2023-12-31", 733000000),
        (
            "RedeemableNoncontrollingInterestEquityCarryingAmount",
            "2022-12-31",
            242000000,
        ),
    ):
        payload["facts"]["us-gaap"][concept] = {
            "units": {
                "USD": [
                    {
                        "end": end,
                        "val": value,
                        "accn": ACCESSION,
                        "form": "10-K",
                        "filed": "2024-01-29",
                    }
                ]
            }
        }
    result = parse(json.dumps(payload).encode())
    assert role(result, "noncontrolling_interests").status == "partial"
    assert (
        "COMPANYFACTS_MULTIPLE_CANDIDATES"
        not in role(result, "noncontrolling_interests").issue_codes
    )
    rows = [
        item for item in result.observations if item.role == "noncontrolling_interests"
    ]
    assert len(rows) == 2
    assert {item.observation_status for item in rows} == {"candidate", "rejected"}


def test_sec_acceptance_timestamp_and_filing_date_remain_distinct():
    accepted_at = datetime(2024, 1, 27, 2, 0, 20, tzinfo=UTC)
    source = snapshot(available_at=accepted_at, filing_date=date(2024, 1, 29))
    result = parse(body_with(), source_snapshot=source)
    cash = next(
        item for item in result.observations if item.role == "cash_and_equivalents"
    )
    assert cash.filing_date == date(2024, 1, 29)
    assert cash.filed_at == accepted_at
    assert cash.available_at == accepted_at
    assert cash.observation_status == "candidate"
    assert result.filing_witnesses[0].filed_at == accepted_at
    assert result.eligibility == "not_evaluated"

    payload = json.loads(body_with())
    payload["facts"]["us-gaap"]["CashAndCashEquivalentsAtCarryingValue"]["units"][
        "USD"
    ][0]["filed"] = "2024-01-30"
    rejected = parse(json.dumps(payload).encode(), source_snapshot=source)
    cash = next(
        item for item in rejected.observations if item.role == "cash_and_equivalents"
    )
    assert cash.observation_status == "rejected"
    assert cash.available_at is None
    assert "COMPANYFACTS_FILING_DATE_MISMATCH" in cash.issue_codes
