from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)

from .fundamental_contracts import (
    CanonicalDecimal,
    FundamentalCandidateRejectionV1,
    FundamentalCanonicalFactV1,
    FundamentalMissingValueV1,
    FundamentalQualityStatus,
)
from .statement_cash_contracts import (
    CASH_ROW_IDS,
    StatementCashEvidence,
    StatementCashProofRefV1,
    StatementCashProvedV2,
    StatementCashScopeV1,
    is_cash_proved,
)


def _canonical_statement_value(value: object) -> object:
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _canonical_statement_value(item) for key, item in value.items()}
    if isinstance(value, tuple | list):
        return [_canonical_statement_value(item) for item in value]
    return value


def _statement_digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            _canonical_statement_value(value),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()


class StatementTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StatementArtifactRefV1(StatementTransportModel):
    artifact_id: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: str = Field(min_length=1)
    role: str = Field(min_length=1)


class StatementMappingV1(StatementTransportModel):
    contract_version: Literal["fundamental.v1"]
    decision_id: str
    source_concept: str
    normalized_field: str
    mapping_version: str
    anchor_concept: str | None = None
    confidence: Literal["high", "medium", "low", "unresolved"]
    evidence_refs: tuple[str, ...] = ()
    reviewer: str | None = None
    reviewed_at: AwareDatetime | None = None
    status: Literal["approved", "provisional", "ambiguous", "rejected"]
    security_scope: Literal["issuer"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    accounting_rules: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    observation_scope: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class StatementSourceRecordV1(StatementTransportModel):
    source_id: str
    uri: str
    role: Literal[
        "filing",
        "company_facts",
        "taxonomy",
        "acquisition",
        "macro",
        "market",
        "reference",
    ]
    available_at: AwareDatetime
    captured_at: AwareDatetime
    publication_at: AwareDatetime | None = None
    http_status: int = Field(ge=100, le=599)
    media_type: str
    terms_reference: str
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_hash: str | None = None
    parser_version: str
    accession_number: str | None = None
    form: str | None = None
    filing_date: date | None = None
    filed_at: AwareDatetime | None = None
    filing_version: str | None = None
    is_amendment: bool = False
    amends_accession: str | None = None
    supersedes_accession: str | None = None
    amendment_scope: Literal["valuation_relevant", "unrelated", "unknown"] | None = None
    taxonomy_manifest_id: str | None = None
    response_headers: tuple[tuple[str, str], ...] = ()
    declared_size: int | None = None
    received_size: int | None = None
    point_in_time_relevant: bool = True


StatementSeverity = Literal["info", "warning", "error", "fatal"]

Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]

StatementKind = Literal["income_statement", "balance_sheet", "cash_flow"]

StatementRowId = Literal[
    "revenue",
    "cost_of_revenue",
    "gross_profit",
    "operating_income",
    "income_before_tax",
    "income_tax_expense",
    "net_income",
    "cash_and_equivalents",
    "operating_current_receivables",
    "inventory",
    "current_assets",
    "property_plant_and_equipment",
    "total_assets",
    "operating_current_payables",
    "current_liabilities",
    "total_liabilities",
    "total_equity",
    "liabilities_and_equity",
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
    "effect_of_exchange_rates_on_cash",
    "net_change_in_cash",
    "cash_flow_beginning_balance",
    "cash_flow_ending_balance",
]

ValuePeriodRole = Literal["duration", "period_end", "day_before_period_start"]

CashBasis = Literal["cash_and_equivalents", "cash_equivalents_and_restricted_cash"]


class StatementScopeV1(StatementTransportModel):
    issuer_id: str = Field(min_length=1)
    security_id: str | None
    security_scope: str
    entity_scope: str
    currency: str
    unit: str
    consolidation_scope: Literal["consolidated"] = "consolidated"


class DurationStatementPeriodV1(StatementTransportModel):
    kind: Literal["duration"] = "duration"
    period_start: date
    period_end: date


class InstantStatementPeriodV1(StatementTransportModel):
    kind: Literal["instant"] = "instant"
    instant: date


class UnresolvedStatementPeriodV1(StatementTransportModel):
    kind: Literal["unresolved"] = "unresolved"
    reported_period_end: date
    missing: FundamentalMissingValueV1
    source_outcome_ref: StatementArtifactRefV1


