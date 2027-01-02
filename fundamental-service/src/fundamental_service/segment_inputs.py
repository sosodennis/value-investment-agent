"""Reviewed segment mappings over admitted originals; no acquisition or valuation."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal, InvalidOperation
from importlib.resources import files
from typing import Literal, TypedDict

from lxml import etree
from pydantic import AwareDatetime

from .parser_output_contracts import ParsedXbrlFactV1
from .data_releases import ArtifactRefV1, ReleaseModel
from .original_preparation import OriginalValidationEvidenceV1
from .sec_classification_source import (
    SEC_CLASSIFICATION_PROFILE,
    SEC_CLASSIFICATION_SOURCE,
    SecSubmissionClassificationProvider,
)
from .sec_source import SEC_TERMS
from .segment_contracts import (
    Digest,
    SegmentBindingV1,
    SegmentCitationV1,
    SegmentClaimV1,
    SegmentComparisonV1,
    SegmentDefinitionV1,
    SegmentFactBaseV1,
    SegmentFactV1,
    SegmentIndustryV1,
    SegmentInputBundleV1,
    SegmentMissingKpiV1,
    SegmentPeriodV1,
    SegmentPolicyV1,
    SegmentReportedFactV1,
    SegmentSetV1,
    SegmentSourceV1,
    SegmentUnavailableFactV1,
)
from .serialization import sha256_digest
from .snapshots import ContentAddressedStore
from .source_errors import SnapshotError
from .capabilities.source.api import RetainedSourceV1
from .xbrl_precision import numeric_duplicate_issue


class _ClaimContext(TypedDict):
    period_ids: tuple[str, ...]
    evidence_cutoff_at: datetime
    authored_at: datetime
    author: str
    limitation: str


class SegmentRegisteredFactV1(SegmentFactBaseV1):
    concept: str
    namespace_uri: str
    context_id: str
    unit: str
    dimensions: tuple[tuple[str, str], ...]
    scale: int


class SegmentRegisteredOriginalV1(ReleaseModel):
    issuer_id: str
    accession_number: str
    primary_sha256: Digest
    disclosure_role: Literal["selected_disclosure", "separate_original"]
    facts: tuple[SegmentRegisteredFactV1, ...]
    citations: tuple[SegmentCitationV1, ...]
    absence_terms: tuple[str, ...]


class SegmentIssuerProfileV1(ReleaseModel):
    issuer_id: str
    selected_accession: str
    source_accessions: tuple[str, ...]
    periods: tuple[SegmentPeriodV1, ...]
    definitions: tuple[SegmentDefinitionV1, ...]
    segment_sets: tuple[SegmentSetV1, ...]


class SegmentMappingProfileV1(ReleaseModel):
    protocol: Literal["segment-reviewed-source-mapping-v1"]
    authored_at: AwareDatetime
    author: str
    source_use: str
    issuers: tuple[SegmentIssuerProfileV1, ...]
    sources: tuple[SegmentRegisteredOriginalV1, ...]


def segment_mapping_profile() -> SegmentMappingProfileV1:
    return SegmentMappingProfileV1.model_validate_json(
        files("fundamental_service")
        .joinpath("resources/segment-input-registry-v1.json")
        .read_bytes()
    )


def segment_executable_digest() -> str:
    root = files("fundamental_service")
    return sha256_digest(
        {
            name: hashlib.sha256(root.joinpath(name).read_bytes()).hexdigest()
            for name in (
                "segment_contracts.py",
                "segment_analysis.py",
                "segment_inputs.py",
                "segment_publications.py",
                "historical_metric_arithmetic.py",
                "numerical_policy.py",
                "xbrl_precision.py",
                "sec_classification_source.py",
            )
        }
    )


def map_segment_fact(
    declared: SegmentRegisteredFactV1,
    period: SegmentPeriodV1,
    candidates: tuple[ParsedXbrlFactV1, ...],
    issuer_id: str,
) -> SegmentFactV1:
    fields = declared.model_dump(include=set(SegmentFactBaseV1.model_fields))
    matches = [
        fact
        for fact in candidates
        if (
            fact.concept == declared.concept
            and fact.namespace_uri == declared.namespace_uri
            and fact.context_id == declared.context_id
            and fact.period_start == period.start
            and fact.period_end == period.end
            and fact.instant is None
            and fact.entity_identifier == issuer_id
            and fact.unit == declared.unit
            and fact.dimensions == declared.dimensions
            and fact.scale == declared.scale
            and fact.is_numeric
        )
    ]
    reason = "disclosed_fact_not_parsed"
    if matches:
        try:
            observations = tuple(
                (
                    Decimal(fact.value),
                    int(fact.decimals or "0")
                    if fact.decimals not in {None, "INF"}
                    else None,
                )
                for fact in matches
            )
            reason = numeric_duplicate_issue(observations) or ""
            if any(not value.is_finite() for value, _ in observations):
                reason = "numeric_fact_invalid"
        except (ValueError, InvalidOperation):
            reason = "numeric_fact_invalid"
        if not reason:
            selected = max(
                matches,
                key=lambda fact: (
                    fact.decimals == "INF",
                    int(fact.decimals or "0")
                    if fact.decimals not in {None, "INF"}
                    else -999999,
                ),
            )
            return SegmentReportedFactV1.model_validate(
                {
                    **fields,
                    "value": Decimal(selected.value),
                    "unit": selected.unit,
                    "fact": selected,
                }
            )
    return SegmentUnavailableFactV1.model_validate(
        {
            **fields,
            "status": "source_failure",
            "reason_code": reason,
        }
    )


def _original_bytes(
    content: ContentAddressedStore,
    evidence: OriginalValidationEvidenceV1,
    uri: str,
    check_deadline: Callable[[], object],
) -> tuple[bytes, AwareDatetime]:
    records = [record for record in evidence.captured_sources if record.uri == uri]
    if len(records) != 1 or records[0].received_size > 64 * 1024 * 1024:
        raise SnapshotError(
            "SEGMENT_SOURCE_RECEIPT_INVALID",
            "segment source receipt is missing or exceeds its bound",
        )
    record = records[0]
    check_deadline()
    raw = content.get(record.content_hash, media_type=record.media_type)
    if (
        len(raw) != record.received_size
        or hashlib.sha256(raw).hexdigest() != record.content_hash
    ):
        raise SnapshotError(
            "SEGMENT_SOURCE_INTEGRITY_INVALID",
            "segment original differs from its retained response",
        )
    check_deadline()
    return raw, record.captured_at


def _industry(
    evidence: OriginalValidationEvidenceV1,
    content: ContentAddressedStore,
    binding: SegmentBindingV1,
    check_deadline: Callable[[], object],
) -> SegmentIndustryV1:
    accession = evidence.request.filing.accession_number
    uri = f"https://www.sec.gov/Archives/edgar/data/{int(binding.scope.issuer_id)}/{accession.replace('-', '')}/{accession}.txt"
    raw, captured_at = _original_bytes(content, evidence, uri, check_deadline)
    observation = SecSubmissionClassificationProvider().reproduce_classification(
        sources=(
            RetainedSourceV1(
                source_id=SEC_CLASSIFICATION_SOURCE,
                source_version=SEC_CLASSIFICATION_PROFILE,
                uri=uri,
                terms_reference=SEC_TERMS,
                content=raw,
                captured_at=captured_at,
            ),
        )
    )
    codes = [item for item in observation.attributes if item.role == "industry_code"]
    if (
        observation.issuer_id != binding.scope.issuer_id
        or observation.accession_number != accession
        or observation.available_at > binding.cutoff_at
        or len(codes) != 1
    ):
        raise SnapshotError(
            "SEGMENT_CLASSIFICATION_INVALID",
            "SEC classification does not match the segment issuer and cutoff",
        )
    code = codes[0]
    return SegmentIndustryV1(
        code=code.value,
        source_value=code.source_value,
        source_url=uri,
        source_sha256=code.source_sha256,
        locator=code.locator,
        available_at=observation.available_at,
        captured_at=observation.captured_at,
    )


def _claims(
    profile: SegmentMappingProfileV1,
    issuer: SegmentIssuerProfileV1,
    binding: SegmentBindingV1,
    registered: SegmentRegisteredOriginalV1,
) -> tuple[SegmentClaimV1, ...]:
    periods = tuple(period.period_id for period in issuer.periods)
    citations = registered.citations
    revenue = tuple(
        fact.witness_id for fact in registered.facts if fact.metric == "revenue"
    )
    apple = issuer.issuer_id == "0000320193"
    disclosed = citations[1] if apple else citations[2]
    risk = citations[4]
    texts = (
        (
            "Services as a disclosed sales contributor",
            "Apple identifies advertising and the App Store in its explanation of Services sales. The product/service mix measure helps read this exposure; it does not establish retention or ARR.",
        )
        if apple
        else (
            "Cloud exposure uses distinct reporting scopes",
            "Intelligent Cloud is a reportable segment. Server products and cloud services is a product category containing more than Azure. Management's consumption-growth explanation cannot be reverse-engineered into standalone Azure revenue, retention or unit economics.",
        )
    )
    common: _ClaimContext = dict(
        period_ids=periods,
        evidence_cutoff_at=binding.cutoff_at,
        authored_at=profile.authored_at,
        author=profile.author,
        limitation="Retrospective description of these reviewed filings, not a causal estimate, forecast or investment recommendation.",
    )
    return (
        SegmentClaimV1(
            claim_id="issuer-driver",
            kind="reported_explanation",
            title="Issuer-reported business driver",
            text=disclosed.summary,
            evidence_ids=(disclosed.citation_id,),
            **common,
        ),
        SegmentClaimV1(
            claim_id="issuer-risk",
            kind="risk_disclosure",
            title="Issuer-disclosed operating risk",
            text=risk.summary,
            evidence_ids=(risk.citation_id,),
            **common,
        ),
        SegmentClaimV1(
            claim_id="scope-judgment",
            kind="research_judgment",
            title=texts[0],
            text=texts[1],
            evidence_ids=(citations[0].citation_id, disclosed.citation_id, *revenue),
            **common,
        ),
        SegmentClaimV1(
            claim_id="risk-judgment",
            kind="research_judgment",
            title="Limits when reading the business driver",
            text=(
                "Regional operating performance and product/service revenue use different scopes. Corporate R&D and other corporate expenses remain necessary when reading consolidated profitability. International operating risks are disclosed, but their future financial effect is not quantified here."
                if apple
                else "Cloud-related operations depend on the datacenter resources named in the risk disclosure. The supplied figures do not measure future capacity constraints or the financial impact of a shortage."
            ),
            evidence_ids=(risk.citation_id, citations[3 if apple else 0].citation_id),
            **common,
        ),
    )


def segment_inputs(
    binding: SegmentBindingV1,
    originals: tuple[tuple[ArtifactRefV1, OriginalValidationEvidenceV1], ...],
    *,
    content: ContentAddressedStore,
    check_deadline: Callable[[], object],
    executable_digest: str,
) -> SegmentInputBundleV1:
    profile = segment_mapping_profile()
    issuer = next(
        (item for item in profile.issuers if item.issuer_id == binding.scope.issuer_id),
        None,
    )
    if issuer is None or binding.scope.currency != "USD":
        raise SnapshotError(
            "SEGMENT_COVERAGE_UNSUPPORTED",
            "segment issuer or currency is outside reviewed coverage",
        )
    admitted = {
        evidence.request.filing.accession_number: (ref, evidence)
        for ref, evidence in originals
    }
    if set(admitted) != set(issuer.source_accessions):
        raise SnapshotError(
            "SEGMENT_REQUIRED_ORIGINAL_MISSING",
            "the complete fixed original identity set is required",
        )
    sources = []
    facts: list[SegmentFactV1] = []
    citations: list[SegmentCitationV1] = []
    texts = []
    concept_names: list[str] = []
    selected_evidence = None
    selected_registration = None
    periods = {period.period_id: period for period in issuer.periods}
    for accession in issuer.source_accessions:
        check_deadline()
        ref, evidence = admitted[accession]
        original = evidence.original
        declared = next(
            item for item in profile.sources if item.accession_number == accession
        )
        if (
            original is None
            or evidence.issue_codes
            or evidence.request.cik != binding.scope.issuer_id
            or evidence.request.valuation_timestamp != binding.cutoff_at
            or original.source.content_hash != declared.primary_sha256
            or original.source.available_at > binding.cutoff_at
        ):
            raise SnapshotError(
                "SEGMENT_SOURCE_ADMISSION_INVALID",
                "segment source admission differs from the reviewed original",
            )
        source = original.source
        raw, captured_at = _original_bytes(
            content, evidence, source.uri, check_deadline
        )
        doc = etree.fromstring(
            raw,
            etree.XMLParser(
                resolve_entities=False,
                no_network=True,
                load_dtd=False,
                recover=True,
                huge_tree=True,
            ),
        )
        for citation in declared.citations:
            nodes = doc.xpath(
                citation.locator,
                namespaces={"ix": "http://www.xbrl.org/2013/inlineXBRL"},
            )
            if len(nodes) != 1:
                raise SnapshotError(
                    "SEGMENT_CITATION_INVALID",
                    "reviewed original citation locator is missing or ambiguous",
                )
            text = " ".join(" ".join(nodes[0].itertext()).split())
            if hashlib.sha256(text.encode()).hexdigest() != citation.source_text_sha256:
                raise SnapshotError(
                    "SEGMENT_CITATION_INVALID",
                    "reviewed original citation text differs",
                )
        texts.append(" ".join(" ".join(doc.itertext()).split()))
        concept_names.extend(fact.concept.lower() for fact in original.report.facts)
        sources.append(
            SegmentSourceV1(
                source_id=declared.primary_sha256,
                issuer_id=binding.scope.issuer_id,
                accession_number=accession,
                primary_sha256=source.content_hash,
                parser_input_sha256=source.parser_input_hash,
                source_url=source.uri,
                filed_at=source.filed_at,
                available_at=source.available_at,
                captured_at=captured_at,
                parser_version=original.report.parser_version,
                taxonomy_version=original.report.taxonomy_version,
                source_revision=evidence.request.runtime.declared_source_revision,
                original_ref=ref,
                disclosure_role=declared.disclosure_role,
            )
        )
        facts.extend(
            map_segment_fact(
                item,
                periods[item.period_id],
                original.report.facts,
                binding.scope.issuer_id,
            )
            for item in declared.facts
        )
        citations.extend(declared.citations)
        if accession == issuer.selected_accession:
            selected_evidence, selected_registration = evidence, declared
    if selected_evidence is None or selected_registration is None:
        raise SnapshotError(
            "SEGMENT_REQUIRED_ORIGINAL_MISSING",
            "selected segment disclosure is missing",
        )
    source_ids = tuple(source.source_id for source in sources)
    missing = []
    kpi_reviews: tuple[
        tuple[
            Literal["net_revenue_retention", "arr", "unit_economics"],
            tuple[str, ...],
            tuple[str, ...],
        ],
        ...,
    ] = (
        ("net_revenue_retention", ("net revenue retention",), ("netrevenueretention",)),
        (
            "arr",
            ("annual recurring revenue", "ARR"),
            ("annualrecurringrevenue", ":arr"),
        ),
        (
            "unit_economics",
            ("unit economics", "customer lifetime value"),
            ("uniteconomics", "customerlifetimevalue"),
        ),
    )
    for metric_id, terms, names in kpi_reviews:
        detected = any(
            re.search("(?<![A-Za-z])" + re.escape(term) + "(?![A-Za-z])", text, re.I)
            for term in terms
            for text in texts
        ) or any(name in concept for name in names for concept in concept_names)
        missing.append(
            SegmentMissingKpiV1(
                metric_id=metric_id,
                status="unsupported" if detected else "missing",
                reason_code="disclosure_detected_mapping_required"
                if detected
                else "not_separately_disclosed_in_reviewed_originals",
                source_ids=source_ids,
                period_ids=tuple(periods),
                reviewed_terms=terms,
                explanation="This bounded review covers these exact originals and the named measures. It makes no issuer-wide absence claim and supplies no proxy or zero value.",
            )
        )
    changes = (
        ()
        if issuer.issuer_id == "0000320193"
        else (
            SegmentComparisonV1(
                comparison_id="m365-consumer-basic-definition-change",
                earlier_period_id=issuer.periods[0].period_id,
                later_period_id=issuer.periods[-1].period_id,
                earlier_definition_version="before-basic-subscriber-expansion",
                later_definition_version="fy2024-basic-inclusive-subscriber-definition",
                status="incomparable",
                reason_code="definition_changed",
                explanation="Microsoft explicitly expanded the Consumer subscriber metric to include Basic. This profile does not join subscriber figures across that definition change.",
                citation_ids=(selected_registration.citations[3].citation_id,),
            ),
        )
    )
    return SegmentInputBundleV1(
        binding=binding,
        policy=SegmentPolicyV1(
            mapping_digest=sha256_digest(profile), executable_digest=executable_digest
        ),
        periods=issuer.periods,
        sources=tuple(sources),
        definitions=issuer.definitions,
        segment_sets=issuer.segment_sets,
        facts=tuple(facts),
        citations=tuple(citations),
        industry=_industry(selected_evidence, content, binding, check_deadline),
        disclosure_changes=changes,
        claims=_claims(profile, issuer, binding, selected_registration),
        missing_kpis=tuple(missing),
    )
