"""Map published statements and reviewed retained originals into health operands."""

from __future__ import annotations

import hashlib
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from importlib.resources import files

from pydantic import Field

from .contracts import QualityStatus
from .data_releases import ArtifactRefV1, ReleaseModel
from .fiscal_read_contracts import FiscalQuarterColumnsV1, FiscalReadResultV2
from .health_contracts import (
    HealthAvailableInputV1,
    HealthBindingV1,
    HealthCanonicalEvidenceV1,
    HealthComparisonIssueV1,
    HealthFiscalEvidenceV1,
    HealthInputBundleV1,
    HealthInputV1,
    HealthMappedEvidenceV1,
    HealthPeriodV1,
    HealthPolicyV1,
    HealthReviewedOriginalV1,
    HealthSourceReviewV1,
    HealthUnavailableInputV1,
    UnavailableStatus,
)
from .health_metrics import CAPITAL_ROLES
from .original_preparation import OriginalValidationEvidenceV1
from .serialization import sha256_digest
from .statement_contracts import (
    AnnualStatementsReadResponseV1,
    DurationStatementPeriodV1,
    InstantStatementPeriodV1,
)
from .xbrl_precision import numeric_duplicate_issue


class HealthRegisteredFactV1(ReleaseModel):
    concept: str
    context_id: str
    dates: tuple[date, ...]
    unit: str


class HealthRegisteredAbsenceV1(ReleaseModel):
    concept: str
    dates: tuple[date, ...] = Field(min_length=1, max_length=2)
    unit: str


class HealthRegisteredOriginalV1(ReleaseModel):
    issuer_id: str
    accession_number: str
    primary_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    facts: tuple[HealthRegisteredFactV1, ...]
    reviewed_absences: tuple[HealthRegisteredAbsenceV1, ...]


class HealthMappingProfileV1(ReleaseModel):
    protocol: str
    sources: tuple[HealthRegisteredOriginalV1, ...]


def mapping_profile() -> HealthMappingProfileV1:
    return HealthMappingProfileV1.model_validate_json(
        files("fundamental_service")
        .joinpath("resources/health-input-registry-v1.json")
        .read_bytes()
    )


def mapping_digest() -> str:
    return sha256_digest(mapping_profile())


def health_executable_digest() -> str:
    root = files("fundamental_service")
    return sha256_digest(
        {
            name: hashlib.sha256(root.joinpath(name).read_bytes()).hexdigest()
            for name in (
                "health_contracts.py",
                "health_inputs.py",
                "health_metrics.py",
                "health_publications.py",
                "historical_metric_arithmetic.py",
                "xbrl_precision.py",
            )
        }
    )


_ROLES: dict[str, str] = {
    "cash_capex": "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
    "sbc_cash_flow_addback": "us-gaap:ShareBasedCompensation",
    "commercial_paper": "us-gaap:CommercialPaper",
    "current_term_debt": "us-gaap:LongTermDebtCurrent",
    "noncurrent_term_debt": "us-gaap:LongTermDebtNoncurrent",
    "common_shares": "us-gaap:CommonStockSharesOutstanding",
    "diluted_weighted_average_shares": "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
    "reported_effective_tax_rate": "us-gaap:EffectiveIncomeTaxRateContinuingOperations",
    "gross_interest_expense": "us-gaap:InterestExpense",
    "equity": "us-gaap:StockholdersEquity",
    "cash_and_equivalents": "us-gaap:CashAndCashEquivalentsAtCarryingValue",
}
_STOCK_ROLES = {
    *CAPITAL_ROLES,
    "common_shares",
    "current_assets",
    "current_liabilities",
}


def unavailable(
    role: str,
    period: HealthPeriodV1,
    reason: str,
    *,
    status: UnavailableStatus = "missing_input",
    refs: tuple[ArtifactRefV1, ...] = (),
    evidence: HealthFiscalEvidenceV1 | HealthSourceReviewV1 | None = None,
    quality: QualityStatus = QualityStatus.ABSTAIN,
) -> HealthUnavailableInputV1:
    fields = dict(
        role=role,
        period_id=period.period_id,
        reason_code=reason,
        status=status,
        evidence_refs=refs,
        evidence=evidence,
        quality=quality,
    )
    return HealthUnavailableInputV1.model_validate(
        {**fields, "input_id": sha256_digest(fields)}
    )


def _available(
    *,
    role: str,
    period: HealthPeriodV1,
    start: date | None,
    end: date,
    value: Decimal,
    unit: str,
    evidence: HealthCanonicalEvidenceV1
    | HealthFiscalEvidenceV1
    | HealthMappedEvidenceV1,
    quality: QualityStatus,
) -> HealthAvailableInputV1:
    fields = dict(
        role=role,
        period_id=period.period_id,
        period_start=start,
        period_end=end,
        value=value,
        unit=unit,
        evidence=evidence,
        quality=quality,
        status="available",
    )
    return HealthAvailableInputV1.model_validate(
        {**fields, "input_id": sha256_digest(fields)}
    )


