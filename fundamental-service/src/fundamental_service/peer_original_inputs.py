"""Retain original-period witnesses already admitted in the bound annual publication."""

from __future__ import annotations

from decimal import Decimal

from .contracts import QualityStatus
from .health_contracts import (
    HealthAvailableInputV1,
    HealthCanonicalEvidenceV1,
    HealthMetricsV1,
    HealthUnavailableInputV1,
    HealthInputV1,
)
from .peer_contracts import PeerCohortV1, PeerOriginalInputV1
from .serialization import sha256_digest
from .source_errors import SnapshotError
from .statement_contracts import AnnualStatementsReadResponseV1


def original_peer_inputs(
    annual: AnnualStatementsReadResponseV1,
    health: HealthMetricsV1,
    cohort: PeerCohortV1,
) -> tuple[PeerOriginalInputV1, ...]:
    binding = health.binding
    if (
        annual.data_release_manifest_digest != binding.manifest_digest
        or annual.statements.statement_id != binding.source_result_digest
        or annual.statements.scope != binding.scope
        or annual.statements.cutoff_at != binding.cutoff_at
    ):
        raise SnapshotError(
            "PEER_ANNUAL_BINDING_MISMATCH",
            "Original witnesses differ from the selected health publication",
        )
    result = []
    for period in cohort.periods:
        matches = [
            p
            for p in health.periods
            if (p.start, p.end, p.frequency)
            == (period.start, period.end, period.frequency)
        ]
        if len(matches) != 1:
            continue
        health_period = matches[0]
        sources = [
            source
            for source in cohort.reviewed_originals
            if source.issuer_id == binding.scope.issuer_id and source.period == period
        ]
        for role in ("revenue", "operating_income", "net_income"):
            operand: HealthInputV1
            candidates = [
                e
                for e in annual.statements.candidate_evidence
                if e.fact.normalized_field == role
                and e.fact.period_start == period.start
                and e.fact.period_end == period.end
                and e.fact.instant is None
                and any(
                    e.fact.accession_number == source.accession_number
                    and e.fact.source.content_hash == source.primary_sha256
                    for source in sources
                )
            ]
            identity = sha256_digest(
                {
                    "purpose": "peer-original-period-witness-v1",
                    "binding": binding,
                    "period": period,
                    "role": role,
                    "candidate_fact_ids": tuple(
                        sorted(e.fact.fact_id for e in candidates)
                    ),
                }
            )
            if len(candidates) != 1:
                operand = HealthUnavailableInputV1(
                    input_id=identity,
                    role=role,
                    period_id=health_period.period_id,
                    status="missing_input",
                    reason_code="PEER_ORIGINAL_WITNESS_MISSING_OR_AMBIGUOUS",
                )
            else:
                evidence = candidates[0]
                fact = evidence.fact
                assert isinstance(fact.value, Decimal)
                operand = HealthAvailableInputV1(
                    input_id=identity,
                    role=role,
                    period_id=health_period.period_id,
                    period_start=fact.period_start,
                    period_end=period.end,
                    value=fact.value,
                    unit=fact.unit,
                    quality=QualityStatus.VERIFIED,
                    evidence=HealthCanonicalEvidenceV1(
                        fact=fact,
                        snapshot_id=evidence.snapshot_id,
                        snapshot_manifest_digest=evidence.snapshot_manifest_digest,
                        mapping_digest=sha256_digest(evidence.mapping),
                    ),
                )
            result.append(
                PeerOriginalInputV1(issuer_id=binding.scope.issuer_id, operand=operand)
            )
    return tuple(result)
