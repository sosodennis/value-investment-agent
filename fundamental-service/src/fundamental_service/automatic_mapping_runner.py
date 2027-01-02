"""Evaluate, retain and sign automatic mapping decisions without human review."""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import Field, TypeAdapter
from sqlalchemy.exc import SQLAlchemyError

from .automatic_mapping import (
    AUTOMATIC_MAPPING_INPUT_ROLE,
    AutomaticMappingDecisionV1,
    AutomaticMappingRequestV1,
    automatic_mapping_policy_digest,
    automatic_mapping_proposals,
    evaluate_automatic_mapping,
)
from .automatic_mapping_evidence import AutomaticMappingSourceV1
from .automatic_mapping_batch import (
    AutomaticMappingBatchDecisionV1,
    AutomaticMappingBatchRequestV1,
    AutomaticMappingProposalDecisionV1,
    AutomaticMappingRoleDecisionV1,
    StatementMappingBatchRequestV1,
    StatementMappingBatchDecisionV1,
)
from .automatic_mapping_evidence import AutomaticMappingEvidenceChecks
from .command_artifacts import EvidenceArtifactStore, command_artifacts
from .data_releases import (
    ArtifactRefV1,
    DataReleaseError,
    DataReleaseTrustRootsV1,
    ReleaseModel,
    sign_automatic_mapping_approval,
    verify_mapping_review_evidence,
)
from .mapping_input_storage import publish_mapping_input
from .parser_action_evidence import require_current_parser_action_refs
from .parser_action_identity import ParserBuildChecks
from .statement_profiles import annual_statement_profile, statement_executable_digest
from .replay import ArtifactPublicationV1
from .serialization import canonical_bytes, sha256_digest
from .source_errors import SnapshotError


class AutomaticMappingReceiptV1(ReleaseModel):
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    input_publication: ArtifactPublicationV1
    parser_report_publication: ArtifactPublicationV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    decision_publication: ArtifactPublicationV1
    approval_publication: ArtifactPublicationV1 | None


def _require_machine_identity(
    request: AutomaticMappingSourceV1,
    *,
    trust_roots: DataReleaseTrustRootsV1,
    private_key: Ed25519PrivateKey,
) -> None:
    require_automatic_mapping_authority(
        request.evaluator_id, trust_roots=trust_roots, private_key=private_key
    )


def require_automatic_mapping_authority(
    evaluator_id: str,
    *,
    trust_roots: DataReleaseTrustRootsV1,
    private_key: Ed25519PrivateKey,
) -> None:
    """Validate deployment authority before acquiring any mapping inputs."""
    evaluator = trust_roots.automatic_mapping_evaluators.get(evaluator_id)
    if (
        evaluator is None
        or evaluator.policy_digest != automatic_mapping_policy_digest()
        or private_key.public_key().public_bytes_raw()
        != base64.b64decode(evaluator.public_key_ed25519_base64, validate=True)
    ):
        raise DataReleaseError(
            "MAPPING_AUTOMATIC_AUTHORITY_MISMATCH",
            "machine key and executable policy must match deployment trust roots",
        )


def approve_mapping(
    request: AutomaticMappingRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    trust_roots: DataReleaseTrustRootsV1,
    private_key: Ed25519PrivateKey,
    evidence_checks: AutomaticMappingEvidenceChecks | None = None,
) -> AutomaticMappingReceiptV1:
    _require_machine_identity(request, trust_roots=trust_roots, private_key=private_key)
    if evidence_checks is None:
        evidence_checks = AutomaticMappingEvidenceChecks()
    evidence_checks.require_parser_actions(request, artifacts=artifacts)
    contents = {}
    for ref in request.evidence_refs:
        try:
            record = artifacts.get(ref.artifact_id)
        except SnapshotError as error:
            if error.code == "ARTIFACT_NOT_FOUND":
                continue
            raise
        if (
            record.status != "valid"
            or record.retention != "evidence"
            or record.media_type != ref.media_type
            or record.content_hash != ref.content_hash
        ):
            continue
        try:
            contents[ref.content_hash] = artifacts.read(ref.artifact_id)
        except SnapshotError as error:
            if error.code not in {
                "ARTIFACT_BYTES_UNAVAILABLE",
                "CONTENT_NOT_FOUND",
                "CONTENT_CORRUPT",
                "ARTIFACT_NOT_FOUND",
            }:
                raise
    decision = evaluate_automatic_mapping(
        request, contents=contents, evidence_checks=evidence_checks
    )
    input_digest, output_digest = decision.input_digest, sha256_digest(decision)
    parser_report_publication, input_publication = publish_mapping_input(
        request,
        request.original,
        artifacts=artifacts,
        evidence_refs=request.evidence_refs,
        input_digests=evidence_checks.identities,
    )
    decision_publication = artifacts.put_with_receipt(
        "automatic-mapping-decision-" + output_digest,
        decision,
        dependency_hashes=(
            input_publication.artifact.content_hash,
            decision.policy_digest,
        ),
    )
    approval_publication = None
    if decision.mapping is not None:
        require_current_parser_action_refs(
            request.evidence_refs,
            artifacts=artifacts,
            build_checks=evidence_checks.builds,
        )
        input_ref = ArtifactRefV1(
            artifact_id=input_publication.artifact.artifact_id,
            content_hash=input_publication.artifact.content_hash,
            media_type=input_publication.artifact.media_type,
            role=AUTOMATIC_MAPPING_INPUT_ROLE,
        )
        approval = sign_automatic_mapping_approval(
            {
                "mapping_id": decision.mapping.decision_id,
                "mapping_digest": sha256_digest(decision.mapping),
                "evaluator_id": request.evaluator_id,
                "policy_digest": decision.policy_digest,
                "source_revision": request.source_revision,
                "input_digest": input_digest,
                **(
                    {"computation": decision.computation}
                    if decision.computation is not None
                    else {}
                ),
                "output_digest": output_digest,
                "evidence_refs": (input_ref, *request.evidence_refs),
            },
            private_key,
        )
        verify_mapping_review_evidence(approval, trust_roots)
        approval_publication = artifacts.put_with_receipt(
            "automatic-mapping-approval-" + sha256_digest(approval),
            approval,
            dependency_hashes=(
                input_publication.artifact.content_hash,
                output_digest,
                approval.mapping_digest,
            ),
        )
    require_current_parser_action_refs(
        request.evidence_refs, artifacts=artifacts, build_checks=evidence_checks.builds
    )
    return AutomaticMappingReceiptV1(
        source_revision=request.source_revision,
        input_digest=input_digest,
        output_digest=output_digest,
        input_publication=input_publication,
        parser_report_publication=parser_report_publication,
        decision_publication=decision_publication,
        approval_publication=approval_publication,
    )


