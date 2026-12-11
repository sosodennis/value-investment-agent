from __future__ import annotations
from typing import Literal

from .artifact_evidence import (
    EvidenceArtifactReader,
    read_retained_artifact,
    retained_artifact_operation,
)
from .automatic_mapping import (
    AutomaticMappingRequestV1,
    automatic_mapping_policy_digest,
    automatic_mapping_proposals,
    evaluate_automatic_mapping,
)
from .automatic_mapping_batch import (
    StatementMappingBatchDecisionV1,
    StatementMappingBatchRequestV1,
)
from .automatic_mapping_evidence import AutomaticMappingEvidenceChecks
from .data_releases import ArtifactRefV1, DataReleaseError
from .retained_annual_mapping import RetainedAnnualMappingPolicy
from .mapping_input_storage import read_mapping_batch_input
from .original_issuer import OriginalIssuerEvidenceV1
from .serialization import canonical_bytes
from .statement_cash_contracts import StatementCashEvidence, is_cash_proved
from .statement_contracts import (
    StatementProfileV1,
    StatementScopeV1,
    StatementAnnualColumnV1,
    DurationStatementPeriodV1,
    InstantStatementPeriodV1,
    StatementMissingEvidenceV1,
    StatementPeriodV1,
    StatementRowDefinitionV1,
    statement_period_id,
)
from .contracts import MissingValueV1, QualityStatus


def verify_statement_mapping_outcomes(
    reference: ArtifactRefV1,
    *,
    original: OriginalIssuerEvidenceV1,
    artifacts: EvidenceArtifactReader,
    source_revision: str,
    profile: StatementProfileV1,
    mapping_version: str,
    evidence_checks: AutomaticMappingEvidenceChecks | None = None,
    retained_policy: RetainedAnnualMappingPolicy | None = None,
    manifest_digest: str = "",
    structural_selection: bool = False,
) -> StatementMappingBatchDecisionV1:
    checks = evidence_checks or AutomaticMappingEvidenceChecks()
    reader = checks.reader(artifacts)
    with retained_artifact_operation(reader, (reference.artifact_id,)) as artifacts:
        batch = StatementMappingBatchDecisionV1.model_validate_json(
            read_retained_artifact(artifacts, reference)
        )
        _, request = read_mapping_batch_input(
            batch.input_digest,
            StatementMappingBatchRequestV1,
            artifacts=artifacts,
            original_checks=checks.originals,
            input_digests=checks.identities,
        )
        policy_digest = automatic_mapping_policy_digest()
        replay = None
        if batch.policy_digest != policy_digest and retained_policy is not None:
            retained_policy.require_context(
                policy_digest=batch.policy_digest,
                source_revision=source_revision,
                manifest_digest=manifest_digest,
                profile=profile,
                mapping_version=mapping_version,
            )
            replay = retained_policy
            policy_digest = replay.policy_digest
        if (
            (request.primary_selection_policy == "source-structural-primary-rows-v2")
            != structural_selection
            or request.original != original
            or request.statement_profile != profile
            or batch.statement_profile != profile
            or request.source_revision != source_revision
            or batch.source_revision != source_revision
            or batch.policy_digest != policy_digest
            or request.mapping_version != mapping_version
        ):
            raise DataReleaseError(
                "STATEMENT_MAPPING_OUTCOME_CONTEXT_MISMATCH",
                "statement mapping outcomes differ from their original source and installed policy",
            )
        contents = {
            ref.content_hash: read_retained_artifact(artifacts, ref)
            for ref in request.evidence_refs
        }
        for role in batch.roles:
            proposals = automatic_mapping_proposals(
                role.normalized_field,
                mapping_version=mapping_version,
                original=original,
                observed_only=True,
                input_digests=checks.identities,
                statement_profile=request.statement_profile
                if request.primary_selection_policy
                == "source-structural-primary-rows-v2"
                else None,
            )
            outcomes = role.proposal_decisions()
            if not proposals:
                if (
                    len(outcomes) != 1
                    or role.status != "abstain"
                    or role.reason_codes != ("MAPPING_AUTOMATIC_RULE_UNSUPPORTED",)
                    or role.decision is not None
                    or role.approval is not None
                ):
                    raise DataReleaseError(
                        "STATEMENT_MAPPING_OUTCOME_MISMATCH",
                        "unsupported statement role differs from its evaluator outcome",
                    )
                continue
            if len(outcomes) != len(proposals):
                raise DataReleaseError(
                    "STATEMENT_MAPPING_OUTCOME_MISMATCH",
                    "statement mapping alternatives differ from the installed policy",
                )
            for proposal, outcome in zip(proposals, outcomes, strict=True):
                single = AutomaticMappingRequestV1.model_validate(
                    {
                        "source_revision": request.source_revision,
                        "evaluator_id": request.evaluator_id,
                        "original": request.original,
                        "integrity": request.integrity,
                        "evidence_refs": request.evidence_refs,
                        "security_identity": request.security_identity,
                        "proposal": proposal,
                        **(
                            {"statement_profile": request.statement_profile}
                            if request.primary_selection_policy
                            == "source-structural-primary-rows-v2"
                            else {}
                        ),
                    },
                    context=checks.originals,
                )
                expected = (
                    replay.evaluate(single, contents=contents, evidence_checks=checks)
                    if replay is not None
                    else evaluate_automatic_mapping(
                        single, contents=contents, evidence_checks=checks
                    )
                )
                if outcome.decision is None:
                    raise DataReleaseError(
                        "STATEMENT_MAPPING_OUTCOME_MISMATCH",
                        "statement mapping evaluation lacks its retained decision",
                    )
                raw = read_retained_artifact(artifacts, outcome.decision)
                if (
                    raw != canonical_bytes(expected)
                    or outcome.status != expected.status
                    or outcome.reason_codes != expected.reason_codes
                ):
                    raise DataReleaseError(
                        "STATEMENT_MAPPING_OUTCOME_MISMATCH",
                        "statement row mapping outcome does not reproduce",
                    )
        return batch


