"""Release-bound award and quote evidence consumed by the formal composer."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from typing import Literal, Protocol

from pydantic import Field, ValidationError, model_validator

from .arelle_parser import ArelleParseReportV1, ParsedXbrlFactV1
from .artifact_evidence import read_retained_artifact
from .conditional_capital_contracts import ConditionalCapitalPolicyV1
from .data_releases import ArtifactRefV1, DataReleaseManifestV1, DataReleaseTrustRootsV1
from .equity_coverage import read_empty_award_coverage, verify_empty_award_coverage
from .contracts import CanonicalFactV1, QualityStatus, SourceRole, SourceSnapshotV1
from .equity_dilution import (
    AWARD_FACT_FIELDS,
    CommonShareQuoteV1,
    ConditionalAwardEvidenceV2,
    DilutionError,
    DilutionModel,
    EquityAwardInventoryV1,
    PerformanceStockAwardV1,
    TreasuryStockPolicyV1,
    _award_facts,
    require_eligible_common_share_quote,
)
from .facts import canonical_fact_digest
from .original_preparation import OriginalPreparation, OriginalValidationEvidenceV1
from .quote_admission import (
    EQUITY_QUOTE_SOURCE_ROLE,
    QUOTE_ADMISSION_ROLE,
    QUOTE_TERMS_ROLE,
    QuoteAdmissionV1,
    admit_quote_source,
)
from .quote_providers import QuoteSourceProviderPort, reproduce_quote_source
from .replay import ArtifactRecordV1
from .serialization import canonical_bytes, sha256_digest
from .snapshots import SnapshotError
from .source_admission import SourceUsePolicyV1
from .source_evidence import RetainedSourceV1
from .xbrl_statement_structure import XbrlFactOccurrenceV1

EQUITY_DILUTION_ARTIFACT_ROLE: Literal["equity-dilution-evidence-v1"] = (
    "equity-dilution-evidence-v1"
)
EQUITY_DILUTION_ARTIFACT_ROLE_V2: Literal["equity-dilution-evidence-v2"] = (
    "equity-dilution-evidence-v2"
)
EQUITY_DILUTION_ARTIFACT_ROLE_V3: Literal["equity-dilution-evidence-v3"] = (
    "equity-dilution-evidence-v3"
)
EQUITY_DILUTION_ARTIFACT_ROLES = frozenset(
    {
        EQUITY_DILUTION_ARTIFACT_ROLE,
        EQUITY_DILUTION_ARTIFACT_ROLE_V2,
        EQUITY_DILUTION_ARTIFACT_ROLE_V3,
    }
)


class _EquityDilutionEvidence(DilutionModel):
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    inventory: EquityAwardInventoryV1
    quote: CommonShareQuoteV1 | None
    policy: TreasuryStockPolicyV1
    empty_award_coverage_ref: ArtifactRefV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def digest(self) -> str:
        return sha256_digest(self)

    @property
    def facts(self) -> tuple[CanonicalFactV1, ...]:
        return tuple(
            fact for award in self.inventory.instruments for fact in _award_facts(award)
        )


class EquityDilutionEvidenceV1(_EquityDilutionEvidence):
    protocol: Literal["equity-dilution-evidence-v1"] = EQUITY_DILUTION_ARTIFACT_ROLE
    quote: CommonShareQuoteV1


class EquityDilutionEvidenceV2(_EquityDilutionEvidence):
    protocol: Literal["equity-dilution-evidence-v2"] = EQUITY_DILUTION_ARTIFACT_ROLE_V2

    @model_validator(mode="after")
    def quote_is_not_applicable(self) -> EquityDilutionEvidenceV2:
        if (
            self.quote is not None
            or self.inventory.instruments
            or self.empty_award_coverage_ref is None
        ):
            raise ValueError(
                "v2 dilution evidence requires an empty inventory with reviewed coverage and no quote"
            )
        return self


class EquityDilutionEvidenceV3(_EquityDilutionEvidence):
    protocol: Literal["equity-dilution-evidence-v3"] = EQUITY_DILUTION_ARTIFACT_ROLE_V3
    quote: CommonShareQuoteV1
    conditional_awards: tuple[ConditionalAwardEvidenceV2, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def conditional_awards_match_inventory(self) -> EquityDilutionEvidenceV3:
        performance_awards = {
            item.instrument_id: item
            for item in self.inventory.instruments
            if isinstance(item, PerformanceStockAwardV1)
        }
        ids = tuple(item.instrument_id for item in self.conditional_awards)
        if len(ids) != len(set(ids)):
            raise ValueError("conditional award evidence requires unique instruments")
        for conditional in self.conditional_awards:
            award = performance_awards.get(conditional.instrument_id)
            if (
                award is None
                or canonical_fact_digest(award.quantity)
                != canonical_fact_digest(conditional.quantity)
                or canonical_fact_digest(award.unrecognized_compensation)
                != canonical_fact_digest(conditional.unrecognized_compensation)
            ):
                raise ValueError(
                    "conditional award evidence must bind its exact inventory instrument"
                )
        return self


EquityDilutionEvidence = (
    EquityDilutionEvidenceV1 | EquityDilutionEvidenceV2 | EquityDilutionEvidenceV3
)


class DilutionArtifactReader(Protocol):
    def get(self, artifact_id: str) -> ArtifactRecordV1: ...

    def read(self, artifact_id: str) -> bytes: ...


def verify_dilution_fact_bindings(
    evidence: EquityDilutionEvidence,
    *,
    snapshot: SourceSnapshotV1,
    released_facts: Iterable[CanonicalFactV1],
    originals: OriginalPreparation | None = None,
) -> None:
    """Require inventory observations to be the exact reviewed release facts."""
    identity = snapshot.identity
    if (
        evidence.snapshot_manifest_digest != snapshot.manifest_digest
        or evidence.inventory.issuer_id != identity.issuer_id
        or evidence.inventory.security_id != identity.security_id
        or evidence.inventory.currency != identity.currency
        or (
            evidence.quote is not None
            and (
                evidence.quote.issuer_id != identity.issuer_id
                or evidence.quote.security_id != identity.security_id
                or evidence.quote.currency != identity.currency
            )
        )
    ):
        raise DilutionError(
            "DILUTION_SNAPSHOT_MISMATCH",
            "award evidence belongs to a different snapshot or identity",
        )
    declared = {fact.fact_id: fact for fact in released_facts}
    award_facts = tuple(
        fact for fact in declared.values() if fact.normalized_field in AWARD_FACT_FIELDS
    )
    if any(fact.instant != fact.period_end for fact in award_facts):
        raise DilutionError(
            "DILUTION_FACT_SCOPE_MISMATCH",
            "released award observations must identify their exact instant",
        )
    if any(fact.period_end > evidence.inventory.period_end for fact in award_facts):
        raise DilutionError(
            "DILUTION_INVENTORY_PERIOD_MISMATCH",
            "inventory predates a released award observation",
        )
    if {
        fact.fact_id
        for fact in award_facts
        if fact.instant == evidence.inventory.period_end
    } != {fact.fact_id for fact in evidence.facts}:
        raise DilutionError(
            "DILUTION_INVENTORY_INCOMPLETE",
            "reviewed inventory must retain every released award observation at its instant",
        )
    sources = {
        digest
        for source in snapshot.source_records
        if source.role is SourceRole.FILING
        and source.available_at <= snapshot.valuation_timestamp
        for digest in (source.content_hash, source.parser_input_hash)
        if digest is not None
    }
    for role in ("common_shares_outstanding", "other_share_classes"):
        candidates = tuple(
            fact
            for fact in declared.values()
            if fact.normalized_field == role
            and fact.issuer_id == identity.issuer_id
            and fact.security_id in {None, identity.security_id}
            and fact.source.content_hash in sources
            and fact.available_at <= snapshot.valuation_timestamp
            and fact.quality is QualityStatus.VERIFIED
            and fact.instant is not None
            and fact.context.period_type.value == "instant"
            and fact.context.entity_scope.lstrip("0") == identity.issuer_id.lstrip("0")
            and fact.context.consolidation_scope == "consolidated"
        )
        if not candidates:
            continue
        latest_instant = max(
            fact.instant for fact in candidates if fact.instant is not None
        )
        latest_candidates = tuple(
            fact for fact in candidates if fact.instant == latest_instant
        )
        latest_available = max(fact.available_at for fact in latest_candidates)
        latest = tuple(
            fact for fact in latest_candidates if fact.available_at == latest_available
        )
        if latest_instant != evidence.inventory.period_end:
            raise DilutionError(
                "DILUTION_SHARE_PERIOD_MISMATCH",
                f"{role} must use the same balance date as the reviewed award inventory",
            )
        if len({(fact.value, fact.period_end, fact.instant) for fact in latest}) != 1:
            raise DilutionError(
                "DILUTION_SHARE_PERIOD_CONFLICT",
                f"{role} has conflicting latest observations at the award inventory date",
            )
    traces = (
        evidence.inventory.coverage_evidence,
        *(
            award.condition_evidence
            for award in evidence.inventory.instruments
            if isinstance(award, PerformanceStockAwardV1)
        ),
    )
    if any(
        not trace.source_refs or not set(trace.source_refs) <= sources
        for trace in traces
    ):
        raise DilutionError(
            "DILUTION_REVIEW_SOURCE_MISMATCH",
            "inventory coverage and award conditions must cite available original sources in the snapshot",
        )
    for award in evidence.inventory.instruments:
        for index, fact in enumerate(_award_facts(award)):
            expected_role = (
                "equity_award_quantity"
                if index == 0
                else "equity_award_unrecognized_compensation"
                if fact is award.unrecognized_compensation
                else "equity_award_exercise_price"
            )
            released = declared.get(fact.fact_id)
            if (
                released is None
                or fact.quality is not QualityStatus.VERIFIED
                or fact.normalized_field != expected_role
                or fact.source.content_hash not in sources
                or canonical_fact_digest(fact) != canonical_fact_digest(released)
            ):
                raise DilutionError(
                    "DILUTION_RELEASE_FACT_MISMATCH",
                    "award evidence must bind exact reviewed source facts in the pinned release",
                )
    if isinstance(evidence, EquityDilutionEvidenceV3):
        if originals is None:
            raise DilutionError(
                "DILUTION_CONDITIONAL_AWARD_VALIDATION_UNAVAILABLE",
                "conditional awards require the retained original-validation owner",
            )
        for conditional in evidence.conditional_awards:
            source = next(
                (
                    item
                    for item in snapshot.source_records
                    if item.role is SourceRole.FILING
                    and item.content_hash == conditional.source_content_hash
                    and item.accession_number == conditional.source_accession
                ),
                None,
            )
            if (
                source is None
                or source.available_at > snapshot.valuation_timestamp
                or (source.parser_input_hash or source.content_hash)
                != conditional.parser_input_hash
            ):
                raise DilutionError(
                    "DILUTION_CONDITIONAL_AWARD_SOURCE_MISMATCH",
                    "conditional award evidence differs from its retained parser source",
                )
            try:
                validation = originals.read_validation(
                    conditional.original_validation_artifact_id
                )
            except (SnapshotError, ValueError) as error:
                raise DilutionError(
                    "DILUTION_CONDITIONAL_AWARD_VALIDATION_INVALID",
                    "conditional award parser validation is unavailable or invalid",
                ) from error
            _verify_conditional_award_parser_occurrences(conditional, validation)
            conditional.to_performance_stock_award(
                issuer_id=identity.issuer_id,
                security_id=identity.security_id,
                currency=identity.currency,
                period_end=evidence.inventory.period_end,
                valuation_cutoff=snapshot.valuation_timestamp,
            )


def _parsed_fact_matches(parsed: ParsedXbrlFactV1, fact: CanonicalFactV1) -> bool:
    if not isinstance(fact.value, Decimal) or not parsed.is_numeric:
        return False
    try:
        value = Decimal(parsed.value)
    except (InvalidOperation, ValueError):
        return False
    return (
        parsed.concept == fact.concept
        and parsed.context_id == fact.context.context_id
        and parsed.unit == fact.unit
        and parsed.period_start == fact.period_start
        and parsed.period_end == fact.period_end
        and parsed.instant == fact.instant
        and parsed.dimensions
        == tuple((item.name, item.member) for item in fact.context.dimensions)
        and parsed.scale == fact.scale
        and value == fact.value
    )


def _conditional_occurrence_id(
    report: ArelleParseReportV1, occurrence: XbrlFactOccurrenceV1
) -> str:
    return "xbrl-occurrence-v1:" + sha256_digest(
        {
            "parser_input_hash": report.source_content_hash,
            "document_hash": occurrence.document_hash,
            "document_name": occurrence.document_name,
            "element_path": occurrence.element_path,
            "fact_digest": occurrence.fact_digest,
        }
    )


def conditional_award_parser_occurrence_ids(
    evidence: ConditionalAwardEvidenceV2,
    report: ArelleParseReportV1,
) -> tuple[str, ...]:
    """Reproduce the exact XBRL locations for the facts and condition text."""
    structure = report.statement_structure
    if structure is None or report.source_content_hash != evidence.parser_input_hash:
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_PARSER_SCOPE_MISMATCH",
            "conditional award requires the exact retained parser occurrence structure",
        )
    quantity_matches = tuple(
        item for item in report.facts if _parsed_fact_matches(item, evidence.quantity)
    )
    compensation_matches = tuple(
        item
        for item in report.facts
        if _parsed_fact_matches(item, evidence.unrecognized_compensation)
    )
    condition = " ".join(evidence.condition_text.split()).casefold()
    condition_matches = tuple(
        item
        for item in report.facts
        if condition in " ".join(item.value.split()).casefold()
    )
    if not quantity_matches or not compensation_matches or not condition_matches:
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_OCCURRENCE_MISSING",
            "conditional award quantities and condition must occur in the retained parser report",
        )
    selected_digests = {
        sha256_digest(item)
        for item in (*quantity_matches, *compensation_matches, *condition_matches)
    }
    occurrences = tuple(
        item for item in structure.occurrences if item.fact_digest in selected_digests
    )
    ids = tuple(
        sorted({_conditional_occurrence_id(report, item) for item in occurrences})
    )
    if len(ids) < 3:
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_OCCURRENCE_MISSING",
            "conditional award evidence requires distinct quantity, compensation and condition occurrences",
        )
    return ids


def bind_conditional_award_parser_evidence(
    evidence: ConditionalAwardEvidenceV2,
    validation: OriginalValidationEvidenceV1,
) -> ConditionalAwardEvidenceV2:
    """Bind caller-extracted terms to one owner-validated retained original."""
    original = validation.original
    if (
        original is None
        or original.source.accession_number != evidence.source_accession
        or original.source.content_hash != evidence.source_content_hash
        or original.report.source_content_hash != evidence.parser_input_hash
    ):
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_VALIDATION_MISMATCH",
            "conditional award evidence differs from its retained original validation",
        )
    ids = conditional_award_parser_occurrence_ids(evidence, original.report)
    payload = evidence.model_dump()
    payload["original_validation_artifact_id"] = validation.artifact_id
    payload["source_occurrence_ids"] = ids
    trace = evidence.condition_evidence.model_dump()
    trace["source_ids"] = ids
    payload["condition_evidence"] = trace
    return ConditionalAwardEvidenceV2.model_validate(payload)


def produce_equity_dilution_evidence_v3(
    base: EquityDilutionEvidenceV1,
    *,
    conditional_awards: tuple[ConditionalAwardEvidenceV2, ...],
    original_validations: Mapping[str, OriginalValidationEvidenceV1],
) -> EquityDilutionEvidenceV3:
    """Bind extracted conditional terms to checked original/parser evidence."""
    if not conditional_awards:
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_EVIDENCE_MISSING",
            "versioned dilution evidence requires a conditional award source scope",
        )
    bound: list[ConditionalAwardEvidenceV2] = []
    for item in conditional_awards:
        validation = original_validations.get(item.source_accession)
        if validation is None:
            raise DilutionError(
                "DILUTION_CONDITIONAL_AWARD_VALIDATION_UNAVAILABLE",
                "conditional award source has no checked original validation",
            )
        bound.append(bind_conditional_award_parser_evidence(item, validation))
    return EquityDilutionEvidenceV3(
        snapshot_manifest_digest=base.snapshot_manifest_digest,
        inventory=base.inventory,
        quote=base.quote,
        policy=base.policy,
        conditional_awards=tuple(bound),
    )


def _verify_conditional_award_parser_occurrences(
    evidence: ConditionalAwardEvidenceV2,
    validation: OriginalValidationEvidenceV1,
) -> None:
    original = validation.original
    if (
        validation.artifact_id != evidence.original_validation_artifact_id
        or original is None
        or original.source.accession_number != evidence.source_accession
        or original.source.content_hash != evidence.source_content_hash
        or original.report.source_content_hash != evidence.parser_input_hash
    ):
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_VALIDATION_MISMATCH",
            "conditional award evidence differs from its retained original validation",
        )
    expected = conditional_award_parser_occurrence_ids(evidence, original.report)
    if expected != evidence.source_occurrence_ids:
        raise DilutionError(
            "DILUTION_CONDITIONAL_AWARD_OCCURRENCE_MISMATCH",
            "conditional award source occurrence identities differ from the retained parser report",
        )


def load_release_dilution_evidence(
    manifest: DataReleaseManifestV1,
    *,
    snapshot: SourceSnapshotV1,
    artifacts: DilutionArtifactReader,
    released_facts: Iterable[CanonicalFactV1],
    quote_providers: tuple[QuoteSourceProviderPort, ...],
    source_use_policy: SourceUsePolicyV1 | None,
    trust_roots: DataReleaseTrustRootsV1 | None = None,
    originals: OriginalPreparation | None = None,
) -> EquityDilutionEvidence | None:
    """Read immutable signed-release artifacts; never obtain external evidence."""
    released_facts = tuple(released_facts)
    matches = []
    for reference in sorted(manifest.artifact_refs, key=lambda item: item.artifact_id):
        if reference.role not in EQUITY_DILUTION_ARTIFACT_ROLES:
            continue
        raw = read_retained_artifact(artifacts, reference)
        if (
            reference.media_type != "application/json"
            or sha256(raw).hexdigest() != reference.content_hash
        ):
            raise DilutionError(
                "DILUTION_ARTIFACT_MISMATCH",
                "award artifact differs from the pinned release",
            )
        try:
            if reference.role == EQUITY_DILUTION_ARTIFACT_ROLE:
                parsed_evidence: EquityDilutionEvidence = (
                    EquityDilutionEvidenceV1.model_validate_json(raw)
                )
            elif reference.role == EQUITY_DILUTION_ARTIFACT_ROLE_V2:
                parsed_evidence = EquityDilutionEvidenceV2.model_validate_json(raw)
            else:
                parsed_evidence = EquityDilutionEvidenceV3.model_validate_json(raw)
        except ValidationError as error:
            raise DilutionError(
                "DILUTION_ARTIFACT_SCHEMA_INVALID",
                "released award artifact has an invalid versioned schema",
            ) from error
        evidence = parsed_evidence
        if evidence.protocol != reference.role:
            raise DilutionError(
                "DILUTION_ARTIFACT_PROTOCOL_MISMATCH",
                "released award artifact role differs from its schema protocol",
            )
        if canonical_bytes(evidence) != raw:
            raise DilutionError(
                "DILUTION_ARTIFACT_NONCANONICAL",
                "award evidence requires canonical serialization",
            )
        if evidence.snapshot_manifest_digest == snapshot.manifest_digest:
            matches.append(evidence)
    if not matches:
        return None
    if len(matches) != 1:
        raise DilutionError(
            "DILUTION_ARTIFACT_AMBIGUOUS",
            "release declares conflicting award evidence for the snapshot",
        )
    evidence = matches[0]
    verify_dilution_fact_bindings(
        evidence,
        snapshot=snapshot,
        released_facts=released_facts,
        originals=originals,
    )
    if not evidence.inventory.instruments:
        ref = evidence.empty_award_coverage_ref
        if ref is None or ref not in manifest.artifact_refs:
            raise DilutionError(
                "DILUTION_COVERAGE_REVIEW_MISSING",
                "empty award inventory requires a released independent source review",
            )
        review = read_empty_award_coverage(ref, artifacts=artifacts)
        coverage_source_refs = (
            review.statement.source_refs
            if hasattr(review, "statement")
            else tuple(item.source for item in review.source_scope)
            + tuple(item.source for item in review.submission_scope_sources)
        )
        if any(item not in manifest.artifact_refs for item in coverage_source_refs):
            raise DilutionError(
                "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH",
                "coverage originals must be in the signed release",
            )
        verify_empty_award_coverage(
            review,
            inventory=evidence.inventory,
            snapshot=snapshot,
            artifacts=artifacts,
            trust_roots=trust_roots,
            released_facts=tuple(released_facts),
        )
    if evidence.quote is None:
        if evidence.inventory.instruments:
            raise DilutionError(
                "DILUTION_QUOTE_ADMISSION_MISSING",
                "nonempty award inventories require a released valuation quote",
            )
    else:
        verify_release_quote(
            evidence.quote,
            manifest=manifest,
            snapshot=snapshot,
            artifacts=artifacts,
            quote_providers=quote_providers,
            source_use_policy=source_use_policy,
        )
    return evidence


def verify_release_quote(
    quote: CommonShareQuoteV1,
    *,
    manifest: DataReleaseManifestV1,
    snapshot: SourceSnapshotV1,
    artifacts: DilutionArtifactReader,
    quote_providers: tuple[QuoteSourceProviderPort, ...],
    source_use_policy: SourceUsePolicyV1 | None,
) -> None:
    """Reproduce the exact retained quote and its trusted intended-use admission."""

    quote_reference = next(
        (
            ref
            for ref in manifest.artifact_refs
            if ref.role == EQUITY_QUOTE_SOURCE_ROLE
            and ref.content_hash == quote.content_hash
        ),
        None,
    )
    if quote_reference is None:
        raise DilutionError(
            "DILUTION_QUOTE_SOURCE_UNAVAILABLE",
            "reviewed quote source bytes are unavailable",
        )
    raw_quote = read_retained_artifact(artifacts, quote_reference)
    if sha256(raw_quote).hexdigest() != quote.content_hash:
        raise DilutionError(
            "DILUTION_QUOTE_SOURCE_MISMATCH",
            "quote source bytes differ from the reviewed evidence",
        )
    reproduce_quote_source(quote, raw_quote, providers=quote_providers)
    _verify_quote_admission(
        quote,
        raw_quote,
        manifest=manifest,
        snapshot=snapshot,
        artifacts=artifacts,
        providers=quote_providers,
        policy=source_use_policy,
    )


def load_release_conditional_quote(
    manifest: DataReleaseManifestV1,
    *,
    policy: ConditionalCapitalPolicyV1,
    snapshot: SourceSnapshotV1,
    artifacts: DilutionArtifactReader,
    quote_providers: tuple[QuoteSourceProviderPort, ...],
    source_use_policy: SourceUsePolicyV1 | None,
) -> CommonShareQuoteV1:
    """Select an admitted quote without asserting a complete award inventory."""

    if any(
        ref.role in EQUITY_DILUTION_ARTIFACT_ROLES for ref in manifest.artifact_refs
    ):
        raise DilutionError(
            "CONDITIONAL_CAPITAL_INVENTORY_CONFLICT",
            "conditional hypotheses cannot also assert a complete award inventory",
        )
    quotes = tuple(
        admission.request.quote
        for admission in _release_quote_admissions(manifest, artifacts)
        if admission.request.valuation_at == snapshot.valuation_timestamp
        and admission.request.intended_use == "valuation_preparation"
        and (
            admission.request.quote.issuer_id,
            admission.request.quote.security_id,
            admission.request.quote.currency,
        )
        == (
            snapshot.identity.issuer_id,
            snapshot.identity.security_id,
            snapshot.identity.currency,
        )
    )
    if len(quotes) != 1:
        raise DilutionError(
            "DILUTION_QUOTE_ADMISSION_MISSING"
            if not quotes
            else "DILUTION_QUOTE_ADMISSION_AMBIGUOUS",
            "conditional capital requires one admitted quote for its exact security and valuation",
        )
    quote = quotes[0]
    require_eligible_common_share_quote(
        quote,
        issuer_id=policy.issuer_id,
        security_id=policy.security_id,
        currency=policy.currency,
        period_end=policy.period_end,
        valuation_timestamp=snapshot.valuation_timestamp,
        max_quote_age_seconds=policy.max_quote_age_seconds,
    )
    verify_release_quote(
        quote,
        manifest=manifest,
        snapshot=snapshot,
        artifacts=artifacts,
        quote_providers=quote_providers,
        source_use_policy=source_use_policy,
    )
    return quote


def _release_quote_admissions(
    manifest: DataReleaseManifestV1, artifacts: DilutionArtifactReader
) -> tuple[QuoteAdmissionV1, ...]:
    admissions = []
    for ref in sorted(manifest.artifact_refs, key=lambda item: item.artifact_id):
        if ref.role != QUOTE_ADMISSION_ROLE:
            continue
        raw = read_retained_artifact(artifacts, ref)
        if (
            ref.media_type != "application/json"
            or sha256(raw).hexdigest() != ref.content_hash
        ):
            raise DilutionError(
                "DILUTION_QUOTE_ADMISSION_ARTIFACT_MISMATCH",
                "quote admission differs from the pinned release",
            )
        admission = QuoteAdmissionV1.model_validate_json(raw)
        if canonical_bytes(admission) != raw:
            raise DilutionError(
                "DILUTION_QUOTE_ADMISSION_NONCANONICAL",
                "quote admission requires canonical serialization",
            )
        admissions.append(admission)
    return tuple(admissions)


def _verify_quote_admission(
    quote: CommonShareQuoteV1,
    raw_quote: bytes,
    *,
    manifest: DataReleaseManifestV1,
    snapshot: SourceSnapshotV1,
    artifacts: DilutionArtifactReader,
    providers: tuple[QuoteSourceProviderPort, ...],
    policy: SourceUsePolicyV1 | None,
) -> None:
    if policy is None:
        raise DilutionError(
            "DILUTION_QUOTE_USE_POLICY_UNAVAILABLE",
            "quote use requires a configured trusted source policy",
        )
    admissions = []
    for admission in _release_quote_admissions(manifest, artifacts):
        if admission.request.quote == quote:
            admissions.append(admission)
    if not admissions:
        raise DilutionError(
            "DILUTION_QUOTE_ADMISSION_MISSING",
            "release requires a source-use admission for its exact quote",
        )
    scoped = tuple(
        admission
        for admission in admissions
        if admission.request.valuation_at == snapshot.valuation_timestamp
        and admission.request.intended_use == "valuation_preparation"
    )
    if not scoped:
        raise DilutionError(
            "DILUTION_QUOTE_ADMISSION_SCOPE_MISMATCH",
            "quote admission must cover this valuation and intended use",
        )
    if len(scoped) != 1:
        raise DilutionError(
            "DILUTION_QUOTE_ADMISSION_AMBIGUOUS",
            "release repeats source-use admissions for the same quote and valuation",
        )
    admission = scoped[0]
    terms = []
    for item in admission.request.terms_artifacts:
        refs = sorted(
            (
                ref
                for ref in manifest.artifact_refs
                if ref.role == QUOTE_TERMS_ROLE
                and ref.content_hash == item.content_sha256
            ),
            key=lambda ref: ref.artifact_id,
        )
        if not refs:
            raise DilutionError(
                "DILUTION_QUOTE_TERMS_MISSING",
                "quote permission terms are absent from the pinned release",
            )
        raw_terms = read_retained_artifact(artifacts, refs[0])
        if sha256(raw_terms).hexdigest() != item.content_sha256:
            raise DilutionError(
                "DILUTION_QUOTE_TERMS_MISMATCH",
                "quote permission terms differ from the pinned release",
            )
        terms.append(
            RetainedSourceV1(
                source_id=item.source_id,
                uri=item.uri,
                source_version=item.source_version,
                terms_reference=item.terms_reference,
                captured_at=item.captured_at,
                content=raw_terms,
            )
        )
    admit_quote_source(
        quote,
        raw_quote,
        providers=providers,
        terms=tuple(terms),
        policy=policy,
        valuation_at=snapshot.valuation_timestamp,
        expected=admission,
    )
    if admission.status != "admitted":
        raise DilutionError(
            "DILUTION_QUOTE_ADMISSION_REFUSED",
            "quote source permission was refused: " + ",".join(admission.issue_codes),
        )
