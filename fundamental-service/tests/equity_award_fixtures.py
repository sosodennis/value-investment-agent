"""Synthetic release fixtures; these identities never authorize real evidence."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from fundamental_service.contracts import (
    CanonicalFactV1,
    PeriodType,
    QualityStatus,
    SourceProvenanceV1,
    SourceRole,
    TraceV1,
    XbrlContextV1,
)
from fundamental_service.equity_award_evidence import EquityDilutionEvidenceV1
from fundamental_service.equity_dilution import (
    EquityAwardInventoryV1,
    RestrictedStockAwardV1,
    StockOptionAwardV1,
    TreasuryStockPolicyV1,
)
from fundamental_service.quote_sources import select_nasdaq_historical_close
from fundamental_service.serialization import canonical_bytes


def publish_empty_award_review(dilution, snapshot, source_bytes, artifacts):
    """Synthetic independent review used only by owner boundary tests."""
    from hashlib import sha256
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from fundamental_service.data_releases import ArtifactRefV1
    from fundamental_service.equity_coverage import (
        CoverageDisclosureV1,
        EMPTY_AWARD_COVERAGE_ROLE,
        EmptyAwardCoverageStatementV1,
        ReviewedAwardPlanV1,
        sign_empty_award_coverage,
        visible_disclosure_text,
    )
    from fundamental_service.serialization import sha256_digest
    from test_release_runner import _candidate

    roots = _candidate()[-1]
    original = artifacts.put_bytes_with_receipt(
        "synthetic-empty-award-original", source_bytes, media_type="text/html"
    ).artifact
    original_ref = ArtifactRefV1(
        artifact_id=original.artifact_id,
        content_hash=original.content_hash,
        media_type=original.media_type,
        role="empty-award-original-v1",
    )
    passage = visible_disclosure_text(source_bytes)
    disclosures = tuple(
        CoverageDisclosureV1(
            source=original_ref,
            section=section,
            start=0,
            end=len(passage),
            passage_sha256=sha256(passage.encode()).hexdigest(),
            original_location="Synthetic test disclosure, no real issuer evidence",
        )
        for section in (
            "capitalization",
            "equity_compensation",
            "award_terms",
            "subsequent_events",
            "exhibit_inventory",
        )
    )
    statement = EmptyAwardCoverageStatementV1(
        inventory=dilution.inventory,
        valuation_timestamp=snapshot.valuation_timestamp,
        original_integrity_digests=(sha256_digest(snapshot.sec_integrity_evidence),),
        source_refs=(original_ref,),
        disclosures=disclosures,
        issuer_wide_scope_disclosure=next(
            item for item in disclosures if item.section == "equity_compensation"
        ),
        reviewed_plans=(
            ReviewedAwardPlanV1(
                plan_id="Synthetic 1999 Stock Incentive Plan",
                disposition="no_outstanding_modeled_awards",
                citations=(
                    next(item for item in disclosures if item.section == "award_terms"),
                ),
            ),
        ),
        reviewed_amendment_accessions=(),
        disposition="confirmed_empty",
        rationale="Synthetic complete empty inventory fixture",
        author_id="fixture-author",
        reviewer_id="mapping-reviewer",
        reviewed_at=snapshot.captured_at,
    )
    review = sign_empty_award_coverage(
        statement,
        private_key=Ed25519PrivateKey.from_private_bytes(
            b"reviewer-key".ljust(32, b"0")
        ),
        trust_roots=roots,
    )
    record = artifacts.put_with_receipt(
        "synthetic-empty-review-" + sha256_digest(review), review
    ).artifact
    ref = ArtifactRefV1(
        artifact_id=record.artifact_id,
        content_hash=record.content_hash,
        media_type=record.media_type,
        role=EMPTY_AWARD_COVERAGE_ROLE,
    )
    return dilution.model_copy(update={"empty_award_coverage_ref": ref}), (
        ref,
        original_ref,
    )


def quote_source_payload(snapshot):
    day = snapshot.valuation_timestamp.astimezone(
        ZoneInfo("America/New_York")
    ).date() - timedelta(days=1)
    return {
        "synthetic-test-only": True,
        "data": {
            "symbol": snapshot.identity.security_id,
            "totalRecords": 1,
            "tradesTable": {
                "headers": {"date": "Date", "close": "Close/Last"},
                "rows": [{"date": day.strftime("%m/%d/%Y"), "close": "$10"}],
            },
        },
        "status": {"rCode": 200, "bCodeMessage": None, "developerMessage": None},
    }


def quote_source_bytes(snapshot):
    return canonical_bytes(quote_source_payload(snapshot))


def award_evidence(snapshot, *, option_price_concept=None):
    instant = datetime(2025, 12, 31, tzinfo=timezone.utc)
    available = datetime(2026, 2, 1, tzinfo=timezone.utc)
    source = max(snapshot.source_records, key=lambda item: item.available_at)
    facts = []
    rows = (
        ("equity_award_quantity", "10", "xbrli:shares", None),
        ("equity_award_unrecognized_compensation", "0", "iso4217:USD", "USD"),
    )
    if option_price_concept is not None:
        rows += (
            ("equity_award_exercise_price", "8", "iso4217:USD/xbrli:shares", "USD"),
        )
    for role, value, unit, currency in rows:
        concept = (
            option_price_concept
            if role == "equity_award_exercise_price"
            else "us-gaap:" + role
        )
        facts.append(
            CanonicalFactV1(
                contract_version="fundamental.v1",
                fact_id=role + ":" + snapshot.snapshot_id,
                issuer_id=snapshot.identity.issuer_id,
                security_id=snapshot.identity.security_id,
                concept=concept,
                normalized_field=role,
                value=Decimal(value),
                unit=unit,
                scale=0,
                currency=currency,
                period_end=instant.date(),
                instant=instant.date(),
                context=XbrlContextV1(
                    concept_qname=concept,
                    period_type=PeriodType.INSTANT,
                    instant=instant.date(),
                    unit_qname=unit,
                    measure=unit,
                    entity_scope=snapshot.identity.issuer_id,
                    consolidation_scope="consolidated",
                    context_id=role,
                ),
                security_scope=snapshot.identity.security_id,
                as_of=instant,
                available_at=available,
                filed_at=available,
                captured_at=snapshot.valuation_timestamp,
                accession_number=source.accession_number or "0000000001-26-000001",
                filing_version="original",
                taxonomy_version="synthetic-us-gaap-2025",
                source=SourceProvenanceV1(
                    source_url=source.uri,
                    content_hash=source.content_hash,
                    source_role=SourceRole.FILING,
                    captured_at=snapshot.valuation_timestamp,
                    available_at=available,
                    filed_at=available,
                    accession_number=source.accession_number or "0000000001-26-000001",
                    parser_version=snapshot.parser_version,
                    terms_reference="synthetic-test-only",
                ),
                quality=QualityStatus.VERIFIED,
                mapping_decision_id="mapping-" + role,
                mapping_confidence="high",
            )
        )
    observation_date = snapshot.valuation_timestamp.astimezone(
        ZoneInfo("America/New_York")
    ).date() - timedelta(days=1)
    quote = select_nasdaq_historical_close(
        quote_source_bytes(snapshot),
        issuer_id=snapshot.identity.issuer_id,
        security_id=snapshot.identity.security_id,
        source_uri=(
            f"https://api.nasdaq.com/api/quote/{snapshot.identity.security_id}/historical"
            f"?assetclass=stocks&fromdate={observation_date.isoformat()}"
            f"&todate={(observation_date + timedelta(days=1)).isoformat()}&limit=10"
        ),
        observation_date=observation_date,
        captured_at=snapshot.valuation_timestamp,
    )
    return EquityDilutionEvidenceV1(
        snapshot_manifest_digest=snapshot.manifest_digest,
        inventory=EquityAwardInventoryV1(
            issuer_id=snapshot.identity.issuer_id,
            security_id=snapshot.identity.security_id,
            currency="USD",
            period_end=instant.date(),
            complete_inventory=True,
            coverage_evidence=TraceV1(
                source_refs=(source.content_hash,),
                as_of=instant,
                available_at=available,
                captured_at=snapshot.valuation_timestamp,
                description="Synthetic award completeness test; no real review",
            ),
            instruments=(
                StockOptionAwardV1(
                    instrument_id="synthetic-option",
                    quantity=facts[0],
                    unrecognized_compensation=facts[1],
                    exercise_price=facts[2],
                )
                if option_price_concept is not None
                else RestrictedStockAwardV1(
                    instrument_id="synthetic-rsu",
                    quantity=facts[0],
                    unrecognized_compensation=facts[1],
                ),
            ),
        ),
        quote=quote,
        policy=TreasuryStockPolicyV1(
            policy_version="synthetic-treasury-stock-v1",
            max_quote_age_seconds=3 * 86400,
        ),
    )
