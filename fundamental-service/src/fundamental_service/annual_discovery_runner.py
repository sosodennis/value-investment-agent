"""Discover or retrieve a frozen SEC annual catalog using service persistence."""

from __future__ import annotations

import argparse
import asyncio
import sys
from contextlib import AsyncExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from .annual_discovery import AnnualDiscoveryParametersV1, AnnualDiscoveryRequestV1
from .annual_discovery_service import AnnualDiscovery
from .issuer_identity import (
    DEFAULT_ORIGINAL_HISTORY_IDENTITY_POLICY,
    DEFAULT_ORIGINAL_SECURITY_POLICY,
)
from .operations import ServiceError
from .original_preparation import (
    OriginalPreparation,
    OriginalPreparationRequest,
    OriginalPreparationRequestV1,
    OriginalSecuritySelectionV1,
    OriginalFilingRuntimeV1,
    ValuationOriginalPreparationRequestV1,
)
from .original_source_plan import (
    AutomaticSourcePlanConfigurationV1,
    OriginalSourcePlan,
    OriginalSourcePlanRequestV1,
)
from .public_acquisition import PostgresPublicCaptureLock
from .process_output import write_stdout
from .serialization import canonical_bytes
from .snapshots import SnapshotError
from .valuation_requirements import valuation_requirements_profile


