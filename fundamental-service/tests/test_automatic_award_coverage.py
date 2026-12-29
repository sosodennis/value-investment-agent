"""Synthetic owner-boundary controls, never product acceptance evidence."""

from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from types import SimpleNamespace

import pytest

from fundamental_service.contracts import SourceRole
from fundamental_service.equity_coverage import (
    _absence_passage_matches,
    produce_automatic_empty_award_coverage,
    verify_empty_award_coverage,
)
from fundamental_service.equity_dilution import DilutionError
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes
from fundamental_service.snapshots import FilesystemContentStore
from test_history_composition import _changed, _original
from test_valuation_preparation import _fact


def test_issuer_wide_absence_accepts_dated_parallel_options_and_warrants():
    statement = (
        "As of March 31, 2026, and March 31, 2025, the Company had no "
        "outstanding warrants or options."
    )

    assert _absence_passage_matches(
        "warrants", statement, measurement_date=date(2026, 3, 31)
    )
    assert _absence_passage_matches(
        "equity_awards", statement, measurement_date=date(2026, 3, 31)
    )
    assert not _absence_passage_matches(
        "warrants",
        "As of March 31, 2026, employees had no outstanding warrants.",
        measurement_date=date(2026, 3, 31),
    )


def _automatic_fixture(
    tmp_path,
    *,
    annual_suffix="",
    proxy_suffix="",
    direct=False,
    direct_statement="The Company does not have any equity compensation plans or arrangements.",
    direct_award_status="No equity awards remain outstanding as of December 31, 2025.",
):
    snapshot = _original(2025)
    content = FilesystemContentStore(tmp_path / "content")
    artifacts = ArtifactStore(tmp_path / "artifacts")
    annual_text = (
        "Not applicable, as we do not have any compensation plans under which "
        "our equity securities are authorized for issuance. "
        "We have not issued, awarded, granted, or entered into any stock-based "
        "payment agreements since April 29, 1999, and no such expense was "
        "recognized in fiscal years 2025 and 2024. "
        "No equity awards remain outstanding. " + annual_suffix
    )
    if direct:
        annual_text = (
            "ITEM 12 - Security Ownership of Certain Beneficial Owners and Management. "
            + direct_statement
            + " "
            "ITEM 13 - Certain Relationships and Related Transactions. " + annual_suffix
        )
    proxy_text = (
        "As of December 31, 2025. "
        "The 1999 Stock Incentive Plan expired by its own terms. "
        "No stock options remain outstanding and no additional stock options "
        "or restricted stock may be granted thereunder. " + proxy_suffix
    )
    if direct:
        proxy_text = (
            "As of December 31, 2025. The Company does not provide stock awards, option awards, "
            "other long-term incentive plan awards or defined benefit pension "
            "or non-qualified deferred compensation to its executive officers. "
            + direct_award_status
            + proxy_suffix
        )
    plan_text = (
        "1999 Stock Incentive Plan. The plan has terminated by its terms. "
        "No shares of Common Stock are reserved for future issuance under the plan."
    )
    rows = (
        (
            snapshot.sec_integrity_evidence.accession_number,
            "10-K",
            "2026-02-01",
            annual_text,
        ),
        ("0000000001-26-000002", "DEF 14A", "2026-02-15", proxy_text),
        ("0000000001-10-000001", "S-8 POS", "2010-03-10", plan_text),
    )
    if direct:
        rows = rows[:2]
    records = []
    for accession, form, day, text in rows:
        raw = ("<html><body>" + text + "</body></html>").encode()
        digest = content.put(raw, media_type="text/html")
        available = datetime.fromisoformat(day).replace(tzinfo=UTC)
        record = snapshot.source_records[0].model_copy(
            update={
                "source_id": "sec-filing"
                if form == "10-K"
                else "sec-equity-award-coverage-v3",
                "uri": f"https://www.sec.gov/Archives/edgar/data/1/{accession.replace('-', '')}/original.htm",
                "accession_number": accession,
                "form": form,
                "media_type": "text/html",
                "content_hash": digest,
                "filed_at": available,
                "available_at": available,
            }
        )
        records.append(record)
    submissions = {
        "cik": "0000000001",
        "filings": {
            "files": [],
            "recent": {
                "accessionNumber": [row[0] for row in rows],
                "form": [row[1] for row in rows],
                "filingDate": [row[2] for row in rows],
                "acceptanceDateTime": [row[2] + "T00:00:00Z" for row in rows],
                "primaryDocument": ["original.htm"] * len(rows),
                "isXBRL": [1] + [0] * (len(rows) - 1),
            },
        },
    }
    submission_hash = content.put(
        canonical_bytes(submissions), media_type="application/json"
    )
    records.append(
        records[0].model_copy(
            update={
                "source_id": "sec-submissions",
                "role": SourceRole.ACQUISITION,
                "uri": "https://data.sec.gov/submissions/CIK0000000001.json",
                "content_hash": submission_hash,
                "media_type": "application/json",
            }
        )
    )
    integrity = snapshot.sec_integrity_evidence.model_copy(
        update={
            "raw_content_hash": records[0].content_hash,
            "normalized_content_hash": records[0].content_hash,
            "parser_input_hash": records[0].content_hash,
            "archive_member_hash": records[0].content_hash,
        }
    )
    snapshot = _changed(
        snapshot, source_records=tuple(records), sec_integrity_evidence=integrity
    )
    fact = _fact("common_shares_outstanding", 2025, "100", instant=True)
    fact = fact.model_copy(
        update={
            "security_id": snapshot.identity.security_id,
            "source": fact.source.model_copy(
                update={
                    "content_hash": records[0].content_hash,
                    "accession_number": records[0].accession_number,
                }
            ),
        }
    )
    return SimpleNamespace(
        snapshot=snapshot, facts=(fact,), content=content, artifacts=artifacts
    )


