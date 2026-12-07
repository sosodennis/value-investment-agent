"""Generate Core cash evidence DTOs from the Service contract owner."""

from __future__ import annotations

import argparse
import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "fundamental-service/src/fundamental_service/statement_cash_contracts.py"
OUTPUT = ROOT / "finance-agent-core/src/shared/artifacts/statement_cash_contracts.py"
HEADER = '''"""Generated consumer of Service cash evidence; no selection or calculations.

Regenerate with scripts/generate-cash-wire-contract.py.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal, TypeGuard

from pydantic import AwareDatetime, BaseModel, ConfigDict, Discriminator, Field, Tag, model_validator
from .fundamental_contracts import CanonicalDecimal

class CashTransportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

def sha256_digest(value: BaseModel) -> str:
    return hashlib.sha256(json.dumps(
        value.model_dump(mode="json"), sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode()).hexdigest()

'''


def render() -> str:
    source = OWNER.read_text()
    declarations = [
        ast.get_source_segment(source, node)
        for node in ast.parse(source).body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.Assign, ast.AnnAssign))
    ]
    text = (
        HEADER + "\n\n".join(item for item in declarations if item is not None) + "\n"
    )
    text = text.replace("(ReleaseModel)", "(CashTransportModel)")
    text = text.replace("value: Decimal\n", "value: CanonicalDecimal\n")
    text = text.replace("self.value.is_finite()", "Decimal(self.value).is_finite()")
    text = text.replace("values.add(item.value)", "values.add(Decimal(item.value))")
    text = text.replace(
        "(CashActivitiesOnlyOperandsV1, CashActivitiesWithFxOperandsV1)",
        "CashActivitiesOnlyOperandsV1 | CashActivitiesWithFxOperandsV1",
    )
    for command in ("check", "format"):
        options = ["--fix"] if command == "check" else []
        text = subprocess.run(
            [
                "uvx",
                "--from",
                "ruff==0.14.10",
                "ruff",
                command,
                *options,
                "--stdin-filename",
                str(OUTPUT),
                "-",
            ],
            input=text,
            text=True,
            capture_output=True,
            check=True,
        ).stdout
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != rendered:
            raise SystemExit(
                "cash contracts differ; run scripts/generate-cash-wire-contract.py"
            )
    else:
        OUTPUT.write_text(rendered)


if __name__ == "__main__":
    main()
