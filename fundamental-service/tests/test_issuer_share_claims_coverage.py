from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
import json
from typing import cast

import pytest
from pydantic import ValidationError

from fundamental_service.contracts import PeriodType, SourceRole
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.equity_coverage import (
    AwardSubmissionScopeSourceV1,
    _absence_passage_matches,
    _has_conflicting_claim_disclosure,
    verify_issuer_wide_share_claims_coverage,
    visible_disclosure_text,
)
from fundamental_service.equity_dilution import DilutionError
from fundamental_service.equity_coverage import (
    CoverageDisclosureV1,
    IssuerWideShareClaimsCoverageV1,
    ShareClaimCategory,
    ShareClaimCategoryCoverageV1,
    ShareClaimFactRefV1,
    SHARE_CLAIM_CATEGORIES,
)
from fundamental_service.facts import canonical_fact_digest
from fundamental_service.replay import ArtifactStore
from test_postgres_metadata import _snapshot
from test_valuation_preparation import _facts

ISSUER_ID = "0000019871"
SECURITY_ID = "CVR"
MEASUREMENT_DATE = date(2026, 9, 30)
CUTOFF = datetime(2026, 12, 26, 8, 30, 40, 918930, tzinfo=UTC)
SOURCE = ArtifactRefV1(
    artifact_id="sec-filing:" + "a" * 64,
    content_hash="a" * 64,
    media_type="text/html",
    role="issuer-wide-share-claims-source-v1",
)
SUBMISSIONS_SOURCE = ArtifactRefV1(
    artifact_id="sec-submissions:" + "d" * 64,
    content_hash="d" * 64,
    media_type="application/json",
    role="empty-award-submission-scope-v1",
)


def _absence(category: ShareClaimCategory) -> ShareClaimCategoryCoverageV1:
    statements = {
        "convertible_instruments": "No convertible instruments were outstanding",
        "equity_awards": "No equity awards were outstanding",
        "other_share_claims": "No other share claims were outstanding",
        "other_share_classes": (
            "No shares of any other class of capital stock were outstanding"
        ),
        "rights": "No subscription rights were outstanding",
        "warrants": "No warrants were outstanding",
    }
    passage = f"{statements[category]} as of September 30, 2026."
    rule_id = f"issuer-wide-no-{category}-at-measurement-date-v1"
    return ShareClaimCategoryCoverageV1(
        category=category,
        disposition="explicit_absence",
        rule_id=rule_id,
        disclosures=(
            CoverageDisclosureV1(
                source=SOURCE,
                section="capitalization",
                start=0,
                end=len(passage),
                passage_sha256=sha256(passage.encode()).hexdigest(),
                original_location=f"capitalization disclosure for {category}",
            ),
        ),
    )


def _complete_empty_claims() -> IssuerWideShareClaimsCoverageV1:
    common_share_coverage = ShareClaimCategoryCoverageV1(
        category="common_shares_outstanding",
        disposition="enumerated",
        fact_refs=(
            ShareClaimFactRefV1(fact_id="q3-common-share-fact", fact_digest="c" * 64),
        ),
    )
    categories = tuple(
        common_share_coverage
        if category == "common_shares_outstanding"
        else _absence(cast(ShareClaimCategory, category))
        for category in SHARE_CLAIM_CATEGORIES
    )
    return IssuerWideShareClaimsCoverageV1(
        issuer_id=ISSUER_ID,
        security_id=SECURITY_ID,
        currency="USD",
        measurement_date=MEASUREMENT_DATE,
        valuation_timestamp=CUTOFF,
        snapshot_manifest_digest="b" * 64,
        common_shares_fact_digest="c" * 64,
        source_refs=(SOURCE,),
        submission_scope_sources=(
            AwardSubmissionScopeSourceV1(
                source=SUBMISSIONS_SOURCE,
                source_id="sec-submissions",
                uri="https://data.sec.gov/submissions/CIK0000019871.json",
                captured_at=CUTOFF,
            ),
        ),
        categories=categories,
    )


