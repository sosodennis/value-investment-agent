from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, model_validator

from .data_releases import ReleaseModel

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
EquityScope = Literal[
    "liabilities",
    "parent_permanent",
    "nci_permanent",
    "parent_temporary",
    "nci_temporary",
]


class StatementEquitySourceV1(ReleaseModel):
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


class StatementEquityObservationV1(ReleaseModel):
    observation_digest: Digest
    concept: str
    namespace: str
    context_id: str
    instant: date
    unit: Literal["iso4217:USD"]
    value: Decimal
    decimals: str
    element_paths: tuple[str, ...] = Field(min_length=1)
    document_hashes: tuple[Digest, ...] = Field(min_length=1)


class StatementEquityTermV1(ReleaseModel):
    observation_digest: Digest
    scopes: tuple[EquityScope, ...] = Field(min_length=1)


class StatementEquityEquationV1(ReleaseModel):
    check_id: str
    terms: tuple[tuple[Digest, int], ...] = Field(min_length=2)


class StatementEquityProvedV1(ReleaseModel):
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
                or observations[digest].value != 0
                for digest in self.reported_zero_disclosures
            )
        ):
            raise ValueError("STATEMENT_EQUITY_ZERO_DISCLOSURE_MISMATCH")
        if not refs <= set(observations) or any(
            item.instant != self.source.instant or not item.value.is_finite()
            for item in self.observations
        ):
            raise ValueError("STATEMENT_EQUITY_OBSERVATION_MISMATCH")
        return self


class StatementEquityRefusedV1(ReleaseModel):
    status: Literal["refused"] = "refused"
    policy_version: Literal["source-equity-partition-v1"] = "source-equity-partition-v1"
    source: StatementEquitySourceV1
    issue_codes: tuple[str, ...] = Field(min_length=1)
    witness_digests: tuple[Digest, ...] = ()


StatementEquityEvidenceV1 = Annotated[
    StatementEquityProvedV1 | StatementEquityRefusedV1, Field(discriminator="status")
]
