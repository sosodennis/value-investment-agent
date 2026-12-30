"""Independent source review for an explicitly empty equity award inventory."""

from __future__ import annotations

import inspect
import re
import unicodedata
from datetime import date, datetime, time, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Literal, cast
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from lxml import etree, html
from pydantic import AwareDatetime, Field, model_validator

from .artifact_evidence import EvidenceArtifactReader, read_retained_artifact
from .command_artifacts import EvidenceArtifactStore
from .contracts import (
    CanonicalFactV1,
    PeriodType,
    QualityStatus,
    SecHistoryIntegrityEvidenceV1,
    SecIntegrityEvidenceV1,
    SecLegacyDocumentLocatorV1,
    SecSubmissionDocumentLocator,
    SecSubmissionDocumentLocatorV1,
    SourceRecordV1,
    SourceRole,
    SourceSnapshotV1,
    StrictModel,
    TraceV1,
)
from .data_releases import ArtifactRefV1, DataReleaseTrustRootsV1
from .equity_dilution import (
    AWARD_FACT_FIELDS,
    DilutionError,
    EquityAwardInventoryV1,
)
from .facts import canonical_fact_digest
from .sec_legacy_document import (
    LegacyVisibleDocumentV1,
    SecLegacyDocumentError,
    extract_legacy_document_body,
    locate_legacy_submission_documents,
    locate_named_submission_documents,
    project_legacy_submission_documents,
)
from .serialization import canonical_bytes, sha256_digest
from .snapshots import ContentAddressedStore, SnapshotError

EMPTY_AWARD_COVERAGE_ROLE: Literal["reviewed-empty-equity-award-coverage-v1"] = (
    "reviewed-empty-equity-award-coverage-v1"
)
AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE: Literal[
    "automatic-empty-equity-award-coverage-v1"
] = "automatic-empty-equity-award-coverage-v1"
EMPTY_AWARD_COVERAGE_ROLES = frozenset(
    (EMPTY_AWARD_COVERAGE_ROLE, AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE)
)
AUTOMATIC_EMPTY_AWARD_COVERAGE_POLICY: Literal["source-bound-empty-award-scope-v1"] = (
    "source-bound-empty-award-scope-v1"
)
AUTOMATIC_EMPTY_AWARD_EVALUATOR: Literal["fundamental-empty-award-evaluator-v1"] = (
    "fundamental-empty-award-evaluator-v1"
)
AutomaticAwardClass = Literal[
    "stock_options",
    "restricted_stock",
    "restricted_stock_units",
    "performance_stock_awards",
]
AUTOMATIC_EMPTY_AWARD_CLASSES: tuple[AutomaticAwardClass, ...] = (
    "stock_options",
    "restricted_stock",
    "restricted_stock_units",
    "performance_stock_awards",
)
_SECTIONS = frozenset(
    {
        "capitalization",
        "equity_compensation",
        "award_terms",
        "subsequent_events",
        "exhibit_inventory",
    }
)
SHARE_CLAIM_CATEGORIES = tuple(
    sorted(
        {
            "common_shares_outstanding",
            "convertible_instruments",
            "equity_awards",
            "other_share_claims",
            "other_share_classes",
            "rights",
            "warrants",
        }
    )
)
ShareClaimCategory = Literal[
    "common_shares_outstanding",
    "convertible_instruments",
    "equity_awards",
    "other_share_claims",
    "other_share_classes",
    "rights",
    "warrants",
]
_SHARE_CLAIM_ABSENCE_PATTERNS = {
    "convertible_instruments": re.compile(
        r"\bno\s+convertible\s+instruments\s+(?:were\s+)?outstanding\b",
        re.IGNORECASE,
    ),
    "equity_awards": re.compile(
        r"\bno\s+(?:outstanding\s+)?equity\s+awards\s+"
        r"(?:were\s+)?outstanding\b",
        re.IGNORECASE,
    ),
    "other_share_claims": re.compile(
        r"\bno\s+other\s+share\s+claims\s+(?:were\s+)?outstanding\b",
        re.IGNORECASE,
    ),
    "other_share_classes": re.compile(
        r"\bno\s+shares\s+of\s+any\s+other\s+class\s+of\s+capital\s+stock\s+"
        r"(?:were\s+)?outstanding\b",
        re.IGNORECASE,
    ),
    "rights": re.compile(
        r"\bno\s+subscription\s+rights\s+(?:were\s+)?outstanding\b",
        re.IGNORECASE,
    ),
    "warrants": re.compile(
        r"\bno\s+warrants\s+(?:were\s+)?outstanding\b", re.IGNORECASE
    ),
}
_BALANCE_SHEET_SINGLE_COMMON_CLASS_RULE = (
    "issuer-wide-balance-sheet-single-common-class-v1"
)
_BALANCE_SHEET_HEADER = re.compile(
    r"\b(?P<condensed>condensed\s+)?balance\s+sheets?\b", re.IGNORECASE
)
_BALANCE_SHEET_EQUITY_SECTION = re.compile(
    r"\bshareholders['’]\s+equity\b(?P<section>.*?)"
    r"\btotal\s+shareholders['’]\s+equity\b",
    re.IGNORECASE,
)
_BALANCE_SHEET_COMMON_STOCK_ROW = re.compile(
    r"\bcommon\s+stock\b[^.]{0,320}"
    r"\b(?:shares?\s+issued|issued\s+shares?|shares?\s+outstanding)\b",
    re.IGNORECASE,
)
_BALANCE_SHEET_OTHER_CLASS = re.compile(
    r"\bpreferred\s+(?:stock|shares?)\b|"
    r"\bclass\s+[a-z0-9]+\s+(?:common|preferred)\s+stock\b|"
    r"\bseries\s+[a-z0-9]+\s+preferred\s+stock\b",
    re.IGNORECASE,
)
_COMPARATIVE_WARRANT_ABSENCE = re.compile(
    r"as\s+of\s+([a-z]+\s+\d{1,2},\s+\d{4}),\s+and\s+"
    r"([a-z]+\s+\d{1,2},\s+\d{4}),\s+"
    r"the\s+company\s+had\s+no\s+outstanding\s+warrants\s+or\s+options\.",
    re.IGNORECASE,
)
_COMPARATIVE_EQUITY_AWARD_TABLE = re.compile(
    r"\bemployee\s+stock\s+options?\s+outstanding\s+as\s+of\s+"
    r"(?P<month>[a-z]+)\s+(?P<day>\d{1,2})\s*:\s*"
    r"(?P<first_year>\d{4})\s+(?P<second_year>\d{4})\s*"
    r"options?\s+outstanding\s+"
    r"(?P<first_value>—|–|-|0(?:\.0+)?)\s+"
    r"(?P<second_value>—|–|-|0(?:\.0+)?|[0-9,]+)",
    re.IGNORECASE,
)
_COMPARATIVE_EQUITY_AWARD_ROLLFORWARD_ROW = re.compile(
    r"\b(?:options?\s+)?(?:outstanding|exercisable)\s+at\s+"
    r"(?P<month>[a-z]+)\s+(?P<day>\d{1,2}),\s*(?P<year>\d{4})\s+"
    r"(?P<value>—|–|-|0(?:\.0+)?|[0-9,]+)",
    re.IGNORECASE,
)
_POTENTIALLY_DILUTIVE_SECURITY_ABSENCE = re.compile(
    r"\bthere\s+were\s+no\s+stock\s+options\s+or\s+other\s+potentially\s+"
    r"dilutive\s+securities\s+outstanding\b",
    re.IGNORECASE,
)
_POTENTIALLY_DILUTIVE_SECURITY_CATEGORIES = frozenset(
    {
        "convertible_instruments",
        "equity_awards",
        "other_share_claims",
        "rights",
        "warrants",
    }
)
_SHARE_CLAIM_FACT_FIELDS = {
    "common_shares_outstanding": frozenset({"common_shares_outstanding"}),
    "convertible_instruments": frozenset({"convertible_instruments"}),
    "equity_awards": frozenset(AWARD_FACT_FIELDS),
    "other_share_claims": frozenset({"dilutive_instruments", "other_share_claims"}),
    "other_share_classes": frozenset(
        {
            "other_share_classes",
            "preferred_claims",
            "preferred_shares_outstanding",
        }
    ),
    "rights": frozenset({"subscription_rights", "rights_to_acquire_shares"}),
    "warrants": frozenset({"warrants_outstanding"}),
}
_UNSUPPORTED_PRESENT_SHARE_CLAIMS = frozenset(
    {
        "convertible_instruments",
        "other_share_claims",
        "other_share_classes",
        "rights",
        "warrants",
    }
)
_SHARE_CLAIM_POSITIVE_PATTERNS = {
    "convertible_instruments": re.compile(
        r"\b(?:convertible|exchangeable)\s+(?:notes?|debt|debentures?|securities)\b"
        r"[^.;]{0,160}\b(?:outstanding|issued|exercisable|convertible)\b",
        re.IGNORECASE,
    ),
    "equity_awards": re.compile(
        r"\b(?:equity\s+awards?|stock\s+options?|restricted\s+stock(?:\s+units?)?|"
        r"performance\s+stock(?:\s+units?|\s+awards?)?)\b"
        r"[^.;]{0,160}\b(?:outstanding|unvested|exercisable|vested)\b",
        re.IGNORECASE,
    ),
    "other_share_claims": re.compile(
        r"\b(?:dilutive\s+securities|potentially\s+dilutive\s+shares|"
        r"contingently\s+issuable\s+shares)\b",
        re.IGNORECASE,
    ),
    "other_share_classes": re.compile(
        r"\b(?:preferred\s+(?:shares?|stock)|class\s+[a-z0-9]+\s+"
        r"(?:common|preferred)\s+stock)\b[^.;]{0,160}\b(?:outstanding|issued)\b",
        re.IGNORECASE,
    ),
    "rights": re.compile(
        r"\b(?:subscription\s+rights?|rights?\s+to\s+acquire\s+(?:common\s+)?shares?|"
        r"share\s+purchase\s+rights?)\b",
        re.IGNORECASE,
    ),
    "warrants": re.compile(
        r"\bwarrants?\b[^.;]{0,160}\b(?:outstanding|issued|exercisable)\b",
        re.IGNORECASE,
    ),
}
_NARROW_HOLDER_SCOPE = re.compile(
    r"\b(?:executive\s+officers?|directors?|employees?|participants?|"
    r"named\s+executives?|management|plan\s+participants?)\b",
    re.IGNORECASE,
)
_ZERO_PREFERRED_SHARE_ROW = re.compile(
    r"\bpreferred stock, no par value, [0-9,]+ shares authorized: "
    # Inline tags can split the word "none" in the visible disclosure.
    r"no\s*ne outstanding\s+—\s+—(?=\s|$)",
    re.IGNORECASE,
)


def visible_disclosure_text(raw: bytes) -> str:
    """Versioned locator transform. It does not interpret financial disclosure."""
    document = html.fromstring(raw)
    for node in tuple(document.iter()):
        if isinstance(node.tag, str) and node.tag.rsplit("}", 1)[-1].rsplit(":", 1)[
            -1
        ].lower() in {"script", "style", "hidden"}:
            if node.tail:
                node.tail = " " + node.tail
            node.drop_tree()
    return " ".join(" ".join(document.itertext()).split())


def _legacy_submission_projection(
    raw: bytes,
    *,
    issuer_id: str,
    accession_number: str,
    form: str,
    filing_date: date,
    uri: str,
    locators: tuple[SecSubmissionDocumentLocator, ...],
) -> tuple[str, tuple[LegacyVisibleDocumentV1, ...]]:
    try:
        reproduced: tuple[SecSubmissionDocumentLocator, ...]
        if locators and isinstance(locators[0], SecSubmissionDocumentLocatorV1):
            reproduced = locate_named_submission_documents(
                raw,
                cik=issuer_id,
                accession_number=accession_number,
                filing_form=form,
                filing_date=filing_date,
                source_uri=uri,
                primary_document=locators[0].document_filename,
            )
        elif locators and isinstance(locators[0], SecLegacyDocumentLocatorV1):
            reproduced = locate_legacy_submission_documents(
                raw,
                cik=issuer_id,
                accession_number=accession_number,
                filing_form=form,
                filing_date=filing_date,
                source_uri=uri,
            )
        else:
            raise SecLegacyDocumentError("SEC document locator protocol is unsupported")
        if reproduced != locators:
            raise SecLegacyDocumentError(
                "legacy document locators differ from the complete original"
            )
        documents = project_legacy_submission_documents(raw, reproduced)
        return " ".join(item.text for item in documents), documents
    except SecLegacyDocumentError as error:
        raise DilutionError(
            "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
            "a retained legacy SEC submission cannot be reproduced under its accession-bound document locators",
        ) from error


def _bind_legacy_disclosure_locations(
    evidence: tuple[AutomaticAwardCoverageEvidenceV1, ...],
    *,
    documents_by_source: dict[str, tuple[LegacyVisibleDocumentV1, ...]],
) -> tuple[AutomaticAwardCoverageEvidenceV1, ...]:
    if not documents_by_source:
        return evidence
    bound: list[AutomaticAwardCoverageEvidenceV1] = []
    for rule in evidence:
        disclosures: list[CoverageDisclosureV1] = []
        for disclosure in rule.disclosures:
            documents = documents_by_source.get(disclosure.source.content_hash)
            if documents is None:
                disclosures.append(disclosure)
                continue
            matches = tuple(
                item
                for item in documents
                if item.joined_start <= disclosure.start
                and disclosure.end <= item.joined_end
            )
            if len(matches) != 1:
                raise DilutionError(
                    "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNRESOLVED",
                    "a legacy award disclosure does not fit exactly one accession-bound document body",
                )
            document = matches[0]
            start = disclosure.start - document.joined_start
            end = disclosure.end - document.joined_start
            passage = document.text[start:end]
            disclosures.append(
                disclosure.model_copy(
                    update={
                        "locator_version": "sec-legacy-visible-text-v1",
                        "start": start,
                        "end": end,
                        "passage_sha256": sha256(passage.encode()).hexdigest(),
                        "original_location": (
                            f"SEC sequence {document.locator.sequence} "
                            f"{document.locator.document_type} "
                            f"({document.locator.description}): "
                            f"{disclosure.original_location}"
                        ),
                        "legacy_document_locator": document.locator,
                    }
                )
            )
        bound.append(rule.model_copy(update={"disclosures": tuple(disclosures)}))
    return tuple(bound)


