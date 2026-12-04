"""Generate Core's operating-peer DTOs and schema from the Service contract."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "fundamental-service/src/fundamental_service/peer_contracts.py"
OUTPUT = ROOT / "finance-agent-core/src/shared/artifacts/peer_comparison_contracts.py"
SCHEMA = ROOT / "contracts/fundamental-operating-peers.schema.v1.json"
HEADER = '''"""Generated operating-peers.v1 consumer; no financial calculations.

Regenerate with scripts/generate-peer-wire-contract.py in the Service environment.
"""
from __future__ import annotations
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator, field_validator, field_serializer
from src.shared.artifacts.health_metric_contracts import HealthAvailableInputV1, HealthBindingV1, HealthCanonicalEvidenceV1, HealthMappedEvidenceV1, HealthMetricsV1, HealthReadRequestV1, HealthInputV1
from src.shared.artifacts.fiscal_statement_contracts import fiscal_digest as sha256_digest

class PeerTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

'''


def render() -> str:
    source = OWNER.read_text()
    declarations = [
        ast.get_source_segment(source, node)
        for node in ast.parse(source).body
        if isinstance(node, (ast.ClassDef, ast.Assign, ast.AnnAssign))
    ]
    rendered = (
        HEADER + "\n\n".join(item for item in declarations if item is not None) + "\n"
    ).replace("(ReleaseModel)", "(PeerTransportModel)")
    marker = "class PeerAvailableCellV1(PeerCellBaseV1):\n"
    rendered = rendered.replace(
        marker,
        marker
        + """    @field_validator("value", mode="before")
    @classmethod
    def decimal_boundary(cls, value: object) -> Decimal:
        if not isinstance(value, str | Decimal):
            raise ValueError("peer wire amounts require decimal strings")
        amount = Decimal(value)
        if not amount.is_finite():
            raise ValueError("peer wire amount must be finite")
        return amount

    @field_serializer("value", when_used="json")
    def decimal_wire(self, value: Decimal) -> str:
        return format(value, "f")

""",
    )
    for operation in (["check", "--fix"], ["format"]):
        rendered = subprocess.run(
            [
                "uvx",
                "--from",
                "ruff==0.14.10",
                "ruff",
                *operation,
                "--stdin-filename",
                str(OUTPUT),
                "-",
            ],
            input=rendered,
            text=True,
            capture_output=True,
            check=True,
        ).stdout
    return rendered


def main() -> None:
    from fundamental_service.peer_contracts import PeerComparisonV1

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = render()
    schema = (
        json.dumps(
            PeerComparisonV1.model_json_schema(mode="serialization"),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    if args.check:
        if OUTPUT.read_text() != rendered or SCHEMA.read_text() != schema:
            raise SystemExit(
                "peer generated contracts differ; run scripts/generate-peer-wire-contract.py"
            )
    else:
        OUTPUT.write_text(rendered)
        SCHEMA.write_text(schema)


if __name__ == "__main__":
    main()