def _release_bound_fixture(
    tmp_path,
    *,
    source_text=None,
    appended_text="",
    unresolved_categories=(),
    measurement_date=MEASUREMENT_DATE,
):
    date_text = (
        f"{measurement_date.strftime('%B')} {measurement_date.day}, "
        f"{measurement_date.year}"
    )
    source_text = source_text or (
        f"No convertible instruments were outstanding as of {date_text}. "
        f"No equity awards were outstanding as of {date_text}. "
        f"No other share claims were outstanding as of {date_text}. "
        f"No shares of any other class of capital stock were outstanding as of {date_text}. "
        f"No subscription rights were outstanding as of {date_text}. "
        f"No warrants were outstanding as of {date_text}."
    )
    raw = (source_text + appended_text).encode()
    digest = sha256(raw).hexdigest()
    snapshot = _snapshot(
        "issuer-share-claims",
        valuation_timestamp=CUTOFF,
    )
    submission_bytes = (
        b'{"cik":1,"filings":{"recent":{"accessionNumber":'
        b'["0000000001-26-000001"],"filingDate":["2026-11-06"],'
        b'"acceptanceDateTime":["2026-11-06T12:00:00.000Z"],'
        b'"form":["10-Q"],"primaryDocument":["example.htm"],'
        b'"isXBRL":[1],"isInlineXBRL":[1],"reportDate":["'
        + measurement_date.isoformat().encode()
        + b'"]},'
        b'"files":[]}}'
    )
    submission_digest = sha256(submission_bytes).hexdigest()
    source_record = snapshot.source_records[0].model_copy(
        update={
            "source_id": "sec-filing",
            "uri": (
                "https://www.sec.gov/Archives/edgar/data/1/"
                "000000000126000001/example.htm"
            ),
            "role": SourceRole.FILING,
            "content_hash": digest,
            "media_type": "text/html",
            "available_at": datetime(2026, 11, 6, tzinfo=UTC),
            "captured_at": datetime(2026, 12, 20, tzinfo=UTC),
            "accession_number": "0000000001-26-000001",
            "form": "10-Q",
        }
    )
    submission_record = snapshot.source_records[0].model_copy(
        update={
            "source_id": "sec-submissions",
            "uri": "https://data.sec.gov/submissions/CIK0000000001.json",
            "role": SourceRole.ACQUISITION,
            "content_hash": submission_digest,
            "media_type": "application/json",
            "available_at": datetime(2026, 11, 6, tzinfo=UTC),
            "captured_at": datetime(2026, 12, 20, tzinfo=UTC),
            "accession_number": None,
            "form": None,
        }
    )
    snapshot = snapshot.model_copy(
        update={
            "source_records": (source_record, submission_record),
            "captured_at": datetime(2026, 12, 20, tzinfo=UTC),
            "manifest_digest": "b" * 64,
        }
    )
    artifacts = ArtifactStore(tmp_path / "artifacts")
    record = artifacts.put_bytes_with_receipt(
        "issuer-share-claims-source",
        raw,
        media_type="text/html",
    ).artifact
    source_ref = ArtifactRefV1(
        artifact_id=record.artifact_id,
        content_hash=record.content_hash,
        media_type=record.media_type,
        role="issuer-wide-share-claims-source-v1",
    )
    submission_artifact = artifacts.put_bytes_with_receipt(
        "issuer-share-claims-submissions",
        submission_bytes,
        media_type="application/json",
    ).artifact
    submission_ref = ArtifactRefV1(
        artifact_id=submission_artifact.artifact_id,
        content_hash=submission_artifact.content_hash,
        media_type=submission_artifact.media_type,
        role="empty-award-submission-scope-v1",
    )
    text = visible_disclosure_text(raw)
    categories = tuple(
        (
            ShareClaimCategoryCoverageV1(
                category="common_shares_outstanding",
                disposition="enumerated",
                fact_refs=(
                    ShareClaimFactRefV1(
                        fact_id="q3-common-shares", fact_digest="c" * 64
                    ),
                ),
            )
            if category == "common_shares_outstanding"
            else ShareClaimCategoryCoverageV1(
                category=category,
                disposition="unresolved",
            )
            if category in unresolved_categories
            else ShareClaimCategoryCoverageV1(
                category=category,
                disposition="explicit_absence",
                rule_id=f"issuer-wide-no-{category}-at-measurement-date-v1",
                disclosures=(
                    CoverageDisclosureV1(
                        source=source_ref,
                        section="capitalization",
                        start=0,
                        end=len(text),
                        passage_sha256=sha256(text.encode()).hexdigest(),
                        original_location="all-holder claim coverage in the 10-Q",
                    ),
                ),
            )
        )
        for category in SHARE_CLAIM_CATEGORIES
    )
    share_fact = next(
        fact
        for fact in _facts()
        if fact.normalized_field == "common_shares_outstanding"
    )
    share_fact = share_fact.model_copy(
        update={
            "fact_id": "q3-common-shares",
            "issuer_id": snapshot.identity.issuer_id,
            "security_id": snapshot.identity.security_id,
            "value": Decimal(966132),
            "period_start": None,
            "period_end": measurement_date,
            "instant": measurement_date,
            "as_of": datetime(
                measurement_date.year,
                measurement_date.month,
                measurement_date.day,
                tzinfo=UTC,
            ),
            "available_at": datetime(2026, 11, 6, tzinfo=UTC),
            "source": share_fact.source.model_copy(
                update={
                    "source_url": source_record.uri,
                    "content_hash": digest,
                    "source_role": SourceRole.FILING,
                    "captured_at": source_record.captured_at,
                    "available_at": source_record.available_at,
                    "filed_at": source_record.available_at,
                    "accession_number": source_record.accession_number,
                }
            ),
            "context": share_fact.context.model_copy(
                update={
                    "instant": measurement_date,
                    "start_date": None,
                    "end_date": None,
                    "period_type": PeriodType.INSTANT,
                    "entity_scope": snapshot.identity.issuer_id,
                    "consolidation_scope": "consolidated",
                }
            ),
        }
    )
    coverage = IssuerWideShareClaimsCoverageV1(
        issuer_id=snapshot.identity.issuer_id,
        security_id=snapshot.identity.security_id,
        currency=snapshot.identity.currency,
        measurement_date=measurement_date,
        valuation_timestamp=CUTOFF,
        snapshot_manifest_digest=snapshot.manifest_digest,
        common_shares_fact_digest=canonical_fact_digest(share_fact),
        source_refs=(source_ref,),
        submission_scope_sources=(
            AwardSubmissionScopeSourceV1(
                source=submission_ref,
                source_id="sec-submissions",
                uri=submission_record.uri,
                captured_at=submission_record.captured_at,
            ),
        ),
        categories=tuple(
            item.model_copy(
                update={
                    "fact_refs": (
                        ShareClaimFactRefV1(
                            fact_id=share_fact.fact_id,
                            fact_digest=canonical_fact_digest(share_fact),
                        ),
                    ),
                }
            )
            if item.category == "common_shares_outstanding"
            else item
            for item in categories
        ),
    )
    return coverage, snapshot, artifacts, (share_fact,)


