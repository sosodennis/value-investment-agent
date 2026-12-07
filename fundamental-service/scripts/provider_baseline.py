"""Run a fixed installed annual cohort and verify retained execution evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Case(Record):
    case_id: str = Field(pattern=r"^[a-z0-9_]+$")
    issuer: str
    cik: str = Field(pattern=r"^[0-9]{10}$")
    fiscal_year: int
    accession_number: str = Field(pattern=r"^[0-9]{10}-[0-9]{2}-[0-9]{6}$")
    form: Literal["10-K"]
    fiscal_start: date
    fiscal_end: date
    cutoff_at: AwareDatetime
    accepted_at: AwareDatetime
    filing_date: date
    primary_document: str
    source_url: str
    metadata_original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    metadata_original_bytes: int = Field(gt=0)
    sample_role: str
    official_namespaces: tuple[str, ...]
    financial_values_screened: Literal[False]
    production_results_screened: Literal[False]

    @model_validator(mode="after")
    def period_identity(self) -> Case:
        if self.fiscal_start >= self.fiscal_end or self.accepted_at > self.cutoff_at:
            raise ValueError("case has invalid fiscal period or point-in-time cutoff")
        return self


class Cohort(Record):
    schema_version: Literal["provider-baseline-cohort-v1"]
    cohort_id: str
    frozen_at: AwareDatetime
    baseline_commit: str
    metadata_freeze_sha256: str
    selection_rationale: str
    prior_rule_registration_claim: Literal[False]
    denominators: dict[str, int]
    history_checked: tuple[str, ...]
    history_limits: str
    cutoff_policy: str
    scope_limits: tuple[str, ...]
    required_rows: dict[str, tuple[str, ...]]
    required_period: str
    oracle_policy: str
    replacement_policy: str
    cases: tuple[Case, ...]

    @model_validator(mode="after")
    def fixed_denominator(self) -> Cohort:
        from verify_automatic_admission import EXPECTED_ROWS

        groups = Counter(case.cik for case in self.cases)
        if (
            len(self.cases) != 16
            or len(groups) != 8
            or set(groups.values()) != {2}
            or len({case.case_id for case in self.cases}) != 16
            or len({(case.cik, case.fiscal_year) for case in self.cases}) != 16
            or self.denominators != {"issuer_count": 8, "issuer_year_count": 16}
            or self.required_rows != EXPECTED_ROWS
        ):
            raise ValueError(
                "cohort must retain eight issuers, two years and the exact25 rows"
            )
        return self


class Runtime(Record):
    commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    image_id: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    container_id: str
    compose_command: tuple[str, ...]
    config_sha256: str
    cli_flags: tuple[str, ...]


class Receipt(Record):
    execution_id: str
    case_id: str
    phase: Literal["cold", "repeat", "saved_read", "cold_controls"]
    parent_execution_id: str | None
    cohort_sha256: str
    input_sha256: str
    commit: str
    image_id: str
    config_sha256: str
    observer_sha256: str
    command: tuple[str, ...]
    started_at: AwareDatetime
    finished_at: AwareDatetime
    wall_seconds: float = Field(ge=0)
    exit_code: int
    stdout_sha256: str
    stderr_sha256: str
    metrics_sha256: str | None
    database: str
    data_root: str
    source_mode: Literal[
        "new_financial_store_live_acquisition",
        "same_input",
        "published_read",
        "control",
    ]
    external_cost: str | None = None
    manual_minutes: float | None = None
    active_engineering_minutes: float | None = None


def write_json(path: Path, value: object) -> None:
    raw = json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n"
    with path.open("x") as output:
        output.write(raw)


def complete_multiset(values: list[JsonValue]) -> Counter[bytes]:
    return Counter(canonical(value) for value in values)


def checked_execution(
    path: Path, *, case: Case, cohort_sha256: str
) -> tuple[Receipt, bytes, dict]:
    receipt = Receipt.model_validate_json((path / "receipt.json").read_bytes())
    stdout, stderr = (path / "stdout").read_bytes(), (path / "stderr").read_bytes()
    metrics_raw = (
        (path / "metrics.json").read_bytes() if receipt.metrics_sha256 else None
    )
    metrics = json.loads(metrics_raw) if metrics_raw else {}
    if (
        receipt.case_id != case.case_id
        or receipt.cohort_sha256 != cohort_sha256
        or path.name != receipt.execution_id
        or digest(stdout) != receipt.stdout_sha256
        or digest(stderr) != receipt.stderr_sha256
        or (metrics_raw is not None and digest(metrics_raw) != receipt.metrics_sha256)
        or (
            metrics
            and (
                metrics["execution_id"] != receipt.execution_id
                or metrics["observer_sha256"] != receipt.observer_sha256
            )
        )
    ):
        raise ValueError("case, execution or exact output bytes differ")
    if receipt.phase in {"cold", "repeat"}:
        command = receipt.command
        for flag, expected in (
            ("--cik", case.cik),
            ("--source-revision", receipt.commit),
        ):
            if command.count(flag) != 1 or command[command.index(flag) + 1] != expected:
                raise ValueError("installed command does not match its frozen input")
        if (
            command.count("--cutoff-at") != 1
            or datetime.fromisoformat(command[command.index("--cutoff-at") + 1])
            != case.cutoff_at
        ):
            raise ValueError("installed command cutoff differs")
    return receipt, stdout, metrics


def publication(raw: bytes, receipt: Receipt, case: Case, cohort: Cohort) -> dict:
    from fundamental_service.statement_preparation import (
        AnnualStatementPreparationResultV1,
    )

    if receipt.exit_code != 0:
        raise ValueError("nonzero command exit cannot establish publication success")
    typed = AnnualStatementPreparationResultV1.model_validate_json(raw)
    result = typed.model_dump(mode="json")
    response, statements = result["response"], result["response"]["statements"]
    scope = statements["scope"]
    outcomes = statements["source_outcomes"]
    if (
        scope["issuer_id"] != case.cik
        or scope["unit"] != "iso4217:USD"
        or scope["consolidation_scope"] != "consolidated"
        or datetime.fromisoformat(statements["cutoff_at"]) != case.cutoff_at
        or len(outcomes) != 1
        or outcomes[0]["kind"] != "available"
        or outcomes[0]["accession_number"] != case.accession_number
    ):
        raise ValueError(
            "publication has a different issuer, original, cutoff or scope"
        )
    tables = statements["tables"]
    inventory = {
        table["statement"]: tuple(row["definition"]["row_id"] for row in table["rows"])
        for table in tables
    }
    if len(tables) != 3 or inventory != cohort.required_rows:
        raise ValueError("publication required row identities differ")
    for table in tables:
        columns = [
            column
            for column in table["columns"]
            if (
                column["period"].get("instant") == case.fiscal_end.isoformat()
                if table["statement"] == "balance_sheet"
                else (
                    column["period"].get("period_start"),
                    column["period"].get("period_end"),
                )
                == (case.fiscal_start.isoformat(), case.fiscal_end.isoformat())
            )
        ]
        if len(columns) != 1:
            raise ValueError("publication has no unique exact fiscal period")
    return response


def invoke(
    runtime: Runtime,
    case: Case,
    phase: str,
    *,
    cohort_sha256: str,
    directory: Path,
    database: str,
    data_root: str,
    parent: Receipt | None,
    input_path: str | None = None,
) -> tuple[Receipt, Path]:
    execution_id = str(uuid4())
    path = directory / execution_id
    path.mkdir(parents=True)
    observer = Path(__file__).with_name("provider_baseline_observer.py")
    observer_sha = digest(observer.read_bytes())
    container_script = "/tmp/provider-baseline-observer-" + observer_sha + ".py"
    subprocess.run(
        ["docker", "cp", str(observer), runtime.container_id + ":" + container_script],
        check=True,
        capture_output=True,
    )
    metrics_path = "/tmp/baseline-metrics-" + execution_id + ".json"
    env = [
        "-e",
        "FUNDAMENTAL_SERVICE_DATABASE_URL=postgresql+asyncpg://fundamental:fundamental@fundamental-postgres:5432/"
        + database,
        "-e",
        "FUNDAMENTAL_SERVICE_DATA_ROOT=" + data_root,
        "-e",
        "FUNDAMENTAL_SERVICE_AUTO_MIGRATE=1",
    ]
    cli = [
        "--source-revision",
        runtime.commit,
        "--cik",
        case.cik,
        "--cutoff-at",
        case.cutoff_at.isoformat(),
        "--original-count",
        "1",
        *runtime.cli_flags,
    ]
    identity = digest(
        canonical(
            {
                "case": case.model_dump(mode="json"),
                "runtime": runtime.model_dump(mode="json"),
                "database": database,
                "data_root": data_root,
            }
        )
    )
    command = [
        "docker",
        "exec",
        *env,
        runtime.container_id,
        "python",
        container_script,
        "prepare" if phase in {"cold", "repeat"} else "saved-read",
        "--metrics",
        metrics_path,
        "--execution-id",
        execution_id,
    ]
    if phase in {"cold", "repeat"}:
        command += ["--", *cli]
    else:
        command += ["--input", input_path]
    start = datetime.now(UTC)
    write_json(
        path / "started.json",
        {
            "case_id": case.case_id,
            "execution_id": execution_id,
            "phase": phase,
            "command": command,
            "started_at": start.isoformat(),
        },
    )
    clock = time.monotonic()
    with (path / "stdout").open("xb") as stdout, (path / "stderr").open("xb") as stderr:
        result = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
    wall = time.monotonic() - clock
    copied = subprocess.run(
        [
            "docker",
            "cp",
            runtime.container_id + ":" + metrics_path,
            str(path / "metrics.json"),
        ],
        capture_output=True,
        check=False,
    )
    receipt = Receipt(
        execution_id=execution_id,
        case_id=case.case_id,
        phase=phase,
        parent_execution_id=parent.execution_id if parent else None,
        cohort_sha256=cohort_sha256,
        input_sha256=identity,
        commit=runtime.commit,
        image_id=runtime.image_id,
        config_sha256=runtime.config_sha256,
        observer_sha256=observer_sha,
        command=tuple(command),
        started_at=start,
        finished_at=datetime.now(UTC),
        wall_seconds=wall,
        exit_code=result.returncode,
        stdout_sha256=digest((path / "stdout").read_bytes()),
        stderr_sha256=digest((path / "stderr").read_bytes()),
        metrics_sha256=digest((path / "metrics.json").read_bytes())
        if copied.returncode == 0
        else None,
        database=database,
        data_root=data_root,
        source_mode={
            "cold": "new_financial_store_live_acquisition",
            "repeat": "same_input",
            "saved_read": "published_read",
        }[phase],
    )
    temporary = path / "receipt.pending"
    write_json(temporary, receipt.model_dump(mode="json"))
    temporary.rename(path / "receipt.json")
    print(
        json.dumps(
            {
                "case_id": case.case_id,
                "phase": phase,
                "execution_id": execution_id,
                "exit_code": receipt.exit_code,
            }
        ),
        flush=True,
    )
    return receipt, path


def run(
    cohort_path: Path, runtime_path: Path, output: Path, selected: str | None
) -> None:
    cohort_raw = cohort_path.read_bytes()
    cohort = Cohort.model_validate_json(cohort_raw)
    runtime = Runtime.model_validate_json(runtime_path.read_bytes())
    actual_image = json.loads(
        subprocess.check_output(["docker", "inspect", runtime.container_id])
    )[0]["Image"]
    if actual_image != runtime.image_id:
        raise ValueError("installed container image differs from runtime")
    batch = output / str(uuid4())
    batch.mkdir(parents=True)
    cases = [
        case for case in cohort.cases if selected is None or case.case_id == selected
    ]
    if not cases:
        raise ValueError("case is outside the frozen cohort")
    index = []
    for case in cases:
        database = "issue625_" + case.case_id + "_" + uuid4().hex[:8]
        data_root = "/var/lib/fundamental/issue625/" + database
        subprocess.run(
            [
                *runtime.compose_command,
                "exec",
                "-T",
                "fundamental-postgres",
                "psql",
                "-U",
                "fundamental",
                "-d",
                "fundamental",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                "CREATE DATABASE " + database,
            ],
            check=True,
            capture_output=True,
        )
        emptiness = subprocess.check_output(
            [
                *runtime.compose_command,
                "exec",
                "-T",
                "fundamental-postgres",
                "psql",
                "-U",
                "fundamental",
                "-d",
                database,
                "-At",
                "-c",
                "SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema')",
            ],
            text=True,
        ).strip()
        subprocess.run(
            [
                "docker",
                "exec",
                runtime.container_id,
                "python",
                "-c",
                "from pathlib import Path; import sys; assert not Path(sys.argv[1]).exists()",
                data_root,
            ],
            check=True,
            capture_output=True,
        )
        if emptiness != "0":
            raise ValueError("cold case store is not empty")
        case_dir = batch / case.case_id
        cold, path = invoke(
            runtime,
            case,
            "cold",
            cohort_sha256=digest(cohort_raw),
            directory=case_dir,
            database=database,
            data_root=data_root,
            parent=None,
        )
        record = {
            "case_id": case.case_id,
            "cold": str(path),
            "empty_database_tables": 0,
            "data_root_existed": False,
        }
        if cold.exit_code == 0:
            publication((path / "stdout").read_bytes(), cold, case, cohort)
            _repeat, repeat_path = invoke(
                runtime,
                case,
                "repeat",
                cohort_sha256=digest(cohort_raw),
                directory=case_dir,
                database=database,
                data_root=data_root,
                parent=cold,
            )
            installed_input = "/tmp/baseline-publication-" + cold.execution_id + ".json"
            subprocess.run(
                [
                    "docker",
                    "cp",
                    str(path / "stdout"),
                    runtime.container_id + ":" + installed_input,
                ],
                check=True,
                capture_output=True,
            )
            _saved, saved_path = invoke(
                runtime,
                case,
                "saved_read",
                cohort_sha256=digest(cohort_raw),
                directory=case_dir,
                database=database,
                data_root=data_root,
                parent=cold,
                input_path=installed_input,
            )
            record.update(repeat=str(repeat_path), saved_read=str(saved_path))
        write_json(case_dir / "selection.json", record)
        index.append(record)
    write_json(
        batch / "selection.json", {"cohort_sha256": digest(cohort_raw), "cases": index}
    )
    print(
        json.dumps(
            {"selection": str(batch / "selection.json"), "case_count": len(index)}
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run",))
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case")
    args = parser.parse_args()
    run(args.cohort, args.runtime, args.output, args.case)


if __name__ == "__main__":
    main()
