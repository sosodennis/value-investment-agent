"""Run the frozen continuation cohort through the existing installed observer."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Literal
from uuid import uuid4

from provider_baseline import (
    Case,
    Receipt,
    Record,
    Runtime,
    checked_execution,
    digest,
    fresh_case_store,
    invoke,
    publication,
    write_json,
)
from pydantic import AwareDatetime, Field, model_validator
from verify_automatic_admission import EXPECTED_ROWS

ContinuationPhase = Literal["repeat", "saved_read", "audit"]


class CaseSelection(Record):
    case_id: str
    cold: Path
    empty_database_tables: Literal[0]
    data_root_existed: Literal[False]
    repeat: Path | None = None
    saved_read: Path | None = None
    audit_execution: Path | None = None
    audit: Path | None = None
    audit_sha256: str | None = None

    def phase_path(self, phase: ContinuationPhase) -> Path | None:
        if phase == "repeat":
            return self.repeat
        if phase == "saved_read":
            return self.saved_read
        return self.audit_execution

    def with_phase(
        self, phase: ContinuationPhase, path: Path, receipt: Receipt
    ) -> CaseSelection:
        if phase == "repeat":
            return self.model_copy(update={"repeat": path})
        if phase == "saved_read":
            return self.model_copy(update={"saved_read": path})
        return self.model_copy(
            update={
                "audit_execution": path,
                "audit": path / "stdout" if receipt.exit_code == 0 else None,
                "audit_sha256": receipt.stdout_sha256
                if receipt.exit_code == 0
                else None,
            }
        )


class BatchSelection(Record):
    cohort_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    cases: tuple[CaseSelection, ...]
    resumed_from: Path | None = None


class ContinuationCohort(Record):
    protocol: Literal["cash-continuation-cohort-v1"]
    cohort_id: str
    frozen_at: AwareDatetime
    baseline_commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    cases: tuple[Case, ...]
    development_case_ids: tuple[str, ...]
    independent_case_ids: tuple[str, ...]
    control_case_ids: tuple[str, ...]
    denominators: dict[str, int]
    independent_freeze_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    retained_baseline_cohort_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    selection_basis: str
    metadata_flags_scope: str
    independent_exposure: str
    scope_limits: tuple[str, ...]

    @property
    def required_rows(self) -> dict[str, tuple[str, ...]]:
        return EXPECTED_ROWS

    @model_validator(mode="after")
    def required_case_inventory(self) -> ContinuationCohort:
        ids = tuple(case.case_id for case in self.cases)
        roles = (
            *self.development_case_ids,
            *self.independent_case_ids,
            *self.control_case_ids,
        )
        if (
            len(ids) != 6
            or len(set(ids)) != len(ids)
            or len(set(roles)) != len(roles)
            or set(roles) != set(ids)
            or len(self.development_case_ids) != 2
            or len(self.independent_case_ids) != 1
            or len(self.control_case_ids) != 3
            or len({(case.cik, case.accession_number) for case in self.cases}) != 6
            or self.denominators
            != {
                "issuer_count": len({case.cik for case in self.cases}),
                "issuer_year_count": len(self.cases),
            }
        ):
            raise ValueError("continuation cohort must retain all six declared cases")
        return self


def save_selection(path: Path, selection: CaseSelection | BatchSelection) -> None:
    temporary = path.with_name(path.name + "." + uuid4().hex + ".pending")
    write_json(temporary, selection.model_dump(mode="json", exclude_none=True))
    temporary.replace(path)


def read_runtime(path: Path) -> Runtime:
    runtime = Runtime.model_validate_json(path.read_bytes())
    image = json.loads(
        subprocess.check_output(["docker", "inspect", runtime.container_id])
    )[0]["Image"]
    if image != runtime.image_id:
        raise ValueError("installed container image differs from the declared runtime")
    return runtime


def require_phase_parent(receipt: Receipt, cold: Receipt) -> None:
    if receipt.parent_execution_id != cold.execution_id or any(
        getattr(receipt, field) != getattr(cold, field)
        for field in (
            "case_id",
            "cohort_sha256",
            "input_sha256",
            "commit",
            "image_id",
            "config_sha256",
            "database",
            "data_root",
        )
    ):
        raise ValueError("phase belongs to another cold execution or product input")


def continue_case(
    runtime: Runtime,
    cohort: ContinuationCohort,
    cohort_sha256: str,
    case: Case,
    cold: Receipt,
    cold_path: Path,
    record: CaseSelection,
    directory: Path,
) -> Iterator[CaseSelection]:
    raw = (cold_path / "stdout").read_bytes()
    publication(raw, cold, case, cohort)
    if (
        runtime.commit != cold.commit
        or runtime.image_id != cold.image_id
        or runtime.config_sha256 != cold.config_sha256
    ):
        raise ValueError("resume requires the cold execution's exact product inputs")
    installed_input = (
        "/tmp/cash-continuation-publication-" + cold.execution_id + ".json"
    )
    subprocess.run(
        [
            "docker",
            "cp",
            str(cold_path / "stdout"),
            runtime.container_id + ":" + installed_input,
        ],
        check=True,
        capture_output=True,
    )
    phases: tuple[ContinuationPhase, ...] = ("repeat", "saved_read", "audit")
    for phase in phases:
        existing = record.phase_path(phase)
        if existing and (existing / "receipt.json").is_file():
            receipt, _, _ = checked_execution(
                existing,
                case=case,
                cohort_sha256=cohort_sha256,
                phase=phase,
            )
            require_phase_parent(receipt, cold)
            if receipt.exit_code == 0:
                continue
        receipt, path = invoke(
            runtime,
            case,
            phase,
            cohort_sha256=cohort_sha256,
            directory=directory,
            database=cold.database,
            data_root=cold.data_root,
            parent=cold,
            input_path=installed_input,
        )
        record = record.with_phase(phase, path, receipt)
        save_selection(directory / "selection.json", record)
        yield record


def run(
    cohort_path: Path,
    runtime_path: Path,
    output: Path,
    selected: str | None,
) -> None:
    raw = cohort_path.read_bytes()
    cohort = ContinuationCohort.model_validate_json(raw)
    runtime = read_runtime(runtime_path)
    cases = [case for case in cohort.cases if selected in {None, case.case_id}]
    if not cases:
        raise ValueError("requested case is outside the frozen cohort")
    batch = output / str(uuid4())
    batch.mkdir(parents=True)
    records: list[CaseSelection] = []

    def save_index() -> None:
        save_selection(
            batch / "selection.json",
            BatchSelection(cohort_sha256=digest(raw), cases=tuple(records)),
        )

    save_index()
    for case in cases:
        database, data_root = fresh_case_store(runtime, case, namespace="issue639")
        directory = batch / case.case_id
        directory.mkdir()
        write_json(
            directory / "store.json",
            {"database": database, "data_root": data_root, "empty_database_tables": 0},
        )
        cold, path = invoke(
            runtime,
            case,
            "cold",
            cohort_sha256=digest(raw),
            directory=directory,
            database=database,
            data_root=data_root,
            parent=None,
        )
        record = CaseSelection(
            case_id=case.case_id,
            cold=path,
            empty_database_tables=0,
            data_root_existed=False,
        )
        records.append(record)
        save_selection(directory / "selection.json", record)
        save_index()
        if cold.exit_code == 0:
            for completed in continue_case(
                runtime, cohort, digest(raw), case, cold, path, record, directory
            ):
                records[-1] = completed
                save_index()
    print(json.dumps({"selection": str(batch / "selection.json")}))


def resume(
    cohort_path: Path, runtime_path: Path, selection_path: Path, output: Path
) -> None:
    raw = cohort_path.read_bytes()
    cohort = ContinuationCohort.model_validate_json(raw)
    runtime = read_runtime(runtime_path)
    selected = BatchSelection.model_validate_json(selection_path.read_bytes())
    if selected.cohort_sha256 != digest(raw):
        raise ValueError("resume selection differs from the frozen cohort")
    cases = {case.case_id: case for case in cohort.cases}
    ids = [record.case_id for record in selected.cases]
    if len(ids) != len(set(ids)) or not set(ids) <= cases.keys():
        raise ValueError("resume selection has duplicated or foreign cases")
    batch = output / str(uuid4())
    batch.mkdir(parents=True)
    records = list(selected.cases)

    def save_index() -> None:
        save_selection(
            batch / "selection.json",
            BatchSelection(
                cohort_sha256=digest(raw),
                resumed_from=selection_path,
                cases=tuple(records),
            ),
        )

    save_index()
    for index, record in enumerate(selected.cases):
        case = cases[record.case_id]
        cold_path = record.cold
        local_index = selection_path.parent / case.case_id / "selection.json"
        if local_index.is_file():
            latest = CaseSelection.model_validate_json(local_index.read_bytes())
            if latest.case_id != case.case_id or latest.cold != record.cold:
                raise ValueError(
                    "case recovery index belongs to another cold execution"
                )
            record = latest
        cold, _, _ = checked_execution(
            cold_path, case=case, cohort_sha256=digest(raw), phase="cold"
        )
        records[index] = record
        if cold.exit_code == 0:
            for completed in continue_case(
                runtime,
                cohort,
                digest(raw),
                case,
                cold,
                cold_path,
                record,
                batch / case.case_id,
            ):
                records[index] = completed
                save_index()
        save_index()
    print(json.dumps({"selection": str(batch / "selection.json")}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("run", "resume"):
        child = commands.add_parser(command)
        child.add_argument("--cohort", type=Path, required=True)
        child.add_argument("--runtime", type=Path, required=True)
        child.add_argument("--output", type=Path, required=True)
        if command == "run":
            child.add_argument("--case")
        else:
            child.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "run":
        run(args.cohort, args.runtime, args.output, args.case)
    else:
        resume(args.cohort, args.runtime, args.selection, args.output)


if __name__ == "__main__":
    main()