def require_no_hidden_award_disclosures(raw: bytes) -> None:
    """Refuse automatic absence when hidden source text discusses award scope."""
    try:
        document = html.fromstring(raw)
    except (etree.ParserError, ValueError, TypeError, UnicodeError) as error:
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_INVALID",
            "a retained SEC original cannot be inspected for hidden award disclosures",
        ) from error
    award_term = re.compile(
        r"\b(?:stock options?|equity awards?|restricted stock(?: units?)?|"
        r"performance stock awards?|share-based compensation|stock-based payment agreements?)\b",
        re.IGNORECASE,
    )
    if award_term.search(" ".join(document.itertext())) and any(
        isinstance(node.tag, str)
        and (
            node.tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1].lower() == "style"
            or (
                node.tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1].lower() == "link"
                and "stylesheet" in node.get("rel", "").casefold().split()
            )
        )
        for node in document.iter()
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_HIDDEN_DISCLOSURE_UNSUPPORTED",
            "automatic empty-award coverage cannot resolve stylesheet visibility",
        )
    for node in document.iter():
        if not isinstance(node.tag, str):
            continue
        tag = node.tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1].lower()
        style = re.sub(r"\s+", "", node.get("style", "")).casefold()
        hidden = (
            tag in {"hidden", "script", "style"}
            or "hidden" in node.attrib
            or "display:none" in style
            or "visibility:hidden" in style
            or node.get("aria-hidden", "").casefold() == "true"
        )
        if hidden and award_term.search(" ".join(node.itertext())):
            raise DilutionError(
                "DILUTION_COVERAGE_HIDDEN_DISCLOSURE_UNSUPPORTED",
                "automatic empty-award coverage cannot interpret hidden award disclosure text",
            )


class CoverageDisclosureV1(StrictModel):
    source: ArtifactRefV1
    section: Literal[
        "capitalization",
        "equity_compensation",
        "award_terms",
        "subsequent_events",
        "exhibit_inventory",
    ]
    locator_version: Literal[
        "original-visible-text-v1", "sec-legacy-visible-text-v1"
    ] = "original-visible-text-v1"
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    passage_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_location: str = Field(min_length=1)
    legacy_document_locator: SecSubmissionDocumentLocator | None = None

    @model_validator(mode="after")
    def bounded_passage(self) -> CoverageDisclosureV1:
        if not 0 < self.end - self.start <= 64000:
            raise ValueError("coverage passage must have a bounded positive length")
        if self.locator_version == "sec-legacy-visible-text-v1":
            if (
                self.legacy_document_locator is None
                or self.source.media_type != "text/plain"
                or self.source.content_hash
                != self.legacy_document_locator.source_submission_sha256
            ):
                raise ValueError(
                    "legacy SEC passages require the exact submission document locator"
                )
        elif self.legacy_document_locator is not None:
            raise ValueError(
                "HTML disclosure passages cannot carry legacy document locators"
            )
        return self


class ShareClaimFactRefV1(StrictModel):
    fact_id: str = Field(min_length=1)
    fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class ShareClaimCategoryCoverageV1(StrictModel):
    category: ShareClaimCategory
    disposition: Literal["enumerated", "explicit_absence", "unresolved"]
    rule_id: str | None = None
    disclosures: tuple[CoverageDisclosureV1, ...] = ()
    fact_refs: tuple[ShareClaimFactRefV1, ...] = ()
    instrument_refs: tuple[ArtifactRefV1, ...] = ()

    @model_validator(mode="after")
    def category_has_evidence_for_its_disposition(
        self,
    ) -> ShareClaimCategoryCoverageV1:
        if self.disposition == "explicit_absence":
            expected_rule_id = f"issuer-wide-no-{self.category}-at-measurement-date-v1"
            accepted_rule_ids = {expected_rule_id}
            if self.category == "other_share_classes":
                accepted_rule_ids.add(_BALANCE_SHEET_SINGLE_COMMON_CLASS_RULE)
            if (
                self.rule_id not in accepted_rule_ids
                or not self.disclosures
                or self.fact_refs
                or self.instrument_refs
            ):
                raise ValueError(
                    "explicit absence requires its category rule and an absence witness passage"
                )
        elif self.disposition == "enumerated":
            if self.rule_id is not None or not (self.fact_refs or self.instrument_refs):
                raise ValueError(
                    "enumerated categories require fact or instrument evidence"
                )
        elif self.rule_id is not None:
            raise ValueError("unresolved categories cannot claim an absence rule")
        if self.fact_refs != tuple(
            sorted(self.fact_refs, key=lambda item: item.fact_id)
        ):
            raise ValueError("share-claim fact references must be unique and ordered")
        if len({item.fact_id for item in self.fact_refs}) != len(self.fact_refs):
            raise ValueError("share-claim fact references must be unique and ordered")
        if self.instrument_refs != tuple(
            sorted(self.instrument_refs, key=lambda item: item.artifact_id)
        ) or len({item.artifact_id for item in self.instrument_refs}) != len(
            self.instrument_refs
        ):
            raise ValueError(
                "share-claim instrument references must be unique and ordered"
            )
        return self


class AwardSubmissionScopeSourceV1(StrictModel):
    source: ArtifactRefV1
    source_id: Literal["sec-submissions", "sec-submissions-history"]
    uri: str = Field(min_length=1)
    captured_at: AwareDatetime

    @model_validator(mode="after")
    def source_is_retained_submission_metadata(self) -> AwardSubmissionScopeSourceV1:
        if (
            self.source.role != "empty-award-submission-scope-v1"
            or self.source.media_type != "application/json"
            or not self.uri.startswith("https://data.sec.gov/submissions/")
        ):
            raise ValueError("award source selection requires retained SEC submissions")
        return self


class IssuerWideShareClaimsCoverageV1(StrictModel):
    """Bind every share-claim category to one issuer, security and share instant."""

    protocol: Literal["issuer-wide-share-claims-coverage-v1"] = (
        "issuer-wide-share-claims-coverage-v1"
    )
    issuer_id: str = Field(pattern=r"^[0-9]{10}$")
    security_id: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    coverage_scope: Literal["issuer-wide-all-holders"] = "issuer-wide-all-holders"
    measurement_date: date
    valuation_timestamp: AwareDatetime
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    common_shares_fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1)
    submission_scope_sources: tuple[AwardSubmissionScopeSourceV1, ...] = Field(
        min_length=1
    )
    categories: tuple[ShareClaimCategoryCoverageV1, ...]

    @model_validator(mode="after")
    def coverage_has_exact_source_and_category_scope(
        self,
    ) -> IssuerWideShareClaimsCoverageV1:
        if self.measurement_date > self.valuation_timestamp.date():
            raise ValueError("share-claims measurement date follows valuation cutoff")
        if self.source_refs != tuple(
            sorted(self.source_refs, key=lambda item: item.artifact_id)
        ) or len({item.artifact_id for item in self.source_refs}) != len(
            self.source_refs
        ):
            raise ValueError(
                "share-claims source references must be unique and ordered"
            )
        if len({item.content_hash for item in self.source_refs}) != len(
            self.source_refs
        ):
            raise ValueError("share-claims source content must be unique")
        if self.submission_scope_sources != tuple(
            sorted(
                self.submission_scope_sources,
                key=lambda item: (
                    item.source_id,
                    item.uri,
                    item.source.content_hash,
                ),
            )
        ):
            raise ValueError("share-claims submission sources must be uniquely ordered")
        if len(
            {
                (item.source_id, item.uri, item.source.content_hash)
                for item in self.submission_scope_sources
            }
        ) != len(self.submission_scope_sources):
            raise ValueError("share-claims submission sources must be uniquely ordered")
        categories = tuple(item.category for item in self.categories)
        if categories != SHARE_CLAIM_CATEGORIES:
            raise ValueError(
                "issuer-wide coverage requires every share-claims category exactly once"
            )
        share_count = self.categories[0]
        if (
            share_count.category != "common_shares_outstanding"
            or share_count.disposition != "enumerated"
            or not any(
                item.fact_digest == self.common_shares_fact_digest
                for item in share_count.fact_refs
            )
        ):
            raise ValueError(
                "issuer-wide coverage must bind the exact common-share observation"
            )
        declared_sources = {item.artifact_id: item for item in self.source_refs}
        if any(
            declared_sources.get(disclosure.source.artifact_id) != disclosure.source
            for category in self.categories
            for disclosure in category.disclosures
        ):
            raise ValueError("share-claims disclosures must cite declared originals")
        return self

    @property
    def coverage_status(self) -> Literal["complete", "partial"]:
        return (
            "complete"
            if all(item.disposition != "unresolved" for item in self.categories)
            else "partial"
        )

    @property
    def unsupported_present_categories(self) -> tuple[str, ...]:
        return tuple(
            item.category
            for item in self.categories
            if item.disposition == "enumerated"
            and item.category in _UNSUPPORTED_PRESENT_SHARE_CLAIMS
        )


def _measurement_date_tokens(value: date) -> tuple[str, ...]:
    month = value.strftime("%B")
    abbreviated_month = value.strftime("%b")
    return (
        value.isoformat(),
        f"{month} {value.day}, {value.year}",
        f"{month} {value.day:02d}, {value.year}",
        f"{abbreviated_month} {value.day}, {value.year}",
    )


def _absence_passage_matches(
    category: str, text: str, *, measurement_date: date
) -> bool:
    if category == "other_share_classes" and _balance_sheet_has_only_common_class(
        text, measurement_date=measurement_date
    ):
        return True
    if category == "convertible_instruments" and _no_debt_and_preferred_absence(
        text, measurement_date=measurement_date
    ):
        return True
    pattern = _SHARE_CLAIM_ABSENCE_PATTERNS.get(category)
    if pattern is None:
        return False
    date_patterns = tuple(
        re.compile(rf"\b(?:as\s+of|on|at)\s+{re.escape(token)}\b", re.IGNORECASE)
        for token in _measurement_date_tokens(measurement_date)
    )
    period_end_patterns = tuple(
        re.compile(
            rf"\b(?:during|for)\b.{{0,48}}\b(?:months?|quarters?)\s+ended\s+{re.escape(token)}\b",
            re.IGNORECASE,
        )
        for token in _measurement_date_tokens(measurement_date)
    )
    sentences = re.split(r"(?<=[.!?])\s+|;\s+", text)
    for sentence in sentences:
        if _NARROW_HOLDER_SCOPE.search(sentence):
            continue
        if pattern.search(sentence) and any(
            date_pattern.search(sentence) for date_pattern in date_patterns
        ):
            return True
        if (
            category in _POTENTIALLY_DILUTIVE_SECURITY_CATEGORIES
            and _POTENTIALLY_DILUTIVE_SECURITY_ABSENCE.search(sentence)
            and any(
                date_pattern.search(sentence) for date_pattern in period_end_patterns
            )
        ):
            return True
        if category == "warrants":
            comparative = _COMPARATIVE_WARRANT_ABSENCE.fullmatch(sentence.strip())
            if comparative and any(
                " ".join(source_date.split()).casefold() == token.casefold()
                for source_date in comparative.groups()
                for token in _measurement_date_tokens(measurement_date)
            ):
                return True
    return False


def _no_debt_and_preferred_absence(text: str, *, measurement_date: date) -> bool:
    date_tokens = tuple(
        re.compile(rf"\b{re.escape(token)}\b", re.IGNORECASE)
        for token in _measurement_date_tokens(measurement_date)
    )
    dated_debt_absence = re.compile(
        r"\b(?:the\s+)?company\s+had\s+no\s+debt\s+outstanding\b|"
        r"\bthere\s+was\s+no\s+debt\s+outstanding\b",
        re.IGNORECASE,
    )
    preferred_absence = re.compile(
        r"\bno\s+preferred\s+shares?\s+outstanding\b",
        re.IGNORECASE,
    )
    period_end = re.compile(
        r"\b(?:during|for)\b.{0,48}\b(?:months?|quarters?)\s+ended\b",
        re.IGNORECASE,
    )
    debt_witness = False
    preferred_witness = False
    for sentence in re.split(r"(?<=[.!?])\s+|;\s+", text):
        if _NARROW_HOLDER_SCOPE.search(sentence):
            continue
        if (
            dated_debt_absence.search(sentence)
            and not period_end.search(sentence)
            and any(token.search(sentence) for token in date_tokens)
        ):
            debt_witness = True
        if preferred_absence.search(sentence) and any(
            token.search(sentence) for token in date_tokens
        ):
            preferred_witness = True
    return debt_witness and preferred_witness


def _balance_sheet_has_only_common_class(text: str, *, measurement_date: date) -> bool:
    month_day = f"{measurement_date.strftime('%B')} {measurement_date.day}"
    if _BALANCE_SHEET_HEADER.search(text) is None:
        return False

    for header in _BALANCE_SHEET_HEADER.finditer(text):
        if header.group("condensed") is not None:
            continue
        equity = _BALANCE_SHEET_EQUITY_SECTION.search(text, header.end())
        if equity is None:
            continue
        header_and_equity = text[header.start() : equity.start()]
        if month_day.casefold() not in header_and_equity.casefold():
            continue
        if str(measurement_date.year) not in header_and_equity:
            continue
        section = equity.group("section")
        if _BALANCE_SHEET_OTHER_CLASS.search(section):
            continue
        if not _BALANCE_SHEET_COMMON_STOCK_ROW.search(section):
            continue
        return True
    return False


def _has_conflicting_claim_disclosure(
    category: str,
    text: str,
    *,
    measurement_date: date,
) -> bool:
    positive_pattern = _SHARE_CLAIM_POSITIVE_PATTERNS.get(category)
    if positive_pattern is None:
        return False
    if category == "other_share_classes":
        text = _ZERO_PREFERRED_SHARE_ROW.sub(" ", text)
    for sentence in re.split(r"(?<=[.!?])\s+|;\s+", text):
        if not positive_pattern.search(sentence):
            continue
        if category == "equity_awards" and _comparative_option_table_has_zero(
            sentence, measurement_date=measurement_date
        ):
            continue
        if category == "other_share_classes" and _dated_preferred_absence(
            sentence, measurement_date=measurement_date
        ):
            continue
        if (
            category == "equity_awards"
            and re.search(r"\beffect\s+of\s+dilution\b", sentence, re.IGNORECASE)
            and re.search(
                r"\bweighted\s+average\s+shares?\s+outstanding\b",
                sentence,
                re.IGNORECASE,
            )
        ):
            continue
        referenced_years = {
            int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", sentence)
        }
        if referenced_years and measurement_date.year not in referenced_years:
            continue
        if not _absence_passage_matches(
            category, sentence, measurement_date=measurement_date
        ):
            return True
    return False


