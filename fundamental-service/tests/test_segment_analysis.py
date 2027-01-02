"""Original-value controls with synthetic admission references, not release evidence."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.segment_analysis import calculate_segment_analysis
from fundamental_service.segment_contracts import (
    SegmentAvailableMetricV1,
    SegmentAdjustmentV1,
    SegmentBindingV1,
    SegmentCitationV1,
    SegmentConsolidatedDefinitionV1,
    SegmentDefinitionV1,
    SegmentDimensionDefinitionV1,
    SegmentIndustryV1,
    SegmentInputBundleV1,
    SegmentPeriodV1,
    SegmentPolicyV1,
    SegmentReportedFactV1,
    SegmentSourceV1,
    SegmentSetV1,
    SegmentUnavailableFactV1,
    SegmentUnavailableMetricV1,
)
from fundamental_service.statement_contracts import StatementScopeV1

FREEZE = json.loads(
    (
        Path(__file__).parent / "fixtures/segment-analysis/issue502-source-freeze.json"
    ).read_text()
)
ROLES = {
    "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
    "us-gaap:OperatingIncomeLoss": "operating_income",
    "us-gaap:ResearchAndDevelopmentExpense": "research_and_development",
    "us-gaap:OtherGeneralAndAdministrativeExpense": "corporate_expense",
}


def frozen_bundle(issuer: str) -> SegmentInputBundleV1:
    sources = []
    periods: dict[str, SegmentPeriodV1] = {}
    definitions: dict[str, SegmentDefinitionV1] = {}
    facts = []
    citations = []
    selected = [f for f in FREEZE["filings"] if f["issuer_id"] == issuer]
    current = next(f for f in selected if "-24-" in f["accession_number"])
    for filing in selected:
        accession = filing["accession_number"]
        primary = next(s for s in filing["source_records"] if s["uri"].endswith(".htm"))
        source = SegmentSourceV1(
            source_id=filing["primary_sha256"],
            issuer_id=issuer,
            accession_number=accession,
            primary_sha256=filing["primary_sha256"],
            parser_input_sha256=filing["primary_sha256"],
            source_url=primary["uri"],
            filed_at=datetime.fromisoformat(filing["accepted_at"]),
            available_at=datetime.fromisoformat(filing["available_at"]),
            captured_at=datetime.fromisoformat(primary["captured_at"]),
            parser_version="synthetic-admission-reference-only",
            taxonomy_version="us-gaap-2024",
            source_revision=FREEZE["baseline"],
            original_ref=ArtifactRefV1(
                artifact_id="synthetic-original:" + accession,
                content_hash="a" * 64,
                media_type="application/json",
                role="sec-original-validation-v1",
            ),
            disclosure_role=(
                "selected_disclosure" if "-24-" in accession else "separate_original"
            ),
        )
        sources.append(source)
        for narrative in filing["narrative_witnesses"]:
            citations.append(
                SegmentCitationV1(
                    citation_id=narrative["witness_id"],
                    source_id=source.source_id,
                    locator=narrative["xpath"],
                    locator_id=narrative["locator_id"],
                    source_text_sha256=narrative["text_sha256"],
                    summary=narrative["phrase"],
                )
            )
        for raw in filing["facts"]:
            dimensions = tuple(tuple(d) for d in raw["dimensions"])
            name = ";".join(axis + "=" + member for axis, member in dimensions)
            definition_id = accession + ":" + (name or "consolidated")
            fields = dict(
                definition_id=definition_id,
                label=name or "Consolidated",
                version=accession,
                source_id=source.source_id,
                citation_ids=tuple(
                    n["witness_id"] for n in filing["narrative_witnesses"]
                ),
            )
            if dimensions:
                if "StatementBusinessSegmentsAxis" in dimensions[0][0]:
                    kind = (
                        "geographic_reportable_segment"
                        if issuer == "0000320193"
                        else "business_reportable_segment"
                    )
                elif "ProductOrServiceAxis" in dimensions[0][0]:
                    kind = "product_service"
                else:
                    kind = "reconciling_item"
                definition = SegmentDimensionDefinitionV1(
                    **fields, kind=kind, dimensions=dimensions
                )
            else:
                definition = SegmentConsolidatedDefinitionV1(**fields)
            definitions[definition_id] = definition
            start, end = (date.fromisoformat(v) for v in raw["period"])
            period_id = "annual:" + end.isoformat()
            periods[period_id] = SegmentPeriodV1(
                period_id=period_id,
                start=start,
                end=end,
                fiscal_year=end.year,
                fiscal_label="FY" + str(end.year),
            )
            facts.append(
                SegmentReportedFactV1(
                    witness_id=raw["witness_id"],
                    definition_id=definition_id,
                    period_id=period_id,
                    metric=ROLES[raw["concept"]],
                    source_id=source.source_id,
                    locator_id=raw["locator_id"],
                    locator=raw["xpath"],
                    disclosure_basis=(
                        "original_period"
                        if raw["period"][-1] == filing["report_period_end"]
                        else "company_comparative"
                    ),
                    value=Decimal(raw["value"]),
                    unit=raw["unit"],
                    fact=ParsedXbrlFactV1(
                        concept=raw["concept"],
                        context_id=raw["context_id"],
                        value=raw["value"],
                        entity_identifier=issuer,
                        unit=raw["unit"],
                        decimals=raw["decimals"],
                        scale=raw["scale"],
                        period_start=start,
                        period_end=end,
                        dimensions=dimensions,
                        is_numeric=True,
                    ),
                )
            )
    submission = next(s for s in current["source_records"] if s["uri"].endswith(".txt"))
    return SegmentInputBundleV1(
        binding=SegmentBindingV1(
            manifest_digest="b" * 64,
            source_result_digest="c" * 64,
            scope=StatementScopeV1(
                issuer_id=issuer,
                security_id="AAPL" if issuer == "0000320193" else "MSFT",
                security_scope="issuer",
                entity_scope=issuer,
                currency="USD",
                unit="iso4217:USD",
            ),
            cutoff_at=datetime.fromisoformat(FREEZE["cutoff_at"]),
        ),
        policy=SegmentPolicyV1(mapping_digest="d" * 64, executable_digest="e" * 64),
        periods=tuple(sorted(periods.values(), key=lambda p: p.end)),
        sources=tuple(sources),
        definitions=tuple(definitions.values()),
        segment_sets=tuple(
            SegmentSetV1(
                set_id=source.accession_number,
                source_id=source.source_id,
                definition_ids=tuple(
                    d.definition_id
                    for d in definitions.values()
                    if d.source_id == source.source_id
                    and d.kind
                    in {"geographic_reportable_segment", "business_reportable_segment"}
                ),
                citation_ids=tuple(
                    c.citation_id for c in citations if c.source_id == source.source_id
                ),
                operating_adjustments=tuple(
                    SegmentAdjustmentV1(definition_id=f.definition_id, metric=f.metric)
                    for f in facts
                    if f.source_id == source.source_id
                    and f.period_id == "annual:2024-09-28"
                    and f.metric in {"research_and_development", "corporate_expense"}
                ),
            )
            for source in sources
            if source.disclosure_role == "selected_disclosure"
        ),
        facts=tuple(facts),
        citations=tuple(citations),
        industry=SegmentIndustryV1(
            code="3571" if issuer == "0000320193" else "7372",
            source_value="test classification reference",
            source_url=submission["uri"],
            source_sha256=submission["content_hash"],
            locator="SEC-HEADER/FILER/COMPANY DATA/STANDARD INDUSTRIAL CLASSIFICATION",
            available_at=datetime.fromisoformat(current["available_at"]),
            captured_at=datetime.fromisoformat(submission["captured_at"]),
        ),
        disclosure_changes=(),
        claims=(),
        missing_kpis=(),
    )


@pytest.mark.parametrize("issuer", ["0000320193", "0000789019"])
def test_all_frozen_original_decimal_calculations(issuer: str) -> None:
    bundle = frozen_bundle(issuer)
    result = calculate_segment_analysis(bundle)
    definitions = {d.definition_id: d for d in result.definitions}
    periods = {p.period_id: p for p in result.periods}
    actual = {}
    for metric in result.metrics:
        if not isinstance(metric, SegmentAvailableMetricV1):
            continue
        definition = definitions[metric.definition_id]
        member = (
            definition.dimensions[0][1]
            if isinstance(definition, SegmentDimensionDefinitionV1)
            else None
        )
        key = (metric.metric_id, periods[metric.period_id].fiscal_year, member)
        assert key not in actual
        actual[key] = (metric.value, metric.input_ids)
    expected = {
        (item["metric"], item["fiscal_year"], item.get("member")): (
            Decimal(item["value"]),
            tuple(item["inputs"]),
        )
        for item in FREEZE["expected_calculations"]
        if item["issuer_id"] == issuer
    }
    assert actual == expected
    assert result.valuation_eligibility == "not_evaluated"
    assert result.supported_history_threshold is None


def test_apple_fiscal_week_difference_has_no_growth_value() -> None:
    result = calculate_segment_analysis(frozen_bundle("0000320193"))
    growth = [
        metric
        for metric in result.metrics
        if metric.metric_id == "segment_revenue_yoy_growth"
        and metric.period_id == "annual:2024-09-28"
    ]
    assert len(growth) == 5
    assert all(
        isinstance(metric, SegmentUnavailableMetricV1)
        and metric.status == "incomparable"
        and metric.reason_codes == ("fiscal_week_count_differs",)
        for metric in growth
    )


def test_original_version_cannot_fill_missing_company_comparative() -> None:
    bundle = frozen_bundle("0000789019")
    target = next(
        fact
        for fact in bundle.facts
        if "-24-" in fact.witness_id
        and "IntelligentCloudMember" in fact.definition_id
        and fact.metric == "revenue"
        and fact.period_id == "annual:2023-06-30"
    )
    unavailable = SegmentUnavailableFactV1(
        **target.model_dump(exclude={"status", "value", "unit", "fact"}),
        status="source_failure",
        reason_code="disclosed_fact_not_parsed",
    )
    bundle = bundle.model_copy(
        update={
            "facts": tuple(
                unavailable if f.witness_id == target.witness_id else f
                for f in bundle.facts
            )
        }
    )
    result = calculate_segment_analysis(bundle)
    growth = next(
        metric
        for metric in result.metrics
        if metric.metric_id == "segment_revenue_yoy_growth"
        and metric.period_id == "annual:2024-06-30"
        and "IntelligentCloudMember" in metric.definition_id
    )
    assert isinstance(growth, SegmentUnavailableMetricV1)
    assert growth.status == "source_failure"
    assert growth.input_ids[-1] == target.witness_id
    reconciliation = next(
        metric
        for metric in result.metrics
        if metric.metric_id == "revenue_reconciliation"
        and metric.period_id == "annual:2023-06-30"
    )
    assert isinstance(reconciliation, SegmentUnavailableMetricV1)
    assert reconciliation.status == "incomplete"


def test_caller_decimal_context_does_not_change_result_or_escape() -> None:
    bundle = frozen_bundle("0000789019")
    baseline = calculate_segment_analysis(bundle)
    with localcontext() as context:
        context.prec = 6
        result = calculate_segment_analysis(bundle)
        assert context.prec == 6
    assert result == baseline


def test_missing_declared_corporate_adjustment_prevents_reconciliation() -> None:
    bundle = frozen_bundle("0000320193")
    bundle = bundle.model_copy(
        update={
            "facts": tuple(
                item
                for item in bundle.facts
                if not (
                    "-24-" in item.witness_id
                    and item.period_id == "annual:2024-09-28"
                    and item.metric == "research_and_development"
                )
            )
        }
    )
    result = calculate_segment_analysis(bundle)
    reconciliation = next(
        metric
        for metric in result.metrics
        if metric.metric_id == "operating_income_reconciliation"
        and metric.period_id == "annual:2024-09-28"
    )
    assert isinstance(reconciliation, SegmentUnavailableMetricV1)
    assert reconciliation.status == "incomplete"


def test_saved_publication_survives_new_reader_without_preparation(
    tmp_path, monkeypatch
) -> None:
    from fundamental_service import segment_publications as publications
    from fundamental_service.replay import ArtifactStore
    from fundamental_service.segment_contracts import SegmentReadRequestV1
    from fundamental_service.source_errors import SnapshotError

    bundle = frozen_bundle("0000789019")
    store = ArtifactStore(tmp_path)
    result = publications.publish_segment_analysis(
        bundle, artifacts=store, organization_id="org", check_deadline=lambda: None
    )
    request = SegmentReadRequestV1(result_id=result.result_id, binding=result.binding)
    assert (
        publications.publish_segment_analysis(
            bundle, artifacts=store, organization_id="org", check_deadline=lambda: None
        )
        == result
    )
    assert (
        publications.replay_segment_analysis(
            request,
            artifacts=store,
            organization_id="org",
            installed_executable_digest=bundle.policy.executable_digest,
            check_deadline=lambda: None,
        )
        == result
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("ordinary segment reads must not prepare or calculate")

    monkeypatch.setattr(publications, "calculate_segment_analysis", forbidden)
    assert (
        publications.read_segment_analysis(
            request,
            artifacts=ArtifactStore(tmp_path),
            organization_id="org",
            check_deadline=lambda: None,
        )
        == result
    )
    with pytest.raises(SnapshotError):
        publications.read_segment_analysis(
            request,
            artifacts=store,
            organization_id="other-org",
            check_deadline=lambda: None,
        )
    with pytest.raises(SnapshotError, match="differs from requested statement"):
        publications.read_segment_analysis(
            request.model_copy(
                update={
                    "binding": request.binding.model_copy(
                        update={"manifest_digest": "f" * 64}
                    )
                }
            ),
            artifacts=store,
            organization_id="org",
            check_deadline=lambda: None,
        )


def test_mapping_missing_and_conflicting_facts_are_source_failures() -> None:
    from fundamental_service.segment_inputs import (
        map_segment_fact,
        segment_mapping_profile,
    )

    bundle = frozen_bundle("0000789019")
    declared = segment_mapping_profile().sources[-1].facts[0]
    original = next(f for f in bundle.facts if f.witness_id == declared.witness_id)
    assert isinstance(original, SegmentReportedFactV1)
    period = next(p for p in bundle.periods if p.period_id == original.period_id)
    missing = map_segment_fact(declared, period, (), bundle.binding.scope.issuer_id)
    assert isinstance(missing, SegmentUnavailableFactV1)
    assert missing.status == "source_failure"
    assert missing.reason_code == "disclosed_fact_not_parsed"
    fact = original.fact.model_copy(update={"namespace_uri": declared.namespace_uri})
    mapped = map_segment_fact(declared, period, (fact,), bundle.binding.scope.issuer_id)
    assert isinstance(mapped, SegmentReportedFactV1)
    assert mapped.value == original.value
    conflicting = fact.model_copy(
        update={"value": str(original.value + Decimal(2000000))}
    )
    refused = map_segment_fact(
        declared, period, (fact, conflicting), bundle.binding.scope.issuer_id
    )
    assert isinstance(refused, SegmentUnavailableFactV1)
    assert refused.reason_code == "FACT_CONFLICT"


def test_signed_api_preserves_result_and_publication_authority(tmp_path) -> None:
    from fastapi.testclient import TestClient
    from fundamental_service.app import create_app
    from fundamental_service.operations import OperationsConfig
    from fundamental_service.replay import ArtifactStore
    from fundamental_service.segment_contracts import SegmentReadRequestV1
    from fundamental_service.segment_publications import publish_segment_analysis
    from fundamental_service.testsupport import (
        TEST_SERVICE_TOKEN,
        auth_headers,
        make_internal_envelope,
    )

    result = publish_segment_analysis(
        frozen_bundle("0000789019"),
        artifacts=ArtifactStore(tmp_path),
        organization_id="organization-test",
        check_deadline=lambda: None,
    )
    app = create_app(
        artifact_store=ArtifactStore(tmp_path),
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    client = TestClient(app)
    request = SegmentReadRequestV1(result_id=result.result_id, binding=result.binding)
    payload = request.model_dump(mode="json")
    response = client.post(
        "/v1/data/segment-analysis",
        headers=auth_headers(),
        json=make_internal_envelope(payload),
    )
    assert response.status_code == 200, response.text
    assert response.json()["result"] == result.model_dump(mode="json")
    assert response.headers["Cache-Control"] == "private, no-store"
    assert (
        client.post(
            "/v1/data/segment-analysis", json=make_internal_envelope(payload)
        ).status_code
        == 401
    )
    prepare = {
        "contract_version": "fundamental.segment-analysis.v1",
        "manifest_digest": "b" * 64,
        "scope": result.binding.scope.model_dump(mode="json"),
        "cutoff_at": result.binding.cutoff_at.isoformat(),
    }
    assert (
        client.post(
            "/v1/data/segment-analysis/prepare",
            headers=auth_headers(),
            json=make_internal_envelope(prepare),
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/v1/data/segment-analysis/replay",
            headers=auth_headers(),
            json=make_internal_envelope(payload),
        ).status_code
        == 403
    )
    malformed = {**payload, "organization_id": "organization-test"}
    assert (
        client.post(
            "/v1/data/segment-analysis",
            headers=auth_headers(),
            json=make_internal_envelope(malformed),
        ).status_code
        == 400
    )


def test_zero_revenue_refuses_a_ratio_but_negative_operating_income_is_preserved() -> (
    None
):
    bundle = frozen_bundle("0000789019")
    target = next(
        f
        for f in bundle.facts
        if "-24-" in f.witness_id
        and "IntelligentCloudMember" in f.definition_id
        and f.period_id == "annual:2024-06-30"
        and f.metric == "operating_income"
    )
    assert isinstance(target, SegmentReportedFactV1)
    negative = target.model_copy(
        update={
            "value": Decimal("-1"),
            "fact": target.fact.model_copy(update={"value": "-1"}),
        }
    )
    changed = bundle.model_copy(
        update={
            "facts": tuple(
                negative if f.witness_id == target.witness_id else f
                for f in bundle.facts
            )
        }
    )
    result = calculate_segment_analysis(changed)
    margin = next(
        m
        for m in result.metrics
        if m.definition_id == target.definition_id
        and m.period_id == target.period_id
        and m.metric_id == "segment_operating_margin"
    )
    assert isinstance(margin, SegmentAvailableMetricV1)
    assert margin.value < 0
    revenue = next(
        f
        for f in changed.facts
        if f.definition_id == target.definition_id
        and f.period_id == target.period_id
        and f.metric == "revenue"
    )
    assert isinstance(revenue, SegmentReportedFactV1)
    zero = revenue.model_copy(
        update={
            "value": Decimal(0),
            "fact": revenue.fact.model_copy(update={"value": "0"}),
        }
    )
    changed = changed.model_copy(
        update={
            "facts": tuple(
                zero if f.witness_id == revenue.witness_id else f for f in changed.facts
            )
        }
    )
    result = calculate_segment_analysis(changed)
    margin = next(
        m
        for m in result.metrics
        if m.definition_id == target.definition_id
        and m.period_id == target.period_id
        and m.metric_id == "segment_operating_margin"
    )
    assert isinstance(margin, SegmentUnavailableMetricV1)
    assert margin.status == "invalid_denominator"
