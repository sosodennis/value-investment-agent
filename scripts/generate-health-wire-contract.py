"""Generate health DTOs for Core and a portable schema from the service owner."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "fundamental-service/src/fundamental_service"
OUTPUT = (
    ROOT
    / "finance-agent-core/src/agents/fundamental/interface/health_metric_contracts.py"
)
SCHEMA = ROOT / "contracts/fundamental-health-metrics.schema.v1.json"
HEADER = '''"""Generated Fundamental health-metrics.v1 consumer; contains no financial formulas.

Regenerate with scripts/generate-health-wire-contract.py in the service environment.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator, field_validator, field_serializer
from src.shared.artifacts.annual_statement_contracts import StatementNumericFactV1 as CanonicalFactV1, StatementScopeV1
from src.shared.artifacts.fiscal_statement_contracts import ArtifactRefV1, FiscalValueNodeV1, FiscalDisplayGraphV1, QualityStatus, fiscal_digest as sha256_digest

class HealthTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

'''


def render() -> str:
    parser_source = (OWNER / "arelle_parser.py").read_text()
    parsed_fact = next(
        node
        for node in ast.parse(parser_source).body
        if isinstance(node, ast.ClassDef) and node.name == "ParsedXbrlFactV1"
    )
    parsed_text = ast.get_source_segment(parser_source, parsed_fact)
    assert parsed_text is not None
    source = (OWNER / "health_contracts.py").read_text()
    declarations = [
        ast.get_source_segment(source, node)
        for node in ast.parse(source).body
        if isinstance(node, (ast.ClassDef, ast.Assign, ast.AnnAssign))
    ]
    text = (
        HEADER
        + parsed_text
        + "\n\n"
        + "\n\n".join(item for item in declarations if item is not None)
        + "\n"
    )
    text = text.replace("(ReleaseModel)", "(HealthTransportModel)")
    for model in ("HealthAvailableInputV1", "HealthAvailableMetricV1"):
        marker = (
            f"class {model}("
            + (
                "HealthTransportModel"
                if model == "HealthAvailableInputV1"
                else "HealthMetricBaseV1"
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
            raise ValueError("health wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("health wire amount must be finite")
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
    from fundamental_service.health_contracts import HealthMetricsV1

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    formatted = render()
    schema = (
        json.dumps(
            HealthMetricsV1.model_json_schema(mode="serialization"),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    if args.check:
        if OUTPUT.read_text() != formatted or SCHEMA.read_text() != schema:
            raise SystemExit(
                "health generated contracts differ; run scripts/generate-health-wire-contract.py"
            )
    else:
        OUTPUT.write_text(formatted)
        SCHEMA.write_text(schema)


if __name__ == "__main__":
    main()