async def _run_command(args: argparse.Namespace) -> object:
    package_root = Path(__file__).resolve().parents[2]
    for root in (package_root, package_root.parent / "finance-agent-core"):
        if (root / "src/shared/internal_services").is_dir() and str(
            root
        ) not in sys.path:
            sys.path.insert(0, str(root))
    from .app import app

    async with app.router.lifespan_context(app), AsyncExitStack() as scopes:
        application = app.state.application
        acquisition = app.state.sec_acquisition
        metadata = app.state.metadata_store
        if (
            not application.ready
            or acquisition is None
            or metadata is None
            or application.content_store is None
        ):
            raise SnapshotError(
                "ANNUAL_DISCOVERY_UNCONFIGURED",
                "annual discovery requires SEC runtime and service persistence",
            )
        discovery = AnnualDiscovery(
            provider=acquisition.adapter,
            artifacts=application.artifact_store,
            content=application.content_store,
            capture_lock=PostgresPublicCaptureLock(metadata),
        )
        preparation = OriginalPreparation(
            discovery=discovery,
            validator=acquisition,
            artifacts=application.artifact_store,
            content=application.content_store,
            capture_lock=PostgresPublicCaptureLock(metadata),
        )
        original_reads = scopes.enter_context(preparation.evidence_operation())
        compiler = OriginalSourcePlan(
            originals=preparation,
            artifacts=application.artifact_store,
            compilation_lock=PostgresPublicCaptureLock(metadata),
            original_reads=original_reads,
        )
        if args.artifact_id:
            if args.artifact_id.startswith(
                ("original-source-plan:", "original-source-plan-attempt:")
            ):
                compiled = compiler.read(args.artifact_id)
                return {
                    "artifact": application.artifact_store.get(args.artifact_id),
                    "input_digest": compiled.request.digest,
                    "output_digest": compiled.digest,
                    "evidence": compiled,
                    "plan_ref": compiled.plan_ref,
                    "wrote": False,
                }
            if args.artifact_id.startswith(
                ("original-validation:", "original-validation-attempt:")
            ):
                validated = preparation.read_validation(args.artifact_id)
                return {
                    "artifact": application.artifact_store.get(args.artifact_id),
                    "input_digest": validated.request.digest,
                    "output_digest": validated.digest,
                    "evidence": validated,
                    "wrote": False,
                }
            if args.artifact_id.startswith(
                ("original-preparation:", "original-preparation-attempt:")
            ):
                prepared, _ = original_reads.read(args.artifact_id)
                if args.source_plan_configuration is not None:
                    compiled_request = OriginalSourcePlanRequestV1(
                        original_preparation=preparation.reference(
                            prepared.artifact_id, "sec-original-preparation-v1"
                        ),
                        configuration=args.source_plan_configuration,
                        runtime_source_revision=args.source_revision,
                    )
                    compiled, compiled_publication = compiler.execute(compiled_request)
                    return {
                        "artifact": compiled_publication.artifact,
                        "input_digest": compiled_request.digest,
                        "output_digest": compiled.digest,
                        "evidence": compiled,
                        "plan_ref": compiled.plan_ref,
                        "wrote": compiled_publication.wrote,
                        "lineage": {
                            "original_preparation": {
                                "artifact_id": prepared.artifact_id,
                                "input_digest": prepared.request.digest,
                                "output_digest": prepared.digest,
                                "wrote": False,
                                "source_artifact_id": prepared.request.annual.artifact_id,
                                "source_digest": prepared.request.annual.content_hash,
                            },
                            "source_plan_compilation": {
                                "artifact_id": compiled.artifact_id,
                                "input_digest": compiled.request.digest,
                                "output_digest": compiled.digest,
                                "wrote": compiled_publication.wrote,
                                "source_artifact_id": compiled.request.original_preparation.artifact_id,
                                "source_digest": compiled.request.original_preparation.content_hash,
                            },
                        },
                    }
                return {
                    "artifact": application.artifact_store.get(args.artifact_id),
                    "input_digest": prepared.request.digest,
                    "output_digest": prepared.digest,
                    "evidence": prepared,
                    "wrote": False,
                }
            evidence = discovery.read(args.artifact_id)
            return {
                "artifact": application.artifact_store.get(args.artifact_id),
                "input_digest": evidence.request.digest,
                "output_digest": evidence.digest,
                "evidence": evidence,
                "wrote": False,
            }
        request = AnnualDiscoveryRequestV1.model_validate(
            {
                **args.request.model_dump(),
                "supported_filing_years": acquisition.settings.supported_filing_years,
                "supported_filing_forms": acquisition.settings.supported_filing_forms,
            }
        )
        deadline_at = datetime.now(UTC) + timedelta(seconds=args.timeout_seconds)
        evidence, publication = discovery.execute(request, deadline_at=deadline_at)
        if args.prepare_originals:
            if (
                args.validation_profile_id is not None
                or getattr(acquisition.settings, "dqc_v18_ruleset_catalog", None)
                is None
            ):
                original_request: OriginalPreparationRequest = (
                    OriginalPreparationRequestV1(
                        annual=preparation.reference(
                            evidence.artifact_id, "sec-original-annual-discovery-v1"
                        ),
                        runtime=acquisition.original_validation_runtime(
                            declared_source_revision=request.declared_source_revision,
                            validation_profile_id=args.validation_profile_id
                            or "sec-efm-us-dqc-v31.0.3",
                        ),
                        **args.security_selection.model_dump(),
                    )
                )
            else:
                selections = tuple(
                    acquisition.statement_original_runtime(
                        cik=request.cik,
                        filing=filing,
                        cutoff_at=request.valuation_timestamp,
                        source_revision=request.declared_source_revision,
                        deadline_at=deadline_at,
                    )
                    for filing in evidence.selection.selected
                )
                failures = tuple(
                    selection for selection in selections if selection.issue_codes
                )
                if failures:
                    raise SnapshotError(
                        failures[0].issue_codes[0],
                        "; ".join(
                            f"{selection.artifact_id}: {','.join(selection.issue_codes)}"
                            for selection in failures
                        ),
                    )
                selections = tuple(
                    sorted(
                        selections,
                        key=lambda selection: selection.filing.accession_number,
                    )
                )
                original_request = ValuationOriginalPreparationRequestV1(
                    annual=preparation.reference(
                        evidence.artifact_id, "sec-original-annual-discovery-v1"
                    ),
                    original_runtimes=tuple(
                        OriginalFilingRuntimeV1(
                            accession_number=selection.filing.accession_number,
                            runtime=selection.runtime,
                            namespace_selection=preparation.reference(
                                selection.artifact_id, "statement-runtime-selection-v1"
                            ),
                        )
                        for selection in selections
                        if selection.runtime is not None
                    ),
                    **args.security_selection.model_dump(),
                )
            prepared, original_publication = preparation.execute(
                original_request,
                deadline_at=deadline_at,
                reads=original_reads,
            )
            if args.source_plan_configuration is not None:
                compiled_request = OriginalSourcePlanRequestV1(
                    original_preparation=preparation.reference(
                        prepared.artifact_id, "sec-original-preparation-v1"
                    ),
                    configuration=args.source_plan_configuration,
                    runtime_source_revision=args.source_revision,
                )
                compiled, compilation_publication = compiler.execute(compiled_request)
                return {
                    "artifact": compilation_publication.artifact,
                    "input_digest": compiled_request.digest,
                    "output_digest": compiled.digest,
                    "evidence": compiled,
                    "plan_ref": compiled.plan_ref,
                    "wrote": compilation_publication.wrote,
                    "lineage": {
                        "annual_discovery": {
                            "artifact_id": evidence.artifact_id,
                            "input_digest": evidence.request.digest,
                            "output_digest": evidence.digest,
                            "wrote": publication.wrote,
                        },
                        "original_preparation": {
                            "artifact_id": prepared.artifact_id,
                            "input_digest": original_request.digest,
                            "output_digest": prepared.digest,
                            "wrote": original_publication.wrote,
                            "source_artifact_id": original_request.annual.artifact_id,
                            "source_digest": original_request.annual.content_hash,
                        },
                        "source_plan_compilation": {
                            "artifact_id": compiled.artifact_id,
                            "input_digest": compiled_request.digest,
                            "output_digest": compiled.digest,
                            "wrote": compilation_publication.wrote,
                            "source_artifact_id": compiled_request.original_preparation.artifact_id,
                            "source_digest": compiled_request.original_preparation.content_hash,
                        },
                    },
                }
            return {
                "artifact": original_publication.artifact,
                "input_digest": original_request.digest,
                "output_digest": prepared.digest,
                "evidence": prepared,
                "wrote": original_publication.wrote,
            }
        return {
            "artifact": publication.artifact,
            "input_digest": request.digest,
            "output_digest": evidence.digest,
            "evidence": evidence,
            "wrote": publication.wrote,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cik")
    parser.add_argument("--valuation-timestamp")
    parser.add_argument("--source-revision")
    parser.add_argument(
        "--original-count",
        type=int,
        help="original annuals (default: configured model minimum, or 2 for catalog only)",
    )
    parser.add_argument("--lookback-days", type=int, default=3650)
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=900,
        help="total discovery/preparation deadline in seconds (1..900; default: 900)",
    )
    parser.add_argument("--artifact-id")
    parser.add_argument("--prepare-originals", action="store_true")
    parser.add_argument("--source-plan-configuration", type=Path)
    parser.add_argument("--configuration-digest")
    parser.add_argument("--ticker")
    parser.add_argument("--share-class")
    parser.add_argument(
        "--validation-profile-id",
        choices=(
            "sec-efm-us-dqc-v31.0.3",
            "sec-efm-us-dqc-v18-xule30055-build-v1",
            "sec-efm-us-dqc-v1.0.0-historical",
        ),
    )
    args = parser.parse_args(argv)
    if bool(args.source_plan_configuration) != bool(args.configuration_digest):
        parser.error("source plan configuration requires its canonical digest")
    if (
        args.source_plan_configuration
        and not args.prepare_originals
        and not args.artifact_id
    ):
        parser.error("source compilation requires --prepare-originals")
    if args.artifact_id:
        if args.cik or args.valuation_timestamp or args.prepare_originals:
            parser.error("retrieval cannot also request a new annual selection")
        if bool(args.source_plan_configuration) != bool(args.source_revision):
            parser.error("saved source compilation requires the runtime revision")
        if args.source_plan_configuration and not args.artifact_id.startswith(
            "original-preparation:"
        ):
            parser.error("source compilation requires a saved original preparation")
        if args.source_revision and not args.source_plan_configuration:
            parser.error("runtime revision requires source plan configuration")
    elif not args.cik or not args.valuation_timestamp or not args.source_revision:
        parser.error("discovery requires CIK, valuation timestamp and source revision")
    if not 1 <= args.timeout_seconds <= 900:
        parser.error("timeout must be between 1 and 900 seconds")
    if (
        args.ticker or args.share_class or args.validation_profile_id
    ) and not args.prepare_originals:
        parser.error("security/profile selectors require --prepare-originals")
    try:
        # Validate caller-controlled fields before opening service storage.
        args.source_plan_configuration = (
            AutomaticSourcePlanConfigurationV1.model_validate_json(
                args.source_plan_configuration.read_bytes()
            )
            if args.source_plan_configuration is not None
            else None
        )
        if (
            args.source_plan_configuration is not None
            and args.source_plan_configuration.digest != args.configuration_digest
        ):
            raise ValueError("source plan configuration digest differs")
        original_count = args.original_count
        if original_count is None:
            original_count = (
                valuation_requirements_profile(
                    args.source_plan_configuration.model_id
                ).candidate_minimum_complete_years
                if args.source_plan_configuration is not None
                else 2
            )
        args.request = (
            None
            if args.artifact_id
            else AnnualDiscoveryParametersV1(
                cik=args.cik.zfill(10),
                valuation_timestamp=datetime.fromisoformat(args.valuation_timestamp),
                declared_source_revision=args.source_revision,
                original_count=original_count,
                lookback_days=args.lookback_days,
            )
        )
        args.security_selection = OriginalSecuritySelectionV1(
            ticker=args.ticker,
            share_class=args.share_class,
            security_selection_policy=DEFAULT_ORIGINAL_SECURITY_POLICY,
            history_identity_policy=DEFAULT_ORIGINAL_HISTORY_IDENTITY_POLICY,
        )
        result = asyncio.run(_run_command(args))
        write_stdout(canonical_bytes(result) + b"\n")
    except (SnapshotError, ServiceError) as error:
        print(
            canonical_bytes(
                {"error_code": error.code, "retryable": error.retryable}
            ).decode(),
            file=sys.stderr,
        )
        return 2
    except SQLAlchemyError:
        print('{"error_code":"ANNUAL_DISCOVERY_STORAGE_FAILED"}', file=sys.stderr)
        return 2
    except OSError:
        print('{"error_code":"ANNUAL_DISCOVERY_IO_FAILED"}', file=sys.stderr)
        return 2
    except (ValueError, TypeError):
        print('{"error_code":"ANNUAL_DISCOVERY_INPUT_INVALID"}', file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Hosted routing control.