def _comparative_option_table_has_zero(
    sentence: str, *, measurement_date: date
) -> bool:
    normalized_sentence = sentence.replace("\u200b", " ").replace("\ufeff", " ")
    match = _COMPARATIVE_EQUITY_AWARD_TABLE.search(normalized_sentence)
    if match is None:
        return _comparative_option_rollforward_has_zero(
            normalized_sentence, measurement_date=measurement_date
        )
    if not _comparative_table_date_matches(match, measurement_date=measurement_date):
        return False
    year_values = (
        (int(match.group("first_year")), match.group("first_value")),
        (int(match.group("second_year")), match.group("second_value")),
    )
    current_values = tuple(
        value for year, value in year_values if year == measurement_date.year
    )
    if len(current_values) != 1:
        return False
    return _award_count_is_zero(current_values[0])


def _comparative_option_rollforward_has_zero(
    sentence: str, *, measurement_date: date
) -> bool:
    rows = tuple(
        match
        for match in _COMPARATIVE_EQUITY_AWARD_ROLLFORWARD_ROW.finditer(sentence)
        if int(match.group("year")) == measurement_date.year
        and _comparative_table_date_matches(match, measurement_date=measurement_date)
    )
    return bool(rows) and all(
        _award_count_is_zero(match.group("value")) for match in rows
    )


def _comparative_table_date_matches(
    match: re.Match[str], *, measurement_date: date
) -> bool:
    return (
        match.group("month").casefold() == measurement_date.strftime("%B").casefold()
        and int(match.group("day")) == measurement_date.day
    )


def _award_count_is_zero(value: str) -> bool:
    return value in {"—", "–", "-"} or re.fullmatch(r"0(?:\.0+)?", value) is not None


def _dated_preferred_absence(sentence: str, *, measurement_date: date) -> bool:
    absence = re.compile(
        r"\bno\s+preferred\s+shares?\s+outstanding\b",
        re.IGNORECASE,
    )
    match = absence.search(sentence)
    if match is None:
        return False
    remainder = sentence[: match.start()] + sentence[match.end() :]
    if _SHARE_CLAIM_POSITIVE_PATTERNS["other_share_classes"].search(remainder):
        return False
    return any(
        re.search(
            rf"\b(?:as\s+of|on|at)\s+{re.escape(token)}\b",
            sentence,
            re.IGNORECASE,
        )
        for token in _measurement_date_tokens(measurement_date)
    )


def _require_no_hidden_share_claim_disclosures(raw: bytes) -> None:
    try:
        document = html.fromstring(raw)
    except (etree.ParserError, ValueError, TypeError, UnicodeError) as error:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SOURCE_INVALID",
            "a retained original cannot be inspected for hidden share claims",
        ) from error
    claim_term = re.compile(
        r"\b(?:common shares?|preferred shares?|equity awards?|stock options?|"
        r"convertible instruments?|convertible debt|warrants?|subscription rights?|"
        r"share claims?)\b",
        re.IGNORECASE,
    )
    for node in document.iter():
        if not isinstance(node.tag, str):
            continue
        tag = node.tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1].lower()
        style = re.sub(r"\s+", "", node.get("style", "")).casefold()
        hidden = (
            tag in {"hidden", "script", "style"}
            or "hidden" in node.attrib
            or "display:none" in style
            or "visibility:hidden" in style
            or node.get("aria-hidden", "").casefold() == "true"
        )
        if hidden and claim_term.search(" ".join(node.itertext())):
            raise DilutionError(
                "DILUTION_SHARE_CLAIMS_HIDDEN_DISCLOSURE_UNSUPPORTED",
                "share-claims absence cannot ignore hidden source disclosures",
            )


def _verify_share_claim_submission_scope(
    coverage: IssuerWideShareClaimsCoverageV1,
    *,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
) -> None:
    from .sec_submissions import SecRecentFilingsV1, SecSubmissionsV1

    records = _submission_scope_records(snapshot)
    if any(
        record.available_at > coverage.valuation_timestamp
        or record.captured_at > coverage.valuation_timestamp
        for record in records
    ):
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_AFTER_CUTOFF",
            "SEC submission indexes must have been available and captured by the valuation cutoff",
        )
    expected_scope = {
        (item.source_id, item.content_hash, item.uri, item.captured_at)
        for item in records
    }
    actual_scope = {
        (
            item.source_id,
            item.source.content_hash,
            item.uri,
            item.captured_at,
        )
        for item in coverage.submission_scope_sources
    }
    if actual_scope != expected_scope:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_SCOPE_MISMATCH",
            "share-claims coverage must retain every SEC submission index and history shard",
        )

    raw_by_hash = {
        source.source.content_hash: read_retained_artifact(artifacts, source.source)
        for source in coverage.submission_scope_sources
    }
    if any(
        sha256(raw_by_hash[source.source.content_hash]).hexdigest()
        != source.source.content_hash
        for source in coverage.submission_scope_sources
    ):
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_HASH_MISMATCH",
            "SEC submission bytes differ from their retained source identities",
        )

    submissions_source = next(
        (
            item
            for item in coverage.submission_scope_sources
            if item.source_id == "sec-submissions"
        ),
        None,
    )
    if submissions_source is None:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_SCOPE_MISSING",
            "share-claims coverage requires the issuer's current SEC submission index",
        )
    submissions = SecSubmissionsV1.model_validate_json(
        raw_by_hash[submissions_source.source.content_hash]
    )
    if (str(submissions.cik).lstrip("0") or "0") != (
        coverage.issuer_id.lstrip("0") or "0"
    ):
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_ISSUER_MISMATCH",
            "SEC submission indexes belong to a different issuer",
        )

    history_sources = tuple(
        item
        for item in coverage.submission_scope_sources
        if item.source_id == "sec-submissions-history"
    )
    history_by_name = {
        urlsplit(item.uri).path.rsplit("/", 1)[-1]: item for item in history_sources
    }
    history_references = submissions.filings.files or ()
    expected_history_names = tuple(sorted(item.name for item in history_references))
    if tuple(sorted(history_by_name)) != expected_history_names:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_HISTORY_SHARDS_INCOMPLETE",
            "share-claims coverage must retain every SEC submission history shard",
        )

    source_rows: list[SecRecentFilingsV1] = [submissions.filings.recent]
    for history_reference in history_references:
        source = history_by_name[history_reference.name]
        rows = SecRecentFilingsV1.model_validate_json(
            raw_by_hash[source.source.content_hash]
        )
        rows.require_aligned_columns()
        try:
            filing_dates = tuple(date.fromisoformat(item) for item in rows.filingDate)
        except ValueError as error:
            raise DilutionError(
                "DILUTION_SHARE_CLAIMS_HISTORY_INVALID",
                "SEC history filing dates are invalid",
            ) from error
        if (
            len(rows.accessionNumber) != history_reference.filingCount
            or len(set(rows.accessionNumber)) != history_reference.filingCount
            or not filing_dates
            or min(filing_dates) != history_reference.filingFrom
            or max(filing_dates) != history_reference.filingTo
        ):
            raise DilutionError(
                "DILUTION_SHARE_CLAIMS_HISTORY_INVALID",
                "retained SEC history rows differ from the official shard index",
            )
        source_rows.append(rows)

    expected_accessions: set[str] = set()
    for rows in source_rows:
        rows.require_aligned_columns()
        for index, filed_on_text in enumerate(rows.filingDate):
            try:
                filed_on = date.fromisoformat(filed_on_text)
            except ValueError as error:
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_SUBMISSIONS_INVALID",
                    "SEC submission filing dates are invalid",
                ) from error
            if (
                not coverage.measurement_date
                <= filed_on
                <= coverage.valuation_timestamp.date()
            ):
                continue
            if filed_on == coverage.valuation_timestamp.date():
                accepted_at_text = rows.acceptanceDateTime[index]
                if accepted_at_text is not None:
                    try:
                        accepted_at = datetime.fromisoformat(
                            accepted_at_text.replace("Z", "+00:00")
                        )
                    except ValueError as error:
                        raise DilutionError(
                            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_INVALID",
                            "SEC submission acceptance timestamps are invalid",
                        ) from error
                    if accepted_at.tzinfo is None or accepted_at.utcoffset() is None:
                        raise DilutionError(
                            "DILUTION_SHARE_CLAIMS_SUBMISSIONS_INVALID",
                            "SEC submission acceptance timestamps require a timezone",
                        )
                    if accepted_at > coverage.valuation_timestamp:
                        continue
            expected_accessions.add(rows.accessionNumber[index])

    retained_accessions = {
        record.accession_number
        for record in snapshot.source_records
        if record.role is SourceRole.FILING
        and record.available_at <= coverage.valuation_timestamp
        and record.accession_number is not None
    }
    if not expected_accessions <= retained_accessions:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_FILINGS_INCOMPLETE",
            "retained snapshot omits an SEC filing published between the share date and valuation cutoff",
        )


def verify_issuer_wide_share_claims_coverage(
    coverage: IssuerWideShareClaimsCoverageV1,
    *,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
    released_facts: tuple[CanonicalFactV1, ...],
) -> None:
    """Replay category witnesses against retained originals and exact share facts."""
    if (
        coverage.snapshot_manifest_digest != snapshot.manifest_digest
        or coverage.issuer_id != snapshot.identity.issuer_id
        or coverage.security_id != snapshot.identity.security_id
        or coverage.currency != snapshot.identity.currency
        or coverage.valuation_timestamp != snapshot.valuation_timestamp
        or coverage.measurement_date > snapshot.valuation_timestamp.date()
        or coverage.coverage_scope != "issuer-wide-all-holders"
    ):
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SCOPE_MISMATCH",
            "share-claims coverage must bind the selected snapshot, identity, cutoff and all-holder scope",
        )

    _verify_share_claim_submission_scope(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
    )

    filing_records = tuple(
        record
        for record in snapshot.source_records
        if record.role is SourceRole.FILING
        and record.available_at <= snapshot.valuation_timestamp
    )
    expected_hashes = {record.content_hash for record in filing_records}
    declared_refs = {item.content_hash: item for item in coverage.source_refs}
    if set(declared_refs) != expected_hashes:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_SOURCE_SCOPE_MISMATCH",
            "share-claims coverage must retain every filing original available in the snapshot",
        )
    records_by_hash = {record.content_hash: record for record in filing_records}
    text_by_hash: dict[str, str] = {}
    for source_hash, reference in declared_refs.items():
        record = records_by_hash[source_hash]
        archive_segments = urlsplit(record.uri).path.strip("/").split("/")
        accession_path = (
            str(int(coverage.issuer_id)),
            record.accession_number.replace("-", "")
            if record.accession_number is not None
            else "",
        )
        if (
            reference.role
            not in {
                "issuer-wide-share-claims-source-v1",
                "empty-award-original-v1",
            }
            or reference.media_type not in {"text/html", "text/plain"}
            or record.media_type != reference.media_type
            or record.accession_number is None
            or record.source_id not in {"sec-filing", "sec-equity-award-coverage-v3"}
            or not record.uri.startswith("https://www.sec.gov/Archives/edgar/data/")
            or not any(
                tuple(archive_segments[index : index + 2]) == accession_path
                for index in range(max(0, len(archive_segments) - 1))
            )
        ):
            raise DilutionError(
                "DILUTION_SHARE_CLAIMS_SOURCE_SCOPE_MISMATCH",
                "share-claims coverage sources must be retained SEC filing originals",
            )
        raw = read_retained_artifact(artifacts, reference)
        if sha256(raw).hexdigest() != source_hash:
            raise DilutionError(
                "DILUTION_SHARE_CLAIMS_SOURCE_HASH_MISMATCH",
                "retained share-claims original differs from its source identity",
            )
        _require_no_hidden_share_claim_disclosures(raw)
        text_by_hash[source_hash] = visible_disclosure_text(raw)

    common_category = coverage.categories[0]
    common_fact_refs = {
        item.fact_id: item.fact_digest for item in common_category.fact_refs
    }
    common_facts = tuple(
        fact
        for fact in released_facts
        if fact.fact_id in common_fact_refs
        and fact.normalized_field == "common_shares_outstanding"
    )
    if len(common_facts) != 1:
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_COMMON_SHARE_FACT_MISSING",
            "coverage must bind exactly one released common-share observation",
        )
    share_fact = common_facts[0]
    if (
        canonical_fact_digest(share_fact) != common_fact_refs.get(share_fact.fact_id)
        or canonical_fact_digest(share_fact) != coverage.common_shares_fact_digest
        or share_fact.quality is not QualityStatus.VERIFIED
        or share_fact.issuer_id != coverage.issuer_id
        or share_fact.security_id not in {None, coverage.security_id}
        or share_fact.unit != "xbrli:shares"
        or share_fact.instant != coverage.measurement_date
        or share_fact.period_end != coverage.measurement_date
        or share_fact.period_start is not None
        or share_fact.context.period_type is not PeriodType.INSTANT
        or share_fact.context.instant != coverage.measurement_date
        or share_fact.context.entity_scope.lstrip("0") != coverage.issuer_id.lstrip("0")
        or share_fact.context.consolidation_scope != "consolidated"
        or share_fact.context.dimensions
        or share_fact.source.content_hash not in expected_hashes
        or share_fact.available_at > coverage.valuation_timestamp
    ):
        raise DilutionError(
            "DILUTION_SHARE_CLAIMS_COMMON_SHARE_FACT_MISMATCH",
            "coverage must bind the verified common-share fact at its exact measurement instant",
        )

    facts_by_field: dict[str, list[CanonicalFactV1]] = {}
    for fact in released_facts:
        if (
            fact.instant == coverage.measurement_date
            and fact.available_at <= coverage.valuation_timestamp
        ):
            facts_by_field.setdefault(fact.normalized_field, []).append(fact)
    for category in coverage.categories:
        for disclosure in category.disclosures:
            declared_reference = declared_refs.get(disclosure.source.content_hash)
            if declared_reference != disclosure.source:
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_SOURCE_SCOPE_MISMATCH",
                    "share-claims passage cites an original outside the complete filing scope",
                )
            text = text_by_hash[disclosure.source.content_hash]
            passage = text[disclosure.start : disclosure.end]
            if (
                disclosure.end > len(text)
                or sha256(passage.encode()).hexdigest() != disclosure.passage_sha256
            ):
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_PASSAGE_MISMATCH",
                    "share-claims witness differs from its retained original passage",
                )
            if (
                category.disposition == "explicit_absence"
                and not _absence_passage_matches(
                    category.category,
                    passage,
                    measurement_date=coverage.measurement_date,
                )
            ):
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_ABSENCE_WITNESS_INVALID",
                    f"explicit absence witness for {category.category} is not present at the selected instant",
                )
        if category.disposition == "explicit_absence":
            if any(
                _has_conflicting_claim_disclosure(
                    category.category,
                    source_text,
                    measurement_date=coverage.measurement_date,
                )
                for source_text in text_by_hash.values()
            ):
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_SOURCE_CONFLICT",
                    f"retained originals contain a present-claim disclosure for {category.category}",
                )
        if category.disposition == "explicit_absence":
            fields = _SHARE_CLAIM_FACT_FIELDS.get(category.category, frozenset())
            if any(
                fact.value != 0
                for field in fields
                for fact in facts_by_field.get(field, ())
            ):
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_ABSENCE_CONFLICT",
                    f"released facts contradict the {category.category} absence witness",
                )
        elif category.disposition == "enumerated":
            if category.instrument_refs:
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_INSTRUMENT_UNSUPPORTED",
                    f"enumerated {category.category} instrument artifacts have no calculation owner",
                )
            fields = _SHARE_CLAIM_FACT_FIELDS.get(category.category, frozenset())
            if not fields:
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_CATEGORY_UNSUPPORTED",
                    f"enumerated {category.category} facts have no registered owner fields",
                )
            for fact_ref in category.fact_refs:
                candidates = tuple(
                    fact for fact in released_facts if fact.fact_id == fact_ref.fact_id
                )
                if len(candidates) != 1:
                    raise DilutionError(
                        "DILUTION_SHARE_CLAIMS_INVENTORY_FACT_MISSING",
                        f"enumerated {category.category} fact is absent or duplicated in the release",
                    )
                fact = candidates[0]
                if (
                    canonical_fact_digest(fact) != fact_ref.fact_digest
                    or fact.normalized_field not in fields
                    or fact.quality is not QualityStatus.VERIFIED
                    or fact.issuer_id != coverage.issuer_id
                    or fact.security_id not in {None, coverage.security_id}
                    or fact.instant != coverage.measurement_date
                    or fact.period_end != coverage.measurement_date
                    or fact.period_start is not None
                    or fact.context.period_type is not PeriodType.INSTANT
                    or fact.context.instant != coverage.measurement_date
                    or fact.source.content_hash not in expected_hashes
                    or fact.available_at > coverage.valuation_timestamp
                ):
                    raise DilutionError(
                        "DILUTION_SHARE_CLAIMS_INVENTORY_FACT_MISMATCH",
                        f"enumerated {category.category} fact differs from its issuer, security, period or source binding",
                    )
            if category.category == "common_shares_outstanding" and (
                len(category.fact_refs) != 1
                or category.fact_refs[0].fact_digest
                != coverage.common_shares_fact_digest
            ):
                raise DilutionError(
                    "DILUTION_SHARE_CLAIMS_COMMON_SHARE_FACT_MISSING",
                    "coverage must bind exactly one common-share fact",
                )