StatementPeriodV1 = Annotated[
    DurationStatementPeriodV1 | InstantStatementPeriodV1 | UnresolvedStatementPeriodV1,
    Field(discriminator="kind"),
]


class StatementColumnV1(StatementTransportModel):
    period_id: Digest
    fiscal_label: str
    period: StatementPeriodV1
    duration_days: int | None
    calendar: Literal["52_week", "53_week", "calendar_year", "other", "unresolved"]


class StatementRowDefinitionV1(StatementTransportModel):
    row_id: StatementRowId
    statement: StatementKind
    label: str
    value_period_role: ValuePeriodRole
    concepts: tuple[str, ...] = Field(min_length=1)
    sign_policy: Literal["reported_signed_decimal_v1"] = "reported_signed_decimal_v1"


class StatementProfileV1(StatementTransportModel):
    profile_id: Literal[
        "us-gaap-nonfinancial-annual-v1",
        "us-gaap-nonfinancial-annual-v2",
        "us-gaap-nonfinancial-annual-v3",
        "us-gaap-nonfinancial-annual-v4",
    ]
    contract_version: Literal["fundamental.annual-statements.v1"]
    rows: tuple[StatementRowDefinitionV1, ...]
    selection_policy: Literal["canonical-pit-exact-row-key-v1"]
    reconciliation_policy: Literal[
        "reported-decimals-half-unit-sum-v1",
        "source-equity-partition-reported-decimals-v2",
        "source-cash-relations-reported-decimals-v3",
        "source-cash-relations-reported-decimals-v4",
    ]
    comparability_policy: Literal["actual-annual-periods-no-annualization-v1"]
    executable_digest: Digest
    history_coverage_target: Literal[5] = 5
    supported_history_threshold: None = None

    @model_validator(mode="after")
    def profile_reconciliation_policy_is_exact(self) -> StatementProfileV1:
        expected = {
            "us-gaap-nonfinancial-annual-v1": "reported-decimals-half-unit-sum-v1",
            "us-gaap-nonfinancial-annual-v2": "source-equity-partition-reported-decimals-v2",
            "us-gaap-nonfinancial-annual-v3": "source-cash-relations-reported-decimals-v3",
            "us-gaap-nonfinancial-annual-v4": "source-cash-relations-reported-decimals-v4",
        }[self.profile_id]
        if self.reconciliation_policy != expected:
            raise ValueError("STATEMENT_PROFILE_RECONCILIATION_POLICY_MISMATCH")
        return self

    @property
    def cash_policy(
        self,
    ) -> (
        Literal[
            "source-primary-cash-relations-v1",
            "source-primary-cash-relations-v2",
        ]
        | None
    ):
        if self.profile_id == "us-gaap-nonfinancial-annual-v3":
            return "source-primary-cash-relations-v1"
        if self.profile_id == "us-gaap-nonfinancial-annual-v4":
            return "source-primary-cash-relations-v2"
        return None


class StatementFactEvidenceV1(StatementTransportModel):
    fact: FundamentalCanonicalFactV1
    mapping: StatementMappingV1
    source: StatementSourceRecordV1
    snapshot_id: str = Field(min_length=1)
    snapshot_manifest_digest: Digest
    mapping_evidence_refs: tuple[StatementArtifactRefV1, ...] = ()
    cash_basis: CashBasis | None = None
    cash_scope: StatementCashScopeV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cash_proof_ref: StatementCashProofRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class StatementAvailableSourceV1(StatementTransportModel):
    kind: Literal["available"] = "available"
    accession_number: str
    available_at: AwareDatetime
    report_period_end: date
    outcome_ref: StatementArtifactRefV1
    fact_ids: tuple[str, ...]


class StatementUnavailableSourceV1(StatementTransportModel):
    kind: Literal["unavailable"] = "unavailable"
    accession_number: str
    available_at: AwareDatetime
    report_period_end: date
    outcome_ref: StatementArtifactRefV1
    quality_status: FundamentalQualityStatus
    missing: FundamentalMissingValueV1
    issue_codes: tuple[str, ...] = Field(min_length=1)