def test_complete_claims_coverage_requires_all_holder_categories():
    coverage = _complete_empty_claims()

    assert coverage.coverage_status == "complete"
    assert tuple(item.category for item in coverage.categories) == tuple(
        sorted(SHARE_CLAIM_CATEGORIES)
    )

    with pytest.raises(ValidationError, match="every share-claims category"):
        IssuerWideShareClaimsCoverageV1.model_validate(
            {
                **coverage.model_dump(),
                "categories": coverage.categories[:-1],
            }
        )


def test_unknown_category_keeps_complete_all_holder_coverage_partial():
    coverage = _complete_empty_claims()
    categories = tuple(
        item.model_copy(update={"disposition": "unresolved", "rule_id": None})
        if item.category == "convertible_instruments"
        else item
        for item in coverage.categories
    )

    partial = IssuerWideShareClaimsCoverageV1.model_validate(
        {**coverage.model_dump(), "categories": categories}
    )

    assert partial.coverage_status == "partial"


def test_explicit_absence_requires_dated_source_passage():
    coverage = _complete_empty_claims()
    categories = tuple(
        item.model_copy(update={"disclosures": ()})
        if item.category == "warrants"
        else item
        for item in coverage.categories
    )

    with pytest.raises(ValidationError, match="absence witness"):
        IssuerWideShareClaimsCoverageV1.model_validate(
            {**coverage.model_dump(), "categories": categories}
        )