class ReviewedAwardPlanV1(StrictModel):
    plan_id: str = Field(min_length=1, max_length=256)
    disposition: Literal["no_outstanding_modeled_awards"]
    citations: tuple[CoverageDisclosureV1, ...] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def plan_citations_are_specific(self) -> ReviewedAwardPlanV1:
        if any(
            citation.section not in {"award_terms", "exhibit_inventory"}
            for citation in self.citations
        ):
            raise ValueError("award plans require plan-term or exhibit citations")
        return self


class AutomaticLegacyDocumentComponentV1(StrictModel):
    locator: SecSubmissionDocumentLocator
    body: ArtifactRefV1

    @model_validator(mode="after")
    def component_matches_locator(self) -> AutomaticLegacyDocumentComponentV1:
        if (
            self.body.role != "sec-legacy-document-component-v1"
            or self.body.media_type != "text/plain"
            or self.body.content_hash != self.locator.body_sha256
        ):
            raise ValueError("legacy document artifact differs from its source locator")
        return self


class AutomaticAwardCoverageSourceV1(StrictModel):
    source: ArtifactRefV1
    source_id: Literal[
        "sec-filing",
        "sec-equity-award-coverage-v3",
    ]
    uri: str = Field(min_length=1)
    accession_number: str | None = Field(default=None, pattern=r"^\d{10}-\d{2}-\d{6}$")
    form: str | None = None
    filing_date: date | None = None
    period_end: date | None = None
    filed_at: AwareDatetime | None = None
    available_at: AwareDatetime
    captured_at: AwareDatetime
    is_amendment: bool
    amendment_scope: Literal["valuation_relevant", "unrelated", "unknown"] | None
    legacy_document_locators: tuple[SecSubmissionDocumentLocator, ...] = ()
    legacy_document_components: tuple[AutomaticLegacyDocumentComponentV1, ...] = ()

    @model_validator(mode="after")
    def source_is_original_filing(self) -> AutomaticAwardCoverageSourceV1:
        if (
            self.source.role != "empty-award-original-v1"
            or self.source.media_type
            not in {"text/html", "application/json", "text/plain"}
            or not self.uri.startswith("https://www.sec.gov/Archives/edgar/data/")
            or self.available_at > self.captured_at
        ):
            raise ValueError("automatic award coverage requires retained SEC originals")
        if self.source.media_type == "text/plain":
            if (
                self.source_id != "sec-equity-award-coverage-v3"
                or not self.legacy_document_locators
                or len(self.legacy_document_locators)
                != len(self.legacy_document_components)
                or tuple(item.sequence for item in self.legacy_document_locators)
                != tuple(range(1, len(self.legacy_document_locators) + 1))
                or tuple(item.locator for item in self.legacy_document_components)
                != self.legacy_document_locators
                or any(
                    item.accession_number != self.accession_number
                    or item.source_submission_uri != self.uri
                    or item.source_submission_sha256 != self.source.content_hash
                    for item in self.legacy_document_locators
                )
            ):
                raise ValueError(
                    "legacy award sources require exact submission document locators"
                )
        elif self.legacy_document_locators or self.legacy_document_components:
            raise ValueError(
                "legacy document locators require a complete SEC text submission"
            )
        return self


class AutomaticAwardCoverageEvidenceV1(StrictModel):
    rule_id: Literal[
        "issuer-wide-no-equity-compensation-arrangements-v1",
        "issuer-wide-no-current-equity-plan-v1",
        "no-stock-based-agreements-v1",
        "no-current-stock-compensation-expense-v1",
        "no-outstanding-stock-options-v1",
        "issuer-wide-no-outstanding-equity-awards-v1",
        "no-future-plan-grants-v1",
        "all-registered-plans-terminated-v1",
    ]
    disclosures: tuple[CoverageDisclosureV1, ...] = Field(min_length=1, max_length=12)


class AutomaticallyCoveredAwardPlanV1(StrictModel):
    plan_id: str = Field(min_length=1, max_length=256)
    disposition: Literal["terminated_no_outstanding_modeled_awards"]
    registration_accessions: tuple[str, ...] = Field(min_length=1, max_length=12)
    termination_disclosures: tuple[CoverageDisclosureV1, ...] = Field(
        min_length=1, max_length=8
    )

    @model_validator(mode="after")
    def plan_identity_is_canonical(self) -> AutomaticallyCoveredAwardPlanV1:
        if self.registration_accessions != tuple(
            sorted(set(self.registration_accessions))
        ):
            raise ValueError(
                "automatic coverage plan accessions must be unique and sorted"
            )
        return self


class AutomaticEmptyAwardCoverageV1(StrictModel):
    protocol: Literal["automatic-empty-equity-award-coverage-v1"] = (
        AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE
    )
    policy_id: Literal["source-bound-empty-award-scope-v1"] = (
        AUTOMATIC_EMPTY_AWARD_COVERAGE_POLICY
    )
    evaluator_id: Literal["fundamental-empty-award-evaluator-v1"] = (
        AUTOMATIC_EMPTY_AWARD_EVALUATOR
    )
    policy_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot_manifest_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    inventory: EquityAwardInventoryV1
    period_source_accession: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    valuation_timestamp: AwareDatetime
    original_integrity_digests: tuple[str, ...] = Field(min_length=1, max_length=6)
    source_scope: tuple[AutomaticAwardCoverageSourceV1, ...] = Field(
        min_length=2, max_length=46
    )
    submission_scope_sources: tuple[AwardSubmissionScopeSourceV1, ...] = Field(
        min_length=1, max_length=33
    )
    evidence: tuple[AutomaticAwardCoverageEvidenceV1, ...] = Field(
        min_length=1, max_length=32
    )
    covered_plans: tuple[AutomaticallyCoveredAwardPlanV1, ...] = Field(
        min_length=0, max_length=16
    )
    covered_award_classes: tuple[AutomaticAwardClass, ...] = (
        AUTOMATIC_EMPTY_AWARD_CLASSES
    )

    @model_validator(mode="after")
    def automatic_scope_is_complete(self) -> AutomaticEmptyAwardCoverageV1:
        if self.inventory.instruments:
            raise ValueError("automatic empty coverage requires an empty inventory")
        if self.inventory.period_end > self.valuation_timestamp.date():
            raise ValueError("automatic coverage instant follows the valuation cutoff")
        if self.original_integrity_digests != tuple(
            sorted(set(self.original_integrity_digests))
        ):
            raise ValueError(
                "automatic coverage integrity identities must be canonical"
            )
        if tuple(
            (item.available_at, item.accession_number, item.source.content_hash)
            for item in self.source_scope
        ) != tuple(
            sorted(
                {
                    (
                        item.available_at,
                        item.accession_number,
                        item.source.content_hash,
                    )
                    for item in self.source_scope
                }
            )
        ):
            raise ValueError("automatic coverage sources must be sorted and unique")
        if len({item.source.content_hash for item in self.source_scope}) != len(
            self.source_scope
        ):
            raise ValueError("automatic coverage cannot repeat an original")
        if any(
            item.source_id not in {"sec-filing", "sec-equity-award-coverage-v3"}
            or not item.accession_number
            or not item.form
            or item.filed_at is None
            for item in self.source_scope
        ):
            raise ValueError("automatic coverage scope must name filing originals")
        if self.covered_award_classes != AUTOMATIC_EMPTY_AWARD_CLASSES:
            raise ValueError(
                "automatic coverage must use its exact modeled award scope"
            )
        direct = tuple(
            item
            for item in self.evidence
            if item.rule_id == "issuer-wide-no-equity-compensation-arrangements-v1"
        )
        if direct:
            if len(self.evidence) != 1 or self.covered_plans:
                raise ValueError("direct absence cannot mix plan-closure evidence")
        elif len(self.evidence) < 7 or not self.covered_plans:
            raise ValueError(
                "plan-closure coverage requires its complete rule set and plans"
            )
        plan_ids = tuple(item.plan_id for item in self.covered_plans)
        if plan_ids != tuple(sorted(set(plan_ids))):
            raise ValueError("automatic plan identities must be sorted and unique")
        declared = {canonical_bytes(item) for item in self.evidence}
        if len(declared) != len(self.evidence):
            raise ValueError("automatic coverage cannot repeat the same rule evidence")
        for item in (
            *self.evidence,
            *(
                AutomaticAwardCoverageEvidenceV1(
                    rule_id="all-registered-plans-terminated-v1",
                    disclosures=plan.termination_disclosures,
                )
                for plan in self.covered_plans
            ),
        ):
            if any(
                disclosure.source.content_hash
                not in {source.source.content_hash for source in self.source_scope}
                for disclosure in item.disclosures
            ):
                raise ValueError("automatic award evidence must cite its source scope")
            for disclosure in item.disclosures:
                source = next(
                    (
                        candidate
                        for candidate in self.source_scope
                        if candidate.source.content_hash
                        == disclosure.source.content_hash
                    ),
                    None,
                )
                if source is None:
                    raise ValueError("automatic award evidence source is absent")
                if source.source.media_type == "text/plain" and (
                    disclosure.legacy_document_locator is None
                    or disclosure.legacy_document_locator
                    not in source.legacy_document_locators
                ):
                    raise ValueError(
                        "legacy award passages must identify one declared submission document"
                    )
                if (
                    source.source.media_type != "text/plain"
                    and disclosure.legacy_document_locator is not None
                ):
                    raise ValueError(
                        "HTML award passages cannot cite legacy submission documents"
                    )
        if self.inventory.coverage_evidence.source_refs != tuple(
            sorted(source.source.content_hash for source in self.source_scope)
        ):
            raise ValueError("empty inventory trace must bind every coverage original")
        return self


def automatic_empty_award_coverage_policy_digest() -> str:
    """Bind automatic absence decisions to this exact source evaluator."""
    from .source_acquisition import SecAcquisitionUseCase

    return sha256_digest(
        {
            "coverage_evaluator": sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_selection": {
                "source_acquisition.py": sha256(
                    Path(
                        inspect.getsourcefile(SecAcquisitionUseCase) or ""
                    ).read_bytes()
                ).hexdigest(),
                **{
                    name: sha256(
                        Path(__file__).with_name(name).read_bytes()
                    ).hexdigest()
                    for name in (
                        "sec_source.py",
                        "sec_legacy_document.py",
                    )
                },
            },
        }
    )


def _integrity_components(
    snapshot: SourceSnapshotV1,
) -> tuple[SecIntegrityEvidenceV1, ...]:
    integrity = snapshot.sec_integrity_evidence
    if isinstance(integrity, SecHistoryIntegrityEvidenceV1):
        return tuple(item.integrity for item in integrity.components)
    if isinstance(integrity, SecIntegrityEvidenceV1):
        return (integrity,)
    return ()


