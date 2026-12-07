"""Check one declared original against installed execution and exact output bytes."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from fundamental_service.issuer_classification import IssuerClassificationEvidenceV2


class ExpectedCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    image_id: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    issuer_id: str
    accession_number: str
    report_period_end: date
    valuation_at: datetime
    jurisdiction: str
    sic: str
    submission_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    parser_input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    occurrence_count: int = Field(ge=1)


class CommandReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    commit: str
    image_id: str
    command: tuple[str, ...] = Field(min_length=1)
    exit_code: int
    stdout_sha256: str
    stderr_sha256: str


class ClassificationProof(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    classification_artifact_id: str
    validation_artifact_id: str
    classification: IssuerClassificationEvidenceV2
    reproduced_exactly: bool


def verify(
    expected: ExpectedCase, *, receipt: bytes, stdout: bytes, stderr: bytes
) -> ClassificationProof:
    execution = CommandReceipt.model_validate_json(receipt)
    if (
        execution.exit_code != 0
        or execution.case_id != expected.case_id
        or execution.commit != expected.commit
        or execution.image_id != expected.image_id
        or execution.stdout_sha256 != hashlib.sha256(stdout).hexdigest()
        or execution.stderr_sha256 != hashlib.sha256(stderr).hexdigest()
        or expected.commit not in execution.command
    ):
        raise ValueError(
            "execution, exit code or exact output bytes differ from the case"
        )
    proof = ClassificationProof.model_validate_json(stdout)
    result, source = proof.classification, proof.classification.jurisdiction_source
    observation = result.observation
    if (
        proof.case_id != expected.case_id
        or not proof.reproduced_exactly
        or proof.classification_artifact_id not in execution.command
        or proof.validation_artifact_id not in execution.command
        or proof.classification_artifact_id
        != "annual-statement-issuer-classification-" + result.output_digest
        or not proof.validation_artifact_id.startswith("original-validation:")
        or result.status != "matched"
        or result.issue_codes
        or result.request.issuer_id != expected.issuer_id
        or result.request.accession_number != expected.accession_number
        or result.request.report_period_end != expected.report_period_end
        or result.request.valuation_at != expected.valuation_at
        or source is None
        or source.parser_input_sha256 != expected.parser_input_sha256
        or len(source.occurrences) != expected.occurrence_count
        or observation is None
    ):
        raise ValueError(
            "classification is missing or differs from its declared original"
        )
    attributes = {item.role: item.value for item in observation.attributes}
    if attributes != {
        "incorporation_jurisdiction": expected.jurisdiction,
        "industry_code": expected.sic,
    } or tuple(x.content_sha256 for x in result.header.source_artifacts) != (
        expected.submission_sha256,
    ):
        raise ValueError("jurisdiction, SIC or exact original submission differs")
    return proof


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--stdout", type=Path, required=True)
    parser.add_argument("--stderr", type=Path, required=True)
    args = parser.parse_args()
    expected = ExpectedCase.model_validate_json(args.expected.read_bytes())
    proof = verify(
        expected,
        receipt=args.receipt.read_bytes(),
        stdout=args.stdout.read_bytes(),
        stderr=args.stderr.read_bytes(),
    )
    print(
        json.dumps(
            {
                "case_id": expected.case_id,
                "status": "pass",
                "classification_digest": proof.classification.output_digest,
            }
        )
    )


if __name__ == "__main__":
    main()