def supplemental_inputs(
    periods: tuple[HealthPeriodV1, ...],
    originals: tuple[tuple[ArtifactRefV1, OriginalValidationEvidenceV1], ...],
    binding: HealthBindingV1,
    policy: HealthPolicyV1,
) -> tuple[HealthInputV1, ...]:
    """Use only reviewed exact source contexts from admitted original reports.

    This health profile describes cash-flow SBC and unadjusted book capital.
    It does not extend the differently scoped valuation mapping profiles.
    """
    registry = mapping_profile()
    result: list[HealthInputV1] = []
    roles = tuple(_ROLES) + tuple("opening_" + role for role in CAPITAL_ROLES)
    for period in periods:
        for role in roles:
            base_role = role.removeprefix("opening_")
            instant = base_role in _STOCK_ROLES
            target_end = (
                period.start - timedelta(days=1)
                if role.startswith("opening_") and period.start
                else period.end
            )
            target_start = None if instant else period.start
            expected_unit = (
                "xbrli:shares"
                if base_role in {"common_shares", "diluted_weighted_average_shares"}
                else "xbrli:pure"
                if base_role == "reported_effective_tax_rate"
                else binding.scope.unit
            )
            candidates = []
            disclosed_missing = []
            eligible_source_seen = False
            absence_reviews = []
            for ref, validation in originals:
                original = validation.original
                if original is None or validation.issue_codes:
                    continue
                source, report = original.source, original.report
                entry = next(
                    (
                        entry
                        for entry in registry.sources
                        if (
                            entry.issuer_id,
                            entry.accession_number,
                            entry.primary_sha256,
                        )
                        == (
                            binding.scope.issuer_id,
                            source.accession_number,
                            source.content_hash,
                        )
                    ),
                    None,
                )
                if entry is None or source.available_at > binding.cutoff_at:
                    continue
                eligible_source_seen = eligible_source_seen or any(
                    fact.dates[-1] == target_end for fact in entry.facts
                )
                if any(
                    review.concept == _ROLES[base_role]
                    and review.dates
                    == ((target_end,) if instant else (target_start, target_end))
                    and review.unit == expected_unit
                    for review in entry.reviewed_absences
                ):
                    absence_reviews.append(
                        HealthReviewedOriginalV1(
                            original_ref=ref,
                            source_url=source.uri,
                            source_content_hash=source.content_hash,
                            accession_number=source.accession_number,
                            available_at=source.available_at,
                            parser_version=report.parser_version,
                            taxonomy_version=report.taxonomy_version,
                        )
                    )
                registered = [
                    fact
                    for fact in entry.facts
                    if fact.concept == _ROLES[base_role]
                    and fact.dates
                    == ((target_end,) if instant else (target_start, target_end))
                    and fact.unit == expected_unit
                ]
                for declared in registered:
                    matches = [
                        fact
                        for fact in report.facts
                        if fact.concept == declared.concept
                        and fact.context_id == declared.context_id
                        and fact.instant == (target_end if instant else None)
                        and fact.period_start == target_start
                        and fact.period_end == (None if instant else target_end)
                        and not fact.dimensions
                        and fact.entity_identifier == binding.scope.issuer_id
                        and fact.unit == expected_unit
                        and fact.namespace_uri is not None
                        and fact.namespace_uri.startswith("http://fasb.org/us-gaap/")
                        and fact.is_numeric
                    ]
                    if not matches:
                        disclosed_missing.append(ref)
                    for fact in matches:
                        try:
                            value = Decimal(fact.value)
                        except InvalidOperation:
                            disclosed_missing.append(ref)
                            continue
                        if not value.is_finite():
                            disclosed_missing.append(ref)
                        if value.is_finite():
                            candidates.append(
                                (source.available_at, fact, ref, validation)
                            )
            if not candidates:
                status: UnavailableStatus = (
                    "source_failure"
                    if disclosed_missing
                    else "missing_input"
                    if absence_reviews
                    else "unsupported"
                )
                reason = (
                    "HEALTH_DISCLOSED_INPUT_NOT_PARSED"
                    if disclosed_missing
                    else "HEALTH_INPUT_NOT_SEPARATELY_DISCLOSED"
                    if absence_reviews
                    else "HEALTH_INPUT_NOT_IN_REVIEWED_MAPPING"
                    if eligible_source_seen
                    else "HEALTH_SOURCE_MAPPING_SCOPE_UNREVIEWED"
                )
                result.append(
                    unavailable(
                        role,
                        period,
                        reason,
                        status=status,
                        refs=tuple(disclosed_missing)
                        if disclosed_missing
                        else tuple(review.original_ref for review in absence_reviews),
                        evidence=HealthSourceReviewV1(
                            concept=_ROLES[base_role],
                            period_start=target_start,
                            period_end=target_end,
                            unit=expected_unit,
                            mapping_policy_digest=policy.mapping_policy_digest,
                            originals=tuple(absence_reviews),
                        )
                        if absence_reviews and not disclosed_missing
                        else None,
                    )
                )
                continue
            latest = max(candidate[0] for candidate in candidates)
            selected = [candidate for candidate in candidates if candidate[0] == latest]
            precision_issue = numeric_duplicate_issue(
                (
                    Decimal(item[1].value),
                    int(item[1].decimals or "0")
                    if item[1].decimals not in {None, "INF"}
                    else None,
                )
                for item in selected
            )
            if precision_issue is not None:
                result.append(
                    unavailable(
                        role,
                        period,
                        "HEALTH_" + precision_issue,
                        status="conflict",
                        refs=tuple(dict.fromkeys(item[2] for item in selected)),
                    )
                )
                continue
            _, fact, ref, validation = max(
                selected,
                key=lambda item: (
                    item[1].decimals == "INF",
                    int(item[1].decimals or "0")
                    if item[1].decimals not in {None, "INF"}
                    else 0,
                    sha256_digest(item[1]),
                ),
            )
            assert validation.original is not None
            original = validation.original
            evidence = HealthMappedEvidenceV1(
                fact=fact,
                original_ref=ref,
                source_url=original.source.uri,
                source_content_hash=original.source.content_hash,
                accession_number=original.source.accession_number,
                available_at=original.source.available_at,
                parser_version=original.report.parser_version,
                taxonomy_version=original.report.taxonomy_version,
                mapping_policy_digest=policy.mapping_policy_digest,
                candidate_facts=tuple(
                    item[1]
                    for item in sorted(
                        selected, key=lambda item: sha256_digest(item[1])
                    )
                ),
            )
            result.append(
                _available(
                    role=role,
                    period=period,
                    start=target_start,
                    end=target_end,
                    value=Decimal(fact.value),
                    unit=expected_unit,
                    evidence=evidence,
                    quality=QualityStatus.VERIFIED,
                )
            )
    return tuple(result)