StatementSourceOutcomeV1 = Annotated[
    StatementAvailableSourceV1 | StatementUnavailableSourceV1,
    Field(discriminator="kind"),
]


class StatementNumericFactV1(FundamentalCanonicalFactV1):
    value: CanonicalDecimal


class ReportedStatementCellV1(StatementTransportModel):
    status: Literal["reported"] = "reported"
    cell_id: Digest
    row_id: StatementRowId
    period_id: Digest
    selected_version_id: Digest
    fact: StatementNumericFactV1
    snapshot_id: str
    snapshot_manifest_digest: Digest
    mapping_digest: Digest
    mapping_evidence_refs: tuple[StatementArtifactRefV1, ...]
    cash_basis: CashBasis | None
    cash_scope: StatementCashScopeV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cash_proof_ref: StatementCashProofRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    selection_reason: str
    selection_kind: Literal["original", "amended", "later_comparative"]
    source_report_period_end: date
    candidate_fact_ids: tuple[str, ...]
    rejected_candidates: tuple[FundamentalCandidateRejectionV1, ...]
    quality_status: FundamentalQualityStatus = "verified"


class UnavailableStatementCellV1(StatementTransportModel):
    status: Literal["unavailable"] = "unavailable"
    cell_id: Digest
    row_id: StatementRowId
    period_id: Digest
    missing: FundamentalMissingValueV1
    quality_status: FundamentalQualityStatus
    issue_codes: tuple[str, ...] = Field(min_length=1)
    evidence_refs: tuple[StatementArtifactRefV1, ...]
    candidate_fact_ids: tuple[str, ...] = ()
    rejected_candidates: tuple[FundamentalCandidateRejectionV1, ...] = ()


StatementCellV1 = Annotated[
    ReportedStatementCellV1 | UnavailableStatementCellV1, Field(discriminator="status")
]


class StatementRowV1(StatementTransportModel):
    definition: StatementRowDefinitionV1
    cells: tuple[StatementCellV1, ...]


class StatementTableV1(StatementTransportModel):
    statement: StatementKind
    columns: tuple[StatementColumnV1, ...]
    rows: tuple[StatementRowV1, ...]


class StatementComparabilityV1(StatementTransportModel):
    earlier_period_id: Digest
    later_period_id: Digest
    status: Literal["comparable", "limited", "not_comparable"]
    issue_codes: tuple[str, ...]
    affected_row_ids: tuple[StatementRowId, ...] = ()


EquityScope = Literal[
    "liabilities",
    "parent_permanent",
    "nci_permanent",
    "parent_temporary",
    "nci_temporary",
]


class StatementEquitySourceV1(StatementTransportModel):
    issuer_id: str
    accession_number: str
    source_url: str
    raw_content_hash: Digest
    parser_input_hash: Digest
    parser_report_digest: Digest
    instant: date
    cutoff_at: AwareDatetime
    available_at: AwareDatetime
    structure_digest: Digest | None
    surface_digest: Digest | None


class StatementEquityObservationV1(StatementTransportModel):
    observation_digest: Digest
    concept: str
    namespace: str
    context_id: str
    instant: date
    unit: Literal["iso4217:USD"]
    value: CanonicalDecimal
    decimals: str
    element_paths: tuple[str, ...] = Field(min_length=1)
    document_hashes: tuple[Digest, ...] = Field(min_length=1)


class StatementEquityTermV1(StatementTransportModel):
    observation_digest: Digest
    scopes: tuple[EquityScope, ...] = Field(min_length=1)


class StatementEquityEquationV1(StatementTransportModel):
    check_id: str
    terms: tuple[tuple[Digest, int], ...] = Field(min_length=2)