def _matching_common_share_fact(
    facts: tuple[CanonicalFactV1, ...], *, snapshot: SourceSnapshotV1
) -> CanonicalFactV1:
    filing_hashes = {
        source.content_hash
        for source in snapshot.source_records
        if source.source_id == "sec-filing" and source.role is SourceRole.FILING
    }
    candidates = tuple(
        fact
        for fact in facts
        if fact.normalized_field == "common_shares_outstanding"
        and fact.issuer_id == snapshot.identity.issuer_id
        and fact.security_id in {None, snapshot.identity.security_id}
        and fact.quality is QualityStatus.VERIFIED
        and fact.unit == "xbrli:shares"
        and fact.instant is not None
        and fact.period_end == fact.instant
        and fact.available_at <= snapshot.valuation_timestamp
        and fact.source.content_hash in filing_hashes
        and fact.context.consolidation_scope == "consolidated"
    )
    if not candidates:
        raise DilutionError(
            "DILUTION_COVERAGE_SHARE_DATE_UNAVAILABLE",
            "automatic empty-award coverage requires a verified common-share fact from an admitted annual original",
        )
    latest_instant = max(
        fact.instant for fact in candidates if fact.instant is not None
    )
    latest = tuple(fact for fact in candidates if fact.instant == latest_instant)
    if (
        len({(fact.value, fact.source.content_hash, fact.fact_id) for fact in latest})
        > 1
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SHARE_DATE_CONFLICT",
            "automatic empty-award coverage found conflicting common-share observations at its latest date",
        )
    return min(latest, key=lambda item: item.fact_id)


def _coverage_source_records(
    snapshot: SourceSnapshotV1,
) -> tuple[SourceRecordV1, ...]:
    components = _integrity_components(snapshot)
    if not components:
        raise DilutionError(
            "DILUTION_COVERAGE_PARSER_MISMATCH",
            "automatic coverage requires validated original integrity evidence",
        )
    primary_hashes = {item.raw_content_hash for item in components}
    raw_records = tuple(
        record
        for record in snapshot.source_records
        if record.role is SourceRole.FILING
        and (
            record.source_id == "sec-filing"
            and record.content_hash in primary_hashes
            or record.source_id == "sec-equity-award-coverage-v3"
        )
        and record.available_at <= snapshot.valuation_timestamp
    )
    by_origin: dict[tuple[str, ...], SourceRecordV1] = {}
    for record in raw_records:
        key = (
            record.source_id,
            record.content_hash,
            record.uri,
            record.accession_number or "",
            record.form or "",
            record.available_at.isoformat(),
            record.filed_at.isoformat() if record.filed_at else "",
            str(record.is_amendment),
            record.amendment_scope or "",
        )
        previous = by_origin.get(key)
        if previous is None or record.captured_at < previous.captured_at:
            by_origin[key] = record
    records = tuple(by_origin.values())
    primary_records = tuple(
        record for record in records if record.source_id == "sec-filing"
    )
    if (
        {record.content_hash for record in primary_records} != primary_hashes
        or len(primary_records) != len(primary_hashes)
        or len({record.content_hash for record in records}) != len(records)
        or any(
            not record.accession_number
            or not record.form
            or not record.uri.startswith("https://www.sec.gov/Archives/edgar/data/")
            for record in records
        )
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH",
            "automatic coverage requires each complete original and automatically selected filing exactly once",
        )
    return tuple(
        sorted(
            records,
            key=lambda item: (
                item.available_at,
                item.accession_number or "",
                item.content_hash,
            ),
        )
    )


def _submission_scope_records(
    snapshot: SourceSnapshotV1,
) -> tuple[SourceRecordV1, ...]:
    raw_records = tuple(
        record
        for record in snapshot.source_records
        if record.source_id in {"sec-submissions", "sec-submissions-history"}
        and record.role is SourceRole.ACQUISITION
        and record.captured_at <= snapshot.captured_at
    )
    by_origin: dict[tuple[str, str, str], SourceRecordV1] = {}
    for record in raw_records:
        key = (record.source_id, record.content_hash, record.uri)
        previous = by_origin.get(key)
        if previous is None or record.captured_at < previous.captured_at:
            by_origin[key] = record
    records = tuple(by_origin.values())
    if not records or len({record.content_hash for record in records}) != len(records):
        raise DilutionError(
            "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISSING",
            "automatic coverage requires the exact retained SEC submission index and history shards",
        )
    if any(
        not record.uri.startswith("https://data.sec.gov/submissions/")
        or record.media_type != "application/json"
        for record in records
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISMATCH",
            "automatic coverage submission indexes differ from the SEC JSON source profile",
        )
    return tuple(
        sorted(records, key=lambda item: (item.source_id, item.uri, item.content_hash))
    )


def _source_record_for_coverage(
    snapshot: SourceSnapshotV1,
    coverage_source: AutomaticAwardCoverageSourceV1,
) -> SourceRecordV1 | None:
    return next(
        (
            record
            for record in snapshot.source_records
            if record.content_hash == coverage_source.source.content_hash
            and record.source_id == coverage_source.source_id
            and record.accession_number == coverage_source.accession_number
            and record.uri == coverage_source.uri
            and record.form == coverage_source.form
            and record.filing_date == coverage_source.filing_date
            and record.available_at == coverage_source.available_at
            and record.captured_at == coverage_source.captured_at
            and record.legacy_document_locators
            == coverage_source.legacy_document_locators
        ),
        None,
    )


def _publication_reference(
    artifacts: EvidenceArtifactStore,
    *,
    content_hash: str,
    raw: bytes,
    media_type: str,
    role: str,
) -> ArtifactRefV1:
    if sha256(raw).hexdigest() != content_hash:
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_HASH_MISMATCH",
            "retained coverage bytes differ from the snapshot source identity",
        )
    publication = artifacts.put_bytes_with_receipt(
        f"empty-award-source-{content_hash}", raw, media_type=media_type
    )
    return ArtifactRefV1(
        artifact_id=publication.artifact.artifact_id,
        content_hash=content_hash,
        media_type=media_type,
        role=role,
    )


def _coverage_disclosure(
    *,
    source: ArtifactRefV1,
    text: str,
    section: Literal[
        "capitalization",
        "equity_compensation",
        "award_terms",
        "subsequent_events",
        "exhibit_inventory",
    ],
    pattern: str,
    original_location: str,
) -> CoverageDisclosureV1:
    match = re.search(pattern, text, re.IGNORECASE)
    if match is None:
        raise DilutionError(
            "DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED",
            "retained originals do not satisfy the automatic empty-award rule",
        )
    start, end = match.span()
    return CoverageDisclosureV1(
        source=source,
        section=section,
        start=start,
        end=end,
        passage_sha256=sha256(text[start:end].encode()).hexdigest(),
        original_location=original_location,
    )


def _plan_key(value: str) -> str:
    normalized = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
    normalized = re.sub(r"\s+stock incentive plan$", " stock plan", normalized)
    return normalized


def _plan_names(text: str) -> tuple[tuple[str, str], ...]:
    values: dict[str, str] = {}
    for match in re.finditer(
        r"\b((?:19|20)\d{2}\s+stock\s+(?:incentive\s+)?plan)\b",
        text,
        re.IGNORECASE,
    ):
        display = " ".join(match.group(1).split())
        key = _plan_key(display)
        prior = values.get(key)
        if prior is None or (
            "incentive" in display.casefold() and "incentive" not in prior.casefold()
        ):
            values[key] = display
    return tuple(sorted(values.items()))


def _award_mention_is_explicitly_negative(text: str, match: re.Match[str]) -> bool:
    if re.search(
        r"\b(?:but|except|however|unless|excluding|other than|save for)\b",
        match.group(0),
        re.IGNORECASE,
    ):
        return False
    prefix = text[max(0, match.start() - 80) : match.start()]
    clause = re.split(
        r"[.;,:]|\b(?:but|except|however|although)\b", prefix, flags=re.I
    )[-1]
    return (
        re.search(r"\b(?:no(?: additional)?|without)\s*$", clause, re.IGNORECASE)
        is not None
        or re.search(
            r"\bWe have not issued,\s*awarded,\s*granted,\s*or entered into any\s*$",
            prefix,
            re.IGNORECASE,
        )
        is not None
        or re.search(
            r"\b(?:have|has|had)\s+not\s+(?:issued|awarded|granted|entered)"
            r"(?:\s+(?:into|any))?\s*$",
            clause,
            re.IGNORECASE,
        )
        is not None
    )


def _require_no_positive_award_occurrence(texts: tuple[str, ...]) -> None:
    pattern = re.compile(
        r"\b(?:stock options?|equity awards?|restricted stock(?: units?)?|"
        r"performance stock awards?|share-based compensation|stock-based payment agreements?)\b"
        r"[^.;]{0,90}?\b(?:outstanding|unvested|granted|issued|awarded|recognized)\b",
        re.IGNORECASE,
    )
    for text in texts:
        for match in pattern.finditer(text):
            if not _award_mention_is_explicitly_negative(text, match):
                raise DilutionError(
                    "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT",
                    "a retained filing reports a possible positive award or compensation event",
                )


def _require_no_conflicting_award_scope(
    *,
    inventory: EquityAwardInventoryV1,
    annual: AutomaticAwardCoverageSourceV1,
    source_scope: tuple[AutomaticAwardCoverageSourceV1, ...],
    texts: dict[str, str],
    facts: tuple[CanonicalFactV1, ...],
) -> None:
    for fact in facts:
        if (
            fact.issuer_id == inventory.issuer_id
            and fact.security_id in {None, inventory.security_id}
            and fact.instant == inventory.period_end
            and fact.normalized_field
            in {
                "equity_award_quantity",
                "equity_award_unrecognized_compensation",
                "equity_award_exercise_price",
            }
            and (
                not isinstance(fact.value, Decimal)
                or not fact.value.is_finite()
                or fact.value != 0
            )
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT",
                "retained canonical facts include nonzero award evidence at the inventory instant",
            )
        if (
            fact.issuer_id == inventory.issuer_id
            and fact.source.content_hash == annual.source.content_hash
            and fact.normalized_field == "stock_based_compensation"
            and fact.period_end == inventory.period_end
            and (
                not isinstance(fact.value, Decimal)
                or not fact.value.is_finite()
                or fact.value > 0
            )
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT",
                "retained canonical facts include positive stock-based compensation for the inventory year",
            )

    for source in source_scope:
        if (
            source.form
            not in {"8-K", "8-K/A", "10-Q", "10-Q/A", "10-K/A", "DEFA14A", "DEF 14A/A"}
            or source.available_at <= annual.available_at
        ):
            continue
        text = texts[source.source.content_hash]
        if re.search(
            r"\b(stock options?|equity awards?|restricted stock(?: units?)?|"
            r"performance stock awards?|share-based compensation|stock-based payment agreements?)\b",
            text,
            re.IGNORECASE,
        ) and not re.search(
            r"\b(?:no stock options remain outstanding|no such expense was recognized|"
            r"no stock-based payment agreements|no additional stock options or restricted stock may be granted)\b",
            text,
            re.IGNORECASE,
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_AUTO_SUBSEQUENT_AWARD_UNRESOLVED",
                "a post-period filing mentions equity compensation without a supported absence statement",
            )

    texts_to_check = tuple(texts.values())
    _require_no_positive_award_occurrence(texts_to_check)