def statement_missing_evidence(
    batch: StatementMappingBatchDecisionV1,
    reference: ArtifactRefV1,
    scope: StatementScopeV1,
    column: StatementAnnualColumnV1,
    observed_fields: set[str],
    *,
    cash_evidence: tuple[StatementCashEvidence, ...] = (),
) -> tuple[StatementMissingEvidenceV1, ...]:
    missing = []
    definitions: dict[str, StatementRowDefinitionV1] = {
        row.row_id: row for row in batch.statement_profile.rows
    }
    for role in batch.roles:
        cash_row = next(
            (
                row
                for proof in cash_evidence
                if is_cash_proved(proof)
                and isinstance(column.period, DurationStatementPeriodV1)
                and (proof.source.period_start, proof.source.period_end)
                == (column.period.period_start, column.period.period_end)
                for row in proof.rows
                if row.row_id == role.normalized_field
            ),
            None,
        )
        if role.normalized_field in observed_fields and (
            cash_row is None or cash_row.category == "selected"
        ):
            continue
        codes = tuple(
            sorted(
                {
                    code
                    for outcome in role.proposal_decisions()
                    for code in outcome.reason_codes
                }
            )
        ) or ("STATEMENT_ROW_EVIDENCE_UNRESOLVED",)
        if cash_row is not None:
            codes = cash_row.reason_codes or codes
        status: Literal["unresolved", "missing", "unsupported"] = "unresolved"
        reason = "No approved observation is available for this row in the original."
        if "MAPPING_STATEMENT_ROW_NOT_PRESENTED" in codes:
            status = "missing"
            reason = "Not separately presented in the reviewed primary statement."
        elif (
            batch.statement_profile.profile_id == "us-gaap-nonfinancial-annual-v4"
            and "STATEMENT_CASH_DISCLOSED_NOT_ADMITTED" in codes
        ):
            status = "unsupported"
            reason = "A disclosed source cash candidate was retained but not admitted to the logical statement."
        elif "MAPPING_AUTOMATIC_RULE_UNSUPPORTED" in codes or any(
            code.endswith("SCOPE_UNREVIEWED") for code in codes
        ):
            status = "unsupported"
            reason = "The installed mapping policy cannot establish this primary statement row."
        period: StatementPeriodV1 = column.period
        if definitions[
            role.normalized_field
        ].statement == "balance_sheet" and isinstance(
            period, DurationStatementPeriodV1
        ):
            period = InstantStatementPeriodV1(instant=period.period_end)
        missing.append(
            StatementMissingEvidenceV1.model_validate(
                dict(
                    row_id=role.normalized_field,
                    period_id=statement_period_id(scope, period),
                    missing=MissingValueV1(status=status, reason=reason),
                    quality_status=QualityStatus.PROVISIONAL,
                    issue_codes=codes,
                    evidence_refs=(reference,),
                )
            )
        )
    return tuple(missing)