class StatementEquityProvedV1(StatementTransportModel):
    status: Literal["proved"] = "proved"
    policy_version: Literal["source-equity-partition-v1"] = "source-equity-partition-v1"
    source: StatementEquitySourceV1
    parent_equity_definition: Literal["parent-excluding-nci-and-temporary-equity"] = (
        "parent-excluding-nci-and-temporary-equity"
    )
    role_uri: str
    document_name: str
    table_path: str
    amount_column: int
    observations: tuple[StatementEquityObservationV1, ...]
    components: tuple[StatementEquityTermV1, ...]
    corroborations: tuple[StatementEquityEquationV1, ...]
    covered_row_digests: tuple[Digest, ...]
    relationship_digests: tuple[Digest, ...]
    excluded_nil_disclosures: tuple[Digest, ...]
    reported_zero_disclosures: tuple[Digest, ...] = Field(
        default_factory=tuple, exclude_if=lambda value: not value
    )
    absent_reported_scopes: tuple[EquityScope, ...]
    component_census_digest: Digest

    @model_validator(mode="after")
    def partition_is_disjoint_and_closed(self) -> StatementEquityProvedV1:
        observations = {item.observation_digest: item for item in self.observations}
        if len(observations) != len(self.observations):
            raise ValueError("STATEMENT_EQUITY_OBSERVATION_DUPLICATE")
        scopes = [scope for term in self.components for scope in term.scopes]
        if (
            len(scopes) != len(set(scopes))
            or len(set(self.absent_reported_scopes)) != len(self.absent_reported_scopes)
            or set(scopes) & set(self.absent_reported_scopes)
        ):
            raise ValueError("STATEMENT_EQUITY_COMPONENT_OVERLAP")
        if set(scopes) | set(self.absent_reported_scopes) != {
            "liabilities",
            "parent_permanent",
            "nci_permanent",
            "parent_temporary",
            "nci_temporary",
        } or not {"liabilities", "parent_permanent"} <= set(scopes):
            raise ValueError("STATEMENT_EQUITY_PARTITION_INCOMPLETE")
        refs = {term.observation_digest for term in self.components} | {
            digest for equation in self.corroborations for digest, _ in equation.terms
        }
        if (
            len(set(self.reported_zero_disclosures))
            != len(self.reported_zero_disclosures)
            or set(self.reported_zero_disclosures)
            & (refs | set(self.excluded_nil_disclosures))
            or any(
                digest not in observations
                or observations[digest].concept != "us-gaap:CommitmentsAndContingencies"
                or Decimal(observations[digest].value) != 0
                for digest in self.reported_zero_disclosures
            )
        ):
            raise ValueError("STATEMENT_EQUITY_ZERO_DISCLOSURE_MISMATCH")
        if not refs <= set(observations) or any(
            item.instant != self.source.instant or not Decimal(item.value).is_finite()
            for item in self.observations
        ):
            raise ValueError("STATEMENT_EQUITY_OBSERVATION_MISMATCH")
        return self


class StatementEquityRefusedV1(StatementTransportModel):
    status: Literal["refused"] = "refused"
    policy_version: Literal["source-equity-partition-v1"] = "source-equity-partition-v1"
    source: StatementEquitySourceV1
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witness_digests: tuple[Digest, ...] = ()


StatementEquityEvidenceV1 = Annotated[
    StatementEquityProvedV1 | StatementEquityRefusedV1, Field(discriminator="status")
]


class StatementReconciliationV1(StatementTransportModel):
    statement: StatementKind
    period_id: Digest
    check_id: str
    status: Literal["passed", "rounding", "unresolved", "not_applicable", "failed"]
    severity: StatementSeverity
    expression: str
    input_fact_ids: tuple[str, ...]
    difference: CanonicalDecimal | None
    tolerance: CanonicalDecimal | None
    issue_codes: tuple[str, ...]
    policy_version: Literal[
        "reported-decimals-half-unit-sum-v1",
        "source-equity-partition-reported-decimals-v2",
        "source-cash-relations-reported-decimals-v3",
        "source-cash-relations-reported-decimals-v4",
    ]
    equity_evidence: StatementEquityEvidenceV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cash_evidence_digest: Digest | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class StatementCoverageV1(StatementTransportModel):
    period_id: Digest
    statement: StatementKind
    fiscal_label: str
    reported_rows: int
    declared_rows: int
    unavailable_row_ids: tuple[StatementRowId, ...]