def annual_inputs(
    response: AnnualStatementsReadResponseV1,
    originals: tuple[tuple[ArtifactRefV1, OriginalValidationEvidenceV1], ...],
    policy: HealthPolicyV1,
) -> HealthInputBundleV1:
    statements = response.statements
    binding = HealthBindingV1(
        source_kind="annual_statement",
        manifest_digest=response.data_release_manifest_digest,
        source_result_digest=statements.statement_id,
        scope=statements.scope,
        cutoff_at=statements.cutoff_at,
        frequency="annual",
    )
    columns = statements.tables[0].columns
    periods = tuple(
        HealthPeriodV1(
            period_id=column.period_id,
            frequency="annual",
            start=column.period.period_start
            if isinstance(column.period, DurationStatementPeriodV1)
            else None,
            end=column.period.period_end
            if isinstance(column.period, DurationStatementPeriodV1)
            else column.period.instant
            if isinstance(column.period, InstantStatementPeriodV1)
            else column.period.reported_period_end,
            fiscal_label=column.fiscal_label,
        )
        for column in columns
    )
    ledger: dict[tuple[str, str], HealthInputV1] = {}
    aliases = {"total_equity": "equity"}
    wanted = {
        "revenue",
        "operating_income",
        "operating_cash_flow",
        "net_income",
        "cash_and_equivalents",
        "total_equity",
        "current_assets",
        "current_liabilities",
    }
    for table in statements.tables:
        for row in table.rows:
            if row.definition.row_id not in wanted:
                continue
            role = aliases.get(row.definition.row_id, row.definition.row_id)
            for column, cell in zip(table.columns, row.cells, strict=True):
                end = (
                    column.period.period_end
                    if isinstance(column.period, DurationStatementPeriodV1)
                    else column.period.instant
                    if isinstance(column.period, InstantStatementPeriodV1)
                    else column.period.reported_period_end
                )
                period = next((period for period in periods if period.end == end), None)
                if period is None:
                    continue
                if cell.status == "reported":
                    fact = cell.fact
                    assert isinstance(fact.value, Decimal)
                    item: HealthInputV1 = _available(
                        role=role,
                        period=period,
                        start=fact.period_start,
                        end=fact.period_end,
                        value=fact.value,
                        unit=fact.unit,
                        quality=cell.quality_status,
                        evidence=HealthCanonicalEvidenceV1(
                            fact=fact,
                            snapshot_id=cell.snapshot_id,
                            snapshot_manifest_digest=cell.snapshot_manifest_digest,
                            mapping_digest=cell.mapping_digest,
                        ),
                    )
                else:
                    status: UnavailableStatus = (
                        "conflict"
                        if "CONFLICT" in " ".join(cell.issue_codes)
                        else "source_failure"
                        if cell.quality_status is QualityStatus.ERROR
                        else "incomparable"
                        if cell.missing.status == "unresolved"
                        else "missing_input"
                    )
                    item = unavailable(
                        role,
                        period,
                        cell.missing.reason,
                        status=status,
                        refs=cell.evidence_refs,
                    )
                ledger[(period.period_id, role)] = item
    for item in supplemental_inputs(periods, originals, binding, policy):
        # Published statement values retain their already approved mappings.
        ledger.setdefault((item.period_id, item.role), item)
    return HealthInputBundleV1(
        binding=binding,
        periods=periods,
        inputs=tuple(ledger.values()),
        source_refs=tuple(ref for ref, _ in originals),
        policy=policy,
        comparison_issues=tuple(
            HealthComparisonIssueV1(
                earlier_period_id=check.earlier_period_id,
                later_period_id=check.later_period_id,
                roles=tuple(check.affected_row_ids),
                reason_codes=check.issue_codes
                or ("HEALTH_ANNUAL_PERIODS_NOT_COMPARABLE",),
            )
            for check in statements.comparability
            if check.status == "not_comparable"
        ),
    )