class AutomaticMappingBatchReceiptV1(ReleaseModel):
    source_revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    input_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    output_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    input_publication: ArtifactPublicationV1
    parser_report_publication: ArtifactPublicationV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    decision_publication: ArtifactPublicationV1
    mapping_receipts: tuple[AutomaticMappingReceiptV1, ...]
    wrote: bool


def _artifact_ref(publication: ArtifactPublicationV1, role: str) -> ArtifactRefV1:
    return ArtifactRefV1(
        artifact_id=publication.artifact.artifact_id,
        content_hash=publication.artifact.content_hash,
        media_type=publication.artifact.media_type,
        role=role,
    )


def approve_mapping_batch(
    request: AutomaticMappingBatchRequestV1 | StatementMappingBatchRequestV1,
    *,
    artifacts: EvidenceArtifactStore,
    trust_roots: DataReleaseTrustRootsV1,
    private_key: Ed25519PrivateKey,
    build_checks: ParserBuildChecks | None = None,
) -> AutomaticMappingBatchReceiptV1:
    """Propose known roles and retain every unsupported/missing-role decision."""
    if isinstance(
        request, StatementMappingBatchRequestV1
    ) and request.statement_profile != annual_statement_profile(
        executable_digest=statement_executable_digest()
    ):
        raise DataReleaseError(
            "MAPPING_STATEMENT_PROFILE_UNSUPPORTED",
            "new statement approvals require the exact installed profile",
        )
    _require_machine_identity(request, trust_roots=trust_roots, private_key=private_key)
    evidence_checks = AutomaticMappingEvidenceChecks(build_checks=build_checks)
    input_digest = evidence_checks.identities.input_digest(request)
    parser_report_publication, input_publication = publish_mapping_input(
        request,
        request.original,
        artifacts=artifacts,
        evidence_refs=request.evidence_refs,
        batch=True,
        input_digests=evidence_checks.identities,
    )
    roles, receipts = [], []
    for role in request.role_fields:
        proposals = automatic_mapping_proposals(
            role,
            mapping_version=request.mapping_version,
            original=request.original,
            observed_only=True,
            input_digests=evidence_checks.identities,
            statement_profile=request.statement_profile
            if isinstance(request, StatementMappingBatchRequestV1)
            and request.primary_selection_policy == "source-structural-primary-rows-v2"
            else None,
        )
        if not proposals:
            roles.append(
                AutomaticMappingRoleDecisionV1(
                    normalized_field=role,
                    status="abstain",
                    reason_codes=("MAPPING_AUTOMATIC_RULE_UNSUPPORTED",),
                    decision=None,
                    approval=None,
                )
            )
            continue
        outcomes = []
        for proposal in proposals:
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
                        if isinstance(request, StatementMappingBatchRequestV1)
                        and request.primary_selection_policy
                        == "source-structural-primary-rows-v2"
                        else {}
                    ),
                },
                context=evidence_checks.originals,
            )
            receipt = approve_mapping(
                single,
                artifacts=artifacts,
                trust_roots=trust_roots,
                private_key=private_key,
                evidence_checks=evidence_checks,
            )
            decision = AutomaticMappingDecisionV1.model_validate_json(
                artifacts.read(receipt.decision_publication.artifact.artifact_id)
            )
            if sha256_digest(decision) != receipt.output_digest:
                raise DataReleaseError(
                    "MAPPING_AUTOMATIC_DECISION_HASH_MISMATCH",
                    "retained mapping decision differs from its published digest",
                )
            receipts.append(receipt)
            outcomes.append(
                AutomaticMappingProposalDecisionV1(
                    status=decision.status,
                    reason_codes=decision.reason_codes,
                    decision=_artifact_ref(
                        receipt.decision_publication, "automatic-mapping-decision-v1"
                    ),
                    approval=(
                        _artifact_ref(
                            receipt.approval_publication,
                            "automatic-mapping-approval-v1",
                        )
                        if receipt.approval_publication is not None
                        else None
                    ),
                )
            )
        roles.append(
            AutomaticMappingRoleDecisionV1(
                normalized_field=role,
                **outcomes[0].model_dump(),
                additional_decisions=tuple(outcomes[1:]),
            )
        )
    batch_decision: AutomaticMappingBatchDecisionV1 | StatementMappingBatchDecisionV1
    common = dict(
        input_digest=input_digest,
        source_revision=request.source_revision,
        policy_digest=automatic_mapping_policy_digest(),
        roles=tuple(roles),
    )
    if isinstance(request, StatementMappingBatchRequestV1):
        batch_decision = StatementMappingBatchDecisionV1.model_validate(
            {**common, "statement_profile": request.statement_profile}
        )
    else:
        batch_decision = AutomaticMappingBatchDecisionV1.model_validate(
            {
                **common,
                "model_version": request.model_version,
                "requirements": request.requirements,
            }
        )
    output_digest = sha256_digest(batch_decision)
    dependencies = {
        input_publication.artifact.content_hash,
        batch_decision.policy_digest,
        request.coverage_digest,
    }
    for role_decision in roles:
        for outcome in role_decision.proposal_decisions():
            for ref in (outcome.decision, outcome.approval):
                if ref is not None:
                    dependencies.add(ref.content_hash)
    decision_publication = artifacts.put_with_receipt(
        "automatic-mapping-batch-decision-" + output_digest,
        batch_decision,
        dependency_hashes=tuple(sorted(dependencies)),
    )
    publications = [parser_report_publication, input_publication, decision_publication]
    for receipt in receipts:
        if receipt.parser_report_publication is not None:
            publications.append(receipt.parser_report_publication)
        publications.extend((receipt.input_publication, receipt.decision_publication))
        if receipt.approval_publication is not None:
            publications.append(receipt.approval_publication)
    return AutomaticMappingBatchReceiptV1(
        source_revision=request.source_revision,
        input_digest=input_digest,
        output_digest=output_digest,
        input_publication=input_publication,
        parser_report_publication=parser_report_publication,
        decision_publication=decision_publication,
        mapping_receipts=tuple(receipts),
        wrote=any(publication.wrote for publication in publications),
    )