def _automatic_coverage_assertions(
    *,
    inventory: EquityAwardInventoryV1,
    period_source_accession: str,
    valuation_timestamp: datetime,
    source_scope: tuple[AutomaticAwardCoverageSourceV1, ...],
    texts: dict[str, str],
    facts: tuple[CanonicalFactV1, ...],
    legacy_documents_by_source: dict[str, tuple[LegacyVisibleDocumentV1, ...]]
    | None = None,
) -> tuple[
    tuple[AutomaticAwardCoverageEvidenceV1, ...],
    tuple[AutomaticallyCoveredAwardPlanV1, ...],
]:
    period_sources = tuple(
        source
        for source in source_scope
        if source.accession_number == period_source_accession
        and source.form == "10-K"
        and source.period_end == inventory.period_end
    )
    if len(period_sources) != 1:
        raise DilutionError(
            "DILUTION_COVERAGE_PERIOD_SOURCE_UNRESOLVED",
            "the common-share instant must bind exactly one validated annual original",
        )
    annual = period_sources[0]
    annual_text = texts[annual.source.content_hash]
    direct_absence = re.search(
        r"(?:^|(?<=[.!?])\s+)(The Company does not have any equity compensation plans or arrangements)\.",
        annual_text,
        re.IGNORECASE,
    )
    if direct_absence is not None:
        section_start = annual_text.lower().rfind("item 12", 0, direct_absence.start(1))
        section_end = annual_text.lower().find("item 13", direct_absence.end(1))
        if section_start < 0 or section_end < 0 or section_end - section_start > 40000:
            raise DilutionError(
                "DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED",
                "direct no-arrangements disclosure requires the annual Item 12 section",
            )
        if any(source.form in {"S-8", "S-8/A", "S-8 POS"} for source in source_scope):
            raise DilutionError(
                "DILUTION_COVERAGE_PLAN_CLOSURE_UNRESOLVED",
                "direct no-arrangements coverage cannot resolve retained registered-plan evidence",
            )
        cutoff_proxy = max(
            (
                source
                for source in source_scope
                if source.form == "DEF 14A"
                and source.available_at <= valuation_timestamp
            ),
            key=lambda item: (item.available_at, item.accession_number or ""),
            default=None,
        )
        if cutoff_proxy is None:
            raise DilutionError(
                "DILUTION_COVERAGE_PROXY_UNAVAILABLE",
                "direct coverage requires the current retained definitive proxy",
            )
        proxy_text = texts[cutoff_proxy.source.content_hash]
        date_label = inventory.period_end.strftime("%B %d, %Y").replace(" 0", " ")
        period_as_of = _coverage_disclosure(
            source=cutoff_proxy.source,
            text=proxy_text,
            section="capitalization",
            pattern=rf"\bas of {re.escape(date_label)}\b",
            original_location="Proxy statement, capitalization date",
        )
        award_status = _coverage_disclosure(
            source=cutoff_proxy.source,
            text=proxy_text,
            section="award_terms",
            pattern=(
                rf"\bno equity awards remain outstanding as of "
                rf"{re.escape(date_label)}\b"
            ),
            original_location=(
                "Proxy statement, equity award status at the common-share date"
            ),
        )
        for digest, text in texts.items():
            if digest == annual.source.content_hash:
                text = text[: direct_absence.start(1)] + text[direct_absence.end() :]
            for sentence in re.split(r"(?<=[.!?])\s+", text):
                if not re.search(
                    r"\b(?:stock options?|stock awards?|option awards?|equity awards?|"
                    r"equity compensation|equity incentive|stock incentive|"
                    r"stock-based compensation|(?:stock|share) purchase plans?|"
                    r"restricted stock(?: units?)?|performance stock awards?|"
                    r"RSUs?|PSUs?|PSAs?|"
                    r"share-based compensation|stock-based payment agreements?)\b",
                    sentence,
                    re.IGNORECASE,
                ):
                    continue
                if re.fullmatch(
                    r"The Company does not provide stock awards, option awards, "
                    r"other long-term incentive plan awards or defined benefit pension "
                    r"or non-qualified deferred compensation to its (?:executive officers|directors)\.",
                    sentence.strip(),
                    re.IGNORECASE,
                ):
                    continue
                if re.fullmatch(
                    rf"No equity awards remain outstanding as of "
                    rf"{re.escape(inventory.period_end.strftime('%B %d, %Y').replace(' 0', ' '))}\.",
                    sentence.strip(),
                    re.IGNORECASE,
                ):
                    continue
                raise DilutionError(
                    "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT",
                    "direct no-arrangements coverage found unresolved award disclosure",
                )
        _require_no_conflicting_award_scope(
            inventory=inventory,
            annual=annual,
            source_scope=source_scope,
            texts=texts,
            facts=facts,
        )
        start, end = direct_absence.span(1)
        evidence: tuple[AutomaticAwardCoverageEvidenceV1, ...] = (
            AutomaticAwardCoverageEvidenceV1(
                rule_id="issuer-wide-no-equity-compensation-arrangements-v1",
                disclosures=(
                    CoverageDisclosureV1(
                        source=annual.source,
                        section="equity_compensation",
                        start=start,
                        end=end,
                        passage_sha256=sha256(
                            annual_text[start:end].encode()
                        ).hexdigest(),
                        original_location="Annual report, Item 12, issuer-wide equity compensation arrangements",
                    ),
                    period_as_of,
                    award_status,
                ),
            ),
        )
        return (
            _bind_legacy_disclosure_locations(
                evidence,
                documents_by_source=legacy_documents_by_source or {},
            ),
            (),
        )
    item12 = _coverage_disclosure(
        source=annual.source,
        text=annual_text,
        section="equity_compensation",
        pattern=r"Not applicable,\s*as we do not[^.]{0,300}equity securities are authorized for issuance",
        original_location="Item 12, Equity Compensation Plan Information",
    )
    if re.search(
        r"no such expense was recognized in fiscal years?\s*"
        r"(\d{4})\s+and\s+(\d{4})",
        annual_text[item12.start : item12.end],
        re.IGNORECASE,
    ):
        no_plan = item12
    else:
        no_plan = _coverage_disclosure(
            source=annual.source,
            text=annual_text,
            section="equity_compensation",
            pattern=(
                r"Not applicable,\s*as we do not have any compensation plans under which "
                r"our equity securities are authorized for issuance"
            ),
            original_location="Item 12, Equity Compensation Plan Information",
        )
    agreements = _coverage_disclosure(
        source=annual.source,
        text=annual_text,
        section="award_terms",
        pattern=(
            r"We have not issued,\s*awarded,\s*granted,\s*or entered into any "
            r"stock-based payment agreements since [^.;]{1,80}?,\s*and no such "
            r"expense was recognized in fiscal years?\s*(\d{4})\s+and\s+(\d{4})"
        ),
        original_location="Notes, Stock-based compensation",
    )
    agreements_text = annual_text[agreements.start : agreements.end]
    years = re.search(r"fiscal years?\s*(\d{4})\s+and\s+(\d{4})", agreements_text, re.I)
    if (
        years is None
        or int(years.group(1)) != inventory.period_end.year
        or int(years.group(2)) != inventory.period_end.year - 1
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PERIOD_MISMATCH",
            "the no-expense disclosure must cover the inventory fiscal year and its prior year",
        )
    cutoff_proxy = max(
        (
            source
            for source in source_scope
            if source.form == "DEF 14A" and source.available_at <= valuation_timestamp
        ),
        key=lambda item: (item.available_at, item.accession_number or ""),
        default=None,
    )
    if cutoff_proxy is None:
        raise DilutionError(
            "DILUTION_COVERAGE_PROXY_UNAVAILABLE",
            "automatic award coverage requires the latest admitted definitive proxy",
        )
    proxy_text = texts[cutoff_proxy.source.content_hash]
    date_label = inventory.period_end.strftime("%B %d, %Y").replace(" 0", " ")
    period_as_of = _coverage_disclosure(
        source=cutoff_proxy.source,
        text=proxy_text,
        section="capitalization",
        pattern=rf"\bas of {re.escape(date_label)}\b",
        original_location="Proxy statement, award status date",
    )
    no_options = _coverage_disclosure(
        source=cutoff_proxy.source,
        text=proxy_text,
        section="award_terms",
        pattern=r"No stock options remain outstanding",
        original_location="Proxy statement, equity compensation plan disclosures",
    )
    broad_award_matches = []
    award_absence = re.compile(
        r"\bno\b[^.;]{0,120}\b(?:equity|stock|share-based)\s+awards?\b"
        r"[^.;]{0,80}\b(?:remain|are|were|is|was)\s+"
        r"(?:outstanding|unvested)\b",
        re.IGNORECASE,
    )
    for source in source_scope:
        text = texts[source.source.content_hash]
        for match in award_absence.finditer(text):
            sentence_start = text.rfind(".", 0, match.start()) + 1
            sentence_end = text.find(".", match.end())
            if sentence_end < 0:
                sentence_end = len(text)
            sentence = text[sentence_start:sentence_end]
            if re.search(
                r"\b(?:NEO|named executive officers?|executive officers?|"
                r"directors?|management|employees? participating in)\b",
                sentence,
                re.IGNORECASE,
            ):
                continue
            broad_award_matches.append(
                CoverageDisclosureV1(
                    source=source.source,
                    section="award_terms",
                    start=match.start(),
                    end=match.end(),
                    passage_sha256=sha256(match.group(0).encode()).hexdigest(),
                    original_location=("SEC filing, issuer-wide equity award status"),
                )
            )
    if len(broad_award_matches) != 1:
        raise DilutionError(
            "DILUTION_COVERAGE_AUTO_SCOPE_UNRESOLVED",
            "automatic coverage requires one issuer-wide statement that no equity awards remain outstanding",
        )
    no_equity_awards = broad_award_matches[0]
    no_grants = _coverage_disclosure(
        source=cutoff_proxy.source,
        text=proxy_text,
        section="award_terms",
        pattern=(
            r"no additional stock options or restricted stock may be granted thereunder"
        ),
        original_location="Proxy statement, terminated plan disclosure",
    )

    plan_documents = tuple(
        source for source in source_scope if source.form in {"S-8", "S-8/A", "S-8 POS"}
    )
    if not plan_documents:
        raise DilutionError(
            "DILUTION_COVERAGE_PLAN_SOURCE_UNAVAILABLE",
            "automatic award coverage requires retained registered-plan originals",
        )
    plan_names: dict[str, str] = {}
    for source in plan_documents:
        for key, display in _plan_names(texts[source.source.content_hash]):
            if key in plan_names and display.casefold().endswith("incentive plan"):
                continue
            plan_names[key] = display
    if not plan_names:
        raise DilutionError(
            "DILUTION_COVERAGE_PLAN_IDENTITY_UNRESOLVED",
            "retained registration statements do not identify a supported stock plan",
        )
    covered_plans = []
    closure_disclosures = []
    for key, display in sorted(plan_names.items()):
        registrations = tuple(
            source
            for source in plan_documents
            if key
            in {item[0] for item in _plan_names(texts[source.source.content_hash])}
        )
        terminations: list[CoverageDisclosureV1] = []
        for source in registrations:
            if source.form != "S-8 POS":
                continue
            text = texts[source.source.content_hash]
            names = {item[0] for item in _plan_names(text)}
            if key not in names:
                continue
            reserved = re.search(
                r"no shares of [^.;]{0,100} are reserved for future issuance under (?:the )?(?:plan|program)",
                text,
                re.IGNORECASE,
            )
            terminated = re.search(
                r"(?:the )?plan has terminated by its terms",
                text,
                re.IGNORECASE,
            )
            if reserved is None or terminated is None:
                continue
            terminations.extend(
                (
                    CoverageDisclosureV1(
                        source=source.source,
                        section="exhibit_inventory",
                        start=reserved.start(),
                        end=reserved.end(),
                        passage_sha256=sha256(
                            text[reserved.start() : reserved.end()].encode()
                        ).hexdigest(),
                        original_location="Form S-8 POS, plan termination and remaining share reserve",
                    ),
                    CoverageDisclosureV1(
                        source=source.source,
                        section="exhibit_inventory",
                        start=terminated.start(),
                        end=terminated.end(),
                        passage_sha256=sha256(
                            text[terminated.start() : terminated.end()].encode()
                        ).hexdigest(),
                        original_location="Form S-8 POS, plan termination and remaining share reserve",
                    ),
                )
            )
        if not terminations:
            raise DilutionError(
                "DILUTION_COVERAGE_PLAN_CLOSURE_UNRESOLVED",
                "a registered award plan lacks an original-backed termination and zero-reserve statement",
            )
        registration_accessions = tuple(
            sorted(
                {
                    source.accession_number
                    for source in registrations
                    if source.accession_number is not None
                }
            )
        )
        covered_plans.append(
            AutomaticallyCoveredAwardPlanV1(
                plan_id=display,
                disposition="terminated_no_outstanding_modeled_awards",
                registration_accessions=registration_accessions,
                termination_disclosures=tuple(terminations),
            )
        )
        closure_disclosures.extend(terminations)

    if not any(
        _plan_key(display) in {key for key, _name in _plan_names(proxy_text)}
        for display in plan_names.values()
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PLAN_IDENTITY_UNSUPPORTED",
            "the current proxy does not bind the terminated registered plan to its award conclusion",
        )
    if not any(
        re.search(re.escape(display), proxy_text, re.IGNORECASE)
        for display in plan_names.values()
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PLAN_IDENTITY_UNSUPPORTED",
            "the current proxy does not identify the registered plan",
        )

    _require_no_conflicting_award_scope(
        inventory=inventory,
        annual=annual,
        source_scope=source_scope,
        texts=texts,
        facts=facts,
    )
    evidence = (
        AutomaticAwardCoverageEvidenceV1(
            rule_id="issuer-wide-no-current-equity-plan-v1",
            disclosures=(no_plan,),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="no-stock-based-agreements-v1",
            disclosures=(agreements,),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="no-current-stock-compensation-expense-v1",
            disclosures=(agreements,),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="no-outstanding-stock-options-v1",
            disclosures=(no_options, period_as_of),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="issuer-wide-no-outstanding-equity-awards-v1",
            disclosures=(no_equity_awards,),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="no-future-plan-grants-v1",
            disclosures=(no_grants,),
        ),
        AutomaticAwardCoverageEvidenceV1(
            rule_id="all-registered-plans-terminated-v1",
            disclosures=tuple(closure_disclosures),
        ),
    )
    return (
        _bind_legacy_disclosure_locations(
            evidence,
            documents_by_source=legacy_documents_by_source or {},
        ),
        tuple(covered_plans),
    )