def fiscal_inputs(
    response: FiscalReadResultV2, policy: HealthPolicyV1
) -> HealthInputBundleV1:
    columns = response.binding.columns
    periods = []
    if isinstance(columns, FiscalQuarterColumnsV1):
        targets = [
            (target.period_id, target.period, target.period)
            for target in columns.periods
        ]
    else:
        targets = [
            (window.window_id, window.quarters[0].period, window.quarters[-1].period)
            for window in columns.windows
        ]
    for identity, first, last in targets:
        if first.kind != "duration" or last.kind != "duration":
            raise ValueError("health fiscal columns require duration periods")
        periods.append(
            HealthPeriodV1(
                period_id=identity,
                frequency=columns.frequency,
                start=first.start,
                end=last.end,
                fiscal_label=f"{last.fiscal_year}:{last.fiscal_period}",
                fiscal_year=last.fiscal_year,
                fiscal_slot=last.fiscal_period,
            )
        )
    binding = HealthBindingV1(
        source_kind="fiscal_statement",
        manifest_digest=response.binding.manifest_digest,
        source_result_digest=sha256_digest(response),
        scope=response.binding.scope,
        cutoff_at=response.binding.cutoff_at,
        frequency=columns.frequency,
    )
    nodes = {node.node_id: node for node in response.evidence.nodes}
    inputs: list[HealthInputV1] = []
    wanted = {
        "revenue",
        "operating_income",
        "operating_cash_flow",
        "net_income",
        "current_assets",
        "current_liabilities",
    }
    for row in response.rows:
        if row.row.row_id not in wanted:
            continue
        for period, cell in zip(periods, row.cells, strict=True):
            node = nodes[cell.node_id]
            if node.value is None:
                reason = node.reason_code or "HEALTH_FISCAL_INPUT_UNAVAILABLE"
                status: UnavailableStatus = (
                    "conflict"
                    if node.availability == "conflict"
                    else "incomparable"
                    if "basis" in reason or "scope" in reason or "period" in reason
                    else "unsupported"
                    if "unsupported" in reason
                    else "source_failure"
                    if node.quality is QualityStatus.ERROR
                    else "missing_input"
                )
                inputs.append(
                    unavailable(
                        row.row.row_id,
                        period,
                        reason,
                        status=status,
                        evidence=HealthFiscalEvidenceV1(
                            node=node, source_result_digest=binding.source_result_digest
                        ),
                        quality=node.quality,
                    )
                )
            else:
                inputs.append(
                    _available(
                        role=row.row.row_id,
                        period=period,
                        start=node.period.start
                        if node.period.kind == "duration"
                        else None,
                        end=node.period.end
                        if node.period.kind == "duration"
                        else node.period.instant,
                        value=node.value,
                        unit=binding.scope.unit,
                        quality=node.quality,
                        evidence=HealthFiscalEvidenceV1(
                            node=node, source_result_digest=binding.source_result_digest
                        ),
                    )
                )
    return HealthInputBundleV1(
        binding=binding,
        periods=tuple(periods),
        inputs=tuple(inputs),
        source_refs=tuple(
            source.source_validation_ref for source in response.evidence.source_uses
        ),
        policy=policy,
        fiscal_evidence=response.evidence,
    )
