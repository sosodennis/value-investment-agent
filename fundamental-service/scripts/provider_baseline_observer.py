"""Observe the installed annual caller; never supply financial policy or facts."""

from __future__ import annotations

import argparse
import asyncio
import functools
import hashlib
import json
import os
import resource
import runpy
import shutil
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import FrameType, SimpleNamespace
from typing import cast

REQUIRED_CALLS = frozenset(
    {
        "provider",
        "http_transport",
        "https_transport",
        "urlopen",
        "http_attempt",
        "parser",
        "primary_selection",
        "cash_proof",
        "mapping",
        "projection",
        "release_membership",
        "retained_mapping",
        "admission",
        "release_verification",
        "publication",
    }
)


class Observation:
    def __init__(self, *, deny: bool = False) -> None:
        self.deny = deny
        self.calls: dict[str, int] = {}
        self.seconds: dict[str, float] = {}
        self.aliases: list[str] = []
        self.read_measurements: dict[str, float] = {}

    def wrap(self, name: str, target: Callable) -> Callable:
        self.calls.setdefault(name, 0)
        self.seconds.setdefault(name, 0.0)

        @functools.wraps(target)
        def measured(*args: object, **kwargs: object) -> object:
            self.calls[name] += 1
            start = time.monotonic()
            try:
                if self.deny:
                    raise AssertionError("baseline denied " + name)
                return target(*args, **kwargs)
            finally:
                self.seconds[name] += time.monotonic() - start

        return measured

    def aliases_for(self, target: Callable, replacement: Callable) -> None:
        for name, module in tuple(sys.modules.items()):
            if name.startswith("fundamental_service") and module is not None:
                for key, value in tuple(vars(module).items()):
                    if value is target:
                        setattr(module, key, replacement)
                        self.aliases.append(name + "." + key)

    def install(self, *, serving: bool = False) -> None:
        from fundamental_service import (
            arelle_parser,
            ingestion,
            parser_actions,
            sec_source,
        )
        from fundamental_service.application.service import FundamentalApplication
        from fundamental_service.automatic_data_release import (
            AutomaticDataReleaseService,
        )
        from fundamental_service.source_acquisition import SecAcquisitionUseCase

        request = self.wrap("provider", sec_source.SecEdgarSourceAdapter._request)
        setattr(sec_source.SecEdgarSourceAdapter, "_request", request)
        targets: list[tuple[str, Callable]] = [
            ("http_attempt", sec_source._open_sec),
            ("parser", arelle_parser.parse_filing_offline),
        ]
        if serving:
            import http.client
            import urllib.request

            from fundamental_service import (
                annual_statements,
                automatic_mapping,
                primary_statement_scope,
                retained_annual_mapping,
                statement_cash,
                statement_releases,
            )

            targets += [
                (
                    "primary_selection",
                    primary_statement_scope.select_primary_statement_scope,
                ),
                ("cash_proof", statement_cash.prove_cash_period),
                ("mapping", automatic_mapping.evaluate_automatic_mapping),
                ("projection", annual_statements.project_annual_statements),
                (
                    "release_membership",
                    statement_releases.verify_statement_release_membership,
                ),
                (
                    "retained_mapping",
                    retained_annual_mapping.retained_annual_mapping_policy,
                ),
            ]
            for transport, method, label in (
                (http.client.HTTPConnection, "request", "http_transport"),
                (http.client.HTTPSConnection, "request", "https_transport"),
            ):
                setattr(transport, method, self.wrap(label, getattr(transport, method)))
            urllib.request.urlopen = self.wrap("urlopen", urllib.request.urlopen)
        for label, target in targets:
            self.aliases_for(target, self.wrap(label, target))
        for owner, method, label in (
            (SecAcquisitionUseCase, "execute", "admission"),
            (AutomaticDataReleaseService, "verify_and_sign", "release_verification"),
            (FundamentalApplication, "publish_data_release_candidate", "publication"),
        ):
            setattr(owner, method, self.wrap(label, getattr(owner, method)))
        self.aliases.extend(
            [
                ingestion.__name__ + ".parse_filing_offline",
                parser_actions.__name__ + ".parse_filing_offline",
            ]
        )

    def report(self, execution_id: str) -> dict:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        children = resource.getrusage(resource.RUSAGE_CHILDREN)
        return {
            "execution_id": execution_id,
            "observer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "calls": self.calls,
            "stage_seconds_inclusive_not_additive": self.seconds,
            "guarded_aliases": sorted(set(self.aliases)),
            "user_cpu_seconds": usage.ru_utime + children.ru_utime,
            "system_cpu_seconds": usage.ru_stime + children.ru_stime,
            "process_max_rss_kib": usage.ru_maxrss,
            "child_max_rss_kib": children.ru_maxrss,
            "denied": self.deny,
            "read_measurements": self.read_measurements,
        }


