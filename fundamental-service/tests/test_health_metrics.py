"""Frozen-source arithmetic controls; these do not certify source admission."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from fundamental_service.app import create_app
from fundamental_service.arelle_parser import ParsedXbrlFactV1
from fundamental_service.contracts import QualityStatus
from fundamental_service.data_releases import ArtifactRefV1
from fundamental_service.health_contracts import (
    HealthAvailableInputV1,
    HealthBindingV1,
    HealthInputBundleV1,
    HealthMappedEvidenceV1,
    HealthMetricsV1,
    HealthPeriodV1,
    HealthReadRequestV1,
)
from fundamental_service.health_inputs import mapping_digest
from fundamental_service.health_metrics import calculate_health_metrics, health_policy
from fundamental_service.health_publications import (
    publish_health_metrics,
    read_health_metrics,
)
from fundamental_service.operations import OperationsConfig
from fundamental_service.replay import ArtifactStore
from fundamental_service.serialization import canonical_bytes, sha256_digest
from fundamental_service.snapshots import SnapshotError
from fundamental_service.statement_contracts import StatementScopeV1
from fundamental_service.testsupport import (
    TEST_SERVICE_TOKEN,
    auth_headers,
    make_internal_envelope,
)

FROZEN = json.loads(
    (
        Path(__file__).parent / "fixtures/health-metrics/issue496-source-freeze.json"
    ).read_text()
)
ROLE_TAGS = {
    "revenue": "RevenueFromContractWithCustomerExcludingAssessedTax",
    "operating_income": "OperatingIncomeLoss",
    "net_income": "NetIncomeLoss",
    "operating_cash_flow": "NetCashProvidedByUsedInOperatingActivities",
    "cash_capex": "PaymentsToAcquirePropertyPlantAndEquipment",
    "sbc_cash_flow_addback": "ShareBasedCompensation",
    "commercial_paper": "CommercialPaper",
    "current_term_debt": "LongTermDebtCurrent",
    "noncurrent_term_debt": "LongTermDebtNoncurrent",
    "equity": "StockholdersEquity",
    "cash_and_equivalents": "CashAndCashEquivalentsAtCarryingValue",
    "common_shares": "CommonStockSharesOutstanding",
    "diluted_weighted_average_shares": "WeightedAverageNumberOfDilutedSharesOutstanding",
    "reported_effective_tax_rate": "EffectiveIncomeTaxRateContinuingOperations",
    "gross_interest_expense": "InterestExpense",
    "current_assets": "AssetsCurrent",
    "current_liabilities": "LiabilitiesCurrent",
}
ORACLE_KEYS = {
    "revenue_yoy_growth": "revenue_growth",
    "cfo_minus_cash_capex": "fcf",
    "sbc_cash_flow_addback_to_revenue": "sbc_to_revenue",
    "period_end_common_shares_yoy": "period_end_common_shares_growth",
    "diluted_weighted_average_shares_yoy": "diluted_weighted_average_shares_yoy",
    "net_debt_ex_leases": "net_debt",
    "roic_reported_tax_ex_leases": "roic",
    "ebit_to_gross_interest_expense": "interest_coverage",
}


def frozen_bundle(index=1):
    """Real frozen amounts with explicitly synthetic admission references."""
    filing = FROZEN["filings"][index]
    issuer = "0000320193" if index < 2 else "0000789019"
    cutoff = datetime(2024, 11, 2, tzinfo=UTC)
    revenue = [
        fact
        for fact in filing["facts"]
        if fact["tag"] == "us-gaap:" + ROLE_TAGS["revenue"]
    ][:2]
    periods = tuple(
        HealthPeriodV1(
            period_id="annual:" + item["dates"][-1],
            frequency="annual",
            start=date.fromisoformat(item["dates"][0]),
            end=date.fromisoformat(item["dates"][-1]),
            fiscal_label=item["dates"][-1],
        )
        for item in reversed(revenue)
    )
    policy = health_policy(mapping_digest=mapping_digest(), executable_digest="a" * 64)
    scope = StatementScopeV1(
        issuer_id=issuer,
        security_id="AAPL" if index < 2 else "MSFT",
        security_scope="issuer",
        entity_scope=issuer,
        currency="USD",
        unit="iso4217:USD",
    )
    binding = HealthBindingV1(
        source_kind="annual_statement",
        manifest_digest="b" * 64,
        source_result_digest="c" * 64,
        scope=scope,
        cutoff_at=cutoff,
        frequency="annual",
    )
    inputs = []
    sources = [
        item
        for offset, item in enumerate(FROZEN["filings"])
        if (offset < 2) == (index < 2)
        and datetime.fromisoformat(item["accepted_at"]) <= cutoff
    ]
    for period in periods:
        for role, tag in ROLE_TAGS.items():
            for opening in (
                (False, True)
                if role
                in {
                    "commercial_paper",
                    "current_term_debt",
                    "noncurrent_term_debt",
                    "equity",
                    "cash_and_equivalents",
                }
                else (False,)
            ):
                dates = (
                    [(period.start - timedelta(days=1)).isoformat()]
                    if opening
                    else [period.end.isoformat()]
                )
                matches = [
                    (source, fact)
                    for source in sources
                    for fact in source["facts"]
                    if fact["tag"] == "us-gaap:" + tag
                    and fact["dates"]
                    in [dates, [period.start.isoformat(), period.end.isoformat()]]
                    and (not opening or len(fact["dates"]) == 1)
                ]
                if not matches:
                    continue
                source, raw = max(matches, key=lambda pair: pair[0]["accepted_at"])
                raw_dates = raw["dates"]
                fact = ParsedXbrlFactV1(
                    concept=raw["tag"],
                    context_id=raw["context_id"],
                    value=raw["value"],
                    unit=raw["unit"],
                    is_numeric=True,
                    period_start=date.fromisoformat(raw_dates[0])
                    if len(raw_dates) == 2
                    else None,
                    period_end=date.fromisoformat(raw_dates[-1])
                    if len(raw_dates) == 2
                    else None,
                    instant=date.fromisoformat(raw_dates[0])
                    if len(raw_dates) == 1
                    else None,
                    scale=int(raw["scale"]),
                    decimals=raw["decimals"],
                    entity_identifier=issuer,
                    namespace_uri="http://fasb.org/us-gaap/2024",
                )
                ref = ArtifactRefV1(
                    artifact_id="synthetic-admission:" + source["accession"],
                    content_hash=source["sha256"],
                    role="synthetic-admission-not-source-certification",
                    media_type="application/json",
                )
                evidence = HealthMappedEvidenceV1(
                    fact=fact,
                    original_ref=ref,
                    source_url=source["uri"],
                    source_content_hash=source["sha256"],
                    accession_number=source["accession"],
                    available_at=datetime.fromisoformat(source["accepted_at"]),
                    parser_version="synthetic-fixture",
                    taxonomy_version="fixture",
                    mapping_policy_digest=policy.mapping_policy_digest,
                )
                input_role = "opening_" + role if opening else role
                fields = dict(
                    role=input_role,
                    period_id=period.period_id,
                    period_start=fact.period_start,
                    period_end=fact.instant or fact.period_end,
                    value=Decimal(raw["value"]),
                    unit=fact.unit,
                    quality=QualityStatus.VERIFIED,
                    evidence=evidence,
                )
                inputs.append(
                    HealthAvailableInputV1(**fields, input_id=sha256_digest(fields))
                )
    return HealthInputBundleV1(
        binding=binding,
        periods=periods,
        inputs=tuple(inputs),
        source_refs=(),
        policy=policy,
    )


def target_metric(result, metric):
    return next(
        item
        for item in result.metrics
        if item.metric_id == metric and item.period_id == result.periods[-1].period_id
    )


@pytest.mark.parametrize("index", range(4))
def test_frozen_original_arithmetic_for_every_promised_metric(index):
    result = calculate_health_metrics(frozen_bundle(index))
    expected = FROZEN["filings"][index]["expected_decimal"]
    for definition in result.policy.definitions:
        actual = target_metric(result, definition.metric_id)
        amount = expected[ORACLE_KEYS.get(definition.metric_id, definition.metric_id)]
        if amount is None:
            assert actual.status == "missing_input", actual
        else:
            assert actual.status == "available", actual
            assert actual.value == Decimal(amount), definition.metric_id
            assert actual.input_ids and actual.formula_version == "1"
    assert result.policy.supported_history_threshold is None
    assert result.valuation_eligibility == "not_evaluated"


def replace_operand(bundle, role, value):
    items = []
    for item in bundle.inputs:
        if item.period_id == bundle.periods[-1].period_id and item.role == role:
            evidence = item.evidence.model_copy(
                update={
                    "fact": item.evidence.fact.model_copy(update={"value": str(value)})
                }
            )
            item = item.model_copy(
                update={
                    "value": Decimal(value),
                    "evidence": evidence,
                    "input_id": sha256_digest((item.input_id, value)),
                }
            )
        items.append(item)
    return bundle.model_copy(update={"inputs": tuple(items)})


@pytest.mark.parametrize(
    "value,code",
    [("0", "HEALTH_DENOMINATOR_ZERO"), ("-1", "HEALTH_DENOMINATOR_NEGATIVE")],
)
def test_zero_and_negative_denominators_are_distinct_refusals(value, code):
    result = calculate_health_metrics(
        replace_operand(frozen_bundle(), "net_income", value)
    )
    metric = target_metric(result, "cfo_to_net_income")
    assert metric.status == "invalid_denominator" and metric.reason_codes == (code,)
    assert "value" not in metric.model_dump()
    assert target_metric(result, "operating_margin").status == "available"


def test_negative_cfo_is_a_value_but_negative_capex_and_invalid_tax_are_refusals():
    bundle = replace_operand(frozen_bundle(), "operating_cash_flow", "-5")
    result = calculate_health_metrics(bundle)
    assert target_metric(result, "cfo_to_net_income").value < 0
    result = calculate_health_metrics(replace_operand(bundle, "cash_capex", "-1"))
    assert target_metric(result, "cfo_minus_cash_capex").reason_codes == (
        "HEALTH_CAPEX_OUTFLOW_SIGN_INVALID",
    )
    result = calculate_health_metrics(
        replace_operand(bundle, "reported_effective_tax_rate", "1.1")
    )
    assert (
        target_metric(result, "roic_reported_tax_ex_leases").status == "invalid_input"
    )


def test_distinct_share_roles_and_periods_cannot_substitute_for_missing_inputs():
    bundle = frozen_bundle()
    bundle = bundle.model_copy(
        update={
            "inputs": tuple(
                item for item in bundle.inputs if item.role != "common_shares"
            )
        }
    )
    result = calculate_health_metrics(bundle)
    assert (
        target_metric(result, "period_end_common_shares_yoy").status == "missing_input"
    )
    assert (
        target_metric(result, "diluted_weighted_average_shares_yoy").status
        == "available"
    )
    bundle = bundle.model_copy(
        update={
            "periods": (bundle.periods[-1],),
            "inputs": tuple(
                item
                for item in bundle.inputs
                if item.period_id == bundle.periods[-1].period_id
            ),
        }
    )
    assert (
        target_metric(calculate_health_metrics(bundle), "revenue_yoy_growth").status
        == "incomparable"
    )


def test_decimal_context_does_not_change_raw_precision_or_result_identity():
    bundle = frozen_bundle()
    expected = calculate_health_metrics(bundle)
    with localcontext() as context:
        context.prec = 3
        assert canonical_bytes(calculate_health_metrics(bundle)) == canonical_bytes(
            expected
        )
    assert HealthMetricsV1.model_validate_json(canonical_bytes(expected)) == expected


def test_financial_issuers_return_explicit_not_applicable():
    bundle = frozen_bundle().model_copy(update={"applicability": "financial"})
    assert {metric.status for metric in calculate_health_metrics(bundle).metrics} == {
        "not_applicable"
    }


def test_saved_result_is_idempotent_org_scoped_and_reads_without_sources(tmp_path):
    store = ArtifactStore(tmp_path)
    bundle = frozen_bundle()
    result = publish_health_metrics(
        bundle, artifacts=store, organization_id="org", check_deadline=lambda: None
    )
    repeated = publish_health_metrics(
        bundle, artifacts=store, organization_id="org", check_deadline=lambda: None
    )
    assert result == repeated
    request = HealthReadRequestV1(result_id=result.result_id, binding=result.binding)
    from fundamental_service.health_publications import replay_health_metrics

    assert (
        replay_health_metrics(
            request,
            artifacts=store,
            organization_id="org",
            installed_executable_digest=bundle.policy.executable_digest,
            check_deadline=lambda: None,
        )
        == result
    )
    with pytest.raises(SnapshotError, match="recorded health implementation"):
        replay_health_metrics(
            request,
            artifacts=store,
            organization_id="org",
            installed_executable_digest="f" * 64,
            check_deadline=lambda: None,
        )
    assert (
        read_health_metrics(
            request,
            artifacts=ArtifactStore(tmp_path),
            organization_id="org",
            check_deadline=lambda: None,
        )
        == result
    )
    with pytest.raises(SnapshotError):
        read_health_metrics(
            request,
            artifacts=store,
            organization_id="other",
            check_deadline=lambda: None,
        )
    changed = publish_health_metrics(
        replace_operand(bundle, "cash_capex", "1"),
        artifacts=store,
        organization_id="org",
        check_deadline=lambda: None,
    )
    assert (
        changed.result_id != result.result_id
        and changed.input_digest != result.input_digest
    )
    changed_policy = bundle.model_copy(
        update={
            "policy": bundle.policy.model_copy(update={"executable_digest": "d" * 64})
        }
    )
    assert calculate_health_metrics(changed_policy).result_id != result.result_id
    corrupted = result.model_dump(mode="json")
    corrupted["metrics"][-1]["value"] = "42"
    with pytest.raises(ValidationError, match="HEALTH_RESULT_DIGEST_MISMATCH"):
        HealthMetricsV1.model_validate_json(json.dumps(corrupted))


def test_signed_http_reads_org_owned_payload_without_prepare_or_source_factory(
    tmp_path,
):
    store = ArtifactStore(tmp_path)
    result = publish_health_metrics(
        frozen_bundle(),
        artifacts=store,
        organization_id="organization-test",
        check_deadline=lambda: None,
    )
    app = create_app(
        artifact_store=store, config=OperationsConfig(service_token=TEST_SERVICE_TOKEN)
    )
    client = TestClient(app)
    request = HealthReadRequestV1(result_id=result.result_id, binding=result.binding)
    response = client.post(
        "/v1/data/health-metrics",
        headers=auth_headers(),
        json=make_internal_envelope(request.model_dump(mode="json")),
    )
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.json()["result"] == result.model_dump(mode="json")
    assert (
        client.post(
            "/v1/data/health-metrics",
            json=make_internal_envelope(request.model_dump(mode="json")),
        ).status_code
        == 401
    )
    denied = client.post(
        "/v1/data/health-metrics/prepare",
        headers=auth_headers(),
        json=make_internal_envelope(
            dict(
                manifest_digest="b" * 64,
                scope=result.binding.scope.model_dump(mode="json"),
                cutoff_at=result.binding.cutoff_at.isoformat(),
                frequency="annual",
            )
        ),
    )
    assert denied.status_code == 403


def test_core_typed_client_consumes_exact_service_values_and_rejects_wrong_binding(
    tmp_path,
):
    import asyncio
    import httpx
    from src.agents.fundamental.infrastructure.fundamental_service_client import (
        FundamentalServiceClientSettings,
        HttpFundamentalServiceClient,
    )
    from src.agents.fundamental.application.fundamental_service_port import (
        FundamentalServiceFailure,
    )
    from src.agents.fundamental.interface.health_metric_contracts import (
        HealthReadRequestV1 as CoreRead,
    )
    from src.shared.internal_services import InternalPrincipal

    async def verify():
        service_result = calculate_health_metrics(frozen_bundle())
        store = ArtifactStore(tmp_path)
        app = create_app(
            artifact_store=store,
            config=OperationsConfig(service_token=TEST_SERVICE_TOKEN),
        )
        publish_health_metrics(
            frozen_bundle(),
            artifacts=store,
            organization_id="organization-test",
            check_deadline=lambda: None,
        )
        request = CoreRead.model_validate_json(
            HealthReadRequestV1(
                result_id=service_result.result_id, binding=service_result.binding
            ).model_dump_json()
        )
        principal = InternalPrincipal(
            subject_id="subject-test",
            organization_id="organization-test",
            membership_id="membership-test",
        )
        client = HttpFundamentalServiceClient(
            FundamentalServiceClientSettings(
                base_url="http://service", service_token=TEST_SERVICE_TOKEN
            ),
            client=httpx.AsyncClient(transport=httpx.ASGITransport(app=app)),
        )
        try:
            result = await client.read_health_metrics(
                request,
                principal=principal,
                correlation_id="health-contract",
                deadline_at=datetime.now(UTC) + timedelta(seconds=30),
            )
            assert result.model_dump(mode="json") == service_result.model_dump(
                mode="json"
            )
        finally:
            await client.aclose()

        def malformed(http_request):
            return httpx.Response(
                200,
                json={
                    "contract_version": "internal.v1",
                    "schema_version": "fundamental.v1",
                    "correlation_id": "health-contract",
                    "result": service_result.model_dump(mode="json"),
                },
            )

        client = HttpFundamentalServiceClient(
            FundamentalServiceClientSettings(
                base_url="http://service", service_token=TEST_SERVICE_TOKEN
            ),
            client=httpx.AsyncClient(transport=httpx.MockTransport(malformed)),
        )
        try:
            with pytest.raises(FundamentalServiceFailure) as error:
                await client.read_health_metrics(
                    request.model_copy(update={"result_id": "f" * 64}),
                    principal=principal,
                    correlation_id="health-contract",
                    deadline_at=datetime.now(UTC) + timedelta(seconds=30),
                )
            assert error.value.code == "HEALTH_READ_BINDING_MISMATCH"
        finally:
            await client.aclose()

    asyncio.run(verify())


def test_health_openapi_and_generated_contracts_are_owned_by_service():
    import ast
    import importlib.util

    schema = create_app().openapi()
    assert schema["paths"]["/v1/data/health-metrics"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"].endswith("HealthMetricsV1_")
    root = Path(__file__).resolve().parents[2]
    assert json.loads(
        (root / "contracts/fundamental-health-metrics.schema.v1.json").read_text()
    ) == HealthMetricsV1.model_json_schema(mode="serialization")
    spec = importlib.util.spec_from_file_location(
        "health_generator", root / "scripts/generate-health-wire-contract.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert ast.dump(ast.parse(module.render())) == ast.dump(
        ast.parse(module.OUTPUT.read_text())
    )


def test_supplement_selector_preserves_precision_and_rejects_source_defects():
    from types import SimpleNamespace
    from fundamental_service.health_inputs import supplemental_inputs
    from fundamental_service.original_preparation import OriginalValidationEvidenceV1

    bundle = frozen_bundle(3)
    filing = FROZEN["filings"][3]
    facts = tuple(
        item.evidence.fact
        for item in bundle.inputs
        if item.period_id == bundle.periods[-1].period_id
        and not item.role.startswith("opening_")
    )
    ref = bundle.inputs[0].evidence.original_ref
    source = SimpleNamespace(
        cik=bundle.binding.scope.issuer_id,
        accession_number=filing["accession"],
        content_hash=filing["sha256"],
        uri=filing["uri"],
        available_at=datetime.fromisoformat(filing["accepted_at"]),
    )

    def select(source_facts):
        # Explicit synthetic admitted-report control exercises the real mapper.
        validation = OriginalValidationEvidenceV1.model_construct(
            original=SimpleNamespace(
                source=source,
                report=SimpleNamespace(
                    facts=source_facts,
                    parser_version="synthetic",
                    taxonomy_version="synthetic",
                ),
            ),
            issue_codes=(),
        )
        return {
            item.role: item
            for item in supplemental_inputs(
                (bundle.periods[-1],),
                ((ref, validation),),
                bundle.binding,
                bundle.policy,
            )
        }

    cp = next(fact for fact in facts if fact.concept == "us-gaap:CommercialPaper")
    lower_precision = cp.model_copy(update={"value": "6700000000", "decimals": "-8"})
    selected = select((*facts, lower_precision))["commercial_paper"]
    assert selected.value == Decimal("6693000000")
    assert {fact.value for fact in selected.evidence.candidate_facts} == {
        "6693000000",
        "6700000000",
    }
    conflict = cp.model_copy(update={"value": "6700000000"})
    assert select((*facts, conflict))["commercial_paper"].status == "conflict"
    for raw in ("NaN", "Infinity", "not-a-number"):
        invalid = cp.model_copy(update={"value": raw})
        result = select(tuple(invalid if fact == cp else fact for fact in facts))[
            "commercial_paper"
        ]
        assert result.status == "source_failure"
        assert result.reason_code == "HEALTH_DISCLOSED_INPUT_NOT_PARSED"
    wrong_scope = cp.model_copy(update={"entity_identifier": "0000000001"})
    assert (
        select(tuple(wrong_scope if fact == cp else fact for fact in facts))[
            "commercial_paper"
        ].status
        == "source_failure"
    )


def test_fiscal_adapter_keeps_unavailable_node_and_endpoint_stock_semantics():
    from fundamental_service.fiscal_read_contracts import (
        FiscalReadBindingV2,
        FiscalReadResultV2,
        FiscalQuarterColumnsV1,
        FiscalDisplayGraphV1,
        FiscalDisplayRowV1,
        FiscalMissingCellV1,
        FiscalReportedCellV1,
    )
    from fundamental_service.fiscal_release_contracts import FiscalPublishV2
    from fundamental_service.fiscal_statement_contracts import (
        FiscalDurationPeriodV1,
        FiscalPeriodTargetV1,
        FiscalInstantPeriodV1,
        FiscalValueNodeV1,
        FiscalReportingBasisV1,
    )
    from fundamental_service.fiscal_statement_policy import fiscal_statement_policy
    from fundamental_service.health_inputs import fiscal_inputs

    bundle = frozen_bundle()
    start, end = date(2024, 1, 1), date(2024, 3, 31)
    period = FiscalDurationPeriodV1(
        start=start,
        end=end,
        fiscal_year_start=start,
        fiscal_year=2024,
        fiscal_period="Q1",
        inclusive_days=91,
    )
    columns = FiscalQuarterColumnsV1(
        periods=(
            FiscalPeriodTargetV1(
                period_id="quarter",
                period=period,
                cutoff_at=bundle.binding.cutoff_at,
                source_binding_digest="a" * 64,
            ),
        )
    )
    ref = ArtifactRefV1(
        artifact_id="synthetic",
        content_hash="b" * 64,
        media_type="application/json",
        role="synthetic",
    )
    binding = FiscalReadBindingV2(
        manifest_digest="a" * 64,
        approved=FiscalPublishV2(
            candidate_ref=ref.model_copy(
                update={"role": "fiscal-statement-candidate-v3"}
            ),
            decision_ref=ref.model_copy(update={"role": "fiscal-display-decision-v3"}),
        ),
        projection_digest="b" * 64,
        scope=bundle.binding.scope,
        cutoff_at=bundle.binding.cutoff_at,
        columns=columns,
        selected_period_set_digest=sha256_digest(columns),
    )
    basis = FiscalReportingBasisV1(
        **bundle.binding.scope.model_dump(), revision_basis_id="consistent"
    )
    policies = {row.row_id: row for row in fiscal_statement_policy().rows}
    nodes = []
    rows = []
    for role, amount in (
        ("operating_income", None),
        ("revenue", "20"),
        ("current_assets", "10"),
        ("current_liabilities", "2"),
    ):
        node = FiscalValueNodeV1(
            node_id=role,
            row_id=role,
            statement=policies[role].statement,
            frequency="quarter",
            period=FiscalInstantPeriodV1(
                instant=end, fiscal_year=2024, fiscal_period="Q1"
            )
            if role.startswith("current_")
            else period,
            availability="unavailable" if amount is None else "reported",
            value=Decimal(amount) if amount else None,
            policy_id="synthetic",
            executable_digest="a" * 64,
            source_binding_digest="b" * 64,
            quality=QualityStatus.ABSTAIN if amount is None else QualityStatus.VERIFIED,
            reporting_basis=basis,
            reason_code="revision_basis_unavailable" if amount is None else None,
        )
        nodes.append(node)
        cell = (
            FiscalMissingCellV1(
                kind="unavailable",
                node_id=role,
                reason_code="revision_basis_unavailable",
            )
            if amount is None
            else FiscalReportedCellV1(
                node_id=role, decimal=amount, source_observation_ids=("synthetic",)
            )
        )
        rows.append(FiscalDisplayRowV1(row=policies[role], cells=(cell,)))
    # This synthetic transport bypasses the unrelated publication graph fixture;
    # node semantics and health adapter are the behavior under test.
    response = FiscalReadResultV2.model_construct(
        binding=binding,
        rows=tuple(rows),
        evidence=FiscalDisplayGraphV1(
            nodes=tuple(nodes),
            observations=(),
            source_uses=(),
            reconciliations=(),
            cash_continuities=(),
        ),
    )
    inputs = fiscal_inputs(response, bundle.policy)
    refused = next(item for item in inputs.inputs if item.role == "operating_income")
    assert refused.status == "incomparable" and refused.evidence.node == nodes[0]
    assert refused.quality is QualityStatus.ABSTAIN
    result = calculate_health_metrics(inputs)
    assert target_metric(result, "operating_margin").status == "incomparable"
    assert target_metric(result, "current_ratio").value == 5
    assert target_metric(result, "cfo_minus_cash_capex").status == "unsupported"
