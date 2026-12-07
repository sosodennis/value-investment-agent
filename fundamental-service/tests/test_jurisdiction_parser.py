from pathlib import Path
import shutil

import pytest
from pydantic import ValidationError

from fundamental_service.arelle_parser import (
    ArelleParseReportV1,
    ArelleValidationProfileV1,
    _parse_in_process,
    fact_semantic_digest,
)
from fundamental_service.serialization import canonical_bytes


def test_parser_retains_lexical_location_without_changing_fact_identity(tmp_path):
    source = Path(__file__).parent / "fixtures/jurisdiction"
    for filename in ("dei.xsd", "original.htm"):
        shutil.copyfile(source / filename, tmp_path / filename)
    cache = tmp_path / "cache"
    cache.mkdir()
    report = _parse_in_process(
        tmp_path / "original.htm",
        ArelleValidationProfileV1(profile_id="synthetic-jurisdiction-boundary"),
        "synthetic-dei",
        cache,
        None,
    )
    assert len(report.jurisdiction_occurrences) == 1
    occurrence = report.jurisdiction_occurrences[0]
    assert occurrence.raw_lexical == occurrence.normalized_lexical == "DE"
    assert occurrence.is_valid and not occurrence.is_nil
    assert occurrence.format_lexical is None
    assert occurrence.document_name == "original.htm"
    assert occurrence.context_id == "annual"
    legacy = report.model_copy(update={"jurisdiction_occurrences": None})
    assert fact_semantic_digest(legacy) == fact_semantic_digest(report)
    assert legacy.replay_digest() != report.replay_digest()
    assert b"jurisdiction_occurrences" not in canonical_bytes(legacy)
    assert ArelleParseReportV1.model_validate_json(canonical_bytes(legacy)) == legacy

    for change in (
        {"normalized_lexical": "CA"},
        {"document_sha256": "f" * 64},
        {"fact_digest": "f" * 64},
        {"context_id": "another-context"},
    ):
        payload = report.model_dump()
        payload["jurisdiction_occurrences"] = [{**occurrence.model_dump(), **change}]
        with pytest.raises(ValidationError, match="parsed source"):
            ArelleParseReportV1.model_validate(payload)