def test_complete_absence_coverage_replays_exact_retained_source_and_share_fact(
    tmp_path,
):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(tmp_path)

    verify_issuer_wide_share_claims_coverage(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
        released_facts=facts,
    )


def test_release_bound_convertible_absence_replays_paired_no_debt_and_preferred(
    tmp_path,
):
    source_text = (
        "As of September 30, 2026 and 2025 the Company had no debt outstanding. "
        "As of September 30, 2026, there were no preferred shares outstanding."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        source_text=source_text,
        unresolved_categories=(
            "equity_awards",
            "other_share_claims",
            "other_share_classes",
            "rights",
            "warrants",
        ),
    )

    verify_issuer_wide_share_claims_coverage(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
        released_facts=facts,
    )


def test_prior_year_option_count_does_not_conflict_with_current_year_zero():
    passage = (
        "Employee stock options outstanding as of December 31: 2025 2024 "
        "Options outstanding — 5,945."
    )

    assert not _has_conflicting_claim_disclosure(
        "equity_awards",
        passage,
        measurement_date=date(2025, 12, 31),
    )


def test_current_year_option_count_still_conflicts_with_award_absence():
    passage = (
        "Employee stock options outstanding as of December 31: 2025 2024 "
        "Options outstanding 5,945 —."
    )

    assert _has_conflicting_claim_disclosure(
        "equity_awards",
        passage,
        measurement_date=date(2025, 12, 31),
    )


@pytest.mark.parametrize(
    "passage",
    [
        "The Plan expired, and no additional stock options may be granted.",
        "Incentive stock options may be granted to eligible employees under the Plan.",
    ],
    ids=("expired-plan", "plan-permission"),
)
def test_plan_authority_without_outstanding_awards_is_not_a_claim_conflict(passage):
    assert not _has_conflicting_claim_disclosure(
        "equity_awards",
        passage,
        measurement_date=date(2025, 12, 31),
    )


def test_public_share_claims_owner_replays_zero_current_award_comparative_table(
    tmp_path,
):
    source_text = (
        "No convertible instruments were outstanding as of December 31, 2025. "
        "No equity awards were outstanding as of December 31, 2025. "
        "No other share claims were outstanding as of December 31, 2025. "
        "No shares of any other class of capital stock were outstanding as of "
        "December 31, 2025. No subscription rights were outstanding as of "
        "December 31, 2025. No warrants were outstanding as of December 31, "
        "2025. Employee stock options outstanding as of December 31: 2025 2024 "
        "Options outstanding - 5,945. The Plan expired, and no additional stock "
        "options may be granted."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        source_text=source_text,
        measurement_date=date(2025, 12, 31),
    )

    verify_issuer_wide_share_claims_coverage(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
        released_facts=facts,
    )


def test_date_bound_no_debt_and_no_preferred_support_convertible_absence():
    passage = (
        "As of December 31, 2025 and 2024 the Company had no debt outstanding. "
        "As of December 31, 2025, there were no preferred shares outstanding."
    )

    assert _absence_passage_matches(
        "convertible_instruments",
        passage,
        measurement_date=date(2025, 12, 31),
    )


@pytest.mark.parametrize(
    "passage",
    [
        (
            "The Company had no debt outstanding. "
            "As of December 31, 2025, there were no preferred shares outstanding."
        ),
        (
            "As of December 31, 2025 and 2024 the Company had no debt outstanding. "
            "As of December 31, 2024, there were no preferred shares outstanding."
        ),
        ("As of December 31, 2025 and 2024 the Company had no debt outstanding."),
        (
            "For the three months ended December 31, 2025 the Company had no debt "
            "outstanding. As of December 31, 2025, there were no preferred shares "
            "outstanding."
        ),
    ],
    ids=(
        "debt-date-missing",
        "preferred-date-mismatch",
        "preferred-missing",
        "period-flow-is-not-instant",
    ),
)
def test_convertible_absence_requires_both_exact_instant_witnesses(passage):
    assert not _absence_passage_matches(
        "convertible_instruments",
        passage,
        measurement_date=date(2025, 12, 31),
    )


