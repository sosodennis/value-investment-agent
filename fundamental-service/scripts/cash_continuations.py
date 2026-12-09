"""Run the frozen continuation cohort through the existing installed observer."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Literal
from uuid import uuid4

from provider_baseline import (
    Case,
    CaseReview,
    Receipt,
    Record,
    Runtime,
    checked_execution,
    compare_relations,
    compare_rows,
    compare_source_proofs,
    digest,
    fresh_case_store,
    invoke,
    publication,
    reviewed_outcome,
    verify_failure_audit,
    verify_source_validation_refusal,
    verify_repeat_and_saved_read,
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
    failure_audit: Path | None = None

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


def has_positive_independent_continuation_cash(result: dict[str, object]) -> bool:
    rows = result.get("rows")
    proofs = result.get("cash_evidence")
    return (
        result["outcome"] in {"correct_complete", "correct_partial"}
        and isinstance(rows, list)
        and isinstance(proofs, list)
        and any(
            isinstance(proof, dict)
            and proof.get("policy_version") == "source-primary-cash-relations-v2"
            and proof.get("status") == "proved"
            and isinstance(proof.get("members"), list)
            and len(proof["members"]) > 1
            for proof in proofs
        )
        and {
            row["row_id"]
            for row in rows
            if row["statement"] == "cash_flow"
            and row["actual_status"] == "reported"
            and row.get("source_verified") is True
        }
        == {str(row_id) for row_id in EXPECTED_ROWS["cash_flow"]}
    )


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
    installed_input = "/tmp/baseline-publication-" + cold.execution_id + ".json"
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


def verify(
    cohort_path: Path,
    oracle_path: Path,
    relation_path: Path,
    selection_path: Path,
    report_path: Path,
    *,
    review_path: Path | None = None,
    attempt_root: Path | None = None,
) -> bool:
    cohort_raw = cohort_path.read_bytes()
    cohort_sha256 = digest(cohort_raw)
    cohort = ContinuationCohort.model_validate_json(cohort_raw)
    index = json.loads(oracle_path.read_bytes())
    selection = BatchSelection.model_validate_json(selection_path.read_bytes())
    case_ids = tuple(case.case_id for case in cohort.cases)
    if (
        index["cohort_sha256"] != cohort_sha256
        or selection.cohort_sha256 != cohort_sha256
        or Counter(item["case_id"] for item in index["cases"]) != Counter(case_ids)
        or len({item.case_id for item in selection.cases}) != len(selection.cases)
        or not {item.case_id for item in selection.cases} <= set(case_ids)
    ):
        raise ValueError(
            "source or execution inventory differs from the frozen six cases"
        )
    reviews = (
        ()
        if review_path is None
        else tuple(
            CaseReview.model_validate_json(json.dumps(item))
            for item in json.loads(review_path.read_bytes())
        )
    )
    if len({item.case_id for item in reviews}) != len(reviews) or not {
        item.case_id for item in reviews
    } <= set(case_ids):
        raise ValueError("independent review inventory is duplicated or foreign")
    results: list[dict[str, object]] = []
    for case in cohort.cases:
        entry = next(
            (item for item in selection.cases if item.case_id == case.case_id), None
        )
        if entry is None:
            results.append(
                {
                    "case_id": case.case_id,
                    "outcome": "unverified",
                    "reason": "not_executed",
                }
            )
            continue
        cold, raw, metrics = checked_execution(
            entry.cold, case=case, cohort_sha256=cohort_sha256, phase="cold"
        )
        result: dict[str, object] = {
            "case_id": case.case_id,
            "cold": cold.model_dump(mode="json"),
            "metrics": metrics,
            "outcome": "unverified",
        }
        results.append(result)
        review = reviewed_outcome(cold, reviews)
        oracle_entry = next(
            item for item in index["cases"] if item["case_id"] == case.case_id
        )
        oracle_file = oracle_path.parent / oracle_entry["path"]
        oracle_raw = oracle_file.read_bytes()
        if digest(oracle_raw) != oracle_entry["sha256"]:
            raise ValueError("independent source oracle bytes changed")
        oracle = json.loads(oracle_raw)
        if (
            oracle["case_id"] != case.case_id
            or oracle["cik"] != case.cik
            or oracle["accession_number"] != case.accession_number
            or oracle["source"]["sha256"] != case.metadata_original_sha256
        ):
            raise ValueError("independent source oracle belongs to another original")
        if cold.exit_code:
            result.update(
                reason="installed_cold_command_failed",
                outcome="system_failure",
                independent_source_oracle_sha256=oracle_entry["sha256"],
                independent_source_comparison="not_run",
                cash_membership="not_run",
                relation_comparison="not_run",
                row_amount_comparison="not_run",
                release_reproduction="not_run",
                independent_oracle_expectations="preserved; not compared",
                repeat="not_run",
                saved_read="not_run",
            )
            result.update(
                verify_failure_audit(
                    entry.model_dump(mode="json", exclude_none=True),
                    cold,
                    case=case,
                    cohort_sha256=cohort_sha256,
                    review=review,
                )
            )
            if raw.strip():
                try:
                    failed_output = json.loads(raw)
                except json.JSONDecodeError:
                    failed_output = None
                if isinstance(failed_output, dict) and failed_output.get(
                    "protocol"
                ) == ("annual-statement-preparation-result-v1"):
                    raise ValueError(
                        "nonzero command exit cannot masquerade as a successful result"
                    )
            if review is not None:
                if review.outcome == "correct_refusal":
                    if review.stage != "source_validation":
                        raise ValueError(
                            "continuation refusal review requires the actual source-validation stage"
                        )
                    result["source_validation_refusal"] = (
                        verify_source_validation_refusal(
                            entry.model_dump(mode="json", exclude_none=True),
                            cold,
                            case=case,
                        )
                    )
                result.update(
                    outcome=review.outcome,
                    stage=review.stage,
                    independent_review=review.model_dump(mode="json"),
                )
            continue
        response = publication(raw, cold, case, cohort)
        rows = compare_rows(response, oracle, case, cohort)
        if entry.audit_execution is None or entry.audit is None:
            raise ValueError("published case is missing its source-owner audit")
        audited, audit_raw, _ = checked_execution(
            entry.audit_execution, case=case, cohort_sha256=cohort_sha256, phase="audit"
        )
        require_phase_parent(audited, cold)
        if (
            audited.exit_code
            or audited.stdout_sha256 != entry.audit_sha256
            or audit_raw != entry.audit.read_bytes()
            or audited.observer_sha256 != cold.observer_sha256
            or audited.command[: audited.command.index("python")]
            != cold.command[: cold.command.index("python")]
        ):
            raise ValueError(
                "source-owner audit differs from its publication execution"
            )
        audit = json.loads(audit_raw)
        reproduction = audit["release_reproduction"]
        manifest_snapshots = {
            snapshot["snapshot_id"] for snapshot in audit["manifest"]["snapshot_refs"]
        }
        if (
            reproduction["source_revision"] != cold.commit
            or set(reproduction["checks"]["snapshot_ids"]) != manifest_snapshots
            or not reproduction["checks"]["fact_digests"]
            or not reproduction["checks"]["regulatory_evidence_digests"]
        ):
            raise ValueError(
                "explicit release reproduction lacks the exact publication inputs"
            )
        compare_source_proofs(response, audit, oracle, case)
        relations = compare_relations(
            raw,
            case,
            cohort_sha256,
            oracle_entry.get(
                "independent_original_oracle_sha256", oracle_entry["sha256"]
            ),
            relation_path,
            audit=audit,
        )
        repeated = verify_repeat_and_saved_read(
            entry.model_dump(mode="json", exclude_none=True),
            cold,
            raw,
            response,
            case=case,
            cohort_sha256=cohort_sha256,
        )
        statements = response["statements"]
        if (
            review is not None
            and review.outcome == "correct_complete"
            and (
                any(row["actual_status"] != "reported" for row in rows)
                or statements["quality_status"] != "verified"
                or any(
                    check["status"] != "passed"
                    for check in statements["reconciliations"]
                )
            )
        ):
            raise ValueError(
                "partial statements cannot be reviewed as complete coverage"
            )
        result.update(
            rows=rows,
            independent_relations=relations,
            cash_evidence=statements["cash_evidence"],
            statement_id=statements["statement_id"],
            manifest_digest=response["data_release_manifest_digest"],
            quality_status=statements["quality_status"],
            valuation_eligibility=statements["valuation_eligibility"],
            activated=json.loads(raw)["activated"],
            **repeated,
        )
        if review is not None:
            result.update(
                outcome=review.outcome,
                independent_review=review.model_dump(mode="json"),
            )
    selected_execution_ids = {
        Path(value).name
        for entry in selection.cases
        for key, value in entry.model_dump(mode="json", exclude_none=True).items()
        if key in {"cold", "repeat", "saved_read", "audit_execution", "failure_audit"}
    }
    attempts = []
    retained_execution_ids: set[str] = set()
    if attempt_root is not None:
        directories = {
            path.parent
            for name in ("started.json", "receipt.json")
            for path in attempt_root.rglob(name)
        }
        for directory in sorted(directories):
            path = directory / "receipt.json"
            started_path = directory / "started.json"
            if not path.is_file():
                started_raw = started_path.read_bytes()
                started = json.loads(started_raw)
                if (
                    started["case_id"] not in case_ids
                    or started["execution_id"] != directory.name
                ):
                    raise ValueError(
                        "interrupted attempt belongs to another case or execution"
                    )
                attempts.append(
                    {
                        "path": str(directory),
                        "state": "interrupted_or_running",
                        "started_sha256": digest(started_raw),
                        "started": started,
                    }
                )
                continue
            receipt = Receipt.model_validate_json(path.read_bytes())
            if receipt.cohort_sha256 != cohort_sha256:
                raise ValueError("attempt ledger contains another cohort")
            retained_execution_ids.add(receipt.execution_id)
            attempts.append(
                {
                    "path": str(path),
                    "state": "finished",
                    "sha256": digest(path.read_bytes()),
                    "selected": receipt.execution_id in selected_execution_ids,
                    "receipt": receipt.model_dump(mode="json"),
                }
            )
        if not selected_execution_ids <= retained_execution_ids:
            raise ValueError("attempt ledger omits a selected execution")
    complete = (
        len(selection.cases) == 6
        and len(reviews) == 6
        and attempt_root is not None
        and all(
            result["outcome"] in {"correct_complete", "correct_partial"}
            for result in results
        )
    )
    all_outcomes_verified = (
        len(selection.cases) == len(cohort.cases)
        and len(reviews) == len(cohort.cases)
        and attempt_root is not None
        and all(
            (
                result["outcome"] in {"correct_complete", "correct_partial"}
                and isinstance(result.get("rows"), list)
                and "statement_id" in result
            )
            or (
                result["outcome"] == "correct_refusal"
                and "source_validation_refusal" in result
                and result.get("stage") == "source_validation"
            )
            for result in results
        )
    )

    independent_positive_cash_coverage = all_outcomes_verified and all(
        has_positive_independent_continuation_cash(result)
        for result in results
        if result["case_id"] in cohort.independent_case_ids
    )
    write_json(
        report_path,
        {
            "protocol": "cash-continuation-verification-v1",
            "cohort_sha256": cohort_sha256,
            "selection_sha256": digest(selection_path.read_bytes()),
            "oracle_index_sha256": digest(oracle_path.read_bytes()),
            "relation_index_sha256": digest(relation_path.read_bytes()),
            "review_index_sha256": digest(review_path.read_bytes())
            if review_path
            else None,
            "denominators": cohort.denominators,
            "complete": complete,
            "all_outcomes_verified": all_outcomes_verified,
            "independent_positive_cash_coverage": independent_positive_cash_coverage,
            "cases": results,
            "attempts": attempts,
            "limits": cohort.scope_limits,
        },
    )
    return complete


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
    verification = commands.add_parser("verify")
    for flag in ("cohort", "oracle", "relations", "selection", "report"):
        verification.add_argument("--" + flag, type=Path, required=True)
    verification.add_argument("--reviews", type=Path)
    verification.add_argument("--attempt-root", type=Path, required=True)
    verification.add_argument(
        "--require",
        choices=("publications", "verified-outcomes"),
        default="publications",
        help="Keep publication completion separate from reviewed source refusals.",
    )
    args = parser.parse_args()
    if args.command == "verify":
        complete = verify(
            args.cohort,
            args.oracle,
            args.relations,
            args.selection,
            args.report,
            review_path=args.reviews,
            attempt_root=args.attempt_root,
        )
        if args.require == "verified-outcomes":
            complete = json.loads(args.report.read_bytes())["all_outcomes_verified"]
        raise SystemExit(0 if complete else 1)
    elif args.command == "run":
        run(args.cohort, args.runtime, args.output, args.case)
    else:
        resume(args.cohort, args.runtime, args.selection, args.output)


if __name__ == "__main__":
    main()