def cold_controls() -> dict:
    from fundamental_service import arelle_parser, ingestion, parser_actions, sec_source
    from fundamental_service.command_artifacts import EvidenceArtifactStore

    original = arelle_parser.parse_filing_offline
    original_request = sec_source.SecEdgarSourceAdapter._request
    entered = 0

    def trap(frame: FrameType, event: str, arg: object) -> None:
        nonlocal entered
        if event == "call" and frame.f_code is original.__code__:
            entered += 1
            raise AssertionError("unguarded parser body")

    observation = Observation(deny=True)
    observation.install(serving=True)
    intercepted = []

    def expect(label: str, call: Callable) -> None:
        try:
            call()
        except AssertionError as error:
            if str(error) != "baseline denied " + label:
                raise
            intercepted.append(label)
        else:
            raise AssertionError("cold operation escaped " + label)

    provider = sec_source.SecEdgarSourceAdapter(
        sec_source.SecRequestPolicy(user_agent=os.environ["FUNDAMENTAL_SEC_USER_AGENT"])
    )
    expect(
        "provider",
        lambda: provider.capture_submissions(
            "0000320193", deadline_at=datetime.now(UTC) + timedelta(seconds=5)
        ),
    )
    counted_request = sec_source.SecEdgarSourceAdapter._request
    setattr(sec_source.SecEdgarSourceAdapter, "_request", original_request)
    try:
        expect(
            "http_attempt",
            lambda: provider.capture_submissions(
                "0000320193", deadline_at=datetime.now(UTC) + timedelta(seconds=5)
            ),
        )
    finally:
        setattr(sec_source.SecEdgarSourceAdapter, "_request", counted_request)
    sys.setprofile(trap)
    try:
        owner = parser_actions.ParserActions(
            index=SimpleNamespace(parser_action_reuse_configured=False),
            artifacts=cast("EvidenceArtifactStore", None),
        )
        expect(
            "parser",
            lambda: owner.parse(
                Path("/baseline-cold-control-never-opened"),
                representation="normalized",
                delivery_revision="0" * 40,
                normalization_inputs=(),
                profile=cast(arelle_parser.ArelleValidationProfileV1, None),
                taxonomy_version="control",
                taxonomy_cache_dir=Path("/never-read"),
                source_content_hash="0" * 64,
                deadline_at=datetime.now(UTC) + timedelta(seconds=5),
            ),
        )
        expect(
            "parser",
            lambda: ingestion.parse_filing_offline(
                Path("/never-read"),
                profile=cast(arelle_parser.ArelleValidationProfileV1, None),
                taxonomy_version="control",
            ),
        )
        expect(
            "parser",
            lambda: arelle_parser.parse_filing_offline(
                Path("/never-read"),
                profile=cast(arelle_parser.ArelleValidationProfileV1, None),
                taxonomy_version="control",
            ),
        )
    finally:
        sys.setprofile(None)
    if entered or observation.calls["parser"] != 3:
        raise AssertionError("cold parser control did not cover actual aliases")
    from fundamental_service import (
        annual_statements,
        automatic_mapping,
        primary_statement_scope,
        retained_annual_mapping,
        statement_cash,
        statement_releases,
    )
    from fundamental_service.application.service import FundamentalApplication
    from fundamental_service.automatic_data_release import AutomaticDataReleaseService
    from fundamental_service.source_acquisition import SecAcquisitionUseCase

    serving_targets: tuple[tuple[str, Callable], ...] = (
        ("primary_selection", primary_statement_scope.select_primary_statement_scope),
        ("cash_proof", statement_cash.prove_cash_period),
        ("mapping", automatic_mapping.evaluate_automatic_mapping),
        ("projection", annual_statements.project_annual_statements),
        ("release_membership", statement_releases.verify_statement_release_membership),
        ("retained_mapping", retained_annual_mapping.retained_annual_mapping_policy),
        ("admission", SecAcquisitionUseCase.execute),
        ("release_verification", AutomaticDataReleaseService.verify_and_sign),
        ("publication", FundamentalApplication.publish_data_release_candidate),
    )
    for name, target in serving_targets:
        expect(name, target)
    import http.client
    import urllib.request

    transport_targets: tuple[tuple[str, Callable], ...] = (
        ("http_transport", http.client.HTTPConnection.request),
        ("https_transport", http.client.HTTPSConnection.request),
        ("urlopen", urllib.request.urlopen),
    )
    for name, target in transport_targets:
        expect(name, target)
    aliases = []
    for module_name, module in tuple(sys.modules.items()):
        if module_name.startswith("fundamental_service") and module is not None:
            for name, target in tuple(vars(module).items()):
                if (
                    callable(target)
                    and getattr(target, "__closure__", None)
                    and target
                    in (
                        primary_statement_scope.select_primary_statement_scope,
                        statement_cash.prove_cash_period,
                        automatic_mapping.evaluate_automatic_mapping,
                        annual_statements.project_annual_statements,
                        statement_releases.verify_statement_release_membership,
                        retained_annual_mapping.retained_annual_mapping_policy,
                    )
                ):
                    try:
                        target()
                    except AssertionError as error:
                        if not str(error).startswith("baseline denied "):
                            raise
                        aliases.append(module_name + "." + name)
                    else:
                        raise AssertionError("serving imported alias escaped")
    return {
        "intercepted": intercepted,
        "original_parser_body_entries": entered,
        "serving_aliases_exercised": sorted(aliases),
        "observation": observation.report("cold-controls"),
    }