@pytest.mark.parametrize(
    ("award_statement", "warrant_statement", "rejected_category"),
    [
        (
            "No equity awards were outstanding as of September 30, 2026.",
            "As of September 30, 2026, and September 30, 2025, "
            "the Company had no outstanding warrants or options.",
            None,
        ),
        (
            "",
            "As of September 30, 2026, and September 30, 2025, "
            "the Company had no outstanding warrants or options.",
            "equity_awards",
        ),
        (
            "No equity awards were outstanding as of September 30, 2026.",
            "As of September 30, 2025, and September 30, 2024, "
            "the Company had no outstanding warrants or options.",
            "warrants",
        ),
        (
            "No equity awards were outstanding as of September 30, 2026.",
            "As of September 30, 2026, and September 30, 2025, "
            "the Company had no outstanding warrants or options for employees.",
            "warrants",
        ),
        (
            "No equity awards were outstanding as of September 30, 2026.",
            "As of September 30, 2026, and September 30, 2025, "
            "the Company had no outstanding warrants or options except as listed.",
            "warrants",
        ),
    ],
)
def test_comparative_warrant_absence_keeps_award_and_date_scope(
    tmp_path, award_statement, warrant_statement, rejected_category
):
    source_text = (
        "No convertible instruments were outstanding as of September 30, 2026. "
        "No other share claims were outstanding as of September 30, 2026. "
        "No shares of any other class of capital stock were outstanding as of September 30, 2026. "
        "No subscription rights were outstanding as of September 30, 2026. "
        f"{award_statement} {warrant_statement}"
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=source_text
    )

    if rejected_category is None:
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )
        return

    with pytest.raises(
        DilutionError, match=f"explicit absence witness for {rejected_category}"
    ):
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )


def test_silent_category_does_not_replay_as_explicit_absence(tmp_path):
    source_text = (
        "As of September 30, 2026. No equity awards were outstanding. "
        "No other share claims were outstanding. "
        "No shares of any other class of capital stock were outstanding. "
        "No subscription rights were outstanding. "
        "No warrants were outstanding."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=source_text
    )

    with pytest.raises(ValueError, match="explicit absence witness"):
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )


def test_absence_date_must_bind_the_same_statement(tmp_path):
    source_text = (
        "No convertible instruments were outstanding as of September 30, 2026. "
        "No equity awards were outstanding as of September 30, 2026. "
        "No other share claims were outstanding as of September 30, 2026. "
        "No shares of any other class of capital stock were outstanding as of September 30, 2026. "
        "No subscription rights were outstanding as of September 30, 2026. "
        "No warrants were outstanding as of September 29, 2026."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=source_text
    )

    with pytest.raises(ValueError, match="absence witness"):
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )


def test_narrow_officer_absence_does_not_cover_all_holders(tmp_path):
    source_text = (
        "No convertible instruments were outstanding as of September 30, 2026. "
        "No equity awards were outstanding for named executive officers as of September 30, 2026. "
        "No other share claims were outstanding as of September 30, 2026. "
        "No shares of any other class of capital stock were outstanding as of September 30, 2026. "
        "No subscription rights were outstanding as of September 30, 2026. "
        "No warrants were outstanding as of September 30, 2026."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=source_text
    )

    with pytest.raises(ValueError, match="absence witness"):
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )


def test_present_claim_text_in_any_retained_original_conflicts_with_absence(
    tmp_path,
):
    source_text = (
        "No convertible instruments were outstanding as of September 30, 2026. "
        "No equity awards were outstanding as of September 30, 2026. "
        "No other share claims were outstanding as of September 30, 2026. "
        "No shares of any other class of capital stock were outstanding as of September 30, 2026. "
        "No subscription rights were outstanding as of September 30, 2026. "
        "No warrants were outstanding as of September 30, 2026. "
        "The issuer has convertible notes outstanding."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=source_text
    )

    with pytest.raises(ValueError, match="present-claim disclosure"):
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )


