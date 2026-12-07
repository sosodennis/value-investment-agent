import hashlib
import importlib
import json
from pathlib import Path

import pytest

from test_original_jurisdiction import classify, occurrence


@pytest.fixture
def execution(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    verifier = importlib.import_module("verify_issuer_jurisdiction")
    result = classify(occurrence())
    expected = verifier.ExpectedCase(
        case_id="declared-synthetic-case",
        commit="a" * 40,
        image_id="sha256:" + "b" * 64,
        issuer_id=result.request.issuer_id,
        accession_number=result.request.accession_number,
        report_period_end=result.request.report_period_end,
        valuation_at=result.request.valuation_at,
        jurisdiction="DE",
        sic="3571",
        submission_sha256=result.header.source_artifacts[0].content_sha256,
        parser_input_sha256=result.jurisdiction_source.parser_input_sha256,
        occurrence_count=1,
    )
    artifact = "annual-statement-issuer-classification-" + result.output_digest
    validation = "original-validation:" + "c" * 64
    proof = {
        "case_id": expected.case_id,
        "classification_artifact_id": artifact,
        "validation_artifact_id": validation,
        "classification": result.model_dump(mode="json"),
        "reproduced_exactly": True,
    }
    stdout = json.dumps(proof).encode()
    receipt = {
        "case_id": expected.case_id,
        "commit": expected.commit,
        "image_id": expected.image_id,
        "command": ["python", "inspect.py", artifact, validation, expected.commit],
        "exit_code": 0,
        "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(b"").hexdigest(),
    }
    return verifier, expected, receipt, stdout


def test_acceptance_binds_case_execution_and_checked_output_bytes(execution):
    verifier, expected, receipt, stdout = execution
    assert (
        verifier.verify(
            expected, receipt=json.dumps(receipt).encode(), stdout=stdout, stderr=b""
        ).classification.status
        == "matched"
    )


@pytest.mark.parametrize(
    "change",
    (
        "nonzero",
        "wrong-case",
        "wrong-image",
        "wrong-commit",
        "different-bytes",
        "missing-command-input",
        "error-only",
        "missing-output",
        "swapped-case",
        "missing-occurrence",
        "duplicated-occurrence",
    ),
)
def test_acceptance_rejects_incomplete_misassigned_or_failed_executions(
    execution, change
):
    verifier, expected, receipt, stdout = execution
    if change == "nonzero":
        receipt["exit_code"] = 2
    elif change == "wrong-case":
        receipt["case_id"] = "another-case"
    elif change == "wrong-image":
        receipt["image_id"] = "sha256:" + "f" * 64
    elif change == "wrong-commit":
        receipt["commit"] = "f" * 40
    elif change == "different-bytes":
        stdout += b" "
    elif change == "missing-command-input":
        receipt["command"] = ["python", "inspect.py"]
    else:
        if change == "error-only":
            stdout = b'{"error":"SOURCE_UNAVAILABLE"}'
        elif change == "missing-output":
            stdout = b""
        else:
            proof = json.loads(stdout)
            if change == "swapped-case":
                proof["case_id"] = "another-case"
            elif change == "missing-occurrence":
                proof["classification"]["jurisdiction_source"]["occurrences"] = []
            else:
                occurrences = proof["classification"]["jurisdiction_source"][
                    "occurrences"
                ]
                occurrences.append(occurrences[0])
            stdout = json.dumps(proof).encode()
        receipt["stdout_sha256"] = hashlib.sha256(stdout).hexdigest()
    with pytest.raises(ValueError):
        verifier.verify(
            expected, receipt=json.dumps(receipt).encode(), stdout=stdout, stderr=b""
        )
