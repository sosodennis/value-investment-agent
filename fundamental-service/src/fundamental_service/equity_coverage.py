"""Independent source review for an explicitly empty equity award inventory."""

from __future__ import annotations

from hashlib import sha256
from typing import Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from lxml import html
from pydantic import AwareDatetime, Field, model_validator

from .artifact_evidence import EvidenceArtifactReader, read_retained_artifact
from .contracts import SecHistoryIntegrityEvidenceV1, SecIntegrityEvidenceV1, SourceRole
from .contracts import SourceSnapshotV1, StrictModel
from .data_releases import ArtifactRefV1, DataReleaseTrustRootsV1
from .equity_dilution import DilutionError, EquityAwardInventoryV1
from .serialization import canonical_bytes, sha256_digest


EMPTY_AWARD_COVERAGE_ROLE: Literal["reviewed-empty-equity-award-coverage-v1"] = (
    "reviewed-empty-equity-award-coverage-v1"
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


class CoverageDisclosureV1(StrictModel):
    source: ArtifactRefV1
    section: Literal[
        "capitalization",
        "equity_compensation",
        "award_terms",
        "subsequent_events",
        "exhibit_inventory",
    ]
    locator_version: Literal["original-visible-text-v1"] = "original-visible-text-v1"
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    passage_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_location: str = Field(min_length=1)

    @model_validator(mode="after")
    def bounded_passage(self) -> CoverageDisclosureV1:
        if not 0 < self.end - self.start <= 64000:
            raise ValueError("coverage passage must have a bounded positive length")
        return self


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


def verify_empty_award_coverage(
    review: SignedEmptyAwardCoverageV1,
    *,
    inventory: EquityAwardInventoryV1,
    snapshot: SourceSnapshotV1,
    artifacts: EvidenceArtifactReader,
    trust_roots: DataReleaseTrustRootsV1 | None,
) -> None:
    """Authenticate the reviewed judgment and reproduce its exact original scope."""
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
) -> SignedEmptyAwardCoverageV1:
    if ref.role != EMPTY_AWARD_COVERAGE_ROLE or ref.media_type != "application/json":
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
    review = SignedEmptyAwardCoverageV1.model_validate_json(raw)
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