def test_zero_preferred_stock_statement_does_not_conflict_with_dated_absence(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " Preferred stock, no par value, 500,000 shares authorized: no ne "
            "outstanding &mdash; &mdash; Common stock, $ 1.00 par value."
        ),
    )

    verify_issuer_wide_share_claims_coverage(
        coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
    )


def test_zero_preferred_stock_statement_does_not_hide_positive_disclosure(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " Preferred stock, no par value, 500,000 shares authorized: none "
            "outstanding &mdash; &mdash; Class B common stock had 100 shares outstanding."
        ),
    )

    with pytest.raises(ValueError, match="present-claim disclosure"):
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )


def test_dated_no_preferred_statement_does_not_conflict_with_single_class_witness(
    tmp_path,
):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " As of September 30, 2026, there were no preferred shares outstanding."
        ),
    )

    verify_issuer_wide_share_claims_coverage(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
        released_facts=facts,
    )


def test_dated_no_preferred_statement_with_positive_count_conflicts(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " As of September 30, 2026, there were no preferred shares outstanding, "
            "but 100 preferred shares were outstanding."
        ),
    )

    with pytest.raises(DilutionError) as error:
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )

    assert error.value.code == "DILUTION_SHARE_CLAIMS_SOURCE_CONFLICT"


def test_current_stock_options_conflict_with_dated_award_absence(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " There were 120 stock options outstanding as of September 30, 2026."
        ),
    )

    with pytest.raises(DilutionError) as error:
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )

    assert error.value.code == "DILUTION_SHARE_CLAIMS_SOURCE_CONFLICT"


def test_positive_preferred_stock_statement_conflicts_with_dated_absence(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        appended_text=(
            " Preferred stock, no par value, 500,000 shares authorized: "
            "100 shares outstanding."
        ),
    )

    with pytest.raises(ValueError, match="present-claim disclosure"):
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )


def test_zero_preferred_stock_statement_cannot_supply_all_class_absence(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        source_text=(
            "No convertible instruments were outstanding as of September 30, 2026. "
            "No equity awards were outstanding as of September 30, 2026. "
            "No other share claims were outstanding as of September 30, 2026. "
            "Preferred stock, no par value, 500,000 shares authorized: "
            "none outstanding &mdash; &mdash;. "
            "No subscription rights were outstanding as of September 30, 2026. "
            "No warrants were outstanding as of September 30, 2026."
        ),
    )

    with pytest.raises(ValueError, match="absence witness"):
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )


def test_no_dilutive_securities_passage_admits_awards_and_keeps_share_classes_open(
    tmp_path,
):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        source_text=(
            "There were no stock options or other potentially dilutive securities "
            "outstanding during the three and nine months ended September 30, 2026. "
            "The dilutive effect for the 2025 periods relates to stock options "
            "that were outstanding during those periods. "
            "Effect of dilution stock options — 4,163 weighted average shares outstanding."
        ),
        unresolved_categories=("other_share_classes",),
    )

    verify_issuer_wide_share_claims_coverage(
        coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
    )

    assert coverage.coverage_status == "partial"
    assert tuple(
        row.category for row in coverage.categories if row.disposition == "unresolved"
    ) == ("other_share_classes",)


@pytest.mark.parametrize(
    "passage",
    [
        (
            "There were no stock options or other potentially dilutive securities "
            "outstanding during the three and nine months ended September 30, 2025."
        ),
        (
            "For the named executive officers, there were no stock options or other "
            "potentially dilutive securities outstanding during the three and nine "
            "months ended September 30, 2026."
        ),
    ],
    ids=("wrong-measurement-date", "named-executive-scope"),
)
def test_no_dilutive_securities_passage_requires_issuer_scope_and_exact_period(
    tmp_path, passage
):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path, source_text=passage
    )

    with pytest.raises(DilutionError) as error:
        verify_issuer_wide_share_claims_coverage(
            coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
        )

    assert error.value.code == "DILUTION_SHARE_CLAIMS_ABSENCE_WITNESS_INVALID"
    assert "convertible_instruments" in str(error.value)