def _produce(fixture):
    return produce_automatic_empty_award_coverage(
        fixture.snapshot,
        facts=fixture.facts,
        artifacts=fixture.artifacts,
        content=fixture.content,
    )


def test_automatic_producer_and_release_verifier_reproduce_same_source_rules(tmp_path):
    fixture = _automatic_fixture(tmp_path)
    ref, inventory, coverage = _produce(fixture)
    assert inventory.instruments == ()
    assert (
        sha256(fixture.artifacts.read(ref.artifact_id)).hexdigest() == ref.content_hash
    )
    verify_empty_award_coverage(
        coverage,
        inventory=inventory,
        snapshot=fixture.snapshot,
        artifacts=fixture.artifacts,
        trust_roots=None,
        released_facts=fixture.facts,
    )
    assert _produce(fixture) == (ref, inventory, coverage)


@pytest.mark.parametrize(
    "policy_digest",
    (
        "4bc3d002010458fb83eb451252e56b80406f7147e43376bea51451f0d66f8d30",
        "047d5f56ad5bdb74430e37006f53f313aa173aabbacd97753959bd8d6e2a6db3",
    ),
)
def test_prior_coverage_replays_through_the_same_award_owner(tmp_path, policy_digest):
    fixture = _automatic_fixture(tmp_path)
    _, inventory, coverage = _produce(fixture)
    coverage = coverage.model_copy(update={"policy_digest": policy_digest})

    verify_empty_award_coverage(
        coverage,
        inventory=inventory,
        snapshot=fixture.snapshot,
        artifacts=fixture.artifacts,
        trust_roots=None,
        released_facts=fixture.facts,
    )


def test_producer_refuses_retained_unselected_v3_filing_before_publication(tmp_path):
    fixture = _automatic_fixture(tmp_path, direct=True)
    extra_raw = b"<html><body>Quarterly operating update with no award disclosures.</body></html>"
    extra_hash = fixture.content.put(extra_raw, media_type="text/html")
    template = next(
        record
        for record in fixture.snapshot.source_records
        if record.source_id == "sec-equity-award-coverage-v3"
    )
    extra = template.model_copy(
        update={
            "uri": "https://www.sec.gov/Archives/edgar/data/1/000000000126000003/extra.htm",
            "accession_number": "0000000001-26-000003",
            "form": "8-K",
            "content_hash": extra_hash,
            "filing_date": date(2026, 2, 20),
            "filed_at": datetime(2026, 2, 20, tzinfo=UTC),
            "available_at": datetime(2026, 2, 20, tzinfo=UTC),
            "captured_at": datetime(2026, 2, 20, tzinfo=UTC),
        }
    )
    fixture.snapshot = _changed(
        fixture.snapshot,
        source_records=(*fixture.snapshot.source_records, extra),
    )

    with pytest.raises(DilutionError) as error:
        _produce(fixture)

    assert error.value.code == "DILUTION_COVERAGE_FILINGS_INCOMPLETE"


@pytest.mark.parametrize(
    "suffix,code",
    [
        (
            '<style>.hidden{display:none}</style><p class="hidden">No equity awards remain outstanding.</p>',
            "DILUTION_COVERAGE_HIDDEN_DISCLOSURE_UNSUPPORTED",
        ),
        (
            "No stock options except 5,000 remain outstanding.",
            "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT",
        ),
    ],
)
def test_producer_refuses_hidden_or_excepted_awards(tmp_path, suffix, code):
    fixture = _automatic_fixture(tmp_path, proxy_suffix=suffix)
    with pytest.raises(DilutionError) as error:
        _produce(fixture)
    assert error.value.code == code


