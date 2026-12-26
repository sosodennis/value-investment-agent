"""Pinned issuer operating release publication and serving through shared gates."""

from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from typing import Literal

from pydantic import Field, model_validator

from .artifact_evidence import read_retained_artifact
from .contracts import (
    CanonicalFactV1,
    IdentityResolutionV1,
    SourceSnapshotV1,
    StrictModel,
)
from .data_releases import (
    DataReleaseError,
    DataReleaseTrustRootsV1,
    DataReleaseVerificationV1,
    IssuerOperatingReleaseManifestV1,
    verify_data_release_candidate,
)
from .facts import (
    CanonicalFactRepository,
    CanonicalMappingV1,
    canonical_fact_digest,
    resolve_canonical_facts,
)
from .operating_forecast import OperatingForecastV2, prepare_operating_forecast
from .original_issuer import (
    IssuerOperatingSourceV1,
    OriginalIssuerEvidenceV1,
    compose_issuer_operating_source,
)
from .release_runner import (
    DataReleaseCanaryReportV1,
    DataReleaseCanaryRunner,
    ReleaseArtifactReader,
    ReleaseMappingReader,
)
from .replay import ArtifactPublicationV1, ArtifactStore
from .serialization import canonical_bytes, sha256_digest
from .working_capital import CompositeWorkingCapitalInputV1