def _balance_sheet_coverage_with_structural_class_rule(
    coverage: IssuerWideShareClaimsCoverageV1,
) -> IssuerWideShareClaimsCoverageV1:
    categories = tuple(
        category.model_copy(
            update={"rule_id": "issuer-wide-balance-sheet-single-common-class-v1"}
        )
        if category.category == "other_share_classes"
        else category
        for category in coverage.categories
    )
    return coverage.model_copy(update={"categories": categories})


def test_complete_balance_sheet_single_common_class_is_an_absence_witness(
    tmp_path,
):
    source_text = (
        "No convertible instruments were outstanding as of September 30, 2026. "
        "No equity awards were outstanding as of September 30, 2026. "
        "No other share claims were outstanding as of September 30, 2026. "
        "No subscription rights were outstanding as of September 30, 2026. "
        "No warrants were outstanding as of September 30, 2026. "
        "Balance Sheets. September 30, December 31, 2026, 2025. "
        "Shareholders' Equity. Common stock, no par value, authorized 15,000,000 "
        "shares; 4,600,003 and 4,583,407 shares issued, respectively. "
        "Additional paid-in capital 2,233,384 and 2,233,384. Retained earnings "
        "4,185,830 and 1,690,980. Less treasury stock, at cost, 150,000 and "
        "100,000 common shares. Total shareholders' equity 16,492,372 and "
        "14,177,893."
    )
    coverage, snapshot, artifacts, facts = _release_bound_fixture(
        tmp_path,
        source_text=source_text,
        unresolved_categories=(),
    )
    coverage = _balance_sheet_coverage_with_structural_class_rule(coverage)

    verify_issuer_wide_share_claims_coverage(
        coverage, snapshot=snapshot, artifacts=artifacts, released_facts=facts
    )


@pytest.mark.parametrize(
    "passage",
    [
        (
            "Condensed Balance Sheets. September 30, December 31, 2026, 2025. "
            "Shareholders' Equity. Common stock, no par value, 4,583,407 shares "
            "issued. Total liabilities and equity 24,509,409."
        ),
        (
            "Condensed Balance Sheets. September 30, December 31, 2025, 2024. "
            "Shareholders' Equity. Common stock, no par value, 4,583,407 shares "
            "issued. Total shareholders' equity 14,177,893."
        ),
        (
            "Condensed Balance Sheets. September 30, December 31, 2026, 2025. "
            "Shareholders' Equity. Common stock, 4,583,407 shares issued. "
            "Preferred stock, 100 shares issued. Total shareholders' equity "
            "14,177,893."
        ),
        (
            "Condensed Balance Sheets. September 30, December 31, 2026, 2025. "
            "Shareholders' Equity. Class A common stock and Class B common stock "
            "were issued. Total shareholders' equity 14,177,893."
        ),
        (
            "Condensed Balance Sheets. September 30, December 31, 2026, 2025. "
            "Shareholders' Equity. Common stock, no par value, authorized "
            "15,000,000 shares; 4,600,003 and 4,583,407 shares issued, "
            "respectively. Additional paid-in capital 2,233,384 and 2,233,384. "
            "Retained earnings 4,185,830 and 1,690,980. Total shareholders' "
            "equity 16,492,372 and 14,177,893."
        ),
    ],
    ids=(
        "incomplete-equity-total",
        "wrong-balance-sheet-date",
        "preferred",
        "second-common-class",
        "condensed-balance-sheet",
    ),
)
def test_balance_sheet_class_absence_witness_rejects_incomplete_or_conflicting_rows(
    passage,
):
    assert not _absence_passage_matches(
        "other_share_classes", passage, measurement_date=MEASUREMENT_DATE
    )