@pytest.mark.parametrize("change", ["plan", "submissions", "cutoff", "policy"])
def test_release_verifier_refuses_incomplete_or_shifted_automatic_scope(
    tmp_path, change
):
    fixture = _automatic_fixture(tmp_path)
    _, inventory, coverage = _produce(fixture)
    if change == "plan":
        coverage = coverage.model_copy(
            update={"source_scope": coverage.source_scope[1:]}
        )
        expected = "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH"
    elif change == "submissions":
        coverage = coverage.model_copy(update={"submission_scope_sources": ()})
        expected = "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISMATCH"
    elif change == "cutoff":
        coverage = coverage.model_copy(
            update={"valuation_timestamp": datetime(2026, 3, 2, tzinfo=UTC)}
        )
        expected = "DILUTION_COVERAGE_SCOPE_MISMATCH"
    else:
        coverage = coverage.model_copy(update={"policy_digest": "0" * 64})
        expected = "DILUTION_COVERAGE_POLICY_MISMATCH"
    with pytest.raises(DilutionError) as error:
        verify_empty_award_coverage(
            coverage,
            inventory=inventory,
            snapshot=fixture.snapshot,
            artifacts=fixture.artifacts,
            trust_roots=None,
            released_facts=fixture.facts,
        )
    assert error.value.code == expected


def test_direct_issuer_wide_no_arrangements_replays_without_inventing_plan(tmp_path):
    fixture = _automatic_fixture(tmp_path, direct=True)
    ref, inventory, coverage = _produce(fixture)
    assert coverage.covered_plans == ()
    assert (
        coverage.evidence[0].rule_id
        == "issuer-wide-no-equity-compensation-arrangements-v1"
    )
    assert len(coverage.source_scope) == 2
    verify_empty_award_coverage(
        coverage,
        inventory=inventory,
        snapshot=fixture.snapshot,
        artifacts=fixture.artifacts,
        trust_roots=None,
        released_facts=fixture.facts,
    )
    assert _produce(fixture) == (ref, inventory, coverage)


def test_direct_no_arrangements_requires_dated_outstanding_award_status(tmp_path):
    fixture = _automatic_fixture(tmp_path, direct=True, direct_award_status="")

    with pytest.raises(DilutionError) as error:
        _produce(fixture)

    assert error.value.code == "DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED"


def test_direct_issuer_wide_absence_cannot_hide_current_awards(tmp_path):
    fixture = _automatic_fixture(
        tmp_path, direct=True, proxy_suffix="5,000 stock options remain outstanding."
    )
    with pytest.raises(DilutionError) as error:
        _produce(fixture)
    assert error.value.code == "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT"


@pytest.mark.parametrize(
    "statement",
    [
        "The Company does not have any equity compensation plans or arrangements for executive officers.",
        "Historically, the Company does not have any equity compensation plans or arrangements.",
        "The Company does not have any equity compensation plans or arrangements, except legacy stock awards.",
    ],
)
def test_direct_rule_does_not_promote_qualified_absence(tmp_path, statement):
    fixture = _automatic_fixture(tmp_path, direct=True, direct_statement=statement)
    with pytest.raises(DilutionError) as error:
        _produce(fixture)
    assert error.value.code == "DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED"


@pytest.mark.parametrize(
    "suffix",
    [
        "However, 500 RSUs remain outstanding.",
        "There were 500 unvested performance stock awards at year-end.",
        "The Company maintains its 2024 equity compensation plan for employees.",
        "The Company has an equity compensation arrangement for employees.",
        "An equity incentive plan covers employees.",
        "Employees participate in a share-based compensation plan.",
        "Stock-based compensation expense was recognized this year.",
        "Employees participate in a stock purchase plan.",
    ],
)
def test_direct_rule_refuses_other_current_award_wording(tmp_path, suffix):
    fixture = _automatic_fixture(tmp_path, direct=True, annual_suffix=suffix)
    with pytest.raises(DilutionError) as error:
        _produce(fixture)
    assert error.value.code == "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT"


def test_direct_rule_refuses_nonzero_original_bound_award_fact(tmp_path):
    fixture = _automatic_fixture(tmp_path, direct=True)
    common = fixture.facts[0]
    award = common.model_copy(
        update={
            "fact_id": "current-nonzero-award",
            "normalized_field": "equity_award_quantity",
            "value": Decimal(5),
        }
    )
    fixture.facts = (*fixture.facts, award)
    with pytest.raises(DilutionError) as error:
        _produce(fixture)
    assert error.value.code == "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT"