class AnnualStatementsV1(StatementTransportModel):
    contract_version: Literal["fundamental.annual-statements.v1"]
    statement_id: Digest
    input_digest: Digest
    scope: StatementScopeV1
    cutoff_at: AwareDatetime
    profile: StatementProfileV1
    tables: tuple[StatementTableV1, ...]
    source_outcomes: tuple[StatementSourceOutcomeV1, ...]
    candidate_evidence: tuple[StatementFactEvidenceV1, ...]
    coverage: tuple[StatementCoverageV1, ...]
    comparability: tuple[StatementComparabilityV1, ...]
    reconciliations: tuple[StatementReconciliationV1, ...]
    cash_evidence: tuple[StatementCashEvidence, ...] = Field(
        default_factory=tuple, exclude_if=lambda value: not value
    )
    quality_status: FundamentalQualityStatus
    valuation_eligibility: Literal["not_evaluated"] = "not_evaluated"

    @model_validator(mode="after")
    def cash_transport_membership_is_exact(self) -> AnnualStatementsV1:
        if self.profile.cash_policy is None:
            return self
        proofs = {
            _statement_digest(item.model_dump(mode="python")): item
            for item in self.cash_evidence
        }
        if len(proofs) != len(self.cash_evidence):
            raise ValueError("STATEMENT_CASH_EVIDENCE_DUPLICATE")
        sources = {item.accession_number: item for item in self.source_outcomes}
        for proof in self.cash_evidence:
            source = sources.get(proof.source.accession_number)
            if not isinstance(source, StatementAvailableSourceV1) or (
                proof.source.issuer_id != self.scope.issuer_id
                or proof.source.cutoff_at != self.cutoff_at
                or proof.source.available_at != source.available_at
                or proof.source.period_end > source.report_period_end
            ):
                raise ValueError("STATEMENT_CASH_SOURCE_IDENTITY_MISMATCH")
            if (
                proof.policy_version == "source-primary-cash-relations-v2"
                and (self.profile.profile_id != "us-gaap-nonfinancial-annual-v4")
                or (
                    self.profile.profile_id == "us-gaap-nonfinancial-annual-v3"
                    and proof.policy_version != "source-primary-cash-relations-v1"
                )
            ):
                raise ValueError("STATEMENT_CASH_POLICY_PROFILE_MISMATCH")
        candidates = {item.fact.fact_id: item for item in self.candidate_evidence}
        for evidence in self.candidate_evidence:
            fact = evidence.fact
            if fact.normalized_field not in CASH_ROW_IDS:
                if (
                    evidence.cash_scope is not None
                    or evidence.cash_proof_ref is not None
                ):
                    raise ValueError("STATEMENT_CASH_FACT_ROLE_MISMATCH")
                continue
            reference = evidence.cash_proof_ref
            proof = proofs.get(reference.proof_digest) if reference else None
            if (
                not is_cash_proved(proof)
                or self.profile.profile_id == "us-gaap-nonfinancial-annual-v3"
                and isinstance(proof, StatementCashProvedV2)
                or reference is None
            ):
                raise ValueError("STATEMENT_CASH_FACT_PROOF_REQUIRED")
            observation = next(
                (
                    item
                    for item in proof.observations
                    if item.observation_digest == reference.observation_digest
                ),
                None,
            )
            row = next(
                (item for item in proof.rows if item.row_id == reference.row_id), None
            )
            if (
                observation is None
                or row is None
                or (
                    reference.observation_digest not in row.selected_observation_digests
                    or reference.row_id != fact.normalized_field
                    or observation.scope != evidence.cash_scope
                    or proof.source.accession_number != fact.accession_number
                    or proof.source.raw_content_hash != evidence.source.content_hash
                    or fact.source.content_hash != proof.source.raw_content_hash
                    or observation.concept != fact.concept
                    or observation.context_id != fact.context.context_id
                    or observation.unit != fact.unit
                    or not isinstance(fact.value, str)
                    or Decimal(observation.value) != Decimal(fact.value)
                    or observation.instant != fact.instant
                    or observation.period_start != fact.period_start
                    or observation.period_end
                    != (fact.period_end if fact.instant is None else None)
                    or (
                        None
                        if observation.decimals == "INF"
                        else int(observation.decimals)
                    )
                    != fact.decimals
                )
            ):
                raise ValueError("STATEMENT_CASH_FACT_PROOF_MISMATCH")
        for table in self.tables:
            for row in table.rows:
                for cell in row.cells:
                    if (
                        not isinstance(cell, ReportedStatementCellV1)
                        or cell.row_id not in CASH_ROW_IDS
                    ):
                        continue
                    evidence = candidates.get(cell.fact.fact_id)
                    if evidence is None or (
                        evidence.fact.model_dump(
                            exclude={"point_in_time_policy", "selection_reason"}
                        )
                        != cell.fact.model_dump(
                            exclude={"point_in_time_policy", "selection_reason"}
                        )
                        or evidence.cash_scope != cell.cash_scope
                        or evidence.cash_proof_ref != cell.cash_proof_ref
                    ):
                        raise ValueError("STATEMENT_CASH_CELL_PROOF_MISMATCH")
        if any(
            check.cash_evidence_digest is not None
            and check.cash_evidence_digest not in proofs
            for check in self.reconciliations
        ):
            raise ValueError("STATEMENT_CASH_CHECK_PROOF_MISMATCH")
        return self