class IssuerOperatingReleaseBundleV1(StrictModel):
    manifest: IssuerOperatingReleaseManifestV1
    verification: DataReleaseVerificationV1
    sources: tuple[IssuerOperatingSourceV1, ...] = Field(min_length=1)
    facts: tuple[CanonicalFactV1, ...] = Field(min_length=1)
    mappings: tuple[CanonicalMappingV1, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def members_match_manifest(self) -> IssuerOperatingReleaseBundleV1:
        for identities in (
            tuple(item.snapshot_id for item in self.sources),
            tuple(item.fact_id for item in self.facts),
            tuple(item.decision_id for item in self.mappings),
        ):
            if identities != tuple(sorted(set(identities))):
                raise ValueError(
                    "issuer release members must be distinct and canonical"
                )
        if (
            {item.snapshot_id for item in self.sources}
            != {item.snapshot_id for item in self.manifest.snapshot_refs}
            or {item.fact_id for item in self.facts}
            != {
                ref.fact_id
                for source in self.manifest.snapshot_refs
                for ref in source.facts
            }
            or {item.decision_id for item in self.mappings}
            != {item.mapping_id for item in self.manifest.mapping_refs}
        ):
            raise ValueError(
                "issuer release bundle must contain exactly its declared members"
            )
        return self

    @property
    def artifact_id(self) -> str:
        return "issuer-operating-release-" + sha256_digest(self)


class ReleasedOperatingForecastV1(StrictModel):
    manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    canary: DataReleaseCanaryReportV1
    identity_resolution: IdentityResolutionV1
    source: IssuerOperatingSourceV1
    facts: tuple[CanonicalFactV1, ...] = Field(min_length=1)
    forecast: OperatingForecastV2
    working_capital_inputs: tuple[CompositeWorkingCapitalInputV1, ...] = ()

    @model_validator(mode="after")
    def release_matches_forecast(self) -> ReleasedOperatingForecastV1:
        if (
            self.manifest_digest != self.canary.candidate_manifest_digest
            or self.manifest_digest != self.forecast.data_release_manifest_digest
            or any(
                getattr(self.identity_resolution.identity, field)
                != getattr(self.source.identity, field)
                for field in ("issuer_id", "issuer_name", "reporting_basis", "currency")
            )
            or self.source.snapshot_id not in self.canary.checked_snapshot_ids
            or self.forecast.snapshot_id != self.source.snapshot_id
            or any(
                fact.issuer_id != self.source.identity.issuer_id for fact in self.facts
            )
            or self.forecast.historical_metrics.working_capital_inputs
            != self.working_capital_inputs
        ):
            raise ValueError("operating forecast must use its checked release")
        return self


class _SourceReader:
    def __init__(self, bundle: IssuerOperatingReleaseBundleV1) -> None:
        self.sources = {item.snapshot_id: item for item in bundle.sources}

    def get(self, snapshot_id: str) -> IssuerOperatingSourceV1:
        return self.sources[snapshot_id]


class _FactReader:
    def __init__(self, bundle: IssuerOperatingReleaseBundleV1) -> None:
        self.facts = {item.fact_id: item for item in bundle.facts}
        self.mappings = {item.decision_id: item for item in bundle.mappings}

    def get(self, fact_id: str) -> CanonicalFactV1:
        return self.facts[fact_id]

    def list(self) -> tuple[CanonicalFactV1, ...]:
        return tuple(self.facts[key] for key in sorted(self.facts))

    def get_mapping(self, mapping_id: str) -> CanonicalMappingV1:
        return self.mappings[mapping_id]

    def resolve(
        self,
        *,
        snapshot: SourceSnapshotV1 | IssuerOperatingSourceV1,
        valuation_timestamp: datetime,
        required_fields: tuple[str, ...],
    ) -> tuple[CanonicalFactV1, ...]:
        return resolve_canonical_facts(
            self.list(),
            snapshot=snapshot,
            valuation_timestamp=valuation_timestamp,
            required_fields=required_fields,
        )

    def publish(self, fact: CanonicalFactV1) -> None:
        raise TypeError("released bundle readers cannot publish facts")


def _compose_candidate_sources(
    manifest: IssuerOperatingReleaseManifestV1,
    artifacts: ReleaseArtifactReader,
) -> tuple[IssuerOperatingSourceV1, ...]:
    refs = tuple(
        ref
        for ref in manifest.artifact_refs
        if ref.role == "sec-original-issuer-evidence-v1"
    )
    if not refs:
        raise DataReleaseError(
            "DATA_RELEASE_SOURCE_EVIDENCE_MISSING",
            "issuer operating candidates require pinned original issuer evidence",
        )

    originals_by_identity_and_cutoff: dict[
        tuple[str, datetime], list[OriginalIssuerEvidenceV1]
    ] = {}
    for ref in refs:
        try:
            raw = read_retained_artifact(artifacts, ref)
        except DataReleaseError:
            raise
        except Exception as error:  # pragma: no cover - adapter boundary
            raise DataReleaseError(
                "DATA_RELEASE_SOURCE_EVIDENCE_UNAVAILABLE",
                f"issuer original evidence {ref.artifact_id} is unavailable",
            ) from error
        if (
            ref.media_type != "application/json"
            or sha256(raw).hexdigest() != ref.content_hash
        ):
            raise DataReleaseError(
                "DATA_RELEASE_SOURCE_EVIDENCE_MISMATCH",
                f"issuer original evidence {ref.artifact_id} differs from its reference",
            )
        try:
            original = OriginalIssuerEvidenceV1.model_validate_json(raw)
        except ValueError as error:
            raise DataReleaseError(
                "DATA_RELEASE_SOURCE_EVIDENCE_INVALID",
                f"issuer original evidence {ref.artifact_id} is invalid",
            ) from error
        if (
            raw != canonical_bytes(original)
            or ref.artifact_id
            != "sec-original-issuer-evidence-v1-" + sha256_digest(original)
            or original.status != "matched"
            or original.identity is None
        ):
            raise DataReleaseError(
                "DATA_RELEASE_SOURCE_EVIDENCE_MISMATCH",
                f"issuer original evidence {ref.artifact_id} is not a canonical matched original",
            )
        key = (sha256_digest(original.identity), original.decision_at)
        originals_by_identity_and_cutoff.setdefault(key, []).append(original)

    sources = []
    for (_, valuation_timestamp), originals in sorted(
        originals_by_identity_and_cutoff.items(), key=lambda item: item[0]
    ):
        try:
            sources.append(
                compose_issuer_operating_source(
                    tuple(originals), valuation_timestamp=valuation_timestamp
                )
            )
        except ValueError as error:
            raise DataReleaseError(
                "DATA_RELEASE_SOURCE_EVIDENCE_INVALID",
                "pinned issuer originals cannot form one operating source",
            ) from error

    selected_sources = []
    for snapshot_ref in manifest.snapshot_refs:
        matches = tuple(
            source
            for source in sources
            if source.snapshot_id == snapshot_ref.snapshot_id
        )
        if (
            len(matches) != 1
            or matches[0].manifest_digest != snapshot_ref.manifest_digest
        ):
            raise DataReleaseError(
                "DATA_RELEASE_SNAPSHOT_MISMATCH",
                "pinned issuer originals do not reproduce the declared source",
            )
        selected_sources.append(matches[0])
    if len(selected_sources) != len(sources):
        raise DataReleaseError(
            "DATA_RELEASE_SOURCE_EVIDENCE_MISMATCH",
            "pinned issuer originals include an undeclared operating source",
        )
    return tuple(sorted(selected_sources, key=lambda item: item.snapshot_id))


class IssuerOperatingReleaseService:
    """Own deployment trust roots; recheck pinned bytes and authority on every read."""

    def __init__(
        self,
        *,
        releases: ArtifactStore,
        evidence: ReleaseArtifactReader,
        trust_roots: DataReleaseTrustRootsV1,
        facts: CanonicalFactRepository | None = None,
        mappings: ReleaseMappingReader | None = None,
    ) -> None:
        self._releases = releases
        self._evidence = evidence
        self._facts = facts
        self._mappings = mappings
        self._trust_roots = DataReleaseTrustRootsV1.model_validate_json(
            canonical_bytes(trust_roots)
        )

    def publish_candidate(
        self,
        manifest: IssuerOperatingReleaseManifestV1,
        verification: DataReleaseVerificationV1,
    ) -> ArtifactPublicationV1:
        """Assemble and publish the exact members of a signed issuer candidate."""
        manifest = IssuerOperatingReleaseManifestV1.model_validate_json(
            canonical_bytes(manifest)
        )
        verification = DataReleaseVerificationV1.model_validate_json(
            canonical_bytes(verification)
        )
        verify_data_release_candidate(manifest, verification, self._trust_roots)
        if self._facts is None or self._mappings is None:
            raise DataReleaseError(
                "ISSUER_OPERATING_RELEASE_PRODUCER_UNAVAILABLE",
                "issuer operating release repositories are not configured",
            )
        sources = _compose_candidate_sources(manifest, self._evidence)
        fact_refs: dict[str, str] = {}
        for snapshot_ref in manifest.snapshot_refs:
            for fact_ref in snapshot_ref.facts:
                previous = fact_refs.setdefault(fact_ref.fact_id, fact_ref.fact_digest)
                if previous != fact_ref.fact_digest:
                    raise DataReleaseError(
                        "DATA_RELEASE_FACT_MISMATCH",
                        "issuer source references conflict for one canonical fact",
                    )

        facts = []
        for fact_id, expected_digest in sorted(fact_refs.items()):
            try:
                fact = self._facts.get(fact_id)
            except Exception as error:  # pragma: no cover - adapter boundary
                raise DataReleaseError(
                    "DATA_RELEASE_FACT_UNAVAILABLE",
                    f"issuer fact {fact_id} is unavailable",
                ) from error
            if (
                fact.fact_id != fact_id
                or canonical_fact_digest(fact) != expected_digest
            ):
                raise DataReleaseError(
                    "DATA_RELEASE_FACT_MISMATCH",
                    f"issuer fact {fact_id} differs from its candidate reference",
                )
            facts.append(fact)

        mappings = []
        for mapping_ref in manifest.mapping_refs:
            try:
                mapping = self._mappings.get_mapping(mapping_ref.mapping_id)
            except Exception as error:  # pragma: no cover - adapter boundary
                raise DataReleaseError(
                    "DATA_RELEASE_MAPPING_UNAVAILABLE",
                    f"issuer mapping {mapping_ref.mapping_id} is unavailable",
                ) from error
            if (
                mapping.decision_id != mapping_ref.mapping_id
                or sha256_digest(mapping.model_dump(mode="json"))
                != mapping_ref.mapping_digest
                or mapping.status != "approved"
            ):
                raise DataReleaseError(
                    "DATA_RELEASE_MAPPING_HASH_MISMATCH",
                    f"issuer mapping {mapping_ref.mapping_id} differs from its candidate reference",
                )
            mappings.append(mapping)

        bundle = IssuerOperatingReleaseBundleV1(
            manifest=manifest,
            verification=verification,
            sources=tuple(sorted(sources, key=lambda item: item.snapshot_id)),
            facts=tuple(facts),
            mappings=tuple(sorted(mappings, key=lambda item: item.decision_id)),
        )
        return self.publish(bundle)

    def verify(
        self, bundle: IssuerOperatingReleaseBundleV1
    ) -> DataReleaseCanaryReportV1:
        bundle = IssuerOperatingReleaseBundleV1.model_validate_json(
            canonical_bytes(bundle)
        )
        reader = _FactReader(bundle)
        return DataReleaseCanaryRunner(
            snapshot_repository=_SourceReader(bundle),
            fact_repository=reader,
            mapping_reader=reader,
            artifact_reader=self._evidence,
            trust_roots=self._trust_roots,
        ).validate(bundle.manifest, bundle.verification)

    def publish(self, bundle: IssuerOperatingReleaseBundleV1) -> ArtifactPublicationV1:
        bundle = IssuerOperatingReleaseBundleV1.model_validate_json(
            canonical_bytes(bundle)
        )
        report = self.verify(bundle)
        return self._releases.put_with_receipt(
            bundle.artifact_id,
            bundle,
            (
                bundle.manifest.manifest_digest,
                report.canary_digest,
                bundle.verification.verification_digest,
            ),
        )

    def prepare(
        self,
        *,
        artifact_id: str,
        expected_manifest_digest: str,
        snapshot_id: str,
        history_window_years: Literal[3, 4, 5] | None = None,
    ) -> ReleasedOperatingForecastV1:
        bundle = IssuerOperatingReleaseBundleV1.model_validate_json(
            self._releases.read(artifact_id)
        )
        if (
            artifact_id != bundle.artifact_id
            or bundle.manifest.manifest_digest != expected_manifest_digest
        ):
            raise DataReleaseError(
                "DATA_RELEASE_PIN_MISMATCH",
                "issuer operating reads require the exact immutable release",
            )
        canary = self.verify(bundle)
        try:
            source = _SourceReader(bundle).get(snapshot_id)
        except KeyError as error:
            raise DataReleaseError(
                "DATA_RELEASE_SNAPSHOT_NOT_IN_RELEASE",
                "requested issuer source is not a member of the pinned release",
            ) from error
        reference = next(
            item
            for item in bundle.manifest.snapshot_refs
            if item.snapshot_id == snapshot_id
        )
        members = {item.fact_id for item in reference.facts}
        facts = tuple(item for item in bundle.facts if item.fact_id in members)
        manifest = bundle.manifest
        # The release canary requires a retained SEC identity resolution.
        assert manifest.identity_resolution is not None
        forecast = prepare_operating_forecast(
            facts,
            snapshot=source,
            model_id=manifest.model_id,
            model_version=manifest.model_version,
            policy_id=manifest.policy_id,
            policy_version=manifest.policy_version,
            mapping_version=manifest.mapping_version,
            data_release_manifest_digest=manifest.manifest_digest,
            history_window_years=history_window_years,
            working_capital_inputs=tuple(
                item
                for item in manifest.working_capital_inputs
                if item.issuer_id == source.identity.issuer_id
                and item.current_assets_fact_id in members
            ),
        )
        return ReleasedOperatingForecastV1(
            manifest_digest=manifest.manifest_digest,
            canary=canary,
            identity_resolution=manifest.identity_resolution,
            source=source,
            facts=facts,
            working_capital_inputs=manifest.working_capital_inputs,
            forecast=forecast,
        )