async def saved_read(path: Path, measurements: dict[str, float]) -> bytes:
    setup_started = time.monotonic()
    from fundamental_service.app import app
    from fundamental_service.serialization import canonical_bytes
    from fundamental_service.statement_contracts import AnnualStatementsReadRequestV1

    expected = json.loads(path.read_bytes())["response"]
    request = AnnualStatementsReadRequestV1.model_validate_json(
        json.dumps(
            {
                "contract_version": "fundamental.annual-statements.v1",
                "data_release_manifest_digest": expected[
                    "data_release_manifest_digest"
                ],
                "cutoff_at": expected["statements"]["cutoff_at"],
            }
        )
    )
    async with app.router.lifespan_context(app):
        measurements["pre_read_setup_seconds"] = time.monotonic() - setup_started
        method_started = time.monotonic()
        result = app.state.application.read_annual_statements(request)
        measurements["read_method_seconds"] = time.monotonic() - method_started
        serialization_started = time.monotonic()
        actual = canonical_bytes(result)
        measurements["payload_serialization_seconds"] = (
            time.monotonic() - serialization_started
        )
        if actual != canonical_bytes(expected):
            raise ValueError("ordinary read changed the exact published response")
        close_started = time.monotonic()
    measurements["post_read_close_seconds"] = time.monotonic() - close_started
    return actual


async def audit(path: Path) -> bytes:
    from fundamental_service.app import app
    from fundamental_service.ingestion_mapping import ValidatedOriginalV1
    from fundamental_service.sec_jurisdiction_source import original_jurisdiction_source
    from fundamental_service.serialization import canonical_bytes
    from fundamental_service.statement_releases import (
        read_statement_release,
        verify_statement_release_membership,
    )

    prepared = json.loads(path.read_bytes())
    statements = prepared["response"]["statements"]
    async with app.router.lifespan_context(app):
        application = app.state.application
        originals = application.statement_originals
        preparation = originals.read(prepared["original_preparation"]["artifact_id"])
        validations = []
        revisions = set()
        for outcome in statements["source_outcomes"]:
            validated = originals.read_validation(outcome["outcome_ref"]["artifact_id"])
            revisions.add(validated.request.runtime.declared_source_revision)
            identity = next(
                item.identity
                for item in preparation.filings
                if item.validation.artifact_id == outcome["outcome_ref"]["artifact_id"]
            )
            source = original_jurisdiction_source(
                ValidatedOriginalV1(
                    identity=identity,
                    original=validated.original,
                    integrity=validated.integrity,
                    captured_sources=validated.captured_sources,
                    primary_media_type="application/xhtml+xml",
                ),
                content=application.content_store,
                artifacts=application.artifact_store,
                source_revision=validated.request.runtime.declared_source_revision,
            )
            validations.append(
                {
                    "validation_ref": outcome["outcome_ref"],
                    "original": validated.original,
                    "integrity": validated.integrity,
                    "captured_sources": validated.captured_sources,
                    "integrity_and_complete_capture_owner_passed": True,
                    "jurisdiction_source": source,
                }
            )
        refs = {
            ref["artifact_id"]: ref
            for table in statements["tables"]
            for row in table["rows"]
            for cell in row["cells"]
            for ref in cell.get("mapping_evidence_refs", [])
            if ref["role"] == "primary-statement-scope-v1"
        }
        primary = []
        for ref in refs.values():
            raw = application.artifact_store.read(ref["artifact_id"])
            if hashlib.sha256(raw).hexdigest() != ref["content_hash"]:
                raise ValueError(
                    "primary evidence bytes differ from publication reference"
                )
            primary.append({"reference": ref, "evidence": json.loads(raw)})
        manifest = application.metadata_store.get_published_data_release_manifest(
            prepared["response"]["data_release_manifest_digest"]
        )
        candidate_raw = application.artifact_store.read(
            prepared["candidate"]["artifact_id"]
        )
        if (
            hashlib.sha256(candidate_raw).hexdigest()
            != prepared["candidate"]["content_hash"]
        ):
            raise ValueError("candidate bytes differ from actual publication reference")
        candidate = json.loads(candidate_raw)
        envelope = read_statement_release(
            manifest, artifacts=application.artifact_store
        )
        if envelope is None or canonical_bytes(envelope.statements) != canonical_bytes(
            statements
        ):
            raise ValueError("published statements differ from their source envelope")
        if len(revisions) != 1:
            raise ValueError("source audit requires one exact installed revision")
        checks = verify_statement_release_membership(
            manifest,
            envelope,
            originals=originals,
            content=application.content_store,
            snapshots=application.snapshot_repository,
            facts=application.fact_repository,
            mappings=application.metadata_store,
            artifacts=application.artifact_store,
            source_revision=next(iter(revisions)),
        )
        return canonical_bytes(
            {
                "validations": validations,
                "primary_scopes": primary,
                "manifest": manifest,
                "candidate": candidate,
                "preparation": preparation,
                "release_reproduction": {
                    "source_revision": next(iter(revisions)),
                    "checks": checks,
                },
            }
        )


