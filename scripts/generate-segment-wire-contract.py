"""Generate segment DTOs for Core and a portable schema from the service owner."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "fundamental-service/src/fundamental_service"
OUTPUT = ROOT / "finance-agent-core/src/shared/artifacts/segment_analysis_contracts.py"
SCHEMA = ROOT / "contracts/fundamental-segment-analysis.schema.v1.json"
HEADER = '''"""Generated Fundamental segment-analysis.v1 consumer; contains no financial formulas.

Regenerate with scripts/generate-segment-wire-contract.py in the service environment.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator, field_validator, field_serializer
from src.shared.artifacts.annual_statement_contracts import StatementScopeV1
from src.shared.artifacts.health_metric_contracts import ParsedXbrlFactV1
from src.shared.artifacts.fiscal_statement_contracts import ArtifactRefV1, fiscal_digest as sha256_digest

class SegmentTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

'''


def render() -> str:
    source = (OWNER / "segment_contracts.py").read_text()
    declarations = [
        ast.get_source_segment(source, node)
        for node in ast.parse(source).body
        if isinstance(node, (ast.ClassDef, ast.Assign, ast.AnnAssign))
    ]
    text = (
        HEADER + "\n\n".join(item for item in declarations if item is not None) + "\n"
    )
    text = text.replace("(ReleaseModel)", "(SegmentTransportModel)")
    for model in ("SegmentReportedFactV1", "SegmentAvailableMetricV1"):
        marker = (
            f"class {model}("
            + (
                "SegmentFactBaseV1"
                if model == "SegmentReportedFactV1"
                else "SegmentMetricBaseV1"
            )
            + "):\n"
        )
        text = text.replace(
            marker,
            marker
            + """    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("segment wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("segment wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

""",
        )
    fixed = subprocess.run(
        [
            "uvx",
            "--from",
            "ruff==0.14.10",
            "ruff",
            "check",
            "--fix",
            "--stdin-filename",
            str(OUTPUT),
            "-",
        ],
        input=text,
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    return subprocess.run(
        [
            "uvx",
            "--from",
            "ruff==0.14.10",
            "ruff",
            "format",
            "--stdin-filename",
            str(OUTPUT),
            "-",
        ],
        input=fixed,
        text=True,
        capture_output=True,
        check=True,
    ).stdout


def main() -> None:
    from fundamental_service.segment_contracts import SegmentAnalysisV1

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    formatted = render()
    schema = (
        json.dumps(
            SegmentAnalysisV1.model_json_schema(mode="serialization"),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    if args.check:
        if OUTPUT.read_text() != formatted or SCHEMA.read_text() != schema:
            raise SystemExit(
                "segment generated contracts differ; run scripts/generate-segment-wire-contract.py"
            )
    else:
        OUTPUT.write_text(formatted)
        SCHEMA.write_text(schema)


if __name__ == "__main__":
    main()