def test_submission_index_post_measurement_filing_must_be_retained(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(tmp_path)
    submission_scope = coverage.submission_scope_sources[0]
    raw_submission = json.loads(artifacts.read(submission_scope.source.artifact_id))
    recent = raw_submission["filings"]["recent"]
    recent["accessionNumber"].append("0000000001-26-000002")
    recent["filingDate"].append("2026-11-20")
    recent["acceptanceDateTime"].append("2026-11-20T12:00:00.000Z")
    recent["form"].append("8-K")
    recent["primaryDocument"].append("follow-up.htm")
    recent["isXBRL"].append(0)
    recent["isInlineXBRL"].append(0)
    recent["reportDate"].append("")
    changed_bytes = json.dumps(
        raw_submission, sort_keys=True, separators=(",", ":")
    ).encode()
    changed_record = artifacts.put_bytes_with_receipt(
        "issuer-share-claims-submissions-with-unretained-filing",
        changed_bytes,
        media_type="application/json",
    ).artifact
    changed_ref = ArtifactRefV1(
        artifact_id=changed_record.artifact_id,
        content_hash=changed_record.content_hash,
        media_type=changed_record.media_type,
        role="empty-award-submission-scope-v1",
    )
    source_record = snapshot.source_records[-1].model_copy(
        update={"content_hash": changed_record.content_hash}
    )
    changed_snapshot = snapshot.model_copy(
        update={
            "source_records": (*snapshot.source_records[:-1], source_record),
            "manifest_digest": "d" * 64,
        }
    )
    changed_coverage = IssuerWideShareClaimsCoverageV1.model_validate(
        {
            **coverage.model_dump(),
            "snapshot_manifest_digest": changed_snapshot.manifest_digest,
            "submission_scope_sources": (
                submission_scope.model_copy(update={"source": changed_ref}),
            ),
        }
    )

    with pytest.raises(DilutionError) as error:
        verify_issuer_wide_share_claims_coverage(
            changed_coverage,
            snapshot=changed_snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )

    assert error.value.code == "DILUTION_SHARE_CLAIMS_FILINGS_INCOMPLETE"


def test_submission_index_captured_after_cutoff_cannot_authorize_coverage(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(tmp_path)
    submission_scope = coverage.submission_scope_sources[0]
    record = snapshot.source_records[-1]
    after_cutoff = CUTOFF.replace(day=27)
    changed_record = record.model_copy(
        update={"available_at": after_cutoff, "captured_at": after_cutoff}
    )
    changed_snapshot = snapshot.model_copy(
        update={
            "source_records": (*snapshot.source_records[:-1], changed_record),
            "captured_at": after_cutoff,
            "manifest_digest": "e" * 64,
        }
    )
    changed_coverage = IssuerWideShareClaimsCoverageV1.model_validate(
        {
            **coverage.model_dump(),
            "snapshot_manifest_digest": changed_snapshot.manifest_digest,
            "submission_scope_sources": (
                submission_scope.model_copy(update={"captured_at": after_cutoff}),
            ),
        }
    )

    with pytest.raises(DilutionError) as error:
        verify_issuer_wide_share_claims_coverage(
            changed_coverage,
            snapshot=changed_snapshot,
            artifacts=artifacts,
            released_facts=facts,
        )

    assert error.value.code == "DILUTION_SHARE_CLAIMS_SUBMISSIONS_AFTER_CUTOFF"


def test_absence_witness_does_not_hide_conflicting_nonzero_facts(tmp_path):
    coverage, snapshot, artifacts, facts = _release_bound_fixture(tmp_path)
    common_share_fact = facts[0]
    nonzero_convertible_fact = common_share_fact.model_copy(
        update={
            "fact_id": "convertible-instruments-nonzero",
            "normalized_field": "convertible_instruments",
            "value": Decimal(1),
        }
    )
    zero_convertible_fact = common_share_fact.model_copy(
        update={
            "fact_id": "convertible-instruments-zero",
            "normalized_field": "convertible_instruments",
            "value": Decimal(0),
        }
    )

    with pytest.raises(ValueError, match="absence witness"):
        verify_issuer_wide_share_claims_coverage(
            coverage,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=(
                common_share_fact,
                nonzero_convertible_fact,
                zero_convertible_fact,
            ),
        )