def produce_automatic_empty_award_coverage(
    snapshot: SourceSnapshotV1,
    *,
    facts: tuple[CanonicalFactV1, ...],
    artifacts: EvidenceArtifactStore,
    content: ContentAddressedStore,
) -> tuple[ArtifactRefV1, EquityAwardInventoryV1, AutomaticEmptyAwardCoverageV1]:
    """Produce source-bound empty coverage by replayable SEC rules."""
    period_fact = _matching_common_share_fact(facts, snapshot=snapshot)
    if period_fact.instant is None or period_fact.source.accession_number is None:
        raise DilutionError(
            "DILUTION_COVERAGE_SHARE_DATE_UNAVAILABLE",
            "common-share evidence must bind an exact original accession and instant",
        )
    period_end = period_fact.instant
    records = _coverage_source_records(snapshot)
    if any(
        record.source_id == "sec-supplemental-filing"
        and record.available_at <= snapshot.valuation_timestamp
        for record in snapshot.source_records
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_POLICY_MISMATCH",
            "automatic coverage requires the history-complete source selection policy",
        )
    primary = tuple(
        record
        for record in records
        if record.source_id == "sec-filing"
        and record.content_hash == period_fact.source.content_hash
        and record.accession_number == period_fact.source.accession_number
        and record.form == "10-K"
    )
    if len(primary) != 1:
        raise DilutionError(
            "DILUTION_COVERAGE_PERIOD_SOURCE_UNRESOLVED",
            "the share-date fact must belong to one exact annual original",
        )
    source_scope: list[AutomaticAwardCoverageSourceV1] = []
    source_texts: dict[str, str] = {}
    legacy_documents_by_source: dict[str, tuple[LegacyVisibleDocumentV1, ...]] = {}
    for record in records:
        if record.media_type not in {"text/html", "text/plain"}:
            raise DilutionError(
                "DILUTION_COVERAGE_SOURCE_MEDIA_UNSUPPORTED",
                "automatic award coverage supports retained SEC HTML and bound legacy SGML originals",
            )
        try:
            raw = content.get(record.content_hash, media_type=record.media_type)
        except SnapshotError as error:
            raise DilutionError(
                "DILUTION_COVERAGE_SOURCE_UNAVAILABLE",
                "automatic award coverage cannot read a retained SEC original",
            ) from error
        ref = _publication_reference(
            artifacts,
            content_hash=record.content_hash,
            raw=raw,
            media_type=record.media_type,
            role="empty-award-original-v1",
        )
        legacy_components: tuple[AutomaticLegacyDocumentComponentV1, ...] = ()
        if record.media_type == "text/plain":
            if (
                record.accession_number is None
                or record.form is None
                or record.filing_date is None
                or not record.legacy_document_locators
            ):
                raise DilutionError(
                    "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                    "legacy SEC source lacks filing metadata or exact document locators",
                )
            legacy_text, legacy_documents = _legacy_submission_projection(
                raw,
                issuer_id=snapshot.identity.issuer_id,
                accession_number=record.accession_number,
                form=record.form,
                filing_date=record.filing_date,
                uri=record.uri,
                locators=record.legacy_document_locators,
            )
            source_texts[record.content_hash] = legacy_text
            legacy_documents_by_source[record.content_hash] = legacy_documents
            legacy_components = tuple(
                AutomaticLegacyDocumentComponentV1(
                    locator=locator,
                    body=_publication_reference(
                        artifacts,
                        content_hash=locator.body_sha256,
                        raw=extract_legacy_document_body(raw, locator),
                        media_type="text/plain",
                        role="sec-legacy-document-component-v1",
                    ),
                )
                for locator in record.legacy_document_locators
            )
        else:
            try:
                require_no_hidden_award_disclosures(raw)
                source_texts[record.content_hash] = visible_disclosure_text(raw)
            except DilutionError:
                raise
            except (etree.ParserError, ValueError, TypeError, UnicodeError) as error:
                raise DilutionError(
                    "DILUTION_COVERAGE_SOURCE_INVALID",
                    "a retained SEC original cannot be read as visible disclosure text",
                ) from error
        source_scope.append(
            AutomaticAwardCoverageSourceV1(
                source=ref,
                source_id=cast(
                    Literal["sec-filing", "sec-equity-award-coverage-v3"],
                    record.source_id,
                ),
                uri=record.uri,
                accession_number=record.accession_number,
                form=record.form,
                filing_date=record.filing_date,
                period_end=(period_end if record == primary[0] else None),
                filed_at=record.filed_at or record.available_at,
                available_at=record.available_at,
                captured_at=record.captured_at,
                is_amendment=record.is_amendment,
                amendment_scope=record.amendment_scope,
                legacy_document_locators=record.legacy_document_locators,
                legacy_document_components=legacy_components,
            )
        )
    sorted_sources = tuple(
        sorted(
            source_scope,
            key=lambda item: (
                item.available_at,
                item.accession_number or "",
                item.source.content_hash,
            ),
        )
    )
    original_refs = tuple(sorted(item.source.content_hash for item in sorted_sources))
    available_at = max(item.available_at for item in sorted_sources)
    captured_at = max(item.captured_at for item in sorted_sources)
    period_instant = datetime.combine(period_end, time.min, tzinfo=timezone.utc)
    inventory = EquityAwardInventoryV1(
        issuer_id=snapshot.identity.issuer_id,
        security_id=snapshot.identity.security_id,
        currency=snapshot.identity.currency,
        period_end=period_end,
        complete_inventory=True,
        coverage_evidence=TraceV1(
            source_refs=original_refs,
            as_of=period_instant,
            available_at=available_at,
            captured_at=max(captured_at, available_at),
            description=(
                f"{AUTOMATIC_EMPTY_AWARD_COVERAGE_POLICY} evaluated by "
                f"{AUTOMATIC_EMPTY_AWARD_EVALUATOR} under policy digest "
                f"{automatic_empty_award_coverage_policy_digest()}"
            ),
        ),
        instruments=(),
    )
    submission_scope = []
    for record in _submission_scope_records(snapshot):
        try:
            raw = content.get(record.content_hash, media_type=record.media_type)
        except SnapshotError as error:
            raise DilutionError(
                "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISSING",
                "automatic coverage cannot read a retained SEC submission index",
            ) from error
        ref = _publication_reference(
            artifacts,
            content_hash=record.content_hash,
            raw=raw,
            media_type=record.media_type,
            role="empty-award-submission-scope-v1",
        )
        submission_scope.append(
            AwardSubmissionScopeSourceV1(
                source=ref,
                source_id=cast(
                    Literal["sec-submissions", "sec-submissions-history"],
                    record.source_id,
                ),
                uri=record.uri,
                captured_at=record.captured_at,
            )
        )
    if not any(item.source_id == "sec-submissions" for item in submission_scope):
        raise DilutionError(
            "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISSING",
            "automatic coverage requires the issuer's current SEC submission index",
        )
    evidence, covered_plans = _automatic_coverage_assertions(
        inventory=inventory,
        period_source_accession=period_fact.source.accession_number,
        valuation_timestamp=snapshot.valuation_timestamp,
        source_scope=sorted_sources,
        texts=source_texts,
        facts=facts,
        legacy_documents_by_source=legacy_documents_by_source,
    )
    original_integrity_digests = tuple(
        sorted(sha256_digest(item) for item in _integrity_components(snapshot))
    )
    coverage = AutomaticEmptyAwardCoverageV1(
        policy_digest=automatic_empty_award_coverage_policy_digest(),
        snapshot_manifest_digest=snapshot.manifest_digest,
        inventory=inventory,
        period_source_accession=period_fact.source.accession_number,
        valuation_timestamp=snapshot.valuation_timestamp,
        original_integrity_digests=original_integrity_digests,
        source_scope=sorted_sources,
        submission_scope_sources=tuple(
            sorted(
                submission_scope,
                key=lambda item: (item.source_id, item.uri, item.source.content_hash),
            )
        ),
        evidence=evidence,
        covered_plans=covered_plans,
    )
    _verify_automatic_submission_scope(
        coverage,
        snapshot=snapshot,
        artifacts=artifacts,
    )
    publication = artifacts.put_with_receipt(
        "automatic-empty-award-coverage-" + sha256_digest(coverage),
        coverage,
        (
            snapshot.manifest_digest,
            *original_refs,
            *(item.source.content_hash for item in coverage.submission_scope_sources),
            *(
                component.body.content_hash
                for source in coverage.source_scope
                for component in source.legacy_document_components
            ),
            *(canonical_fact_digest(fact) for fact in facts),
            coverage.policy_digest,
        ),
    )
    return (
        ArtifactRefV1(
            artifact_id=publication.artifact.artifact_id,
            content_hash=publication.artifact.content_hash,
            media_type="application/json",
            role=AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE,
        ),
        inventory,
        coverage,
    )


class EmptyAwardCoverageStatementV1(StrictModel):
    protocol: Literal["reviewed-empty-equity-award-coverage-v1"] = (
        EMPTY_AWARD_COVERAGE_ROLE
    )
    inventory: EquityAwardInventoryV1
    valuation_timestamp: AwareDatetime
    original_integrity_digests: tuple[str, ...] = Field(min_length=1, max_length=6)
    source_refs: tuple[ArtifactRefV1, ...] = Field(min_length=1, max_length=32)
    disclosures: tuple[CoverageDisclosureV1, ...] = Field(min_length=5, max_length=32)
    issuer_wide_scope_disclosure: CoverageDisclosureV1
    reviewed_plans: tuple[ReviewedAwardPlanV1, ...] = Field(min_length=1, max_length=16)
    reviewed_amendment_accessions: tuple[str, ...]
    disposition: Literal["confirmed_empty"]
    rationale: str = Field(min_length=1, max_length=8000)
    author_id: str = Field(min_length=1)
    reviewer_id: str = Field(min_length=1)
    reviewed_at: AwareDatetime

    @model_validator(mode="after")
    def review_has_exact_scope(self) -> EmptyAwardCoverageStatementV1:
        if self.author_id == self.reviewer_id:
            raise ValueError("coverage author cannot review their own conclusion")
        if self.inventory.instruments:
            raise ValueError("this reviewed coverage supports an empty inventory only")
        if self.inventory.period_end > self.valuation_timestamp.date():
            raise ValueError("coverage instant follows valuation cutoff")
        if {item.section for item in self.disclosures} != _SECTIONS:
            raise ValueError("coverage requires every declared disclosure section")
        refs = {item.content_hash: item for item in self.source_refs}
        if len(refs) != len(self.source_refs) or any(
            refs.get(item.source.content_hash) != item.source
            for item in self.disclosures
        ):
            raise ValueError(
                "coverage disclosures must cite distinct declared originals"
            )
        if self.original_integrity_digests != tuple(
            sorted(set(self.original_integrity_digests))
        ):
            raise ValueError("original integrity identities must be canonical")
        if (
            self.issuer_wide_scope_disclosure.section != "equity_compensation"
            or self.issuer_wide_scope_disclosure not in self.disclosures
        ):
            raise ValueError(
                "empty coverage requires its issuer-wide compensation-scope passage"
            )
        plan_ids = tuple(item.plan_id for item in self.reviewed_plans)
        if plan_ids != tuple(sorted(set(plan_ids))):
            raise ValueError("reviewed plan identities must be sorted and unique")
        declared_disclosures = {canonical_bytes(item) for item in self.disclosures}
        if any(
            canonical_bytes(citation) not in declared_disclosures
            for plan in self.reviewed_plans
            for citation in plan.citations
        ):
            raise ValueError("plan citations must be declared source passages")
        for values in (self.reviewed_amendment_accessions,):
            if values != tuple(sorted(set(values))) or any(
                not item.strip() for item in values
            ):
                raise ValueError(
                    "reviewed plans and amendments require distinct identities"
                )
        return self


class SignedEmptyAwardCoverageV1(StrictModel):
    statement: EmptyAwardCoverageStatementV1
    signature: str = Field(pattern=r"^[0-9a-f]{128}$")


def sign_empty_award_coverage(
    statement: EmptyAwardCoverageStatementV1,
    *,
    private_key: Ed25519PrivateKey,
    trust_roots: DataReleaseTrustRootsV1,
) -> SignedEmptyAwardCoverageV1:
    """Sign an existing independent conclusion using deployment reviewer authority."""
    if (
        private_key.public_key().public_bytes_raw()
        != trust_roots.mapping_reviewer_public_key(statement.reviewer_id)
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_REVIEWER_UNTRUSTED",
            "coverage key differs from reviewer authority",
        )
    return SignedEmptyAwardCoverageV1(
        statement=statement,
        signature=private_key.sign(canonical_bytes(statement)).hex(),
    )


def _verify_automatic_submission_scope(
    coverage: AutomaticEmptyAwardCoverageV1,
    *,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
) -> None:
    from .sec_submissions import SecRecentFilingsV1, SecSubmissionsV1
    from .source_acquisition import SecAcquisitionUseCase

    records = _submission_scope_records(snapshot)
    expected = {
        (record.source_id, record.content_hash, record.uri, record.captured_at)
        for record in records
    }
    actual = {
        (
            source.source_id,
            source.source.content_hash,
            source.uri,
            source.captured_at,
        )
        for source in coverage.submission_scope_sources
    }
    if actual != expected:
        raise DilutionError(
            "DILUTION_COVERAGE_SUBMISSIONS_SCOPE_MISMATCH",
            "automatic coverage must retain every SEC submission index used by source selection",
        )
    raw_by_source_hash: dict[str, bytes] = {}
    for source in coverage.submission_scope_sources:
        raw = read_retained_artifact(artifacts, source.source)
        if sha256(raw).hexdigest() != source.source.content_hash:
            raise DilutionError(
                "DILUTION_COVERAGE_SUBMISSIONS_HASH_MISMATCH",
                "retained SEC submission bytes differ from their source identity",
            )
        raw_by_source_hash[source.source.content_hash] = raw
    submissions_source = next(
        source
        for source in coverage.submission_scope_sources
        if source.source_id == "sec-submissions"
    )
    submissions = SecSubmissionsV1.model_validate_json(
        raw_by_source_hash[submissions_source.source.content_hash]
    )
    if (str(submissions.cik).lstrip("0") or "0") != (
        snapshot.identity.issuer_id.lstrip("0") or "0"
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SUBMISSIONS_ISSUER_MISMATCH",
            "SEC submission indexes belong to a different issuer",
        )
    history_sources = tuple(
        source
        for source in coverage.submission_scope_sources
        if source.source_id == "sec-submissions-history"
    )
    history_by_name = {
        urlsplit(source.uri).path.rsplit("/", 1)[-1]: source
        for source in history_sources
    }
    references = submissions.filings.files
    expected_names = tuple(sorted(reference.name for reference in references or ()))
    if tuple(sorted(history_by_name)) != expected_names:
        raise DilutionError(
            "DILUTION_COVERAGE_HISTORY_SHARDS_INCOMPLETE",
            "automatic award selection must retain every SEC history shard through the cutoff",
        )
    history_rows: list[SecRecentFilingsV1] = []
    for reference in references or ():
        if reference.name not in history_by_name:
            continue
        source = history_by_name[reference.name]
        raw = raw_by_source_hash[source.source.content_hash]
        if sha256(raw).hexdigest() != source.source.content_hash:
            raise DilutionError(
                "DILUTION_COVERAGE_HISTORY_HASH_MISMATCH",
                "SEC submission history bytes differ from their source identity",
            )
        rows = SecRecentFilingsV1.model_validate_json(raw)
        rows.require_aligned_columns()
        try:
            filing_dates = tuple(date.fromisoformat(item) for item in rows.filingDate)
        except ValueError as error:
            raise DilutionError(
                "DILUTION_COVERAGE_HISTORY_INVALID",
                "SEC history filing dates are invalid",
            ) from error
        if (
            len(rows.accessionNumber) != reference.filingCount
            or len(set(rows.accessionNumber)) != reference.filingCount
            or not filing_dates
            or min(filing_dates) != reference.filingFrom
            or max(filing_dates) != reference.filingTo
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_HISTORY_INVALID",
                "retained SEC history rows differ from the official shard index",
            )
        history_rows.append(rows)
    source_rows = (submissions.filings.recent, *history_rows)
    proxies, _ = SecAcquisitionUseCase._select_award_proxy_filings(
        submissions,
        snapshot.valuation_timestamp,
        history_rows=tuple(history_rows),
    )
    plans = SecAcquisitionUseCase._select_award_plan_filings(
        source_rows, snapshot.valuation_timestamp
    )
    followups = SecAcquisitionUseCase._select_award_followup_filings(
        source_rows, coverage.inventory.period_end, snapshot.valuation_timestamp
    )
    expected_accessions = {
        item.accession_number for item in (*proxies, *plans, *followups)
    }
    actual_accessions = {
        source.accession_number
        for source in coverage.source_scope
        if source.source_id == "sec-equity-award-coverage-v3"
    }
    if actual_accessions != expected_accessions:
        raise DilutionError(
            "DILUTION_COVERAGE_FILINGS_INCOMPLETE",
            "automatic coverage filing originals differ from the installed SEC selection policy",
        )