async def failure_audit(path: Path) -> bytes:
    from fundamental_service.app import app
    from fundamental_service.ingestion_mapping import ValidatedOriginalV1
    from fundamental_service.operations import ServiceError
    from fundamental_service.sec_jurisdiction_source import original_jurisdiction_source
    from fundamental_service.serialization import canonical_bytes
    from fundamental_service.source_errors import SnapshotError

    inputs = json.loads(path.read_bytes())
    exported = []
    async with app.router.lifespan_context(app):
        application = app.state.application
        for identity in inputs["artifact_ids"]:
            record = application.artifact_store.get(identity)
            raw = application.artifact_store.read(identity)
            if hashlib.sha256(raw).hexdigest() != record.content_hash:
                raise ValueError("failure evidence differs from its metadata owner")
            item = {
                "artifact_id": identity,
                "record": record,
                "payload": json.loads(raw),
            }
            if identity.startswith("original-validation:"):
                validated = application.statement_originals.read_validation(identity)
                if validated.original is not None:
                    source = validated.original.source
                    if (
                        source.cik != inputs["case"]["cik"]
                        or source.accession_number != inputs["case"]["accession_number"]
                    ):
                        raise ValueError(
                            "failure evidence belongs to another required original"
                        )
                    try:
                        checked_source = original_jurisdiction_source(
                            ValidatedOriginalV1(
                                identity=validated.original.identity,
                                original=validated.original,
                                integrity=validated.integrity,
                                captured_sources=validated.captured_sources,
                                primary_media_type=validated.primary_media_type,
                            ),
                            content=application.content_store,
                            artifacts=application.artifact_store,
                            source_revision=validated.request.runtime.declared_source_revision,
                        )
                        item["integrity_owner"] = {
                            "status": "passed",
                            "source": checked_source,
                        }
                    except (ServiceError, SnapshotError) as error:
                        item["integrity_owner"] = {
                            "status": "refused",
                            "issue_code": error.code,
                        }
            exported.append(item)
    return canonical_bytes(
        {
            "case": inputs["case"],
            "artifacts": exported,
            "purpose": "Explicit failure investigation; no financial admission or publication performed.",
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("prepare", "saved-read", "cold-controls", "audit", "failure-audit"),
    )
    parser.add_argument("--metrics", type=Path)
    parser.add_argument("--execution-id", default="cold-controls")
    parser.add_argument("--input", type=Path)
    args, remaining = parser.parse_known_args()
    installed = shutil.which("fundamental-prepare-statements")
    if installed is None:
        raise ValueError("installed annual console script is absent")
    sys.path[0] = str(Path(installed).parent)
    sys.path.insert(0, "/app")
    if args.mode == "cold-controls":
        print(json.dumps(cold_controls()))
        return
    if args.mode == "audit":
        sys.stdout.buffer.write(asyncio.run(audit(args.input)))
        return
    if args.mode == "failure-audit":
        sys.stdout.buffer.write(asyncio.run(failure_audit(args.input)))
        return
    observation = Observation(deny=args.mode == "saved-read")
    observation.install(serving=True)
    try:
        if args.mode == "prepare":
            cli_args = remaining[1:] if remaining[:1] == ["--"] else remaining
            sys.argv = [installed, *cli_args]
            runpy.run_path(installed, run_name="__main__")
        else:
            sys.stdout.buffer.write(
                asyncio.run(saved_read(args.input, observation.read_measurements))
            )
    finally:
        args.metrics.write_text(
            json.dumps(observation.report(args.execution_id), indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
