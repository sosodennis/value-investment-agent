"""Run a fixed installed annual cohort and verify retained execution evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from collections import Counter
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal, Protocol
from uuid import uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)

Phase = Literal[
    "cold", "repeat", "saved_read", "cold_controls", "audit", "failure_audit"
]
SourceMode = Literal[
    "new_financial_store_live_acquisition",
    "same_input",
    "published_read",
    "control",
    "explicit_source_audit",
]


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode()


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RequiredStatementRows(Protocol):
    @property
    def required_rows(self) -> dict[str, tuple[str, ...]]: ...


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
    config_files: tuple[Path, ...]
    cli_flags: tuple[str, ...]


class Receipt(Record):
    execution_id: str
    case_id: str
    phase: Phase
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
    source_mode: SourceMode
    external_cost: str | None = None
    manual_minutes: float | None = None
    active_engineering_minutes: float | None = None


class CaseReview(Record):
    case_id: str
    execution_id: str
    stdout_sha256: str
    stderr_sha256: str
    outcome: Literal[
        "correct_complete",
        "correct_partial",
        "correct_refusal",
        "wrong_acceptance",
        "wrong_refusal",
        "system_failure",
        "unverified",
    ]
    stage: str
    reviewer: str
    evidence_path: Path
    evidence_sha256: str
    reason: str
    failure_audit_execution_id: str | None = None
    failure_audit_stdout_sha256: str | None = None


def reviewed_outcome(
    receipt: Receipt, reviews: tuple[CaseReview, ...]
) -> CaseReview | None:
    matches = [item for item in reviews if item.case_id == receipt.case_id]
    if len(matches) > 1:
        raise ValueError("duplicate independent case review")
    if not matches:
        return None
    review = matches[0]
    if (
        review.execution_id != receipt.execution_id
        or review.stdout_sha256 != receipt.stdout_sha256
        or review.stderr_sha256 != receipt.stderr_sha256
        or digest(review.evidence_path.read_bytes()) != review.evidence_sha256
    ):
        raise ValueError(
            "independent review does not bind actual case/execution/output evidence"
        )
    if receipt.exit_code != 0 and review.outcome in {
        "correct_complete",
        "correct_partial",
    }:
        raise ValueError(
            "failed installed command cannot be reviewed as a successful publication"
        )
    if receipt.exit_code == 0 and review.outcome in {
        "correct_refusal",
        "wrong_refusal",
    }:
        raise ValueError(
            "a published command cannot be classified as an absent publication"
        )
    return review


def write_json(path: Path, value: object) -> None:
    raw = json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n"
    with path.open("x") as output:
        output.write(raw)


def complete_multiset(values: list[JsonValue]) -> Counter[bytes]:
    return Counter(canonical(value) for value in values)


def preparation_arguments(receipt: Receipt) -> tuple[str, ...]:
    if receipt.command.count("--") != 1:
        raise ValueError(
            "preparation receipt lacks its exact console argument boundary"
        )
    return receipt.command[receipt.command.index("--") + 1 :]


def checked_execution(
    path: Path, *, case: Case, cohort_sha256: str, phase: str | None = None
) -> tuple[Receipt, bytes, dict]:
    receipt = Receipt.model_validate_json((path / "receipt.json").read_bytes())
    stdout, stderr = (path / "stdout").read_bytes(), (path / "stderr").read_bytes()
    metrics_raw = (
        (path / "metrics.json").read_bytes() if receipt.metrics_sha256 else None
    )
    metrics = json.loads(metrics_raw) if metrics_raw else {}
    if (
        receipt.case_id != case.case_id
        or (phase is not None and receipt.phase != phase)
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
    if receipt.phase not in {"audit", "failure_audit"} and not metrics:
        raise ValueError("mandatory actual caller metrics are missing")
    helper = path / "observer.py"
    if not helper.is_file() or digest(helper.read_bytes()) != receipt.observer_sha256:
        raise ValueError("exact executed observer bytes are missing or changed")
    command = receipt.command
    script = "/tmp/provider-baseline-observer-" + receipt.observer_sha256 + ".py"
    mode = (
        "prepare"
        if receipt.phase in {"cold", "repeat"}
        else "audit"
        if receipt.phase == "audit"
        else "failure-audit"
        if receipt.phase == "failure_audit"
        else "saved-read"
    )
    if command.count(script) != 1:
        raise ValueError("receipt command does not execute its retained observer")
    prefix = command[: command.index(script) - 1]
    expected_env = (
        "docker",
        "exec",
        "-e",
        "FUNDAMENTAL_SERVICE_DATABASE_URL=postgresql+asyncpg://fundamental:fundamental@fundamental-postgres:5432/"
        + receipt.database,
        "-e",
        "FUNDAMENTAL_SERVICE_DATA_ROOT=" + receipt.data_root,
        "-e",
        "FUNDAMENTAL_SERVICE_AUTO_MIGRATE=1",
    )
    if (
        len(prefix) != len(expected_env) + 1
        or prefix[:-1] != expected_env
        or not prefix[-1]
    ):
        raise ValueError(
            "actual docker caller or storage environment differs from receipt"
        )
    suffix = command[command.index(script) - 1 :]
    expected_prefix = (
        "python",
        script,
        mode,
        "--metrics",
        "/tmp/baseline-metrics-" + receipt.execution_id + ".json",
        "--execution-id",
        receipt.execution_id,
    )
    if suffix[: len(expected_prefix)] != expected_prefix:
        raise ValueError("command mode, execution or actual metrics binding differs")
    if receipt.phase in {"saved_read", "audit", "failure_audit"} and suffix[
        len(expected_prefix) :
    ] != (
        "--input",
        (
            "/tmp/baseline-failure-"
            if receipt.phase == "failure_audit"
            else "/tmp/baseline-publication-"
        )
        + str(receipt.parent_execution_id)
        + ".json",
    ):
        raise ValueError(
            "read or audit command input differs from its cold publication"
        )
    if receipt.phase in {"cold", "repeat"}:
        preparation_arguments(receipt)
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


def publication(
    raw: bytes, receipt: Receipt, case: Case, cohort: RequiredStatementRows
) -> dict:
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
    phase: Phase,
    *,
    cohort_sha256: str,
    directory: Path,
    database: str,
    data_root: str,
    parent: Receipt | None,
    input_path: str | None = None,
) -> tuple[Receipt, Path]:
    actual_config = digest(b"".join(path.read_bytes() for path in runtime.config_files))
    if actual_config != runtime.config_sha256:
        raise ValueError("runtime env, policy or public trust configuration changed")
    execution_id = str(uuid4())
    path = directory / execution_id
    path.mkdir(parents=True)
    observer = Path(__file__).with_name("provider_baseline_observer.py")
    observer_raw = observer.read_bytes()
    observer_sha = digest(observer_raw)
    retained_observer = path / "observer.py"
    retained_observer.write_bytes(observer_raw)
    container_script = "/tmp/provider-baseline-observer-" + observer_sha + ".py"
    subprocess.run(
        [
            "docker",
            "cp",
            str(retained_observer),
            runtime.container_id + ":" + container_script,
        ],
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
    if parent is not None:
        if (
            parent.case_id != case.case_id
            or parent.commit != runtime.commit
            or parent.image_id != runtime.image_id
            or parent.config_sha256 != actual_config
            or parent.database != database
            or parent.data_root != data_root
            or (phase == "repeat" and preparation_arguments(parent) != tuple(cli))
        ):
            raise ValueError("phase product inputs differ from original cold execution")
        identity = parent.input_sha256
    command = [
        "docker",
        "exec",
        *env,
        runtime.container_id,
        "python",
        container_script,
        "prepare"
        if phase in {"cold", "repeat"}
        else "audit"
        if phase == "audit"
        else "failure-audit"
        if phase == "failure_audit"
        else "saved-read",
        "--metrics",
        metrics_path,
        "--execution-id",
        execution_id,
    ]
    if phase in {"cold", "repeat"}:
        command += ["--", *cli]
    else:
        if input_path is None:
            raise ValueError(
                "saved read and source audit require the actual preparation output"
            )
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
    source_modes: dict[str, SourceMode] = {
        "cold": "new_financial_store_live_acquisition",
        "repeat": "same_input",
        "saved_read": "published_read",
        "audit": "explicit_source_audit",
        "failure_audit": "explicit_source_audit",
    }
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
        source_mode=source_modes[phase],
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


def fresh_case_store(
    runtime: Runtime, case: Case, *, namespace: Literal["issue625", "issue639"]
) -> tuple[str, str]:
    database = namespace + "_" + case.case_id + "_" + uuid4().hex[:8]
    if len(database) > 63:
        raise ValueError("case identity exceeds the PostgreSQL identifier boundary")
    data_root = "/var/lib/fundamental/" + namespace + "/" + database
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
    return database, data_root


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
        database, data_root = fresh_case_store(runtime, case, namespace="issue625")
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
            audited, audit_path = invoke(
                runtime,
                case,
                "audit",
                cohort_sha256=digest(cohort_raw),
                directory=case_dir,
                database=database,
                data_root=data_root,
                parent=cold,
                input_path=installed_input,
            )
            if audited.exit_code == 0:
                record.update(
                    audit=str(audit_path / "stdout"),
                    audit_sha256=audited.stdout_sha256,
                    audit_execution=str(audit_path),
                )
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


def resume(
    cohort_path: Path, runtime_path: Path, selection_path: Path, output: Path
) -> None:
    cohort_raw = cohort_path.read_bytes()
    cohort = Cohort.model_validate_json(cohort_raw)
    runtime = Runtime.model_validate_json(runtime_path.read_bytes())
    prior = json.loads(selection_path.read_bytes())
    if prior["cohort_sha256"] != digest(cohort_raw):
        raise ValueError("resume selection differs from frozen cohort")
    directory = output / str(uuid4())
    directory.mkdir(parents=True)
    records = []
    for selected in prior["cases"]:
        record = dict(selected)
        case = next(item for item in cohort.cases if item.case_id == record["case_id"])
        cold, raw, _ = checked_execution(
            Path(record["cold"]),
            case=case,
            cohort_sha256=digest(cohort_raw),
            phase="cold",
        )
        if cold.exit_code != 0:
            records.append(record)
            continue
        if (
            runtime.commit != cold.commit
            or runtime.image_id != cold.image_id
            or runtime.config_sha256 != cold.config_sha256
        ):
            raise ValueError(
                "resume requires the cold execution's exact product runtime"
            )
        publication(raw, cold, case, cohort)
        installed_input = "/tmp/baseline-publication-" + cold.execution_id + ".json"
        subprocess.run(
            [
                "docker",
                "cp",
                str(Path(record["cold"]) / "stdout"),
                runtime.container_id + ":" + installed_input,
            ],
            check=True,
            capture_output=True,
        )
        for phase in ("repeat", "saved_read", "audit"):
            receipt_key = "audit_execution" if phase == "audit" else phase
            existing = record.get(receipt_key)
            if existing and (Path(existing) / "receipt.json").is_file():
                receipt, _, _ = checked_execution(
                    Path(existing),
                    case=case,
                    cohort_sha256=digest(cohort_raw),
                    phase=phase,
                )
                if receipt.exit_code == 0:
                    continue
            receipt, path = invoke(
                runtime,
                case,
                phase,
                cohort_sha256=digest(cohort_raw),
                directory=directory / case.case_id,
                database=cold.database,
                data_root=cold.data_root,
                parent=cold,
                input_path=installed_input,
            )
            record[receipt_key] = str(path)
            if phase == "audit" and receipt.exit_code == 0:
                record.update(
                    audit=str(path / "stdout"), audit_sha256=receipt.stdout_sha256
                )
            write_json(path / "selection.json", record)
        records.append(record)
    write_json(
        directory / "selection.json",
        {
            "cohort_sha256": digest(cohort_raw),
            "resumed_from": str(selection_path),
            "cases": records,
        },
    )
    print(
        json.dumps(
            {
                "selection": str(directory / "selection.json"),
                "resumed_cases": len(records),
            }
        )
    )


def inspect_failure(
    cohort_path: Path, runtime_path: Path, receipt_path: Path, output: Path
) -> None:
    cohort_raw = cohort_path.read_bytes()
    cohort = Cohort.model_validate_json(cohort_raw)
    runtime = Runtime.model_validate_json(runtime_path.read_bytes())
    cold = Receipt.model_validate_json(receipt_path.read_bytes())
    case = next(item for item in cohort.cases if item.case_id == cold.case_id)
    checked_execution(
        receipt_path.parent, case=case, cohort_sha256=digest(cohort_raw), phase="cold"
    )
    if cold.exit_code == 0:
        raise ValueError("failure inspection requires a retained failed cold command")
    query = "SELECT artifact_id FROM fundamental.artifact_references WHERE artifact_id LIKE 'statement-runtime-selection-v1:%' OR artifact_id LIKE 'original-preparation%' OR artifact_id LIKE 'original-validation:%' OR artifact_id LIKE 'annual-statement-issuer-classification-%' OR artifact_id LIKE 'primary-statement-scope-v1:%' ORDER BY artifact_id"
    names = subprocess.check_output(
        [
            *runtime.compose_command,
            "exec",
            "-T",
            "fundamental-postgres",
            "psql",
            "-U",
            "fundamental",
            "-d",
            cold.database,
            "-At",
            "-c",
            query,
        ],
        text=True,
    ).splitlines()
    request_dir = output / str(uuid4())
    request_dir.mkdir(parents=True)
    request_path = request_dir / "request.json"
    write_json(
        request_path, {"case": case.model_dump(mode="json"), "artifact_ids": names}
    )
    installed_input = "/tmp/baseline-failure-" + cold.execution_id + ".json"
    subprocess.run(
        [
            "docker",
            "cp",
            str(request_path),
            runtime.container_id + ":" + installed_input,
        ],
        check=True,
        capture_output=True,
    )
    receipt, path = invoke(
        runtime,
        case,
        "failure_audit",
        cohort_sha256=digest(cohort_raw),
        directory=request_dir,
        database=cold.database,
        data_root=cold.data_root,
        parent=cold,
        input_path=installed_input,
    )
    write_json(
        request_dir / "selection.json",
        {
            "case_id": case.case_id,
            "cold": str(receipt_path.parent),
            "failure_audit": str(path),
            "request_sha256": digest(request_path.read_bytes()),
            "query": query,
        },
    )
    if receipt.exit_code != 0:
        raise SystemExit(receipt.exit_code)


def compare_rows(
    response: dict, oracle: dict, case: Case, cohort: RequiredStatementRows
) -> list[dict]:
    expected_rows = oracle["required_row_expectations"]
    identities = [(item["statement"], item["row_id"]) for item in expected_rows]
    required = [
        (table, row) for table, rows in cohort.required_rows.items() for row in rows
    ]
    if identities != required or oracle["case_id"] != case.case_id:
        raise ValueError("missing, duplicated or misassigned required oracle rows")
    if (
        oracle["cik"] != case.cik
        or oracle["accession_number"] != case.accession_number
        or oracle["source"]["sha256"] != case.metadata_original_sha256
    ):
        raise ValueError("oracle differs from the frozen original")
    results: list[dict[str, object]] = []
    for table in response["statements"]["tables"]:
        indices = [
            i
            for i, column in enumerate(table["columns"])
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
        if len(indices) != 1:
            raise ValueError("required current-year column missing or duplicate")
        for row in table["rows"]:
            row_id = row["definition"]["row_id"]
            expected = next(
                item
                for item in expected_rows
                if item["statement"] == table["statement"] and item["row_id"] == row_id
            )
            witness_ids = [
                item["source_occurrence_index_zero_based"]
                for item in expected["primary_witnesses"]
            ]
            if len(witness_ids) != len(set(witness_ids)):
                raise ValueError(row_id + ": duplicate source witness occurrence")
            physical_ids = [
                (
                    item["fact_id"],
                    item["context_ref"],
                    item.get("table_index_zero_based"),
                    item.get("row_index_zero_based"),
                )
                for item in expected["primary_witnesses"]
            ]
            if len(physical_ids) != len(set(physical_ids)):
                raise ValueError(row_id + ": duplicate physical source witness")
            cell = row["cells"][indices[0]]
            record = {
                "row_id": row_id,
                "statement": table["statement"],
                "actual_status": cell["status"],
                "source_status": expected["source_disclosure_status"],
            }
            if cell["status"] == "reported":
                fact = cell["fact"]
                witnesses = [
                    item
                    for item in expected["primary_witnesses"]
                    if (
                        not item["nil"]
                        and item["concept_qname"] == fact["concept"]
                        and item["context_ref"] == fact["context"]["context_id"]
                        and item["decimal_value"] is not None
                        and Decimal(item["decimal_value"]) == Decimal(fact["value"])
                    )
                ]
                if not witnesses:
                    raise ValueError(row_id + ": no exact independent primary witness")
                witness = witnesses[0]
                context = witness["context"]
                source = fact["source"]
                period = context["period"]
                expected_period = period.get("endDate", period.get("instant"))
                decimals = (
                    None if witness["decimals"] == "INF" else int(witness["decimals"])
                )
                if (
                    fact["issuer_id"] != case.cik
                    or fact["accession_number"] != case.accession_number
                    or fact["period_start"] != period.get("startDate")
                    or fact["period_end"] != expected_period
                    or fact["instant"] != period.get("instant")
                    or fact["unit"] != "iso4217:USD"
                    or context["entity_scheme"] != "http://www.sec.gov/CIK"
                    or witness["unit"]["measures"]
                    != [
                        {
                            "qname": "iso4217:USD",
                            "expanded_qname": "{http://www.xbrl.org/2003/iso4217}USD",
                        }
                    ]
                    or fact["decimals"] != decimals
                    or fact["scale"] != int(witness.get("scale") or 0)
                    or fact["context"]["dimensions"] != context["dimensions"]
                    or fact["context"]["entity_scope"] != context["issuer_id"]
                    or fact["context"]["consolidation_scope"] != "consolidated"
                    or source["content_hash"] != case.metadata_original_sha256
                    or source["source_url"] != case.source_url
                    or source["accession_number"] != case.accession_number
                    or datetime.fromisoformat(source["filed_at"]) != case.accepted_at
                    or datetime.fromisoformat(source["available_at"]) > case.cutoff_at
                ):
                    raise ValueError(
                        row_id + ": source identity, period, scope or precision differs"
                    )
                record.update(
                    value=fact["value"],
                    concept=fact["concept"],
                    context_id=fact["context"]["context_id"],
                    source_occurrences=[item["fact_id"] for item in witnesses],
                    source_verified=True,
                )
            else:
                if (
                    cell["status"] != "unavailable"
                    or cell["missing"] is None
                    or not cell["issue_codes"]
                ):
                    raise ValueError(row_id + ": unexplained missing required output")
                record.update(
                    missing=cell["missing"],
                    issue_codes=cell["issue_codes"],
                    source_disclosed_but_not_admitted=(
                        True
                        if expected["source_disclosure_status"] == "reported_numeric"
                        else None
                    ),
                    source_lookup_limit="A missing supported primary concept does not establish filing-wide nondisclosure; alternate representations and nil remain in independent source evidence.",
                )
            results.append(record)
    if [(item["statement"], item["row_id"]) for item in results] != required:
        raise ValueError("missing, duplicate or swapped output rows")
    return results


def compare_source_proofs(
    response: dict, audit: dict, oracle: dict, case: Case
) -> None:
    validations = audit["validations"]
    if (
        len(validations) != 1
        or not validations[0]["integrity_and_complete_capture_owner_passed"]
    ):
        raise ValueError("required integrity-owner verification missing or duplicated")
    if (
        validations[0]["validation_ref"]
        != response["statements"]["source_outcomes"][0]["outcome_ref"]
        or audit["manifest"]["manifest_digest"]
        != response["data_release_manifest_digest"]
        or audit["candidate"]["manifest"] != audit["manifest"]
    ):
        raise ValueError(
            "audited original, candidate or manifest differs from publication"
        )
    original = validations[0]["original"]
    source, report = original["source"], original["report"]
    if (
        source["cik"] != case.cik
        or source["form"] != case.form
        or source["is_amendment"] is not False
        or source["accession_number"] != case.accession_number
        or source["content_hash"] != case.metadata_original_sha256
        or report["source_content_hash"] != source["parser_input_hash"]
        or original["report_period_end"] != case.fiscal_end.isoformat()
    ):
        raise ValueError("source audit differs from exact case original")
    primaries = audit["primary_scopes"]
    if len(primaries) != 1:
        raise ValueError("required primary scope missing or duplicated")
    primary = primaries[0]["evidence"]
    declared_refs = [
        ref
        for table in response["statements"]["tables"]
        for row in table["rows"]
        for cell in row["cells"]
        for ref in cell.get("mapping_evidence_refs", [])
        if ref["role"] == "primary-statement-scope-v1"
    ]
    if not declared_refs or any(
        ref != primaries[0]["reference"] for ref in declared_refs
    ):
        raise ValueError(
            "audited primary scope differs from actual publication references"
        )
    if (
        primary["raw_content_hash"] != source["content_hash"]
        or primary["parser_input_hash"] != source["parser_input_hash"]
        or complete_multiset(primary.get("cash_evidence", []))
        != complete_multiset(response["statements"].get("cash_evidence", []))
    ):
        raise ValueError("complete source cash proofs changed, missing or duplicated")
    decisions = primary["rows"]
    if len({item["row_id"] for item in decisions}) != len(decisions):
        raise ValueError("duplicate primary row evidence")
    for table in response["statements"]["tables"]:
        index = next(
            i
            for i, column in enumerate(table["columns"])
            if (
                column["period"].get("instant") == case.fiscal_end.isoformat()
                if table["statement"] == "balance_sheet"
                else (
                    column["period"].get("period_start"),
                    column["period"].get("period_end"),
                )
                == (case.fiscal_start.isoformat(), case.fiscal_end.isoformat())
            )
        )
        for row in table["rows"]:
            cell = row["cells"][index]
            if cell["status"] != "reported":
                continue
            fact = cell["fact"]
            expected = next(
                item
                for item in oracle["required_row_expectations"]
                if item["row_id"] == row["definition"]["row_id"]
            )
            decision = next(
                item for item in decisions if item["row_id"] == expected["row_id"]
            )
            parsed = [
                item
                for item in report["facts"]
                if item["concept"] == fact["concept"]
                and item["context_id"] == fact["context"]["context_id"]
                and item["value"] == fact["value"]
                and item["unit"] == fact["unit"]
            ]
            if (
                len({canonical(item) for item in parsed}) != 1
                or decision["category"] != "selected"
            ):
                raise ValueError(
                    "reported value lacks a unique selected parser witness"
                )
            parsed_fact = parsed[0]
            parsed_digest = digest(canonical(parsed_fact))
            occurrences = [
                item
                for item in report["statement_structure"]["occurrences"]
                if item["fact_digest"] == parsed_digest
            ]
            witnesses = [
                w
                for w in expected["primary_witnesses"]
                if w["concept_qname"] == fact["concept"]
                and w["context_ref"] == fact["context"]["context_id"]
                and w["decimal_value"] == fact["value"]
            ]
            for witness in expected["primary_witnesses"]:
                original_facts = [
                    item
                    for item in report["facts"]
                    if item["concept"] == witness["concept_qname"]
                    and item["context_id"] == witness["context_ref"]
                    and witness["decimal_value"] is not None
                    and Decimal(item["value"]) == Decimal(witness["decimal_value"])
                    and "{"
                    + item["namespace_uri"]
                    + "}"
                    + item["concept"].split(":", 1)[1]
                    == witness["concept_expanded_qname"]
                    and item["entity_identifier"].lstrip("0")
                    == witness["context"]["issuer_id"].lstrip("0")
                    and item["entity_scheme"]
                    == witness["context"]["entity_scheme"]
                    == "http://www.sec.gov/CIK"
                    and item["unit"] == "iso4217:USD"
                    and witness["unit"]["measures"]
                    == [
                        {
                            "qname": "iso4217:USD",
                            "expanded_qname": "{http://www.xbrl.org/2003/iso4217}USD",
                        }
                    ]
                    and item["decimals"] == witness["decimals"]
                    and item["dimensions"] == witness["context"]["dimensions"]
                    and item["period_start"]
                    == witness["context"]["period"].get("startDate")
                    and item["period_end"]
                    == witness["context"]["period"].get("endDate")
                    and item["instant"] == witness["context"]["period"].get("instant")
                ]
                if not original_facts:
                    raise ValueError(
                        "required source witness has no retained parser fact"
                    )
                original_digests = {digest(canonical(item)) for item in original_facts}
                exact_occurrences = [
                    item
                    for item in report["statement_structure"]["occurrences"]
                    if item["fact_digest"] in original_digests
                    and item["element_id"] == witness["fact_id"]
                    and item["table_index"] == witness["table_index_zero_based"]
                    and item["row_index"] == witness["row_index_zero_based"]
                    and item["document_hash"] == source["parser_input_hash"]
                    and not item["hidden"]
                ]
                if len(exact_occurrences) != 1:
                    raise ValueError(
                        "required source witness is missing, duplicated or a phantom occurrence"
                    )
            if parsed_digest not in decision["selected_observation_digests"] or not any(
                w["concept_expanded_qname"]
                == "{"
                + parsed_fact["namespace_uri"]
                + "}"
                + fact["concept"].split(":", 1)[1]
                and w["table_index_zero_based"] == decision["table_index"]
                and any(
                    o["element_id"] == w["fact_id"]
                    and o["table_index"] == w["table_index_zero_based"]
                    and o["row_index"] == w["row_index_zero_based"]
                    and not o["hidden"]
                    and o["document_hash"] == source["parser_input_hash"]
                    for o in occurrences
                )
                for w in witnesses
            ):
                raise ValueError(
                    "namespace, selected occurrence or exact primary table differs"
                )


def compare_relations(
    raw: bytes,
    case: Case,
    cohort_sha256: str,
    original_oracle_sha256: str,
    index_path: Path,
    *,
    audit: dict,
) -> dict:
    from verify_statement_cash import verify_case as verify_cash
    from verify_statement_equity import verify_case as verify_equity

    index = json.loads(index_path.read_bytes())
    matches = [item for item in index["cases"] if item["case_id"] == case.case_id]
    if len(matches) != 1:
        raise ValueError("independent relation expectations are missing or duplicated")
    entry = matches[0]
    expected_raw = (index_path.parent / entry["file"]).read_bytes()
    if digest(expected_raw) != entry["sha256"]:
        raise ValueError("independent relation oracle bytes changed")
    expected = json.loads(expected_raw)
    if (
        expected["case_id"] != case.case_id
        or expected["cohort_sha256"] != cohort_sha256
        or expected["source_oracle_sha256"] != original_oracle_sha256
    ):
        raise ValueError(
            "relation oracle differs from case or independent source freeze"
        )
    actual = json.loads(raw)
    checked = {}
    if expected["cash"] is not None:
        checked["cash"] = verify_cash(
            actual,
            expected["cash"],
            source_report=audit["validations"][0]["original"]["report"],
        )
    if expected["equity"] is not None:
        checked["equity"] = verify_equity(actual, expected["equity"])
    predicates = expected["additional_predicates"]
    statements = actual["response"]["statements"]
    if (
        statements["quality_status"] != predicates["current_quality_status"]
        or actual["activated"] != predicates["activated"]
        or statements["valuation_eligibility"] != predicates["valuation_eligibility"]
    ):
        raise ValueError("publication quality, activation or valuation state differs")
    current_cash = [
        item
        for item in statements.get("cash_evidence", [])
        if item["source"]["period_start"] == case.fiscal_start.isoformat()
        and item["source"]["period_end"] == case.fiscal_end.isoformat()
    ]
    for row_id, expectation in predicates.get(
        "source_disclosed_but_unadmitted_cash_rows", {}
    ).items():
        table = next(
            item for item in statements["tables"] if item["statement"] == "cash_flow"
        )
        current_index = next(
            i
            for i, column in enumerate(table["columns"])
            if column["period"].get("period_start") == case.fiscal_start.isoformat()
            and column["period"].get("period_end") == case.fiscal_end.isoformat()
        )
        row = next(
            item for item in table["rows"] if item["definition"]["row_id"] == row_id
        )
        cell = row["cells"][current_index]
        primary_rows = audit["primary_scopes"][0]["evidence"]["rows"]
        anchor = next(
            item for item in primary_rows if item["row_id"] == "operating_cash_flow"
        )
        report = audit["validations"][0]["original"]["report"]
        occurrences = [
            item
            for item in report["statement_structure"]["occurrences"]
            if item["element_id"] in expectation["source_fact_ids"]
            and item["table_index"] in expectation["source_table_indices"]
            and not item["hidden"]
        ]
        facts = {digest(canonical(item)): item for item in report["facts"]}
        if (
            expectation["source_disclosed"] is not True
            or expectation["filing_wide_absence"] is not False
            or cell["status"] != expectation["published_status"]
            or cell["missing"]["status"] != expectation["published_missing_status"]
            or Counter(cell["issue_codes"])
            != Counter(expectation["published_issue_codes"])
            or anchor["table_index"]
            != expectation["admitted_physical_primary_table_index"]
            or Counter(item["element_id"] for item in occurrences)
            != Counter(expectation["source_fact_ids"])
            or any(
                Decimal(facts[item["fact_digest"]]["value"])
                != Decimal(expectation["source_expected_decimal"])
                for item in occurrences
            )
        ):
            raise ValueError(
                "disclosed continuation cash cannot become filing-wide absence or admitted cash"
            )
    if expected["cash"] is None and predicates["cash_current_proof_status"] == "absent":
        if current_cash:
            raise ValueError("an unexpected current cash proof was published")
        table = next(
            item for item in statements["tables"] if item["statement"] == "cash_flow"
        )
        current_index = next(
            i
            for i, column in enumerate(table["columns"])
            if column["period"].get("period_start") == case.fiscal_start.isoformat()
            and column["period"].get("period_end") == case.fiscal_end.isoformat()
        )
        for row in table["rows"]:
            row_id = row["definition"]["row_id"]
            cell = row["cells"][current_index]
            expectation = predicates["cash_unavailable_cells"][row_id]
            if (
                cell["status"] != expectation["status"]
                or cell["missing"]["status"] != expectation["missing_status"]
                or Counter(cell["issue_codes"]) != Counter(expectation["issue_codes"])
            ):
                raise ValueError("source-disclosed unadmitted cash outcome differs")
        for check_id, expectation in predicates["cash_relation_states"].items():
            checks = [
                item
                for item in statements["reconciliations"]
                if item["check_id"] == check_id
            ]
            if len(checks) != 1 or any(
                checks[0][key] != value for key, value in expectation.items()
            ):
                raise ValueError(
                    "unexecuted cash relation cannot become a financial pass"
                )
    elif (
        len(current_cash) != 1
        or current_cash[0]["status"] != predicates["cash_current_proof_status"]
    ):
        raise ValueError("current cash proof status differs from independent review")
    equity_checks = [
        item
        for item in statements["reconciliations"]
        if item["check_id"] == "assets_liabilities_equity"
    ]
    if len(equity_checks) != 1:
        raise ValueError("equity relation missing or duplicated")
    equity = equity_checks[0]["equity_evidence"]
    if expected["equity"] is not None and (
        equity["status"] != predicates["equity_proof_status"]
        or equity["parent_equity_definition"] != predicates["parent_equity_definition"]
        or complete_multiset([item["scopes"] for item in equity["components"]])
        != complete_multiset(predicates["equity_component_scope_multiset"])
        or Counter(equity["absent_reported_scopes"])
        != Counter(predicates["equity_absent_reported_scopes"])
        or len(equity.get("reported_zero_disclosures", []))
        != predicates["equity_reported_zero_disclosure_count"]
        or len(equity["excluded_nil_disclosures"])
        != predicates["equity_excluded_nil_disclosure_count"]
        or len(equity["corroborations"]) != predicates["equity_corroboration_count"]
    ):
        raise ValueError(
            "equity scope partition, absence, nil or zero evidence differs"
        )
    return {
        "oracle_sha256": digest(expected_raw),
        "checks": checked,
        "limitations": expected["unmeasured_or_unapproved"],
    }


def verify_failure_audit(
    entry: dict,
    receipt: Receipt,
    *,
    case: Case,
    cohort_sha256: str,
    review: CaseReview | None,
) -> dict:
    """Verify retained owning-stage evidence for an actual failed cold process."""
    if receipt.exit_code == 0:
        raise ValueError("failure investigation requires a failed cold execution")
    result: dict[str, object] = {}
    if (
        review is not None
        and review.outcome == "correct_refusal"
        and "failure_audit" not in entry
    ):
        raise ValueError(
            "correct refusal requires an actual bound failure investigation"
        )
    if "failure_audit" in entry:
        failed_audit, failed_raw, _ = checked_execution(
            Path(entry["failure_audit"]),
            case=case,
            cohort_sha256=cohort_sha256,
            phase="failure_audit",
        )
        if (
            failed_audit.exit_code != 0
            or failed_audit.parent_execution_id != receipt.execution_id
            or failed_audit.commit != receipt.commit
            or failed_audit.image_id != receipt.image_id
            or failed_audit.config_sha256 != receipt.config_sha256
            or failed_audit.input_sha256 != receipt.input_sha256
            or failed_audit.observer_sha256 != receipt.observer_sha256
            or failed_audit.database != receipt.database
            or failed_audit.data_root != receipt.data_root
            or failed_audit.command[: failed_audit.command.index("python")]
            != receipt.command[: receipt.command.index("python")]
        ):
            raise ValueError("failure audit differs from actual failed cold execution")
        evidence = json.loads(failed_raw)
        request_file = Path(entry["failure_audit"]).parent / "request.json"
        request = json.loads(request_file.read_bytes())
        if (
            evidence["case"] != request["case"]
            or request["case"] != case.model_dump(mode="json")
            or len(request["artifact_ids"]) != len(set(request["artifact_ids"]))
            or Counter(item["artifact_id"] for item in evidence["artifacts"])
            != Counter(request["artifact_ids"])
            or not evidence["artifacts"]
            or any(
                digest(canonical(item["payload"])) != item["record"]["content_hash"]
                for item in evidence["artifacts"]
            )
        ):
            raise ValueError(
                "failure audit lacks the exact requested retained artifact set"
            )
        if (
            review is not None
            and review.outcome == "correct_refusal"
            and (
                review.failure_audit_execution_id != failed_audit.execution_id
                or review.failure_audit_stdout_sha256 != failed_audit.stdout_sha256
            )
        ):
            raise ValueError(
                "correct refusal review did not inspect this actual failure audit output"
            )
        if (
            evidence["case"]["case_id"] != case.case_id
            or evidence["case"]["accession_number"] != case.accession_number
        ):
            raise ValueError(
                "failure evidence is assigned to another required original"
            )
        result["failure_audit"] = {
            "receipt": failed_audit.model_dump(mode="json"),
            "artifact_ids": [item["artifact_id"] for item in evidence["artifacts"]],
        }
    return result


def verify_source_validation_refusal(
    entry: dict, receipt: Receipt, *, case: Case
) -> dict:
    """Recheck a completed parser rejection with the existing validation owners."""
    from fundamental_service.arelle_parser import ArelleParseReportV1
    from fundamental_service.contracts import (
        ArelleFindingEvidenceV1,
        SecIngestionRejectionEvidenceV1,
    )
    from fundamental_service.original_preparation import OriginalValidationEvidenceV1
    from fundamental_service.regulatory_validation import bind_dqc_filing_context

    evidence = json.loads((Path(entry["failure_audit"]) / "stdout").read_bytes())
    artifacts = {item["artifact_id"]: item for item in evidence["artifacts"]}
    validations = [
        OriginalValidationEvidenceV1.model_validate_json(canonical(item["payload"]))
        for identity, item in artifacts.items()
        if identity.startswith("original-validation:")
    ]
    if len(validations) != 1:
        raise ValueError("source refusal requires one exact original validation")
    (validation,) = validations
    request = validation.request
    if (
        request.cik != case.cik
        or request.filing.accession_number != case.accession_number
        or request.filing.accepted_at != case.accepted_at
        or request.filing.filing_date != case.filing_date
        or request.filing.report_period_end != case.fiscal_end
        or request.valuation_timestamp != case.cutoff_at
        or request.runtime.declared_source_revision != receipt.commit
        or validation.original is not None
        or validation.integrity is not None
        or validation.retryable
        or validation.issue_codes != ("PARSER_VALIDATION_BLOCKED",)
        or validation.failure_evidence is None
    ):
        raise ValueError("source refusal differs from the failed original or stage")
    reference = validation.failure_evidence
    rejection_item = artifacts.get(reference.artifact_id)
    if (
        rejection_item is None
        or rejection_item["record"]["content_hash"] != reference.content_hash
        or rejection_item["record"]["media_type"] != reference.media_type
    ):
        raise ValueError("source refusal omits its owning rejection")
    rejection = SecIngestionRejectionEvidenceV1.model_validate_json(
        canonical(rejection_item["payload"])
    )
    integrity = rejection.integrity_evidence
    context = integrity.dqc_filing_context
    if (
        integrity.accession_number != case.accession_number
        or integrity.raw_content_hash != case.metadata_original_sha256
        or integrity.primary_document_uri != case.source_url
        or integrity.validation_profile_digest
        != request.runtime.validation_profile_digest
        or context is None
        or context.filing_date != case.filing_date
    ):
        raise ValueError("source refusal source, profile or filing context differs")
    reports: list[tuple[str, ArelleParseReportV1]] = []
    required_hashes: list[str] = []
    for marker in integrity.validation_evidence:
        if not marker.startswith("sec-parser-action-v2:"):
            continue
        _, phase, action_key, result_hash, delivery_hash = marker.split(":")
        delivery = artifacts.get("sec-parser-action-delivery-v2:" + delivery_hash)
        result = artifacts.get(
            "sec-parser-action-result-v2:" + action_key + ":" + result_hash
        )
        if delivery is None or result is None:
            raise ValueError("source refusal omits parser action dependencies")
        delivery_payload, result_payload = delivery["payload"], result["payload"]
        report_hash = delivery_payload["report_content_hash"]
        report_item = artifacts.get("sec-parser-action-report-v1:" + report_hash)
        if (
            report_item is None
            or result_payload["report_content_hash"] != report_hash
            or delivery_payload["action_key"] != action_key
            or delivery_payload["result_artifact_id"] != result["artifact_id"]
            or delivery_payload["delivery_revision"] != receipt.commit
        ):
            raise ValueError("source refusal parser action bindings differ")
        report = ArelleParseReportV1.model_validate_json(
            canonical(report_item["payload"])
        )
        report = report.model_copy(
            update={"validation_evidence": (*report.validation_evidence, marker)}
        )
        report = bind_dqc_filing_context(report, context)
        if phase == "normalized":
            report = report.model_copy(
                update={
                    "validation_evidence": (
                        *report.validation_evidence,
                        *(
                            item
                            for item in integrity.validation_evidence
                            if item.startswith("sec-parser-action-v2:archive:")
                        ),
                    )
                }
            )
        expected_hash = (
            integrity.parser_input_hash
            if phase == "normalized"
            else integrity.archive_member_hash
        )
        if phase not in {"normalized", "archive"} or (
            report.source_content_hash != expected_hash
            or report.validation_profile_digest != integrity.validation_profile_digest
            or not report.blocking_finding_codes()
        ):
            raise ValueError(
                "source refusal report differs or has no applicable blocker"
            )
        if phase == "normalized":
            findings = tuple(
                ArelleFindingEvidenceV1.model_validate(
                    {
                        "code": finding.code,
                        "severity": finding.severity,
                        "blocks": finding.code in report.blocking_finding_codes(),
                        "rule_severity": finding.rule_severity,
                        "rule_effective_date": finding.rule_effective_date,
                        "rule_applicability": report.finding_applicability(finding),
                    }
                )
                for finding in report.findings
            )
            if findings != integrity.findings:
                raise ValueError(
                    "source refusal rule applicability differs from its owner"
                )
        reports.append((phase, report))
        required_hashes.extend((delivery_hash, result_hash, report_hash))
    if Counter(phase for phase, _ in reports) != Counter(("normalized", "archive")) or {
        report.replay_digest() for _, report in reports
    } != set(rejection.parser_replay_digests):
        raise ValueError("source refusal lacks the complete parser replay set")
    return {
        "rejection_artifact_id": reference.artifact_id,
        "rejection_content_hash": reference.content_hash,
        "parser_dependency_hashes": sorted(required_hashes),
        "applicable_blocking_codes": sorted(
            {code for _, report in reports for code in report.blocking_finding_codes()}
        ),
        "financial_stages": "not_run",
    }


def verify_repeat_and_saved_read(
    entry: dict,
    receipt: Receipt,
    raw: bytes,
    response: dict,
    *,
    case: Case,
    cohort_sha256: str,
) -> dict:
    verified = {}
    for phase in ("repeat", "saved_read"):
        if phase not in entry:
            raise ValueError("published control is missing " + phase)
        phase_receipt, phase_raw, phase_metrics = checked_execution(
            Path(entry[phase]),
            case=case,
            cohort_sha256=cohort_sha256,
            phase=phase,
        )
        if (
            phase_receipt.exit_code != 0
            or phase_receipt.parent_execution_id != receipt.execution_id
            or phase_receipt.input_sha256 != receipt.input_sha256
            or phase_receipt.commit != receipt.commit
            or phase_receipt.image_id != receipt.image_id
            or phase_receipt.config_sha256 != receipt.config_sha256
            or phase_receipt.observer_sha256 != receipt.observer_sha256
            or phase_receipt.database != receipt.database
            or phase_receipt.data_root != receipt.data_root
            or phase_receipt.command[: phase_receipt.command.index("python")]
            != receipt.command[: receipt.command.index("python")]
            or not phase_metrics
            or any(
                phase_metrics["calls"].get(name) != 0
                for name in ("provider", "http_attempt", "parser")
            )
        ):
            raise ValueError(phase + " identity, exit or no-recomputation proof failed")
        if phase == "saved_read" and (
            phase_metrics.get("denied") is not True
            or any(phase_metrics["calls"].values())
        ):
            raise ValueError(
                "ordinary read reached forbidden preparation or verification work"
            )
        if phase == "saved_read":
            from provider_baseline_observer import REQUIRED_CALLS

            if set(phase_metrics["calls"]) != REQUIRED_CALLS:
                raise ValueError(
                    "saved read lacks complete forbidden-call instrumentation"
                )
        expected = raw if phase == "repeat" else canonical(response)
        if phase == "repeat" and preparation_arguments(
            phase_receipt
        ) != preparation_arguments(receipt):
            raise ValueError(
                "repeat command inputs differ from exact cold console arguments"
            )
        if phase_raw != expected:
            raise ValueError(phase + " complete output bytes differ")
        verified[phase] = {
            "receipt": phase_receipt.model_dump(mode="json"),
            "metrics": phase_metrics,
        }
    return verified


def verify(
    cohort_path: Path,
    oracle_path: Path,
    selection_path: Path,
    report_path: Path,
    *,
    review_path: Path | None = None,
    allow_incomplete: bool = False,
    attempt_root: Path | None = None,
    relation_path: Path | None = None,
) -> bool:
    cohort_raw = cohort_path.read_bytes()
    cohort = Cohort.model_validate_json(cohort_raw)
    index = json.loads(oracle_path.read_bytes())
    selection = json.loads(selection_path.read_bytes())
    if index["cohort_sha256"] != digest(cohort_raw) or selection[
        "cohort_sha256"
    ] != digest(cohort_raw):
        raise ValueError("oracle or execution belongs to a different cohort freeze")
    oracle_entries = index["cases"]
    if Counter(item["case_id"] for item in oracle_entries) != Counter(
        case.case_id for case in cohort.cases
    ):
        raise ValueError("oracle must retain exactly all16 case identities")
    selected = selection["cases"]
    if len({item["case_id"] for item in selected}) != len(selected) or not {
        item["case_id"] for item in selected
    } <= {case.case_id for case in cohort.cases}:
        raise ValueError("duplicate or foreign execution assignments")
    if not allow_incomplete and {item["case_id"] for item in selected} != {
        case.case_id for case in cohort.cases
    }:
        raise ValueError("required cohort case executions are missing")
    reviews = (
        ()
        if review_path is None
        else tuple(
            CaseReview.model_validate(item)
            for item in json.loads(review_path.read_bytes())
        )
    )
    if len({item.case_id for item in reviews}) != len(reviews):
        raise ValueError("duplicate case review assignments")
    if not {item.case_id for item in reviews} <= {
        case.case_id for case in cohort.cases
    }:
        raise ValueError("foreign independent case review")
    results: list[dict[str, object]] = []
    for case in cohort.cases:
        entry = next(
            (item for item in selected if item["case_id"] == case.case_id), None
        )
        if entry is None:
            results.append(
                {
                    "case_id": case.case_id,
                    "cik": case.cik,
                    "outcome": "unverified",
                    "reason": "not_executed",
                }
            )
            continue
        receipt, raw, metrics = checked_execution(
            Path(entry["cold"]),
            case=case,
            cohort_sha256=digest(cohort_raw),
            phase="cold",
        )
        result = {
            "case_id": case.case_id,
            "cik": case.cik,
            "execution_id": receipt.execution_id,
            "exit_code": receipt.exit_code,
            "cold": receipt.model_dump(mode="json"),
            "metrics": metrics,
            "outcome": "unverified",
        }
        review = reviewed_outcome(receipt, reviews)
        if receipt.exit_code != 0:
            result.update(
                verify_failure_audit(
                    entry,
                    receipt,
                    case=case,
                    cohort_sha256=digest(cohort_raw),
                    review=review,
                )
            )
            if raw.strip():
                try:
                    failed_output = json.loads(raw)
                except json.JSONDecodeError:
                    failed_output = None
                if (
                    isinstance(failed_output, dict)
                    and failed_output.get("protocol")
                    == "annual-statement-preparation-result-v1"
                ):
                    raise ValueError(
                        "nonzero command exit cannot masquerade as a successful result"
                    )
            result["reason"] = (Path(entry["cold"]) / "stderr").read_text()
            result["financial_rules"] = (
                "not_verified; failure stage requires source/owner review"
            )
            if review is not None:
                result.update(
                    outcome=review.outcome,
                    stage=review.stage,
                    reason=review.reason,
                    independent_review=review.model_dump(mode="json"),
                )
            results.append(result)
            continue
        response = publication(raw, receipt, case, cohort)
        oracle_entry = next(
            item for item in oracle_entries if item["case_id"] == case.case_id
        )
        oracle_file = Path(oracle_entry["path"])
        if not oracle_file.is_absolute():
            oracle_file = oracle_path.parent / oracle_file
        oracle_raw = oracle_file.read_bytes()
        if digest(oracle_raw) != oracle_entry["sha256"]:
            raise ValueError("independent oracle bytes changed after freeze")
        rows = compare_rows(response, json.loads(oracle_raw), case, cohort)
        if (
            review is not None
            and review.outcome == "correct_complete"
            and (
                any(row["actual_status"] != "reported" for row in rows)
                or response["statements"]["quality_status"] != "verified"
                or any(
                    check["status"] != "passed"
                    for check in response["statements"]["reconciliations"]
                )
            )
        ):
            raise ValueError(
                "partial or provisional statement cannot become complete coverage"
            )
        if "audit" not in entry:
            raise ValueError("source-owner audit is missing from published case")
        audit_raw = Path(entry["audit"]).read_bytes()
        audited, actual_audit, _ = checked_execution(
            Path(entry["audit_execution"]),
            case=case,
            cohort_sha256=digest(cohort_raw),
            phase="audit",
        )
        if (
            audited.exit_code != 0
            or audited.parent_execution_id != receipt.execution_id
            or actual_audit != audit_raw
            or audited.commit != receipt.commit
            or audited.image_id != receipt.image_id
            or audited.config_sha256 != receipt.config_sha256
            or audited.database != receipt.database
            or audited.data_root != receipt.data_root
            or audited.command[: audited.command.index("python")]
            != receipt.command[: receipt.command.index("python")]
        ):
            raise ValueError(
                "source-owner audit is not bound to actual successful execution"
            )
        if digest(audit_raw) != entry["audit_sha256"]:
            raise ValueError("source-owner audit bytes changed")
        compare_source_proofs(
            response, json.loads(audit_raw), json.loads(oracle_raw), case
        )
        relations = compare_relations(
            raw,
            case,
            digest(cohort_raw),
            oracle_entry.get(
                "independent_original_oracle_sha256", oracle_entry["sha256"]
            ),
            relation_path or cohort_path.parent / "relations/index.json",
            audit=json.loads(audit_raw),
        )
        result.update(
            rows=rows,
            manifest_digest=response["data_release_manifest_digest"],
            statement_id=response["statements"]["statement_id"],
            quality=response["statements"]["quality_status"],
            valuation_eligibility=response["statements"]["valuation_eligibility"],
            activated=json.loads(raw)["activated"],
            outcome="unverified",
            independent_relations=relations,
            reason="all25 numeric source checks complete; source proof/limitation review pending",
        )
        result.update(
            verify_repeat_and_saved_read(
                entry,
                receipt,
                raw,
                response,
                case=case,
                cohort_sha256=digest(cohort_raw),
            )
        )
        results.append(result)
        if review is not None:
            result.update(
                outcome=review.outcome,
                stage=review.stage,
                reason=review.reason,
                independent_review=review.model_dump(mode="json"),
            )
    successful_issuers = {
        item["cik"]
        for item in results
        if item["outcome"] in {"correct_complete", "correct_partial"}
        and "repeat" in item
        and "saved_read" in item
    }
    complete = (
        len(selected) == 16
        and len(reviews) == 16
        and len(successful_issuers) >= 2
        and not any(
            item["outcome"] in {"wrong_acceptance", "wrong_refusal"} for item in results
        )
    )
    attempts = []
    if attempt_root is not None:
        selected_executions = {
            Path(str(value)).name
            for item in selected
            for key, value in item.items()
            if key in {"cold", "repeat", "saved_read", "audit_execution"}
        }
        for started_path in sorted(attempt_root.rglob("started.json")):
            receipt_path = started_path.parent / "receipt.json"
            if not receipt_path.is_file():
                attempts.append(
                    {
                        "path": str(started_path.parent),
                        "state": "interrupted_or_running",
                        "started": json.loads(started_path.read_bytes()),
                    }
                )
                continue
            attempted = Receipt.model_validate_json(receipt_path.read_bytes())
            attempts.append(
                {
                    "path": str(started_path.parent),
                    "state": "finished",
                    "selected": attempted.execution_id in selected_executions,
                    "receipt": attempted.model_dump(mode="json"),
                }
            )
    report = {
        "cohort_sha256": digest(cohort_raw),
        "oracle_index_sha256": digest(oracle_path.read_bytes()),
        "selection_sha256": digest(selection_path.read_bytes()),
        "review_index_sha256": digest(review_path.read_bytes())
        if review_path is not None
        else None,
        "relation_index_sha256": digest(
            (relation_path or cohort_path.parent / "relations/index.json").read_bytes()
        ),
        "verifier_sha256": digest(Path(__file__).read_bytes()),
        "issuer_count": 8,
        "issuer_year_count": 16,
        "results": results,
        "attempts": attempts,
        "outcome_counts": dict(Counter(item["outcome"] for item in results)),
        "issuer_outcomes": {
            cik: dict(
                Counter(str(item["outcome"]) for item in results if item["cik"] == cik)
            )
            for cik in sorted({case.cik for case in cohort.cases})
        },
        "sampling": {
            "rationale": cohort.selection_rationale,
            "history_limits": cohort.history_limits,
            "limits": cohort.scope_limits,
            "market_success_rate": None,
        },
        "measurement_scope": {
            "observations_per_path": 1,
            "wall": "Actual docker-exec observer command, including Python/app lifecycle and migrations. Excludes DB/data setup, helper/input/metrics copy, build and stack startup.",
            "stages": "Inclusive nested spans; never additive.",
            "http_attempt": "Actual SEC opener calls. HTTP/HTTPS transport binding counters overlap and must not be summed.",
            "retries": None,
            "cpu": "Linux observer process plus waited children; excludes database, background server and Docker daemon.",
            "rss": "Separate Linux getrusage process and largest waited-child KiB peaks, not simultaneous total or necessarily parser peak.",
            "external_cost": None,
            "manual_minutes": None,
            "active_engineering_minutes": None,
            "ci_external_wait_minutes": None,
            "stable_latency_or_speedup_claim": False,
        },
        "complete": complete,
        "limits": "Financial source/limitation review and real success gates remain explicit; unknown is never zero errors.",
    }
    write_json(report_path, report)
    print(
        json.dumps(
            {"report": str(report_path), "results": len(results), "complete": complete}
        )
    )
    return complete


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("run", "verify", "resume", "inspect-failure")
    )
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--oracle", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--review-index", type=Path)
    parser.add_argument("--relations", type=Path)
    parser.add_argument("--allow-incomplete", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case")
    args = parser.parse_args()
    if args.command == "run":
        run(args.cohort, args.runtime, args.output, args.case)
    elif args.command == "resume":
        resume(args.cohort, args.runtime, args.selection, args.output)
    elif args.command == "inspect-failure":
        inspect_failure(args.cohort, args.runtime, args.receipt, args.output)
    else:
        complete = verify(
            args.cohort,
            args.oracle,
            args.selection,
            args.report,
            review_path=args.review_index,
            allow_incomplete=args.allow_incomplete,
            attempt_root=args.output,
            relation_path=args.relations,
        )
        if not complete and not args.allow_incomplete:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
