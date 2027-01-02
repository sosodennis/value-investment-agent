"""Fixed original amounts with synthetic publication references, not admission proof."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from fundamental_service.parser_output_contracts import ParsedXbrlFactV1
from fundamental_service.contracts import QualityStatus
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.health_contracts import (
    HealthAvailableInputV1,
    HealthBindingV1,
    HealthInputBundleV1,
    HealthMappedEvidenceV1,
    HealthPeriodV1,
)
from fundamental_service.health_metrics import calculate_health_metrics, health_policy
from fundamental_service.peer_contracts import (
    PeerCohortV1,
    PeerInputBundleV1,
    PeerPeriodV1,
    PeerOriginalInputV1,
)
from fundamental_service.peer_comparison import compare_operating_peers
from fundamental_service.peer_publications import (
    publish_peer_comparison,
    read_peer_comparison,
)
from fundamental_service.peer_contracts import PeerReadRequestV1
from fundamental_service.replay import ArtifactStore
from fundamental_service.source_errors import SnapshotError
from fundamental_service.app import create_app
from fundamental_service.operations import OperationsConfig
from fundamental_service.testsupport import (
    TEST_SERVICE_TOKEN,
    auth_headers,
    make_internal_envelope,
)
from fastapi.testclient import TestClient
from fundamental_service.serialization import sha256_digest
from fundamental_service.statement_contracts import StatementScopeV1

FREEZE = json.loads(
    (
        Path(__file__).parent / "fixtures/peer-comparison/issue504-source-freeze.json"
    ).read_text()
)


def peer_bundle():
    at = datetime.fromisoformat(FREEZE["cutoff_at"].replace("Z", "+00:00"))
    companies = []
    citations = []
    for issuer in ("0001318605", "0001874178"):
        inputs, periods = [], []
        for filing in (
            item for item in FREEZE["filings"] if item["issuer_id"] == issuer
        ):
            year = int(filing["report_period_end"][:4])
            period = HealthPeriodV1(
                period_id=f"{issuer}:annual:{year}",
                frequency="annual",
                start=date(year, 1, 1),
                end=date(year, 12, 31),
                fiscal_label=f"FY{year}",
            )
            periods.append(period)
            source = {
                "issuer_id": issuer,
                "accession_number": filing["accession_number"],
                "primary_sha256": filing["primary_sha256"],
                "source_url": filing["receipts"][0]["uri"],
                "available_at": datetime.fromisoformat(
                    filing["available_at"].replace("Z", "+00:00")
                ),
                "locator": "Consolidated statements of operations",
                "research_summary": "Reported consolidated GAAP operating amounts; source review fixture",
            }
            citations.append(source)
            for witness in (
                w
                for w in FREEZE["required_witnesses"]
                if w["issuer_id"] == issuer
                and w["accession_number"] == filing["accession_number"]
                and w["metric_id"] != "operating_margin"
            ):
                fact = ParsedXbrlFactV1(
                    concept=witness["concept"],
                    value=witness["value"],
                    context_id=witness["context_id"],
                    unit=witness["unit"],
                    period_start=period.start,
                    period_end=period.end,
                    is_numeric=True,
                    entity_identifier=issuer,
                    consolidation_scope="consolidated",
                    security_scope="issuer",
                )
                inputs.append(
                    HealthAvailableInputV1(
                        input_id=sha256_digest(witness["witness_id"]),
                        role=witness["metric_id"],
                        period_id=period.period_id,
                        period_start=period.start,
                        period_end=period.end,
                        value=Decimal(witness["value"]),
                        unit=witness["unit"],
                        quality=QualityStatus.PROVISIONAL,
                        evidence=HealthMappedEvidenceV1(
                            fact=fact,
                            original_ref=ArtifactRefV1(
                                artifact_id="synthetic-original:"
                                + filing["accession_number"],
                                content_hash="a" * 64,
                                media_type="application/json",
                                role="sec-original-validation-v1",
                            ),
                            source_url=source["source_url"],
                            source_content_hash=filing["primary_sha256"],
                            accession_number=filing["accession_number"],
                            available_at=source["available_at"],
                            parser_version="synthetic-test-only",
                            taxonomy_version="synthetic-test-only",
                            mapping_policy_digest="b" * 64,
                        ),
                    )
                )
        binding = HealthBindingV1(
            source_kind="annual_statement",
            manifest_digest=sha256_digest(issuer),
            source_result_digest=sha256_digest((issuer, "statement")),
            scope=StatementScopeV1(
                issuer_id=issuer,
                security_id=None,
                security_scope="issuer",
                entity_scope="issuer",
                currency="USD",
                unit="iso4217:USD",
            ),
            cutoff_at=at,
            frequency="annual",
        )
        companies.append(
            calculate_health_metrics(
                HealthInputBundleV1(
                    binding=binding,
                    periods=tuple(periods),
                    inputs=tuple(inputs),
                    source_refs=(),
                    policy=health_policy(
                        mapping_digest="b" * 64, executable_digest="c" * 64
                    ),
                )
            )
        )
    cohort = PeerCohortV1(
        cohort_id="reviewed-ev-annual-v1",
        version="1",
        target_issuer_id="0001318605",
        cutoff_at=at,
        authored_at=at,
        periods=tuple(
            PeerPeriodV1(
                start=date.fromisoformat(p["start"]), end=date.fromisoformat(p["end"])
            )
            for p in FREEZE["coverage"]["periods"]
        ),
        members=tuple(
            {
                "kind": "included",
                "issuer_id": issuer,
                "ticker": ticker,
                "company_name": name,
                "reason": "Shared disclosed electric vehicle manufacturing/direct-sales business",
                "citations": tuple(c for c in citations if c["issuer_id"] == issuer),
            }
            for issuer, ticker, name in (
                ("0001318605", "TSLA", "Tesla, Inc."),
                ("0001874178", "RIVN", "Rivian Automotive, Inc."),
            )
        )
        + (
            {
                "kind": "excluded",
                "issuer_id": "0000320193",
                "ticker": "AAPL",
                "company_name": "Apple Inc.",
                "reason": FREEZE["excluded"][0]["reason"],
                "citations": (
                    {
                        **{
                            key: FREEZE["excluded"][0][key]
                            for key in (
                                "issuer_id",
                                "accession_number",
                                "primary_sha256",
                                "source_url",
                                "locator",
                            )
                        },
                        "available_at": datetime.fromisoformat(
                            FREEZE["excluded"][0]["available_at"].replace("Z", "+00:00")
                        ),
                        "research_summary": "Research summary: Apple sells consumer devices and related services.",
                    },
                ),
            },
        ),
        limitations=(
            "Consolidated mixes differ; no adjusted accounting or valuation conclusion",
        ),
        reviewed_originals=tuple(
            {
                **citation,
                "period": PeerPeriodV1(
                    start=date(
                        2023 if "-24-" in citation["accession_number"] else 2022, 1, 1
                    ),
                    end=date(
                        2023 if "-24-" in citation["accession_number"] else 2022, 12, 31
                    ),
                ),
            }
            for citation in citations
        ),
    )
    return PeerInputBundleV1(
        cohort=cohort,
        binding=companies[0].binding,
        companies=tuple(companies),
        original_inputs=tuple(
            PeerOriginalInputV1(
                issuer_id=company.binding.scope.issuer_id, operand=operand
            )
            for company in companies
            for operand in company.inputs
        ),
        executable_digest="d" * 64,
    )


def test_served_selection_citations_contain_authored_summaries_not_raw_excerpts():
    from pydantic import ValidationError
    from fundamental_service.peer_contracts import PeerCitationV1
    from fundamental_service.peer_publications import peer_cohort

    cohort = peer_cohort("reviewed-ev-annual-v1")
    for citation in (
        *cohort.reviewed_originals,
        *(citation for member in cohort.members for citation in member.citations),
    ):
        wire = citation.model_dump(mode="json")
        assert wire["research_summary"]
        assert "excerpt" not in wire
        with pytest.raises(ValidationError):
            PeerCitationV1.model_validate({**wire, "excerpt": "raw filing narrative"})


def test_exact_frozen_issuer_period_metric_values_and_health_formula_are_preserved():
    result = compare_operating_peers(peer_bundle())
    expected = {
        (w["issuer_id"], w["period_start"], w["period_end"], w["metric_id"]): Decimal(
            w["value"]
        )
        for w in FREEZE["required_witnesses"]
        if w["metric_id"] != "net_income"
    }
    assert len(result.cells) == len(expected)
    assert {
        (
            c.issuer_id,
            c.period.start.isoformat(),
            c.period.end.isoformat(),
            c.metric_id,
        ): c.value
        for c in result.cells
        if c.status == "available"
    } == expected
    assert all(
        c.expression == "operating_income / revenue"
        for c in result.cells
        if c.metric_id == "operating_margin"
    )


def test_negative_earnings_pe_is_not_applicable_and_no_market_metric_has_a_value():
    result = compare_operating_peers(peer_bundle())
    for metric in result.market_metrics:
        assert "value" not in metric.model_dump()
        if metric.issuer_id == "0001874178" and metric.metric_id == "price_to_earnings":
            assert metric.status == "not_applicable"
            assert "non_positive_earnings" in metric.reason_codes
        else:
            assert metric.status == "unavailable"
            assert "missing_quote" in metric.reason_codes


def test_currency_difference_refuses_comparison_without_destroying_original_values():
    bundle = peer_bundle()
    changed = bundle.companies[1].model_dump()
    changed["binding"]["scope"]["currency"] = "EUR"
    changed["result_id"] = sha256_digest(
        {k: v for k, v in changed.items() if k != "result_id"}
    )
    wire = bundle.model_dump()
    wire["companies"] = (wire["companies"][0], changed)
    result = compare_operating_peers(PeerInputBundleV1.model_validate(wire))
    assert all(
        c.status == "incomparable" and "currency_differs" in c.reason_codes
        for c in result.cells
    )
    assert result.companies[1].inputs[0].value == bundle.companies[1].inputs[0].value


def test_missing_required_company_does_not_become_a_successful_smaller_cohort():
    wire = peer_bundle().model_dump()
    wire["companies"] = wire["companies"][:1]
    with pytest.raises(ValueError):
        PeerInputBundleV1.model_validate(wire)


def test_changed_original_disclosure_refuses_margin_and_earnings_applicability():
    wire = peer_bundle().model_dump(mode="json")
    original = next(
        item
        for item in wire["original_inputs"]
        if item["issuer_id"] == "0001874178"
        and item["operand"]["role"] == "operating_income"
    )
    original["operand"]["value"] = "-1"
    original["operand"]["evidence"]["fact"]["value"] = "-1"
    result = compare_operating_peers(
        PeerInputBundleV1.model_validate_json(json.dumps(wire))
    )
    rejected = [
        cell
        for cell in result.cells
        if cell.issuer_id == "0001874178"
        and cell.period.end.year == 2022
        and cell.metric_id in {"operating_income", "operating_margin"}
    ]
    assert len(rejected) == 2
    assert all(
        cell.status == "incomparable"
        and "original_selected_value_differs" in cell.reason_codes
        for cell in rejected
    )


def test_missing_original_witness_stays_missing_beside_available_selected_comparative():
    wire = peer_bundle().model_dump(mode="json")
    wire["original_inputs"] = [
        item
        for item in wire["original_inputs"]
        if not (
            item["issuer_id"] == "0001318605" and item["operand"]["role"] == "revenue"
        )
    ]
    result = compare_operating_peers(
        PeerInputBundleV1.model_validate_json(json.dumps(wire))
    )
    assert all(
        cell.status == "missing_input"
        for cell in result.cells
        if cell.issuer_id == "0001318605"
        and cell.metric_id in {"revenue", "operating_margin"}
    )


def test_saved_peer_read_after_reopening_does_not_calculate_or_load_source(
    tmp_path, monkeypatch
):
    bundle = peer_bundle()
    result = publish_peer_comparison(
        bundle,
        artifacts=ArtifactStore(tmp_path),
        organization_id="org-1",
        check_deadline=lambda: None,
    )
    request = PeerReadRequestV1(
        result_id=result.result_id,
        binding=result.binding,
        cohort_id=result.cohort.cohort_id,
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("ordinary saved read calculated or loaded source")

    monkeypatch.setattr(
        "fundamental_service.peer_publications.compare_operating_peers", forbidden
    )
    monkeypatch.setattr("fundamental_service.peer_publications.peer_cohort", forbidden)
    reopened = ArtifactStore(tmp_path)
    assert (
        read_peer_comparison(
            request,
            artifacts=reopened,
            organization_id="org-1",
            check_deadline=lambda: None,
        )
        == result
    )
    with pytest.raises(SnapshotError):
        read_peer_comparison(
            request,
            artifacts=reopened,
            organization_id="org-2",
            check_deadline=lambda: None,
        )
    wrong = request.model_copy(update={"cohort_id": "wrong-cohort"})
    with pytest.raises(SnapshotError) as failure:
        read_peer_comparison(
            wrong,
            artifacts=reopened,
            organization_id="org-1",
            check_deadline=lambda: None,
        )
    assert failure.value.code == "PEER_PUBLICATION_BINDING_MISMATCH"


def test_authenticated_peer_api_reads_saved_result_and_refuses_other_organization(
    tmp_path,
):
    artifacts = ArtifactStore(tmp_path)
    result = publish_peer_comparison(
        peer_bundle(),
        artifacts=artifacts,
        organization_id="org-1",
        check_deadline=lambda: None,
    )
    request = PeerReadRequestV1(
        result_id=result.result_id,
        binding=result.binding,
        cohort_id=result.cohort.cohort_id,
    )
    app = create_app(
        artifact_store=artifacts,
        config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
    )
    with TestClient(app) as client:
        response = client.post(
            "/v1/data/peer-comparisons",
            json=make_internal_envelope(
                request.model_dump(mode="json"), organization_id="org-1"
            ),
            headers=auth_headers(organization_id="org-1"),
        )
        assert response.status_code == 200, response.text
        assert response.json()["result"]["result_id"] == result.result_id
        denied = client.post(
            "/v1/data/peer-comparisons",
            json=make_internal_envelope(
                request.model_dump(mode="json"), organization_id="org-2"
            ),
            headers=auth_headers(organization_id="org-2"),
        )
        assert denied.status_code != 200
        unauthenticated = client.post(
            "/v1/data/peer-comparisons",
            json=make_internal_envelope(
                request.model_dump(mode="json"), organization_id="org-1"
            ),
        )
        assert unauthenticated.status_code == 401