class AnnualStatementsReadRequestV1(StatementTransportModel):
    contract_version: Literal["fundamental.annual-statements.v1"] = (
        "fundamental.annual-statements.v1"
    )
    data_release_manifest_digest: Digest
    cutoff_at: AwareDatetime


class AnnualStatementsReadResponseV1(StatementTransportModel):
    contract_version: Literal["fundamental.annual-statements.v1"]
    data_release_manifest_digest: Digest
    statements: AnnualStatementsV1

    @model_validator(mode="after")
    def validate_transport_binding(self) -> AnnualStatementsReadResponseV1:
        statement = self.statements
        if (
            _statement_digest(
                statement.model_dump(mode="python", exclude={"statement_id"})
            )
            != statement.statement_id
        ):
            raise ValueError("STATEMENT_RESULT_DIGEST_MISMATCH")
        all_periods: set[str] = set()
        cell_ids: set[str] = set()
        candidate_ids = {item.fact.fact_id for item in statement.candidate_evidence}
        for table in statement.tables:
            periods = tuple(column.period_id for column in table.columns)
            if len(set(periods)) != len(periods):
                raise ValueError("STATEMENT_PERIOD_DUPLICATE")
            all_periods.update(periods)
            for row in table.rows:
                if (
                    row.definition.statement != table.statement
                    or tuple(cell.period_id for cell in row.cells) != periods
                ):
                    raise ValueError("STATEMENT_ROW_PERIOD_MISMATCH")
                for cell in row.cells:
                    if cell.row_id != row.definition.row_id or cell.cell_id in cell_ids:
                        raise ValueError("STATEMENT_CELL_IDENTITY_MISMATCH")
                    cell_ids.add(cell.cell_id)
                    if isinstance(cell, ReportedStatementCellV1):
                        fact = cell.fact
                        if not isinstance(fact.value, str):
                            raise ValueError("STATEMENT_VALUE_NOT_DECIMAL")
                        try:
                            value = Decimal(fact.value)
                        except InvalidOperation as error:
                            raise ValueError("STATEMENT_VALUE_NOT_DECIMAL") from error
                        if not value.is_finite():
                            raise ValueError("STATEMENT_VALUE_NOT_DECIMAL")
                        if (
                            fact.issuer_id != statement.scope.issuer_id
                            or fact.normalized_field != cell.row_id
                            or fact.available_at > statement.cutoff_at
                        ):
                            raise ValueError("STATEMENT_FACT_SCOPE_MISMATCH")
                        if (
                            fact.fact_id not in candidate_ids
                            or fact.fact_id not in cell.candidate_fact_ids
                        ):
                            raise ValueError("STATEMENT_SELECTED_EVIDENCE_MISSING")
                        if (
                            not fact.context.context_id
                            or fact.context.concept_qname != fact.concept
                            or fact.source.content_hash == ""
                            or fact.source.accession_number != fact.accession_number
                        ):
                            raise ValueError("STATEMENT_FACT_EVIDENCE_MISMATCH")
        if len({table.statement for table in statement.tables}) != len(
            statement.tables
        ):
            raise ValueError("STATEMENT_TABLE_DUPLICATE")
        if any(
            item.period_id not in all_periods
            for item in (*statement.coverage, *statement.reconciliations)
        ):
            raise ValueError("STATEMENT_PERIOD_REFERENCE_MISMATCH")
        return self