_COMMAND_REQUEST = TypeAdapter[
    AutomaticMappingRequestV1
    | AutomaticMappingBatchRequestV1
    | StatementMappingBatchRequestV1
](
    AutomaticMappingRequestV1
    | AutomaticMappingBatchRequestV1
    | StatementMappingBatchRequestV1
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--artifacts-root", type=Path)
    parser.add_argument("--trust-roots", type=Path)
    parser.add_argument("--private-key", type=Path)
    parser.add_argument("--print-policy-digest", action="store_true")
    args = parser.parse_args(argv)
    if args.print_policy_digest:
        print(automatic_mapping_policy_digest())
        return 0
    if any(
        value is None for value in (args.request, args.trust_roots, args.private_key)
    ):
        parser.error("--request, --trust-roots and --private-key are required")
    try:
        request = _COMMAND_REQUEST.validate_json(args.request.read_bytes())
        roots = DataReleaseTrustRootsV1.from_file(args.trust_roots)
        key = serialization.load_pem_private_key(args.private_key.read_bytes(), None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError("machine approvals require an Ed25519 key")
        with command_artifacts(args.artifacts_root) as artifacts:
            receipt: AutomaticMappingBatchReceiptV1 | AutomaticMappingReceiptV1
            if isinstance(
                request,
                (AutomaticMappingBatchRequestV1, StatementMappingBatchRequestV1),
            ):
                receipt = approve_mapping_batch(
                    request, artifacts=artifacts, trust_roots=roots, private_key=key
                )
            else:
                receipt = approve_mapping(
                    request, artifacts=artifacts, trust_roots=roots, private_key=key
                )
    except (DataReleaseError, SnapshotError) as error:
        print(canonical_bytes({"error_code": error.code}).decode(), file=sys.stderr)
        return 2
    except OSError:
        print('{"error_code":"MAPPING_AUTOMATIC_IO_FAILED"}', file=sys.stderr)
        return 2
    except SQLAlchemyError:
        print('{"error_code":"MAPPING_AUTOMATIC_STORAGE_FAILED"}', file=sys.stderr)
        return 2
    except (ValueError, TypeError, UnsupportedAlgorithm):
        print('{"error_code":"MAPPING_AUTOMATIC_INPUT_INVALID"}', file=sys.stderr)
        return 2
    print(canonical_bytes(receipt).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