def _verify_automatic_empty_award_coverage(
    coverage: AutomaticEmptyAwardCoverageV1,
    *,
    inventory: EquityAwardInventoryV1,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
    released_facts: tuple[CanonicalFactV1, ...],
) -> None:
    if coverage.policy_digest not in (
        automatic_empty_award_coverage_policy_digest(),
        # #500 changed SEC identity acquisition in the same source module.
        # Both predecessor policies used the same award selectors and evidence rules.
        "4bc3d002010458fb83eb451252e56b80406f7147e43376bea51451f0d66f8d30",
        "047d5f56ad5bdb74430e37006f53f313aa173aabbacd97753959bd8d6e2a6db3",
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_POLICY_MISMATCH",
            "automatic empty-award coverage policy differs from the installed evaluator",
        )
    if (
        coverage.snapshot_manifest_digest != snapshot.manifest_digest
        or coverage.valuation_timestamp != snapshot.valuation_timestamp
        or sha256_digest(coverage.inventory) != sha256_digest(inventory)
        or (
            coverage.inventory.issuer_id,
            coverage.inventory.security_id,
            coverage.inventory.currency,
            coverage.inventory.period_end,
        )
        != (
            snapshot.identity.issuer_id,
            snapshot.identity.security_id,
            snapshot.identity.currency,
            inventory.period_end,
        )
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SCOPE_MISMATCH",
            "automatic coverage must bind the exact snapshot, security, instant and cutoff",
        )
    components = _integrity_components(snapshot)
    if not components or coverage.original_integrity_digests != tuple(
        sorted(sha256_digest(item) for item in components)
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PARSER_MISMATCH",
            "automatic coverage must bind every validated original and parser identity",
        )
    period_fact = _matching_common_share_fact(released_facts, snapshot=snapshot)
    if (
        period_fact.instant != inventory.period_end
        or period_fact.source.accession_number != coverage.period_source_accession
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PERIOD_SOURCE_UNRESOLVED",
            "automatic coverage period must match the released common-share evidence",
        )
    expected_records = _coverage_source_records(snapshot)
    expected = {
        (
            item.source_id,
            item.content_hash,
            item.uri,
            item.accession_number,
            item.form,
            item.filed_at or item.available_at,
            item.available_at,
            item.captured_at,
            item.is_amendment,
            item.amendment_scope,
            item.legacy_document_locators,
            inventory.period_end
            if item.content_hash == period_fact.source.content_hash
            else None,
        )
        for item in expected_records
    }
    actual = {
        (
            item.source_id,
            item.source.content_hash,
            item.uri,
            item.accession_number,
            item.form,
            item.filed_at,
            item.available_at,
            item.captured_at,
            item.is_amendment,
            item.amendment_scope,
            item.legacy_document_locators,
            item.period_end,
        )
        for item in coverage.source_scope
    }
    if actual != expected:
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH",
            "automatic coverage must bind every validated and automatically selected filing original",
        )
    _verify_automatic_submission_scope(coverage, snapshot=snapshot, artifacts=artifacts)
    texts: dict[str, str] = {}
    legacy_documents_by_source: dict[str, tuple[LegacyVisibleDocumentV1, ...]] = {}
    for source in coverage.source_scope:
        raw = read_retained_artifact(artifacts, source.source)
        if sha256(raw).hexdigest() != source.source.content_hash:
            raise DilutionError(
                "DILUTION_COVERAGE_SOURCE_HASH_MISMATCH",
                "automatic coverage source bytes differ from their identity",
            )
        if source.source.media_type == "text/plain":
            if (
                source.accession_number is None
                or source.form is None
                or source.filing_date is None
            ):
                raise DilutionError(
                    "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                    "legacy SEC coverage source lacks exact filing metadata",
                )
            legacy_text, legacy_documents = _legacy_submission_projection(
                raw,
                issuer_id=snapshot.identity.issuer_id,
                accession_number=source.accession_number,
                form=source.form,
                filing_date=source.filing_date,
                uri=source.uri,
                locators=source.legacy_document_locators,
            )
            texts[source.source.content_hash] = legacy_text
            legacy_documents_by_source[source.source.content_hash] = legacy_documents
            if len(source.legacy_document_components) != len(
                source.legacy_document_locators
            ):
                raise DilutionError(
                    "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                    "legacy SEC coverage is missing derived document artifacts",
                )
            for component in source.legacy_document_components:
                try:
                    expected_body = extract_legacy_document_body(raw, component.locator)
                    retained_body = read_retained_artifact(artifacts, component.body)
                except (SecLegacyDocumentError, SnapshotError) as error:
                    raise DilutionError(
                        "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                        "legacy SEC document component could not be recovered from its original",
                    ) from error
                if retained_body != expected_body:
                    raise DilutionError(
                        "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                        "derived legacy SEC document bytes differ from their original byte range",
                    )
        else:
            try:
                require_no_hidden_award_disclosures(raw)
                texts[source.source.content_hash] = visible_disclosure_text(raw)
            except DilutionError:
                raise
            except (etree.ParserError, ValueError, TypeError, UnicodeError) as error:
                raise DilutionError(
                    "DILUTION_COVERAGE_SOURCE_INVALID",
                    "a retained SEC original cannot be read as visible disclosure text",
                ) from error
    for coverage_rule in coverage.evidence:
        for disclosure in coverage_rule.disclosures:
            text = texts[disclosure.source.content_hash]
            if disclosure.legacy_document_locator is not None:
                matching_documents = tuple(
                    item
                    for item in legacy_documents_by_source.get(
                        disclosure.source.content_hash, ()
                    )
                    if item.locator == disclosure.legacy_document_locator
                )
                if len(matching_documents) != 1:
                    raise DilutionError(
                        "DILUTION_COVERAGE_LEGACY_DOCUMENT_UNSUPPORTED",
                        "legacy disclosure locator is absent or ambiguous in the retained submission",
                    )
                document_text = matching_documents[0].text
            else:
                document_text = text
            passage = document_text[disclosure.start : disclosure.end]
            if (
                disclosure.end > len(document_text)
                or sha256(passage.encode()).hexdigest() != disclosure.passage_sha256
            ):
                raise DilutionError(
                    "DILUTION_COVERAGE_PASSAGE_MISMATCH",
                    "automatic award rule evidence differs from the retained original",
                )
    expected_evidence, covered_plans = _automatic_coverage_assertions(
        inventory=inventory,
        period_source_accession=coverage.period_source_accession,
        valuation_timestamp=snapshot.valuation_timestamp,
        source_scope=coverage.source_scope,
        texts=texts,
        facts=released_facts,
        legacy_documents_by_source=legacy_documents_by_source,
    )
    if (
        expected_evidence != coverage.evidence
        or covered_plans != coverage.covered_plans
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_REPLAY_MISMATCH",
            "automatic empty-award result differs from source-rule replay",
        )


def verify_empty_award_coverage(
    review: SignedEmptyAwardCoverageV1 | AutomaticEmptyAwardCoverageV1,
    *,
    inventory: EquityAwardInventoryV1,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
    trust_roots: DataReleaseTrustRootsV1 | None,
    released_facts: tuple[CanonicalFactV1, ...] = (),
) -> None:
    """Replay either automatic source rules or an authenticated human review."""
    if isinstance(review, AutomaticEmptyAwardCoverageV1):
        _verify_automatic_empty_award_coverage(
            review,
            inventory=inventory,
            snapshot=snapshot,
            artifacts=artifacts,
            released_facts=released_facts,
        )
        return
    statement = EmptyAwardCoverageStatementV1.model_validate_json(
        canonical_bytes(review.statement)
    )
    key = (
        trust_roots.mapping_reviewer_public_key(statement.reviewer_id)
        if trust_roots
        else None
    )
    if key is None:
        raise DilutionError(
            "DILUTION_COVERAGE_REVIEWER_UNTRUSTED",
            "coverage requires a trusted independent reviewer",
        )
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(
            bytes.fromhex(review.signature), canonical_bytes(statement)
        )
    except InvalidSignature as error:
        raise DilutionError(
            "DILUTION_COVERAGE_SIGNATURE_INVALID", "coverage review signature differs"
        ) from error
    if inventory.instruments or (
        statement.inventory.issuer_id,
        statement.inventory.security_id,
        statement.inventory.currency,
        statement.inventory.period_end,
        statement.valuation_timestamp,
        sha256_digest(statement.inventory),
    ) != (
        snapshot.identity.issuer_id,
        snapshot.identity.security_id,
        snapshot.identity.currency,
        inventory.period_end,
        snapshot.valuation_timestamp,
        sha256_digest(inventory),
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_SCOPE_MISMATCH",
            "coverage must bind the exact empty inventory, security, instant and cutoff",
        )
    integrity = snapshot.sec_integrity_evidence
    components = (
        tuple(item.integrity for item in integrity.components)
        if isinstance(integrity, SecHistoryIntegrityEvidenceV1)
        else (integrity,)
        if isinstance(integrity, SecIntegrityEvidenceV1)
        else ()
    )
    if not components or statement.original_integrity_digests != tuple(
        sorted(sha256_digest(item) for item in components)
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_PARSER_MISMATCH",
            "coverage must bind every validated original and its parser identity",
        )
    originals = {item.raw_content_hash for item in components}
    originals.update(
        item.content_hash
        for item in snapshot.source_records
        if item.role is SourceRole.FILING
        and item.source_id == "sec-supplemental-filing"
        and item.available_at <= snapshot.valuation_timestamp
    )
    if {item.content_hash for item in statement.source_refs} != originals or set(
        inventory.coverage_evidence.source_refs
    ) != originals:
        raise DilutionError(
            "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH",
            "coverage must review the complete retained filing scope",
        )
    amendments = tuple(
        sorted(
            {
                source.accession_number
                for source in snapshot.source_records
                if source.content_hash in originals
                and source.accession_number
                and (source.is_amendment or source.form == "S-8 POS")
            }
        )
    )
    if statement.reviewed_amendment_accessions != amendments:
        raise DilutionError(
            "DILUTION_COVERAGE_AMENDMENTS_UNREVIEWED",
            "coverage must retain the reviewed amendment scope",
        )
    texts = {}
    for ref in statement.source_refs:
        raw = read_retained_artifact(artifacts, ref)
        if sha256(raw).hexdigest() != ref.content_hash:
            raise DilutionError(
                "DILUTION_COVERAGE_SOURCE_HASH_MISMATCH",
                "coverage source bytes differ from their identity",
            )
        texts[ref.content_hash] = visible_disclosure_text(raw)
    for disclosure in statement.disclosures:
        text = texts[disclosure.source.content_hash]
        passage = text[disclosure.start : disclosure.end]
        if (
            disclosure.end > len(text)
            or sha256(passage.encode()).hexdigest() != disclosure.passage_sha256
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_PASSAGE_MISMATCH",
                "reviewed disclosure differs from the original",
            )
    for plan in statement.reviewed_plans:
        plan_name = " ".join(plan.plan_id.split()).casefold()
        if not any(
            plan_name
            in " ".join(
                texts[citation.source.content_hash][
                    citation.start : citation.end
                ].split()
            ).casefold()
            for citation in plan.citations
        ):
            raise DilutionError(
                "DILUTION_COVERAGE_PLAN_IDENTITY_UNSUPPORTED",
                "reviewed plan identity must appear in its retained original passage",
            )


def read_empty_award_coverage(
    ref: ArtifactRefV1, *, artifacts: EvidenceArtifactReader
) -> SignedEmptyAwardCoverageV1 | AutomaticEmptyAwardCoverageV1:
    if (
        ref.role
        not in {
            EMPTY_AWARD_COVERAGE_ROLE,
            AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE,
        }
        or ref.media_type != "application/json"
    ):
        raise DilutionError(
            "DILUTION_COVERAGE_REFERENCE_INVALID",
            "coverage requires its exact retained JSON role",
        )
    raw = read_retained_artifact(artifacts, ref)
    if sha256(raw).hexdigest() != ref.content_hash:
        raise DilutionError(
            "DILUTION_COVERAGE_REFERENCE_INVALID",
            "coverage bytes differ from their identity",
        )
    review = (
        AutomaticEmptyAwardCoverageV1.model_validate_json(raw)
        if ref.role == AUTOMATIC_EMPTY_AWARD_COVERAGE_ROLE
        else SignedEmptyAwardCoverageV1.model_validate_json(raw)
    )
    if canonical_bytes(review) != raw:
        raise DilutionError(
            "DILUTION_COVERAGE_REFERENCE_INVALID",
            "coverage must use canonical serialization",
        )
    return review


def main(argv: list[str] | None = None) -> int:
    """Retain an existing independent source review in the configured Service."""
    import argparse
    import asyncio
    import re
    import sys
    from pathlib import Path

    from cryptography.hazmat.primitives import serialization

    from .data_releases import DataReleaseError
    from .snapshots import SnapshotError

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--statement", type=Path, required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--private-key", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    args = parser.parse_args(argv)
    if re.fullmatch(r"[0-9a-f]{40}", args.source_revision) is None:
        parser.error("--source-revision requires an exact Git revision")

    async def publish() -> object:
        from .app import app

        statement = EmptyAwardCoverageStatementV1.model_validate_json(
            args.statement.read_bytes()
        )
        key = serialization.load_pem_private_key(
            args.private_key.read_bytes(), password=None
        )
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError("coverage requires an Ed25519 reviewer key")
        async with app.router.lifespan_context(app):
            application = app.state.application
            roots = application.data_release_trust_roots
            if roots is None:
                raise DilutionError(
                    "DILUTION_COVERAGE_REVIEWER_UNTRUSTED",
                    "deployment review authority is unconfigured",
                )
            snapshot = application.snapshot(args.snapshot_id)
            review = sign_empty_award_coverage(
                statement, private_key=key, trust_roots=roots
            )
            verify_empty_award_coverage(
                review,
                inventory=statement.inventory,
                snapshot=snapshot,
                artifacts=application.artifact_store,
                trust_roots=roots,
            )
            digest = sha256_digest(review)
            publication = application.artifact_store.put_with_receipt(
                "empty-award-coverage-" + digest,
                review,
                (
                    sha256_digest(statement),
                    *statement.original_integrity_digests,
                    *(ref.content_hash for ref in statement.source_refs),
                ),
            )
            return {
                "source_revision": args.source_revision,
                "review_digest": digest,
                "publication": publication,
            }

    try:
        result = asyncio.run(publish())
    except (DilutionError, DataReleaseError, SnapshotError) as error:
        print(canonical_bytes({"error_code": error.code}).decode(), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError):
        print(
            '{"error_code":"DILUTION_COVERAGE_REVIEW_INPUT_INVALID"}', file=sys.stderr
        )
        return 2
    print(canonical_bytes(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
